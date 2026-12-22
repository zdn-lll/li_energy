"""Runtime paths, defaults and small settings helpers."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("LI_ENERGY_DATA_DIR", ROOT / "data"))
DB_PATH = DATA_DIR / "li_energy.sqlite3"
VAULT_KEY_PATH = DATA_DIR / ".vault.key"
STATIC_DIR = Path(__file__).resolve().parent / "static"

# A version pair copied from the working open-source reference (ha-lixiang).
# The Li Auto server verifies that the version segment in the HMAC payload and
# the X-CHJ-APP-Version header are identical.  Keep them configurable because
# the App version can change without notice.
DEFAULT_APP_VERSION = "8.25.4-10463"
DEFAULT_PLATFORM = "new"
DEFAULT_REMAINING_MODE = "soc"


DEFAULT_SETTINGS: dict[str, Any] = {
    "vin": "",
    "platform": DEFAULT_PLATFORM,
    "app_version": DEFAULT_APP_VERSION,
    "battery_capacity_kwh": 0.0,
    "remaining_mode": DEFAULT_REMAINING_MODE,
    "soc_pct": 0.0,
    "soc_source": "",
    "soc_updated_at": "",
    "soc_observed_at": "",
    "remaining_kwh": 0.0,
    "manual_total_charge_kwh": "",
    "manual_total_km": "",
    "account_label": "",
    "login_xdev": "",
    "login_identity": "",
    "data_mode": "live",
    "battery_updated_at": "",
    "last_sync_at": "",
    "last_sync_status": "",
    "last_sync_message": "",
    "aggregate_cache": "",
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def clean_number(value: Any, default: float = 0.0) -> float:
    """Coerce API/user numeric values without ever raising on dirty data."""
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return default
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return default
