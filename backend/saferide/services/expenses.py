"""ExpenseService: keeps booking shares in step with ride participants."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from saferide.domain import (
    BookingStatus,
    Expense,
    ExpenseCalculator,
    Ride,
    RideStatus,
    Role,
    User,
)
from saferide.services.base import Clock, Repositories, Service, system_clock
from saferide.services.views import Directory


@dataclass(frozen=True)
class ExpenseLine:
    ride: Ride
    expense: Expense
    #: What the viewing user pays for this ride.
    my_share: Decimal
    #: False while a passenger's request is still pending.
    confirmed: bool


@dataclass(frozen=True)
class ExpenseReport:
    lines: list[ExpenseLine]
    upcoming_total: Decimal
    completed_total: Decimal
    #: Drivers only: what confirmed passengers contribute across these rides.
    recovered_total: Decimal


class ExpenseService(Service):
    def __init__(
        self, repos: Repositories, calculator: ExpenseCalculator, clock: Clock = system_clock
    ) -> None:
        super().__init__(repos, clock)
        self.calculator = calculator

    def recalculate(self, ride: Ride) -> Expense:
        """Re-split a ride's cost after its participants or fuel estimate change."""
        with self.repos.storage.transaction():
            bookings = self.repos.bookings.for_ride(ride.id)
            confirmed = sum(b.seats for b in bookings if b.is_confirmed)
            expense = self.calculator.calculate(ride.id, ride.fuel_expense, confirmed)
            for booking in bookings:
                if booking.is_confirmed:
                    booking.set_expense_share(expense.share_for(booking.seats))
                elif booking.status is BookingStatus.PENDING:
                    booking.set_expense_share(
                        self.calculator.estimate_for_request(
                            ride.id, ride.fuel_expense, confirmed, booking.seats
                        )
                    )
                else:
                    continue
                self.repos.bookings.update(booking)
        return expense

    def report(self, actor: User) -> ExpenseReport:
        directory = Directory(self.repos, self.calculator)
        lines: list[ExpenseLine] = []
        if actor.role is Role.DRIVER:
            for ride in directory.rides.values():
                if ride.driver_id == actor.id and ride.status is not RideStatus.CANCELLED:
                    expense = directory.expense_for(ride)
                    lines.append(ExpenseLine(ride, expense, expense.driver_share, True))
        else:
            for booking in directory.bookings:
                if booking.passenger_id == actor.id and (booking.is_active or booking.is_confirmed):
                    ride = directory.rides[booking.ride_id]
                    lines.append(
                        ExpenseLine(
                            ride,
                            directory.expense_for(ride),
                            booking.expense_share,
                            booking.is_confirmed,
                        )
                    )
        lines.sort(key=lambda line: line.ride.departure_at, reverse=True)
        zero = Decimal("0.00")
        confirmed = [line for line in lines if line.confirmed]
        return ExpenseReport(
            lines=lines,
            upcoming_total=sum(
                (x.my_share for x in confirmed if x.ride.status is RideStatus.SCHEDULED), zero
            ),
            completed_total=sum(
                (x.my_share for x in confirmed if x.ride.status is RideStatus.COMPLETED), zero
            ),
            recovered_total=sum((x.expense.passengers_total for x in lines), zero)
            if actor.role is Role.DRIVER
            else zero,
        )
