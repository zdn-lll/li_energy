"""Pure calculation helpers: the requested energy formula and outlier marks."""

from __future__ import annotations

import statistics
from typing import Any, Iterable


def _round(value: float | None, digits: int = 3) -> float | None:
    return None if value is None else round(float(value), digits)


def compute_energy(
    total_charge_kwh: float | None,
    remaining_kwh: float | None,
    total_km: float | None,
) -> dict[str, Any]:
    """Compute ``(总充电量 - 车辆剩余电量) / 总公里数``.

    Returns kWh/km and the conventional kWh/100km figure.  Invalid or
    incomplete inputs return ``valid=False`` plus a readable Chinese reason
    instead of inventing a consumption number.
    """
    total_charge = float(total_charge_kwh or 0.0)
    remaining = float(remaining_kwh or 0.0)
    km = float(total_km or 0.0)

    error = ""
    if total_charge_kwh is None or total_charge <= 0:
        error = "缺少累计充电量，请先同步或填写校准值"
    elif remaining_kwh is None or remaining < 0:
        error = "缺少车辆剩余电量"
    elif total_km is None or km <= 0:
        error = "缺少累计里程，请先同步或填写校准值"

    net = total_charge - remaining
    if not error and net < 0:
        error = "累计充电量小于剩余电量，请检查数据口径或数值"

    valid = not error
    per_km = net / km if valid else None
    per_100km = per_km * 100 if per_km is not None else None
    return {
        "valid": valid,
        "error": error,
        "total_charge_kwh": _round(total_charge, 3) if total_charge_kwh is not None else None,
        "remaining_kwh": _round(remaining, 3) if remaining_kwh is not None else None,
        "total_km": _round(km, 2) if total_km is not None else None,
        "net_energy_kwh": _round(net, 3) if total_charge_kwh is not None and remaining_kwh is not None else None,
        "kwh_per_km": _round(per_km, 5),
        "kwh_per_100km": _round(per_100km, 3),
    }


def mark_outliers(days: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mark (never remove) suspicious days, as recommended by the API notes.

    A day is flagged when its displayed energy or mileage is far above the
    median.  Thresholds are intentionally conservative so normal long trips
    are not painted as errors; the 231.1 kWh day in the source notes is caught.
    """
    rows = [dict(d) for d in days]
    energy = [float(r.get("elec_kwh") or 0) for r in rows if float(r.get("elec_kwh") or 0) > 0]
    mileage = [float(r.get("mileage_km") or 0) for r in rows if float(r.get("mileage_km") or 0) > 0]
    e_med = statistics.median(energy) if len(energy) >= 5 else None
    m_med = statistics.median(mileage) if len(mileage) >= 5 else None
    e_cut = max(e_med * 3, 60.0) if e_med is not None else None
    m_cut = max(m_med * 3, 500.0) if m_med is not None else None

    for row in rows:
        reasons: list[str] = []
        e = float(row.get("elec_kwh") or 0)
        m = float(row.get("mileage_km") or 0)
        if e_cut is not None and e > e_cut:
            reasons.append("单日驱动电耗远高于中位数")
        if m_cut is not None and m > m_cut:
            reasons.append("单日里程远高于中位数")
        row["is_outlier"] = bool(reasons)
        row["outlier_reason"] = "；".join(reasons)
    return rows


def weighted_drive_consumption(months: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Official drive-energy comparison (monthly total ÷ monthly mileage)."""
    rows = list(months)
    mileage = sum(float(r.get("mileage_km") or 0) for r in rows)
    drive = sum(float(r.get("drive_kwh") or 0) for r in rows)
    return {
        "mileage_km": round(mileage, 2),
        "drive_kwh": round(drive, 2),
        "avg_drive_kwh_100km": round(drive / mileage * 100, 2) if mileage > 0 else None,
    }


def month_sort_key(row: dict[str, Any]) -> tuple[int, int]:
    return int(row.get("year") or 0), int(row.get("month") or 0)
