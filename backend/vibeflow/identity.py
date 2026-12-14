"""Native credential APIs only. Sessions exist only in the managed sidecar."""
import hashlib
import importlib
import secrets
import sys
import time
from typing import Protocol
from uuid import UUID

from pydantic import SecretStr

from .storage import Scope, Store


class Vault(Protocol):
    def set_password(self, service: str, username: str, password: str) -> None: ...
    def get_password(self, service: str, username: str) -> str | None: ...
    def delete_password(self, service: str, username: str) -> None: ...


class Unavailable(RuntimeError):
    pass


class CredentialStore:
    def __init__(self, db: Store):
        self.db = db

    def _native(self) -> Vault:
        module, name = {
            "win32": ("Windows", "WinVaultKeyring"),
            "darwin": ("macOS", "Keyring"),
            "linux": ("SecretService", "Keyring"),
        }[sys.platform]
        driver = getattr(importlib.import_module("keyring.backends." + module), name)
        if driver.priority <= 0:
            raise Unavailable()
        vault: Vault = driver()
        return vault

    def available(self) -> bool:
        try:
            self._native()
            return True
        except Exception:
            return False

    def _service(self, scope: Scope, ref: UUID) -> str:
        if not isinstance(ref, UUID):
            raise ValueError("invalid credential reference")
        return f"VibeFlow/{self.db.workspace(scope)}/{ref}"

    def save(self, scope: Scope, ref: UUID, value: SecretStr) -> None:
        service = self._service(scope, ref)
        try:
            self._native().set_password(service, scope.key, value.get_secret_value())
        except Exception:
            raise Unavailable("native credential store unavailable") from None

    def load(self, scope: Scope, ref: UUID) -> SecretStr | None:
        service = self._service(scope, ref)
        try:
            value = self._native().get_password(service, scope.key)
            return SecretStr(value) if value is not None else None
        except Exception:
            raise Unavailable("native credential store unavailable") from None

    def remove(self, scope: Scope, ref: UUID) -> None:
        service = self._service(scope, ref)
        try:
            self._native().delete_password(service, scope.key)
        except Exception:
            raise Unavailable("native credential store unavailable") from None


class Session:
    def __init__(self) -> None:
        self._digest = b""
        self._deadline = 0.0

    def issue(self) -> str:
        token = secrets.token_urlsafe(32)
        self._digest = hashlib.sha256(token.encode()).digest()
        self._deadline = time.monotonic() + 900
        return token

    def revoke(self) -> None:
        self._digest = b""
        self._deadline = 0

    def require(self, token: str) -> None:
        if time.monotonic() >= self._deadline or not secrets.compare_digest(
            self._digest, hashlib.sha256(token.encode()).digest()
        ):
            raise PermissionError("invalid session")
