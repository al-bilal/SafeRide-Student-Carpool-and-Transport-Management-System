"""Request and response models.

Responses are built field by field, so sensitive attributes such as password hashes
cannot leak by accident. Money is serialised as a decimal string, never a float.
"""

from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field

from saferide.domain import (
    Activity,
    ActivityKind,
    Booking,
    BookingStatus,
    Expense,
    Ride,
    RideStatus,
    Role,
    User,
    Vehicle,
    VehicleType,
)
from saferide.services.dashboard import Dashboard
from saferide.services.expenses import ExpenseReport
from saferide.services.views import BookingView, RideView


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterIn(Request):
    role: Role
    full_name: str = Field(max_length=100)
    email: str = Field(max_length=120)
    student_id: str = Field(max_length=40)
    phone: str = Field(max_length=30)
    password: str = Field(max_length=200)


class LoginIn(Request):
    email: str = Field(max_length=120)
    password: str = Field(max_length=200)


class ProfileIn(Request):
    full_name: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=30)


class PasswordIn(Request):
    current_password: str = Field(max_length=200)
    new_password: str = Field(max_length=200)


class VehicleIn(Request):
    make: str
    model: str
    registration_number: str
    color: str
    vehicle_type: VehicleType
    seating_capacity: int


class VehiclePatch(Request):
    make: str | None = None
    model: str | None = None
    registration_number: str | None = None
    color: str | None = None
    vehicle_type: VehicleType | None = None
    seating_capacity: int | None = None


class RideIn(Request):
    vehicle_id: str
    departure: str
    destination: str
    travel_date: date
    departure_time: time
    seats_offered: int
    fuel_expense: Decimal
    notes: str = ""


class RidePatch(Request):
    vehicle_id: str | None = None
    departure: str | None = None
    destination: str | None = None
    travel_date: date | None = None
    departure_time: time | None = None
    seats_offered: int | None = None
    fuel_expense: Decimal | None = None
    notes: str | None = None


class BookingIn(Request):
    ride_id: str
    seats: int = 1


class UserOut(BaseModel):
    id: str
    role: Role
    full_name: str
    email: str
    student_id: str
    phone: str
    created_at: datetime

    @classmethod
    def of(cls, user: User) -> Self:
        return cls(
            id=user.id,
            role=user.role,
            full_name=user.full_name,
            email=user.email,
            student_id=user.student_id,
            phone=user.phone,
            created_at=user.created_at,
        )


class SessionOut(BaseModel):
    user: UserOut
    unread_notifications: int


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class VehicleOut(BaseModel):
    id: str
    make: str
    model: str
    registration_number: str
    color: str
    vehicle_type: VehicleType
    seating_capacity: int
    display_name: str

    @classmethod
    def of(cls, vehicle: Vehicle) -> Self:
        return cls(
            id=vehicle.id,
            make=vehicle.make,
            model=vehicle.model,
            registration_number=vehicle.registration_number,
            color=vehicle.color,
            vehicle_type=vehicle.vehicle_type,
            seating_capacity=vehicle.seating_capacity,
            display_name=vehicle.display_name,
        )


class PersonOut(BaseModel):
    """Only what another student may see. ``phone`` is withheld until relevant."""

    full_name: str
    student_id: str
    phone: str | None

    @classmethod
    def of(cls, user: User, phone: str | None) -> Self:
        return cls(full_name=user.full_name, student_id=user.student_id, phone=phone)


class ExpenseOut(BaseModel):
    total: Decimal
    participants: int
    passenger_seats: int
    seat_share: Decimal
    driver_share: Decimal
    passengers_total: Decimal

    @classmethod
    def of(cls, expense: Expense) -> Self:
        return cls(
            total=expense.total,
            participants=expense.participants,
            passenger_seats=expense.passenger_seats,
            seat_share=expense.seat_share,
            driver_share=expense.driver_share,
            passengers_total=expense.passengers_total,
        )


class RideSummaryOut(BaseModel):
    id: str
    departure: str
    destination: str
    travel_date: date
    departure_time: str
    status: RideStatus
    seats_offered: int
    available_seats: int
    booked_seats: int
    fuel_expense: Decimal

    @classmethod
    def of(cls, ride: Ride) -> Self:
        return cls(**cls.fields_of(ride))

    @staticmethod
    def fields_of(ride: Ride) -> dict[str, object]:
        return {
            "id": ride.id,
            "departure": ride.departure,
            "destination": ride.destination,
            "travel_date": ride.travel_date,
            "departure_time": ride.departure_time.strftime("%H:%M"),
            "status": ride.status,
            "seats_offered": ride.seats_offered,
            "available_seats": ride.available_seats,
            "booked_seats": ride.booked_seats,
            "fuel_expense": ride.fuel_expense,
        }


class BookingBriefOut(BaseModel):
    id: str
    status: BookingStatus
    seats: int
    expense_share: Decimal

    @classmethod
    def of(cls, booking: Booking) -> Self:
        return cls(
            id=booking.id,
            status=booking.status,
            seats=booking.seats,
            expense_share=booking.expense_share,
        )


class SeatRequestOut(BookingBriefOut):
    passenger: PersonOut


class RideOut(RideSummaryOut):
    notes: str
    departed: bool
    vehicle: VehicleOut
    driver: PersonOut
    expense: ExpenseOut
    my_booking: BookingBriefOut | None
    requests: list[SeatRequestOut]
    quotes: dict[int, Decimal]

    @classmethod
    def from_view(cls, view: RideView) -> Self:
        return cls.model_validate(
            {
                **cls.fields_of(view.ride),
                "notes": view.ride.notes,
                "departed": view.departed,
                "vehicle": VehicleOut.of(view.vehicle),
                "driver": PersonOut.of(view.driver, view.driver_phone),
                "expense": ExpenseOut.of(view.expense),
                "my_booking": (BookingBriefOut.of(view.my_booking) if view.my_booking else None),
                "requests": [
                    SeatRequestOut(
                        **BookingBriefOut.of(seat.booking).model_dump(),
                        passenger=PersonOut.of(seat.passenger, seat.phone),
                    )
                    for seat in view.requests
                ],
                "quotes": view.quotes,
            }
        )


class SearchOut(BaseModel):
    items: list[RideOut]
    total: int
    page: int
    pages: int


class BookingOut(BookingBriefOut):
    created_at: datetime
    departed: bool
    can_cancel: bool
    ride: RideSummaryOut
    driver: PersonOut
    passenger: PersonOut
    vehicle: VehicleOut

    @classmethod
    def from_view(cls, view: BookingView) -> Self:
        return cls(
            **BookingBriefOut.of(view.booking).model_dump(),
            created_at=view.booking.created_at,
            departed=view.departed,
            can_cancel=view.can_cancel,
            ride=RideSummaryOut.of(view.ride),
            driver=PersonOut.of(view.driver, view.driver_phone),
            passenger=PersonOut.of(view.passenger, view.passenger_phone),
            vehicle=VehicleOut.of(view.vehicle),
        )


class ActivityOut(BaseModel):
    id: str
    kind: ActivityKind
    message: str
    ride_id: str | None
    read: bool
    created_at: datetime

    @classmethod
    def of(cls, item: Activity) -> Self:
        return cls(
            id=item.id,
            kind=item.kind,
            message=item.message,
            ride_id=item.ride_id,
            read=item.read,
            created_at=item.created_at,
        )


class DashboardOut(BaseModel):
    role: Role
    counts: dict[str, int]
    money: dict[str, Decimal]
    recent_activity: list[ActivityOut]
    next_ride: RideOut | None
    pending: list[BookingOut]
    upcoming: list[BookingOut]
    needs_completion: list[RideOut]

    @classmethod
    def of(cls, board: Dashboard) -> Self:
        return cls(
            role=board.role,
            counts=board.counts,
            money=board.money,
            recent_activity=[ActivityOut.of(a) for a in board.recent_activity],
            next_ride=RideOut.from_view(board.next_ride) if board.next_ride else None,
            pending=[BookingOut.from_view(v) for v in board.pending],
            upcoming=[BookingOut.from_view(v) for v in board.upcoming],
            needs_completion=[RideOut.from_view(v) for v in board.needs_completion],
        )


class ExpenseLineOut(BaseModel):
    ride: RideSummaryOut
    expense: ExpenseOut
    my_share: Decimal
    confirmed: bool


class ExpenseReportOut(BaseModel):
    lines: list[ExpenseLineOut]
    upcoming_total: Decimal
    completed_total: Decimal
    recovered_total: Decimal

    @classmethod
    def of(cls, report: ExpenseReport) -> Self:
        return cls(
            lines=[
                ExpenseLineOut(
                    ride=RideSummaryOut.of(line.ride),
                    expense=ExpenseOut.of(line.expense),
                    my_share=line.my_share,
                    confirmed=line.confirmed,
                )
                for line in report.lines
            ],
            upcoming_total=report.upcoming_total,
            completed_total=report.completed_total,
            recovered_total=report.recovered_total,
        )


class MetaOut(BaseModel):
    locations: list[str]
    vehicle_capacity_limits: dict[VehicleType, int]
    max_seats_per_request: int
    max_days_ahead: int
    cancellation_cutoff_minutes: int
