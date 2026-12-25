"""Fuel expense splitting.

The split policy is abstract (:class:`SplitStrategy`), so another policy can be added
without touching :class:`ExpenseCalculator` or any service.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal
from typing import ClassVar

from saferide.exceptions import ValidationError

PAISA = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class Expense:
    """Immutable breakdown of one ride's estimated fuel cost."""

    ride_id: str
    total: Decimal
    passenger_seats: int
    seat_share: Decimal
    driver_share: Decimal

    @property
    def participants(self) -> int:
        """The driver plus every confirmed passenger seat."""
        return self.passenger_seats + 1

    @property
    def passengers_total(self) -> Decimal:
        return self.seat_share * self.passenger_seats

    def share_for(self, seats: int) -> Decimal:
        return (self.seat_share * seats).quantize(PAISA)


class SplitStrategy(ABC):
    """A policy that divides a fuel total between the driver and passenger seats."""

    name: ClassVar[str]

    @abstractmethod
    def split(self, total: Decimal, passenger_seats: int) -> tuple[Decimal, Decimal]:
        """Return ``(share_per_passenger_seat, driver_share)``."""


class EqualSplitStrategy(SplitStrategy):
    """Everyone in the car pays the same.

    Shares are rounded down to the paisa and the driver absorbs the few paisa left
    over, so passengers always pay identical amounts and the parts add up exactly.
    """

    name = "equal"

    def split(self, total: Decimal, passenger_seats: int) -> tuple[Decimal, Decimal]:
        share = (total / (passenger_seats + 1)).quantize(PAISA, rounding=ROUND_DOWN)
        return share, total - share * passenger_seats


class ExpenseCalculator:
    """Builds :class:`Expense` objects using an injected :class:`SplitStrategy`."""

    def __init__(self, strategy: SplitStrategy | None = None) -> None:
        self._strategy = strategy or EqualSplitStrategy()

    @property
    def strategy_name(self) -> str:
        return self._strategy.name

    def calculate(self, ride_id: str, total: Decimal, passenger_seats: int) -> Expense:
        if total < 0:
            raise ValidationError("Fuel expense cannot be negative.", field="fuel_expense")
        if passenger_seats < 0:
            raise ValidationError("Passenger count cannot be negative.")
        total = total.quantize(PAISA)
        seat_share, driver_share = self._strategy.split(total, passenger_seats)
        if passenger_seats == 0:
            seat_share = Decimal("0.00")
        return Expense(ride_id, total, passenger_seats, seat_share, driver_share)

    def estimate_for_request(
        self, ride_id: str, total: Decimal, confirmed_seats: int, requested_seats: int
    ) -> Decimal:
        """What a request would cost if the driver accepted it now."""
        preview = self.calculate(ride_id, total, confirmed_seats + requested_seats)
        return preview.share_for(requested_seats)
