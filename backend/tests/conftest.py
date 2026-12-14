"""Shared fixtures. Each test gets its own data directory and a controllable clock."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from itertools import count
from pathlib import Path

import pytest

from saferide.app import SafeRideApp
from saferide.domain import Ride, Role, User, Vehicle, VehicleType
from saferide.services.security import Pbkdf2PasswordHasher

PASSWORD = "Password123"
NOW = datetime(2026, 3, 10, 9, 0)


class FakeClock:
    def __init__(self) -> None:
        self.current = NOW

    def __call__(self) -> datetime:
        return self.current

    def advance(self, **delta: float) -> None:
        self.current += timedelta(**delta)


class World:
    """Factory helpers that go through the real services."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.clock = FakeClock()
        self.app = SafeRideApp(data_dir, clock=self.clock, hasher=Pbkdf2PasswordHasher(1_000))
        self._numbers = count(1)

    def user(self, role: Role, name: str = "Test Student") -> User:
        number = next(self._numbers)
        return self.app.auth.register(
            role=role,
            full_name=name,
            email=f"user{number}@uol.edu.pk",
            student_id=f"UOL-{1000 + number}",
            phone="0300 1234567",
            password=PASSWORD,
        )

    def driver(self) -> User:
        return self.user(Role.DRIVER, "Ali Raza")

    def passenger(self, name: str = "Sara Khan") -> User:
        return self.user(Role.PASSENGER, name)

    def vehicle(self, driver: User, seats: int = 5) -> Vehicle:
        return self.app.vehicles.add(
            driver,
            make="Toyota",
            model="Corolla",
            registration_number=f"LEA-{next(self._numbers) + 100}",
            color="White",
            vehicle_type=VehicleType.SEDAN,
            seating_capacity=seats,
        )

    def ride(
        self,
        driver: User,
        vehicle: Vehicle | None = None,
        *,
        departure: str = "Johar Town",
        destination: str = "University of Lahore",
        day: date | None = None,
        at: time = time(7, 45),
        seats: int = 3,
        fuel: str = "1200",
    ) -> Ride:
        existing = self.app.vehicles.list_mine(driver)
        vehicle = vehicle or (existing[0] if existing else self.vehicle(driver))
        return self.app.rides.publish(
            driver,
            vehicle_id=vehicle.id,
            departure=departure,
            destination=destination,
            travel_date=day or NOW.date() + timedelta(days=1),
            departure_time=at,
            seats_offered=seats,
            fuel_expense=fuel,
        )

    def seats_left(self, ride: Ride) -> int:
        return self.app.repos.rides.get(ride.id).available_seats


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "data")


@pytest.fixture
def trip(world: World) -> tuple[World, User, User, Ride]:
    """A driver with a published ride, and one passenger."""
    driver = world.driver()
    ride = world.ride(driver)
    return world, driver, world.passenger(), ride
