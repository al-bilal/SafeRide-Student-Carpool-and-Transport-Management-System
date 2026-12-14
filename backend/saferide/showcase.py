"""Live demonstration of the OOP concepts: ``python -m saferide.showcase``.

Everything below runs the real classes against a temporary data directory, so your
own records are never touched. Source references are read from the code itself with
``inspect``, so the file names and line numbers are always correct.
"""

from __future__ import annotations

import inspect
import tempfile
from collections import Counter
from collections.abc import Callable
from dataclasses import FrozenInstanceError
from datetime import datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from saferide.app import SafeRideApp
from saferide.domain import (
    Booking,
    BookingStatus,
    Driver,
    Entity,
    EqualSplitStrategy,
    ExpenseCalculator,
    Passenger,
    Ride,
    Role,
    SplitStrategy,
    User,
    Vehicle,
    VehicleType,
)
from saferide.exceptions import BookingError, SafeRideError
from saferide.repositories import JsonRepository, Repository, RideRepository
from saferide.services.security import Pbkdf2PasswordHasher
from saferide.services.views import Directory

Say = Callable[[str], None]
PACKAGE_ROOT = Path(__file__).resolve().parent.parent


def where(target: Any) -> str:
    """``path/to/file.py:line (Name)`` for a class, method or property."""
    if isinstance(target, property):
        target = target.fget
    target = inspect.unwrap(target)
    path = Path(inspect.getsourcefile(target) or "").resolve()
    line = inspect.getsourcelines(target)[1]
    return f"{path.relative_to(PACKAGE_ROOT).as_posix()}:{line} ({target.__qualname__})"


class Showcase:
    def __init__(self, say: Say, directory: str) -> None:
        self.say = say
        self.now = datetime.now().replace(hour=6, minute=0, second=0, microsecond=0)
        self.app = SafeRideApp(
            directory, clock=lambda: self.now, hasher=Pbkdf2PasswordHasher(iterations=1_000)
        )

    def title(self, text: str, *sources: Any) -> None:
        self.say(f"\n--- {text} " + "-" * max(4, 62 - len(text)))
        for source in sources:
            self.say(f"    source: {where(source)}")

    def attempt(self, label: str, action: Callable[[], object]) -> None:
        """Run something that the design must refuse, and show the refusal."""
        try:
            action()
        except (SafeRideError, AttributeError, TypeError, FrozenInstanceError) as error:
            self.say(f"  {label}\n    refused with {type(error).__name__}: {error}")
        else:
            raise RuntimeError(f"{label} should have been refused")

    def run(self) -> None:
        self.say("SafeRide - Object-Oriented Programming showcase")
        driver, passengers = self.classes_and_constructors()
        self.inheritance_and_polymorphism(driver, passengers[0])
        self.abstraction()
        ride = self.composition(driver, passengers)
        self.encapsulation(driver, passengers, ride)
        self.static_and_class_members()
        self.exception_handling(passengers[0])
        self.collections(ride)
        self.solid()
        self.say("\nShowcase complete. Temporary data has been discarded.")

    def classes_and_constructors(self) -> tuple[User, list[User]]:
        self.title("1. Classes, objects and constructors", Entity.__init__, User.__init__)
        register = self.app.auth.register
        driver = register(
            role=Role.DRIVER,
            full_name="Ali Raza",
            email="ali@uol.edu.pk",
            student_id="UOL-1001",
            phone="03001234567",
            password="Showcase123",
        )
        passengers = [
            register(
                role=Role.PASSENGER,
                full_name=name,
                email=f"{key}@uol.edu.pk",
                student_id=f"UOL-{number}",
                phone="03001112233",
                password="Showcase123",
            )
            for key, name, number in (("sara", "Sara Khan", 2001), ("usman", "Usman T", 2002))
        ]
        for user in (driver, *passengers):
            self.say(f"  created {user!r}: {user.full_name}")
        return driver, passengers

    def inheritance_and_polymorphism(self, driver: User, passenger: User) -> None:
        self.title(
            "2. Inheritance and polymorphism",
            User,
            Driver,
            Passenger,
            Driver.capabilities,
            Passenger.capabilities,
        )
        self.say(f"  Driver MRO: {' -> '.join(c.__name__ for c in Driver.__mro__)}")
        for user in (driver, passenger):  # same calls, different behaviour
            self.say(f"  {type(user).__name__}.describe(): {user.describe()}")
            self.say(f"    capabilities: {', '.join(sorted(user.capabilities()))}")
        record = driver.to_dict()
        rebuilt = User.from_dict(record)
        self.say(f"  User.from_dict(role='driver') built a {type(rebuilt).__name__}")

    def abstraction(self) -> None:
        self.title(
            "3. Abstraction", Entity, Repository, JsonRepository, SplitStrategy, EqualSplitStrategy
        )
        self.attempt("Entity() is abstract", lambda: Entity())  # type: ignore[abstract]
        self.attempt(
            "User(...) is abstract",
            lambda: User(  # type: ignore[abstract]
                full_name="Nobody",
                email="n@uol.edu.pk",
                student_id="UOL-0000",
                phone="03000000000",
                password_hash="x",
            ),
        )
        self.say(f"  RideRepository is a Repository: {issubclass(RideRepository, Repository)}")

        class DriverPaysAll(SplitStrategy):
            name = "driver-pays"

            def split(self, total: Decimal, passenger_seats: int) -> tuple[Decimal, Decimal]:
                return Decimal("0.00"), total

        for strategy in (EqualSplitStrategy(), DriverPaysAll()):
            expense = ExpenseCalculator(strategy).calculate("demo", Decimal("900"), 2)
            self.say(
                f"  {strategy.name:<12} seat share {expense.seat_share}, "
                f"driver {expense.driver_share}"
            )

    def composition(self, driver: User, passengers: list[User]) -> Ride:
        self.title("4. Composition", SafeRideApp.__init__, Ride.__init__)
        car = self.app.vehicles.add(
            driver,
            make="Toyota",
            model="Corolla",
            registration_number="lea 1234",
            color="White",
            vehicle_type=VehicleType.SEDAN,
            seating_capacity=5,
        )
        ride = self.app.rides.publish(
            driver,
            vehicle_id=car.id,
            departure="Johar Town",
            destination="University of Lahore",
            travel_date=self.now.date() + timedelta(days=1),
            departure_time=time(7, 45),
            seats_offered=3,
            fuel_expense="1200",
        )
        booking = self.app.bookings.request(passengers[0], ride.id)
        self.app.bookings.accept(driver, booking.id)
        view = self.app.rides.view(driver, ride.id)
        self.say(f"  RideView is composed of: {view.ride!r}, {view.driver!r},")
        self.say(f"    {view.vehicle!r}, {view.requests[0].booking!r}, {view.expense}")
        return view.ride

    def encapsulation(self, driver: User, passengers: list[User], ride: Ride) -> None:
        self.title("5. Encapsulation", Ride.available_seats, Ride.reserve_seats, Booking._move_to)
        self.attempt(
            "ride.available_seats = 99",
            lambda: setattr(ride, "available_seats", 99),
        )
        self.attempt("ride.reserve_seats(10)", lambda: ride.reserve_seats(10))
        accepted = self.app.bookings.mine(driver)[0].booking
        self.attempt(
            "approving the same booking twice",
            lambda: self.app.bookings.accept(driver, accepted.id),
        )
        second = self.app.bookings.request(passengers[1], ride.id)
        self.app.bookings.accept(driver, second.id)
        view = self.app.rides.view(driver, ride.id)
        self.say(
            f"  After two approvals: {view.ride.available_seats} seat free; "
            f"Rs. {view.expense.total} / {view.expense.participants} people = "
            f"Rs. {view.expense.seat_share} each"
        )
        self.attempt(
            "changing a frozen Expense",
            lambda: setattr(view.expense, "total", Decimal("1")),
        )

    def static_and_class_members(self) -> None:
        self.title(
            "6. Static methods, class methods and class variables",
            Vehicle.normalize_registration,
            User.validate_email,
            Entity.generate_id,
        )
        self.say(
            f"  normalize_registration('leb 99a') -> {Vehicle.normalize_registration('leb 99a')}"
        )
        self.say(f"  Ride.TRIP_WINDOW = {Ride.TRIP_WINDOW}")
        self.say(f"  Booking.MAX_SEATS_PER_REQUEST = {Booking.MAX_SEATS_PER_REQUEST}")
        self.say(
            "  ID prefixes: "
            + ", ".join(f"{c.__name__}={c.ID_PREFIX}" for c in (User, Vehicle, Ride, Booking))
        )

    def exception_handling(self, passenger: User) -> None:
        self.title("7. Custom exceptions", SafeRideError, BookingError)
        ride = self.app.repos.rides.list_all()[0]
        self.attempt(
            "booking the same ride twice", lambda: self.app.bookings.request(passenger, ride.id)
        )
        self.attempt(
            "a passenger publishing a vehicle",
            lambda: self.app.vehicles.list_mine(passenger),
        )
        self.say(f"  BookingError -> {' -> '.join(c.__name__ for c in BookingError.__mro__[1:4])}")

    def collections(self, ride: Ride) -> None:
        self.title("8. Collections", Booking, Directory.bookings_for)
        bookings = self.app.repos.bookings.for_ride(ride.id)  # list
        by_status = Counter(b.status.value for b in bookings)  # dict subclass
        riders = {b.passenger_id for b in bookings}  # set
        self.say(f"  list of bookings: {len(bookings)}; by status: {dict(by_status)}")
        self.say(f"  set of unique passengers: {len(riders)}")
        self.say(
            f"  frozenset of allowed moves from pending: "
            f"{sorted(s.value for s in Booking.TRANSITIONS[BookingStatus.PENDING])}"
        )

    def solid(self) -> None:
        self.title("9. SOLID", ExpenseCalculator.__init__, Repository)
        self.say("  S: entities hold rules, services hold use cases, repositories hold I/O")
        self.say("  O: a new SplitStrategy needs no change to ExpenseCalculator")
        self.say("  L: any User subclass works wherever a User is expected")
        self.say("  I: PasswordHasher, SplitStrategy and Repository are small interfaces")
        self.say("  D: services receive repositories, clock, hasher and calculator")


def run_showcase(say: Say = print) -> None:
    with tempfile.TemporaryDirectory() as directory:
        Showcase(say, directory).run()


def main() -> None:
    run_showcase()


if __name__ == "__main__":
    main()
