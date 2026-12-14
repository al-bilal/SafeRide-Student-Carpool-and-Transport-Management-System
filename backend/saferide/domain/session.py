"""A signed-in session. Only a hash of the token is ever stored."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Self

from saferide.domain.base import Entity


class Session(Entity):
    ID_PREFIX = "SES"

    def __init__(
        self,
        *,
        user_id: str,
        token_hash: str,
        expires_at: datetime,
        entity_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(entity_id, created_at)
        self._user_id = user_id
        self._token_hash = token_hash
        self._expires_at = expires_at

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def token_hash(self) -> str:
        return self._token_hash

    @property
    def expires_at(self) -> datetime:
        return self._expires_at

    def is_expired(self, now: datetime) -> bool:
        return self._expires_at <= now

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "token_hash": self.token_hash,
            "expires_at": self.expires_at.isoformat(),
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(
            user_id=data["user_id"],
            token_hash=data["token_hash"],
            expires_at=datetime.fromisoformat(data["expires_at"]),
            entity_id=data["id"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )
