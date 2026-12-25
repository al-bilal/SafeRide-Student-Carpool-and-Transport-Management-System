"""JSON file storage with multi-file transactions.

* A re-entrant thread lock plus a lock file serialise access, so the web server and
  the CLI can safely use the same data directory at the same time.
* Writes inside ``transaction()`` are staged in memory and committed together. If the
  block raises, nothing is written.
* Each file is replaced atomically. A journal written first lets an interrupted
  multi-file commit be finished on the next start, so related records never diverge.
* A damaged file raises ``StorageError`` and is left untouched for inspection.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, ClassVar

from filelock import FileLock, Timeout

from saferide.exceptions import StorageError

Record = dict[str, Any]


class Storage(ABC):
    """Named collections of records, changed only inside all-or-nothing transactions.

    This class owns the rules every store shares (nesting, staged writes, the document
    format). Subclasses say where documents live and how access is locked.
    """

    SCHEMA_VERSION: ClassVar[int] = 1
    LOCK_TIMEOUT_SECONDS: ClassVar[float] = 10.0

    def __init__(self) -> None:
        self._thread_lock = threading.RLock()
        self._depth = 0
        self._cache: dict[str, list[Record]] = {}
        self._dirty: set[str] = set()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Run a block with exclusive access; commit its writes only if it succeeds."""
        with self._thread_lock:
            if self._depth == 0:
                self._open()
            self._depth += 1
            succeeded = False
            try:
                yield
                if self._depth == 1 and self._dirty:
                    names = sorted(self._dirty)
                    self._commit({name: self._document(self._cache[name]) for name in names})
                succeeded = True
            finally:
                self._depth -= 1
                if self._depth == 0:
                    self._cache.clear()
                    self._dirty.clear()
                    self._close(succeeded)

    def read(self, collection: str) -> list[Record]:
        with self.transaction():
            if collection not in self._cache:
                self._cache[collection] = self._load(collection)
            return [dict(record) for record in self._cache[collection]]

    def write(self, collection: str, records: list[Record]) -> None:
        with self.transaction():
            self._cache[collection] = [dict(record) for record in records]
            self._dirty.add(collection)

    # -- what each kind of store provides ---------------------------------------------
    @abstractmethod
    def is_writable(self) -> bool:
        """Whether records could be saved now, for health checks."""

    @abstractmethod
    def verify_writable(self) -> None:
        """Raise ``StorageError`` at start-up if records could not be saved."""

    @abstractmethod
    def _open(self) -> None:
        """Gain exclusive access."""

    @abstractmethod
    def _close(self, succeeded: bool) -> None:
        """Release access, discarding anything uncommitted if the block failed."""

    @abstractmethod
    def _load(self, collection: str) -> list[Record]:
        """Return the saved records of one collection."""

    @abstractmethod
    def _commit(self, documents: dict[str, str]) -> None:
        """Save every document, all or none."""

    # -- document format --------------------------------------------------------------
    def _document(self, records: list[Record]) -> str:
        return json.dumps(
            {"schema_version": self.SCHEMA_VERSION, "records": records},
            indent=2,
            ensure_ascii=False,
        )

    def _parse(self, name: str, text: str) -> list[Record]:
        if not text.strip():
            return []
        try:
            document = json.loads(text)
        except json.JSONDecodeError as error:
            raise self._damaged(name, error) from error
        if (
            not isinstance(document, dict)
            or not isinstance(document.get("records"), list)
            or not all(isinstance(item, dict) for item in document["records"])
        ):
            raise StorageError(f"{name} does not have the expected structure.")
        if document.get("schema_version") != self.SCHEMA_VERSION:
            raise StorageError(
                f"{name} uses schema version {document.get('schema_version')!r}; "
                f"this program supports version {self.SCHEMA_VERSION}."
            )
        records: list[Record] = document["records"]
        return records

    @staticmethod
    def _damaged(name: str, error: Exception) -> StorageError:
        return StorageError(
            f"{name} is damaged and was left unchanged. Restore it from a backup "
            f"or move it away. Details: {error}"
        )


class JSONStorage(Storage):
    """One JSON file per collection in a local directory."""

    JOURNAL_NAME: ClassVar[str] = ".journal.json"

    def __init__(self, data_dir: Path | str) -> None:
        super().__init__()
        self.data_dir = Path(data_dir)
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(f"Cannot create data directory {self.data_dir}: {error}") from error
        self._file_lock = FileLock(str(self.data_dir / ".lock"), thread_local=False)

    def is_writable(self) -> bool:
        """Whether records could be saved now. Cheap enough for frequent health checks."""
        return self.data_dir.is_dir() and os.access(self.data_dir, os.W_OK | os.X_OK)

    def verify_writable(self) -> None:
        """Create and delete a real file, so a bad disk stops start-up, not a user."""
        probe = self.data_dir / ".write-check"
        self._replace(probe, "ok")
        probe.unlink()

    def path_for(self, collection: str) -> Path:
        return self.data_dir / f"{collection}.json"

    # -- internals -------------------------------------------------------------------
    def _open(self) -> None:
        try:
            self._file_lock.acquire(timeout=self.LOCK_TIMEOUT_SECONDS)
        except Timeout as error:
            raise StorageError("The data store is busy. Please try again.") from error
        try:
            self._recover()
        except BaseException:
            self._file_lock.release()
            raise

    def _close(self, succeeded: bool) -> None:
        # Nothing was written before _commit, so there is nothing to roll back.
        self._file_lock.release()

    def _load(self, collection: str) -> list[Record]:
        path = self.path_for(collection)
        if not path.exists():
            self._replace(path, self._document([]))
            return []
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise self._damaged(path.name, error) from error
        return self._parse(path.name, text)

    def _commit(self, documents: dict[str, str]) -> None:
        journal = self.data_dir / self.JOURNAL_NAME
        if len(documents) > 1:
            self._replace(journal, json.dumps(documents))
        for name, text in documents.items():
            self._replace(self.path_for(name), text)
        journal.unlink(missing_ok=True)

    def _recover(self) -> None:
        """Finish a multi-file commit that was interrupted after its journal was saved."""
        journal = self.data_dir / self.JOURNAL_NAME
        if not journal.exists():
            return
        try:
            documents: dict[str, str] = json.loads(journal.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise StorageError(f"The recovery journal is unreadable: {error}") from error
        for name, text in documents.items():
            self._replace(self.path_for(name), text)
        journal.unlink()

    @staticmethod
    def _sync_directory(directory: Path) -> None:
        """Make the rename itself durable. Only POSIX systems can flush a directory."""
        if os.name != "posix":
            return
        descriptor = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    @staticmethod
    def _replace(path: Path, text: str) -> None:
        """Write to a temporary file, flush it to disk, then atomically swap it in."""
        temporary: str | None = None
        try:
            handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(text)
                stream.flush()
                os.fsync(stream.fileno())
            for attempt in range(5):
                try:
                    os.replace(temporary, path)
                    JSONStorage._sync_directory(path.parent)
                    return
                except PermissionError:
                    # Windows: a virus scanner or editor may hold the file briefly.
                    if attempt == 4:
                        raise
                    time.sleep(0.05 * (attempt + 1))
        except OSError as error:
            if temporary is not None:
                Path(temporary).unlink(missing_ok=True)
            raise StorageError(f"Could not save {path.name}: {error}") from error
