"""Read models: domain objects joined together, with privacy rules applied once."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from saferide.domain import (
    Booking,
    Expense,
    ExpenseCalculator,
    Ride,
    User,
    Vehicle,
)
from saferide.services.base import Repositories


@dataclass(frozen=True)
class PassengerSeat:
    booking: Booking
    passenger: User
    phone: str | None


@dataclass(frozen=True)
class RideView:
    ride: Ride
    driver: User
    vehicle: Vehicle
    expense: Expense
    departed: bool
    driver_phone: str | None = None
    my_booking: Booking | None = None
    #: Filled only for the ride's own driver.
    requests: list[PassengerSeat] = field(default_factory=list)
    #: What a passenger would pay for 1, 2, ... seats if accepted now.
    quotes: dict[int, Decimal] = field(default_factory=dict)


@dataclass(frozen=True)
class BookingView:
    booking: Booking
    ride: Ride
    driver: User
    vehicle: Vehicle
    passenger: User
    departed: bool
    driver_phone: str | None
    passenger_phone: str | None
    can_cancel: bool


class Directory:
    """A snapshot of all records, indexed with dictionaries for quick joins."""

    def __init__(self, repos: Repositories, calculator: ExpenseCalculator) -> None:
        self._calculator = calculator
        with repos.storage.transaction():
            self.users = {user.id: user for user in repos.users.list_all()}
            self.vehicles = {vehicle.id: vehicle for vehicle in repos.vehicles.list_all()}
            self.rides = {ride.id: ride for ride in repos.rides.list_all()}
            self.bookings = repos.bookings.list_all()

    def bookings_for(self, ride_id: str) -> list[Booking]:
        return [booking for booking in self.bookings if booking.ride_id == ride_id]

    def confirmed_seats(self, ride_id: str) -> int:
        return sum(b.seats for b in self.bookings_for(ride_id) if b.is_confirmed)

    def quotes_for(self, ride: Ride) -> dict[int, Decimal]:
        confirmed = self.confirmed_seats(ride.id)
        limit = min(ride.available_seats, Booking.MAX_SEATS_PER_REQUEST)
        return {
            seats: self._calculator.estimate_for_request(
                ride.id, ride.fuel_expense, confirmed, seats
            )
            for seats in range(1, limit + 1)
        }

    def expense_for(self, ride: Ride) -> Expense:
        return self._calculator.calculate(ride.id, ride.fuel_expense, self.confirmed_seats(ride.id))
