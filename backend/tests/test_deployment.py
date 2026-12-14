"""What a production host such as Render relies on."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from saferide import config, main
from saferide.api import create_app
from saferide.config import Settings
from saferide.exceptions import ConfigurationError, StorageError
from saferide.seed import seed

VARIABLES = (
    "RENDER",
    "SAFERIDE_ENV",
    "SAFERIDE_DATA_DIR",
    "SAFERIDE_CORS_ORIGINS",
    "SAFERIDE_COOKIE_SECURE",
    "SAFERIDE_TIMEZONE",
    "SAFERIDE_TEMPORARY_STORAGE",
    "SAFERIDE_SEED_PASSWORD",
)
DRIVER = {
    "role": "driver",
    "full_name": "Deploy Driver",
    "email": "deploy.driver@uol.edu.pk",
    "student_id": "BSCS-9001",
    "phone": "03001234567",
    "password": "Passw0rdOk",
}
LOGIN = {"email": DRIVER["email"], "password": DRIVER["password"]}


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def production(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Environment variables as render.yaml sets them, with a folder as the disk."""
    disk = tmp_path / "disk"
    disk.mkdir()
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("SAFERIDE_ENV", "production")
    monkeypatch.setenv("SAFERIDE_DATA_DIR", str(disk))
    return disk


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    folder = tmp_path / "dist"
    folder.mkdir()
    (folder / "index.html").write_text("<title>SafeRide</title>", encoding="utf-8")
    return folder


def client_for(dist: Path) -> TestClient:
    return TestClient(create_app(frontend_dist=dist), base_url="https://testserver")


def test_development_needs_no_settings() -> None:
    settings = Settings.from_environment()
    assert settings.data_dir == config.DEFAULT_DATA_DIR
    assert not settings.production
    assert not settings.cookie_secure
    assert "http://localhost:5173" in settings.cors_origins


def test_production_defaults(production: Path) -> None:
    settings = Settings.from_environment()
    assert settings.data_dir == production.resolve()
    assert settings.production
    assert settings.cookie_secure
    assert settings.cors_origins == ()
    assert str(config.local_timezone()) == "Asia/Karachi"


@pytest.mark.parametrize("value", [None, "missing", str(config.DEFAULT_DATA_DIR)])
def test_render_refuses_temporary_storage(
    monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    monkeypatch.setenv("RENDER", "true")
    if value:
        monkeypatch.setenv("SAFERIDE_DATA_DIR", value)
    with pytest.raises(ConfigurationError):
        Settings.from_environment()


def test_unknown_time_zone_stops_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SAFERIDE_TIMEZONE", "Lahore/Nowhere")
    with pytest.raises(ConfigurationError, match="time zone"):
        Settings.from_environment()


def test_an_unbuilt_web_app_stops_startup(production: Path, tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="not been built"):
        create_app(frontend_dist=tmp_path / "no-build")


def test_records_and_sessions_survive_a_restart(production: Path, dist: Path) -> None:
    first = client_for(dist)
    assert first.post("/api/auth/register", json=DRIVER).status_code == 201
    token = first.post("/api/auth/token", json=LOGIN).json()["access_token"]
    assert (production / "users.json").is_file()

    restarted = client_for(dist)
    headers = {"Authorization": f"Bearer {token}"}
    assert restarted.get("/api/dashboard", headers=headers).status_code == 200
    assert not list(production.glob("*.tmp"))


def test_production_cookie_and_headers(production: Path, dist: Path) -> None:
    client = client_for(dist)
    response = client.post("/api/auth/register", json=DRIVER)
    cookie = response.headers["set-cookie"].lower()
    assert "secure" in cookie
    assert "httponly" in cookie
    assert "samesite=strict" in cookie

    page = client.get("/driver/rides")
    assert "SafeRide" in page.text
    assert "default-src 'self'" in page.headers["Content-Security-Policy"]
    assert "Strict-Transport-Security" in page.headers
    assert "Content-Security-Policy" not in client.get("/api/health").headers


def test_health_reports_an_unusable_disk(production: Path, dist: Path) -> None:
    client = client_for(dist)
    assert client.get("/api/health").json() == {"status": "ok"}
    for path in production.iterdir():
        path.unlink()
    production.rmdir()
    response = client.get("/api/health")
    assert response.status_code == 503
    assert str(production) not in response.text


def test_unexpected_errors_reveal_nothing(
    production: Path, dist: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = create_app(frontend_dist=dist)

    def explode(token: str | None) -> None:
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(app.state.container.auth, "authenticate", explode)
    response = TestClient(app, raise_server_exceptions=False).get("/api/dashboard")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "server_error"
    assert "secret" not in response.text


def test_public_server_refuses_the_published_demo_password(production: Path) -> None:
    with pytest.raises(ConfigurationError, match="SAFERIDE_SEED_PASSWORD"):
        seed()
    assert not (production / "users.json").exists()
    assert seed(password="PrivatePass2026")


def test_storage_errors_hide_paths(production: Path, dist: Path) -> None:
    client = client_for(dist)
    (production / "users.json").write_text("{broken", encoding="utf-8")
    response = client.post("/api/auth/token", json=LOGIN)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == StorageError.code
    assert str(production) not in response.text


@pytest.mark.parametrize(("environment", "host"), [("production", "0.0.0.0"), ("", "127.0.0.1")])
def test_server_binds_where_the_host_expects(
    monkeypatch: pytest.MonkeyPatch, environment: str, host: str
) -> None:
    started: dict[str, object] = {}
    monkeypatch.setenv("SAFERIDE_ENV", environment)
    monkeypatch.setenv("PORT", "10000")
    monkeypatch.setattr(main.uvicorn, "run", lambda _, **options: started.update(options))
    main.main([])
    assert (started["host"], started["port"], started["workers"]) == (host, 10000, 1)


def test_free_plan_recreates_demo_data_after_data_is_lost(
    production: Path, dist: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SAFERIDE_TEMPORARY_STORAGE", "true")
    monkeypatch.setenv("SAFERIDE_DATA_DIR", str(production / "not-created-yet"))
    monkeypatch.setenv("SAFERIDE_SEED_PASSWORD", "PrivatePass2026")
    login = {"email": "ali.raza@uol.edu.pk", "password": "PrivatePass2026"}

    client = client_for(dist)
    assert client.post("/api/auth/token", json=login).status_code == 200
    users = production / "not-created-yet" / "users.json"
    before = users.read_text(encoding="utf-8")
    client_for(dist)  # a restart that kept the files changes nothing
    assert users.read_text(encoding="utf-8") == before

    for path in users.parent.iterdir():
        path.unlink()
    assert client_for(dist).post("/api/auth/token", json=login).status_code == 200


def test_durable_storage_is_never_seeded_automatically(
    production: Path, dist: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SAFERIDE_SEED_PASSWORD", "PrivatePass2026")
    client_for(dist)
    assert not (production / "users.json").exists()
