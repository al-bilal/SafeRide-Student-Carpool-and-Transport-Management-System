"""JSON persistence and recovery, demo data, the showcase and scripted CLI sessions."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

import pytest

from saferide.app import SafeRideApp
from saferide.cli.app import CommandLineApp
from saferide.cli.console import Console
from saferide.exceptions import StorageError
from saferide.repositories import JSONStorage
from saferide.seed import DEMO_PASSWORD, seed
from saferide.services.security import Pbkdf2PasswordHasher
from saferide.showcase import run_showcase
from tests.conftest import PASSWORD, World


def test_records_survive_a_restart(trip: tuple) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    reopened = SafeRideApp(world.data_dir, clock=world.clock)
    restored = reopened.repos.rides.get(ride.id)
    assert (restored.fuel_expense, restored.departure_at) == (ride.fuel_expense, ride.departure_at)
    assert reopened.repos.bookings.get(booking.id).expense_share == booking.expense_share
    assert reopened.repos.users.get(driver.id).role is driver.role


def test_missing_and_empty_files_are_handled(tmp_path: Path) -> None:
    storage = JSONStorage(tmp_path)
    assert storage.read("users") == []
    assert json.loads((tmp_path / "users.json").read_text())["schema_version"] == 1
    (tmp_path / "rides.json").write_text("   ")
    assert storage.read("rides") == []


@pytest.mark.parametrize(
    "content",
    ["{not json", "[]", '{"schema_version": 99, "records": []}', '{"records": 5}'],
)
def test_damaged_files_raise_and_are_preserved(tmp_path: Path, content: str) -> None:
    (tmp_path / "users.json").write_text(content)
    with pytest.raises(StorageError):
        JSONStorage(tmp_path).read("users")
    assert (tmp_path / "users.json").read_text() == content


def test_invalid_record_is_reported(world: World) -> None:
    world.driver()
    path = world.data_dir / "users.json"
    document = json.loads(path.read_text())
    document["records"][0].pop("email")
    path.write_text(json.dumps(document))
    with pytest.raises(StorageError, match="Record 1"):
        world.app.repos.users.list_all()


def test_failed_transaction_writes_nothing(tmp_path: Path) -> None:
    storage = JSONStorage(tmp_path)
    storage.write("users", [{"id": "a"}])

    def failing_update() -> None:
        with storage.transaction():
            storage.write("users", [{"id": "b"}])
            storage.write("rides", [{"id": "c"}])
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        failing_update()
    assert storage.read("users") == [{"id": "a"}]
    assert storage.read("rides") == []


def test_interrupted_commit_is_completed_from_the_journal(tmp_path: Path) -> None:
    storage = JSONStorage(tmp_path)
    document = json.dumps({"schema_version": 1, "records": [{"id": "recovered"}]})
    (tmp_path / ".journal.json").write_text(json.dumps({"rides": document}))
    assert storage.read("rides") == [{"id": "recovered"}]
    assert not (tmp_path / ".journal.json").exists()


def test_no_temporary_files_are_left(world: World) -> None:
    world.driver()
    assert list(world.data_dir.glob("*.tmp")) == []


def test_concurrent_processes_cannot_overbook(world: World) -> None:
    """Separate processes (like the CLI and web server) share one lock."""
    driver = world.driver()
    program = (
        "import sys\n"
        "from saferide.repositories import JSONStorage\n"
        "storage = JSONStorage(sys.argv[1])\n"
        "for _ in range(15):\n"
        "    with storage.transaction():\n"
        "        rows = storage.read('counter')\n"
        "        storage.write('counter', [*rows, {'id': str(len(rows))}])\n"
    )
    workers = [
        subprocess.Popen([sys.executable, "-c", program, str(world.data_dir)]) for _ in range(3)
    ]
    assert [w.wait(timeout=60) for w in workers] == [0, 0, 0]
    assert len(world.app.repos.storage.read("counter")) == 45
    assert world.app.repos.users.get(driver.id)


def test_seed_is_complete_and_never_overwrites(tmp_path: Path) -> None:
    hasher = Pbkdf2PasswordHasher(1_000)
    assert seed(tmp_path, hasher=hasher) is True
    before = (tmp_path / "bookings.json").read_bytes()
    assert seed(tmp_path, hasher=hasher) is False
    assert (tmp_path / "bookings.json").read_bytes() == before
    app = SafeRideApp(tmp_path, hasher=hasher)
    user, _ = app.auth.login("sara.khan@uol.edu.pk", DEMO_PASSWORD)
    board = app.dashboard.for_user(user)
    assert board.counts["completed_journeys"] == 2
    assert board.counts["upcoming_journeys"] == 1


def test_seed_keeps_existing_accounts(world: World) -> None:
    existing = world.driver()
    seed(world.data_dir, clock=world.clock, hasher=Pbkdf2PasswordHasher(1_000))
    assert world.app.repos.users.get(existing.id).email == existing.email


def test_showcase_runs_every_section() -> None:
    lines: list[str] = []
    run_showcase(lines.append)
    output = "\n".join(lines)
    for number in range(1, 10):
        assert f"--- {number}." in output
    assert "saferide/domain/ride.py:" in output
    assert "Showcase complete" in output


def run_cli(world: World, script: Iterable[str]) -> str:
    answers = iter(script)
    output: list[str] = []
    console = Console(read=lambda _: next(answers), write=output.append)
    CommandLineApp(world.app, console).run()
    return "\n".join(output)


def test_cli_full_driver_and_passenger_workflow(world: World) -> None:
    register_driver = [
        "2",
        "1",
        "Ali Raza",
        "ali@uol.edu.pk",
        "UOL-5001",
        "03001234567",
        PASSWORD,
    ]
    add_vehicle = ["3", "Toyota", "Corolla", "LEA-900", "White", "sedan", "5"]
    publish = [
        "4",
        "1",
        "Johar Town",
        "University of Lahore",
        "2026-03-11",
        "07:45",
        "3",
        "1200",
        "",
    ]
    out = run_cli(world, [*register_driver, *add_vehicle, *publish, "12", "4"])
    assert "Published Johar Town to University of Lahore." in out

    register_passenger = [
        "2",
        "2",
        "Sara Khan",
        "sara@uol.edu.pk",
        "UOL-5002",
        "03001112233",
        PASSWORD,
    ]
    request = ["2", "johar", "", "", "1", "1", "y"]
    out = run_cli(world, [*register_passenger, *request, "9", "4"])
    assert "Estimated share for 1 seat(s): Rs. 600.00" in out
    assert "Request sent." in out

    accept = ["1", "ali@uol.edu.pk", PASSWORD, "6", "1", "1", "1", "7", "9", "12", "4"]
    out = run_cli(world, accept)
    assert "Accepted. 2 seat(s) remain." in out
    assert "Sara Khan" in out

    check = ["1", "sara@uol.edu.pk", PASSWORD, "1", "3", "0", "4", "5", "6", "7", "9", "4"]
    out = run_cli(world, check)
    assert "accepted, Rs. 600.00" in out


def test_cli_reports_errors_without_crashing(world: World) -> None:
    out = run_cli(world, ["1", "nobody@uol.edu.pk", "bad", "3", "4"])
    assert "! Email or password is incorrect." in out
    assert "Showcase complete" in out
    assert out.endswith("Goodbye.")


def test_cli_stops_cleanly_when_input_ends(world: World) -> None:
    assert run_cli(world, ["1"]).endswith("Goodbye.")


def test_cli_management_screens(trip: tuple) -> None:
    """Edit and cancel, profile, password, completion and vehicle removal from the CLI."""
    world, driver, passenger, ride = trip
    login = ["1", driver.email, PASSWORD]
    # Edit the ride (fuel 900), recolor the vehicle, then rename the driver.
    edit_ride = ["5", "1", "1", "", "", "", "", "", "900", "note"]
    edit_car = ["2", "1", "1", "", "", "", "Black", "", ""]
    rename = ["11", "1", "Ali Renamed", ""]
    out = run_cli(world, [*login, *edit_ride, *edit_car, *rename, "1", "12", "4"])
    assert "Ride updated." in out
    assert "Vehicle updated." in out
    assert "Profile updated." in out
    assert str(world.app.repos.rides.get(ride.id).fuel_expense) == "900.00"

    booking = world.app.bookings.request(passenger, ride.id)
    out = run_cli(world, ["1", passenger.email, PASSWORD, "3", "1", "y", "7", "9", "4"])
    assert "Booking cancelled." in out
    assert world.app.repos.bookings.get(booking.id).status.value == "cancelled"

    world.clock.advance(days=2)
    out = run_cli(world, [*login, "8", "1", "y", "2", "1", "2", "y", "9", "12", "4"])
    assert "Ride completed." in out
    assert "Vehicle removed." in out

    change = ["8", "2", PASSWORD, "Changed123"]
    out = run_cli(world, ["1", passenger.email, PASSWORD, *change, "4"])
    assert "Password changed." in out


def test_cli_reject_and_cancel_ride(trip: tuple) -> None:
    world, driver, passenger, ride = trip
    booking = world.app.bookings.request(passenger, ride.id)
    login = ["1", driver.email, PASSWORD]
    out = run_cli(world, [*login, "6", "1", "2", "5", "1", "2", "y", "12", "4"])
    assert "Request rejected." in out
    assert "Ride cancelled." in out
    assert world.app.repos.bookings.get(booking.id).status.value == "rejected"
