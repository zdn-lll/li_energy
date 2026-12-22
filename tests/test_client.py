from __future__ import annotations

import base64
import hashlib
import hmac
import unittest
from unittest import mock

from li_energy.li_client import EMPTY_MD5, LiApiClient, normalize_hac_key


class SigningTests(unittest.TestCase):
    def test_hac_key_accepts_hex_and_base64(self):
        raw = bytes(range(32))
        self.assertEqual(normalize_hac_key(raw.hex()), raw)
        self.assertEqual(normalize_hac_key(base64.b64encode(raw).decode()), raw)

    def test_headers_sign_exact_eleven_fields(self):
        key = bytes(range(32))
        client = LiApiClient(
            "HLX00000000000000", "access-token", key.hex(), "key-id", "device-id",
            app_version="8.25.4-10463",
        )
        with mock.patch("li_energy.li_client.time.time", return_value=1790000000.0), \
             mock.patch("li_energy.li_client.uuid.uuid4", return_value="nonce-1"):
            headers = client._headers("GET", "/any/path")
        self.assertEqual(headers["x-chj-timestamp"], "1790000000000")
        self.assertEqual(headers["x-chj-nonce"], "nonce-1")
        self.assertEqual(headers["content-md5"], EMPTY_MD5)
        expected_data = "\n".join([
            "prod", "8.25.4-10463", "key-id", "device-id", "GET",
            "application/json, text/plain, */*", "zh-CN", EMPTY_MD5,
            "application/json", "1790000000000", "nonce-1",
        ]) + "\n"
        expected_sign = base64.b64encode(
            hmac.new(key, expected_data.encode(), hashlib.sha256).digest()
        ).decode()
        self.assertEqual(headers["x-chj-sign"], expected_sign)
        self.assertEqual(headers["Authorization"], "Bearer access-token")
        self.assertEqual(headers["x-chj-token"], "access-token")
        self.assertEqual(headers["x-chj-app-version"], headers["x-chj-version"])

    def test_missing_identity_is_rejected(self):
        with self.assertRaises(ValueError):
            LiApiClient("VIN", "token", "", "key", "device")

    def test_vss_batch_uses_scoped_bearer_but_keeps_main_chj_token(self):
        client = LiApiClient(
            "HLX00000000000000", "main-token", "00" * 32, "key-id", "device-id",
            x_chj_token="main-token",
        )
        headers = client._headers(
            "POST", "/vss", '{"vin":"HLX"}', access_token="scoped-token"
        )
        self.assertEqual(headers["Authorization"], "Bearer scoped-token")
        self.assertEqual(headers["x-chj-token"], "main-token")
        captured = {}

        def fake_request(method, path, body="", *, access_token=None):
            captured.update(
                method=method, path=path, body=body, access_token=access_token
            )
            return {"code": 0, "items": []}

        client._request = fake_request  # type: ignore[method-assign]
        client.vss_get_batch(["Vehicle.Powertrain.Battery.ResidueBattery"], access_token="scoped-token")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["path"], "/ssp-cloud-vss-service/mobile/vss/get-batch")
        self.assertEqual(captured["access_token"], "scoped-token")
        self.assertIn("Vehicle.Powertrain.Battery.ResidueBattery", captured["body"])
        self.assertIn("HLX00000000000000", captured["body"])

    def test_charge_query_format_uses_unpadded_month(self):
        client = LiApiClient("VIN", "token", "00" * 32, "key", "device")
        captured = {}

        def fake_request(method, path, body=""):
            captured["path"] = path
            return {"code": 0, "data": []}

        client._request = fake_request  # type: ignore[method-assign]
        client.charge_records_monthly(2026, 9, 4)
        self.assertIn("dt=2026-9", captured["path"])
        self.assertIn("chargingType=4", captured["path"])
        self.assertNotIn("dt=2026-09", captured["path"])


if __name__ == "__main__":
    unittest.main()
