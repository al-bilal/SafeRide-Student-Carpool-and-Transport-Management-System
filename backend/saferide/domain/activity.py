"""A notification / activity-feed entry addressed to one user."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Self

from saferide.domain.base import Entity
from saferide.domain.enums import ActivityKind


class Activity(Entity):
    ID_PREFIX = "ACT"

    def __init__(
        self,
        *,
        user_id: str,
        kind: ActivityKind,
        message: str,
        ride_id: str | None = None,
        read: bool = False,
        entity_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(entity_id, created_at)
        self._user_id = user_id
        self._kind = ActivityKind(kind)
        self._message = message
        self._ride_id = ride_id
        self._read = read

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def kind(self) -> ActivityKind:
        return self._kind

    @property
    def message(self) -> str:
        return self._message

    @property
    def ride_id(self) -> str | None:
        return self._ride_id

    @property
    def read(self) -> bool:
        return self._read

    def mark_read(self) -> None:
        self._read = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "kind": self.kind.value,
            "message": self.message,
            "ride_id": self.ride_id,
            "read": self.read,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(
            user_id=data["user_id"],
            kind=ActivityKind(data["kind"]),
            message=data["message"],
            ride_id=data.get("ride_id"),
            read=bool(data["read"]),
            entity_id=data["id"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )
