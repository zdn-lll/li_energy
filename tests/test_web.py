from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from li_energy.db import Database
from li_energy.pake_login import LoginError
from li_energy.web import create_app


class WebApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "test.sqlite3")
        self.app = create_app(self.db)
        self.app.testing = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_state_and_security_headers(self):
        response = self.client.get("/api/overview")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["mode"], "empty")
        self.assertFalse(data["metrics"]["valid"])
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_configured_but_unsynced_vehicle_exposes_ready_state(self):
        self.db.update_settings({"vin": "HLX00000000000000"})
        self.db.save_secrets({
            "access_token": "token", "hac_key": "00" * 32, "key_id": "key",
            "xdev": "device",
        })
        data = self.client.get("/api/overview").get_json()
        self.assertEqual(data["mode"], "empty")
        self.assertTrue(data["connection"]["ready"])
        self.assertTrue(data["vehicle"]["vin_masked"])
        self.assertEqual(data["components"]["charge_months"], 0)

    def test_demo_mode_exact_formula(self):
        response = self.client.post("/api/demo", json={})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()["overview"]
        self.assertEqual(data["mode"], "demo")
        self.assertAlmostEqual(data["metrics"]["total_charge_kwh"], 3380.6)
        self.assertAlmostEqual(data["metrics"]["remaining_kwh"], 80.0)
        self.assertAlmostEqual(data["metrics"]["total_km"], 24578.8)
        self.assertAlmostEqual(data["metrics"]["kwh_per_100km"], 13.429)
        self.assertEqual(data["outlier_count"], 1)
        outlier = next(d for d in data["daily"] if d["is_outlier"])
        self.assertEqual(outlier["date"], "2026-05-02")
        self.assertAlmostEqual(outlier["elec_kwh"], 231.1)
        self.assertTrue(data["monthly"][0]["dc_times"] > 0)
        self.assertEqual(sum(m["charge_kwh"] for m in data["monthly"]), 3380.6)

    def test_sync_is_blocked_while_demo_data_is_loaded(self):
        self.client.post("/api/demo", json={})
        response = self.client.post("/api/sync")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["code"], "demo_mode")

    def test_charge_details_demo(self):
        self.client.post("/api/demo", json={})
        response = self.client.post("/api/charge-details", json={"year": 2026, "month": 12})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["summary"]["kwh"], 364.0)
        self.assertEqual(len(data["sessions"]), 16)
        self.assertTrue(all(row["charging_type_name"] for row in data["sessions"]))

    def test_settings_update_recomputes_energy(self):
        self.client.post("/api/demo", json={})
        response = self.client.post("/api/settings", json={
            "battery_capacity_kwh": 100, "remaining_mode": "soc", "soc_pct": 50,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["settings"]["soc_pct"], 50)
        data = self.client.get("/api/overview").get_json()
        self.assertAlmostEqual(data["metrics"]["remaining_kwh"], 50.0)
        self.assertAlmostEqual(data["metrics"]["kwh_per_100km"], round((3380.6 - 50) / 24578.8 * 100, 3))

    def test_manual_soc_edit_marks_source_manual_but_unchanged_value_keeps_api(self):
        self.db.update_settings({
            "battery_capacity_kwh": 100, "remaining_mode": "soc", "soc_pct": 60.0,
            "soc_source": "api", "soc_updated_at": "2026-12-22T14:00:00+08:00",
        })
        response = self.client.post("/api/settings", json={"soc_pct": 60.0})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.db.get_settings()["soc_source"], "api")
        response = self.client.post("/api/settings", json={"soc_pct": 50.0})
        self.assertEqual(response.status_code, 200)
        settings = self.db.get_settings()
        self.assertEqual(settings["soc_source"], "manual")
        self.assertNotEqual(settings["soc_updated_at"], "2026-12-22T14:00:00+08:00")

    def test_battery_refresh_endpoint_updates_soc_without_full_sync(self):
        self.db.update_settings({
            "vin": "HLX00000000000000", "remaining_mode": "soc",
            "battery_capacity_kwh": 100.0, "soc_pct": 0.0,
        })
        self.db.save_secrets({
            "access_token": "token", "hac_key": "00" * 32,
            "key_id": "key", "xdev": "device",
        })
        live = {
            "soc_pct": 94.0,
            "observed_at": "2026-12-22 14:28:08.546",
            "fetched_at": "2026-12-22T15:50:00+08:00",
        }
        with mock.patch("li_energy.web.fetch_live_soc", return_value=live):
            response = self.client.post("/api/battery/refresh")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["soc_pct"], 94.0)
        settings = self.db.get_settings()
        self.assertEqual(settings["soc_pct"], 94.0)
        self.assertEqual(settings["soc_source"], "api")
        self.assertEqual(settings["soc_observed_at"], live["observed_at"])
        self.assertEqual(data["overview"]["metrics"]["sources"]["remaining"],
                         "api_soc_x_capacity")

    def test_manual_overrides_are_used(self):
        self.client.post("/api/demo", json={})
        response = self.client.post("/api/settings", json={
            "manual_total_charge_kwh": 1000, "manual_total_km": 5000,
            "remaining_mode": "direct", "remaining_kwh": 100,
        })
        self.assertEqual(response.status_code, 200)
        data = self.client.get("/api/overview").get_json()
        self.assertEqual(data["metrics"]["sources"], {
            "charge": "manual", "remaining": "direct", "km": "manual",
        })
        self.assertAlmostEqual(data["metrics"]["kwh_per_100km"], 18.0)

    def test_validation_rejects_bad_values(self):
        response = self.client.post("/api/settings", json={"vin": "SHORT"})
        self.assertEqual(response.status_code, 400)
        response = self.client.post("/api/settings", json={"soc_pct": 120})
        self.assertEqual(response.status_code, 400)
        response = self.client.post("/api/settings", json={"platform": "other"})
        self.assertEqual(response.status_code, 400)

    def test_changing_vin_clears_previous_vehicle_data(self):
        self.client.post("/api/demo", json={})
        response = self.client.post("/api/settings", json={"vin": "HLX00000000000000"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("已清空", response.get_json().get("message", ""))
        self.assertEqual(self.db.list_months(), [])
        self.assertEqual(self.db.snapshot_count(), 0)
        overview = self.client.get("/api/overview").get_json()
        self.assertEqual(overview["mode"], "empty")
        self.assertEqual(self.client.get("/api/settings").get_json()["settings"]["vin"], "HLX00000000000000")

    def test_secrets_never_appear_in_settings_payload(self):
        self.db.save_secrets({"access_token": "SUPER-SECRET-TOKEN", "hac_key": "SECRET-HAC"})
        response = self.client.get("/api/settings")
        text = response.get_data(as_text=True)
        self.assertNotIn("SUPER-SECRET-TOKEN", text)
        self.assertNotIn("SECRET-HAC", text)
        self.assertTrue(response.get_json()["connection"]["has_token"])

    def test_csv_import(self):
        csv_data = "日期,里程(km),电耗(kWh),油耗(L)\n2026-05-02,612.4,231.1,0\n2026-05-03,88.8,13.2,\n"
        response = self.client.post(
            "/api/import/daily",
            data={"file": (io.BytesIO(csv_data.encode("utf-8-sig")), "daily.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        self.assertEqual(response.get_json()["imported"], 2)
        overview = self.client.get("/api/overview").get_json()
        self.assertEqual(overview["mode"], "live")
        self.assertEqual(overview["components"]["daily_days"], 2)
        self.assertEqual(overview["period"]["month_count"], 1)

    def test_csv_import_blocked_in_demo_mode(self):
        self.client.post("/api/demo", json={})
        csv_data = "日期,里程,电耗\n2026-05-02,612.4,231.1\n"
        response = self.client.post(
            "/api/import/daily",
            data={"file": (io.BytesIO(csv_data.encode()), "daily.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)

    def test_export_csv_has_bom_and_totals(self):
        self.client.post("/api/demo", json={})
        response = self.client.get("/api/export/monthly.csv")
        self.assertEqual(response.status_code, 200)
        text = response.data.decode("utf-8-sig")
        self.assertIn("月份,里程(km),充电量(kWh)", text)
        self.assertIn("2026-12,2830.4,364.0", text)

    def test_reset_needs_confirmation_and_clears_secrets(self):
        self.client.post("/api/demo", json={})
        self.db.save_secrets({"access_token": "token"})
        bad = self.client.post("/api/reset", json={})
        self.assertEqual(bad.status_code, 400)
        good = self.client.post("/api/reset", json={"confirm": True})
        self.assertEqual(good.status_code, 200)
        self.assertEqual(self.client.get("/api/overview").get_json()["mode"], "empty")
        self.assertEqual(self.db.load_secrets(), {})

    def test_token_auth_requires_token(self):
        response = self.client.post("/api/auth/token", json={})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["code"], "missing_input")

    def test_password_login_passes_selected_identity(self):
        with mock.patch(
            "li_energy.web.login_with_password",
            return_value={"ready": True, "login_identity": "livis"},
        ) as login:
            response = self.client.post("/api/auth/password", json={
                "phone": "13800138000", "password": "pw", "login_identity": "livis",
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(login.call_args.kwargs["app_type"], "livis")
        bad = self.client.post("/api/auth/password", json={
            "phone": "13800138000", "password": "pw", "login_identity": "other",
        })
        self.assertEqual(bad.status_code, 400)

    def test_sms_challenge_api_flow(self):
        with mock.patch("li_energy.auth.LixiangDirectLogin") as login_cls, \
             mock.patch("li_energy.auth.derive_identity", return_value=("00" * 32, "key-1")):
            instance = login_cls.return_value
            instance.login.side_effect = [
                LoginError("login", 300, "当前设备需要短信验证"),
                {"access_token": "token", "refresh_token": "refresh"},
            ]
            instance.export_session_cookies.return_value = []
            first = self.client.post("/api/auth/password", json={
                "phone": "13800138000", "password": "pw",
            })
            self.assertEqual(first.status_code, 200)
            data = first.get_json()
            self.assertTrue(data["sms_required"])
            challenge = data["challenge"]
            self.assertEqual(challenge["status"], "pending")
            self.assertIn("mode=h5", challenge["verify_url"])

            second = self.client.post("/api/auth/sms/status", json={
                "challenge_id": challenge["id"], "force": True,
            })
            self.assertEqual(second.status_code, 200)
            result = second.get_json()
            self.assertEqual(result["status"], "success")
            self.assertTrue(result["connection"]["ready"])
            self.assertEqual(self.db.load_secrets()["access_token"], "token")
            # Password is gone from the same challenge after success.
            manager = self.app.extensions["li_energy_sms"]
            self.assertEqual(manager._items[challenge["id"]]["password"], "")
            # A second poll stays successful and does not hit the login API again.
            third = self.client.post("/api/auth/sms/status", json={
                "challenge_id": challenge["id"],
            })
            self.assertEqual(third.get_json()["status"], "success")
            self.assertEqual(instance.login.call_count, 2)

    def test_sms_cancel_endpoint(self):
        with mock.patch("li_energy.auth.LixiangDirectLogin") as login_cls:
            login_cls.return_value.login.side_effect = LoginError("login", 300, "短信验证")
            first = self.client.post("/api/auth/password", json={
                "phone": "13800138000", "password": "pw",
            })
            challenge = first.get_json()["challenge"]
            self.assertEqual(self.client.post("/api/auth/sms/cancel", json={
                "challenge_id": challenge["id"],
            }).status_code, 200)
            manager = self.app.extensions["li_energy_sms"]
            self.assertNotIn(challenge["id"], manager._items)


if __name__ == "__main__":
    unittest.main()
