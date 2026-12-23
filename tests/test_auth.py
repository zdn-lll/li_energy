from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path

from unittest import mock

from li_energy.auth import (
    AuthError,
    SmsRequiredError,
    build_web_login_urls,
    login_with_password,
    mask_phone,
    refresh_stored_session,
)
from li_energy.db import Database
from li_energy.key_suite import MAIN_RSA_PRIVATE_DER_B64, _load_private, derive_identity
from li_energy.pake_login import (
    LIVIS_CLIENT_ID,
    LIVIS_LOGIN_SCOPE,
    LIVIS_REDIRECT_URI,
    LixiangDirectLogin,
    LoginError,
    bcrypt_b64,
    create_seed,
    create_v2_proof,
)
from li_energy.vault import Vault


class PakePrimitiveTests(unittest.TestCase):
    def test_seed_and_bcrypt_base64_shape(self):
        seed = create_seed("correct horse battery staple")
        self.assertRegex(seed, r"^[0-9a-f]{32}$")
        encoded = bcrypt_b64(bytes(range(16)))
        self.assertRegex(encoded, r"^[./A-Za-z0-9]+$")
        self.assertNotIn("=", encoded)

    def test_proof_is_ed25519_signature_hex(self):
        proof = create_v2_proof(
            "test-password",
            {
                "option": "bcrypt$2a$10$",
                "seeded": "11" * 16,
                "snonce": "HZ:" + "22" * 16,
            },
        )
        self.assertEqual(set(proof), {"cnonce", "snonce", "proof"})
        self.assertRegex(proof["proof"], r"^[0-9a-f]{128}$")
        self.assertRegex(proof["cnonce"], r"^[0-9a-f]{32}$")

    def test_embedded_app_key_loads(self):
        self.assertEqual(_load_private().key_size, 2048)
        self.assertEqual(_load_private("livis").key_size, 2048)
        self.assertGreater(len(base64.b64decode(MAIN_RSA_PRIVATE_DER_B64)), 1000)

    def test_livis_uses_separate_oauth_client(self):
        login = LixiangDirectLogin(device_id="device", app_type="livis")
        self.assertEqual(login.client_id, LIVIS_CLIENT_ID)
        self.assertEqual(login.login_scope, LIVIS_LOGIN_SCOPE)
        self.assertEqual(login.redirect_uri, LIVIS_REDIRECT_URI)

    def test_derive_identity_rejects_empty_inputs(self):
        with self.assertRaises(Exception):
            derive_identity("", "token")
        with self.assertRaises(Exception):
            derive_identity("device", "")


class WebAssistTests(unittest.TestCase):
    def test_h5_urls_use_our_device_id(self):
        primary, alt = build_web_login_urls("device-123")
        self.assertTrue(primary.startswith("https://account.lixiang.com/app-auth?"))
        self.assertIn("mode=h5", primary)
        self.assertIn("device_id=device-123", primary)
        self.assertIn("audience=5iIapSfVJlln0vU0OzUCH9", primary)
        self.assertIn("device_id=device-123", alt)
        self.assertNotIn("audience=", alt)

    def test_livis_h5_urls_use_livis_client(self):
        primary, alt = build_web_login_urls("device-123", "livis")
        for url in (primary, alt):
            self.assertTrue(url.startswith("https://account.lixiang.com/app-auth/livis?"))
            self.assertIn("client_id=40amUDKOdqQTaGDONZC1oY", url)
            self.assertIn("scope=iam%3Aclient%3Atype%3Alisa", url)
            self.assertIn("device_id=device-123", url)
            self.assertNotIn("2AQClOaegaA7XecMSFx1p", url)
        self.assertIn("prompt=login", primary)
        self.assertIn("required_scope=iam%3Aclient%3Atype%3Alisa", primary)

    def test_livis_sms_requirement_uses_livis_verify_page(self):
        err = SmsRequiredError("device-123", "livis")
        self.assertEqual(err.app_type, "livis")
        self.assertTrue(err.verify_url.startswith("https://account.lixiang.com/app-auth/livis?"))
        self.assertNotIn("2AQClOaegaA7XecMSFx1p", err.verify_url)
        self.assertIn("device_id=device-123", err.alt_url)

    def test_livis_password_login_sms_challenge_carries_livis_urls(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            db = Database(Path(tmp.name) / "test.sqlite3")
            with mock.patch("li_energy.auth.LixiangDirectLogin") as login_cls:
                login_cls.return_value.login.side_effect = LoginError(
                    "login", 300, "require=SMS_CODE"
                )
                with self.assertRaises(SmsRequiredError) as ctx:
                    login_with_password(db, "13800138000", "pw", app_type="livis")
            self.assertEqual(ctx.exception.app_type, "livis")
            self.assertIn("/app-auth/livis?", ctx.exception.verify_url)
            self.assertIn("client_id=40amUDKOdqQTaGDONZC1oY", ctx.exception.verify_url)
        finally:
            tmp.cleanup()

    def test_sms_requirement_keeps_same_device_for_retry(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            db = Database(Path(tmp.name) / "test.sqlite3")
            with mock.patch("li_energy.auth.LixiangDirectLogin") as login_cls:
                login_cls.return_value.login.side_effect = LoginError(
                    "login", 300, "当前设备需要短信验证"
                )
                with self.assertRaises(SmsRequiredError) as ctx:
                    login_with_password(db, "13800138000", "pw")
            err = ctx.exception
            self.assertEqual(db.get_settings()["login_xdev"], err.xdev)
            self.assertIn(f"device_id={err.xdev}", err.verify_url)
            self.assertTrue(err.verify_url.startswith("https://account.lixiang.com/"))
        finally:
            tmp.cleanup()

    def test_livis_password_login_stores_separate_identity(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            db = Database(Path(tmp.name) / "test.sqlite3")
            with mock.patch("li_energy.auth.LixiangDirectLogin") as login_cls, \
                 mock.patch("li_energy.auth.derive_identity", return_value=("11" * 32, "key-livis")) as derive:
                instance = login_cls.return_value
                instance.login.return_value = {
                    "access_token": "LISA-token", "refresh_token": "LISA-refresh",
                }
                instance.export_session_cookies.return_value = [{"name": "sso_token", "value": "x"}]
                connection = login_with_password(db, "13800138000", "pw", app_type="livis")
            self.assertEqual(login_cls.call_args.kwargs["app_type"], "livis")
            xdev = db.get_settings()["login_xdev"]
            derive.assert_called_once_with(xdev, "LISA-token", "livis")
            self.assertEqual(connection["login_identity"], "livis")
            self.assertEqual(db.get_settings()["login_identity"], "livis")
            self.assertEqual(db.load_secrets()["login_identity"], "livis")
        finally:
            tmp.cleanup()

    def test_refresh_uses_stored_livis_client(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            db = Database(Path(tmp.name) / "test.sqlite3")
            db.save_secrets({
                "access_token": "old", "refresh_token": "LISA-refresh",
                "xdev": "device", "login_identity": "livis",
                "session_cookies": [{"name": "sso_token", "value": "x"}],
            })
            with mock.patch("li_energy.auth.LixiangDirectLogin") as login_cls:
                instance = login_cls.return_value
                instance.refresh.return_value = {"access_token": "new", "refresh_token": "new-refresh"}
                instance.export_session_cookies.return_value = [{"name": "sso_token", "value": "x"}]
                token = refresh_stored_session(db)
            self.assertEqual(token, "new")
            self.assertEqual(login_cls.call_args.kwargs["app_type"], "livis")
            self.assertEqual(db.load_secrets()["access_token"], "new")
        finally:
            tmp.cleanup()

    def test_password_success_stores_identity_and_device(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            db = Database(Path(tmp.name) / "test.sqlite3")
            with mock.patch("li_energy.auth.LixiangDirectLogin") as login_cls, \
                 mock.patch("li_energy.auth.derive_identity", return_value=("00" * 32, "key-1")):
                instance = login_cls.return_value
                instance.login.return_value = {
                    "access_token": "access", "refresh_token": "refresh",
                }
                instance.export_session_cookies.return_value = [{"name": "sso_token", "value": "x"}]
                connection = login_with_password(db, "13800138000", "pw")
            self.assertTrue(connection["ready"])
            self.assertEqual(db.get_settings()["login_xdev"],
                             db.load_secrets()["xdev"])
            self.assertEqual(db.load_secrets()["access_token"], "access")
        finally:
            tmp.cleanup()


class VaultTests(unittest.TestCase):
    def test_roundtrip_and_tamper(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            vault = Vault(Path(tmp.name) / ".vault.key")
            blob = vault.encrypt({"access_token": "abc", "nested": {"n": 1}})
            self.assertEqual(vault.decrypt(blob)["access_token"], "abc")
            self.assertEqual(vault.decrypt(blob)["nested"]["n"], 1)
            self.assertEqual(vault.decrypt(blob[:-2] + "xx"), {})
        finally:
            tmp.cleanup()

    def test_phone_mask(self):
        self.assertEqual(mask_phone("13812345678"), "138****5678")
        self.assertEqual(mask_phone("+8613812345678"), "+86****5678")


if __name__ == "__main__":
    unittest.main()
