"""Shared plumbing for services: repositories, clock and authorisation checks."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from saferide.config import local_now
from saferide.domain import User
from saferide.exceptions import AuthorizationError
from saferide.repositories import (
    ActivityRepository,
    BookingRepository,
    JSONStorage,
    RideRepository,
    SessionRepository,
    UserRepository,
    VehicleRepository,
)

Clock = Callable[[], datetime]


def system_clock() -> datetime:
    """Local wall-clock time. Tests and demo seeding inject their own clock."""
    return local_now()


@dataclass(frozen=True)
class Repositories:
    """Composition of every repository over one shared storage."""

    storage: JSONStorage
    users: UserRepository
    vehicles: VehicleRepository
    rides: RideRepository
    bookings: BookingRepository
    activities: ActivityRepository
    sessions: SessionRepository

    @classmethod
    def over(cls, storage: JSONStorage) -> Repositories:
        return cls(
            storage=storage,
            users=UserRepository(storage),
            vehicles=VehicleRepository(storage),
            rides=RideRepository(storage),
            bookings=BookingRepository(storage),
            activities=ActivityRepository(storage),
            sessions=SessionRepository(storage),
        )


class Service:
    """Base class for services."""

    def __init__(self, repos: Repositories, clock: Clock = system_clock) -> None:
        self.repos = repos
        self.now = clock

    @staticmethod
    def require(actor: User, capability: str) -> None:
        """Authorise by asking the user object, whose answer depends on its subclass."""
        if not actor.can(capability):
            raise AuthorizationError(f"A {actor.role.value} account cannot do this.")

    @staticmethod
    def require_owner(owner_id: str, actor: User, what: str) -> None:
        if owner_id != actor.id:
            raise AuthorizationError(f"You can only manage your own {what}.")
