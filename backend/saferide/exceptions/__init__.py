"""Domain exception hierarchy.

Every error raised by the domain and service layers derives from ``SafeRideError``.
Each class carries a machine-readable ``code``. The API maps classes to HTTP status
codes and the CLI prints the message, so neither interface needs its own error rules.
"""

from __future__ import annotations


class SafeRideError(Exception):
    """Base class for all SafeRide errors."""

    code = "saferide_error"

    def __init__(self, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.field = field


class ValidationError(SafeRideError):
    """Input does not satisfy a validation rule."""

    code = "validation_error"


class DuplicateError(ValidationError):
    """A unique value (email, student ID, registration number) is already taken."""

    code = "duplicate"


class AuthenticationError(SafeRideError):
    """The caller is not signed in, or the credentials are wrong."""

    code = "authentication_error"


class AuthorizationError(SafeRideError):
    """The caller is signed in but may not perform this action."""

    code = "authorization_error"


class NotFoundError(SafeRideError):
    """The requested record does not exist."""

    code = "not_found"


class VehicleError(SafeRideError):
    """A vehicle operation breaks a business rule."""

    code = "vehicle_error"


class RideError(SafeRideError):
    """A ride operation breaks a business rule."""

    code = "ride_error"


class BookingError(SafeRideError):
    """A booking operation breaks a business rule."""

    code = "booking_error"


class ConfigurationError(SafeRideError):
    """The program has been set up in a way that would not work or would lose data."""

    code = "configuration_error"


class StorageError(SafeRideError):
    """Persistent data cannot be read or written safely."""

    code = "storage_error"
