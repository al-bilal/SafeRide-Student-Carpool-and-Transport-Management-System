"""Booking entity: a passenger's request for seats, modelled as a state machine."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, ClassVar, Self

from saferide.domain.base import Entity
from saferide.domain.enums import BookingStatus
from saferide.exceptions import BookingError, ValidationError


class Booking(Entity):
    """Status can only move along the arrows listed in ``TRANSITIONS``."""

    ID_PREFIX = "BKG"
    MAX_SEATS_PER_REQUEST: ClassVar[int] = 4
    TRANSITIONS: ClassVar[dict[BookingStatus, frozenset[BookingStatus]]] = {
        BookingStatus.PENDING: frozenset(
            {BookingStatus.ACCEPTED, BookingStatus.REJECTED, BookingStatus.CANCELLED}
        ),
        BookingStatus.ACCEPTED: frozenset({BookingStatus.CANCELLED, BookingStatus.COMPLETED}),
        BookingStatus.REJECTED: frozenset(),
        BookingStatus.CANCELLED: frozenset(),
        BookingStatus.COMPLETED: frozenset(),
    }
    #: A passenger may hold at most one booking in these states per ride.
    ACTIVE: ClassVar[frozenset[BookingStatus]] = frozenset(
        {BookingStatus.PENDING, BookingStatus.ACCEPTED}
    )

    def __init__(
        self,
        *,
        ride_id: str,
        passenger_id: str,
        seats: int,
        expense_share: Decimal = Decimal("0.00"),
        status: BookingStatus = BookingStatus.PENDING,
        entity_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(entity_id, created_at)
        if not 1 <= seats <= self.MAX_SEATS_PER_REQUEST:
            raise ValidationError(
                f"Request between 1 and {self.MAX_SEATS_PER_REQUEST} seats.", field="seats"
            )
        self._ride_id = ride_id
        self._passenger_id = passenger_id
        self._seats = seats
        self._expense_share = expense_share
        self._status = BookingStatus(status)

    @property
    def ride_id(self) -> str:
        return self._ride_id

    @property
    def passenger_id(self) -> str:
        return self._passenger_id

    @property
    def seats(self) -> int:
        return self._seats

    @property
    def status(self) -> BookingStatus:
        return self._status

    @property
    def expense_share(self) -> Decimal:
        return self._expense_share

    @property
    def is_active(self) -> bool:
        return self._status in self.ACTIVE

    @property
    def is_confirmed(self) -> bool:
        return self._status in (BookingStatus.ACCEPTED, BookingStatus.COMPLETED)

    def _move_to(self, target: BookingStatus) -> None:
        if target not in self.TRANSITIONS[self._status]:
            raise BookingError(
                f"This booking is {self._status.value}, so it cannot be marked {target.value}."
            )
        self._status = target

    def accept(self) -> None:
        self._move_to(BookingStatus.ACCEPTED)

    def reject(self) -> None:
        self._move_to(BookingStatus.REJECTED)
        self._expense_share = Decimal("0.00")

    def cancel(self) -> None:
        self._move_to(BookingStatus.CANCELLED)
        self._expense_share = Decimal("0.00")

    def complete(self) -> None:
        self._move_to(BookingStatus.COMPLETED)

    def set_expense_share(self, amount: Decimal) -> None:
        if amount < 0:
            raise BookingError("Expense share cannot be negative.")
        self._expense_share = amount

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "ride_id": self.ride_id,
            "passenger_id": self.passenger_id,
            "seats": self.seats,
            "expense_share": str(self.expense_share),
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(
            ride_id=data["ride_id"],
            passenger_id=data["passenger_id"],
            seats=int(data["seats"]),
            expense_share=Decimal(data["expense_share"]),
            status=BookingStatus(data["status"]),
            entity_id=data["id"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )
