"""Notifications and the activity feed."""

from __future__ import annotations

from saferide.domain import Activity, ActivityKind, User
from saferide.services.base import Service


class ActivityService(Service):
    def record(
        self, user_id: str, kind: ActivityKind, message: str, ride_id: str | None = None
    ) -> None:
        self.repos.activities.add(
            Activity(
                user_id=user_id,
                kind=kind,
                message=message,
                ride_id=ride_id,
                created_at=self.now(),
            )
        )

    def recent(self, actor: User, limit: int = 30) -> list[Activity]:
        return self.repos.activities.for_user(actor.id)[:limit]

    def unread_count(self, actor: User) -> int:
        return sum(not item.read for item in self.repos.activities.for_user(actor.id))

    def mark_all_read(self, actor: User) -> None:
        with self.repos.storage.transaction():
            for item in self.repos.activities.for_user(actor.id):
                if not item.read:
                    item.mark_read()
                    self.repos.activities.update(item)
