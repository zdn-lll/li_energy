"""Read-side assembly for the dashboard and export endpoints."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from .auth import public_connection
from .config import clean_number
from .core import compute_energy, mark_outliers, weighted_drive_consumption
from .db import Database


def mask_vin(vin: str) -> str:
    vin = str(vin or "")
    if not vin:
        return ""
    if len(vin) <= 7:
        return vin
    return f"{vin[:3]}••••{vin[-4:]}"


def _maybe_number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    return clean_number(value, 0.0)


def _aggregate(db: Database, settings: dict[str, Any]) -> dict[str, Any]:
    raw = settings.get("aggregate_cache")
    if isinstance(raw, str):
        try:
            raw = json.loads(raw) if raw else {}
        except ValueError:
            raw = {}
    return raw if isinstance(raw, dict) else {}


def _month_rows(months: list[dict], charges: list[dict]) -> list[dict[str, Any]]:
    by_key: dict[tuple[int, int], dict[str, Any]] = {}
    for row in months:
        key = (int(row["year"]), int(row["month"]))
        by_key[key] = {
            "year": key[0], "month": key[1],
            "mileage_km": round(float(row.get("mileage_km") or 0), 2),
            "drive_kwh": round(float(row.get("drive_kwh") or 0), 2),
            "fuel_l": round(float(row.get("fuel_l") or 0), 2),
            "elec_mileage_km": round(float(row.get("elec_mileage_km") or 0), 2),
            "charge_kwh": 0.0, "charge_times": 0,
            "dc_kwh": 0.0, "ac_kwh": 0.0, "sc_kwh": 0.0, "hpc_kwh": 0.0,
            "dc_times": 0, "ac_times": 0, "sc_times": 0, "hpc_times": 0,
            "has_drive": True, "source": row.get("source") or "live",
        }
    for row in charges:
        key = (int(row["year"]), int(row["month"]))
        cur = by_key.setdefault(key, {
            "year": key[0], "month": key[1], "mileage_km": 0.0, "drive_kwh": 0.0,
            "fuel_l": 0.0, "elec_mileage_km": 0.0, "charge_kwh": 0.0,
            "charge_times": 0, "dc_kwh": 0.0, "ac_kwh": 0.0, "sc_kwh": 0.0,
            "hpc_kwh": 0.0, "dc_times": 0, "ac_times": 0, "sc_times": 0, "hpc_times": 0,
            "has_drive": False, "source": row.get("source") or "live",
        })
        cur["charge_kwh"] = round(float(row.get("kwh") or 0), 2)
        cur["charge_times"] = int(row.get("times") or 0)
        cur["dc_kwh"] = round(float(row.get("dc_kwh") or 0), 2)
        cur["ac_kwh"] = round(float(row.get("ac_kwh") or 0), 2)
        cur["sc_kwh"] = round(float(row.get("sc_kwh") or 0), 2)
        cur["hpc_kwh"] = round(float(row.get("hpc_kwh") or 0), 2)
        cur["dc_times"] = int(row.get("dc_times") or 0)
        cur["ac_times"] = int(row.get("ac_times") or 0)
        cur["sc_times"] = int(row.get("sc_times") or 0)
        cur["hpc_times"] = int(row.get("hpc_times") or 0)
    out = sorted(by_key.values(), key=lambda r: (r["year"], r["month"]))
    for row in out:
        km = row["mileage_km"]
        row["charge_per_100km"] = round(row["charge_kwh"] / km * 100, 2) if km > 0 and row["charge_kwh"] > 0 else None
        row["drive_per_100km"] = (
            round(row["drive_kwh"] / km * 100, 2) if km > 0 and row["drive_kwh"] > 0 else None
        )
        row["label"] = f"{row['year']}-{row['month']:02d}"
    return out


def build_overview(db: Database) -> dict[str, Any]:
    settings = db.get_settings()
    months = db.list_months()
    charges = db.list_charge_months(descending=False)
    days_raw = db.list_days()
    aggregate = _aggregate(db, settings)
    mode = str(settings.get("data_mode") or "live")
    if mode != "demo" and not months and not charges and not days_raw:
        mode = "empty"
    if mode == "empty":
        # Empty state still reports connection/vehicle settings so the UI can
        # guide the user to sign in without a second round trip.
        mode = "empty"

    charge_sum = round(sum(float(r.get("kwh") or 0) for r in charges), 3)
    monthly_km_sum = round(sum(float(r.get("mileage_km") or 0) for r in months), 2)

    manual_charge = _maybe_number(settings.get("manual_total_charge_kwh"))
    manual_km = _maybe_number(settings.get("manual_total_km"))
    manual_remaining = _maybe_number(settings.get("remaining_kwh"))
    battery_capacity = clean_number(settings.get("battery_capacity_kwh"), 0.0)
    soc_pct = clean_number(settings.get("soc_pct"), 0.0)
    remaining_mode = str(settings.get("remaining_mode") or "soc")
    soc_source = str(settings.get("soc_source") or "manual")

    if manual_charge is not None:
        total_charge = manual_charge
        charge_source = "manual"
    elif charges:
        total_charge = charge_sum
        charge_source = "api"
    else:
        total_charge = None
        charge_source = "none"

    aggregate_km = _maybe_number(aggregate.get("total_km"))
    if manual_km is not None:
        total_km = manual_km
        km_source = "manual"
    elif aggregate_km is not None and aggregate_km > 0:
        total_km = aggregate_km
        km_source = "aggregate"
    elif monthly_km_sum > 0:
        total_km = monthly_km_sum
        km_source = "monthly_sum"
    else:
        total_km = None
        km_source = "none"

    if remaining_mode == "direct":
        if manual_remaining is not None:
            remaining = manual_remaining
            remaining_source = "direct"
        else:
            remaining = None
            remaining_source = "none"
    else:
        if battery_capacity > 0 and settings.get("soc_pct") not in (None, ""):
            remaining = round(battery_capacity * soc_pct / 100.0, 3)
            remaining_source = "api_soc_x_capacity" if soc_source == "api" else "soc_x_capacity"
        else:
            remaining = None
            remaining_source = "none"

    metrics = compute_energy(total_charge, remaining, total_km)
    metric_source = {"charge": charge_source, "remaining": remaining_source, "km": km_source}

    monthly = _month_rows(months, charges)
    days = mark_outliers(days_raw)
    drive = weighted_drive_consumption(months)
    first_month = monthly[0]["label"] if monthly else ""
    last_month = monthly[-1]["label"] if monthly else ""

    vin = str(settings.get("vin") or "")
    return {
        "mode": mode,
        "vehicle": {
            "vin_masked": "DEMO •••• 0000" if mode == "demo" else mask_vin(vin),
            "platform": settings.get("platform") or "new",
            "battery_capacity_kwh": round(battery_capacity, 2),
            "soc_pct": round(soc_pct, 1),
            "remaining_mode": remaining_mode,
            "remaining_kwh": round(remaining, 2) if remaining is not None else None,
            "manual_total_charge_kwh": manual_charge,
            "manual_total_km": manual_km,
        },
        "connection": public_connection(db),
        "metrics": {**metrics, "sources": metric_source},
        "components": {
            "api_charge_kwh": charge_sum,
            "api_monthly_km": monthly_km_sum,
            "aggregate_km": aggregate_km,
            "aggregate_days": aggregate.get("days"),
            "aggregate_elec_km": aggregate.get("elec_mileage_km"),
            "aggregate_ad_km": aggregate.get("ad_mileage_km"),
            "charge_months": len(charges),
            "mileage_months": len(months),
            "daily_days": len(days),
            "charge_times": sum(int(r.get("times") or 0) for r in charges),
        },
        "official": drive,
        "delta_vs_drive": (
            round(metrics["kwh_per_100km"] - drive["avg_drive_kwh_100km"], 2)
            if metrics["valid"] and drive["avg_drive_kwh_100km"] is not None else None
        ),
        "period": {
            "first_month": first_month,
            "last_month": last_month,
            "month_count": len(monthly),
            "day_count": len(days),
        },
        "battery": {
            "capacity_kwh": round(battery_capacity, 2),
            "soc_pct": round(soc_pct, 1),
            "remaining_kwh": round(remaining, 2) if remaining is not None else None,
            "mode": remaining_mode,
            "soc_source": soc_source,
            "soc_updated_at": settings.get("soc_updated_at") or "",
            "soc_observed_at": settings.get("soc_observed_at") or "",
            "updated_at": settings.get("battery_updated_at") or "",
        },
        "monthly": monthly,
        "daily": days,
        "outlier_count": sum(1 for d in days if d.get("is_outlier")),
        "data_quality": {
            "has_charge": bool(charges),
            "has_mileage": bool(months) or aggregate_km is not None,
            "has_daily": bool(days),
            "demo": mode == "demo",
            "mode": mode,
            "last_sync_at": settings.get("last_sync_at") or "",
            "last_sync_status": settings.get("last_sync_status") or "",
            "last_sync_message": settings.get("last_sync_message") or "",
        },
    }


def settings_view(db: Database) -> dict[str, Any]:
    settings = db.get_settings()
    return {
        "settings": {
            "vin": settings.get("vin") or "",
            "platform": settings.get("platform") or "new",
            "app_version": settings.get("app_version") or "",
            "login_identity": settings.get("login_identity") or "",
            "battery_capacity_kwh": clean_number(settings.get("battery_capacity_kwh"), 0.0),
            "remaining_mode": settings.get("remaining_mode") or "soc",
            "soc_pct": clean_number(settings.get("soc_pct"), 0.0),
            "soc_source": settings.get("soc_source") or "manual",
            "soc_updated_at": settings.get("soc_updated_at") or "",
            "soc_observed_at": settings.get("soc_observed_at") or "",
            "remaining_kwh": clean_number(settings.get("remaining_kwh"), 0.0),
            "manual_total_charge_kwh": settings.get("manual_total_charge_kwh", ""),
            "manual_total_km": settings.get("manual_total_km", ""),
            "battery_updated_at": settings.get("battery_updated_at") or "",
        },
        "connection": public_connection(db),
        "data_quality": {
            "mode": settings.get("data_mode") or "live",
            "last_sync_at": settings.get("last_sync_at") or "",
            "last_sync_status": settings.get("last_sync_status") or "",
            "last_sync_message": settings.get("last_sync_message") or "",
        },
        "snapshots": db.latest_snapshots(12),
        "snapshot_count": db.snapshot_count(),
    }


def monthly_csv(db: Database) -> bytes:
    rows = build_overview(db)["monthly"]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "月份", "里程(km)", "充电量(kWh)", "充电次数", "驱动耗电(kWh)",
        "驱动电耗(kWh/100km)", "百公里充电量(kWh/100km)", "直流快充(kWh)",
        "交流慢充(kWh)", "5C超充(kWh)", "理想超充(kWh)",
    ])
    for row in rows:
        writer.writerow([
            row["label"], row["mileage_km"], row["charge_kwh"], row["charge_times"],
            row["drive_kwh"], row["drive_per_100km"] if row["drive_per_100km"] is not None else "",
            row["charge_per_100km"] if row["charge_per_100km"] is not None else "",
            row["dc_kwh"], row["ac_kwh"], row["sc_kwh"], row["hpc_kwh"],
        ])
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def data_source_view(db: Database) -> dict[str, Any]:
    settings = db.get_settings()
    return {
        "data_quality": {
            "mode": settings.get("data_mode") or "live",
            "last_sync_at": settings.get("last_sync_at") or "",
            "last_sync_status": settings.get("last_sync_status") or "",
            "last_sync_message": settings.get("last_sync_message") or "",
        },
        "connection": public_connection(db),
        "snapshots": db.latest_snapshots(20),
        "snapshot_count": db.snapshot_count(),
        "aggregate": _aggregate(db, settings),
    }
