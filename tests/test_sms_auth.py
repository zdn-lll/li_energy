from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from li_energy.auth import AuthError, SmsRequiredError
from li_energy.db import Database
from li_energy.sms_auth import SmsChallengeManager


class SmsChallengeManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "test.sqlite3")
        self.manager = SmsChallengeManager(self.db)
        self.kwargs = {
            "phone": "13800138000", "password": "secret-password", "xdev": "device-1",
            "verify_url": "https://account.lixiang.com/app-auth?mode=h5&device_id=device-1",
            "alt_url": "https://account.lixiang.com/app-auth?mode=h5",
        }

    def tearDown(self):
        self.manager.clear_all()
        self.tmp.cleanup()

    def test_pending_then_success_clears_password(self):
        challenge = self.manager.start(**self.kwargs)
        cid = challenge["id"]
        self.assertEqual(challenge["status"], "pending")
        self.assertNotIn("password", challenge)
        connection = {"ready": True, "account_label": "138****8000"}
        with mock.patch(
            "li_energy.sms_auth.login_with_password", side_effect=[SmsRequiredError("device-1"), connection]
        ) as login:
            first = self.manager.status(cid)
            self.assertEqual(first["status"], "pending")
            self.assertIn("尚未受信任", first["message"])
            self.assertEqual(login.call_count, 1)
            second = self.manager.status(cid, force=True)
        self.assertEqual(second["status"], "success")
        self.assertEqual(second["connection"], connection)
        self.assertEqual(login.call_count, 2)
        self.assertEqual(self.manager._items[cid]["password"], "")

    def test_cancel_drops_secret_and_expires(self):
        challenge = self.manager.start(**self.kwargs)
        cid = challenge["id"]
        self.assertEqual(self.manager._items[cid]["password"], "secret-password")
        self.assertTrue(self.manager.cancel(cid))
        self.assertNotIn(cid, self.manager._items)
        self.assertEqual(self.manager.status(cid)["status"], "expired")

    def test_ttl_cleanup_removes_pending_challenge(self):
        challenge = self.manager.start(**self.kwargs)
        cid = challenge["id"]
        self.manager._items[cid]["expires_at"] = time.time() - 1
        self.assertEqual(self.manager.status(cid)["status"], "expired")
        self.assertNotIn(cid, self.manager._items)

    def test_challenge_preserves_selected_login_identity(self):
        challenge = self.manager.start(**self.kwargs, app_type="livis")
        self.assertEqual(challenge["login_identity"], "livis")
        with mock.patch(
            "li_energy.sms_auth.login_with_password",
            return_value={"ready": True},
        ) as login:
            result = self.manager.status(challenge["id"], force=True)
        self.assertEqual(result["status"], "success")
        self.assertEqual(login.call_args.kwargs["app_type"], "livis")

    def test_rate_limit_does_not_leak_or_error(self):
        challenge = self.manager.start(**self.kwargs)
        cid = challenge["id"]
        with mock.patch(
            "li_energy.sms_auth.login_with_password",
            side_effect=AuthError("限流", code="rate_limited"),
        ):
            result = self.manager.status(cid, force=True)
        self.assertEqual(result["status"], "pending")
        self.assertIn("限流", result["message"])
        self.assertEqual(self.manager._items[cid]["status"], "pending")

    def test_needs_retry_after_auto_budget(self):
        challenge = self.manager.start(**self.kwargs)
        cid = challenge["id"]
        self.manager._items[cid]["attempts"] = self.manager.MAX_AUTO_ATTEMPTS
        result = self.manager.status(cid)
        self.assertEqual(result["status"], "needs_retry")
        self.assertIn("自动检测次数", result["message"])


if __name__ == "__main__":
    unittest.main()
