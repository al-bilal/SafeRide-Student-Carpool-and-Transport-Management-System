"""Enumerations shared across the domain."""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    DRIVER = "driver"
    PASSENGER = "passenger"


class VehicleType(StrEnum):
    HATCHBACK = "hatchback"
    SEDAN = "sedan"
    SUV = "suv"
    VAN = "van"


class RideStatus(StrEnum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class BookingStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class ActivityKind(StrEnum):
    ACCOUNT = "account"
    VEHICLE = "vehicle"
    RIDE = "ride"
    BOOKING = "booking"
