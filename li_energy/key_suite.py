"""Derive the per-device x-chj HMAC identity through Li Auto's keySuite.

Adapted from ha-lixiang's key_suite.py (MIT-licensed open source reference).
The RSA private key below is an app-level constant embedded in every public
App installation, not a user's personal credential.  No account token is
hard-coded here.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid

import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.serialization import load_der_private_key

API_APP = "https://api-app.lixiang.com"
EP_KEY_SUITE = "/ddes/v1-1/app/key-suite"
KEY_SUITE_VER = "8.25.4-10463"
MAIN_DEVICE_KEY_ID = "020026d02bf87a0a153144000075c05e"
LIVIS_DEVICE_KEY_ID = "02003dbe871b110a15088600003ddfea"

MAIN_RSA_PRIVATE_DER_B64 = (
    "MIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQCMRBXH3xiTKCLvjxvSgnaGdDWN1QgS/OR6C4sl"
    "AuYfVUuvEyUZUnQS7PPRr5K8/Vs8DFvMrL13huAAFrlioDeB9j7PMLUwtw5LZxx4FUBiTYMQgUWrxB19kdd1MbgJ"
    "vACymTBuumFjBHiOHCRofDZ//VNrrSWezoqnWHNW4SINvbT2bO1qeXHp+UasgaKL6uRL/aufb4wsSiZiE7sRwQWl"
    "PWAMGncTPMjeiriNvfYRNbXhvE+qghucPmuSlg04cB7ZX7kSbwj32C9tllCEILAKK0RT3QKB+C86o4xYbU6dU098"
    "+fi04t9Tg6SIkuOwDOhHXhZKlFZNtI2SZqMbTIJJAgMBAAECggEAGMwIlbcpHwrfcj54irSpw4dT2Gkq7kBrG/Bi"
    "fv6ONEfeA2t9CYb8IkRlrlI9vM+Fi44bxIldTX44p4tc5sSwS3d/Dx3rSltyWX43GDuZkEdnvkk8Set30zUvQ/aw"
    "NHhaHzjZyRmGEf0+WtE61oXvFJ1yW/zWQ8b72C3Y5ikS3h7Cgp1y0XJE1GRgTWvguFftz/QVwDpJR6CwOXDoJNoB"
    "7tyJH9DwIF4Ta00VzB21DTd0n1Gc1sfz8iG5GC8amWfNsql1Q/wOr+o5sBnVrErj6otnHEiUGJEcYXV7icztTGK5"
    "2U3t0lzd4ALM/9sz9XsiEt6UgKIL4pW3xAN4NRoaCQKBgQDHbhORlFzsGCgALSGNWsCptDCHqim8g8PEGAMprCyJ"
    "WH5B5xBWMoZslPbPIlx0MsnbS9C6wD/7bFqV2jhUUbHrHHEcQl/Mrzvppa15AReoEKOXfThg5pjGgG7lM4MH+snP"
    "LpI7qowPAN03aIFYInVGJ1vohKJCB//je1LADY7+0wKBgQC0DbgeCYap/2Vu7+HekRcAkot6kOncKpSd5oVf6G1Q"
    "k09FHRVxUjw4dknHXZqqPT6bBX98g0ZwvvHFrkk+kZPXrWU5N8qXc2lffjWEyHKC1sQ5jOUNwwef0j+tvpoiA/py"
    "6mfB+72kPqkk0FfQNhHJrRjGQB9R0Rf/pn7H3Qjg8wKBgQCh6/sReW+U9ewMcJhMaAIEB9xbWkr219ksLv7qZ/Pl"
    "NCeXJJ+8DNvd73kRJuoAIniIiF8aMhwA7LID96FCvO4DYh1of2+/BgxUIYPeuodVmuToi/AppTEoAoGHsTJTWUlf"
    "4YUz0r5TNDVo1n4mbBvh8PULrhz8Ffiq36eJbbjLpwKBgF2yJfW7j1A3j1lDi45+gjHSELMfZhMkNWJV62IVWY1s"
    "mvukPtxRpvTa2Vnd4/ZjGIkjO0xYI/fX5YixQXxF1WGO4fX8inh1nogK7V7D0JM1n7czEp8utnD8wBZx8VNyLopO"
    "YOAZWH53/R0jLg8zk94XLaU9CQ9Sd+KZibAH3e7xAoGBAJ5EPf87Vbs5gC8DpVo0dOn1obATw1vEJ9Lii3uAn1gJ"
    "GWpyhk4zX154GLTYvI/md8z8Cos2UlMtUjzBqWroQ3VPcCufCmA2/5zj3Of0vgy418F3nLbsG+0kOvZeWbV2g/zu"
    "ofVHD1Yt/Bp1Kwxd2yBR7sljRuhZlV1CrwwG6CFb"
)

LIVIS_RSA_PRIVATE_DER_B64 = (
    "MIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQCk2YXvhCI6oVc9nN9R9ay5HaNJJINASSHXvgwc"
    "eBIRSkV/Z/kY4KsiyMNHUAwIjs8zG23Bpzt+QoKbEz6M9xtwofXjgpm5iLcdeCkvcM7ybF3mrDe4fpWFXTjkyIgh"
    "Tv7drLNgkJ5Iav1ZNxLicYw0dfx8py+glF6EGb1pjEmRDWvel9yZPReVwcYd2j0H6OcayCEtF1ztrEUSoOL0Z1aW"
    "Z16y6MueuulNHbeXy2EIYs4GA1gANHDvhNoAfNzLHYRk8dvJ9tRAzBQwasQBVDm6IHLessIDafNz1RDzz3y3kowj"
    "bx8LlJ2JCw17DgbAOKQ0PkUXRJVYRIAIK0hYRBW/AgMBAAECggEAdgTBDZvUgZMWiSaw/tVaxeDBENFSIgj5cKI/"
    "u3X+wWAh5zfBrxzRiIKgw4I8SzgqgNVHO5gFULw/EtSxOGyEuZtKFYpfkeOd7TwkiDFEB2yrwURUVAJT+3mlDK3A"
    "P9B1SLCmbyC6IPBv1ppGK9XM4ZYCoB91SopOLFbdMx5bYLtJZ0Ax7BeKBHuvFi1h6EFkxp5y5AQjshLqgfafPl9j"
    "I8BxNPUqNsjwMTKFXJinPQG5+WGkA2umDGMlLTl+Vuvd7UxgLOSCPM2fanJK/8NZKB2gyysLcgPO92fpB7AyRDMm"
    "bpuoObO3j0nLxl5fMAd1m46CXLmsiYn3M1AP8Yt4GQKBgQDqU9aeybB2bKkzrK3nqymTG3UI6iN9A9i79uH20UKh"
    "YF3lLiDMPc8jviEDZpHG4Zk/alNbbRJrltUfM2wIgIV5Zwes3qLsSbuHtmN2FeWJKbZjsiFKDRnNeaozMXJ5Fena"
    "VK0YVbBK/rQNAl+pSRaVjErScUii6usL7oxNnqT3AwKBgQC0GKmFuNfw5ydh7oFYoe41LNbOEL/3QP8yzuIoUb81"
    "Z23NwURLaqjUXxVJWR2DtN4F/rQTnbFINkzjKJs9Rw083Fi1CXQGr/RgivokPUYOx4ohojGypLVmPUNeIpquN8Bq"
    "Kz1+6K255FUpqjeeV84uTrViReOgkQIsAtcDZxEblQKBgQDE43DftqP4vVBmRN9SWvTx0A5EUUdEUakYNlai5i1Q"
    "HwKGAH46XmzfoW9nxhUSwJfdOt+TYFAr6m5kavaJJkQAP9upGuBWHZXecBeeLsPQviWsGw3xhJR7m5CwtwlySEFX"
    "2/IdElKwkNaEX8w1F15MhbaQn/LiQPUB74wf4/7ENQKBgCBmJ2klHcP68bzOeXqGdyId1O7xWHeUu9RaH5l9S1bC"
    "KqDPWgfvQjwiduPhIkwlZ6PQdHjq74+8JQzgqzzU4W7HfTXkY3kogmAz4FhQpZ/XCeSPFz26H+AquUngE8+vu+/d"
    "o4yHM2mzyBZcxvC3fyIZiswJIrAqJifgwumbyxoZAoGBAJ2EJIUevSSyhNepAa3ABopulEnVqeIaKYED4zGSBk9u"
    "hs+1c3Er74SqcKwGGyM9F8Z9OhSVSS+pdHKNO2ky+tgOlL7Y7pNnUjunhE4BFOffiRYwhVFZroPxCUHx8tQ0rGDG"
    "jz1KZRi09ZW9duseiQpnGkwV2jQH/xtuMrm8jWAh"
)


class IdentityError(RuntimeError):
    pass


def _b64decode(value: str) -> bytes:
    return base64.b64decode(str(value) + "=" * (-len(str(value)) % 4))


def _load_private(app_type: str = "lixiang"):
    der = LIVIS_RSA_PRIVATE_DER_B64 if app_type == "livis" else MAIN_RSA_PRIVATE_DER_B64
    return load_der_private_key(base64.b64decode(der), password=None)


def _kid_of(app_type: str) -> str:
    if app_type == "livis":
        return LIVIS_DEVICE_KEY_ID
    if app_type == "lixiang":
        return MAIN_DEVICE_KEY_ID
    raise IdentityError(f"未知的登录身份: {app_type!r}")


def _build_body(request_id: str, xdev: str, kid: str, nonce: str, ts: str, priv) -> tuple[bytes, dict]:
    data_to_sign = ":".join([request_id, xdev, kid, nonce, ts])
    signature = base64.b64encode(
        priv.sign(data_to_sign.encode("utf-8"), padding.PKCS1v15(), hashes.SHA256())
    ).decode("ascii")
    body = (
        '{"deviceId":"%s","deviceKeyId":"%s","nonce":"%s",'
        '"requestId":"%s","sign":"%s","timestamp":"%s"}'
        % (xdev, kid, nonce, request_id, signature, ts)
    ).encode("utf-8")
    md5 = base64.b64encode(hashlib.md5(body).digest()).decode("ascii")
    boot_hac = secrets.token_hex(32)
    sign_text = "\n".join([
        "prod", KEY_SUITE_VER, boot_hac[:32], xdev, "POST", "*/*", "zh-Hans-CN",
        md5, "application/json", ts, nonce.upper() + ts,
    ]) + "\n"
    xsign = hmac.new(bytes.fromhex(boot_hac), sign_text.encode("utf-8"), hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json", "Content-MD5": md5, "Accept": "*/*",
        "Content-Language": "zh-Hans-CN", "X-CHJ-Timestamp": ts,
        "X-CHJ-Nonce": nonce.upper(), "X-CHJ-Sign": xsign,
        "X-CHJ-Deviceid": xdev, "X-CHJ-Key": boot_hac[:32],
        "X-CHJ-APP-Version": KEY_SUITE_VER, "X-CHJ-Env": "prod",
        "X-CHJ-Version": KEY_SUITE_VER,
    }
    return body, headers


def _format_dk(temp_aes_key_b64: str, temp_iv_b64: str, hmac_key_b64: str, priv) -> bytes:
    temp_key = _b64decode(temp_aes_key_b64)
    temp_iv = _b64decode(temp_iv_b64)
    hmac_key = _b64decode(hmac_key_b64)
    aes_key = priv.decrypt(temp_key, padding.PKCS1v15())
    decryptor = Cipher(algorithms.AES(aes_key), modes.CTR(temp_iv)).decryptor()
    hac = decryptor.update(hmac_key) + decryptor.finalize()
    if len(hac) != 32:
        raise IdentityError(f"身份派生长度异常: {len(hac)} 字节")
    return hac


def derive_identity(
    xdev: str, bearer: str, app_type: str = "lixiang", timeout: int = 20
) -> tuple[str, str]:
    """Return ``(hac_key_hex, key_id)`` for the supplied account bearer.

    ``app_type="lixiang"`` uses the main Li Auto app identity; ``"livis"``
    uses the separate Li Xiang Tongxue (理想同学) app identity so both can be
    logged in at the same time.
    """
    if not xdev or not bearer:
        raise IdentityError("派生签名身份需要 device_id 与 access_token")
    kid = _kid_of(app_type)
    priv = _load_private(app_type)
    ts = str(int(time.time() * 1000))
    request_id = uuid.uuid4().hex
    nonce = uuid.uuid4().hex
    body, headers = _build_body(request_id, xdev, kid, nonce, ts, priv)
    headers["Authorization"] = "Bearer " + bearer
    try:
        response = requests.post(API_APP + EP_KEY_SUITE, data=body, headers=headers, timeout=timeout)
    except requests.RequestException as err:
        raise IdentityError(f"keySuite 网络错误: {err}") from err
    if response.status_code >= 400:
        raise IdentityError(f"keySuite HTTP {response.status_code}: {response.text[:180]}")
    try:
        payload = response.json()
    except ValueError as err:
        raise IdentityError("keySuite 返回非 JSON") from err
    if payload.get("code") not in (0, "0", None):
        raise IdentityError(f"keySuite code={payload.get('code')} {payload.get('msg') or ''}")
    data = payload.get("data") or {}
    suite = data.get("keySuite") or {}
    secret = suite.get("keySecret") or {}
    for field, value in (
        ("tempAesKey", data.get("tempAesKey")),
        ("tempIv", data.get("tempIv")),
        ("hmacKey", secret.get("hmacKey")),
    ):
        if not value:
            raise IdentityError(f"keySuite 响应缺少字段: {field}")
    hac = _format_dk(data["tempAesKey"], data["tempIv"], secret["hmacKey"], priv)
    key_id = str(suite.get("keyId") or kid)
    return hac.hex(), key_id
