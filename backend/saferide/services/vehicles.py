"""VehicleService."""

from __future__ import annotations

from typing import Any

from saferide.domain import ActivityKind, RideStatus, User, Vehicle, VehicleType
from saferide.exceptions import DuplicateError, NotFoundError, VehicleError
from saferide.services.activity import ActivityService
from saferide.services.base import Clock, Repositories, Service, system_clock


class VehicleService(Service):
    def __init__(
        self, repos: Repositories, activity: ActivityService, clock: Clock = system_clock
    ) -> None:
        super().__init__(repos, clock)
        self._activity = activity

    def list_mine(self, actor: User) -> list[Vehicle]:
        self.require(actor, "manage_vehicles")
        return self.repos.vehicles.for_owner(actor.id)

    def get_mine(self, actor: User, vehicle_id: str) -> Vehicle:
        self.require(actor, "manage_vehicles")
        vehicle = self.repos.vehicles.get(vehicle_id)
        self.require_owner(vehicle.owner_id, actor, "vehicles")
        if not vehicle.active:
            raise NotFoundError("Vehicle not found.")
        return vehicle

    def add(
        self,
        actor: User,
        *,
        make: str,
        model: str,
        registration_number: str,
        color: str,
        vehicle_type: VehicleType,
        seating_capacity: int,
    ) -> Vehicle:
        self.require(actor, "manage_vehicles")
        vehicle = Vehicle(
            owner_id=actor.id,
            make=make,
            model=model,
            registration_number=registration_number,
            color=color,
            vehicle_type=vehicle_type,
            seating_capacity=seating_capacity,
            created_at=self.now(),
        )
        with self.repos.storage.transaction():
            self._ensure_unique_registration(vehicle)
            self.repos.vehicles.add(vehicle)
            self._activity.record(
                actor.id,
                ActivityKind.VEHICLE,
                f"Registered {vehicle.display_name} ({vehicle.registration_number}).",
            )
        return vehicle

    def update(self, actor: User, vehicle_id: str, **changes: Any) -> Vehicle:
        with self.repos.storage.transaction():
            vehicle = self.get_mine(actor, vehicle_id)
            details = vehicle.to_dict()
            fields = (
                "make",
                "model",
                "registration_number",
                "color",
                "vehicle_type",
                "seating_capacity",
            )
            vehicle.update(
                **{
                    name: details[name] if changes.get(name) is None else changes[name]
                    for name in fields
                }
            )
            self._ensure_unique_registration(vehicle)
            for ride in self._scheduled_rides(vehicle.id):
                if ride.seats_offered > vehicle.seating_capacity - 1:
                    raise VehicleError(
                        "A scheduled ride offers more seats than that. Edit the ride first."
                    )
                ride.edit(
                    departure=ride.departure,
                    destination=ride.destination,
                    travel_date=ride.travel_date,
                    departure_time=ride.departure_time,
                    vehicle_id=vehicle.id,
                    vehicle_capacity=vehicle.seating_capacity,
                    seats_offered=ride.seats_offered,
                    fuel_expense=ride.fuel_expense,
                    notes=ride.notes,
                )
                self.repos.rides.update(ride)
            return self.repos.vehicles.update(vehicle)

    def remove(self, actor: User, vehicle_id: str) -> None:
        with self.repos.storage.transaction():
            vehicle = self.get_mine(actor, vehicle_id)
            if self._scheduled_rides(vehicle.id):
                raise VehicleError("Cancel or complete this vehicle's scheduled rides first.")
            vehicle.retire()
            self.repos.vehicles.update(vehicle)
            self._activity.record(
                actor.id, ActivityKind.VEHICLE, f"Removed {vehicle.display_name}."
            )

    def _scheduled_rides(self, vehicle_id: str) -> list[Any]:
        return self.repos.rides.find(
            lambda r: r.vehicle_id == vehicle_id and r.status is RideStatus.SCHEDULED
        )

    def _ensure_unique_registration(self, vehicle: Vehicle) -> None:
        clash = self.repos.vehicles.find(
            lambda other: (
                other.active
                and other.id != vehicle.id
                and other.registration_number == vehicle.registration_number
            )
        )
        if clash:
            raise DuplicateError(
                "A vehicle with this registration number is already registered.",
                field="registration_number",
            )
