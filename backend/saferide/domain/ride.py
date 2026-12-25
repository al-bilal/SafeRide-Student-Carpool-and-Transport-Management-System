"""Ride entity with encapsulated seat accounting and status transitions."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, ClassVar, Self

from saferide.domain.base import Entity
from saferide.domain.enums import RideStatus
from saferide.exceptions import RideError, ValidationError


class Ride(Entity):
    """A trip offered by a driver.

    ``available_seats`` has no setter. It changes only through :meth:`reserve_seats`
    and :meth:`release_seats`, which keep it between zero and ``seats_offered``.
    """

    ID_PREFIX = "RID"
    #: Assumed length of a city trip, used to detect overlapping rides.
    TRIP_WINDOW: ClassVar[timedelta] = timedelta(minutes=90)
    MAX_FUEL_EXPENSE: ClassVar[Decimal] = Decimal("50000")
    MAX_DAYS_AHEAD: ClassVar[int] = 90

    def __init__(
        self,
        *,
        driver_id: str,
        vehicle_id: str,
        departure: str,
        destination: str,
        travel_date: date,
        departure_time: time,
        vehicle_capacity: int,
        seats_offered: int,
        fuel_expense: Decimal | str | int,
        notes: str = "",
        available_seats: int | None = None,
        status: RideStatus = RideStatus.SCHEDULED,
        entity_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(entity_id, created_at)
        self._driver_id = driver_id
        self._vehicle_id = vehicle_id
        self._departure, self._destination = self.validate_route(departure, destination)
        self._travel_date = travel_date
        self._departure_time = departure_time.replace(second=0, microsecond=0)
        self._vehicle_capacity = vehicle_capacity
        self._seats_offered = self.validate_seats(seats_offered, vehicle_capacity)
        self._available_seats = self._seats_offered if available_seats is None else available_seats
        if not 0 <= self._available_seats <= self._seats_offered:
            raise ValidationError("Available seats are inconsistent with seats offered.")
        self._fuel_expense = self.validate_fuel_expense(fuel_expense)
        self._notes = self.validate_notes(notes)
        self._status = RideStatus(status)

    # -- static rules --------------------------------------------------------------
    @staticmethod
    def validate_route(departure: str, destination: str) -> tuple[str, str]:
        start = Entity.require_text(departure, "departure", minimum=2, maximum=60)
        end = Entity.require_text(destination, "destination", minimum=2, maximum=60)
        if start.casefold() == end.casefold():
            raise ValidationError(
                "Departure and destination must be different.", field="destination"
            )
        return start, end

    @staticmethod
    def validate_seats(seats: int, vehicle_capacity: int) -> int:
        if not 1 <= seats <= vehicle_capacity - 1:
            raise ValidationError(
                f"Offer between 1 and {vehicle_capacity - 1} seats in this vehicle.",
                field="seats_offered",
            )
        return seats

    @staticmethod
    def validate_fuel_expense(value: Decimal | str | int) -> Decimal:
        try:
            amount = Decimal(str(value))
        except InvalidOperation:
            raise ValidationError("Fuel expense must be a number.", field="fuel_expense") from None
        if not amount.is_finite() or not 0 <= amount <= Ride.MAX_FUEL_EXPENSE:
            raise ValidationError(
                f"Fuel expense must be between 0 and {Ride.MAX_FUEL_EXPENSE}.",
                field="fuel_expense",
            )
        if amount != amount.quantize(Decimal("0.01")):
            raise ValidationError(
                "Fuel expense can have at most two decimal places.", field="fuel_expense"
            )
        return amount.quantize(Decimal("0.01"))

    @staticmethod
    def validate_notes(notes: str) -> str:
        cleaned = notes.strip()
        if len(cleaned) > 300:
            raise ValidationError("Notes must be at most 300 characters.", field="notes")
        return cleaned

    # -- read-only state -----------------------------------------------------------
    @property
    def driver_id(self) -> str:
        return self._driver_id

    @property
    def vehicle_id(self) -> str:
        return self._vehicle_id

    @property
    def departure(self) -> str:
        return self._departure

    @property
    def destination(self) -> str:
        return self._destination

    @property
    def route(self) -> str:
        return f"{self._departure} to {self._destination}"

    @property
    def travel_date(self) -> date:
        return self._travel_date

    @property
    def departure_time(self) -> time:
        return self._departure_time

    @property
    def departure_at(self) -> datetime:
        return datetime.combine(self._travel_date, self._departure_time)

    @property
    def vehicle_capacity(self) -> int:
        return self._vehicle_capacity

    @property
    def seats_offered(self) -> int:
        return self._seats_offered

    @property
    def available_seats(self) -> int:
        return self._available_seats

    @property
    def booked_seats(self) -> int:
        return self._seats_offered - self._available_seats

    @property
    def fuel_expense(self) -> Decimal:
        return self._fuel_expense

    @property
    def notes(self) -> str:
        return self._notes

    @property
    def status(self) -> RideStatus:
        return self._status

    # -- behaviour -----------------------------------------------------------------
    def has_departed(self, now: datetime) -> bool:
        return self.departure_at <= now

    def is_open(self, now: datetime) -> bool:
        """Still scheduled and not yet departed."""
        return self._status is RideStatus.SCHEDULED and not self.has_departed(now)

    def overlaps(self, other: Ride) -> bool:
        return abs(self.departure_at - other.departure_at) < self.TRIP_WINDOW

    def _require_scheduled(self) -> None:
        if self._status is not RideStatus.SCHEDULED:
            raise RideError(f"This ride is already {self._status.value}.")

    def reserve_seats(self, count: int) -> None:
        self._require_scheduled()
        if count < 1:
            raise RideError("Seat count must be positive.")
        if count > self._available_seats:
            raise RideError(f"Only {self._available_seats} seat(s) are still available.")
        self._available_seats -= count

    def release_seats(self, count: int) -> None:
        self._require_scheduled()
        if not 1 <= count <= self.booked_seats:
            raise RideError("Cannot release more seats than are booked.")
        self._available_seats += count

    def edit(
        self,
        *,
        departure: str,
        destination: str,
        travel_date: date,
        departure_time: time,
        vehicle_id: str,
        vehicle_capacity: int,
        seats_offered: int,
        fuel_expense: Decimal | str | int,
        notes: str,
    ) -> None:
        """Replace the editable details, validating everything before changing anything."""
        self._require_scheduled()
        start, end = self.validate_route(departure, destination)
        seats = self.validate_seats(seats_offered, vehicle_capacity)
        booked = self.booked_seats
        if seats < booked:
            raise RideError(f"{booked} seat(s) are already confirmed; you cannot offer fewer.")
        fuel = self.validate_fuel_expense(fuel_expense)
        text = self.validate_notes(notes)
        self._departure, self._destination = start, end
        self._travel_date = travel_date
        self._departure_time = departure_time.replace(second=0, microsecond=0)
        self._vehicle_id, self._vehicle_capacity = vehicle_id, vehicle_capacity
        self._seats_offered, self._available_seats = seats, seats - booked
        self._fuel_expense, self._notes = fuel, text

    def cancel(self) -> None:
        self._require_scheduled()
        self._status = RideStatus.CANCELLED
        self._available_seats = self._seats_offered

    def complete(self, now: datetime) -> None:
        self._require_scheduled()
        if not self.has_departed(now):
            raise RideError("A ride can be completed only after its departure time.")
        self._status = RideStatus.COMPLETED

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "driver_id": self.driver_id,
            "vehicle_id": self.vehicle_id,
            "departure": self.departure,
            "destination": self.destination,
            "travel_date": self.travel_date.isoformat(),
            "departure_time": self.departure_time.strftime("%H:%M"),
            "vehicle_capacity": self.vehicle_capacity,
            "seats_offered": self.seats_offered,
            "available_seats": self.available_seats,
            "fuel_expense": str(self.fuel_expense),
            "notes": self.notes,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(
            driver_id=data["driver_id"],
            vehicle_id=data["vehicle_id"],
            departure=data["departure"],
            destination=data["destination"],
            travel_date=date.fromisoformat(data["travel_date"]),
            departure_time=time.fromisoformat(data["departure_time"]),
            vehicle_capacity=int(data["vehicle_capacity"]),
            seats_offered=int(data["seats_offered"]),
            available_seats=int(data["available_seats"]),
            fuel_expense=Decimal(data["fuel_expense"]),
            notes=data["notes"],
            status=RideStatus(data["status"]),
            entity_id=data["id"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )
