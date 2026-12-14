"""AuthenticationService and UserService."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import ClassVar

from saferide.domain import ActivityKind, Role, Session, User
from saferide.exceptions import (
    AuthenticationError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from saferide.services.activity import ActivityService
from saferide.services.base import Clock, Repositories, Service, system_clock
from saferide.services.security import PasswordHasher


class AuthenticationService(Service):
    SESSION_LIFETIME: ClassVar[timedelta] = timedelta(hours=8)
    MAX_FAILED_LOGINS: ClassVar[int] = 5
    LOCKOUT: ClassVar[timedelta] = timedelta(minutes=5)

    def __init__(
        self,
        repos: Repositories,
        hasher: PasswordHasher,
        activity: ActivityService,
        clock: Clock = system_clock,
    ) -> None:
        super().__init__(repos, clock)
        self._hasher = hasher
        self._activity = activity
        self._failures: dict[str, list[datetime]] = {}
        self._decoy_hash = hasher.hash(secrets.token_hex(8))

    @staticmethod
    def _token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def register(
        self,
        *,
        role: Role,
        full_name: str,
        email: str,
        student_id: str,
        phone: str,
        password: str,
    ) -> User:
        PasswordHasher.check_strength(password)
        user = User.class_for(Role(role))(
            full_name=full_name,
            email=email,
            student_id=student_id,
            phone=phone,
            password_hash=self._hasher.hash(password),
            created_at=self.now(),
        )
        with self.repos.storage.transaction():
            if self.repos.users.find_by_email(user.email):
                raise DuplicateError("An account with this email already exists.", field="email")
            if self.repos.users.find_by_student_id(user.student_id):
                raise DuplicateError(
                    "An account with this student ID already exists.", field="student_id"
                )
            self.repos.users.add(user)
            self._activity.record(
                user.id, ActivityKind.ACCOUNT, f"Welcome to SafeRide, {user.full_name}."
            )
        return user

    def login(self, email: str, password: str) -> tuple[User, str]:
        """Return the user and a fresh session token."""
        key = User.normalize_email(email)
        now = self.now()
        recent = [t for t in self._failures.get(key, []) if now - t < self.LOCKOUT]
        if len(recent) >= self.MAX_FAILED_LOGINS:
            raise AuthenticationError("Too many failed attempts. Try again in a few minutes.")
        user = self.repos.users.find_by_email(key)
        # Verify against a decoy for unknown emails so response time reveals nothing.
        stored = user.password_hash if user else self._decoy_hash
        if not self._hasher.verify(password, stored) or user is None:
            self._failures[key] = [*recent, now]
            raise AuthenticationError("Email or password is incorrect.")
        self._failures.pop(key, None)
        return user, self.open_session(user)

    def open_session(self, user: User) -> str:
        token = secrets.token_urlsafe(32)
        now = self.now()
        with self.repos.storage.transaction():
            self.repos.sessions.purge(expired_before=now)
            self.repos.sessions.add(
                Session(
                    user_id=user.id,
                    token_hash=self._token_hash(token),
                    expires_at=now + self.SESSION_LIFETIME,
                    created_at=now,
                )
            )
        return token

    def authenticate(self, token: str | None) -> User:
        if not token:
            raise AuthenticationError("Please sign in to continue.")
        with self.repos.storage.transaction():
            session = self.repos.sessions.find_by_token_hash(self._token_hash(token))
            if session is None or session.is_expired(self.now()):
                raise AuthenticationError("Your session has expired. Please sign in again.")
            try:
                return self.repos.users.get(session.user_id)
            except NotFoundError as error:
                raise AuthenticationError("This account no longer exists.") from error

    def logout(self, token: str | None) -> None:
        if not token:
            return
        with self.repos.storage.transaction():
            session = self.repos.sessions.find_by_token_hash(self._token_hash(token))
            if session:
                self.repos.sessions.remove(session.id)


class UserService(Service):
    def __init__(
        self, repos: Repositories, hasher: PasswordHasher, clock: Clock = system_clock
    ) -> None:
        super().__init__(repos, clock)
        self._hasher = hasher

    def update_profile(
        self, actor: User, *, full_name: str | None = None, phone: str | None = None
    ) -> User:
        with self.repos.storage.transaction():
            user = self.repos.users.get(actor.id)
            user.update_profile(full_name=full_name, phone=phone)
            return self.repos.users.update(user)

    def change_password(self, actor: User, *, current: str, new: str) -> None:
        """Change the password and sign every session out."""
        if not self._hasher.verify(current, actor.password_hash):
            raise ValidationError("Current password is incorrect.", field="current_password")
        PasswordHasher.check_strength(new)
        with self.repos.storage.transaction():
            user = self.repos.users.get(actor.id)
            user.change_password_hash(self._hasher.hash(new))
            self.repos.users.update(user)
            self.repos.sessions.purge(expired_before=self.now(), user_id=user.id)
