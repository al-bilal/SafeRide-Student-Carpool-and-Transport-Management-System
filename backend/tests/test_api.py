"""REST API behaviour: the end-to-end flow, status codes, privacy and CSRF."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from saferide.api import create_app
from saferide.app import SafeRideApp
from saferide.config import Settings
from saferide.services.security import Pbkdf2PasswordHasher
from tests.conftest import PASSWORD

HEADERS = {"X-SafeRide-Client": "tests"}
TOMORROW = (date.today() + timedelta(days=1)).isoformat()


@pytest.fixture
def server(tmp_path: Path):
    settings = Settings(tmp_path, ("http://localhost:5173",), cookie_secure=False)
    container = SafeRideApp(tmp_path, hasher=Pbkdf2PasswordHasher(1_000))
    return create_app(settings, container, frontend_dist=None)


def client_for(server, role: str, number: int) -> TestClient:
    client = TestClient(server, headers=HEADERS)
    response = client.post(
        "/api/auth/register",
        json={
            "role": role,
            "full_name": f"Student {role}",
            "email": f"{role}{number}@uol.edu.pk",
            "student_id": f"UOL-{9000 + number}",
            "phone": "03001234567",
            "password": PASSWORD,
        },
    )
    assert response.status_code == 201, response.text
    assert "password" not in response.text
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    return client


def add_ride(driver: TestClient) -> dict:
    vehicle = driver.post(
        "/api/vehicles",
        json={
            "make": "Toyota",
            "model": "Corolla",
            "registration_number": "LEA-1",
            "color": "White",
            "vehicle_type": "sedan",
            "seating_capacity": 5,
        },
    ).json()
    response = driver.post(
        "/api/rides",
        json={
            "vehicle_id": vehicle["id"],
            "departure": "Johar Town",
            "destination": "University of Lahore",
            "travel_date": TOMORROW,
            "departure_time": "07:45",
            "seats_offered": 3,
            "fuel_expense": "1200",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_complete_booking_flow(server) -> None:
    driver = client_for(server, "driver", 1)
    ride = add_ride(driver)
    passenger = client_for(server, "passenger", 2)

    found = passenger.get("/api/rides/search", params={"departure": "johar"}).json()
    assert found["total"] == 1
    assert found["items"][0]["quotes"]["1"] == "600.00"
    assert found["items"][0]["driver"]["phone"] is None
    assert found["items"][0]["requests"] == []

    booking = passenger.post("/api/bookings", json={"ride_id": ride["id"], "seats": 1})
    assert booking.status_code == 201
    booking_id = booking.json()["id"]

    accepted = driver.post(f"/api/bookings/{booking_id}/accept")
    assert accepted.status_code == 200
    assert accepted.json()["ride"]["available_seats"] == 2
    assert driver.post(f"/api/bookings/{booking_id}/accept").status_code == 409

    mine = passenger.get("/api/bookings").json()
    assert (mine[0]["status"], mine[0]["expense_share"]) == ("accepted", "600.00")
    assert mine[0]["driver"]["phone"] == "03001234567"

    assert driver.get("/api/dashboard").json()["counts"]["confirmed_passengers"] == 1
    assert passenger.get("/api/dashboard").json()["next_ride"]["id"] == ride["id"]
    assert passenger.get("/api/expenses").json()["upcoming_total"] == "600.00"
    assert driver.get("/api/notifications").json()
    assert driver.post("/api/notifications/read").status_code == 204
    assert driver.get("/api/auth/me").json()["unread_notifications"] == 0

    edited = driver.patch(f"/api/rides/{ride['id']}", json={"fuel_expense": "900"})
    assert edited.json()["expense"]["seat_share"] == "450.00"
    cancelled = passenger.post(f"/api/bookings/{booking_id}/cancel")
    assert cancelled.json()["ride"]["available_seats"] == 3
    assert driver.post(f"/api/rides/{ride['id']}/cancel").json()["status"] == "cancelled"


def test_authentication_is_required(server) -> None:
    anonymous = TestClient(server, headers=HEADERS)
    for path in ("/api/dashboard", "/api/bookings", "/api/rides/search", "/api/auth/me"):
        assert anonymous.get(path).status_code == 401
    assert anonymous.get("/api/health").json() == {"status": "ok"}
    assert anonymous.get("/api/meta").status_code == 200


def test_roles_and_ownership_are_enforced(server) -> None:
    driver = client_for(server, "driver", 1)
    ride = add_ride(driver)
    passenger = client_for(server, "passenger", 2)
    other = client_for(server, "driver", 3)
    assert passenger.get("/api/vehicles").status_code == 403
    assert passenger.post(f"/api/rides/{ride['id']}/cancel").status_code == 403
    assert other.patch(f"/api/rides/{ride['id']}", json={"notes": "x"}).status_code == 403
    assert other.get(f"/api/rides/{ride['id']}").status_code == 403
    assert driver.get("/api/rides/search").status_code == 403


def test_errors_have_one_shape(server) -> None:
    driver = client_for(server, "driver", 1)
    missing = driver.get("/api/rides/RID-NOPE")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"
    invalid = driver.post("/api/vehicles", json={"make": "x"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["field"] == "model"
    extra = driver.patch("/api/users/me", json={"role": "passenger"})
    assert extra.status_code == 422
    duplicate = TestClient(server, headers=HEADERS).post(
        "/api/auth/register",
        json={
            "role": "driver",
            "full_name": "Copy Cat",
            "email": "driver1@uol.edu.pk",
            "student_id": "UOL-1",
            "phone": "03001234567",
            "password": PASSWORD,
        },
    )
    assert duplicate.status_code in (409, 422)


def test_logout_and_bearer_tokens(server) -> None:
    driver = client_for(server, "driver", 1)
    token = driver.post(
        "/api/auth/token", json={"email": "driver1@uol.edu.pk", "password": PASSWORD}
    ).json()["access_token"]
    assert driver.post("/api/auth/logout").status_code == 204
    assert driver.get("/api/auth/me").status_code == 401
    api_client = TestClient(server, headers={"Authorization": f"Bearer {token}"})
    assert api_client.get("/api/auth/me").status_code == 200
    login = driver.post(
        "/api/auth/login", json={"email": "driver1@uol.edu.pk", "password": PASSWORD}
    )
    assert login.status_code == 200


def test_cross_site_style_requests_are_refused(server) -> None:
    client_for(server, "driver", 1)
    forged = TestClient(server).post("/api/auth/logout", data={"a": "b"})
    assert forged.status_code == 403
    preflight = TestClient(server).options(
        "/api/auth/login",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in preflight.headers


def test_password_change_signs_out(server) -> None:
    driver = client_for(server, "driver", 1)
    response = driver.post(
        "/api/users/me/password",
        json={"current_password": PASSWORD, "new_password": "Another123"},
    )
    assert response.status_code == 204
    assert driver.get("/api/auth/me").status_code == 401


def test_built_frontend_is_served_without_escaping_the_folder(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<title>app</title>")
    (tmp_path / "secret.txt").write_text("top secret")
    settings = Settings(tmp_path / "data", (), cookie_secure=False)
    client = TestClient(create_app(settings, frontend_dist=dist))
    assert "app" in client.get("/driver/rides").text
    assert "top secret" not in client.get("/..%2Fsecret.txt").text
    assert client.get("/api/unknown").status_code == 404
