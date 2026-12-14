"""Text rendering shared by the CLI menus."""

from __future__ import annotations

from decimal import Decimal

from saferide.services.views import BookingView, RideView


def rupees(amount: Decimal) -> str:
    return f"Rs. {amount:,.2f}"


def ride_label(view: RideView) -> str:
    ride = view.ride
    status = ride.status.value
    if status == "scheduled" and view.departed:
        status = "departed"
    return (
        f"{ride.travel_date:%a %d %b} {ride.departure_time:%H:%M}  {ride.route}  "
        f"[{ride.available_seats}/{ride.seats_offered} seats free, {status}]"
    )


def booking_label(view: BookingView) -> str:
    ride = view.ride
    return (
        f"{ride.travel_date:%a %d %b} {ride.departure_time:%H:%M}  {ride.route}  "
        f"{view.booking.seats} seat(s), {view.booking.status.value}, "
        f"{rupees(view.booking.expense_share)}"
    )
