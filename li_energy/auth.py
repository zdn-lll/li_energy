"""Credential lifecycle: password sign-in, token import, encrypted persistence."""

from __future__ import annotations

import secrets as _secrets
import threading
from urllib.parse import urlencode

from .config import DEFAULT_APP_VERSION, now_iso
from .db import Database
from .key_suite import IdentityError, derive_identity
from .pake_login import (
    CLIENT_ID,
    LIVIS_CLIENT_ID,
    LIVIS_LOGIN_SCOPE,
    LIVIS_REDIRECT_URI,
    LOGIN_AUDIENCE,
    LOGIN_SCOPE,
    REDIRECT_URI,
    LixiangDirectLogin,
    LoginError,
)

_REFRESH_LOCK = threading.Lock()
ACCOUNT_BASE = "https://account.lixiang.com"
LOGIN_IDENTITIES = {"lixiang", "livis"}


def normalize_login_identity(value: str | None) -> str:
    text = str(value or "").strip().lower()
    return text if text in LOGIN_IDENTITIES else "lixiang"


class AuthError(RuntimeError):
    def __init__(self, message: str, *, code: str = "auth_error") -> None:
        super().__init__(message)
        self.code = code


class SmsRequiredError(AuthError):
    """New-device risk control requires the official browser SMS flow."""

    def __init__(self, xdev: str, app_type: str = "lixiang") -> None:
        self.xdev = xdev
        self.app_type = normalize_login_identity(app_type)
        self.verify_url, self.alt_url = build_web_login_urls(xdev, self.app_type)
        super().__init__(
            "该设备尚未受信任，需要先在理想官方页面完成滑块和短信验证。", code="sms_required"
        )


def build_web_login_urls(device_id: str, app_type: str = "lixiang") -> tuple[str, str]:
    """Official H5 login URLs that establish trust for our own device_id.

    For the Livis (理想同学) identity the trust page must use the Livis OAuth
    client too.  Using the main-App H5 URL here would sign the user's phone
    main App out even though the PAKE token exchange itself uses Livis.  The
    SMS challenge is performed by the user in a real browser; this app never
    receives or stores the SMS code.
    """
    if normalize_login_identity(app_type) == "livis":
        endpoint = ACCOUNT_BASE + "/app-auth/livis"
        # Same entry URL used by the Livis web client.  It lands on
        # /login/app/livis/identifier and binds authli_device_id from the query.
        primary = endpoint + "?" + urlencode({
            "client_id": LIVIS_CLIENT_ID,
            "audience": LOGIN_AUDIENCE,
            "scope": LIVIS_LOGIN_SCOPE,
            "device_id": device_id,
            "prompt": "login",
            "required_scope": LIVIS_LOGIN_SCOPE,
        })
        alternative = endpoint + "?" + urlencode({
            "client_id": LIVIS_CLIENT_ID,
            "audience": LOGIN_AUDIENCE,
            "scope": LIVIS_LOGIN_SCOPE,
            "device_id": device_id,
        })
        return primary, alternative
    endpoint = ACCOUNT_BASE + "/app-auth"
    primary = endpoint + "?" + urlencode({
        "mode": "h5",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": LOGIN_SCOPE,
        "audience": LOGIN_AUDIENCE,
        "device_id": device_id,
    })
    alternative = endpoint + "?" + urlencode({
        "mode": "h5",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "device_id": device_id,
    })
    return primary, alternative


def mask_phone(phone: str) -> str:
    text = "".join(ch for ch in str(phone or "") if ch.isdigit() or ch == "+")
    if len(text) >= 7:
        return text[:3] + "****" + text[-4:]
    return text[:2] + "***" if text else ""


def _hint(value: str) -> str:
    value = str(value or "")
    if len(value) <= 8:
        return value
    return value[:4] + "…" + value[-4:]


def public_connection(db: Database) -> dict:
    secrets = db.load_secrets()
    settings = db.get_settings()
    return {
        "has_token": bool(secrets.get("access_token")),
        "has_refresh": bool(secrets.get("refresh_token")),
        "has_identity": bool(secrets.get("hac_key") and secrets.get("key_id") and secrets.get("xdev")),
        "ready": bool(
            secrets.get("access_token") and secrets.get("hac_key")
            and secrets.get("key_id") and secrets.get("xdev")
        ),
        "account_label": secrets.get("account_label") or settings.get("account_label") or "",
        "xdev_hint": _hint(secrets.get("xdev", "")),
        "key_id_hint": _hint(secrets.get("key_id", "")),
        "login_at": secrets.get("login_at", ""),
        "app_version": settings.get("app_version") or DEFAULT_APP_VERSION,
        "login_identity": normalize_login_identity(
            secrets.get("login_identity") or settings.get("login_identity")
        ),
    }


def _store_identity(
    db: Database,
    *,
    access_token: str,
    refresh_token: str,
    xdev: str,
    hac_key: str,
    key_id: str,
    cookies: list | None,
    app_version: str,
    account_label: str,
    login_identity: str = "lixiang",
) -> dict:
    db.save_secrets({
        "access_token": access_token,
        "x_chj_token": access_token,
        "refresh_token": refresh_token,
        "hac_key": hac_key,
        "key_id": key_id,
        "xdev": xdev,
        "session_cookies": cookies or [],
        "account_label": account_label,
        "login_at": now_iso(),
        "app_version": app_version,
        "login_identity": normalize_login_identity(login_identity),
    })
    db.update_settings({
        "account_label": account_label,
        "app_version": app_version or DEFAULT_APP_VERSION,
        "login_xdev": xdev,
        "login_identity": normalize_login_identity(login_identity),
    })
    return public_connection(db)


def _login_xdev(db: Database, explicit: str | None = None) -> str:
    """Pick and persist the device id used by both PAKE and the H5 SMS page."""
    existing = db.load_secrets()
    settings = db.get_settings()
    xdev = str(explicit or existing.get("xdev") or settings.get("login_xdev") or "").strip()
    if not xdev:
        xdev = _secrets.token_hex(16)
    if settings.get("login_xdev") != xdev:
        db.update_settings({"login_xdev": xdev})
    return xdev


def _attempt_password_login(phone: str, password: str, xdev: str, app_type: str = "lixiang"):
    login = LixiangDirectLogin(device_id=xdev, app_type=normalize_login_identity(app_type))
    try:
        tokens = login.login(phone, password)
    except LoginError as err:
        detail = str(err.detail or err)
        status = getattr(err, "status", 0)
        if "SMS_CODE" in detail or "短信" in detail or (err.step == "login" and status == 300):
            raise SmsRequiredError(xdev, app_type) from err
        if status == 401 or "密码错误" in detail:
            raise AuthError("手机号或密码不正确", code="bad_credentials") from err
        if status == 429 or "Too Many" in detail or "频繁" in detail:
            raise AuthError("登录接口被限流，请稍后再试", code="rate_limited") from err
        raise AuthError(f"登录失败：{detail}", code="login_failed") from err
    except Exception as err:  # noqa: BLE001
        raise AuthError(f"登录服务暂时不可用：{err}", code="network") from err
    if not tokens.get("access_token"):
        raise AuthError("登录成功但缺少 access_token", code="login_failed")
    return login, tokens


def _finish_password_login(
    db: Database, phone: str, xdev: str, login, tokens: dict, app_type: str = "lixiang"
) -> dict:
    access_token = str(tokens.get("access_token") or "")
    refresh_token = str(tokens.get("refresh_token") or "")
    app_type = normalize_login_identity(app_type)
    try:
        hac_key, key_id = derive_identity(xdev, access_token, app_type)
    except IdentityError as err:
        raise AuthError(f"登录成功，但签名身份派生失败：{err}", code="identity_failed") from err
    return _store_identity(
        db,
        access_token=access_token, refresh_token=refresh_token,
        xdev=xdev, hac_key=hac_key, key_id=key_id,
        cookies=login.export_session_cookies(),
        app_version=db.get_settings().get("app_version") or DEFAULT_APP_VERSION,
        account_label=mask_phone(phone),
        login_identity=app_type,
    )


def login_with_password(
    db: Database,
    phone: str,
    password: str,
    *,
    device_id: str | None = None,
    app_type: str | None = None,
) -> dict:
    """Phone + password login.

    A new device raises ``SmsRequiredError`` carrying the official H5 URL.
    Passing the same ``device_id`` after the user finishes that page lets the
    server's device-trust check succeed and returns the stored connection.
    """
    phone = str(phone or "").strip()
    if not phone or not password:
        raise AuthError("请输入手机号和密码", code="missing_input")
    xdev = _login_xdev(db, device_id)
    if app_type is None:
        app_type = db.get_settings().get("login_identity") or "lixiang"
    app_type = normalize_login_identity(app_type)
    login, tokens = _attempt_password_login(phone, password, xdev, app_type)
    return _finish_password_login(db, phone, xdev, login, tokens, app_type)


def import_access_token(
    db: Database,
    access_token: str,
    *,
    refresh_token: str = "",
    xdev: str = "",
    hac_key: str = "",
    key_id: str = "",
    login_identity: str = "lixiang",
) -> dict:
    access_token = str(access_token or "").strip()
    if not access_token:
        raise AuthError("请粘贴 access_token", code="missing_input")
    existing = db.load_secrets()
    xdev = str(xdev or existing.get("xdev") or "").strip() or _secrets.token_hex(16)
    hac_key = str(hac_key or "").strip()
    key_id = str(key_id or "").strip()
    login_identity = normalize_login_identity(login_identity)
    if not (hac_key and key_id):
        try:
            hac_key, key_id = derive_identity(xdev, access_token, login_identity)
        except IdentityError as err:
            raise AuthError(
                f"无法用该令牌派生签名身份：{err}。如已有签名身份，请同时填写 hac_key 与 key_id。",
                code="identity_failed",
            ) from err
    cookies = existing.get("session_cookies", []) if existing.get("xdev") == xdev else []
    return _store_identity(
        db,
        access_token=access_token,
        refresh_token=str(refresh_token or existing.get("refresh_token") or ""),
        xdev=xdev, hac_key=hac_key, key_id=key_id,
        cookies=cookies,
        app_version=db.get_settings().get("app_version") or DEFAULT_APP_VERSION,
        account_label=existing.get("account_label") or "令牌导入",
        login_identity=login_identity,
    )


def refresh_stored_session(db: Database) -> str:
    """Refresh the main bearer once; returns the new access token."""
    with _REFRESH_LOCK:
        secrets = db.load_secrets()
        refresh_token = str(secrets.get("refresh_token") or "")
        xdev = str(secrets.get("xdev") or "")
        if not refresh_token or not xdev:
            raise AuthError("登录已过期，且没有可用的 refresh_token，请重新登录", code="reauth_required")
        login = LixiangDirectLogin(
            device_id=xdev,
            app_type=normalize_login_identity(
                secrets.get("login_identity") or "lixiang"
            ),
        )
        login.import_session_cookies(secrets.get("session_cookies") or [])
        try:
            tokens = login.refresh(refresh_token)
        except LoginError as err:
            status = getattr(err, "status", 0)
            if status == 429:
                raise AuthError("刷新登录态被限流，请稍后再试", code="rate_limited") from err
            if status >= 500:
                raise AuthError("登录服务暂时不可用，请稍后再试", code="network") from err
            raise AuthError("登录态已过期，请重新登录", code="reauth_required") from err
        except Exception as err:  # noqa: BLE001
            raise AuthError(f"刷新登录态时网络异常：{err}", code="network") from err
        access_token = str(tokens.get("access_token") or "")
        if not access_token:
            raise AuthError("刷新响应缺少 access_token，请重新登录", code="reauth_required")
        db.update_secrets({
            "access_token": access_token,
            "x_chj_token": access_token,
            "refresh_token": str(tokens.get("refresh_token") or refresh_token),
            "session_cookies": login.export_session_cookies(),
            "login_at": now_iso(),
        })
        return access_token


def clear_credentials(db: Database) -> None:
    db.save_secrets({})
    db.update_settings({"account_label": ""})


def client_from_store(db: Database):
    from .li_client import LiApiClient

    settings = db.get_settings()
    secrets = db.load_secrets()
    return LiApiClient(
        settings.get("vin", ""),
        secrets.get("access_token", ""),
        secrets.get("hac_key", ""),
        secrets.get("key_id", ""),
        secrets.get("xdev", ""),
        x_chj_token=secrets.get("x_chj_token", ""),
        app_version=settings.get("app_version") or DEFAULT_APP_VERSION,
    )
