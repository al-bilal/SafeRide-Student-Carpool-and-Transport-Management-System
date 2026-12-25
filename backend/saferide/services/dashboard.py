"""DashboardService: every figure is computed from stored records.

``DashboardBuilder`` is abstract; the driver and passenger builders produce
different dashboards through the same ``build`` call (polymorphism).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal

from saferide.domain import Activity, BookingStatus, RideStatus, Role, User
from saferide.services.activity import ActivityService
from saferide.services.base import Clock, Repositories, Service, system_clock
from saferide.services.bookings import BookingService
from saferide.services.expenses import ExpenseService
from saferide.services.rides import RideScope, RideService
from saferide.services.search import SearchCriteria, SearchService
from saferide.services.views import BookingView, Directory, RideView


@dataclass(frozen=True)
class Dashboard:
    role: Role
    #: Named counters, such as ``{"pending_requests": 2}``.
    counts: dict[str, int]
    #: Named rupee totals.
    money: dict[str, Decimal]
    recent_activity: list[Activity]
    next_ride: RideView | None = None
    pending: list[BookingView] = field(default_factory=list)
    upcoming: list[BookingView] = field(default_factory=list)
    needs_completion: list[RideView] = field(default_factory=list)


class DashboardBuilder(ABC):
    def __init__(self, service: DashboardService) -> None:
        self.service = service

    @abstractmethod
    def build(self, actor: User) -> Dashboard: ...


class DriverDashboardBuilder(DashboardBuilder):
    def build(self, actor: User) -> Dashboard:
        s = self.service
        upcoming = s.rides.mine(actor, RideScope.UPCOMING)
        history = s.rides.mine(actor, RideScope.HISTORY)
        report = s.expenses.report(actor)
        pending = [
            view for view in s.bookings.mine(actor, BookingStatus.PENDING) if not view.departed
        ]
        return Dashboard(
            role=actor.role,
            counts={
                "total_rides": len(upcoming) + len(history),
                "upcoming_rides": len(upcoming),
                "completed_rides": sum(v.ride.status is RideStatus.COMPLETED for v in history),
                "available_seats": sum(v.ride.available_seats for v in upcoming),
                "pending_requests": len(pending),
                "confirmed_passengers": sum(v.ride.booked_seats for v in upcoming),
                "vehicles": len(s.repos.vehicles.for_owner(actor.id)),
            },
            money={
                "fuel_total": sum((line.expense.total for line in report.lines), Decimal("0.00")),
                "recovered": report.recovered_total,
                "own_share_upcoming": report.upcoming_total,
                "own_share_completed": report.completed_total,
            },
            recent_activity=s.activity.recent(actor, 6),
            next_ride=upcoming[0] if upcoming else None,
            pending=pending,
            needs_completion=[v for v in history if v.ride.status is RideStatus.SCHEDULED],
        )


class PassengerDashboardBuilder(DashboardBuilder):
    def build(self, actor: User) -> Dashboard:
        s = self.service
        views = s.bookings.mine(actor)
        report = s.expenses.report(actor)
        upcoming = sorted(
            (v for v in views if v.booking.status is BookingStatus.ACCEPTED and not v.departed),
            key=lambda v: v.ride.departure_at,
        )
        pending = [v for v in views if v.booking.status is BookingStatus.PENDING and not v.departed]
        directory = Directory(s.repos, s.expenses.calculator)
        next_ride = s.rides.build_view(directory, actor, upcoming[0].ride) if upcoming else None
        return Dashboard(
            role=actor.role,
            counts={
                "available_rides": len(s.search.open_rides(SearchCriteria(), directory)),
                "total_bookings": len(views),
                "pending_requests": len(pending),
                "accepted_bookings": sum(v.booking.status is BookingStatus.ACCEPTED for v in views),
                "upcoming_journeys": len(upcoming),
                "completed_journeys": sum(
                    v.booking.status is BookingStatus.COMPLETED for v in views
                ),
            },
            money={
                "upcoming_expense": report.upcoming_total,
                "completed_expense": report.completed_total,
            },
            recent_activity=s.activity.recent(actor, 6),
            next_ride=next_ride,
            pending=pending,
            upcoming=upcoming,
        )


class DashboardService(Service):
    def __init__(
        self,
        repos: Repositories,
        rides: RideService,
        bookings: BookingService,
        expenses: ExpenseService,
        search: SearchService,
        activity: ActivityService,
        clock: Clock = system_clock,
    ) -> None:
        super().__init__(repos, clock)
        self.rides, self.bookings, self.expenses = rides, bookings, expenses
        self.search, self.activity = search, activity
        self._builders: dict[Role, DashboardBuilder] = {
            Role.DRIVER: DriverDashboardBuilder(self),
            Role.PASSENGER: PassengerDashboardBuilder(self),
        }

    def for_user(self, actor: User) -> Dashboard:
        with self.repos.storage.transaction():
            return self._builders[actor.role].build(actor)
