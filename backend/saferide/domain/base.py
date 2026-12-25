"""Abstract base class for every persisted domain object."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, ClassVar, Self

from saferide.exceptions import ValidationError


class Entity(ABC):
    """An object with identity.

    Subclasses say how they convert to and from plain dictionaries, which is all
    the storage layer needs to know about them.
    """

    #: Class variable: prefix for generated identifiers, overridden per subclass.
    ID_PREFIX: ClassVar[str] = "ENT"

    def __init__(self, entity_id: str | None = None, created_at: datetime | None = None) -> None:
        self._id = entity_id or self.generate_id()
        self._created_at = created_at or datetime.now().replace(microsecond=0)

    @classmethod
    def generate_id(cls) -> str:
        return f"{cls.ID_PREFIX}-{uuid.uuid4().hex[:12].upper()}"

    @property
    def id(self) -> str:
        return self._id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @staticmethod
    def require_text(value: str, field: str, *, minimum: int = 1, maximum: int = 100) -> str:
        """Trim ``value``, collapse repeated spaces and enforce a length range."""
        cleaned = " ".join(str(value).split())
        label = field.replace("_", " ").capitalize()
        if len(cleaned) < minimum:
            raise ValidationError(f"{label} must be at least {minimum} characters.", field=field)
        if len(cleaned) > maximum:
            raise ValidationError(f"{label} must be at most {maximum} characters.", field=field)
        return cleaned

    @abstractmethod
    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""

    @classmethod
    @abstractmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Rebuild an instance from :meth:`to_dict` output."""

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Entity) and other.id == self.id

    def __hash__(self) -> int:
        return hash(self.id)

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.id}>"
