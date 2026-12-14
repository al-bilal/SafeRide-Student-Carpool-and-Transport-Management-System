"""FastAPI application factory: routing, error mapping and security headers."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from saferide import __version__
from saferide.api.routes import ROUTERS
from saferide.app import SafeRideApp
from saferide.config import Settings
from saferide.exceptions import (
    AuthenticationError,
    AuthorizationError,
    BookingError,
    DuplicateError,
    NotFoundError,
    RideError,
    SafeRideError,
    StorageError,
    ValidationError,
    VehicleError,
)

logger = logging.getLogger("saferide")

STATUS_CODES: dict[type[SafeRideError], int] = {
    DuplicateError: 409,
    ValidationError: 422,
    AuthenticationError: 401,
    AuthorizationError: 403,
    NotFoundError: 404,
    VehicleError: 409,
    RideError: 409,
    BookingError: 409,
    StorageError: 500,
}
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"


def error_response(status: int, code: str, message: str, field: str | None = None) -> JSONResponse:
    return JSONResponse(
        {"error": {"code": code, "message": message, "field": field}}, status_code=status
    )


def create_app(
    settings: Settings | None = None,
    container: SafeRideApp | None = None,
    frontend_dist: Path | None = FRONTEND_DIST,
) -> FastAPI:
    settings = settings or Settings.from_environment()
    app = FastAPI(
        title="SafeRide API",
        version=__version__,
        description="Student carpool and transport management.",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.container = container or SafeRideApp(settings.data_dir)

    @app.middleware("http")
    async def protect(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # CSRF defence in depth (the cookie is already SameSite=Strict): another site
        # cannot send JSON or a custom header without a CORS preflight, which we refuse.
        if (
            request.method in UNSAFE_METHODS
            and request.url.path.startswith("/api/")
            and "authorization" not in request.headers
            and "x-saferide-client" not in request.headers
            and not request.headers.get("content-type", "").startswith("application/json")
        ):
            return error_response(403, "csrf_rejected", "Request origin could not be verified.")
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization", "X-SafeRide-Client"],
    )

    @app.exception_handler(SafeRideError)
    async def domain_error(_: Request, error: SafeRideError) -> JSONResponse:
        status = next((STATUS_CODES[c] for c in type(error).__mro__ if c in STATUS_CODES), 400)
        if isinstance(error, StorageError):
            logger.error("Storage failure: %s", error.message)
            return error_response(
                status, error.code, "SafeRide could not access its data. Please try again."
            )
        return error_response(status, error.code, error.message, error.field)

    @app.exception_handler(RequestValidationError)
    async def request_error(_: Request, error: RequestValidationError) -> JSONResponse:
        first = error.errors()[0]
        field = str(first["loc"][-1]) if first.get("loc") else None
        label = (field or "request").replace("_", " ")
        return error_response(422, "validation_error", f"Check the {label}: {first['msg']}.", field)

    for router in ROUTERS:
        app.include_router(router, prefix="/api")

    if frontend_dist and (frontend_dist / "index.html").is_file():
        _serve_frontend(app, frontend_dist.resolve())
    return app


def _serve_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the built React app, sending unknown paths to it for client-side routing."""

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> Response:
        if path == "api" or path.startswith("api/"):
            return error_response(404, "not_found", "No such endpoint.")
        target = (dist / path).resolve()
        if path and target.is_relative_to(dist) and target.is_file():
            return FileResponse(target)
        return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})
