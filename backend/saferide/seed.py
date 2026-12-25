"""Optional demonstration data: ``python -m saferide.seed``.

Records are created through the real services (with a clock set in the past for the
history), so demo data obeys every business rule. The run is one transaction, and it
does nothing if any demo account already exists: existing data is never overwritten.
"""

from __future__ import annotations

import argparse
import os
from datetime import date, datetime, time, timedelta
from pathlib import Path

from saferide.app import SafeRideApp
from saferide.config import is_production
from saferide.domain import Booking, Ride, Role, User, VehicleType
from saferide.exceptions import ConfigurationError, SafeRideError
from saferide.repositories import Storage
from saferide.services.base import Clock, Repositories, system_clock
from saferide.services.security import PasswordHasher

DEMO_PASSWORD = "SafeRide123"

DEMO_ACCOUNTS = {
    "ali": (Role.DRIVER, "Ali Raza", "ali.raza@uol.edu.pk", "UOL-70123", "0300 1234567"),
    "hina": (Role.DRIVER, "Hina Shah", "hina.shah@ucp.edu.pk", "UCP-55821", "0321 7654321"),
    "sara": (Role.PASSENGER, "Sara Khan", "sara.khan@uol.edu.pk", "UOL-70456", "0333 2223344"),
    "usman": (Role.PASSENGER, "Usman Tariq", "usman.tariq@ucp.edu.pk", "UCP-55990", "0345 9988776"),
    "ayesha": (
        Role.PASSENGER,
        "Ayesha Noor",
        "ayesha.noor@cuilahore.edu.pk",
        "FA23-BSE-041",
        "0302 4455667",
    ),
}


class _SeedClock:
    """A clock that can be moved, so past rides can be published and then completed."""

    def __init__(self, now: datetime) -> None:
        self.current = now

    def __call__(self) -> datetime:
        return self.current


def has_demo_accounts(repos: Repositories) -> bool:
    return any(repos.users.find_by_email(account[2]) for account in DEMO_ACCOUNTS.values())


def seed(
    data_dir: Path | str | None = None,
    *,
    storage: Storage | None = None,
    clock: Clock = system_clock,
    hasher: PasswordHasher | None = None,
    password: str | None = None,
) -> bool:
    """Create the demo data. Returns ``False`` if demo accounts are already present.

    A production server needs its own ``password``: the default is public.
    """
    password = password or DEMO_PASSWORD
    if is_production() and password == DEMO_PASSWORD:
        raise ConfigurationError(
            "Choose a private password for demo accounts on a public server: set "
            "SAFERIDE_SEED_PASSWORD."
        )
    PasswordHasher.check_strength(password)
    now = clock()
    today = now.date()
    moving = _SeedClock(now)
    app = SafeRideApp(data_dir, storage=storage, clock=moving, hasher=hasher)

    with app.repos.storage.transaction():
        if has_demo_accounts(app.repos):
            return False

        moving.current = datetime.combine(today - timedelta(days=12), time(9, 0))
        people: dict[str, User] = {
            key: app.auth.register(
                role=role,
                full_name=name,
                email=email,
                student_id=student_id,
                phone=phone,
                password=password,
            )
            for key, (role, name, email, student_id, phone) in DEMO_ACCOUNTS.items()
        }
        cars = {
            "ali": app.vehicles.add(
                people["ali"],
                make="Toyota",
                model="Corolla",
                registration_number="LEA-1234",
                color="White",
                vehicle_type=VehicleType.SEDAN,
                seating_capacity=5,
            ),
            "hina": app.vehicles.add(
                people["hina"],
                make="Suzuki",
                model="Cultus",
                registration_number="LEB-5521",
                color="Silver",
                vehicle_type=VehicleType.HATCHBACK,
                seating_capacity=5,
            ),
        }

        def publish(
            who: str,
            start: str,
            end: str,
            day: date,
            at: time,
            seats: int,
            fuel: str,
            notes: str = "",
        ) -> Ride:
            return app.rides.publish(
                people[who],
                vehicle_id=cars[who].id,
                departure=start,
                destination=end,
                travel_date=day,
                departure_time=at,
                seats_offered=seats,
                fuel_expense=fuel,
                notes=notes,
            )

        def book(who: str, ride: Ride, seats: int = 1, *, accept: bool = True) -> Booking:
            booking = app.bookings.request(people[who], ride.id, seats)
            if accept:
                driver = app.repos.users.get(ride.driver_id)
                return app.bookings.accept(driver, booking.id)
            return booking

        # Completed history.
        for days_ago, who, start, end, fuel, riders in (
            (7, "ali", "Johar Town", "University of Lahore", "1200", ("sara", "usman")),
            (5, "hina", "Wapda Town", "UCP", "800", ("usman",)),
            (2, "ali", "University of Lahore", "Johar Town", "1100", ("sara",)),
        ):
            day = today - timedelta(days=days_ago)
            moving.current = datetime.combine(day - timedelta(days=1), time(20, 0))
            ride = publish(who, start, end, day, time(7, 45), 3, fuel)
            for rider in riders:
                book(rider, ride)
            moving.current = datetime.combine(day, time(9, 30))
            app.rides.complete(people[who], ride.id)

        # Upcoming rides.
        moving.current = now
        tomorrow = today + timedelta(days=1)
        morning = publish(
            "ali",
            "Johar Town",
            "University of Lahore",
            tomorrow,
            time(7, 45),
            3,
            "1200",
            "Pickup near Emporium Mall. Please be five minutes early.",
        )
        publish("ali", "University of Lahore", "Johar Town", tomorrow, time(16, 30), 3, "1200")
        valencia = publish(
            "hina",
            "Valencia Town",
            "COMSATS Lahore",
            tomorrow,
            time(8, 15),
            3,
            "750",
            "Via Raiwind Road.",
        )
        publish(
            "hina", "DHA", "University of Lahore", today + timedelta(days=2), time(8, 0), 4, "1500"
        )
        publish("hina", "Wapda Town", "UCP", today + timedelta(days=3), time(8, 30), 3, "650")
        publish(
            "ali",
            "Model Town",
            "University of Lahore",
            today + timedelta(days=4),
            time(7, 30),
            4,
            "1350",
        )
        publish(
            "ali",
            "Township",
            "University of Lahore",
            today + timedelta(days=5),
            time(7, 40),
            3,
            "900",
        )

        book("sara", morning)
        book("usman", morning, accept=False)
        book("ayesha", valencia, accept=False)
    return True


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Add SafeRide demonstration data.")
    parser.add_argument("--data-dir", type=Path, help="JSON data directory")
    args = parser.parse_args(argv)
    password = os.getenv("SAFERIDE_SEED_PASSWORD")
    try:
        created = seed(args.data_dir, password=password)
    except SafeRideError as error:
        raise SystemExit(f"Demo data was not created: {error.message}") from None
    if not created:
        print("Demo accounts already exist. Nothing was changed.")
        return
    shown = "set in SAFERIDE_SEED_PASSWORD" if password else DEMO_PASSWORD
    print("Demo data created. Every account uses the password", shown)
    for role, name, email, *_ in DEMO_ACCOUNTS.values():
        print(f"  {role.value:<10} {name:<12} {email}")


if __name__ == "__main__":
    main()
