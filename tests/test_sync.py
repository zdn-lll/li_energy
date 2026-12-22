from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from li_energy.auth import AuthError
from li_energy.config import now_iso
from li_energy.db import Database
from li_energy.demo import load_demo
from li_energy.li_client import LiApiError
from li_energy.service import build_overview
from li_energy.sync import SyncError, SyncManager, perform_sync
from li_energy.vss import BatterySocError


class FakeClient:
    def charge_monthly_stats(self, charging_type):
        return {"code": 0, "data": [{
            "year": 2026, "month": 12, "chargingTimes": 2,
            "chargingCapacity": 100.0,
        }]}

    def travel_all_aggregate(self):
        return {"code": 0, "data": {"totalMileage": 1000.0, "companionDays": 10}}

    def travel_months(self):
        return {"code": 0, "data": [{"year": 2026, "month": 12, "travelMileage": 1000.0}]}

    def travel_monthly(self, year, month):
        return {"code": 0, "data": {
            "travelMileage": 1000.0,
            "elecEnergy": 135.0,
            "dailyList": [
                {"dayOfMonth": 1, "mileage": 400.0, "elecEnergy": 55.0},
                {"dayOfMonth": 2, "mileage": 600.0, "elecEnergy": 80.0},
            ],
        }}


class FailingClient(FakeClient):
    def charge_monthly_stats(self, charging_type):
        if charging_type == 3:
            raise LiApiError("expired", auth_expired=True)
        return super().charge_monthly_stats(charging_type)


class ServerErrorClient(FakeClient):
    def charge_monthly_stats(self, charging_type):
        if charging_type == 3:
            raise LiApiError("code=500 upstream failure")
        return super().charge_monthly_stats(charging_type)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "test.sqlite3")
        self.db.update_settings({
            "vin": "HLX00000000000000", "platform": "new",
            "battery_capacity_kwh": 100.0, "remaining_mode": "soc", "soc_pct": 60.0,
        })
        self.db.save_secrets({
            "access_token": "token", "x_chj_token": "token", "refresh_token": "refresh",
            "hac_key": "00" * 32, "key_id": "key", "xdev": "device",
        })

    def tearDown(self):
        self.tmp.cleanup()

    def test_successful_sync_writes_all_four_charge_types_and_travel(self):
        with mock.patch("li_energy.sync.client_from_store", return_value=FakeClient()):
            result = perform_sync(self.db, lambda step, pct: None)
        self.assertEqual(result["months_updated"], 1)
        overview = build_overview(self.db)
        self.assertEqual(overview["mode"], "live")
        self.assertAlmostEqual(overview["components"]["api_charge_kwh"], 400.0)
        self.assertAlmostEqual(overview["components"]["aggregate_km"], 1000.0)
        self.assertAlmostEqual(overview["metrics"]["kwh_per_100km"], 34.0)
        self.assertEqual(overview["components"]["daily_days"], 2)
        self.assertEqual(overview["monthly"][0]["charge_times"], 8)  # four types × 2
        self.assertEqual(self.db.snapshot_count(), 7)
        self.assertEqual(self.db.get_settings()["last_sync_status"], "success")

    def test_sync_stores_soc_from_vss_signal(self):
        soc_result = {
            "soc_pct": 77.5,
            "observed_at": "2026-12-22 14:28:08.546",
            "fetched_at": "2026-12-22T15:30:00+08:00",
            "payload": {"code": 0, "items": []},
        }
        with mock.patch("li_energy.sync.client_from_store", return_value=FakeClient()), \
             mock.patch("li_energy.sync.fetch_live_soc", return_value=soc_result):
            perform_sync(self.db, lambda step, pct: None)
        settings = self.db.get_settings()
        self.assertEqual(settings["soc_pct"], 77.5)
        self.assertEqual(settings["soc_source"], "api")
        self.assertEqual(settings["soc_updated_at"], soc_result["fetched_at"])
        self.assertEqual(settings["soc_observed_at"], soc_result["observed_at"])
        self.assertEqual(settings["battery_updated_at"], soc_result["fetched_at"])
        self.assertIn("当前 SOC 77.5%", settings["last_sync_message"])
        overview = build_overview(self.db)
        self.assertEqual(overview["metrics"]["sources"]["remaining"], "api_soc_x_capacity")
        self.assertEqual(overview["battery"]["soc_source"], "api")
        self.assertEqual(self.db.snapshot_count(), 8)

    def test_soc_failure_does_not_fail_or_wipe_ledger_sync(self):
        with mock.patch("li_energy.sync.client_from_store", return_value=FakeClient()), \
             mock.patch(
                 "li_energy.sync.fetch_live_soc",
                 side_effect=BatterySocError("登录会话已过期", code="session_expired"),
             ):
            perform_sync(self.db, lambda step, pct: None)
        settings = self.db.get_settings()
        self.assertEqual(settings["last_sync_status"], "success")
        self.assertEqual(settings["soc_pct"], 60.0)
        self.assertEqual(settings["soc_source"], "")
        self.assertIn("SOC 未自动更新", settings["last_sync_message"])
        self.assertEqual(build_overview(self.db)["components"]["api_charge_kwh"], 400.0)
        self.assertEqual(self.db.snapshot_count(), 7)

    def test_auth_failure_is_retried_after_refresh(self):
        with mock.patch("li_energy.sync.client_from_store", side_effect=[FailingClient(), FakeClient()]), \
             mock.patch("li_energy.sync.refresh_stored_session", return_value="new-token") as refresh:
            result = perform_sync(self.db, lambda step, pct: None)
        refresh.assert_called_once()
        self.assertEqual(result["months_updated"], 1)
        self.assertEqual(build_overview(self.db)["components"]["api_charge_kwh"], 400.0)

    def test_failed_sync_never_overwrites_existing_ledger(self):
        load_demo(self.db)
        before_months = len(self.db.list_months())
        before_snapshots = self.db.snapshot_count()
        with mock.patch("li_energy.sync.client_from_store", return_value=ServerErrorClient()):
            with self.assertRaises(SyncError):
                perform_sync(self.db, lambda step, pct: None)
        self.assertEqual(len(self.db.list_months()), before_months)
        self.assertEqual(self.db.snapshot_count(), before_snapshots)
        self.assertEqual(self.db.get_settings()["data_mode"], "demo")

    def test_charge_type_business_error_is_not_silently_ignored(self):
        class RaisingClient(FakeClient):
            def charge_monthly_stats(self, charging_type):
                if charging_type == 4:
                    raise LiApiError("code=500 fail")
                return super().charge_monthly_stats(charging_type)

        with mock.patch("li_energy.sync.client_from_store", return_value=RaisingClient()):
            with self.assertRaises(SyncError):
                perform_sync(self.db, lambda step, pct: None)
        self.assertEqual(self.db.list_months(), [])

    def test_dead_refresh_credentials_are_cleared_after_worker_auth_error(self):
        manager = SyncManager(self.db)
        run_id = self.db.start_sync()
        with mock.patch(
            "li_energy.sync.perform_sync",
            side_effect=AuthError("登录态已过期，请重新登录", code="reauth_required"),
        ):
            manager._worker(run_id)
        self.assertEqual(self.db.load_secrets(), {})
        run = self.db.get_sync(run_id)
        self.assertEqual(run["status"], "error")
        self.assertIn("重新登录", run["message"])
        self.assertEqual(self.db.get_settings()["last_sync_status"], "error")

    def test_missing_credentials_is_auth_error_before_any_write(self):
        self.db.save_secrets({})
        with mock.patch("li_energy.sync.client_from_store", return_value=FakeClient()):
            with self.assertRaises(Exception) as ctx:
                perform_sync(self.db, lambda step, pct: None)
        self.assertEqual(getattr(ctx.exception, "code", ""), "auth_required")
        self.assertEqual(self.db.list_months(), [])


if __name__ == "__main__":
    unittest.main()
