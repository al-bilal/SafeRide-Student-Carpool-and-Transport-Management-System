"""SafeRide command-line interface: ``python -m saferide.cli``."""

from __future__ import annotations

import argparse
from pathlib import Path

from saferide.app import SafeRideApp
from saferide.cli.console import Console, EndOfInput
from saferide.cli.menus import MENUS
from saferide.domain import Role, User
from saferide.exceptions import SafeRideError
from saferide.showcase import run_showcase

WELCOME = r"""
  ____         __      ____  _     _
 / ___|  __ _ / _| ___|  _ \(_) __| | ___
 \___ \ / _` | |_ / _ \ |_) | |/ _` |/ _ \
  ___) | (_| |  _|  __/  _ <| | (_| |  __/
 |____/ \__,_|_|  \___|_| \_\_|\__,_|\___|

 Student Carpool and Transport Management System
"""


class CommandLineApp:
    def __init__(self, app: SafeRideApp, console: Console | None = None) -> None:
        self.app = app
        self.console = console or Console()

    def run(self) -> None:
        self.console.say(WELCOME)
        try:
            while self._welcome_menu():
                pass
        except EndOfInput:
            pass
        self.console.say("Goodbye.")

    def _welcome_menu(self) -> bool:
        self.console.heading("Welcome")
        choice = self.console.choose(["Login", "Register", "OOP showcase", "Exit"])
        if choice is None or choice == 3:
            return False
        try:
            if choice == 2:
                run_showcase(self.console.say)
                return True
            user = self._login() if choice == 0 else self._register()
            if user:
                MENUS[type(user)](self.app, self.console, user).run()
        except SafeRideError as error:
            self.console.say(f"! {error.message}")
        return True

    def _login(self) -> User:
        email = self.console.ask("University email")
        user, token = self.app.auth.login(email, self.console.ask_secret("Password"))
        # The CLI holds its user in memory, so it does not keep the web-style session.
        self.app.auth.logout(token)
        return user

    def _register(self) -> User | None:
        index = self.console.choose(["Driver", "Passenger"], "Register as")
        if index is None:
            return None
        ask = self.console.ask
        user = self.app.auth.register(
            role=(Role.DRIVER, Role.PASSENGER)[index],
            full_name=ask("Full name"),
            email=ask("University email"),
            student_id=ask("Student ID"),
            phone=ask("Mobile number"),
            password=self.console.ask_secret("Password (8+ characters, letters and numbers)"),
        )
        self.console.say(f"Account created. {user.describe()}")
        return user


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="SafeRide command-line interface.")
    parser.add_argument("--data-dir", type=Path, help="JSON data directory")
    args = parser.parse_args(argv)
    try:
        CommandLineApp(SafeRideApp(args.data_dir)).run()
    except KeyboardInterrupt:
        print("\nGoodbye.")
    except SafeRideError as error:
        raise SystemExit(f"SafeRide cannot start: {error.message}") from None
