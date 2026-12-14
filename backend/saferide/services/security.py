"""Password hashing behind an abstract interface."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from abc import ABC, abstractmethod
from typing import ClassVar

from saferide.exceptions import ValidationError


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str: ...

    @abstractmethod
    def verify(self, password: str, stored: str) -> bool: ...

    @staticmethod
    def check_strength(password: str) -> None:
        if not 8 <= len(password) <= 128:
            raise ValidationError("Password must be 8 to 128 characters.", field="password")
        if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            raise ValidationError(
                "Password must contain at least one letter and one number.", field="password"
            )


class Pbkdf2PasswordHasher(PasswordHasher):
    """PBKDF2-HMAC-SHA256 with a random salt, stored as ``algorithm$rounds$salt$hash``."""

    ALGORITHM: ClassVar[str] = "pbkdf2_sha256"
    DEFAULT_ITERATIONS: ClassVar[int] = 600_000

    def __init__(self, iterations: int = DEFAULT_ITERATIONS) -> None:
        self._iterations = iterations

    @staticmethod
    def _derive(password: str, salt: bytes, iterations: int) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)

    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = self._derive(password, salt, self._iterations)
        encoded = (base64.b64encode(part).decode("ascii") for part in (salt, digest))
        return "$".join((self.ALGORITHM, str(self._iterations), *encoded))

    def verify(self, password: str, stored: str) -> bool:
        try:
            algorithm, iterations, salt, digest = stored.split("$")
            if algorithm != self.ALGORITHM:
                return False
            actual = self._derive(password, base64.b64decode(salt), int(iterations))
            return hmac.compare_digest(actual, base64.b64decode(digest))
        except ValueError:
            return False
