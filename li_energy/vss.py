"""Read the vehicle's current battery SOC from Li Auto's VSS signal batch API.

The travel and charge-record endpoints do not expose state-of-charge.  The
official app reads it from a separate VSS channel:

    POST /ssp-cloud-vss-service/mobile/vss/get-batch
    signal: Vehicle.Powertrain.Battery.ResidueBattery  (percent)

That channel needs a short-lived OAuth token exchanged with the login-session
cookie created by a password sign-in.  Token-only imports and expired sessions
cannot obtain it, so callers should treat this as an optional enhancement and
keep the manual remaining-energy input as a fallback.
"""

from __future__ import annotations

from .config import DEFAULT_APP_VERSION, now_iso
from .db import Database
from .li_client import LiApiClient, LiApiError
from .pake_login import LoginError, LixiangDirectLogin

VSS_SCOPE = "vss:get-batch"
VSS_AUDIENCE = "1j0vgTqagJUHuT6nLmbTGx"
VSS_BATTERY_PATH = "Vehicle.Powertrain.Battery.ResidueBattery"


class BatterySocError(RuntimeError):
    def __init__(self, message: str, *, code: str = "battery_soc_error") -> None:
        super().__init__(message)
        self.code = code


def parse_battery_soc(payload: dict) -> dict:
    """Extract the battery percentage (0-100) and vehicle report time."""
    items = payload.get("items") if isinstance(payload, dict) else None
    for item in items or []:
        if not isinstance(item, dict) or item.get("path") != VSS_BATTERY_PATH:
            continue
        dp = item.get("dp") if isinstance(item.get("dp"), dict) else {}
        raw = dp.get("value")
        if raw in (None, "") or isinstance(raw, bool):
            raise BatterySocError("车辆接口返回的电池电量信号为空", code="signal_missing")
        try:
            value = float(str(raw).strip())
        except (TypeError, ValueError) as err:
            raise BatterySocError("车辆接口返回的电池电量不是数字", code="signal_invalid") from err
        if value < 0 or value > 100:
            raise BatterySocError("车辆接口返回的电池电量超出 0–100% 范围", code="signal_invalid")
        return {
            "soc_pct": round(value, 1),
            "observed_at": str(dp.get("tsFormat") or "").strip(),
            "fetched_at": now_iso(),
        }
    raise BatterySocError("车辆接口没有返回电池电量信号", code="signal_missing")


def battery_settings_patch(result: dict, settings: dict) -> dict:
    """Settings to persist after a successful live SOC read."""
    patch = {
        "soc_pct": result["soc_pct"],
        "soc_source": "api",
        "soc_updated_at": result["fetched_at"],
        "soc_observed_at": result.get("observed_at") or "",
    }
    if str(settings.get("remaining_mode") or "soc") != "direct":
        patch["battery_updated_at"] = result["fetched_at"]
    return patch


def fetch_live_soc(db: Database) -> dict:
    """Fetch the current SOC.  Raises BatterySocError on any failure."""
    secrets = db.load_secrets()
    settings = db.get_settings()
    vin = str(settings.get("vin") or "").strip()
    access_token = str(secrets.get("access_token") or "")
    xdev = str(secrets.get("xdev") or "")
    hac_key = str(secrets.get("hac_key") or "")
    key_id = str(secrets.get("key_id") or "")
    if not (vin and access_token and xdev and hac_key and key_id):
        raise BatterySocError("请先完成车辆与账号连接", code="not_ready")

    cookies = secrets.get("session_cookies") or []
    if not cookies:
        raise BatterySocError(
            "自动读取 SOC 需要手机号+密码登录会话；仅导入令牌时请手动填写 SOC 或剩余电量",
            code="session_required",
        )
    identity = str(settings.get("login_identity") or "lixiang")
    if identity not in ("lixiang", "livis"):
        identity = "lixiang"
    login = LixiangDirectLogin(device_id=xdev, app_type=identity)
    if not login.import_session_cookies(cookies):
        raise BatterySocError(
            "登录会话已过期，请重新用手机号+密码登录后再同步",
            code="session_expired",
        )
    # The session cookie is shared across OAuth clients, but the main-app
    # client can be logged out by signing into the phone app.  Observed on a
    # real account: main client returns login_required while the Livis client
    # still issues a valid vss:get-batch scope with the same cookie.  Try both
    # clients before concluding the login session is dead.
    client_order = [identity] + [c for c in ("lixiang", "livis") if c != identity]
    grant: dict | None = None
    last_error: LoginError | None = None
    for client_type in client_order:
        try:
            grant = login.exchange_scope_token(
                VSS_SCOPE, VSS_AUDIENCE, client_type=client_type
            )
            break
        except LoginError as err:
            last_error = err
    if grant is None:
        detail = str(last_error.detail if last_error else "")
        if "login_required" in detail:
            message = "登录会话已过期，请重新用手机号+密码登录后再同步"
        else:
            message = "无法读取车辆 SOC：请确认使用车主账号，并重新用手机号+密码登录后同步"
        raise BatterySocError(message, code="scope_failed") from last_error
    scoped_token = str(grant.get("access_token") or "")
    if not scoped_token:
        raise BatterySocError("车辆接口没有签发 SOC 读取授权", code="scope_failed")

    latest_cookies = login.export_session_cookies()
    if latest_cookies and latest_cookies != cookies:
        db.update_secrets({"session_cookies": latest_cookies})

    client = LiApiClient(
        vin,
        access_token,
        hac_key,
        key_id,
        xdev,
        x_chj_token=access_token,
        app_version=str(settings.get("app_version") or DEFAULT_APP_VERSION),
    )
    try:
        payload = client.vss_get_batch([VSS_BATTERY_PATH], access_token=scoped_token)
    except LiApiError as err:
        raise BatterySocError(f"读取车辆 SOC 失败：{err}", code="api_error") from err
    result = parse_battery_soc(payload)
    result["payload"] = payload
    return result
