"""Booking rules, seat accounting, expense sharing, dashboards and notifications."""

from __future__ import annotations

from datetime import time
from decimal import Decimal

import pytest

from saferide.domain import BookingStatus, Ride, User
from saferide.domain.expense import ExpenseCalculator
from saferide.exceptions import (
    AuthorizationError,
    BookingError,
    NotFoundError,
    ValidationError,
)
from tests.conftest import World

Trip = tuple[World, User, User, Ride]


def share(world: World, booking_id: str) -> Decimal:
    return world.app.repos.bookings.get(booking_id).expense_share


def test_request_is_pending_and_consumes_no_seat(trip: Trip) -> None:
    world, _, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    assert booking.status is BookingStatus.PENDING
    assert world.seats_left(ride) == 3
    assert booking.expense_share == Decimal("600.00")  # estimate if accepted


def test_acceptance_reduces_seats_and_splits_the_cost(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    first = world.app.bookings.request(passenger, ride.id)
    second = world.app.bookings.request(world.passenger(), ride.id)
    world.app.bookings.accept(driver, first.id)
    assert world.seats_left(ride) == 2
    world.app.bookings.accept(driver, second.id)
    assert world.seats_left(ride) == 1
    assert share(world, first.id) == share(world, second.id) == Decimal("400.00")


def test_approving_twice_never_consumes_seats_twice(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    world.app.bookings.accept(driver, booking.id)
    with pytest.raises(BookingError):
        world.app.bookings.accept(driver, booking.id)
    assert world.seats_left(ride) == 2


def test_rejection_consumes_nothing_and_allows_a_new_request(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    world.app.bookings.reject(driver, booking.id)
    assert world.seats_left(ride) == 3
    assert share(world, booking.id) == Decimal("0.00")
    with pytest.raises(BookingError):
        world.app.bookings.accept(driver, booking.id)
    world.app.bookings.request(passenger, ride.id)


def test_duplicate_active_request_is_refused(trip: Trip) -> None:
    world, _, passenger, ride = trip
    world.app.bookings.request(passenger, ride.id)
    with pytest.raises(BookingError, match="already"):
        world.app.bookings.request(passenger, ride.id)
    assert len(world.app.repos.bookings.list_all()) == 1


def test_cannot_request_more_seats_than_available(trip: Trip) -> None:
    world, _, passenger, ride = trip
    with pytest.raises(BookingError):
        world.app.bookings.request(passenger, ride.id, seats=4)
    with pytest.raises(ValidationError):
        world.app.bookings.request(passenger, ride.id, seats=0)


def test_overbooking_is_impossible_and_leaves_records_unchanged(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    first = world.app.bookings.request(passenger, ride.id, seats=2)
    second = world.app.bookings.request(world.passenger(), ride.id, seats=2)
    world.app.bookings.accept(driver, first.id)
    with pytest.raises(Exception, match="available"):
        world.app.bookings.accept(driver, second.id)
    assert world.seats_left(ride) == 1
    assert world.app.repos.bookings.get(second.id).status is BookingStatus.PENDING


def test_driver_cannot_book_their_own_ride(trip: Trip) -> None:
    world, driver, _, ride = trip
    with pytest.raises(BookingError, match="own ride"):
        world.app.bookings.request(driver, ride.id)


def test_only_the_ride_owner_reviews_requests(trip: Trip) -> None:
    world, _, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    for intruder in (world.driver(), passenger):
        with pytest.raises(AuthorizationError):
            world.app.bookings.accept(intruder, booking.id)
    with pytest.raises(NotFoundError):
        world.app.bookings.view(world.passenger(), booking.id)


def test_cancelling_a_confirmed_seat_restores_it_and_recalculates(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    mine = world.app.bookings.request(passenger, ride.id)
    theirs = world.app.bookings.request(world.passenger(), ride.id)
    world.app.bookings.accept(driver, mine.id)
    world.app.bookings.accept(driver, theirs.id)
    world.app.bookings.cancel(passenger, mine.id)
    assert world.seats_left(ride) == 2
    assert share(world, mine.id) == Decimal("0.00")
    assert share(world, theirs.id) == Decimal("600.00")
    with pytest.raises(BookingError):
        world.app.bookings.cancel(passenger, mine.id)
    assert world.seats_left(ride) == 2


def test_late_cancellation_of_a_confirmed_seat_is_refused(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    world.app.bookings.accept(driver, booking.id)
    world.clock.advance(hours=22)  # 07:00, 45 minutes before departure
    with pytest.raises(BookingError, match="60 minutes"):
        world.app.bookings.cancel(passenger, booking.id)
    assert world.seats_left(ride) == 2


def test_no_confirmed_seats_on_two_rides_at_once(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    other_driver = world.driver()
    clash = world.ride(other_driver, at=time(8, 0))
    first = world.app.bookings.request(passenger, ride.id)
    second = world.app.bookings.request(passenger, clash.id)
    world.app.bookings.accept(driver, first.id)
    with pytest.raises(BookingError, match="at this time"):
        world.app.bookings.accept(other_driver, second.id)
    assert world.seats_left(clash) == 3


def test_cancelling_a_ride_cancels_its_bookings_and_notifies(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    world.app.bookings.accept(driver, booking.id)
    world.app.rides.cancel(driver, ride.id)
    assert world.app.repos.bookings.get(booking.id).status is BookingStatus.CANCELLED
    assert any("cancelled" in a.message for a in world.app.activity.recent(passenger))


def test_contact_numbers_are_shared_only_when_relevant(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    assert world.app.rides.view(passenger, ride.id).driver_phone is None
    booking = world.app.bookings.request(passenger, ride.id)
    assert world.app.bookings.view(passenger, booking.id).driver_phone is None
    world.app.bookings.accept(driver, booking.id)
    assert world.app.bookings.view(passenger, booking.id).driver_phone == driver.phone


@pytest.mark.parametrize(
    ("total", "passengers", "seat", "driver"),
    [
        ("1200", 2, "400.00", "400.00"),
        ("1200", 0, "0.00", "1200.00"),
        ("1000", 2, "333.33", "333.34"),
        ("100", 6, "14.28", "14.32"),
        ("0", 3, "0.00", "0.00"),
        ("0.01", 2, "0.00", "0.01"),
    ],
)
def test_expense_split_is_exact(total: str, passengers: int, seat: str, driver: str) -> None:
    expense = ExpenseCalculator().calculate("RID", Decimal(total), passengers)
    assert expense.seat_share == Decimal(seat)
    assert expense.driver_share == Decimal(driver)
    assert expense.passengers_total + expense.driver_share == Decimal(total)


def test_multi_seat_bookings_pay_per_seat(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id, seats=2)
    world.app.bookings.accept(driver, booking.id)
    assert share(world, booking.id) == Decimal("800.00")


def test_reports_and_dashboards_reflect_real_records(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)

    board = world.app.dashboard.for_user(driver)
    assert board.counts["pending_requests"] == 1
    assert board.counts["available_seats"] == 3
    assert board.next_ride is not None

    world.app.bookings.accept(driver, booking.id)
    board = world.app.dashboard.for_user(driver)
    assert (board.counts["confirmed_passengers"], board.counts["pending_requests"]) == (1, 0)
    assert board.money["recovered"] == Decimal("600.00")

    mine = world.app.dashboard.for_user(passenger)
    assert mine.counts["upcoming_journeys"] == 1
    assert mine.counts["available_rides"] == 1
    assert mine.money["upcoming_expense"] == Decimal("600.00")
    assert world.app.expenses.report(passenger).lines[0].confirmed

    world.clock.advance(days=2)
    assert world.app.dashboard.for_user(driver).needs_completion
    world.app.rides.complete(driver, ride.id)
    done = world.app.dashboard.for_user(passenger)
    assert done.counts["completed_journeys"] == 1
    assert done.money["completed_expense"] == Decimal("600.00")


def test_notifications_can_be_marked_read(trip: Trip) -> None:
    world, driver, passenger, ride = trip
    world.app.bookings.request(passenger, ride.id)
    assert world.app.activity.unread_count(driver) > 0
    assert "requested" in world.app.activity.recent(driver)[0].message
    world.app.activity.mark_all_read(driver)
    assert world.app.activity.unread_count(driver) == 0
