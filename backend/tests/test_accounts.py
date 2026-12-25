"""Registration, login, sessions, passwords and role permissions."""

from __future__ import annotations

from datetime import time

import pytest

from saferide.domain import Driver, Passenger, Role, User
from saferide.exceptions import (
    AuthenticationError,
    AuthorizationError,
    DuplicateError,
    ValidationError,
)
from saferide.services.security import Pbkdf2PasswordHasher
from tests.conftest import PASSWORD, World

DETAILS = {
    "role": Role.DRIVER,
    "full_name": "Ali Raza",
    "email": "Ali.Raza@UOL.edu.pk",
    "student_id": "uol-70123",
    "phone": "0300-123 4567",
    "password": PASSWORD,
}


def test_registration_creates_role_subclass_with_normalised_values(world: World) -> None:
    user = world.app.auth.register(**DETAILS)
    assert isinstance(user, Driver)
    assert user.email == "ali.raza@uol.edu.pk"
    assert user.student_id == "UOL-70123"
    assert user.phone == "03001234567"
    assert isinstance(world.app.repos.users.get(user.id), Driver)


def test_password_is_hashed_never_stored_in_plain_text(world: World) -> None:
    user = world.app.auth.register(**DETAILS)
    stored = (world.data_dir / "users.json").read_text(encoding="utf-8")
    assert PASSWORD not in stored
    assert user.password_hash.startswith("pbkdf2_sha256$")


def test_hashes_are_salted_and_verifiable() -> None:
    hasher = Pbkdf2PasswordHasher(1_000)
    first, second = hasher.hash(PASSWORD), hasher.hash(PASSWORD)
    assert first != second
    assert hasher.verify(PASSWORD, first)
    assert not hasher.verify("Password124", first)
    assert not hasher.verify(PASSWORD, "not-a-hash")


def test_default_work_factor_is_strong() -> None:
    assert Pbkdf2PasswordHasher.DEFAULT_ITERATIONS >= 600_000


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "ali@gmail.com"),
        ("email", "not-an-email"),
        ("student_id", "x"),
        ("phone", "12345"),
        ("full_name", "Al"),
        ("password", "short1"),
        ("password", "onlyletters"),
    ],
)
def test_invalid_registration_is_rejected(world: World, field: str, value: str) -> None:
    with pytest.raises(ValidationError) as error:
        world.app.auth.register(**{**DETAILS, field: value})
    assert error.value.field == field
    assert world.app.repos.users.list_all() == []


def test_email_and_student_id_are_unique(world: World) -> None:
    world.app.auth.register(**DETAILS)
    with pytest.raises(DuplicateError):
        world.app.auth.register(**{**DETAILS, "student_id": "UOL-99999"})
    with pytest.raises(DuplicateError):
        world.app.auth.register(**{**DETAILS, "email": "other@uol.edu.pk"})


def test_login_logout_and_session_expiry(world: World) -> None:
    world.app.auth.register(**DETAILS)
    user, token = world.app.auth.login("ali.raza@uol.edu.pk", PASSWORD)
    assert world.app.auth.authenticate(token) == user
    assert token not in (world.data_dir / "sessions.json").read_text(encoding="utf-8")

    world.app.auth.logout(token)
    with pytest.raises(AuthenticationError):
        world.app.auth.authenticate(token)

    _, fresh = world.app.auth.login("ali.raza@uol.edu.pk", PASSWORD)
    world.clock.advance(hours=9)
    with pytest.raises(AuthenticationError):
        world.app.auth.authenticate(fresh)


def test_wrong_credentials_give_one_generic_message(world: World) -> None:
    world.app.auth.register(**DETAILS)
    messages = set()
    for email, password in (("ali.raza@uol.edu.pk", "Wrong1234"), ("no@uol.edu.pk", PASSWORD)):
        with pytest.raises(AuthenticationError) as error:
            world.app.auth.login(email, password)
        messages.add(error.value.message)
    assert len(messages) == 1


def test_repeated_failures_lock_the_account_temporarily(world: World) -> None:
    world.app.auth.register(**DETAILS)
    for _ in range(5):
        with pytest.raises(AuthenticationError):
            world.app.auth.login("ali.raza@uol.edu.pk", "Wrong1234")
    with pytest.raises(AuthenticationError, match="Too many"):
        world.app.auth.login("ali.raza@uol.edu.pk", PASSWORD)
    world.clock.advance(minutes=6)
    assert world.app.auth.login("ali.raza@uol.edu.pk", PASSWORD)


def test_profile_update_and_password_change(world: World) -> None:
    user = world.app.auth.register(**DETAILS)
    _, token = world.app.auth.login(user.email, PASSWORD)
    updated = world.app.users.update_profile(user, full_name="Ali R. Khan")
    assert updated.full_name == "Ali R. Khan"
    with pytest.raises(ValidationError):
        world.app.users.change_password(updated, current="nope", new="NewPassword1")
    world.app.users.change_password(updated, current=PASSWORD, new="NewPassword1")
    with pytest.raises(AuthenticationError):
        world.app.auth.authenticate(token)
    assert world.app.auth.login(user.email, "NewPassword1")


def test_roles_have_different_capabilities(world: World) -> None:
    driver, passenger = world.driver(), world.passenger()
    assert isinstance(passenger, Passenger)
    assert driver.can("publish_rides")
    assert not passenger.can("publish_rides")
    assert passenger.can("request_seats")
    assert not driver.can("request_seats")
    assert driver.describe() != passenger.describe()


def test_abstract_user_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        User(  # type: ignore[abstract]
            full_name="Nobody",
            email="n@uol.edu.pk",
            student_id="UOL-1",
            phone="0300",
            password_hash="x",
        )


def test_services_enforce_roles(world: World) -> None:
    driver, passenger = world.driver(), world.passenger()
    ride = world.ride(driver, at=time(8, 0))
    with pytest.raises(AuthorizationError):
        world.app.vehicles.list_mine(passenger)
    with pytest.raises(AuthorizationError):
        world.app.rides.cancel(passenger, ride.id)
    with pytest.raises(AuthorizationError):
        world.app.bookings.request(world.driver(), ride.id)
