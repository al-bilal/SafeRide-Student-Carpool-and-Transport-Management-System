"""All REST endpoints, grouped by resource."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, Request, Response

from saferide.api import schemas as s
from saferide.api.dependencies import SESSION_COOKIE, Container, CurrentUser, Token
from saferide.app import SafeRideApp
from saferide.domain import Booking, BookingStatus, Ride, User, Vehicle
from saferide.services import RideScope, SearchCriteria, SortOrder

auth = APIRouter(prefix="/auth", tags=["authentication"])
users = APIRouter(prefix="/users", tags=["profile"])
vehicles = APIRouter(prefix="/vehicles", tags=["vehicles"])
rides = APIRouter(prefix="/rides", tags=["rides"])
bookings = APIRouter(prefix="/bookings", tags=["bookings"])
general = APIRouter(tags=["dashboard and notifications"])


# -- authentication ---------------------------------------------------------------
def _session(container: SafeRideApp, user: User) -> s.SessionOut:
    return s.SessionOut(
        user=s.UserOut.of(user), unread_notifications=container.activity.unread_count(user)
    )


def _set_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(request.app.state.container.auth.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="strict",
        secure=request.app.state.settings.cookie_secure,
        path="/",
    )


@auth.post("/register", status_code=201)
def register(
    body: s.RegisterIn, request: Request, response: Response, container: Container
) -> s.SessionOut:
    user = container.auth.register(**body.model_dump())
    _set_cookie(request, response, container.auth.open_session(user))
    return _session(container, user)


@auth.post("/login")
def login(
    body: s.LoginIn, request: Request, response: Response, container: Container
) -> s.SessionOut:
    user, token = container.auth.login(body.email, body.password)
    _set_cookie(request, response, token)
    return _session(container, user)


@auth.post("/token")
def issue_token(body: s.LoginIn, container: Container) -> s.TokenOut:
    """Bearer token for scripts and the interactive API docs."""
    _, token = container.auth.login(body.email, body.password)
    return s.TokenOut(access_token=token)


@auth.post("/logout", status_code=204)
def logout(response: Response, container: Container, token: Token) -> None:
    container.auth.logout(token)
    response.delete_cookie(SESSION_COOKIE, path="/")


@auth.get("/me")
def me(user: CurrentUser, container: Container) -> s.SessionOut:
    return _session(container, user)


# -- profile ----------------------------------------------------------------------
@users.patch("/me")
def update_profile(body: s.ProfileIn, user: CurrentUser, container: Container) -> s.UserOut:
    return s.UserOut.of(container.users.update_profile(user, **body.model_dump()))


@users.post("/me/password", status_code=204)
def change_password(
    body: s.PasswordIn, response: Response, user: CurrentUser, container: Container
) -> None:
    container.users.change_password(user, current=body.current_password, new=body.new_password)
    response.delete_cookie(SESSION_COOKIE, path="/")


# -- vehicles ---------------------------------------------------------------------
@vehicles.get("")
def list_vehicles(user: CurrentUser, container: Container) -> list[s.VehicleOut]:
    return [s.VehicleOut.of(v) for v in container.vehicles.list_mine(user)]


@vehicles.post("", status_code=201)
def add_vehicle(body: s.VehicleIn, user: CurrentUser, container: Container) -> s.VehicleOut:
    vehicle: Vehicle = container.vehicles.add(user, **body.model_dump())
    return s.VehicleOut.of(vehicle)


@vehicles.get("/{vehicle_id}")
def get_vehicle(vehicle_id: str, user: CurrentUser, container: Container) -> s.VehicleOut:
    return s.VehicleOut.of(container.vehicles.get_mine(user, vehicle_id))


@vehicles.patch("/{vehicle_id}")
def update_vehicle(
    vehicle_id: str, body: s.VehiclePatch, user: CurrentUser, container: Container
) -> s.VehicleOut:
    return s.VehicleOut.of(container.vehicles.update(user, vehicle_id, **body.model_dump()))


@vehicles.delete("/{vehicle_id}", status_code=204)
def remove_vehicle(vehicle_id: str, user: CurrentUser, container: Container) -> None:
    container.vehicles.remove(user, vehicle_id)


# -- rides ------------------------------------------------------------------------
def _ride(container: SafeRideApp, user: User, ride: Ride) -> s.RideOut:
    return s.RideOut.from_view(container.rides.view(user, ride.id))


@rides.get("/search")
def search_rides(
    user: CurrentUser,
    container: Container,
    departure: str = "",
    destination: str = "",
    travel_date: date | None = None,
    seats: Annotated[int, Query(ge=1, le=14)] = 1,
    sort: SortOrder = SortOrder.DEPARTURE,
    page: Annotated[int, Query(ge=1)] = 1,
) -> s.SearchOut:
    criteria = SearchCriteria(departure, destination, travel_date, seats, sort)
    result = container.search.search(user, criteria, page)
    return s.SearchOut(
        items=[s.RideOut.from_view(v) for v in result.items],
        total=result.total,
        page=result.page,
        pages=result.pages,
    )


@rides.get("/mine")
def my_rides(
    user: CurrentUser, container: Container, scope: RideScope = RideScope.ALL
) -> list[s.RideOut]:
    return [s.RideOut.from_view(v) for v in container.rides.mine(user, scope)]


@rides.post("", status_code=201)
def publish_ride(body: s.RideIn, user: CurrentUser, container: Container) -> s.RideOut:
    return _ride(container, user, container.rides.publish(user, **body.model_dump()))


@rides.get("/{ride_id}")
def get_ride(ride_id: str, user: CurrentUser, container: Container) -> s.RideOut:
    return s.RideOut.from_view(container.rides.view(user, ride_id))


@rides.patch("/{ride_id}")
def update_ride(
    ride_id: str, body: s.RidePatch, user: CurrentUser, container: Container
) -> s.RideOut:
    return _ride(container, user, container.rides.update(user, ride_id, **body.model_dump()))


@rides.post("/{ride_id}/cancel")
def cancel_ride(ride_id: str, user: CurrentUser, container: Container) -> s.RideOut:
    return _ride(container, user, container.rides.cancel(user, ride_id))


@rides.post("/{ride_id}/complete")
def complete_ride(ride_id: str, user: CurrentUser, container: Container) -> s.RideOut:
    return _ride(container, user, container.rides.complete(user, ride_id))


# -- bookings ---------------------------------------------------------------------
def _booking(container: SafeRideApp, user: User, booking: Booking) -> s.BookingOut:
    return s.BookingOut.from_view(container.bookings.view(user, booking.id))


@bookings.get("")
def list_bookings(
    user: CurrentUser, container: Container, status: BookingStatus | None = None
) -> list[s.BookingOut]:
    return [s.BookingOut.from_view(v) for v in container.bookings.mine(user, status)]


@bookings.post("", status_code=201)
def request_seats(body: s.BookingIn, user: CurrentUser, container: Container) -> s.BookingOut:
    return _booking(container, user, container.bookings.request(user, body.ride_id, body.seats))


@bookings.get("/{booking_id}")
def get_booking(booking_id: str, user: CurrentUser, container: Container) -> s.BookingOut:
    return s.BookingOut.from_view(container.bookings.view(user, booking_id))


@bookings.post("/{booking_id}/accept")
def accept_booking(booking_id: str, user: CurrentUser, container: Container) -> s.BookingOut:
    return _booking(container, user, container.bookings.accept(user, booking_id))


@bookings.post("/{booking_id}/reject")
def reject_booking(booking_id: str, user: CurrentUser, container: Container) -> s.BookingOut:
    return _booking(container, user, container.bookings.reject(user, booking_id))


@bookings.post("/{booking_id}/cancel")
def cancel_booking(booking_id: str, user: CurrentUser, container: Container) -> s.BookingOut:
    return _booking(container, user, container.bookings.cancel(user, booking_id))


# -- dashboard, expenses, notifications -------------------------------------------
@general.get("/health")
def health(response: Response, container: Container) -> dict[str, str]:
    """For the host's health check: fails if records can no longer be saved."""
    if not container.repos.storage.is_writable():
        response.status_code = 503
        return {"status": "unavailable"}
    return {"status": "ok"}


@general.get("/meta")
def meta(container: Container) -> s.MetaOut:
    """Reference data and limits, so the browser never hard-codes business rules."""
    return s.MetaOut(
        locations=list(container.search.DEMO_LOCATIONS),
        vehicle_capacity_limits=Vehicle.MAX_CAPACITY,
        max_seats_per_request=Booking.MAX_SEATS_PER_REQUEST,
        max_days_ahead=Ride.MAX_DAYS_AHEAD,
        cancellation_cutoff_minutes=int(
            container.bookings.CANCELLATION_CUTOFF.total_seconds() // 60
        ),
    )


@general.get("/dashboard")
def dashboard(user: CurrentUser, container: Container) -> s.DashboardOut:
    return s.DashboardOut.of(container.dashboard.for_user(user))


@general.get("/expenses")
def expenses(user: CurrentUser, container: Container) -> s.ExpenseReportOut:
    return s.ExpenseReportOut.of(container.expenses.report(user))


@general.get("/notifications")
def notifications(user: CurrentUser, container: Container) -> list[s.ActivityOut]:
    return [s.ActivityOut.of(a) for a in container.activity.recent(user)]


@general.post("/notifications/read", status_code=204)
def mark_notifications_read(user: CurrentUser, container: Container) -> None:
    container.activity.mark_all_read(user)


ROUTERS = (auth, users, vehicles, rides, bookings, general)
