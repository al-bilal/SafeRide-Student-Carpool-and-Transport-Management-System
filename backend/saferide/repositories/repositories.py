"""One concrete repository per collection, each adding the queries its services need."""

from __future__ import annotations

from datetime import datetime

from saferide.domain import Activity, Booking, Ride, Session, User, Vehicle
from saferide.repositories.json_repository import JsonRepository


class UserRepository(JsonRepository[User]):
    collection = "users"
    label = "User"
    entity_class = User

    def find_by_email(self, email: str) -> User | None:
        wanted = User.normalize_email(email)
        return next((user for user in self.list_all() if user.email == wanted), None)

    def find_by_student_id(self, student_id: str) -> User | None:
        wanted = student_id.strip().upper()
        return next((user for user in self.list_all() if user.student_id == wanted), None)


class VehicleRepository(JsonRepository[Vehicle]):
    collection = "vehicles"
    label = "Vehicle"
    entity_class = Vehicle

    def for_owner(self, owner_id: str) -> list[Vehicle]:
        return self.find(lambda v: v.owner_id == owner_id and v.active)


class RideRepository(JsonRepository[Ride]):
    collection = "rides"
    label = "Ride"
    entity_class = Ride

    def for_driver(self, driver_id: str) -> list[Ride]:
        return self.find(lambda ride: ride.driver_id == driver_id)


class BookingRepository(JsonRepository[Booking]):
    collection = "bookings"
    label = "Booking"
    entity_class = Booking

    def for_ride(self, ride_id: str) -> list[Booking]:
        return self.find(lambda booking: booking.ride_id == ride_id)

    def for_passenger(self, passenger_id: str) -> list[Booking]:
        return self.find(lambda booking: booking.passenger_id == passenger_id)


class ActivityRepository(JsonRepository[Activity]):
    collection = "activities"
    label = "Notification"
    entity_class = Activity

    def for_user(self, user_id: str) -> list[Activity]:
        """Newest first. Records are appended in order, so reverse before sorting."""
        mine = self.find(lambda item: item.user_id == user_id)
        mine.reverse()
        mine.sort(key=lambda item: item.created_at, reverse=True)
        return mine


class SessionRepository(JsonRepository[Session]):
    collection = "sessions"
    label = "Session"
    entity_class = Session

    def find_by_token_hash(self, token_hash: str) -> Session | None:
        return next((s for s in self.list_all() if s.token_hash == token_hash), None)

    def purge(self, *, expired_before: datetime, user_id: str | None = None) -> None:
        """Drop expired sessions, and optionally every session of one user."""
        for session in self.list_all():
            if session.expires_at <= expired_before or session.user_id == user_id:
                self.remove(session.id)
