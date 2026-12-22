"""Deterministic demo dataset built around the figures in the API notes.

It exists so a first-time user can explore the full dashboard without handing
over an account.  Demo rows are stored like live rows, while ``data_mode`` tells
the UI to show a clear "演示数据" badge; no live credential is touched.
"""

from __future__ import annotations

import calendar
import math
import random
from datetime import datetime

from .config import now_iso
from .db import Database

MILEAGE = [2186.4, 2398.7, 2550.2, 2645.8, 2402.1, 2428.4, 2376.5, 2340.0, 2420.3, 2830.4]
DRIVE_KWH = [296.3, 329.3, 342.1, 344.5, 327.2, 333.0, 335.2, 318.5, 312.7, 355.4]
CHARGE_KWH = [305.2, 337.8, 350.9, 353.6, 336.1, 341.7, 343.8, 326.9, 320.6, 364.0]
TYPE_SHARES = ((1, 0.30, 4), (2, 0.35, 6), (3, 0.15, 2), (4, 0.20, 1))


def _distribute(total: float, count: int, rng: random.Random, phase: float) -> list[float]:
    weights = [0.78 + 0.28 * math.sin(phase + i * 0.83) + 0.14 * rng.random() for i in range(count)]
    denom = sum(weights) or 1.0
    values = [round(total * w / denom, 1) for w in weights]
    residual = round(total - sum(values), 1)
    values[-1] = round(values[-1] + residual, 1)
    return values


def build_demo() -> dict:
    rng = random.Random(20261218)
    months: list[dict] = []
    days: list[dict] = []
    charges: list[dict] = []
    sessions: list[dict] = []

    for index, year_month in enumerate(range(3, 13)):
        year, month = 2026, year_month
        km_total = MILEAGE[index]
        kwh_total = DRIVE_KWH[index]
        charge_total = CHARGE_KWH[index]

        last_day = 18 if month == 12 else calendar.monthrange(year, month)[1]
        day_count = last_day
        phase = 0.5 + index * 0.41
        if month == 5:
            day_count = last_day - 1
            km_values = _distribute(km_total - 612.4, day_count, rng, phase)
            kwh_values = _distribute(kwh_total - 231.1, day_count, rng, phase + 0.9)
            position = 0
            for day in range(1, last_day + 1):
                if day == 2:
                    km, kwh = 612.4, 231.1
                else:
                    km, kwh = km_values[position], kwh_values[position]
                    position += 1
                days.append({
                    "date": f"{year}-{month:02d}-{day:02d}", "year": year, "month": month, "day": day,
                    "mileage_km": km, "elec_kwh": kwh, "fuel_l": 0.0,
                })
        else:
            km_values = _distribute(km_total, day_count, rng, phase)
            kwh_values = _distribute(kwh_total, day_count, rng, phase + 0.9)
            for day in range(1, last_day + 1):
                days.append({
                    "date": f"{year}-{month:02d}-{day:02d}", "year": year, "month": month, "day": day,
                    "mileage_km": km_values[day - 1], "elec_kwh": kwh_values[day - 1], "fuel_l": 0.0,
                })

        months.append({
            "year": year, "month": month, "mileage_km": km_total, "drive_kwh": kwh_total,
            "fuel_l": 0.0, "elec_mileage_km": km_total, "avg_elec_energy": round(kwh_total / km_total * 100, 1),
        })

        row = {
            "year": year, "month": month, "kwh": charge_total,
            "times": 0, "dc_kwh": 0.0, "ac_kwh": 0.0, "sc_kwh": 0.0, "hpc_kwh": 0.0,
            "dc_times": 0, "ac_times": 0, "sc_times": 0, "hpc_times": 0,
        }
        allocated = 0.0
        for type_index, (charging_type, share, base_times) in enumerate(TYPE_SHARES):
            prefix = {1: "dc", 2: "ac", 3: "sc", 4: "hpc"}[charging_type]
            times = base_times + ((index + type_index) % 3)
            if type_index == len(TYPE_SHARES) - 1:
                amount = round(charge_total - allocated, 1)
            else:
                amount = round(charge_total * share, 1)
                allocated += amount
            row[f"{prefix}_kwh"] = amount
            row[f"{prefix}_times"] = times
            row["times"] += times
            # split this type's energy over its session rows
            session_values = _distribute(amount, times, rng, index + type_index)
            for slot, value in enumerate(session_values):
                day = min(28, 2 + ((slot * 7 + type_index * 3 + index) % 26))
                start_hour = 6 + ((slot * 5 + type_index) % 16)
                sessions.append({
                    "id": f"demo-{year}-{month:02d}-{charging_type}-{slot}",
                    "start_time": datetime(year, month, day, start_hour, (slot * 17) % 60).astimezone().isoformat(timespec="seconds"),
                    "charging_type": charging_type,
                    "kwh": value,
                    "raw": {"startTime": "demo", "chargingType": charging_type, "chargingCapacity": value},
                })
        charges.append(row)

    sessions.sort(key=lambda r: r["start_time"], reverse=True)
    aggregate = {
        "total_km": 24578.8,
        "days": 293,
        "elec_mileage_km": 24578.8,
        "ad_mileage_km": 9360.0,
        "platform": "new",
        "fetched_at": now_iso(),
        "demo": True,
    }
    return {"months": months, "days": days, "charges": charges, "sessions": sessions, "aggregate": aggregate}


def load_demo(db: Database) -> dict:
    data = build_demo()
    db.clear_data()
    db.replace_live_snapshot(
        data["charges"], data["months"], data["days"], snapshots=[], source="demo"
    )
    by_month: dict[tuple[int, int], list[dict]] = {}
    for session in data["sessions"]:
        year, month = int(session["start_time"][:4]), int(session["start_time"][5:7])
        by_month.setdefault((year, month), []).append(session)
    for (year, month), rows in by_month.items():
        db.replace_sessions(year, month, rows)
    db.update_settings({
        "vin": "DEMO0000000000000",
        "platform": "new",
        "battery_capacity_kwh": 100.0,
        "remaining_mode": "soc",
        "soc_pct": 80.0,
        "soc_source": "manual",
        "soc_updated_at": now_iso(),
        "soc_observed_at": "",
        "remaining_kwh": 80.0,
        "manual_total_charge_kwh": "",
        "manual_total_km": "",
        "data_mode": "demo",
        "battery_updated_at": now_iso(),
        "last_sync_at": now_iso(),
        "last_sync_status": "success",
        "last_sync_message": "演示数据已载入",
        "aggregate_cache": data["aggregate"],
    })
    return {
        "months": len(data["months"]),
        "days": len(data["days"]),
        "charges": len(data["charges"]),
        "sessions": len(data["sessions"]),
    }
