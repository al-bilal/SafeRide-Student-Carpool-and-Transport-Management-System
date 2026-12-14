"""BookingService: every booking rule lives here, shared by the web API and the CLI.

Each command runs inside one storage transaction, so the booking, the ride's seat
count, expense shares and notifications are all saved together or not at all.
"""

from __future__ import annotations

from datetime import timedelta
from typing import ClassVar

from saferide.domain import ActivityKind, Booking, BookingStatus, Ride, Role, User
from saferide.exceptions import BookingError, NotFoundError
from saferide.services.activity import ActivityService
from saferide.services.base import Clock, Repositories, Service, system_clock
from saferide.services.expenses import ExpenseService
from saferide.services.views import BookingView, Directory


class BookingService(Service):
    #: Confirmed seats can be cancelled until this long before departure.
    CANCELLATION_CUTOFF: ClassVar[timedelta] = timedelta(minutes=60)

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
    def can_cancel(self, booking: Booking, ride: Ride) -> bool:
        if not booking.is_active or not ride.is_open(self.now()):
            return False
        if booking.status is BookingStatus.PENDING:
            return True
        return self.now() <= ride.departure_at - self.CANCELLATION_CUTOFF

    def build_view(self, directory: Directory, actor: User, booking: Booking) -> BookingView:
        ride = directory.rides[booking.ride_id]
        driver = directory.users[ride.driver_id]
        passenger = directory.users[booking.passenger_id]
        is_driver = actor.id == driver.id
        return BookingView(
            booking=booking,
            ride=ride,
            driver=driver,
            vehicle=directory.vehicles[ride.vehicle_id],
            passenger=passenger,
            departed=ride.has_departed(self.now()),
            driver_phone=driver.phone if is_driver or booking.is_confirmed else None,
            passenger_phone=(
                passenger.phone
                if actor.id == passenger.id or booking.is_active or booking.is_confirmed
                else None
            ),
            can_cancel=actor.id == passenger.id and self.can_cancel(booking, ride),
        )

    def view(self, actor: User, booking_id: str) -> BookingView:
        directory = Directory(self.repos, self._expenses.calculator)
        for booking in directory.bookings:
            if booking.id == booking_id:
                ride = directory.rides[booking.ride_id]
                if actor.id in (booking.passenger_id, ride.driver_id):
                    return self.build_view(directory, actor, booking)
        # Someone else's booking looks exactly like a missing one.
        raise NotFoundError("Booking not found.")

    def mine(self, actor: User, status: BookingStatus | None = None) -> list[BookingView]:
        """A passenger's own bookings, or the requests on a driver's rides."""
        directory = Directory(self.repos, self._expenses.calculator)
        if actor.role is Role.DRIVER:
            own_rides = {r.id for r in directory.rides.values() if r.driver_id == actor.id}
            selected = [b for b in directory.bookings if b.ride_id in own_rides]
        else:
            selected = [b for b in directory.bookings if b.passenger_id == actor.id]
        if status is not None:
            selected = [b for b in selected if b.status is status]
        selected.sort(
            key=lambda b: (directory.rides[b.ride_id].departure_at, b.created_at), reverse=True
        )
        return [self.build_view(directory, actor, booking) for booking in selected]

    # -- commands ------------------------------------------------------------------
    def request(self, actor: User, ride_id: str, seats: int = 1) -> Booking:
        noun = "seat" if seats == 1 else "seats"
        with self.repos.storage.transaction():
            ride = self.repos.rides.get(ride_id)
            if ride.driver_id == actor.id:
                raise BookingError("You cannot book your own ride.")
            self.require(actor, "request_seats")
            if not ride.is_open(self.now()):
                raise BookingError("This ride is no longer open for requests.")
            booking = Booking(
                ride_id=ride.id, passenger_id=actor.id, seats=seats, created_at=self.now()
            )
            if any(
                b.passenger_id == actor.id and b.is_active
                for b in self.repos.bookings.for_ride(ride.id)
            ):
                raise BookingError("You already have an active request for this ride.")
            if seats > ride.available_seats:
                raise BookingError(
                    f"Only {ride.available_seats} seat(s) are still available.", field="seats"
                )
            self._ensure_no_clash(actor.id, ride)
            self.repos.bookings.add(booking)
            self._expenses.recalculate(ride)
            self._activity.record(
                ride.driver_id,
                ActivityKind.BOOKING,
                f"{actor.full_name} requested {seats} {noun} on {ride.route}.",
                ride.id,
            )
            self._activity.record(
                actor.id, ActivityKind.BOOKING, f"Request sent for {ride.route}.", ride.id
            )
            return self.repos.bookings.get(booking.id)

    def accept(self, actor: User, booking_id: str) -> Booking:
        with self.repos.storage.transaction():
            booking, ride = self._for_driver(actor, booking_id)
            if ride.has_departed(self.now()):
                raise BookingError("This ride has already departed.")
            # The state machine rejects a second approval before any seat is touched.
            booking.accept()
            self._ensure_no_clash(booking.passenger_id, ride)
            ride.reserve_seats(booking.seats)
            self.repos.rides.update(ride)
            self.repos.bookings.update(booking)
            self._expenses.recalculate(ride)
            self._activity.record(
                booking.passenger_id,
                ActivityKind.BOOKING,
                f"Your seat on {ride.route} is confirmed.",
                ride.id,
            )
            return self.repos.bookings.get(booking.id)

    def reject(self, actor: User, booking_id: str) -> Booking:
        with self.repos.storage.transaction():
            booking, ride = self._for_driver(actor, booking_id)
            booking.reject()
            self.repos.bookings.update(booking)
            self._activity.record(
                booking.passenger_id,
                ActivityKind.BOOKING,
                f"Your request for {ride.route} was declined.",
                ride.id,
            )
            return booking

    def cancel(self, actor: User, booking_id: str) -> Booking:
        self.require(actor, "manage_bookings")
        with self.repos.storage.transaction():
            booking = self.repos.bookings.get(booking_id)
            self.require_owner(booking.passenger_id, actor, "bookings")
            ride = self.repos.rides.get(booking.ride_id)
            if booking.is_active and not self.can_cancel(booking, ride):
                raise BookingError(
                    "Confirmed seats cannot be cancelled within "
                    f"{int(self.CANCELLATION_CUTOFF.total_seconds() // 60)} minutes of departure."
                )
            was_accepted = booking.status is BookingStatus.ACCEPTED
            booking.cancel()
            self.repos.bookings.update(booking)
            if was_accepted:
                ride.release_seats(booking.seats)
                self.repos.rides.update(ride)
            self._expenses.recalculate(ride)
            self._activity.record(
                ride.driver_id,
                ActivityKind.BOOKING,
                f"{actor.full_name} cancelled their request for {ride.route}.",
                ride.id,
            )
            return booking

    # -- helpers -------------------------------------------------------------------
    def _for_driver(self, actor: User, booking_id: str) -> tuple[Booking, Ride]:
        self.require(actor, "review_bookings")
        booking = self.repos.bookings.get(booking_id)
        ride = self.repos.rides.get(booking.ride_id)
        self.require_owner(ride.driver_id, actor, "rides")
        return booking, ride

    def _ensure_no_clash(self, passenger_id: str, ride: Ride) -> None:
        """A passenger cannot be confirmed on two rides at the same time."""
        for other in self.repos.bookings.for_passenger(passenger_id):
            if other.status is not BookingStatus.ACCEPTED or other.ride_id == ride.id:
                continue
            if self.repos.rides.get(other.ride_id).overlaps(ride):
                raise BookingError(
                    "The passenger already has a confirmed seat on a ride at this time."
                )
