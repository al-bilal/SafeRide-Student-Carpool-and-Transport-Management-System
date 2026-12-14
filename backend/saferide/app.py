"""Composition root: builds one object graph used by the API, the CLI and the showcase."""

from __future__ import annotations

from pathlib import Path

from saferide.config import Settings
from saferide.domain import ExpenseCalculator
from saferide.repositories import JSONStorage
from saferide.services import (
    ActivityService,
    AuthenticationService,
    BookingService,
    DashboardService,
    ExpenseService,
    RideService,
    SearchService,
    UserService,
    VehicleService,
)
from saferide.services.base import Clock, Repositories, system_clock
from saferide.services.security import PasswordHasher, Pbkdf2PasswordHasher


class SafeRideApp:
    """SafeRide is assembled here by composition; nothing creates its own dependencies."""

    def __init__(
        self,
        data_dir: Path | str | None = None,
        *,
        clock: Clock = system_clock,
        hasher: PasswordHasher | None = None,
        calculator: ExpenseCalculator | None = None,
    ) -> None:
        directory = data_dir if data_dir is not None else Settings.from_environment().data_dir
        hasher = hasher or Pbkdf2PasswordHasher()
        calculator = calculator or ExpenseCalculator()
        self.repos = Repositories.over(JSONStorage(directory))
        self.activity = ActivityService(self.repos, clock)
        self.auth = AuthenticationService(self.repos, hasher, self.activity, clock)
        self.users = UserService(self.repos, hasher, clock)
        self.vehicles = VehicleService(self.repos, self.activity, clock)
        self.expenses = ExpenseService(self.repos, calculator, clock)
        self.rides = RideService(self.repos, self.activity, self.expenses, clock)
        self.search = SearchService(self.repos, self.rides, calculator, clock)
        self.bookings = BookingService(self.repos, self.activity, self.expenses, clock)
        self.dashboard = DashboardService(
            self.repos,
            self.rides,
            self.bookings,
            self.expenses,
            self.search,
            self.activity,
            clock,
        )
