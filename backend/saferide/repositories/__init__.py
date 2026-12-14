"""Persistence: abstract repository, JSON storage and concrete repositories."""

from saferide.repositories.base import Repository
from saferide.repositories.json_repository import JsonRepository
from saferide.repositories.postgres import PostgresStorage
from saferide.repositories.repositories import (
    ActivityRepository,
    BookingRepository,
    RideRepository,
    SessionRepository,
    UserRepository,
    VehicleRepository,
)
from saferide.repositories.storage import JSONStorage, Storage

__all__ = [
    "ActivityRepository",
    "BookingRepository",
    "JSONStorage",
    "JsonRepository",
    "PostgresStorage",
    "Repository",
    "RideRepository",
    "SessionRepository",
    "Storage",
    "UserRepository",
    "VehicleRepository",
]
