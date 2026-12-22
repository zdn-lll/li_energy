"""SQLite persistence for settings, snapshots and normalized vehicle history."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator

from .config import DB_PATH, DEFAULT_SETTINGS, now_iso
from .vault import Vault

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS secrets (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS months (
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    mileage_km REAL NOT NULL DEFAULT 0,
    drive_kwh REAL NOT NULL DEFAULT 0,
    fuel_l REAL NOT NULL DEFAULT 0,
    elec_mileage_km REAL NOT NULL DEFAULT 0,
    avg_elec_energy REAL,
    source TEXT NOT NULL DEFAULT 'live',
    synced_at TEXT NOT NULL,
    PRIMARY KEY (year, month)
);
CREATE TABLE IF NOT EXISTS days (
    date TEXT PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day INTEGER NOT NULL,
    mileage_km REAL NOT NULL DEFAULT 0,
    elec_kwh REAL NOT NULL DEFAULT 0,
    fuel_l REAL NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'live',
    synced_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_days_month ON days(year, month);
CREATE TABLE IF NOT EXISTS charge_months (
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    kwh REAL NOT NULL DEFAULT 0,
    times INTEGER NOT NULL DEFAULT 0,
    dc_kwh REAL NOT NULL DEFAULT 0,
    ac_kwh REAL NOT NULL DEFAULT 0,
    sc_kwh REAL NOT NULL DEFAULT 0,
    hpc_kwh REAL NOT NULL DEFAULT 0,
    dc_times INTEGER NOT NULL DEFAULT 0,
    ac_times INTEGER NOT NULL DEFAULT 0,
    sc_times INTEGER NOT NULL DEFAULT 0,
    hpc_times INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'live',
    synced_at TEXT NOT NULL,
    PRIMARY KEY (year, month)
);
CREATE TABLE IF NOT EXISTS charge_sessions (
    id TEXT PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    start_time TEXT NOT NULL,
    charging_type INTEGER NOT NULL DEFAULT 0,
    kwh REAL NOT NULL DEFAULT 0,
    raw_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_month ON charge_sessions(year, month);
CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fetched_at TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    raw_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sync_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    step TEXT NOT NULL DEFAULT '',
    progress INTEGER NOT NULL DEFAULT 0,
    message TEXT NOT NULL DEFAULT '',
    months_updated INTEGER NOT NULL DEFAULT 0
);
"""


class Database:
    def __init__(self, path: Path | str = DB_PATH) -> None:
        self.path = str(path)
        self.vault = Vault()
        self.init()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=30, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Short-lived read connection; commits and always closes on Windows."""
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self) -> None:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.executescript(SCHEMA)
            conn.commit()

    # ------------------------------------------------------------------ settings
    def get_settings(self) -> dict[str, Any]:
        result = dict(DEFAULT_SETTINGS)
        with self.connection() as conn:
            for row in conn.execute("SELECT key, value FROM settings"):
                try:
                    result[row["key"]] = json.loads(row["value"])
                except (TypeError, ValueError):
                    result[row["key"]] = row["value"]
        return result

    def update_settings(self, patch: dict[str, Any]) -> None:
        if not patch:
            return
        stamp = now_iso()
        with self.transaction() as conn:
            for key, value in patch.items():
                conn.execute(
                    "INSERT INTO settings(key, value, updated_at) VALUES(?,?,?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                    (key, json.dumps(value, ensure_ascii=False), stamp),
                )

    # ------------------------------------------------------------------ secrets
    def load_secrets(self) -> dict[str, Any]:
        with self.connection() as conn:
            row = conn.execute("SELECT blob FROM secrets WHERE id=1").fetchone()
        return self.vault.decrypt(row["blob"]) if row else {}

    def save_secrets(self, secrets: dict[str, Any]) -> None:
        blob = self.vault.encrypt(secrets)
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO secrets(id, blob, updated_at) VALUES(1,?,?) "
                "ON CONFLICT(id) DO UPDATE SET blob=excluded.blob, updated_at=excluded.updated_at",
                (blob, now_iso()),
            )

    def update_secrets(self, patch: dict[str, Any] | None = None, delete: Iterable[str] = ()) -> dict[str, Any]:
        current = self.load_secrets()
        current.update(patch or {})
        for key in delete:
            current.pop(key, None)
        self.save_secrets(current)
        return current

    # ------------------------------------------------------------------ sync runs
    def start_sync(self) -> int:
        with self.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO sync_runs(started_at,status,step,progress) VALUES(?,?,?,0)",
                (now_iso(), "running", "准备同步"),
            )
            return int(cur.lastrowid)

    def update_sync(self, run_id: int, **fields: Any) -> None:
        allowed = {"status", "step", "progress", "message", "months_updated", "finished_at"}
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            return
        sets = ", ".join(f"{k}=?" for k in fields)
        vals = list(fields.values()) + [run_id]
        with self.transaction() as conn:
            conn.execute(f"UPDATE sync_runs SET {sets} WHERE id=?", vals)

    def get_sync(self, run_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM sync_runs WHERE id=?", (run_id,)).fetchone()
        return dict(row) if row else None

    def latest_sync(self) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM sync_runs ORDER BY id DESC LIMIT 1").fetchone()
        return dict(row) if row else None

    def running_sync(self) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM sync_runs WHERE status='running' ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row else None

    def fail_stale_runs(self) -> None:
        with self.transaction() as conn:
            conn.execute(
                "UPDATE sync_runs SET status='error', finished_at=?, "
                "message='服务在同步期间退出，请重新同步' WHERE status='running'",
                (now_iso(),),
            )

    # ------------------------------------------------------------------ snapshots
    def add_snapshot(self, endpoint: str, payload: Any) -> None:
        try:
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError):
            raw = json.dumps(str(payload), ensure_ascii=False)
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO snapshots(fetched_at, endpoint, raw_json) VALUES(?,?,?)",
                (now_iso(), endpoint, raw),
            )
            conn.execute(
                "DELETE FROM snapshots WHERE id NOT IN "
                "(SELECT id FROM snapshots ORDER BY id DESC LIMIT 160)"
            )

    # ------------------------------------------------------------------ energy data
    def replace_charge_months(self, rows: Iterable[dict[str, Any]], source: str = "live") -> None:
        stamp = now_iso()
        with self.transaction() as conn:
            if source != "demo":
                # A successful live import replaces demo data completely.
                conn.execute("DELETE FROM charge_months")
            elif source == "demo":
                conn.execute("DELETE FROM charge_months WHERE source='demo'")
            for row in rows:
                conn.execute(
                    """INSERT INTO charge_months(
                           year,month,kwh,times,dc_kwh,ac_kwh,sc_kwh,hpc_kwh,
                           dc_times,ac_times,sc_times,hpc_times,source,synced_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(year,month) DO UPDATE SET
                           kwh=excluded.kwh, times=excluded.times,
                           dc_kwh=excluded.dc_kwh, ac_kwh=excluded.ac_kwh,
                           sc_kwh=excluded.sc_kwh, hpc_kwh=excluded.hpc_kwh,
                           dc_times=excluded.dc_times, ac_times=excluded.ac_times,
                           sc_times=excluded.sc_times, hpc_times=excluded.hpc_times,
                           source=excluded.source, synced_at=excluded.synced_at""",
                    (
                        int(row.get("year") or 0), int(row.get("month") or 0),
                        float(row.get("kwh") or 0), int(row.get("times") or 0),
                        float(row.get("dc_kwh") or 0), float(row.get("ac_kwh") or 0),
                        float(row.get("sc_kwh") or 0), float(row.get("hpc_kwh") or 0),
                        int(row.get("dc_times") or 0), int(row.get("ac_times") or 0),
                        int(row.get("sc_times") or 0), int(row.get("hpc_times") or 0),
                        source, stamp,
                    ),
                )

    def replace_travel_months(
        self,
        months: Iterable[dict[str, Any]],
        days: Iterable[dict[str, Any]],
        source: str = "live",
    ) -> None:
        stamp = now_iso()
        with self.transaction() as conn:
            if source == "demo":
                conn.execute("DELETE FROM months")
                conn.execute("DELETE FROM days")
            else:
                conn.execute("DELETE FROM months WHERE source='demo'")
                conn.execute("DELETE FROM days WHERE source='demo'")
                # A full live sync is authoritative for the fetched period.
                conn.execute("DELETE FROM months")
                conn.execute("DELETE FROM days")
            for row in months:
                conn.execute(
                    """INSERT INTO months(year,month,mileage_km,drive_kwh,fuel_l,
                           elec_mileage_km,avg_elec_energy,source,synced_at)
                       VALUES(?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(year,month) DO UPDATE SET
                           mileage_km=excluded.mileage_km, drive_kwh=excluded.drive_kwh,
                           fuel_l=excluded.fuel_l, elec_mileage_km=excluded.elec_mileage_km,
                           avg_elec_energy=excluded.avg_elec_energy,
                           source=excluded.source, synced_at=excluded.synced_at""",
                    (
                        int(row.get("year") or 0), int(row.get("month") or 0),
                        float(row.get("mileage_km") or 0), float(row.get("drive_kwh") or 0),
                        float(row.get("fuel_l") or 0), float(row.get("elec_mileage_km") or 0),
                        row.get("avg_elec_energy"), source, stamp,
                    ),
                )
            for row in days:
                conn.execute(
                    """INSERT INTO days(date,year,month,day,mileage_km,elec_kwh,
                           fuel_l,source,synced_at) VALUES(?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(date) DO UPDATE SET
                           year=excluded.year, month=excluded.month, day=excluded.day,
                           mileage_km=excluded.mileage_km, elec_kwh=excluded.elec_kwh,
                           fuel_l=excluded.fuel_l, source=excluded.source,
                           synced_at=excluded.synced_at""",
                    (
                        row["date"], int(row.get("year") or 0), int(row.get("month") or 0),
                        int(row.get("day") or 0), float(row.get("mileage_km") or 0),
                        float(row.get("elec_kwh") or 0), float(row.get("fuel_l") or 0),
                        source, stamp,
                    ),
                )

    def replace_days_from_import(self, days: Iterable[dict[str, Any]]) -> int:
        """Import daily rows, then fill month totals only when a month is missing."""
        stamp = now_iso()
        rows = list(days)
        count = 0
        with self.transaction() as conn:
            for row in rows:
                conn.execute(
                    """INSERT INTO days(date,year,month,day,mileage_km,elec_kwh,
                           fuel_l,source,synced_at) VALUES(?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(date) DO UPDATE SET
                           mileage_km=excluded.mileage_km, elec_kwh=excluded.elec_kwh,
                           fuel_l=excluded.fuel_l, source=excluded.source,
                           synced_at=excluded.synced_at""",
                    (
                        row["date"], int(row["year"]), int(row["month"]), int(row["day"]),
                        float(row.get("mileage_km") or 0), float(row.get("elec_kwh") or 0),
                        float(row.get("fuel_l") or 0), "csv", stamp,
                    ),
                )
                count += 1
            months = conn.execute(
                "SELECT year,month,SUM(mileage_km) km,SUM(elec_kwh) kwh,"
                "SUM(fuel_l) fuel FROM days GROUP BY year,month"
            ).fetchall()
            for m in months:
                exists = conn.execute(
                    "SELECT 1 FROM months WHERE year=? AND month=?",
                    (m["year"], m["month"]),
                ).fetchone()
                if exists:
                    continue
                conn.execute(
                    "INSERT INTO months(year,month,mileage_km,drive_kwh,fuel_l,"
                    "elec_mileage_km,avg_elec_energy,source,synced_at) "
                    "VALUES(?,?,?,?,?,0,NULL,'csv',?)",
                    (m["year"], m["month"], m["km"], m["kwh"], m["fuel"], stamp),
                )
        return count

    def replace_sessions(self, year: int, month: int, rows: Iterable[dict[str, Any]]) -> None:
        stamp = now_iso()
        with self.transaction() as conn:
            conn.execute("DELETE FROM charge_sessions WHERE year=? AND month=?", (year, month))
            for row in rows:
                raw = json.dumps(row.get("raw") or row, ensure_ascii=False, separators=(",", ":"))
                conn.execute(
                    "INSERT OR REPLACE INTO charge_sessions(id,year,month,start_time,"
                    "charging_type,kwh,raw_json,fetched_at) VALUES(?,?,?,?,?,?,?,?)",
                    (
                        str(row.get("id") or f"{year}-{month}-{row.get('start_time')}-{row.get('kwh')}"),
                        int(year), int(month), str(row.get("start_time") or ""),
                        int(row.get("charging_type") or 0), float(row.get("kwh") or 0),
                        raw, stamp,
                    ),
                )

    def replace_live_snapshot(
        self,
        charge_months: Iterable[dict[str, Any]],
        months: Iterable[dict[str, Any]],
        days: Iterable[dict[str, Any]],
        snapshots: Iterable[tuple[str, Any]],
        source: str = "live",
    ) -> None:
        """Atomically replace a full live dataset after all requests succeeded."""
        stamp = now_iso()
        with self.transaction() as conn:
            for table in ("charge_months", "months", "days", "charge_sessions"):
                conn.execute(f"DELETE FROM {table}")
            for row in charge_months:
                conn.execute(
                    """INSERT INTO charge_months(
                           year,month,kwh,times,dc_kwh,ac_kwh,sc_kwh,hpc_kwh,
                           dc_times,ac_times,sc_times,hpc_times,source,synced_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        int(row.get("year") or 0), int(row.get("month") or 0),
                        float(row.get("kwh") or 0), int(row.get("times") or 0),
                        float(row.get("dc_kwh") or 0), float(row.get("ac_kwh") or 0),
                        float(row.get("sc_kwh") or 0), float(row.get("hpc_kwh") or 0),
                        int(row.get("dc_times") or 0), int(row.get("ac_times") or 0),
                        int(row.get("sc_times") or 0), int(row.get("hpc_times") or 0),
                        source, stamp,
                    ),
                )
            for row in months:
                conn.execute(
                    """INSERT INTO months(year,month,mileage_km,drive_kwh,fuel_l,
                           elec_mileage_km,avg_elec_energy,source,synced_at)
                       VALUES(?,?,?,?,?,?,?,?,?)""",
                    (
                        int(row.get("year") or 0), int(row.get("month") or 0),
                        float(row.get("mileage_km") or 0), float(row.get("drive_kwh") or 0),
                        float(row.get("fuel_l") or 0), float(row.get("elec_mileage_km") or 0),
                        row.get("avg_elec_energy"), source, stamp,
                    ),
                )
            for row in days:
                conn.execute(
                    """INSERT INTO days(date,year,month,day,mileage_km,elec_kwh,
                           fuel_l,source,synced_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                    (
                        row["date"], int(row.get("year") or 0), int(row.get("month") or 0),
                        int(row.get("day") or 0), float(row.get("mileage_km") or 0),
                        float(row.get("elec_kwh") or 0), float(row.get("fuel_l") or 0),
                        source, stamp,
                    ),
                )
            for endpoint, payload in snapshots:
                try:
                    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
                except (TypeError, ValueError):
                    raw = json.dumps(str(payload), ensure_ascii=False)
                conn.execute(
                    "INSERT INTO snapshots(fetched_at, endpoint, raw_json) VALUES(?,?,?)",
                    (stamp, endpoint, raw),
                )
            conn.execute(
                "DELETE FROM snapshots WHERE id NOT IN "
                "(SELECT id FROM snapshots ORDER BY id DESC LIMIT 160)"
            )

    def clear_data(self) -> None:
        with self.transaction() as conn:
            for table in ("months", "days", "charge_months", "charge_sessions", "snapshots"):
                conn.execute(f"DELETE FROM {table}")
        self.update_settings({
            "data_mode": "live", "last_sync_at": "", "last_sync_status": "",
            "last_sync_message": "", "aggregate_cache": "",
        })

    # ------------------------------------------------------------------ queries
    def _rows(self, sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
        with self.connection() as conn:
            return [dict(row) for row in conn.execute(sql, tuple(params)).fetchall()]

    def list_months(self, descending: bool = False) -> list[dict[str, Any]]:
        order = "DESC" if descending else "ASC"
        return self._rows(f"SELECT * FROM months ORDER BY year {order}, month {order}")

    def list_days(self, year: int | None = None, month: int | None = None, limit: int | None = None) -> list[dict[str, Any]]:
        sql = "SELECT date,year,month,day,mileage_km,elec_kwh,fuel_l,source,synced_at FROM days"
        params: list[Any] = []
        if year is not None and month is not None:
            sql += " WHERE year=? AND month=?"
            params += [year, month]
        elif year is not None:
            sql += " WHERE year=?"
            params += [year]
        sql += " ORDER BY date ASC"
        if limit:
            sql += " LIMIT ?"
            params.append(int(limit))
        return self._rows(sql, params)

    def list_charge_months(self, descending: bool = True) -> list[dict[str, Any]]:
        order = "DESC" if descending else "ASC"
        return self._rows(f"SELECT * FROM charge_months ORDER BY year {order}, month {order}")

    def get_charge_month(self, year: int, month: int) -> dict[str, Any] | None:
        rows = self._rows("SELECT * FROM charge_months WHERE year=? AND month=?", (year, month))
        return rows[0] if rows else None

    def list_sessions(self, year: int, month: int) -> list[dict[str, Any]]:
        rows = self._rows(
            "SELECT * FROM charge_sessions WHERE year=? AND month=? ORDER BY start_time DESC",
            (year, month),
        )
        for row in rows:
            try:
                row["raw"] = json.loads(row.pop("raw_json") or "{}")
            except (TypeError, ValueError):
                row["raw"] = {}
        return rows

    def snapshot_count(self) -> int:
        with self.connection() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0])

    def latest_snapshots(self, limit: int = 12) -> list[dict[str, Any]]:
        rows = self._rows(
            "SELECT id,fetched_at,endpoint,length(raw_json) AS bytes FROM snapshots "
            "ORDER BY id DESC LIMIT ?", (limit,)
        )
        return rows
