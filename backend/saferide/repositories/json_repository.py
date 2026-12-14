"""Generic JSON-backed implementation of :class:`Repository`."""

from __future__ import annotations

from typing import ClassVar

from saferide.domain.base import Entity
from saferide.exceptions import NotFoundError, SafeRideError, StorageError
from saferide.repositories.base import Repository
from saferide.repositories.storage import JSONStorage


class JsonRepository[T: Entity](Repository[T]):
    """Subclasses only name their collection and entity class."""

    collection: ClassVar[str]
    label: ClassVar[str]
    entity_class: type[T]

    def __init__(self, storage: JSONStorage) -> None:
        self._storage = storage

    def list_all(self) -> list[T]:
        entities: list[T] = []
        for index, record in enumerate(self._storage.read(self.collection)):
            try:
                entities.append(self.entity_class.from_dict(record))
            except (SafeRideError, KeyError, ValueError, TypeError, ArithmeticError) as error:
                raise StorageError(
                    f"Record {index + 1} in {self.collection}.json is invalid: {error}"
                ) from error
        return entities

    def get(self, entity_id: str) -> T:
        for entity in self.list_all():
            if entity.id == entity_id:
                return entity
        raise NotFoundError(f"{self.label} not found.")

    def add(self, entity: T) -> T:
        with self._storage.transaction():
            records = self._storage.read(self.collection)
            if any(record.get("id") == entity.id for record in records):
                raise StorageError(f"Duplicate identifier {entity.id}.")
            records.append(entity.to_dict())
            self._storage.write(self.collection, records)
        return entity

    def update(self, entity: T) -> T:
        with self._storage.transaction():
            records = self._storage.read(self.collection)
            for index, record in enumerate(records):
                if record.get("id") == entity.id:
                    records[index] = entity.to_dict()
                    self._storage.write(self.collection, records)
                    return entity
        raise NotFoundError(f"{self.label} not found.")

    def remove(self, entity_id: str) -> None:
        with self._storage.transaction():
            records = self._storage.read(self.collection)
            remaining = [record for record in records if record.get("id") != entity_id]
            if len(remaining) == len(records):
                raise NotFoundError(f"{self.label} not found.")
            self._storage.write(self.collection, remaining)
