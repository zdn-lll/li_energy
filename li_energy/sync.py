"""Background cloud sync orchestration and on-demand charge details."""

from __future__ import annotations

import threading
import time
from typing import Any, Callable

from .auth import AuthError, clear_credentials, client_from_store, refresh_stored_session
from .config import now_iso
from .db import Database
from .li_client import LiApiClient, LiApiError
from .vss import BatterySocError, battery_settings_patch, fetch_live_soc
from .parsers import (
    merge_charge_stats,
    parse_charge_sessions,
    parse_charge_stats,
    parse_travel_aggregate,
    parse_travel_monthly,
    parse_travel_months,
)

Progress = Callable[[str, int], None]


class SyncError(RuntimeError):
    def __init__(self, message: str, *, code: str = "sync_error") -> None:
        super().__init__(message)
        self.code = code


def _fetch_with_auth_retry(db: Database, fetch: Callable[[LiApiClient], Any], progress: Progress) -> Any:
    secrets = db.load_secrets()
    if not (secrets.get("access_token") and secrets.get("hac_key") and secrets.get("key_id") and secrets.get("xdev")):
        raise AuthError("请先登录理想账号，或在「数据源」导入访问令牌", code="auth_required")
    try:
        client = client_from_store(db)
        return fetch(client)
    except LiApiError as err:
        if not err.auth_expired:
            raise
        if not secrets.get("refresh_token"):
            raise AuthError("登录态已过期，请重新登录或更换 access_token", code="reauth_required") from err
        progress("登录态已过期，正在自动续期…", 2)
        refresh_stored_session(db)
        client = client_from_store(db)
        try:
            return fetch(client)
        except LiApiError as retry_err:
            if retry_err.auth_expired:
                raise AuthError("自动续期后仍被服务端拒绝，请重新登录", code="reauth_required") from retry_err
            raise


def _call_with_retry(fn: Callable[[], dict], label: str) -> dict:
    """One retry for non-auth business/network failures, never masking auth loss."""
    try:
        return fn()
    except LiApiError as err:
        if err.auth_expired:
            raise
        time.sleep(0.5)
        try:
            return fn()
        except LiApiError as retry_err:
            if retry_err.auth_expired:
                raise
            raise SyncError(f"{label}失败：{retry_err}", code="api_error") from retry_err


def _fetch_all(client: LiApiClient, settings: dict[str, Any], progress: Progress) -> dict[str, Any]:
    snapshots: list[tuple[str, Any]] = []

    # ---------------------------------------------------------- charging stats
    by_type: dict[int, list[dict[str, Any]]] = {}
    for index, charging_type in enumerate((1, 2, 3, 4)):
        progress(f"读取充电月度统计（类型 {charging_type}/4）…", 6 + index * 5)
        payload = _call_with_retry(
            lambda ct=charging_type: client.charge_monthly_stats(ct),
            f"充电统计（类型 {charging_type}）",
        )
        snapshots.append((f"chargeRecords/monthlyStatistics?chargingType={charging_type}", payload))
        by_type[charging_type] = parse_charge_stats(payload, charging_type)
    charge_months = merge_charge_stats(by_type)
    if not charge_months:
        raise SyncError("充电统计接口返回了空数据，未写入任何内容", code="empty_charge")

    # ------------------------------------------------------------ travel data
    platform = str(settings.get("platform") or "new")
    progress("读取累计里程与月度列表…", 30)
    used_platform = platform
    months_payload: dict | None = None
    aggregate_payload: dict | None = None

    def fetch_new() -> None:
        nonlocal months_payload, aggregate_payload, used_platform
        try:
            aggregate_payload = client.travel_all_aggregate()
            snapshots.append(("travel/all/aggregate", aggregate_payload))
        except LiApiError as err:
            if err.auth_expired or not err.platform_unavailable:
                if err.auth_expired:
                    raise
                # The aggregate endpoint is useful but not essential; monthly
                # totals can still provide the denominator.
                aggregate_payload = None
            else:
                raise
        months_payload = client.travel_months()
        snapshots.append(("travel/months", months_payload))
        used_platform = "new"

    def fetch_legacy() -> None:
        nonlocal months_payload, aggregate_payload, used_platform
        months_payload = client.legacy_energy_list()
        snapshots.append(("energy-cost/list", months_payload))
        try:
            aggregate_payload = client.legacy_energy_total()
            snapshots.append(("energy-cost/total", aggregate_payload))
        except LiApiError as err:
            if err.auth_expired:
                raise
            aggregate_payload = None
        used_platform = "legacy"

    if platform == "legacy":
        fetch_legacy()
    elif platform == "auto":
        try:
            fetch_new()
        except LiApiError as err:
            if err.platform_unavailable:
                fetch_legacy()
            else:
                raise
    else:
        fetch_new()

    month_rows = parse_travel_months(months_payload or {})
    aggregate = parse_travel_aggregate(aggregate_payload or {})
    aggregate["platform"] = used_platform
    aggregate["fetched_at"] = now_iso()

    months: list[dict[str, Any]] = []
    days: list[dict[str, Any]] = []
    total_months = len(month_rows)
    for index, listed in enumerate(month_rows):
        year, month = int(listed["year"]), int(listed["month"])
        pct = 38 + int(50 * (index + 1) / max(1, total_months))
        progress(f"读取 {year} 年 {month} 月里程与每日数据…", pct)
        if used_platform == "legacy":
            payload = _call_with_retry(
                lambda y=year, m=month: client.legacy_energy_monthly(y, m),
                f"{year}-{month} 里程明细",
            )
            snapshots.append((f"energy-cost/monthly/{year}/{month}", payload))
        else:
            payload = _call_with_retry(
                lambda y=year, m=month: client.travel_monthly(y, m),
                f"{year}-{month} 里程明细",
            )
            snapshots.append((f"travel/monthly/{year}/{month}", payload))
        detail = parse_travel_monthly(payload, year, month)
        # Some responses omit the summary object; keep the list row's monthly
        # totals instead of silently showing zero.
        if detail["mileage_km"] == 0 and listed.get("mileage_km"):
            detail["mileage_km"] = float(listed["mileage_km"])
        if detail["drive_kwh"] == 0 and listed.get("drive_kwh"):
            detail["drive_kwh"] = float(listed["drive_kwh"])
        if detail.get("avg_elec_energy") is None:
            detail["avg_elec_energy"] = listed.get("avg_elec_energy")
        months.append(detail)
        days.extend(detail.get("daily") or [])
        if index < total_months - 1:
            time.sleep(0.18)  # be gentle: this is an unofficial personal API

    if not month_rows and aggregate.get("total_km") is None:
        raise SyncError("未读取到任何月度里程或累计里程数据，请检查车型平台与 VIN", code="empty_travel")

    progress("整理并写入本地账本…", 93)
    return {
        "charge_months": charge_months,
        "months": [{k: v for k, v in row.items() if k != "daily"} for row in months],
        "days": days,
        "aggregate": aggregate,
        "snapshots": snapshots,
        "platform_used": used_platform,
    }


def perform_sync(db: Database, progress: Progress) -> dict[str, Any]:
    settings = db.get_settings()
    if not str(settings.get("vin") or "").strip():
        raise SyncError("请先在「设置」中填写 17 位车架号 VIN", code="missing_vin")
    result = _fetch_with_auth_retry(db, lambda client: _fetch_all(client, settings, progress), progress)

    # SOC is optional: the travel/charge sync is still valuable when the
    # password-session cookie needed by the VSS channel is missing or expired.
    progress("读取车辆当前 SOC…", 96)
    soc_result: dict[str, Any] | None = None
    soc_warning = ""
    try:
        soc_result = fetch_live_soc(db)
    except BatterySocError as err:
        soc_warning = str(err)
    except Exception as err:  # noqa: BLE001 - never fail the ledger sync for this extra read
        soc_warning = f"读取车辆 SOC 时发生异常：{type(err).__name__}"
    if soc_result:
        result["snapshots"].append(("vss/get-batch/Battery.ResidueBattery", soc_result["payload"]))

    db.replace_live_snapshot(
        result["charge_months"], result["months"], result["days"], result["snapshots"], source="live"
    )
    message = (
        f"已同步 {len(result['months'])} 个月里程、{len(result['charge_months'])} 个月充电统计"
    )
    patch: dict[str, Any] = {
        "aggregate_cache": result["aggregate"],
        "data_mode": "live",
        "last_sync_at": now_iso(),
        "last_sync_status": "success",
    }
    if soc_result:
        patch.update(battery_settings_patch(soc_result, settings))
        message += f"，当前 SOC {soc_result['soc_pct']:.1f}%"
    elif soc_warning:
        message += f"；SOC 未自动更新：{soc_warning}"
    patch["last_sync_message"] = message[:600]
    db.update_settings(patch)
    result["months_updated"] = len(result["months"])
    result["battery_soc"] = (
        {k: v for k, v in soc_result.items() if k != "payload"} if soc_result else None
    )
    result["battery_soc_warning"] = soc_warning
    return result


class SyncManager:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._run_id: int | None = None

    def start(self) -> int:
        with self._lock:
            if self._thread is not None and self._thread.is_alive() and self._run_id is not None:
                return self._run_id
            self.db.fail_stale_runs()
            run_id = self.db.start_sync()
            self._run_id = run_id
            thread = threading.Thread(target=self._worker, args=(run_id,), name="li-energy-sync", daemon=True)
            self._thread = thread
            thread.start()
            return run_id

    def _progress(self, run_id: int, step: str, pct: int) -> None:
        self.db.update_sync(run_id, step=step[:180], progress=max(0, min(100, int(pct))))

    def _worker(self, run_id: int) -> None:
        try:
            result = perform_sync(self.db, lambda step, pct: self._progress(run_id, step, pct))
            self.db.update_sync(
                run_id, status="success", step="同步完成", progress=100,
                finished_at=now_iso(), months_updated=result["months_updated"],
                message=f"已同步 {result['months_updated']} 个月里程数据",
            )
        except AuthError as err:
            # A rejected refresh token can never be recovered without a fresh
            # login. Clear the dead token so the UI stops showing "connected".
            if err.code == "reauth_required":
                clear_credentials(self.db)
            self._fail(run_id, str(err), err.code)
        except SyncError as err:
            self._fail(run_id, str(err), "sync_error")
        except LiApiError as err:
            self._fail(run_id, f"接口请求失败：{err}", "api_error")
        except Exception as err:  # noqa: BLE001 - keep UI alive with a readable failure
            self._fail(run_id, f"同步异常：{type(err).__name__}: {err}", "internal_error")

    def _fail(self, run_id: int, message: str, code: str) -> None:
        self.db.update_sync(
            run_id, status="error", step="同步失败", finished_at=now_iso(),
            message=message[:600],
        )
        self.db.update_settings({
            "last_sync_at": now_iso(), "last_sync_status": "error",
            "last_sync_message": message[:600],
        })

    def status(self, run_id: int | None = None) -> dict[str, Any] | None:
        if run_id is not None:
            return self.db.get_sync(run_id)
        if self._run_id is not None:
            return self.db.get_sync(self._run_id)
        return self.db.latest_sync()

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


def fetch_charge_details(db: Database, year: int, month: int) -> list[dict[str, Any]]:
    """Fetch and persist the charge sessions for one month (all four types)."""
    existing = db.list_sessions(year, month)
    if existing:
        return existing

    def fetch(client: LiApiClient) -> list[dict[str, Any]]:
        sessions: list[dict[str, Any]] = []
        for charging_type in (1, 2, 3, 4):
            payload = _call_with_retry(
                lambda ct=charging_type: client.charge_records_monthly(year, month, ct),
                f"{year}-{month} 充电明细（类型 {charging_type}）",
            )
            db.add_snapshot(f"chargeRecords/monthly?dt={year}-{month}&chargingType={charging_type}", payload)
            sessions.extend(parse_charge_sessions(payload, charging_type))
        sessions.sort(key=lambda r: r.get("start_time") or "", reverse=True)
        db.replace_sessions(year, month, sessions)
        return sessions

    return _fetch_with_auth_retry(db, fetch, lambda step, pct: None)
