"""Small local encrypted vault for tokens and session cookies.

Only the encrypted blob is written to SQLite.  The key lives beside the
database with owner-only permissions where the OS supports it.  This protects
credentials at rest; it is not a defense against malware already running as
the same desktop user.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from .config import VAULT_KEY_PATH


class Vault:
    def __init__(self, key_path: Path = VAULT_KEY_PATH) -> None:
        self.key_path = Path(key_path)

    def _key(self) -> bytes:
        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        if self.key_path.exists():
            return self.key_path.read_bytes().strip()
        key = Fernet.generate_key()
        try:
            fd = os.open(self.key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            return self.key_path.read_bytes().strip()
        with os.fdopen(fd, "wb") as fh:
            fh.write(key)
        try:
            os.chmod(self.key_path, 0o600)
        except OSError:
            pass
        return key

    def encrypt(self, data: dict[str, Any]) -> str:
        raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return Fernet(self._key()).encrypt(raw).decode("ascii")

    def decrypt(self, token: str) -> dict[str, Any]:
        if not token:
            return {}
        try:
            raw = Fernet(self._key()).decrypt(token.encode("ascii"))
            value = json.loads(raw.decode("utf-8"))
            return value if isinstance(value, dict) else {}
        except (InvalidToken, ValueError, TypeError):
            # A rotated/corrupt key must not crash the whole UI.  The user can
            # simply sign in again and replace the unusable secret blob.
            return {}
