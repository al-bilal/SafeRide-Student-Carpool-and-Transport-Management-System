"""SearchService: find open rides."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import ClassVar

from saferide.domain import ExpenseCalculator, Ride, User
from saferide.services.base import Clock, Repositories, Service, system_clock
from saferide.services.rides import RideService
from saferide.services.views import Directory, RideView


class SortOrder(StrEnum):
    DEPARTURE = "departure"
    COST = "cost"


@dataclass(frozen=True)
class SearchCriteria:
    departure: str = ""
    destination: str = ""
    travel_date: date | None = None
    seats: int = 1
    sort: SortOrder = SortOrder.DEPARTURE


@dataclass(frozen=True)
class SearchPage:
    items: list[RideView]
    total: int
    page: int
    pages: int


class SearchService(Service):
    PAGE_SIZE: ClassVar[int] = 8
    #: Suggested places for autocomplete; any location may still be typed.
    DEMO_LOCATIONS: ClassVar[tuple[str, ...]] = (
        "COMSATS Lahore",
        "DHA",
        "Johar Town",
        "Model Town",
        "Township",
        "UCP",
        "University of Lahore",
        "Valencia Town",
        "Wapda Town",
    )

    def __init__(
        self,
        repos: Repositories,
        rides: RideService,
        calculator: ExpenseCalculator,
        clock: Clock = system_clock,
    ) -> None:
        super().__init__(repos, clock)
        self._rides = rides
        self._calculator = calculator

    @staticmethod
    def matches(query: str, place: str) -> bool:
        """Case-insensitive partial match; an empty query matches everything."""
        return " ".join(query.split()).casefold() in place.casefold()

    def open_rides(self, criteria: SearchCriteria, directory: Directory) -> list[Ride]:
        now = self.now()
        found = [
            ride
            for ride in directory.rides.values()
            if ride.is_open(now)
            and ride.available_seats >= max(criteria.seats, 1)
            and self.matches(criteria.departure, ride.departure)
            and self.matches(criteria.destination, ride.destination)
            and (criteria.travel_date is None or ride.travel_date == criteria.travel_date)
        ]
        if criteria.sort is SortOrder.COST:
            return sorted(
                found,
                key=lambda r: (
                    r.fuel_expense / (r.booked_seats + criteria.seats + 1),
                    r.departure_at,
                ),
            )
        return sorted(found, key=lambda r: r.departure_at)

    def search(self, actor: User, criteria: SearchCriteria, page: int = 1) -> SearchPage:
        self.require(actor, "search_rides")
        directory = Directory(self.repos, self._calculator)
        found = self.open_rides(criteria, directory)
        pages = max(1, math.ceil(len(found) / self.PAGE_SIZE))
        page = min(max(page, 1), pages)
        start = (page - 1) * self.PAGE_SIZE
        items = [
            self._rides.build_view(directory, actor, ride)
            for ride in found[start : start + self.PAGE_SIZE]
        ]
        return SearchPage(items, len(found), page, pages)
