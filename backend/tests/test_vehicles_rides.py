"""Vehicle management, ride publishing, editing, lifecycle and search."""

from __future__ import annotations

from datetime import time, timedelta
from decimal import Decimal

import pytest

from saferide.domain import RideStatus, VehicleType
from saferide.exceptions import (
    AuthorizationError,
    DuplicateError,
    NotFoundError,
    RideError,
    ValidationError,
    VehicleError,
)
from saferide.services import RideScope, SearchCriteria, SortOrder
from tests.conftest import NOW, World

TOMORROW = NOW.date() + timedelta(days=1)


def test_vehicle_add_update_and_remove(world: World) -> None:
    driver = world.driver()
    car = world.vehicle(driver)
    updated = world.app.vehicles.update(driver, car.id, color="Black")
    assert (updated.color, updated.make) == ("Black", "Toyota")
    world.app.vehicles.remove(driver, car.id)
    assert world.app.vehicles.list_mine(driver) == []
    with pytest.raises(NotFoundError):
        world.app.vehicles.get_mine(driver, car.id)


def test_registration_numbers_are_unique_across_formats(world: World) -> None:
    first, second = world.driver(), world.driver()
    details = {
        "make": "Honda",
        "model": "City",
        "color": "Red",
        "vehicle_type": VehicleType.SEDAN,
        "seating_capacity": 5,
    }
    world.app.vehicles.add(first, registration_number="LEB 4321", **details)
    with pytest.raises(DuplicateError):
        world.app.vehicles.add(second, registration_number="leb-4321", **details)


@pytest.mark.parametrize("seats", [1, 6])
def test_capacity_must_suit_the_vehicle_type(world: World, seats: int) -> None:
    with pytest.raises(ValidationError):
        world.vehicle(world.driver(), seats=seats)


def test_only_the_owner_may_change_a_vehicle(world: World) -> None:
    car = world.vehicle(world.driver())
    with pytest.raises(AuthorizationError):
        world.app.vehicles.update(world.driver(), car.id, color="Blue")


def test_publishing_requires_a_vehicle(world: World) -> None:
    with pytest.raises(RideError, match="Register a vehicle"):
        world.app.rides.publish(
            world.driver(),
            vehicle_id="VEH-NONE",
            departure="DHA",
            destination="UCP",
            travel_date=TOMORROW,
            departure_time=time(8),
            seats_offered=1,
            fuel_expense="10",
        )


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"destination": "johar town"}, "destination"),
        ({"day": NOW.date() - timedelta(days=1)}, "travel_date"),
        ({"day": NOW.date(), "at": time(8, 59)}, "travel_date"),
        ({"day": NOW.date() + timedelta(days=200)}, "travel_date"),
        ({"seats": 0}, "seats_offered"),
        ({"seats": 5}, "seats_offered"),
        ({"fuel": "-1"}, "fuel_expense"),
        ({"fuel": "10.555"}, "fuel_expense"),
        ({"fuel": "abc"}, "fuel_expense"),
        ({"fuel": "NaN"}, "fuel_expense"),
    ],
)
def test_invalid_rides_are_rejected(world: World, changes: dict, field: str) -> None:
    with pytest.raises(ValidationError) as error:
        world.ride(world.driver(), **changes)
    assert error.value.field == field
    assert world.app.repos.rides.list_all() == []


def test_overlapping_rides_are_rejected_until_cancelled(world: World) -> None:
    driver = world.driver()
    first = world.ride(driver, at=time(8, 0))
    with pytest.raises(RideError, match="overlaps"):
        world.ride(driver, at=time(9, 0))
    world.ride(driver, at=time(9, 30))
    world.app.rides.cancel(driver, first.id)
    world.ride(driver, at=time(8, 0))


def test_only_the_owner_may_edit_or_cancel(world: World) -> None:
    ride = world.ride(world.driver())
    other = world.driver()
    with pytest.raises(AuthorizationError):
        world.app.rides.cancel(other, ride.id)
    with pytest.raises(AuthorizationError):
        world.app.rides.update(other, ride.id, notes="mine now")


def test_edit_updates_ride(world: World) -> None:
    driver = world.driver()
    ride = world.ride(driver)
    edited = world.app.rides.update(driver, ride.id, destination="UCP", seats_offered=2)
    assert (edited.destination, edited.available_seats) == ("UCP", 2)


def test_route_is_locked_once_passengers_are_confirmed(world: World) -> None:
    driver, passenger = world.driver(), world.passenger()
    ride = world.ride(driver)
    booking = world.app.bookings.request(passenger, ride.id)
    world.app.bookings.accept(driver, booking.id)
    with pytest.raises(RideError, match="locked"):
        world.app.rides.update(driver, ride.id, destination="UCP")
    assert world.app.repos.rides.get(ride.id).destination == "University of Lahore"
    world.app.rides.update(driver, ride.id, fuel_expense="1000")
    assert world.app.repos.bookings.get(booking.id).expense_share == Decimal("500.00")


def test_vehicle_cannot_shrink_below_offered_seats_or_be_removed(world: World) -> None:
    driver = world.driver()
    car = world.vehicle(driver)
    world.ride(driver, car, seats=4)
    with pytest.raises(VehicleError):
        world.app.vehicles.update(driver, car.id, seating_capacity=4)
    with pytest.raises(VehicleError):
        world.app.vehicles.remove(driver, car.id)
    assert world.app.repos.vehicles.get(car.id).seating_capacity == 5


def test_completion_only_after_departure_and_moves_ride_to_history(world: World) -> None:
    driver, passenger = world.driver(), world.passenger()
    ride = world.ride(driver)
    accepted = world.app.bookings.request(passenger, ride.id)
    world.app.bookings.accept(driver, accepted.id)
    waiting = world.app.bookings.request(world.passenger(), ride.id)
    with pytest.raises(RideError):
        world.app.rides.complete(driver, ride.id)
    world.clock.advance(days=2)
    done = world.app.rides.complete(driver, ride.id)
    assert done.status is RideStatus.COMPLETED
    assert world.app.repos.bookings.get(accepted.id).status.value == "completed"
    assert world.app.repos.bookings.get(waiting.id).status.value == "rejected"
    assert [v.ride.id for v in world.app.rides.mine(driver, RideScope.HISTORY)] == [ride.id]
    assert world.app.rides.mine(driver, RideScope.UPCOMING) == []


def test_search_is_partial_case_insensitive_and_sorted(world: World) -> None:
    driver, other, passenger = world.driver(), world.driver(), world.passenger()
    late = world.ride(driver, at=time(16, 0), fuel="100")
    early = world.ride(other, at=time(7, 0), fuel="900")
    world.ride(driver, departure="DHA", destination="UCP", day=TOMORROW + timedelta(days=1))

    def found(**criteria: object) -> list[str]:
        page = world.app.search.search(passenger, SearchCriteria(**criteria))  # type: ignore[arg-type]
        return [view.ride.id for view in page.items]

    assert found(departure="  johar ", destination="LAHORE") == [early.id, late.id]
    assert found(departure="johar", sort=SortOrder.COST) == [late.id, early.id]
    assert len(found(travel_date=TOMORROW)) == 2
    assert found(seats=4) == []
    assert found(departure="Gulberg") == []


def test_search_hides_cancelled_departed_and_full_rides(world: World) -> None:
    driver, passenger = world.driver(), world.passenger()
    cancelled = world.ride(driver, at=time(8))
    full = world.ride(driver, at=time(12), seats=1)
    departed = world.ride(driver, day=NOW.date(), at=time(10))
    world.app.rides.cancel(driver, cancelled.id)
    booking = world.app.bookings.request(passenger, full.id)
    world.app.bookings.accept(driver, booking.id)
    world.clock.advance(hours=2)
    assert world.app.search.search(world.passenger(), SearchCriteria()).total == 0
    with pytest.raises(NotFoundError):
        world.app.rides.view(world.passenger(), departed.id)


def test_search_paginates(world: World) -> None:
    driver = world.driver()
    for offset in range(1, 11):
        world.ride(driver, day=NOW.date() + timedelta(days=offset))
    page = world.app.search.search(world.passenger(), SearchCriteria(), page=2)
    assert (page.total, page.pages, len(page.items)) == (10, 2, 2)


def test_search_is_for_passengers(world: World) -> None:
    with pytest.raises(AuthorizationError):
        world.app.search.search(world.driver(), SearchCriteria())
