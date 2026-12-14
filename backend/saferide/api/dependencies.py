"""FastAPI dependencies: the application container and the signed-in user."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import Cookie, Depends, Header, Request

from saferide.app import SafeRideApp
from saferide.domain import User

SESSION_COOKIE = "saferide_session"


def get_container(request: Request) -> SafeRideApp:
    return cast(SafeRideApp, request.app.state.container)


Container = Annotated[SafeRideApp, Depends(get_container)]


def session_token(
    authorization: Annotated[str | None, Header()] = None,
    saferide_session: Annotated[str | None, Cookie()] = None,
) -> str | None:
    """Prefer a bearer token (API clients), fall back to the browser cookie."""
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return saferide_session


Token = Annotated[str | None, Depends(session_token)]


def current_user(container: Container, token: Token) -> User:
    return container.auth.authenticate(token)


CurrentUser = Annotated[User, Depends(current_user)]
