"""Abstract repository: the only persistence interface the services depend on."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from saferide.domain.base import Entity


class Repository[T: Entity](ABC):
    """CRUD operations over one kind of entity."""

    @abstractmethod
    def add(self, entity: T) -> T: ...

    @abstractmethod
    def get(self, entity_id: str) -> T:
        """Return the entity or raise ``NotFoundError``."""

    @abstractmethod
    def list_all(self) -> list[T]: ...

    @abstractmethod
    def update(self, entity: T) -> T: ...

    @abstractmethod
    def remove(self, entity_id: str) -> None: ...

    def find(self, predicate: Callable[[T], bool]) -> list[T]:
        """Concrete behaviour shared by every implementation."""
        return [entity for entity in self.list_all() if predicate(entity)]
