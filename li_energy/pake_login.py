"""Li Auto account sign-in (phone + password PAKE / OAuth PKCE).

Adapted from the open-source ha-lixiang project (custom_components/lixiang_auto/
pake_login.py), which reverse engineered and verified this flow against the live
service.  Keep the attribution in README.  The password is used only for the
request and is never persisted by this application.
"""

from __future__ import annotations

import base64
import hashlib
import logging
import secrets
import time
from urllib.parse import parse_qs, parse_qsl, urlparse

import requests

try:
    import bcrypt as _bcrypt
    import nacl.signing as _nacl_signing
except ImportError:  # pragma: no cover - surfaced as a readable UI error
    _bcrypt = None
    _nacl_signing = None

_LOGGER = logging.getLogger(__name__)

BASE_ID = "https://id.lixiang.com"
BASE_ACCT = "https://account.lixiang.com"
CLIENT_ID = "2AQClOaegaA7XecMSFx1p"
LOGIN_AUDIENCE = "5iIapSfVJlln0vU0OzUCH9"
LOGIN_SCOPE = "iam:client:type:app openid"
REDIRECT_URI = BASE_ACCT + "/app-auth"
# 理想同学 (Livis) is a separate OAuth client and independent login slot.
# Using it keeps the phone's main Li Auto app signed in at the same time.
LIVIS_CLIENT_ID = "40amUDKOdqQTaGDONZC1oY"
LIVIS_LOGIN_SCOPE = "iam:client:type:lisa"
LIVIS_REDIRECT_URI = BASE_ACCT + "/app-auth/livis"
APP_LOGIN_PARAMS = {
    "lixiang": (CLIENT_ID, LOGIN_SCOPE, REDIRECT_URI),
    "livis": (LIVIS_CLIENT_ID, LIVIS_LOGIN_SCOPE, LIVIS_REDIRECT_URI),
}
SDK_VERSION = "0.0.0-snapshot-20240614055722"
APP_VERSION = "8.22.0"
DEFAULT_UA = (
    "Mozilla/5.0 (Phone; OpenHarmony 6.1) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/132.0.0.0 Safari/537.36  ArkWeb/6.1.0.117 Mobile m01/8.22.0"
)
SEED_MOD = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF61
B64_BCRYPT = "./ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


class LoginError(RuntimeError):
    def __init__(self, step: str, status: int = 0, detail: str = "") -> None:
        self.step = step
        self.status = status
        self.detail = detail
        super().__init__(f"[{step}] HTTP {status} {detail}" if status else f"[{step}] {detail}")


def create_seed(password: str) -> str:
    x = int(hashlib.sha256(password.encode("utf-8")).hexdigest(), 16) % SEED_MOD
    return format(x, "032x")


def bcrypt_b64(data: bytes) -> str:
    out: list[str] = []
    acc = 0
    bits = 0
    for byte in data:
        acc = (acc << 8) | byte
        bits += 8
        while bits >= 6:
            bits -= 6
            out.append(B64_BCRYPT[(acc >> bits) & 0x3F])
    if bits:
        out.append(B64_BCRYPT[(acc << (6 - bits)) & 0x3F])
    return "".join(out)


def seeded_to_salted_str(seeded_hex: str) -> str:
    return bcrypt_b64(bytes.fromhex(format(int(seeded_hex, 16), "032x")))


def create_v2_proof(password: str, t_login_use: dict, cnonce: str | None = None) -> dict:
    if _bcrypt is None or _nacl_signing is None:
        raise LoginError("proof", detail="缺少 bcrypt / PyNaCl 依赖，请先运行 pip install -r requirements.txt")
    option = t_login_use.get("option") or t_login_use.get("kdf") or ""
    snonce = t_login_use.get("snonce")
    if not option or not snonce:
        raise LoginError("proof", detail=f"t_login_use 字段缺失: {list(t_login_use)}")
    salted_hex = t_login_use.get("salted")
    if salted_hex:
        salt_body = "".join(chr(b) for b in bytes.fromhex(salted_hex) if b)
    else:
        salt_body = seeded_to_salted_str(t_login_use["seeded"])
    salt_head = option[6:] if option.startswith("bcrypt") else option
    try:
        bc_hash = _bcrypt.hashpw(password.encode("utf-8"), (salt_head + salt_body).encode("utf-8")).decode("utf-8")
    except ValueError as err:
        raise LoginError("proof", detail="密码格式不被登录协议接受") from err
    ed_priv = hashlib.sha256(bc_hash.encode("utf-8")).digest()
    cnonce = cnonce or secrets.token_hex(16)
    msg = hashlib.sha256(bytes.fromhex(snonce.split(":")[-1]) + bytes.fromhex(cnonce)).digest()
    sig = _nacl_signing.SigningKey(ed_priv).sign(msg).signature
    return {"cnonce": cnonce, "snonce": snonce, "proof": sig.hex()}


def _query_param(url: str, name: str) -> str:
    return parse_qs(urlparse(url).query).get(name, [""])[0]


class LixiangDirectLogin:
    def __init__(
        self,
        device_id: str | None = None,
        user_agent: str = DEFAULT_UA,
        timeout: int = 20,
        debug: bool = False,
        app_type: str = "lixiang",
    ) -> None:
        self.device_id = device_id or secrets.token_hex(16)
        self.user_agent = user_agent
        self.timeout = timeout
        self.debug = debug
        self.app_type = app_type if app_type in APP_LOGIN_PARAMS else "lixiang"
        self.client_id, self.login_scope, self.redirect_uri = APP_LOGIN_PARAMS[self.app_type]
        self._sess = requests.Session()
        self._sess.headers.update({"User-Agent": user_agent, "x-requested-with": "XMLHttpRequest"})
        for dom in ("account.lixiang.com", "id.lixiang.com"):
            self._sess.cookies.set("X-LX-Deviceid", self.device_id, domain=dom)
            self._sess.cookies.set("authli_device_id", self.device_id, domain=dom)
        self._sess.cookies.set("isapp", "1", domain="account.lixiang.com")

    # -------------------------------------------------------------- cookies
    def export_session_cookies(self) -> list[dict]:
        out: list[dict] = []
        for ck in self._sess.cookies:
            if not ck.value:
                continue
            try:
                exp = int(ck.expires) if ck.expires else 0
            except (TypeError, ValueError):
                exp = 0
            out.append({
                "name": str(ck.name), "value": str(ck.value),
                "domain": str(ck.domain or ""), "path": str(ck.path or "/"),
                "expires": exp,
            })
        return out

    def import_session_cookies(self, cookies: list[dict] | None) -> int:
        now = time.time()
        count = 0
        for ck in cookies or []:
            if not isinstance(ck, dict):
                continue
            name = str(ck.get("name") or "")
            if not name:
                continue
            try:
                exp = int(ck.get("expires") or 0)
            except (TypeError, ValueError):
                exp = 0
            if exp and exp < now:
                continue
            kwargs: dict = {"path": str(ck.get("path") or "/")}
            if ck.get("domain"):
                kwargs["domain"] = str(ck["domain"])
            try:
                self._sess.cookies.set(name, str(ck.get("value") or ""), **kwargs)
                count += 1
            except Exception:  # noqa: BLE001
                continue
        return count

    def _sync_parent_domain_cookies(self) -> None:
        sso = next((ck.value for ck in self._sess.cookies if ck.name == "sso_token" and ck.value), None)
        if not sso:
            return
        for name, value in (
            ("sso_token", sso), ("isapp", "1"),
            ("X-LX-Deviceid", self.device_id), ("authli_device_id", self.device_id),
        ):
            self._sess.cookies.set(name, value, domain=".lixiang.com", path="/")

    def _idaas_headers(self) -> dict:
        return {
            "idaas-data": (
                f"model_name=OpenHarmony;device_model=;device_id={self.device_id};"
                f"app_version={APP_VERSION};client_id={self.client_id};"
                f"sdk_version={SDK_VERSION};timestamp={int(time.time() * 1000)}"
            ),
            "idaas-data-x": "source_url=registerAction=&pageUrl=&eventID=",
            "origin": BASE_ACCT,
            "referer": BASE_ACCT + "/",
        }

    def _post_json(self, url: str, payload: dict | list, step: str) -> dict:
        response = self._sess.post(url, json=payload, headers=self._idaas_headers(), timeout=self.timeout)
        if self.debug:
            _LOGGER.debug("[%s] HTTP %s", step, response.status_code)
        if response.status_code != 200:
            raise LoginError(step, response.status_code, response.text[:200])
        try:
            return response.json()
        except ValueError as err:
            raise LoginError(step, response.status_code, "登录服务返回了非 JSON 响应") from err

    def login(self, phone: str, password: str) -> dict:
        if _bcrypt is None or _nacl_signing is None:
            raise LoginError("deps", detail="缺少 bcrypt / PyNaCl 依赖，请先运行 pip install -r requirements.txt")
        phone_tip = phone if phone.startswith("+") else "+86" + phone

        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode("utf-8")).digest()
        ).rstrip(b"=").decode()
        state = secrets.token_urlsafe(21)[:21]
        response = self._sess.post(
            f"{BASE_ID}/api/auth",
            data={
                "client_id": self.client_id, "device_id": self.device_id,
                "response_type": "code", "redirect_uri": self.redirect_uri,
                "offline_access": "true", "state": state,
                "audience": LOGIN_AUDIENCE, "scope": self.login_scope,
                "code_challenge": code_challenge, "code_challenge_method": "S256",
            },
            headers={**self._idaas_headers(), "content-type": "application/x-www-form-urlencoded"},
            timeout=self.timeout,
        )
        if response.status_code not in (200, 300):
            raise LoginError("auth", response.status_code, response.text[:200])

        self._sess.get(
            f"{BASE_ACCT}/login",
            params={"client_id": self.client_id, "redirect_uri": self.redirect_uri},
            headers={"accept": "text/html", "referer": BASE_ACCT + "/app-auth"},
            timeout=self.timeout,
        )

        response = self._sess.post(
            f"{BASE_ID}/api/devices",
            json={
                "client_id": self.client_id, "device_id": self.device_id,
                "user_agent": self.user_agent, "model": "", "manufacturer": "",
                "os": "OpenHarmony", "os_version": "6.1", "screen_height": 843,
                "screen_width": 374, "app_version": APP_VERSION,
            },
            headers=self._idaas_headers(), timeout=self.timeout,
        )
        if response.status_code != 200:
            raise LoginError("devices", response.status_code, response.text[:200])

        data = self._post_json(
            f"{BASE_ID}/api/idps",
            {
                "origin": BASE_ACCT, "connection": "LI_USER",
                "seed": create_seed(password), "strategy": "PASSWORD",
                "user_tip": phone_tip,
            },
            "idps",
        )
        t_login_use = data.get("t_login_use") or {}
        if not t_login_use:
            raise LoginError("idps", detail="登录服务未返回 PAKE 参数")

        proof = create_v2_proof(password, t_login_use)
        response = self._sess.post(
            f"{BASE_ID}/api/login",
            json={
                "client_id": self.client_id, "connection": "LI_USER",
                "user_tip": phone_tip, "proof": proof,
            },
            headers=self._idaas_headers(), timeout=self.timeout, allow_redirects=False,
        )
        if response.status_code not in (200, 300, 302):
            raise LoginError(
                "login", response.status_code,
                "密码错误或账号不存在" if response.status_code == 401 else response.text[:200],
            )
        location = response.headers.get("location") or ""
        if "require=SMS_CODE" in location:
            raise LoginError("login", response.status_code, "当前设备需要短信验证，请稍后重试或改用令牌导入")
        if not location:
            try:
                location = (response.json() or {}).get("location") or ""
            except ValueError:
                location = ""
        code = _query_param(location, "code")
        if not code:
            raise LoginError("login", response.status_code, "登录成功但未返回授权码")

        response = self._sess.post(
            f"{BASE_ID}/api/token",
            data={
                "client_id": self.client_id, "grant_type": "authorization_code",
                "code": code, "code_verifier": code_verifier,
            },
            headers={**self._idaas_headers(), "content-type": "application/x-www-form-urlencoded"},
            timeout=self.timeout,
        )
        if response.status_code != 200:
            raise LoginError("token", response.status_code, response.text[:200])
        self._sync_parent_domain_cookies()
        try:
            tokens = response.json()
        except ValueError as err:
            raise LoginError("token", response.status_code, "登录服务返回了非 JSON 响应") from err
        if not tokens.get("access_token"):
            raise LoginError("token", response.status_code, "登录响应缺少 access_token")
        return tokens

    def exchange_scope_token(
        self, scope: str, audience: str, *, client_type: str | None = None
    ) -> dict:
        """Exchange the login session cookies for a short-lived service token.

        The VSS real-time-signal API is protected by a separate OAuth audience
        (``vss:get-batch``).  The main access/refresh tokens cannot be used for
        that exchange; it needs the sso_token session cookie created by a
        password login, as documented by the ha-lixiang reference.
        """
        client_key = client_type if client_type in APP_LOGIN_PARAMS else self.app_type
        client_id, _, redirect_uri = APP_LOGIN_PARAMS[client_key]
        response = self._sess.post(
            f"{BASE_ID}/api/auth",
            data={
                "prompt": "none",
                "redirect_uri": redirect_uri,
                "scope": scope,
                "response_type": "token",
                "device_id": self.device_id,
                "client_id": client_id,
                "audience": audience,
            },
            headers={
                "idaas-data": (
                    f"model_name=OpenHarmony;device_id={self.device_id};"
                    f"app_version={APP_VERSION};client_id={client_id};"
                    f"sdk_version={SDK_VERSION};timestamp={int(time.time() * 1000)}"
                ),
                "origin": BASE_ACCT,
                "referer": BASE_ACCT + "/",
                "x-requested-with": "XMLHttpRequest",
                "User-Agent": f"m01/{APP_VERSION}",
                "content-type": "application/x-www-form-urlencoded",
            },
            allow_redirects=False,
            timeout=self.timeout,
        )
        location = response.headers.get("location") or ""
        parsed = urlparse(location)
        params = dict(parse_qsl(parsed.fragment))
        token = params.get("access_token") or ""
        if not token:
            hints = {
                key: value
                for key, value in {
                    **dict(parse_qsl(parsed.query)),
                    **params,
                }.items()
                if key in ("error", "error_description", "login_required")
            }
            detail = " ".join(f"{key}={value}" for key, value in hints.items()) or (
                f"HTTP {response.status_code}"
            )
            raise LoginError("scope", response.status_code, f"换取服务授权失败（{detail}）")
        self._sync_parent_domain_cookies()
        return params

    def refresh(self, refresh_token: str) -> dict:
        response = self._sess.post(
            f"{BASE_ID}/api/token",
            data={
                "client_id": self.client_id, "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            headers={**self._idaas_headers(), "content-type": "application/x-www-form-urlencoded"},
            timeout=self.timeout,
        )
        if response.status_code != 200:
            raise LoginError("refresh", response.status_code, response.text[:200])
        self._sync_parent_domain_cookies()
        try:
            tokens = response.json()
        except ValueError as err:
            raise LoginError("refresh", response.status_code, "刷新响应不是 JSON") from err
        if not tokens.get("access_token"):
            raise LoginError("refresh", response.status_code, "刷新响应缺少 access_token")
        return tokens
