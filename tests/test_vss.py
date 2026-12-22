from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from li_energy.db import Database
from li_energy.pake_login import LixiangDirectLogin, LoginError
from li_energy.vss import (
    VSS_BATTERY_PATH,
    BatterySocError,
    fetch_live_soc,
    parse_battery_soc,
)


def soc_payload(value=94, path=VSS_BATTERY_PATH, ts="2026-12-22 14:28:08.546"):
    return {
        "code": 0,
        "items": [{
            "path": path,
            "dp": {"value": value, "tsFormat": ts},
        }],
    }


class VssParsingTests(unittest.TestCase):
    def test_parses_soc_and_vehicle_report_time(self):
        result = parse_battery_soc(soc_payload("94.5"))
        self.assertEqual(result["soc_pct"], 94.5)
        self.assertEqual(result["observed_at"], "2026-12-22 14:28:08.546")
        self.assertTrue(result["fetched_at"])

    def test_missing_or_invalid_signal_is_explicit(self):
        with self.assertRaises(BatterySocError) as ctx:
            parse_battery_soc(soc_payload(path="Vehicle.Other.Signal"))
        self.assertEqual(ctx.exception.code, "signal_missing")
        for bad in (140, -1, "N/A"):
            with self.assertRaises(BatterySocError) as ctx:
                parse_battery_soc(soc_payload(bad))
            self.assertEqual(ctx.exception.code, "signal_invalid")


class ScopeExchangeTests(unittest.TestCase):
    def test_exchanges_cookie_session_for_fragment_token(self):
        login = LixiangDirectLogin(device_id="device-1")
        response = mock.Mock(
            status_code=300,
            headers={
                "location": (
                    "https://account.lixiang.com/app-auth"
                    "#access_token=scoped-token&expires_in=900&token_type=Bearer"
                )
            },
        )
        with mock.patch.object(login._sess, "post", return_value=response) as post:
            params = login.exchange_scope_token("vss:get-batch", "audience")
        self.assertEqual(params["access_token"], "scoped-token")
        self.assertEqual(params["expires_in"], "900")
        self.assertFalse(post.call_args.kwargs["allow_redirects"])
        self.assertEqual(post.call_args.kwargs["data"]["response_type"], "token")
        self.assertEqual(post.call_args.kwargs["data"]["scope"], "vss:get-batch")

    def test_scope_error_includes_login_required_hint(self):
        login = LixiangDirectLogin(device_id="device-1")
        response = mock.Mock(
            status_code=300,
            headers={
                "location": (
                    "https://account.lixiang.com/app-auth#error=login_required"
                )
            },
        )
        with mock.patch.object(login._sess, "post", return_value=response):
            with self.assertRaises(LoginError) as ctx:
                login.exchange_scope_token("vss:get-batch", "audience")
        self.assertIn("login_required", str(ctx.exception.detail))


class FetchLiveSocTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "test.sqlite3")
        self.db.update_settings({"vin": "HLX00000000000000", "app_version": "8.25.4-10463"})

    def tearDown(self):
        self.tmp.cleanup()

    def save_credentials(self, *, cookies=True):
        self.db.save_secrets({
            "access_token": "main-token",
            "hac_key": "00" * 32,
            "key_id": "key",
            "xdev": "device",
            "session_cookies": [
                {
                    "name": "sso_token", "value": "session",
                    "domain": ".lixiang.com", "path": "/", "expires": 0,
                }
            ] if cookies else [],
        })

    def test_token_import_without_login_session_has_actionable_error(self):
        self.save_credentials(cookies=False)
        with self.assertRaises(BatterySocError) as ctx:
            fetch_live_soc(self.db)
        self.assertEqual(ctx.exception.code, "session_required")
        self.assertIn("手机号+密码", str(ctx.exception))

    def test_success_uses_scoped_token_but_main_app_token(self):
        self.save_credentials()
        login = mock.Mock()
        login.import_session_cookies.return_value = 1
        login.exchange_scope_token.return_value = {"access_token": "scoped-token"}
        login.export_session_cookies.return_value = []
        client = mock.Mock()
        client.vss_get_batch.return_value = soc_payload(63)
        with mock.patch("li_energy.vss.LixiangDirectLogin", return_value=login), \
             mock.patch("li_energy.vss.LiApiClient", return_value=client) as client_cls:
            result = fetch_live_soc(self.db)
        self.assertEqual(result["soc_pct"], 63.0)
        login.exchange_scope_token.assert_called_once()
        client.vss_get_batch.assert_called_once_with(
            [VSS_BATTERY_PATH], access_token="scoped-token"
        )
        args, kwargs = client_cls.call_args
        self.assertEqual(args[1], "main-token")
        self.assertEqual(kwargs["x_chj_token"], "main-token")

    def test_livis_scope_denied_falls_back_to_main_client(self):
        self.save_credentials()
        self.db.update_settings({"login_identity": "livis"})
        login = mock.Mock()
        login.import_session_cookies.return_value = 1
        login.exchange_scope_token.side_effect = [
            LoginError("scope", 300, "换取服务授权失败（error=access_denied）"),
            {"access_token": "scoped-token"},
        ]
        login.export_session_cookies.return_value = []
        client = mock.Mock()
        client.vss_get_batch.return_value = soc_payload(88)
        with mock.patch("li_energy.vss.LixiangDirectLogin", return_value=login) as login_cls, \
             mock.patch("li_energy.vss.LiApiClient", return_value=client):
            result = fetch_live_soc(self.db)
        self.assertEqual(result["soc_pct"], 88.0)
        self.assertEqual(login_cls.call_args.kwargs["app_type"], "livis")
        self.assertEqual(login.exchange_scope_token.call_count, 2)
        self.assertEqual(
            login.exchange_scope_token.call_args.kwargs.get("client_type"), "lixiang"
        )

    def test_main_identity_login_required_falls_back_to_livis(self):
        # Observed on a real account: the phone app invalidated the main-app
        # OAuth session, but the same SSO cookie still exchanged a VSS token
        # through the Livis client.
        self.save_credentials()
        self.db.update_settings({"login_identity": "lixiang"})
        login = mock.Mock()
        login.import_session_cookies.return_value = 1
        login.exchange_scope_token.side_effect = [
            LoginError("scope", 300, "换取服务授权失败（error=login_required）"),
            {"access_token": "scoped-token"},
        ]
        login.export_session_cookies.return_value = []
        client = mock.Mock()
        client.vss_get_batch.return_value = soc_payload(91)
        with mock.patch("li_energy.vss.LixiangDirectLogin", return_value=login), \
             mock.patch("li_energy.vss.LiApiClient", return_value=client):
            result = fetch_live_soc(self.db)
        self.assertEqual(result["soc_pct"], 91.0)
        self.assertEqual(login.exchange_scope_token.call_count, 2)
        self.assertEqual(
            login.exchange_scope_token.call_args.kwargs.get("client_type"), "livis"
        )

    def test_scope_exchange_failure_becomes_battery_error(self):
        self.save_credentials()
        login = mock.Mock()
        login.import_session_cookies.return_value = 1
        login.exchange_scope_token.side_effect = LoginError(
            "scope", 300, "换取服务授权失败（error=login_required）"
        )
        with mock.patch("li_energy.vss.LixiangDirectLogin", return_value=login):
            with self.assertRaises(BatterySocError) as ctx:
                fetch_live_soc(self.db)
        self.assertEqual(ctx.exception.code, "scope_failed")
        self.assertIn("手机号+密码", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
