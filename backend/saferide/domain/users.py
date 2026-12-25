"""User hierarchy: an abstract ``User`` with ``Driver`` and ``Passenger`` specialisations."""

from __future__ import annotations

import re
from abc import abstractmethod
from datetime import datetime
from typing import Any, ClassVar, Self, cast

from saferide.domain.base import Entity
from saferide.domain.enums import Role
from saferide.exceptions import ValidationError


class User(Entity):
    """A registered student. Abstract: only a ``Driver`` or ``Passenger`` can exist."""

    ID_PREFIX = "USR"
    #: Class-level configuration: accepted university e-mail domain endings.
    UNIVERSITY_DOMAIN_PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"(\.edu(\.[a-z]{2})?|\.ac\.[a-z]{2})$"
    )
    #: Filled automatically as subclasses are defined (used by :meth:`from_dict`).
    _registry: ClassVar[dict[Role, type[User]]] = {}
    ROLE: ClassVar[Role]

    def __init__(
        self,
        *,
        full_name: str,
        email: str,
        student_id: str,
        phone: str,
        password_hash: str,
        entity_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(entity_id, created_at)
        self._full_name = self.require_text(full_name, "full_name", minimum=3, maximum=60)
        self._email = self.validate_email(email)
        self._student_id = self.validate_student_id(student_id)
        self._phone = self.validate_phone(phone)
        self._password_hash = password_hash

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if "ROLE" in cls.__dict__:
            User._registry[cls.ROLE] = cls

    # -- static validators ---------------------------------------------------------
    @staticmethod
    def normalize_email(email: str) -> str:
        return email.strip().lower()

    @staticmethod
    def validate_email(email: str) -> str:
        cleaned = User.normalize_email(email)
        if not re.fullmatch(r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+", cleaned):
            raise ValidationError("Enter a valid email address.", field="email")
        if not User.UNIVERSITY_DOMAIN_PATTERN.search(cleaned):
            raise ValidationError(
                "Use your university email, for example name@uol.edu.pk.", field="email"
            )
        return cleaned

    @staticmethod
    def validate_student_id(student_id: str) -> str:
        cleaned = student_id.strip().upper()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{3,19}", cleaned):
            raise ValidationError(
                "Student ID must be 4-20 letters, digits or hyphens.", field="student_id"
            )
        return cleaned

    @staticmethod
    def validate_phone(phone: str) -> str:
        cleaned = re.sub(r"[\s-]", "", phone)
        if not re.fullmatch(r"(\+92|0)3\d{9}", cleaned):
            raise ValidationError(
                "Enter a Pakistani mobile number such as 0300 1234567.", field="phone"
            )
        return cleaned

    # -- encapsulated state --------------------------------------------------------
    @property
    def full_name(self) -> str:
        return self._full_name

    @property
    def email(self) -> str:
        return self._email

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def phone(self) -> str:
        return self._phone

    @property
    def password_hash(self) -> str:
        return self._password_hash

    def update_profile(self, *, full_name: str | None = None, phone: str | None = None) -> None:
        name = (
            self._full_name
            if full_name is None
            else self.require_text(full_name, "full_name", minimum=3, maximum=60)
        )
        number = self._phone if phone is None else self.validate_phone(phone)
        self._full_name, self._phone = name, number

    def change_password_hash(self, password_hash: str) -> None:
        self._password_hash = password_hash

    # -- polymorphic behaviour -----------------------------------------------------
    @property
    @abstractmethod
    def role(self) -> Role:
        """The role this user plays."""

    @abstractmethod
    def capabilities(self) -> frozenset[str]:
        """What this role is allowed to do. Services authorise against this."""

    @abstractmethod
    def describe(self) -> str:
        """One-line, role-specific introduction."""

    def can(self, capability: str) -> bool:
        return capability in self.capabilities()

    # -- serialisation -------------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role.value,
            "full_name": self.full_name,
            "email": self.email,
            "student_id": self.student_id,
            "phone": self.phone,
            "password_hash": self.password_hash,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def class_for(cls, role: Role) -> type[User]:
        return cls._registry[role]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Factory: build the subclass that matches the stored role."""
        target = User.class_for(Role(data["role"]))
        user = target(
            full_name=data["full_name"],
            email=data["email"],
            student_id=data["student_id"],
            phone=data["phone"],
            password_hash=data["password_hash"],
            entity_id=data["id"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )
        return cast(Self, user)


class Driver(User):
    """A student who owns a vehicle and publishes rides."""

    ROLE = Role.DRIVER

    @property
    def role(self) -> Role:
        return Role.DRIVER

    def capabilities(self) -> frozenset[str]:
        return frozenset({"manage_vehicles", "publish_rides", "manage_rides", "review_bookings"})

    def describe(self) -> str:
        return f"{self.full_name} is a driver who shares spare seats."


class Passenger(User):
    """A student who needs transportation."""

    ROLE = Role.PASSENGER

    @property
    def role(self) -> Role:
        return Role.PASSENGER

    def capabilities(self) -> frozenset[str]:
        return frozenset({"search_rides", "request_seats", "manage_bookings"})

    def describe(self) -> str:
        return f"{self.full_name} is a passenger looking for a ride."
