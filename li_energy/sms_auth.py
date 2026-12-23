"""Browser-assisted SMS verification for a new Li Auto device.

The official H5 page owns the slider CAPTCHA and SMS code.  This manager keeps
the phone/password only in process memory long enough to poll the PAKE login
with the same device id; once the page has marked that device as trusted, the
next poll succeeds and the credentials are cleared.  Nothing here is written to
SQLite, and the SMS code is never seen by this application.
"""

from __future__ import annotations

import secrets
import threading
import time
from typing import Any

from .auth import AuthError, SmsRequiredError, login_with_password
from .db import Database


class SmsChallengeManager:
    TTL_SECONDS = 900
    MIN_ATTEMPT_SECONDS = 3.5
    MAX_AUTO_ATTEMPTS = 20
    MAX_ITEMS = 8

    def __init__(self, db: Database) -> None:
        self.db = db
        self._lock = threading.Lock()
        self._items: dict[str, dict[str, Any]] = {}

    # ------------------------------------------------------------ lifecycle
    def start(
        self, *, phone: str, password: str, xdev: str, verify_url: str, alt_url: str,
        app_type: str = "lixiang",
    ) -> dict[str, Any]:
        with self._lock:
            self._cleanup_locked()
            for cid, item in list(self._items.items()):
                if item.get("phone") == phone:
                    self._drop_locked(cid)
            while len(self._items) >= self.MAX_ITEMS:
                self._drop_locked(next(iter(self._items)))
            challenge_id = secrets.token_urlsafe(24)
            now_wall = time.time()
            timer = threading.Timer(self.TTL_SECONDS, self.cancel, args=(challenge_id,))
            timer.daemon = True
            self._items[challenge_id] = {
                "id": challenge_id,
                "phone": phone,
                "password": password,
                "xdev": xdev,
                "app_type": app_type,
                "verify_url": verify_url,
                "alt_url": alt_url,
                "created_at": now_wall,
                "expires_at": now_wall + self.TTL_SECONDS,
                "attempts": 0,
                "next_attempt_at": 0.0,
                "status": "pending",
                "message": "等待你在理想官方页面完成滑块与短信验证。",
                "connection": None,
                "timer": timer,
            }
            timer.start()
            return self._public_locked(self._items[challenge_id])

    def status(self, challenge_id: str, *, force: bool = False) -> dict[str, Any]:
        with self._lock:
            self._cleanup_locked()
            item = self._items.get(challenge_id)
            if not item:
                return self._expired(challenge_id)
            if item["status"] in ("success", "error"):
                return self._public_locked(item)

            now = time.monotonic()
            if force:
                item["attempts"] = 0
                item["next_attempt_at"] = 0.0
                if item["status"] == "needs_retry":
                    item["status"] = "pending"
                    item["message"] = "重新开始检测设备信任状态…"
            if item["status"] == "needs_retry" and not force:
                return self._public_locked(item)
            if not force and now < item["next_attempt_at"]:
                return self._public_locked(item)
            if not force and item["attempts"] >= self.MAX_AUTO_ATTEMPTS:
                item["status"] = "needs_retry"
                item["message"] = (
                    "自动检测次数已用完。完成官方页面验证后，点击「我已验证，立即检测」。"
                )
                return self._public_locked(item)

            item["attempts"] += 1
            phone = item["phone"]
            password = item["password"]
            xdev = item["xdev"]
            app_type = item.get("app_type") or "lixiang"
            # Keep the lock through this short network call so Cancel and other
            # status polls cannot race a successful token write.
            try:
                connection = login_with_password(
                    self.db, phone, password, device_id=xdev, app_type=app_type
                )
            except SmsRequiredError:
                item["next_attempt_at"] = time.monotonic() + self.MIN_ATTEMPT_SECONDS
                if item["attempts"] >= self.MAX_AUTO_ATTEMPTS:
                    item["status"] = "needs_retry"
                    item["message"] = (
                        "自动检测次数已用完。完成官方页面验证后，点击「我已验证，立即检测」。"
                    )
                else:
                    item["message"] = (
                        "设备尚未受信任。请在官方页面完成滑块与短信验证，"
                        "登录成功后稍等片刻，软件会自动继续检测。"
                    )
                return self._public_locked(item)
            except AuthError as err:
                if err.code in ("rate_limited", "network"):
                    wait = 30 if err.code == "rate_limited" else 6
                    item["next_attempt_at"] = time.monotonic() + wait
                    item["message"] = (
                        "登录接口限流，已暂缓检测；稍后点击「我已验证，立即检测」。"
                        if err.code == "rate_limited"
                        else "登录服务暂时不可用，稍后会自动重试。"
                    )
                    return self._public_locked(item)
                self._mark_error(item, str(err))
                return self._public_locked(item)
            except Exception as err:  # noqa: BLE001
                self._mark_error(item, f"验证状态检测失败：{err}")
                return self._public_locked(item)

            item["status"] = "success"
            item["message"] = "设备已验证，登录成功。"
            item["connection"] = connection
            item["password"] = ""
            item["phone"] = ""
            return self._public_locked(item)

    def cancel(self, challenge_id: str) -> bool:
        with self._lock:
            return self._drop_locked(challenge_id)

    def clear_for_phone(self, phone: str) -> None:
        with self._lock:
            for cid, item in list(self._items.items()):
                if item.get("phone") == phone:
                    self._drop_locked(cid)

    def clear_all(self) -> None:
        with self._lock:
            for cid in list(self._items):
                self._drop_locked(cid)

    # ------------------------------------------------------------- internals
    def _mark_error(self, item: dict[str, Any], message: str) -> None:
        item["status"] = "error"
        item["message"] = message
        item["password"] = ""
        item["phone"] = ""

    def _cleanup_locked(self) -> None:
        now = time.time()
        for cid, item in list(self._items.items()):
            if item["expires_at"] <= now:
                self._drop_locked(cid)

    def _drop_locked(self, challenge_id: str) -> bool:
        item = self._items.pop(challenge_id, None)
        if item is None:
            return False
        timer = item.pop("timer", None)
        if timer is not None:
            timer.cancel()
        item["password"] = ""
        item["phone"] = ""
        item["connection"] = None
        return True

    def _expired(self, challenge_id: str) -> dict[str, Any]:
        return {
            "id": challenge_id,
            "status": "expired",
            "message": "验证会话已过期，请关闭后重新发起登录。",
            "attempts": 0,
            "expires_in": 0,
            "verify_url": "",
            "alt_url": "",
            "connection": None,
        }

    def _public_locked(self, item: dict[str, Any]) -> dict[str, Any]:
        remaining = max(0, int(item["expires_at"] - time.time()))
        return {
            "id": item["id"],
            "status": item["status"],
            "message": item["message"],
            "attempts": item["attempts"],
            "expires_in": remaining,
            "login_identity": item.get("app_type") or "lixiang",
            "verify_url": item["verify_url"],
            "alt_url": item["alt_url"],
            "connection": item["connection"] if item["status"] == "success" else None,
        }
