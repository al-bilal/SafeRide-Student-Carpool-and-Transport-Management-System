"""Runtime configuration, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

#: ``<repository>/data`` when running from a source checkout.
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    cors_origins: tuple[str, ...]
    #: Send the session cookie only over HTTPS. Enable in any real deployment.
    cookie_secure: bool

    @classmethod
    def from_environment(cls) -> Settings:
        origins = os.getenv("SAFERIDE_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        return cls(
            data_dir=Path(os.getenv("SAFERIDE_DATA_DIR") or DEFAULT_DATA_DIR),
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
            cookie_secure=os.getenv("SAFERIDE_COOKIE_SECURE", "false").lower() == "true",
        )
