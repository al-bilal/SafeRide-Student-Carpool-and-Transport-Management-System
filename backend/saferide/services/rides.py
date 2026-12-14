"""RideService: publishing, editing, cancelling and completing rides."""

from __future__ import annotations

from datetime import date, time, timedelta
from decimal import Decimal
from enum import StrEnum

from saferide.domain import ActivityKind, BookingStatus, Ride, RideStatus, Role, User, Vehicle
from saferide.exceptions import NotFoundError, RideError, ValidationError
from saferide.services.activity import ActivityService
from saferide.services.base import Clock, Repositories, Service, system_clock
from saferide.services.expenses import ExpenseService
from saferide.services.views import Directory, PassengerSeat, RideView


class RideScope(StrEnum):
    ALL = "all"
    UPCOMING = "upcoming"
    HISTORY = "history"


class RideService(Service):
    def __init__(
        self,
        repos: Repositories,
        activity: ActivityService,
        expenses: ExpenseService,
        clock: Clock = system_clock,
    ) -> None:
        super().__init__(repos, clock)
        self._activity = activity
        self._expenses = expenses

    # -- queries -------------------------------------------------------------------
    def build_view(self, directory: Directory, actor: User, ride: Ride) -> RideView:
        driver = directory.users[ride.driver_id]
        bookings = directory.bookings_for(ride.id)
        mine = [b for b in bookings if b.passenger_id == actor.id]
        my_booking = next((b for b in mine if b.is_active or b.is_confirmed), None)
        if my_booking is None and mine:
            my_booking = mine[-1]
        is_owner = ride.driver_id == actor.id
        requests = []
        if is_owner:
            for booking in bookings:
                passenger = directory.users[booking.passenger_id]
                visible = booking.is_active or booking.is_confirmed
                requests.append(
                    PassengerSeat(booking, passenger, passenger.phone if visible else None)
                )
        share_phone = is_owner or (my_booking is not None and my_booking.is_confirmed)
        return RideView(
            ride=ride,
            driver=driver,
            vehicle=directory.vehicles[ride.vehicle_id],
            expense=directory.expense_for(ride),
            departed=ride.has_departed(self.now()),
            driver_phone=driver.phone if share_phone else None,
            my_booking=my_booking,
            requests=requests,
            quotes=directory.quotes_for(ride),
        )

    def view(self, actor: User, ride_id: str) -> RideView:
        directory = Directory(self.repos, self._expenses.calculator)
        ride = directory.rides.get(ride_id)
        if ride is None:
            raise NotFoundError("Ride not found.")
        if actor.role is Role.DRIVER:
            self.require_owner(ride.driver_id, actor, "rides")
        else:
            booked = any(b.passenger_id == actor.id for b in directory.bookings_for(ride.id))
            if not booked and not ride.is_open(self.now()):
                raise NotFoundError("This ride is no longer available.")
        return self.build_view(directory, actor, ride)

    def mine(self, actor: User, scope: RideScope = RideScope.ALL) -> list[RideView]:
        """A driver's rides. Upcoming sorts soonest first; other scopes newest first."""
        self.require(actor, "manage_rides")
        directory = Directory(self.repos, self._expenses.calculator)
        now = self.now()
        rides = [r for r in directory.rides.values() if r.driver_id == actor.id]
        if scope is RideScope.UPCOMING:
            rides = [r for r in rides if r.is_open(now)]
        elif scope is RideScope.HISTORY:
            rides = [r for r in rides if not r.is_open(now)]
        rides.sort(key=lambda r: r.departure_at, reverse=scope is not RideScope.UPCOMING)
        return [self.build_view(directory, actor, ride) for ride in rides]

    # -- commands ------------------------------------------------------------------
    def publish(
        self,
        actor: User,
        *,
        vehicle_id: str,
        departure: str,
        destination: str,
        travel_date: date,
        departure_time: time,
        seats_offered: int,
        fuel_expense: Decimal | str | int,
        notes: str = "",
    ) -> Ride:
        self.require(actor, "publish_rides")
        with self.repos.storage.transaction():
            vehicle = self._usable_vehicle(actor, vehicle_id)
            ride = Ride(
                driver_id=actor.id,
                vehicle_id=vehicle.id,
                departure=departure,
                destination=destination,
                travel_date=travel_date,
                departure_time=departure_time,
                vehicle_capacity=vehicle.seating_capacity,
                seats_offered=seats_offered,
                fuel_expense=fuel_expense,
                notes=notes,
                created_at=self.now(),
            )
            self._check_schedule(ride)
            self.repos.rides.add(ride)
            self._activity.record(
                actor.id,
                ActivityKind.RIDE,
                f"Published {ride.route} on {ride.travel_date:%d %b}.",
                ride.id,
            )
        return ride

    def update(
        self,
        actor: User,
        ride_id: str,
        *,
        vehicle_id: str | None = None,
        departure: str | None = None,
        destination: str | None = None,
        travel_date: date | None = None,
        departure_time: time | None = None,
        seats_offered: int | None = None,
        fuel_expense: Decimal | str | int | None = None,
        notes: str | None = None,
    ) -> Ride:
        self.require(actor, "manage_rides")
        with self.repos.storage.transaction():
            ride = self._owned(actor, ride_id)
            if ride.has_departed(self.now()):
                raise RideError("A ride that has departed can no longer be edited.")
            vehicle = self._usable_vehicle(actor, vehicle_id or ride.vehicle_id)
            before = (ride.departure, ride.destination, ride.departure_at, ride.vehicle_id)
            fuel_before = ride.fuel_expense
            ride.edit(
                departure=ride.departure if departure is None else departure,
                destination=ride.destination if destination is None else destination,
                travel_date=travel_date or ride.travel_date,
                departure_time=departure_time or ride.departure_time,
                vehicle_id=vehicle.id,
                vehicle_capacity=vehicle.seating_capacity,
                seats_offered=ride.seats_offered if seats_offered is None else seats_offered,
                fuel_expense=ride.fuel_expense if fuel_expense is None else fuel_expense,
                notes=ride.notes if notes is None else notes,
            )
            after = (ride.departure, ride.destination, ride.departure_at, ride.vehicle_id)
            if before != after and ride.booked_seats:
                raise RideError(
                    "Passengers are already confirmed, so route, time and vehicle are locked. "
                    "Cancel the ride and publish a new one instead."
                )
            self._check_schedule(ride)
            self.repos.rides.update(ride)
            self._expenses.recalculate(ride)
            if before != after or fuel_before != ride.fuel_expense:
                self._notify_passengers(
                    ride, f"The driver updated the ride {ride.route}. Please review it."
                )
        return ride

    def cancel(self, actor: User, ride_id: str) -> Ride:
        self.require(actor, "manage_rides")
        with self.repos.storage.transaction():
            ride = self._owned(actor, ride_id)
            if ride.has_departed(self.now()):
                raise RideError("A ride that has departed cannot be cancelled. Complete it.")
            ride.cancel()
            self._notify_passengers(
                ride, f"Your ride {ride.route} on {ride.travel_date:%d %b} was cancelled."
            )
            for booking in self.repos.bookings.for_ride(ride.id):
                if booking.is_active:
                    booking.cancel()
                    self.repos.bookings.update(booking)
            self.repos.rides.update(ride)
            self._activity.record(actor.id, ActivityKind.RIDE, f"Cancelled {ride.route}.", ride.id)
        return ride

    def complete(self, actor: User, ride_id: str) -> Ride:
        self.require(actor, "manage_rides")
        with self.repos.storage.transaction():
            ride = self._owned(actor, ride_id)
            ride.complete(self.now())
            for booking in self.repos.bookings.for_ride(ride.id):
                if booking.status is BookingStatus.ACCEPTED:
                    booking.complete()
                elif booking.status is BookingStatus.PENDING:
                    booking.reject()
                else:
                    continue
                self.repos.bookings.update(booking)
                self._activity.record(
                    booking.passenger_id,
                    ActivityKind.RIDE,
                    f"The ride {ride.route} has finished.",
                    ride.id,
                )
            self.repos.rides.update(ride)
            self._expenses.recalculate(ride)
            self._activity.record(actor.id, ActivityKind.RIDE, f"Completed {ride.route}.", ride.id)
        return ride

    # -- helpers -------------------------------------------------------------------
    def _owned(self, actor: User, ride_id: str) -> Ride:
        ride = self.repos.rides.get(ride_id)
        self.require_owner(ride.driver_id, actor, "rides")
        return ride

    def _usable_vehicle(self, actor: User, vehicle_id: str) -> Vehicle:
        if not self.repos.vehicles.for_owner(actor.id):
            raise RideError("Register a vehicle before publishing a ride.")
        vehicle = self.repos.vehicles.get(vehicle_id)
        self.require_owner(vehicle.owner_id, actor, "vehicles")
        if not vehicle.active:
            raise ValidationError("That vehicle has been removed.", field="vehicle_id")
        return vehicle

    def _check_schedule(self, ride: Ride) -> None:
        now = self.now()
        if ride.has_departed(now):
            raise ValidationError(
                "Choose a departure date and time in the future.", field="travel_date"
            )
        if ride.travel_date > now.date() + timedelta(days=Ride.MAX_DAYS_AHEAD):
            raise ValidationError(
                f"Rides can be published up to {Ride.MAX_DAYS_AHEAD} days ahead.",
                field="travel_date",
            )
        for other in self.repos.rides.list_all():
            if (
                other.id != ride.id
                and other.status is RideStatus.SCHEDULED
                and (other.driver_id == ride.driver_id or other.vehicle_id == ride.vehicle_id)
                and ride.overlaps(other)
            ):
                raise RideError(
                    f"This overlaps your ride {other.route} at "
                    f"{other.departure_time:%H:%M} on {other.travel_date:%d %b}.",
                    field="departure_time",
                )

    def _notify_passengers(self, ride: Ride, message: str) -> None:
        for booking in self.repos.bookings.for_ride(ride.id):
            if booking.is_active:
                self._activity.record(booking.passenger_id, ActivityKind.RIDE, message, ride.id)
