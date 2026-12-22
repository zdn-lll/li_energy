"""Signed HTTP client for Li Auto's travel and charging record endpoints.

The request signature follows ha-lixiang's verified x-chj implementation:
HMAC-SHA256 over 11 newline-separated fields plus a trailing newline.  Field 2
(app version) and the X-CHJ-APP-Version header must be identical.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import time
import uuid
from urllib.parse import quote

import requests

from .config import DEFAULT_APP_VERSION

API_BASE = "https://api-app.lixiang.com"
EMPTY_MD5 = "1B2M2Y8AsgTpgAmY7PhCfg=="
TRAVEL_ACCEPT = "application/json, text/plain, */*"
TRAVEL_LANG = "zh-CN"
TRAVEL_UA = "M01/8.22.0 (HUAWEI; 6)"
TRAVEL_MODELNAME = "harmony"
TRAVEL_DEVICEMODEL = "HBP-AL00"
TRAVEL_AL = "zh-CN,en-AS;q=0.9"
TRAVEL_META = '{"code":102004, "language":"zh"}'
CHARGE_ENDPOINTS = {
    1: "/bsp-vcp-message/v1/app/vehicle/chargeRecords/monthlyStatistics",
}
VSS_BATCH_PATH = "/ssp-cloud-vss-service/mobile/vss/get-batch"
AUTH_CODES = {100105, 240225, 401}
PLATFORM_UNAVAILABLE_CODES = {100035}


class LiApiError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        code: int | None = None,
        http_status: int | None = None,
        auth_expired: bool = False,
        platform_unavailable: bool = False,
        payload: object | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.http_status = http_status
        self.auth_expired = auth_expired
        self.platform_unavailable = platform_unavailable
        self.payload = payload


def normalize_hac_key(value: str) -> bytes:
    text = str(value or "").strip()
    if re.fullmatch(r"[0-9a-fA-F]{64}", text):
        return bytes.fromhex(text)
    try:
        decoded = base64.b64decode(text)
        if len(decoded) == 32:
            return decoded
    except Exception:  # noqa: BLE001
        pass
    return text.encode("utf-8")


def _int_code(value: object) -> int | None:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def _payload_message(payload: dict, fallback: str = "") -> str:
    return str(
        payload.get("msg") or payload.get("message") or payload.get("error_description")
        or payload.get("error") or fallback
    )


class LiApiClient:
    def __init__(
        self,
        vin: str,
        access_token: str,
        hac_key: str,
        key_id: str,
        xdev: str,
        *,
        x_chj_token: str = "",
        app_version: str = DEFAULT_APP_VERSION,
        timeout: int = 25,
    ) -> None:
        if not vin:
            raise ValueError("VIN 不能为空")
        if not access_token or not hac_key or not key_id or not xdev:
            raise ValueError("缺少访问令牌或签名身份")
        self.vin = vin.strip()
        self.access_token = access_token
        self.x_chj_token = x_chj_token or access_token
        self.hac_key = normalize_hac_key(hac_key)
        self.key_id = key_id
        self.xdev = xdev
        self.app_version = app_version or DEFAULT_APP_VERSION
        self.timeout = timeout
        self.session = requests.Session()

    # --------------------------------------------------------------- signing
    def _headers(
        self, method: str, path: str, body: str = "", *, access_token: str | None = None
    ) -> dict[str, str]:
        timestamp = str(int(time.time() * 1000))
        nonce = str(uuid.uuid4())
        md5 = base64.b64encode(hashlib.md5(body.encode("utf-8")).digest()).decode("ascii") if body else EMPTY_MD5
        data = "\n".join([
            "prod", self.app_version, self.key_id, self.xdev, method.upper(),
            TRAVEL_ACCEPT, TRAVEL_LANG, md5, "application/json", timestamp, nonce,
        ]) + "\n"
        signature = base64.b64encode(
            hmac.new(self.hac_key, data.encode("utf-8"), hashlib.sha256).digest()
        ).decode("ascii")
        return {
            "x-chj-metadata": TRAVEL_META,
            "user-agent": TRAVEL_UA,
            "x-chj-traceid": str(uuid.uuid4()),
            "x-chj-modelname": TRAVEL_MODELNAME,
            "x-chj-devicetype": "2",
            "x-chj-token": self.x_chj_token,
            "x-chj-nonce": nonce,
            "content-language": TRAVEL_LANG,
            "content-type": "application/json",
            "x-chj-devicemodel": TRAVEL_DEVICEMODEL,
            "x-chj-version": self.app_version,
            "content-md5": md5,
            "x-chj-timestamp": timestamp,
            "x-chj-key": self.key_id,
            "x-chj-env": "prod",
            "x-chj-vin": self.vin,
            "accept-language": TRAVEL_AL,
            "x-chj-app-version": self.app_version,
            "x-chj-sign": signature,
            "x-chj-deviceid": self.xdev,
            "accept": TRAVEL_ACCEPT,
            "Authorization": f"Bearer {access_token or self.access_token}",
        }

    def _request(
        self, method: str, path: str, body: str = "", *, access_token: str | None = None
    ) -> dict:
        url = API_BASE + path
        last_error: Exception | None = None
        for attempt in range(2):
            # A retry gets a fresh timestamp and nonce, so a request that might
            # have reached the server is not replayed with the same signature.
            headers = self._headers(method, path, body, access_token=access_token)
            try:
                response = self.session.request(
                    method, url, headers=headers,
                    data=body.encode("utf-8") if body else None,
                    timeout=self.timeout,
                )
                break
            except requests.RequestException as err:
                last_error = err
                if attempt == 0:
                    time.sleep(0.6)
        else:
            raise LiApiError(f"网络请求失败: {last_error}") from last_error

        payload: object
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if response.status_code >= 400:
            detail = _payload_message(payload, response.text[:200]) if isinstance(payload, dict) else response.text[:200]
            code = _int_code(payload.get("code")) if isinstance(payload, dict) else None
            raise LiApiError(
                f"{method} {path}: HTTP {response.status_code} {detail}",
                code=code, http_status=response.status_code,
                auth_expired=response.status_code == 401 or code in AUTH_CODES,
                platform_unavailable=code in PLATFORM_UNAVAILABLE_CODES,
                payload=payload,
            )
        if not isinstance(payload, dict):
            raise LiApiError(f"{method} {path}: 响应不是 JSON 对象", http_status=response.status_code)
        code = _int_code(payload.get("code"))
        success_flag = payload.get("success")
        if code not in (None, 0) and success_flag is not True:
            message = _payload_message(payload, "未知业务错误")
            raise LiApiError(
                f"{method} {path}: code={code} {message}",
                code=code, http_status=response.status_code,
                auth_expired=code in AUTH_CODES or "未登录" in message or "登录已过期" in message,
                platform_unavailable=code in PLATFORM_UNAVAILABLE_CODES,
                payload=payload,
            )
        return payload

    def _get(self, path: str) -> dict:
        return self._request("GET", path)

    # ------------------------------------------------------- new platform travel
    def travel_months(self) -> dict:
        return self._get(f"/ssp-travel-x-service/v1-0/travel/months/{quote(self.vin, safe='')}")

    def travel_monthly(self, year: int, month: int) -> dict:
        return self._get(
            f"/ssp-travel-x-service/v1-0/travel/monthly/{int(year)}/{int(month)}/{quote(self.vin, safe='')}"
        )

    def travel_all_aggregate(self) -> dict:
        return self._get(f"/ssp-travel-x-service/v1-0/travel/all/aggregate/{quote(self.vin, safe='')}")

    def travel_daily_aggregate(self, start_date: str, end_date: str) -> dict:
        return self._get(
            f"/ssp-travel-x-service/v1-0/travel/daily/aggregate/{quote(self.vin, safe='')}"
            f"?startDate={quote(start_date, safe='')}&endDate={quote(end_date, safe='')}"
        )

    # ------------------------------------------------------------- charging API
    def charge_monthly_stats(self, charging_type: int) -> dict:
        return self._get(
            "/bsp-vcp-message/v1/app/vehicle/chargeRecords/monthlyStatistics"
            f"?vin={quote(self.vin, safe='')}&chargingType={int(charging_type)}"
        )

    def charge_records_monthly(self, year: int, month: int, charging_type: int) -> dict:
        return self._get(
            "/bsp-vcp-message/v1/app/vehicle/chargeRecords/monthly"
            f"?vin={quote(self.vin, safe='')}&dt={int(year)}-{int(month)}&chargingType={int(charging_type)}"
        )

    # --------------------------------------------------------- live VSS signals
    def vss_get_batch(self, paths: list[str], *, access_token: str | None = None) -> dict:
        """Read batched live vehicle signals using a VSS-scoped bearer token.

        ``x-chj-token`` must remain the main app login token; only the
        Authorization bearer is swapped for the short-lived ``vss:get-batch``
        token.
        """
        body = json.dumps(
            {"vin": self.vin, "paths": [str(path) for path in paths]},
            ensure_ascii=False,
        )
        return self._request("POST", VSS_BATCH_PATH, body, access_token=access_token)

    # ------------------------------------------------------- legacy M platform
    def legacy_energy_list(self) -> dict:
        return self._get(f"/ssp-as-mobile-api/v3-0/vehicles/energy-cost/list/{quote(self.vin, safe='')}")

    def legacy_energy_total(self) -> dict:
        return self._get(f"/ssp-as-mobile-api/v3-0/vehicles/energy-cost/total/{quote(self.vin, safe='')}")

    def legacy_energy_monthly(self, year: int, month: int) -> dict:
        return self._get(
            f"/ssp-as-mobile-api/v3-0/vehicles/energy-cost/monthly/{int(year)}/{int(month)}"
            f"/{quote(self.vin, safe='')}"
        )
