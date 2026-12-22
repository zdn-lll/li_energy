"""Flask application: local JSON API plus the static dashboard."""

from __future__ import annotations

import re
from typing import Any

from flask import Flask, Response, jsonify, request, send_from_directory

from . import __version__
from .auth import (
    AuthError,
    SmsRequiredError,
    clear_credentials,
    import_access_token,
    login_with_password,
    normalize_login_identity,
    public_connection,
)
from .config import DEFAULT_APP_VERSION, STATIC_DIR, clean_number, now_iso
from .db import Database
from .demo import load_demo
from .parsers import parse_daily_csv
from .sms_auth import SmsChallengeManager
from .service import (
    build_overview,
    data_source_view,
    monthly_csv,
    settings_view,
)
from .sync import SyncManager, fetch_charge_details
from .vss import BatterySocError, battery_settings_patch, fetch_live_soc

CHARGE_TYPE_NAMES = {1: "直流快充", 2: "交流慢充", 3: "5C 超充", 4: "理想超充"}


def _error(message: str, status: int = 400, code: str = "bad_request") -> tuple[Response, int]:
    return jsonify({"ok": False, "error": message, "code": code}), status


def create_app(db: Database | None = None) -> Flask:
    app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")
    app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024
    app.json.ensure_ascii = False
    database = db or Database()
    database.fail_stale_runs()
    manager = SyncManager(database)
    sms_manager = SmsChallengeManager(database)
    app.extensions["li_energy_db"] = database
    app.extensions["li_energy_sync"] = manager
    app.extensions["li_energy_sms"] = sms_manager

    @app.after_request
    def security_headers(response: Response) -> Response:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; connect-src 'self'; font-src 'self'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'",
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index() -> Response:
        return send_from_directory(STATIC_DIR, "index.html")

    @app.get("/api/health")
    def health() -> Response:
        return jsonify({"ok": True, "version": __version__, "name": "理想真实能耗账本"})

    # -------------------------------------------------------------- dashboard
    @app.get("/api/overview")
    def overview() -> Response:
        return jsonify({"ok": True, **build_overview(database)})

    @app.get("/api/settings")
    def get_settings() -> Response:
        return jsonify({"ok": True, **settings_view(database)})

    @app.get("/api/data-source")
    def data_source() -> Response:
        return jsonify({"ok": True, **data_source_view(database)})

    @app.post("/api/settings")
    def update_settings() -> tuple[Response, int] | Response:
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return _error("请求体必须是 JSON 对象")
        current = database.get_settings()
        old_vin = str(current.get("vin") or "")
        old_mode = str(current.get("data_mode") or "live")
        patch: dict[str, Any] = {}

        if "vin" in body:
            vin = str(body.get("vin") or "").strip().upper().replace(" ", "")
            if vin and len(vin) != 17:
                return _error("VIN 应为 17 位车架号")
            if vin and not re.fullmatch(r"[A-Z0-9]+", vin):
                return _error("VIN 只能包含字母和数字")
            patch["vin"] = vin
        if "platform" in body:
            platform = str(body.get("platform") or "new")
            if platform not in ("new", "legacy", "auto"):
                return _error("平台选项无效")
            patch["platform"] = platform
        if "app_version" in body:
            version = str(body.get("app_version") or "").strip()
            if not version or not re.fullmatch(r"[0-9A-Za-z._-]{3,40}", version):
                return _error("App 版本号格式无效")
            patch["app_version"] = version
        if "battery_capacity_kwh" in body:
            capacity = _number_field(body.get("battery_capacity_kwh"), "电池容量")
            if capacity is None or capacity < 0 or capacity > 1000:
                return _error("电池容量应在 0–1000 kWh 之间")
            patch["battery_capacity_kwh"] = capacity
        if "remaining_mode" in body:
            mode = str(body.get("remaining_mode") or "soc")
            if mode not in ("soc", "direct"):
                return _error("剩余电量口径无效")
            patch["remaining_mode"] = mode
        if "soc_pct" in body:
            soc = _number_field(body.get("soc_pct"), "当前 SOC")
            if soc is None or soc < 0 or soc > 100:
                return _error("SOC 应在 0–100% 之间")
            patch["soc_pct"] = soc
            if abs(soc - clean_number(current.get("soc_pct"), 0.0)) > 1e-9:
                patch["soc_source"] = "manual"
                patch["soc_updated_at"] = now_iso()
        if "remaining_kwh" in body:
            remaining = _number_field(body.get("remaining_kwh"), "剩余电量")
            if remaining is None or remaining < 0 or remaining > 2000:
                return _error("剩余电量应为 0–2000 kWh")
            patch["remaining_kwh"] = remaining
        for key, label in (
            ("manual_total_charge_kwh", "累计充电量校准值"),
            ("manual_total_km", "累计里程校准值"),
        ):
            if key in body:
                raw = body.get(key)
                if raw in (None, ""):
                    patch[key] = ""
                else:
                    value = _number_field(raw, label)
                    if value is None or value < 0:
                        return _error(f"{label}应为非负数，或留空")
                    patch[key] = str(value)

        new_vin = patch.get("vin", old_vin)
        vin_changed = bool(new_vin) and bool(old_vin) and new_vin != old_vin
        if vin_changed:
            # Data from one vehicle must never be displayed under another VIN.
            database.clear_data()
            patch["manual_total_charge_kwh"] = ""
            patch["manual_total_km"] = ""
            patch["soc_pct"] = 0.0
            patch["soc_source"] = ""
            patch["soc_updated_at"] = ""
            patch["soc_observed_at"] = ""
            patch["battery_updated_at"] = ""
            current["data_mode"] = "live"

        if any(k in patch for k in (
            "battery_capacity_kwh", "remaining_mode", "soc_pct", "remaining_kwh",
        )):
            patch["battery_updated_at"] = now_iso()
        database.update_settings(patch)
        result = settings_view(database)
        if vin_changed:
            result["message"] = "VIN 已更新，为避免不同车辆数据混用，已清空原里程与充电记录"
        return jsonify({"ok": True, **result})

    # ------------------------------------------------------------------- auth
    @app.post("/api/auth/password")
    def auth_password() -> tuple[Response, int] | Response:
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return _error("请求体必须是 JSON 对象")
        phone = str(body.get("phone") or "").strip()
        password = str(body.get("password") or "")
        requested_identity = str(body.get("login_identity") or "").strip().lower()
        if requested_identity and requested_identity not in ("lixiang", "livis"):
            return _error("登录身份无效")
        app_type = normalize_login_identity(
            requested_identity
            or database.get_settings().get("login_identity")
            or "lixiang"
        )
        try:
            connection = login_with_password(database, phone, password, app_type=app_type)
        except SmsRequiredError as err:
            challenge = sms_manager.start(
                phone=phone, password=password, xdev=err.xdev,
                verify_url=err.verify_url, alt_url=err.alt_url,
                app_type=app_type,
            )
            return jsonify({"ok": True, "sms_required": True, "challenge": challenge})
        except AuthError as err:
            return _error(str(err), 400, err.code)
        sms_manager.clear_all()
        return jsonify({"ok": True, "connection": connection})

    @app.post("/api/auth/sms/status")
    def auth_sms_status() -> tuple[Response, int] | Response:
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return _error("请求体必须是 JSON 对象")
        challenge_id = str(body.get("challenge_id") or "").strip()
        if not challenge_id:
            return _error("缺少 challenge_id", 400, "missing_challenge")
        result = sms_manager.status(challenge_id, force=bool(body.get("force")))
        return jsonify({"ok": True, **result})

    @app.post("/api/auth/sms/cancel")
    def auth_sms_cancel() -> Response:
        body = request.get_json(silent=True) or {}
        challenge_id = str(body.get("challenge_id") or "").strip()
        if challenge_id:
            sms_manager.cancel(challenge_id)
        return jsonify({"ok": True})

    @app.post("/api/auth/token")
    def auth_token() -> tuple[Response, int] | Response:
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return _error("请求体必须是 JSON 对象")
        try:
            connection = import_access_token(
                database,
                str(body.get("access_token") or ""),
                refresh_token=str(body.get("refresh_token") or ""),
                xdev=str(body.get("xdev") or ""),
                hac_key=str(body.get("hac_key") or ""),
                key_id=str(body.get("key_id") or ""),
                login_identity=str(body.get("login_identity") or "lixiang"),
            )
        except AuthError as err:
            return _error(str(err), 400, err.code)
        sms_manager.clear_all()
        return jsonify({"ok": True, "connection": connection})

    @app.post("/api/auth/logout")
    def auth_logout() -> Response:
        sms_manager.clear_all()
        clear_credentials(database)
        return jsonify({"ok": True, "connection": public_connection(database)})

    # ------------------------------------------------------------------- sync
    @app.post("/api/sync")
    def start_sync() -> tuple[Response, int] | Response:
        settings = database.get_settings()
        if str(settings.get("data_mode") or "live") == "demo":
            return _error("当前是演示数据，请先在「设置」中填写真实车辆 VIN，再同步", 400, "demo_mode")
        if not str(settings.get("vin") or "").strip():
            return _error("请先在「设置」中填写 VIN", 400, "missing_vin")
        if not public_connection(database)["ready"]:
            return _error("请先登录理想账号，或在「数据源」导入访问令牌", 400, "auth_required")
        run_id = manager.start()
        return jsonify({"ok": True, "run": manager.status(run_id)})

    @app.get("/api/sync/status")
    def sync_status() -> Response:
        raw_id = request.args.get("id")
        try:
            run_id = int(raw_id) if raw_id else None
        except ValueError:
            run_id = None
        run = manager.status(run_id)
        if run is None:
            run = database.latest_sync()
        return jsonify({"ok": True, "run": run, "running": manager.is_running()})

    @app.post("/api/battery/refresh")
    def refresh_battery_soc() -> tuple[Response, int] | Response:
        settings = database.get_settings()
        if str(settings.get("data_mode") or "live") == "demo":
            return _error("当前是演示数据，不能读取真实车辆 SOC", 400, "demo_mode")
        if not str(settings.get("vin") or "").strip():
            return _error("请先填写 VIN", 400, "missing_vin")
        if not public_connection(database)["ready"]:
            return _error("请先登录理想账号，或导入访问令牌", 400, "auth_required")
        try:
            result = fetch_live_soc(database)
        except BatterySocError as err:
            return jsonify({
                "ok": False,
                "code": err.code,
                "error": str(err),
                "overview": build_overview(database),
            })
        except Exception as err:  # noqa: BLE001 - keep the local UI alive
            return jsonify({
                "ok": False,
                "code": "internal_error",
                "error": f"读取 SOC 时发生异常：{type(err).__name__}",
                "overview": build_overview(database),
            })
        database.update_settings(battery_settings_patch(result, settings))
        return jsonify({
            "ok": True,
            "soc_pct": result["soc_pct"],
            "observed_at": result.get("observed_at") or "",
            "fetched_at": result["fetched_at"],
            "overview": build_overview(database),
        })

    # --------------------------------------------------------- charge details
    @app.post("/api/charge-details")
    def charge_details() -> tuple[Response, int] | Response:
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return _error("请求体必须是 JSON 对象")
        try:
            year = int(body.get("year"))
            month = int(body.get("month"))
        except (TypeError, ValueError):
            return _error("year 和 month 必须是整数")
        if not (2000 <= year <= 2100 and 1 <= month <= 12):
            return _error("月份超出范围")
        summary = database.get_charge_month(year, month)
        try:
            sessions = fetch_charge_details(database, year, month)
        except AuthError as err:
            return _error(str(err), 400, err.code)
        except Exception as err:  # noqa: BLE001
            return _error(f"读取充电明细失败：{err}", 400, "detail_failed")
        for row in sessions:
            row["charging_type_name"] = CHARGE_TYPE_NAMES.get(int(row.get("charging_type") or 0), "其他")
        return jsonify({"ok": True, "year": year, "month": month, "summary": summary, "sessions": sessions})

    # ------------------------------------------------------------------ demo
    @app.post("/api/demo")
    def demo() -> Response:
        counts = load_demo(database)
        return jsonify({"ok": True, **counts, "overview": build_overview(database)})

    # ---------------------------------------------------------------- import
    @app.post("/api/import/daily")
    def import_daily() -> tuple[Response, int] | Response:
        file = request.files.get("file")
        if file is None or not file.filename:
            return _error("请选择 CSV 文件")
        if not file.filename.lower().endswith(".csv"):
            return _error("目前仅支持 CSV 文件（日期、里程、电耗、油耗）")
        if str(database.get_settings().get("data_mode") or "live") == "demo":
            return _error("当前是演示数据，请先在设置里填写真实车辆并同步，或清空演示数据后再导入")
        raw = file.read(5 * 1024 * 1024 + 1)
        if len(raw) > 5 * 1024 * 1024:
            return _error("文件不能超过 5 MB")
        text = ""
        for encoding in ("utf-8-sig", "gb18030", "utf-8"):
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if not text:
            return _error("无法识别文件编码，请使用 UTF-8 或 GB18030 CSV")
        try:
            rows = parse_daily_csv(text)
        except ValueError as err:
            return _error(str(err))
        if not rows:
            return _error("CSV 中没有可用的数据行")
        count = database.replace_days_from_import(rows)
        database.update_settings({"last_sync_message": f"已从 CSV 导入 {count} 天每日数据"})
        return jsonify({"ok": True, "imported": count, "overview": build_overview(database)})

    @app.get("/api/export/monthly.csv")
    def export_monthly() -> Response:
        payload = monthly_csv(database)
        return Response(
            payload,
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=li-energy-monthly.csv"},
        )

    @app.post("/api/reset")
    def reset() -> tuple[Response, int] | Response:
        body = request.get_json(silent=True) or {}
        if body.get("confirm") is not True:
            return _error("需要 confirm=true 才能清空全部数据")
        sms_manager.clear_all()
        database.clear_data()
        clear_credentials(database)
        database.update_settings({
            "data_mode": "live", "vin": "", "manual_total_charge_kwh": "",
            "manual_total_km": "", "battery_capacity_kwh": 0.0, "soc_pct": 0.0,
            "soc_source": "", "soc_updated_at": "", "soc_observed_at": "",
            "battery_updated_at": "", "remaining_kwh": 0.0, "remaining_mode": "soc",
            "login_xdev": "",
        })
        return jsonify({"ok": True, "overview": build_overview(database)})

    @app.errorhandler(404)
    def not_found(_err: Any):
        if request.path.startswith("/api/"):
            return _error("接口不存在", 404, "not_found")
        return send_from_directory(STATIC_DIR, "index.html")

    @app.errorhandler(413)
    def too_large(_err: Any):
        return _error("上传文件过大（上限 6 MB）", 413, "too_large")

    @app.errorhandler(500)
    def server_error(_err: Any):
        if request.path.startswith("/api/"):
            return _error("服务内部错误，请查看启动窗口日志", 500, "internal_error")
        return "Internal Server Error", 500

    return app


def _number_field(value: Any, label: str) -> float | None:
    if value in (None, ""):
        return 0.0
    if isinstance(value, bool):
        return None
    try:
        text = str(value).replace(",", "").strip()
        return float(text)
    except (TypeError, ValueError):
        return None


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=8765, debug=False, threaded=True)
