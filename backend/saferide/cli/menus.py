"""Role menus.

``Menu`` is abstract. ``DriverMenu`` and ``PassengerMenu`` supply different actions,
and the application loop runs either one without knowing which it has.
Menus only collect input and print results; every rule is enforced by the services.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import date, time
from typing import Any

from saferide.app import SafeRideApp
from saferide.cli.console import Console
from saferide.cli.formatting import booking_label, ride_label, rupees
from saferide.domain import BookingStatus, Driver, Passenger, User, VehicleType
from saferide.exceptions import SafeRideError, ValidationError
from saferide.services import RideScope, SearchCriteria
from saferide.services.views import BookingView, RideView

Action = tuple[str, Callable[[], None]]


def parse_date(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValidationError("Use the date format YYYY-MM-DD.", field="travel_date") from None


def parse_time(text: str) -> time:
    try:
        return time.fromisoformat(text)
    except ValueError:
        raise ValidationError("Use 24-hour time such as 07:45.", field="departure_time") from None


def parse_int(text: str, field: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise ValidationError(f"{field} must be a whole number.") from None


class Menu(ABC):
    title: str

    def __init__(self, app: SafeRideApp, console: Console, user: User) -> None:
        self.app, self.console, self.user = app, console, user
        self._signed_out = False

    @abstractmethod
    def actions(self) -> list[Action]:
        """Role-specific menu entries."""

    def shared_actions(self) -> list[Action]:
        return [
            ("Notifications", self.notifications),
            ("My profile", self.profile),
            ("Logout", self.logout),
        ]

    def run(self) -> None:
        while not self._signed_out:
            self.user = self.app.repos.users.get(self.user.id)
            self.console.heading(f"{self.title} - {self.user.full_name}")
            entries = self.actions() + self.shared_actions()
            choice = self.console.choose([label for label, _ in entries])
            if choice is None:
                self.logout()
                continue
            try:
                entries[choice][1]()
            except SafeRideError as error:
                self.console.say(f"! {error.message}")

    def logout(self) -> None:
        self._signed_out = True
        self.console.say("Signed out.")

    # -- shared screens ------------------------------------------------------------
    def notifications(self) -> None:
        self.console.heading("Notifications")
        items = self.app.activity.recent(self.user, 15)
        for item in items:
            marker = " " if item.read else "*"
            self.console.say(f"{marker} {item.created_at:%d %b %H:%M}  {item.message}")
        if not items:
            self.console.say("Nothing yet.")
        self.app.activity.mark_all_read(self.user)

    def profile(self) -> None:
        self.console.heading("Profile")
        user = self.user
        self.console.say(f"{user.describe()}\n{user.email} | {user.student_id} | {user.phone}")
        choice = self.console.choose(["Edit name and phone", "Change password"])
        if choice == 0:
            self.app.users.update_profile(
                user,
                full_name=self.console.ask("Full name", user.full_name),
                phone=self.console.ask("Phone", user.phone),
            )
            self.console.say("Profile updated.")
        elif choice == 1:
            self.app.users.change_password(
                user,
                current=self.console.ask_secret("Current password"),
                new=self.console.ask_secret("New password"),
            )
            self.console.say("Password changed. Please sign in again.")
            self._signed_out = True

    def expenses(self) -> None:
        self.console.heading("Estimated expenses")
        report = self.app.expenses.report(self.user)
        self.console.table(
            ["Date", "Route", "Fuel", "People", "Per seat", "Your share"],
            [
                [
                    f"{line.ride.travel_date:%d %b}",
                    line.ride.route,
                    rupees(line.expense.total),
                    line.expense.participants,
                    rupees(line.expense.seat_share),
                    rupees(line.my_share) + ("" if line.confirmed else " (if accepted)"),
                ]
                for line in report.lines
            ],
        )
        self.console.say(f"Upcoming: {rupees(report.upcoming_total)}")
        self.console.say(f"Completed: {rupees(report.completed_total)}")

    def dashboard(self) -> None:
        self.console.heading("Dashboard")
        board = self.app.dashboard.for_user(self.user)
        for name, value in board.counts.items():
            self.console.say(f"  {name.replace('_', ' ').capitalize():<24}{value}")
        for name, amount in board.money.items():
            self.console.say(f"  {name.replace('_', ' ').capitalize():<24}{rupees(amount)}")
        if board.next_ride:
            self.console.say(f"\nNext ride: {ride_label(board.next_ride)}")
        if board.recent_activity:
            self.console.say("\nRecent activity:")
            for item in board.recent_activity:
                self.console.say(f"  - {item.message}")

    # -- helpers -------------------------------------------------------------------
    def pick_ride(self, views: list[RideView], empty: str) -> RideView | None:
        if not views:
            self.console.say(empty)
            return None
        index = self.console.choose([ride_label(v) for v in views])
        return None if index is None else views[index]

    def pick_booking(self, views: list[BookingView], empty: str) -> BookingView | None:
        if not views:
            self.console.say(empty)
            return None
        index = self.console.choose([booking_label(v) for v in views])
        return None if index is None else views[index]


class DriverMenu(Menu):
    title = "Driver menu"

    def actions(self) -> list[Action]:
        return [
            ("Dashboard", self.dashboard),
            ("My vehicles", self.vehicles),
            ("Register a vehicle", self.add_vehicle),
            ("Publish a ride", self.publish),
            ("Manage upcoming rides", self.manage_rides),
            ("Booking requests", self.requests),
            ("Confirmed passengers", self.passengers),
            ("Ride history and completion", self.history),
            ("Expenses", self.expenses),
        ]

    def _vehicle_fields(self, current: dict[str, Any]) -> dict[str, Any]:
        ask = self.console.ask
        fields = {
            name: ask(label, str(current.get(name, "")))
            for name, label in (
                ("make", "Make"),
                ("model", "Model"),
                ("registration_number", "Registration number (e.g. LEA-1234)"),
                ("color", "Color"),
            )
        }
        kinds = "/".join(kind.value for kind in VehicleType)
        kind = ask(f"Type ({kinds})", str(current.get("vehicle_type", "sedan"))).lower()
        if kind not in {k.value for k in VehicleType}:
            raise ValidationError(f"Type must be one of {kinds}.")
        capacity = ask("Seats including driver", str(current.get("seating_capacity", 5)))
        return {
            **fields,
            "vehicle_type": VehicleType(kind),
            "seating_capacity": parse_int(capacity, "Seats"),
        }

    def add_vehicle(self) -> None:
        self.console.heading("Register a vehicle")
        vehicle = self.app.vehicles.add(self.user, **self._vehicle_fields({}))
        self.console.say(f"Registered {vehicle.display_name} ({vehicle.registration_number}).")

    def vehicles(self) -> None:
        self.console.heading("My vehicles")
        owned = self.app.vehicles.list_mine(self.user)
        if not owned:
            self.console.say("No vehicles yet.")
            return
        index = self.console.choose(
            [
                f"{v.display_name} {v.registration_number} ({v.seating_capacity} seats)"
                for v in owned
            ]
        )
        if index is None:
            return
        vehicle = owned[index]
        action = self.console.choose(["Edit", "Remove"])
        if action == 0:
            fields = self._vehicle_fields(vehicle.to_dict())
            self.app.vehicles.update(self.user, vehicle.id, **fields)
            self.console.say("Vehicle updated.")
        elif action == 1 and self.console.confirm("Remove this vehicle?"):
            self.app.vehicles.remove(self.user, vehicle.id)
            self.console.say("Vehicle removed.")

    def publish(self) -> None:
        self.console.heading("Publish a ride")
        owned = self.app.vehicles.list_mine(self.user)
        if not owned:
            self.console.say("Register a vehicle first.")
            return
        index = self.console.choose([v.display_name for v in owned], "Vehicle")
        if index is None:
            return
        ask = self.console.ask
        ride = self.app.rides.publish(
            self.user,
            vehicle_id=owned[index].id,
            departure=ask("Departure"),
            destination=ask("Destination"),
            travel_date=parse_date(ask("Date (YYYY-MM-DD)")),
            departure_time=parse_time(ask("Time (HH:MM)")),
            seats_offered=parse_int(ask("Seats offered"), "Seats"),
            fuel_expense=ask("Estimated fuel expense (Rs.)"),
            notes=ask("Notes (optional)"),
        )
        self.console.say(f"Published {ride.route}.")

    def manage_rides(self) -> None:
        self.console.heading("Upcoming rides")
        view = self.pick_ride(
            self.app.rides.mine(self.user, RideScope.UPCOMING), "No upcoming rides."
        )
        if view is None:
            return
        ride = view.ride
        action = self.console.choose(["Edit", "Cancel ride"])
        if action == 0:
            ask = self.console.ask
            self.app.rides.update(
                self.user,
                ride.id,
                departure=ask("Departure", ride.departure),
                destination=ask("Destination", ride.destination),
                travel_date=parse_date(ask("Date", ride.travel_date.isoformat())),
                departure_time=parse_time(ask("Time", f"{ride.departure_time:%H:%M}")),
                seats_offered=parse_int(ask("Seats offered", str(ride.seats_offered)), "Seats"),
                fuel_expense=ask("Fuel expense", str(ride.fuel_expense)),
                notes=ask("Notes", ride.notes),
            )
            self.console.say("Ride updated.")
        elif action == 1 and self.console.confirm("Cancel this ride and notify passengers?"):
            self.app.rides.cancel(self.user, ride.id)
            self.console.say("Ride cancelled.")

    def requests(self) -> None:
        self.console.heading("Pending booking requests")
        pending = [
            v for v in self.app.bookings.mine(self.user, BookingStatus.PENDING) if not v.departed
        ]
        if not pending:
            self.console.say("No pending requests.")
            return
        index = self.console.choose(
            [f"{v.passenger.full_name}: {booking_label(v)}" for v in pending]
        )
        if index is None:
            return
        chosen = pending[index].booking
        action = self.console.choose(["Accept", "Reject"])
        if action == 0:
            self.app.bookings.accept(self.user, chosen.id)
            ride = self.app.repos.rides.get(chosen.ride_id)
            self.console.say(f"Accepted. {ride.available_seats} seat(s) remain.")
        elif action == 1:
            self.app.bookings.reject(self.user, chosen.id)
            self.console.say("Request rejected.")

    def passengers(self) -> None:
        self.console.heading("Confirmed passengers")
        accepted = self.app.bookings.mine(self.user, BookingStatus.ACCEPTED)
        self.console.table(
            ["Date", "Route", "Passenger", "Phone", "Seats", "Share"],
            [
                [
                    f"{v.ride.travel_date:%d %b}",
                    v.ride.route,
                    v.passenger.full_name,
                    v.passenger_phone,
                    v.booking.seats,
                    rupees(v.booking.expense_share),
                ]
                for v in accepted
            ],
        )

    def history(self) -> None:
        self.console.heading("Ride history")
        view = self.pick_ride(self.app.rides.mine(self.user, RideScope.HISTORY), "No past rides.")
        if view is None:
            return
        expense = view.expense
        self.console.say(
            f"Fuel {rupees(expense.total)} shared by {expense.participants}: "
            f"per seat {rupees(expense.seat_share)}, you {rupees(expense.driver_share)}."
        )
        if view.ride.status.value == "scheduled" and self.console.confirm("Mark as completed?"):
            self.app.rides.complete(self.user, view.ride.id)
            self.console.say("Ride completed.")


class PassengerMenu(Menu):
    title = "Passenger menu"

    def actions(self) -> list[Action]:
        return [
            ("Dashboard", self.dashboard),
            ("Find rides and request seats", self.find),
            ("My bookings", self.my_bookings),
            ("Upcoming trips", self.upcoming),
            ("Ride history", self.history),
            ("Expenses", self.expenses),
        ]

    def find(self) -> None:
        self.console.heading("Find rides")
        ask = self.console.ask
        departure = ask("From (blank for any)")
        destination = ask("To (blank for any)")
        day = ask("Date YYYY-MM-DD (blank for any)")
        criteria = SearchCriteria(
            departure,
            destination,
            parse_date(day) if day else None,
            parse_int(ask("Seats needed", "1"), "Seats"),
        )
        page = 1
        while True:
            result = self.app.search.search(self.user, criteria, page)
            if not result.items:
                self.console.say("No rides match. Try fewer filters.")
                return
            self.console.say(f"{result.total} ride(s), page {result.page} of {result.pages}.")
            labels = [f"{ride_label(v)}  with {v.driver.full_name}" for v in result.items]
            if result.page < result.pages:
                labels.append("Next page")
            index = self.console.choose(labels)
            if index is None:
                return
            if index == len(result.items):
                page += 1
                continue
            self._request(result.items[index], criteria.seats)
            return

    def _request(self, view: RideView, seats: int) -> None:
        ride, vehicle = view.ride, view.vehicle
        self.console.say(f"{vehicle.display_name} ({vehicle.registration_number})")
        if ride.notes:
            self.console.say(f"Driver's note: {ride.notes}")
        if seats in view.quotes:
            self.console.say(f"Estimated share for {seats} seat(s): {rupees(view.quotes[seats])}")
        if self.console.confirm(f"Request {seats} seat(s)?"):
            self.app.bookings.request(self.user, ride.id, seats)
            self.console.say("Request sent. The driver will accept or reject it.")

    def my_bookings(self) -> None:
        self.console.heading("My bookings")
        view = self.pick_booking(self.app.bookings.mine(self.user), "No bookings yet.")
        if view is None:
            return
        self.console.say(f"Driver: {view.driver.full_name} {view.driver_phone or ''}")
        if view.can_cancel and self.console.confirm("Cancel this booking?"):
            self.app.bookings.cancel(self.user, view.booking.id)
            self.console.say("Booking cancelled.")

    def upcoming(self) -> None:
        self.console.heading("Upcoming trips")
        trips = [
            v for v in self.app.bookings.mine(self.user, BookingStatus.ACCEPTED) if not v.departed
        ]
        for view in reversed(trips):
            self.console.say(
                f"  {booking_label(view)}\n     {view.driver.full_name} {view.driver_phone}"
            )
        if not trips:
            self.console.say("No upcoming trips.")

    def history(self) -> None:
        self.console.heading("Ride history")
        past = [
            v for v in self.app.bookings.mine(self.user) if v.departed or not v.booking.is_active
        ]
        for view in past:
            self.console.say(f"  {booking_label(view)}")
        if not past:
            self.console.say("No past rides.")


#: Polymorphism: the class of the signed-in user decides which menu runs.
MENUS: dict[type[User], type[Menu]] = {Driver: DriverMenu, Passenger: PassengerMenu}
