"""Defensive parsers for Li Auto travel / charging responses.

Field names are taken from the API notes and from the ha-lixiang reference.
The upstream API is unofficial, so every parser tolerates aliases, wrappers and
dirty scalar values; unknown fields are ignored instead of breaking a sync.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from typing import Any, Iterable

from .config import clean_number

CHARGE_TYPES = {
    1: "dc",
    2: "ac",
    3: "sc",
    4: "hpc",
}

TRAVEL_KEYS = (
    "travelMileage", "travelMil", "mileage", "totalMileage", "monthMileage",
    "travelMileageKm", "mileageKm", "totalMileageKm", "distanceKm", "distance", "km",
)
DRIVE_KEYS = (
    "elecEnergy", "elecKwh", "elecEnergyKwh", "driveKwh", "driveEnergy",
    "electricityConsumption", "energyKwh",
)
AVG_KEYS = (
    "avgElecEnergy", "avgElecEnergyPer100km", "avgElecKwh100km",
    "elecEnergyPer100km", "elecEnergyAvg", "avgEnergy",
)
FUEL_KEYS = ("fuelConsumption", "fuelL", "fuel", "oilConsumption")
ELEC_MILEAGE_KEYS = ("elecMileage", "elecMil", "pureElectricMileage", "electricMileage")
DATE_KEYS = ("date", "day", "dt", "statDate", "travelDate")
DAILY_LIST_KEYS = ("dailyList", "daily", "dayList", "travelDailyList", "dailyData", "list", "records")


def _first_present(obj: dict[str, Any], keys: Iterable[str]) -> Any:
    for key in keys:
        if key in obj and obj[key] not in (None, ""):
            return obj[key]
    return None


def _first_number(obj: dict[str, Any], keys: Iterable[str]) -> float | None:
    for key in keys:
        if key in obj and obj[key] not in (None, ""):
            value = obj[key]
            if isinstance(value, (int, float)):
                return float(value)
            try:
                return float(str(value).replace(",", "").strip())
            except (TypeError, ValueError):
                continue
    return None


def _unwrap(payload: Any) -> Any:
    if isinstance(payload, dict):
        for key in ("data", "result", "body"):
            if key in payload and payload[key] is not None:
                return payload[key]
    return payload


def _year_month(obj: dict[str, Any]) -> tuple[int, int] | None:
    try:
        year = int(obj.get("year")) if obj.get("year") not in (None, "") else 0
        month = int(obj.get("month")) if obj.get("month") not in (None, "") else 0
        if year > 1900 and 1 <= month <= 12:
            return year, month
    except (TypeError, ValueError):
        pass
    text = str(_first_present(obj, ("dt", "monthKey", "monthStr", "date", "day", "ym")) or "")
    match = re.search(r"(20\d{2})[-/年]?(\d{1,2})", text)
    if match:
        year, month = int(match.group(1)), int(match.group(2))
        if 1 <= month <= 12:
            return year, month
    return None


def _as_records(value: Any, keys: Iterable[str]) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [x for x in value if isinstance(x, dict)]
    if isinstance(value, dict):
        for key in keys:
            inner = value.get(key)
            if isinstance(inner, list):
                return [x for x in inner if isinstance(x, dict)]
        # Sometimes the provider keys months/days by date string, e.g.
        # {"2026-12": {"chargingCapacity": ...}}. Turn the key into a `dt`
        # field when the value itself has no year/month.
        dict_values = [x for x in value.values() if isinstance(x, dict)]
        if dict_values and all(len(x) < 30 for x in dict_values):
            out: list[dict[str, Any]] = []
            for key, item in value.items():
                if not isinstance(item, dict):
                    continue
                row = dict(item)
                if not any(k in row for k in ("year", "month", "dt", "monthKey", "date")):
                    row["dt"] = str(key)
                out.append(row)
            return out
    return []


def _daily_records(data: dict[str, Any]) -> list[dict[str, Any]]:
    for key in DAILY_LIST_KEYS:
        if isinstance(data.get(key), list):
            return [x for x in data[key] if isinstance(x, dict)]
    return []


def _flatten_year_groups(data: Any) -> list[dict[str, Any]]:
    """Flatten the real /travel/months shape:

    {"yearEnergyList": [{"year": 2026, "monthlyEnergyList": [{"month": 12,
      "travelMil": "1543.2"}, ...]}]}

    The monthly child rows only carry the month number, so the year must be
    copied down before the common month parser can see them.
    """
    groups: list[Any] = []
    if isinstance(data, dict):
        for key in ("yearEnergyList", "yearList", "years"):
            if isinstance(data.get(key), list):
                groups = data[key]
                break
    elif isinstance(data, list):
        groups = data
    out: list[dict[str, Any]] = []
    for group in groups:
        if not isinstance(group, dict):
            continue
        months = None
        for key in ("monthlyEnergyList", "monthlyList", "monthList", "months"):
            if isinstance(group.get(key), list):
                months = group[key]
                break
        if not isinstance(months, list):
            continue
        for item in months:
            if not isinstance(item, dict):
                continue
            row = dict(item)
            if group.get("year") not in (None, "") and "year" not in row:
                row["year"] = group["year"]
            out.append(row)
    return out


def parse_travel_months(payload: Any) -> list[dict[str, Any]]:
    data = _unwrap(payload)
    records = _flatten_year_groups(data)
    if not records:
        records = _as_records(data, ("monthList", "months", "list", "records", "items", "monthlyList"))
    out: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()
    for item in records:
        ym = _year_month(item)
        if not ym or ym in seen:
            continue
        seen.add(ym)
        out.append({
            "year": ym[0],
            "month": ym[1],
            "mileage_km": _first_number(item, TRAVEL_KEYS) or 0.0,
            "drive_kwh": _first_number(item, DRIVE_KEYS) or 0.0,
            "avg_elec_energy": _first_number(item, AVG_KEYS),
            "fuel_l": _first_number(item, FUEL_KEYS) or 0.0,
            "elec_mileage_km": _first_number(item, ELEC_MILEAGE_KEYS) or 0.0,
        })
    out.sort(key=lambda r: (r["year"], r["month"]))
    return out


def _day_date(item: dict[str, Any], year: int, month: int) -> tuple[int, int, int] | None:
    day = item.get("dayOfMonth") or item.get("day") or item.get("d")
    if day not in (None, ""):
        try:
            d = int(day)
            if 1 <= d <= 31:
                return year, month, d
        except (TypeError, ValueError):
            pass
    text = str(_first_present(item, DATE_KEYS) or "")
    match = re.search(r"(20\d{2})[-/](\d{1,2})[-/](\d{1,2})", text)
    if match:
        return int(match.group(1)), int(match.group(2)), int(match.group(3))
    return None


def parse_travel_monthly(payload: Any, year: int, month: int) -> dict[str, Any]:
    data = _unwrap(payload)
    if not isinstance(data, dict):
        data = {}
    summary = data.get("summary") if isinstance(data.get("summary"), dict) else {}
    merged_for_scalars = {**data, **(summary or {})}

    raw_daily = _daily_records(data)
    daily: list[dict[str, Any]] = []
    for item in raw_daily:
        date_info = _day_date(item, year, month)
        if not date_info:
            continue
        y, m, d = date_info
        daily.append({
            "date": f"{y:04d}-{m:02d}-{d:02d}",
            "year": y,
            "month": m,
            "day": d,
            "mileage_km": _first_number(item, TRAVEL_KEYS) or 0.0,
            "elec_kwh": _first_number(item, DRIVE_KEYS) or 0.0,
            "fuel_l": _first_number(item, FUEL_KEYS) or 0.0,
        })
    daily.sort(key=lambda r: r["date"])

    mileage = _first_number(merged_for_scalars, TRAVEL_KEYS)
    drive = _first_number(merged_for_scalars, DRIVE_KEYS)
    if mileage is None:
        mileage = sum(d["mileage_km"] for d in daily)
    if drive is None:
        drive = sum(d["elec_kwh"] for d in daily)

    return {
        "year": year,
        "month": month,
        "mileage_km": float(mileage or 0.0),
        "drive_kwh": float(drive or 0.0),
        "avg_elec_energy": _first_number(merged_for_scalars, AVG_KEYS),
        "fuel_l": _first_number(merged_for_scalars, FUEL_KEYS) or 0.0,
        "elec_mileage_km": _first_number(merged_for_scalars, ELEC_MILEAGE_KEYS) or 0.0,
        "summary_from_api": _first_number(merged_for_scalars, DRIVE_KEYS) is not None,
        "daily": daily,
    }


def _recursive_value(obj: Any, keys: Iterable[str], depth: int = 0, max_depth: int = 4) -> float | None:
    """Breadth-first lookup, skipping lists so daily/monthly arrays aren't used."""
    if depth > max_depth:
        return None
    if isinstance(obj, dict):
        value = _first_number(obj, keys)
        if value is not None:
            return value
        # Prefer likely aggregate containers before arbitrary nested objects.
        preferred = ("aggregate", "summary", "total", "overview", "statistics", "travelSummary", "data")
        for name in preferred:
            if name in obj:
                found = _recursive_value(obj[name], keys, depth + 1, max_depth)
                if found is not None:
                    return found
        for name, child in obj.items():
            if name in preferred or isinstance(child, list):
                continue
            found = _recursive_value(child, keys, depth + 1, max_depth)
            if found is not None:
                return found
    return None


def parse_travel_aggregate(payload: Any) -> dict[str, Any]:
    data = _unwrap(payload)
    if not isinstance(data, dict):
        data = {}
    # Avoid mistaking "total mileage" inside a nested monthly list.
    total_km = _recursive_value(data, (
        "travelMileage", "totalMileage", "allMileage", "totalTravelMileage",
        "accumulatedMileage", "mileageTotal", "statMileage", "totalKm", "mileage",
    ))
    days = _recursive_value(data, (
        "companionDays", "travelDays", "totalDays", "days", "day", "driveDays", "daysCount",
    ))
    elec_km = _recursive_value(data, ("elecMileage", "pureElectricMileage", "electricMileage"))
    ad_km = _recursive_value(data, ("adMileage", "assistedDrivingMileage", "noaMileage"))
    return {
        "total_km": float(total_km) if total_km is not None else None,
        "days": int(days) if days is not None else None,
        "elec_mileage_km": float(elec_km) if elec_km is not None else None,
        "ad_mileage_km": float(ad_km) if ad_km is not None else None,
        "found": total_km is not None,
    }


def parse_charge_stats(payload: Any, charging_type: int) -> list[dict[str, Any]]:
    data = _unwrap(payload)
    records = _as_records(data, ("list", "records", "items", "monthList", "monthlyList", "monthlyStatistics"))
    if not records and isinstance(data, dict):
        # Some deployments return a single object.
        if _year_month(data):
            records = [data]
    out: list[dict[str, Any]] = []
    for item in records:
        ym = _year_month(item)
        if not ym:
            continue
        kwh = _first_number(item, ("chargingCapacity", "chargingKwh", "kwh", "electricity", "energy"))
        times = _first_number(item, ("chargingTimes", "times", "count", "chargingCount"))
        out.append({
            "year": ym[0], "month": ym[1],
            "kwh": float(kwh or 0.0), "times": int(times or 0),
            "charging_type": int(charging_type),
        })
    out.sort(key=lambda r: (r["year"], r["month"]))
    return out


def merge_charge_stats(by_type: dict[int, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    merged: dict[tuple[int, int], dict[str, Any]] = {}
    for charging_type, rows in by_type.items():
        prefix = CHARGE_TYPES.get(int(charging_type))
        if not prefix:
            continue
        for row in rows:
            key = (int(row["year"]), int(row["month"]))
            cur = merged.setdefault(key, {
                "year": key[0], "month": key[1], "kwh": 0.0, "times": 0,
                "dc_kwh": 0.0, "ac_kwh": 0.0, "sc_kwh": 0.0, "hpc_kwh": 0.0,
                "dc_times": 0, "ac_times": 0, "sc_times": 0, "hpc_times": 0,
            })
            cur["kwh"] += float(row.get("kwh") or 0)
            cur["times"] += int(row.get("times") or 0)
            cur[f"{prefix}_kwh"] += float(row.get("kwh") or 0)
            cur[f"{prefix}_times"] += int(row.get("times") or 0)
    out = list(merged.values())
    out.sort(key=lambda r: (r["year"], r["month"]))
    for row in out:
        for key in ("kwh", "dc_kwh", "ac_kwh", "sc_kwh", "hpc_kwh"):
            row[key] = round(float(row[key]), 3)
    return out


def normalize_start_time(value: Any) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, (int, float)) or (isinstance(value, str) and value.strip().isdigit()):
        number = float(value)
        if number > 1e12:
            number /= 1000.0
        try:
            return datetime.fromtimestamp(number).astimezone().isoformat(timespec="seconds")
        except (OverflowError, OSError, ValueError):
            return str(value)
    return str(value)


def parse_charge_sessions(payload: Any, charging_type: int) -> list[dict[str, Any]]:
    data = _unwrap(payload)
    records = _as_records(data, ("list", "records", "items", "recordList", "chargeRecords", "chargingList", "chargeList"))
    if isinstance(data, list):
        records = [x for x in data if isinstance(x, dict)]
    out: list[dict[str, Any]] = []
    for item in records:
        kwh = _first_number(item, ("chargingCapacity", "chargingKwh", "kwh", "electricity", "energy"))
        if kwh is None:
            continue
        raw_type = item.get("chargingType")
        try:
            ct = int(raw_type) if raw_type not in (None, "") else int(charging_type)
        except (TypeError, ValueError):
            ct = int(charging_type)
        start = normalize_start_time(
            _first_present(item, ("startTime", "chargeStartTime", "startAt", "beginTime", "createTime"))
        )
        basis = json.dumps(item, ensure_ascii=False, sort_keys=True)
        rid = str(
            _first_present(item, ("id", "recordId", "chargeRecordId", "orderId", "sessionId"))
            or hashlib.sha1(f"{start}|{ct}|{kwh}|{basis[:400]}".encode()).hexdigest()[:24]
        )
        out.append({
            "id": rid,
            "start_time": start,
            "charging_type": ct,
            "kwh": float(kwh),
            "raw": item,
        })
    return out


def parse_daily_csv(text: str) -> list[dict[str, Any]]:
    """Parse date,mileage,elecEnergy CSV with Chinese or English headers."""
    import csv
    import io

    cleaned = text.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(cleaned))
    if not reader.fieldnames:
        return []
    aliases = {
        "date": ("date", "日期", "day", "时间"),
        "mileage": ("mileage", "mileage_km", "里程", "行驶里程", "里程(km)", "km"),
        "elec": ("elecEnergy", "elec_kwh", "elecEnergy_kwh", "耗电", "电耗", "电耗(kWh)", "kwh"),
        "fuel": ("fuelConsumption", "fuel_l", "油耗", "油耗(L)"),
    }
    headers = {name.strip(): name for name in reader.fieldnames}
    mapping: dict[str, str] = {}
    for target, names in aliases.items():
        for name in names:
            if name in headers:
                mapping[target] = headers[name]
                break
    if "date" not in mapping or "mileage" not in mapping:
        raise ValueError("CSV 需要包含 date/日期 与 mileage/里程 两列")
    out: list[dict[str, Any]] = []
    for index, row in enumerate(reader, start=2):
        raw_date = str(row.get(mapping["date"], "")).strip()
        if not raw_date:
            continue
        match = re.search(r"(20\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})", raw_date)
        if match:
            year, month, day = (int(x) for x in match.groups())
        else:
            try:
                parsed = datetime.strptime(raw_date[:10], "%Y%m%d")
                year, month, day = parsed.year, parsed.month, parsed.day
            except ValueError as err:
                raise ValueError(f"第 {index} 行日期无法识别：{raw_date}") from err
        out.append({
            "date": f"{year:04d}-{month:02d}-{day:02d}",
            "year": year, "month": month, "day": day,
            "mileage_km": clean_number(row.get(mapping["mileage"]), 0.0),
            "elec_kwh": clean_number(row.get(mapping.get("elec", "")), 0.0),
            "fuel_l": clean_number(row.get(mapping.get("fuel", "")), 0.0),
        })
    return out


def raw_size(payload: Any) -> int:
    try:
        return len(json.dumps(payload, ensure_ascii=False))
    except (TypeError, ValueError):
        return 0
