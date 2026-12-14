"""Runtime configuration, read from environment variables.

Development needs no settings at all. A production server (``SAFERIDE_ENV=production``,
or any Render service) gets stricter defaults and refuses to run on temporary storage.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from saferide.exceptions import ConfigurationError

PROJECT_DIR = Path(__file__).resolve().parents[2]
#: ``<repository>/data`` when running from a source checkout.
DEFAULT_DATA_DIR = PROJECT_DIR / "data"
DEVELOPMENT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
PRODUCTION_TIMEZONE = "Asia/Karachi"


def on_render() -> bool:
    """Render sets ``RENDER=true`` on every service."""
    return os.getenv("RENDER", "").lower() == "true"


def is_production() -> bool:
    return on_render() or os.getenv("SAFERIDE_ENV", "").strip().lower() == "production"


def local_timezone() -> ZoneInfo | None:
    """The zone ride times are written in, or ``None`` to use the computer's own.

    Hosting servers run on UTC, so production defaults to Lahore time.
    """
    name = os.getenv("SAFERIDE_TIMEZONE") or (PRODUCTION_TIMEZONE if is_production() else "")
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ConfigurationError(f"SAFERIDE_TIMEZONE is not a known time zone: {name}") from None


def local_now() -> datetime:
    """Wall-clock time in :func:`local_timezone`, without zone information."""
    return datetime.now(local_timezone()).replace(tzinfo=None, microsecond=0)


def temporary_storage_allowed() -> bool:
    """Whether the operator accepts losing every record when the server restarts.

    Free hosting plans have no disk, so this must be switched on deliberately.
    """
    return os.getenv("SAFERIDE_TEMPORARY_STORAGE", "").strip().lower() == "true"


def data_directory() -> Path:
    """``SAFERIDE_DATA_DIR``, or the repository's ``data`` folder in development."""
    configured = os.getenv("SAFERIDE_DATA_DIR")
    if not on_render() or temporary_storage_allowed():
        return Path(configured) if configured else DEFAULT_DATA_DIR
    # Everything outside an attached disk is erased on each deploy or restart. The
    # disk's mount point already exists, so a missing folder means there is no disk.
    if not configured or not Path(configured).is_dir():
        raise ConfigurationError(
            "No persistent storage. Attach a Render disk at /var/data and set "
            "SAFERIDE_DATA_DIR=/var/data."
        )
    directory = Path(configured).resolve()
    if directory.is_relative_to(PROJECT_DIR):
        raise ConfigurationError(
            "SAFERIDE_DATA_DIR is inside the application folder, which is erased on each deploy."
        )
    return directory


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    cors_origins: tuple[str, ...]
    #: Send the session cookie only over HTTPS.
    cookie_secure: bool
    production: bool = False
    #: Password of the demo accounts to recreate at start-up, only on temporary storage.
    demo_password: str | None = None

    @classmethod
    def from_environment(cls) -> Settings:
        production = is_production()
        # The production site and its API share one origin, so CORS allows nothing extra.
        origins = os.getenv("SAFERIDE_CORS_ORIGINS", "" if production else DEVELOPMENT_ORIGINS)
        secure = os.getenv("SAFERIDE_COOKIE_SECURE", "true" if production else "false")
        local_timezone()  # fail at start-up, not on the first request
        return cls(
            data_dir=data_directory(),
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
            cookie_secure=secure.strip().lower() == "true",
            production=production,
            demo_password=(
                os.getenv("SAFERIDE_SEED_PASSWORD") or None if temporary_storage_allowed() else None
            ),
        )
