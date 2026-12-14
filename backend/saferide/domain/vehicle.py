"""Vehicle entity."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, ClassVar, Self

from saferide.domain.base import Entity
from saferide.domain.enums import VehicleType
from saferide.exceptions import ValidationError


class Vehicle(Entity):
    """A driver's vehicle. ``seating_capacity`` includes the driver's seat."""

    ID_PREFIX = "VEH"
    MIN_CAPACITY: ClassVar[int] = 2
    #: Largest sensible seating capacity for each vehicle type.
    MAX_CAPACITY: ClassVar[dict[VehicleType, int]] = {
        VehicleType.HATCHBACK: 5,
        VehicleType.SEDAN: 5,
        VehicleType.SUV: 8,
        VehicleType.VAN: 15,
    }

    def __init__(
        self,
        *,
        owner_id: str,
        make: str,
        model: str,
        registration_number: str,
        color: str,
        vehicle_type: VehicleType,
        seating_capacity: int,
        active: bool = True,
        entity_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(entity_id, created_at)
        self._owner_id = owner_id
        self._active = active
        self.update(
            make=make,
            model=model,
            registration_number=registration_number,
            color=color,
            vehicle_type=vehicle_type,
            seating_capacity=seating_capacity,
        )

    def update(
        self,
        *,
        make: str,
        model: str,
        registration_number: str,
        color: str,
        vehicle_type: VehicleType,
        seating_capacity: int,
    ) -> None:
        """Validate every field before assigning any, so a failure changes nothing."""
        new_make = self.require_text(make, "make", maximum=30)
        new_model = self.require_text(model, "model", maximum=30)
        new_color = self.require_text(color, "color", maximum=20)
        registration = self.normalize_registration(registration_number)
        kind = VehicleType(vehicle_type)
        limit = self.MAX_CAPACITY[kind]
        if not self.MIN_CAPACITY <= seating_capacity <= limit:
            raise ValidationError(
                f"A {kind.value} must seat between {self.MIN_CAPACITY} and {limit} people.",
                field="seating_capacity",
            )
        self._make, self._model, self._color = new_make, new_model, new_color
        self._registration_number = registration
        self._vehicle_type = kind
        self._seating_capacity = seating_capacity

    @staticmethod
    def normalize_registration(value: str) -> str:
        """``lea 1234`` and ``LEA-1234`` are the same plate."""
        compact = re.sub(r"[^A-Za-z0-9]", "", value).upper()
        match = re.fullmatch(r"([A-Z]{2,4})(\d{1,4})([A-Z]?)", compact)
        if not match:
            raise ValidationError(
                "Enter a registration number such as LEA-1234.", field="registration_number"
            )
        letters, digits, suffix = match.groups()
        return f"{letters}-{digits}{suffix}"

    @property
    def owner_id(self) -> str:
        return self._owner_id

    @property
    def make(self) -> str:
        return self._make

    @property
    def model(self) -> str:
        return self._model

    @property
    def color(self) -> str:
        return self._color

    @property
    def registration_number(self) -> str:
        return self._registration_number

    @property
    def vehicle_type(self) -> VehicleType:
        return self._vehicle_type

    @property
    def seating_capacity(self) -> int:
        return self._seating_capacity

    @property
    def active(self) -> bool:
        return self._active

    @property
    def display_name(self) -> str:
        return f"{self.color} {self.make} {self.model}"

    def is_owned_by(self, user_id: str) -> bool:
        return self._owner_id == user_id

    def retire(self) -> None:
        """Take the vehicle out of use while keeping ride history intact."""
        self._active = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "owner_id": self.owner_id,
            "make": self.make,
            "model": self.model,
            "registration_number": self.registration_number,
            "color": self.color,
            "vehicle_type": self.vehicle_type.value,
            "seating_capacity": self.seating_capacity,
            "active": self.active,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(
            owner_id=data["owner_id"],
            make=data["make"],
            model=data["model"],
            registration_number=data["registration_number"],
            color=data["color"],
            vehicle_type=VehicleType(data["vehicle_type"]),
            seating_capacity=int(data["seating_capacity"]),
            active=bool(data["active"]),
            entity_id=data["id"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )
