"""The same JSON documents kept in PostgreSQL, for hosts that keep no files.

Each collection is one row. A transaction-scoped advisory lock plays the part of the
lock file, so only one server instance changes records at a time. That suits a class
project; a busy system would use a table per entity.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from saferide.exceptions import StorageError
from saferide.repositories.storage import Record, Storage

if TYPE_CHECKING:
    from psycopg import Connection


class PostgresStorage(Storage):
    TABLE: ClassVar[str] = "saferide_collections"
    LOCK_KEY: ClassVar[int] = 0x5AFE21DE

    def __init__(self, url: str) -> None:
        super().__init__()
        self._url = url
        self._connection: Connection[tuple[str, str]] | None = None
        self._rows: dict[str, str] | None = None

    def is_writable(self) -> bool:
        try:
            self.verify_writable()
        except StorageError:
            return False
        return True

    def verify_writable(self) -> None:
        with self.transaction():
            pass

    def _open(self) -> None:
        import psycopg  # only needed when a database is configured

        # An idle connection may have been closed by the server, so try a second time.
        for attempt in (1, 2):
            try:
                if self._connection is None or self._connection.closed:
                    # No prepared statements: connection poolers do not keep them.
                    self._connection = psycopg.connect(
                        self._url, autocommit=True, connect_timeout=10, prepare_threshold=None
                    )
                    self._create_table(self._connection)
                self._connection.execute("BEGIN")
                self._lock(self._connection)
                return
            except psycopg.errors.LockNotAvailable as error:
                self._discard()
                raise StorageError("The data store is busy. Please try again.") from error
            except psycopg.OperationalError as error:
                self._discard()
                if attempt == 2:
                    raise StorageError(f"Cannot reach the database: {error}") from error
            except psycopg.Error as error:
                self._discard()
                raise StorageError(f"The database refused the request: {error}") from error

    def _lock(self, connection: Connection[tuple[str, str]]) -> None:
        timeout = int(self.LOCK_TIMEOUT_SECONDS * 1000)
        connection.execute("SELECT set_config('lock_timeout', %s, true)", (str(timeout),))
        connection.execute("SELECT pg_advisory_xact_lock(%s)", (self.LOCK_KEY,))

    def _create_table(self, connection: Connection[tuple[str, str]]) -> None:
        # Under the lock, because two instances creating a table together can fail.
        with connection.transaction():
            self._lock(connection)
            connection.execute(
                "CREATE TABLE IF NOT EXISTS saferide_collections "
                "(name text PRIMARY KEY, document text NOT NULL)"
            )

    def _close(self, succeeded: bool) -> None:
        import psycopg

        self._rows = None
        if self._connection is None:
            return
        try:
            self._connection.execute("COMMIT" if succeeded else "ROLLBACK")
        except psycopg.Error as error:
            self._discard()
            if succeeded:
                raise StorageError(f"Could not save to the database: {error}") from error

    def _load(self, collection: str) -> list[Record]:
        import psycopg

        assert self._connection is not None
        if self._rows is None:
            # One round trip fetches every collection; a request usually needs several.
            try:
                cursor = self._connection.execute("SELECT name, document FROM saferide_collections")
                self._rows = dict(cursor.fetchall())
            except psycopg.Error as error:
                raise StorageError(f"Could not read the database: {error}") from error
        return self._parse(collection, self._rows.get(collection, ""))

    def _commit(self, documents: dict[str, str]) -> None:
        import psycopg

        assert self._connection is not None
        try:
            with self._connection.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO saferide_collections (name, document) VALUES (%s, %s) "
                    "ON CONFLICT (name) DO UPDATE SET document = EXCLUDED.document",
                    list(documents.items()),
                )
        except psycopg.Error as error:
            raise StorageError(f"Could not save to the database: {error}") from error

    def _discard(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
