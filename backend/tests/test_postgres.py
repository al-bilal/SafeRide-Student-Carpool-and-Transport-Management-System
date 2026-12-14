"""Database storage, run against a real PostgreSQL server.

Uses ``TEST_DATABASE_URL`` when set, otherwise an embedded server from ``pgserver``.
"""

from __future__ import annotations

import json
import os
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from saferide.api import create_app
from saferide.config import PROJECT_DIR, Settings
from saferide.exceptions import ConfigurationError, StorageError
from saferide.repositories import PostgresStorage

psycopg = pytest.importorskip("psycopg")
PASSWORD = "PrivatePass2026"
LOGIN = {"email": "sara.khan@uol.edu.pk", "password": PASSWORD}


@pytest.fixture(scope="module")
def server_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    if url := os.getenv("TEST_DATABASE_URL"):
        yield url
        return
    pgserver = pytest.importorskip("pgserver")
    server = pgserver.get_server(tmp_path_factory.mktemp("postgres"))
    yield server.get_uri()
    server.cleanup()


@pytest.fixture
def url(server_url: str) -> str:
    with psycopg.connect(server_url, autocommit=True) as connection:
        connection.execute("DROP TABLE IF EXISTS saferide_collections")
    return server_url


@pytest.fixture
def vercel(monkeypatch: pytest.MonkeyPatch, url: str) -> str:
    for name in ("RENDER", "SAFERIDE_ENV", "SAFERIDE_DATA_DIR", "SAFERIDE_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("SAFERIDE_SEED_PASSWORD", PASSWORD)
    return url


def client() -> TestClient:
    return TestClient(create_app(frontend_dist=None), base_url="https://testserver")


def test_records_persist_and_failed_transactions_change_nothing(url: str) -> None:
    storage = PostgresStorage(url)
    assert storage.read("users") == []
    storage.write("users", [{"id": "a"}])

    def failing_update() -> None:
        with storage.transaction():
            storage.write("users", [{"id": "b"}])
            storage.write("rides", [{"id": "c"}])
            raise RuntimeError("stop")

    with pytest.raises(RuntimeError):
        failing_update()
    other = PostgresStorage(url)
    assert other.read("users") == [{"id": "a"}]
    assert other.read("rides") == []


def test_separate_instances_do_not_lose_updates(url: str) -> None:
    def add(times: int) -> None:
        storage = PostgresStorage(url)
        for _ in range(times):
            with storage.transaction():
                rows = storage.read("counter")
                storage.write("counter", [*rows, {"id": str(len(rows))}])

    threads = [threading.Thread(target=add, args=(10,)) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(PostgresStorage(url).read("counter")) == 40


def test_reconnects_after_the_server_drops_the_connection(url: str) -> None:
    storage = PostgresStorage(url)
    storage.write("users", [{"id": "a"}])
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE pid <> pg_backend_pid() AND datname = current_database()"
        )
    assert storage.read("users") == [{"id": "a"}]


def test_unreachable_database_is_reported_without_the_password() -> None:
    storage = PostgresStorage("postgresql://user:hunter2@127.0.0.1:1/none")
    assert not storage.is_writable()
    with pytest.raises(StorageError) as caught:
        storage.read("users")
    assert "hunter2" not in caught.value.message


def test_vercel_uses_the_database_and_seeds_it_once(vercel: str) -> None:
    first = client()
    assert first.get("/api/health").json() == {"status": "ok"}
    token = first.post("/api/auth/token", json=LOGIN).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    before = PostgresStorage(vercel).read("users")

    restarted = client()
    assert restarted.get("/api/dashboard", headers=headers).status_code == 200
    assert PostgresStorage(vercel).read("users") == before


def test_vercel_without_a_database_stops_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("DATABASE_URL", "POSTGRES_URL", "SAFERIDE_DATABASE_URL", "RENDER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERCEL", "1")
    with pytest.raises(ConfigurationError, match="Neon"):
        Settings.from_environment()


def test_development_ignores_another_projects_database(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("VERCEL", "RENDER", "SAFERIDE_ENV", "SAFERIDE_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://someone-else/db")
    assert Settings.from_environment().database_url is None


def test_vercel_files_match_the_application() -> None:
    config = json.loads((PROJECT_DIR / "vercel.json").read_text(encoding="utf-8"))
    declared = {h["key"]: h["value"] for h in config["headers"][0]["headers"]}
    from saferide.api.application import CONTENT_SECURITY_POLICY

    assert declared["Content-Security-Policy"] == CONTENT_SECURITY_POLICY
    pins = lambda path: set(Path(path).read_text(encoding="utf-8").split())  # noqa: E731
    wanted = pins(PROJECT_DIR / "requirements.txt")
    assert {p for p in wanted if "==" in p} <= pins(PROJECT_DIR / "backend/constraints.txt")
