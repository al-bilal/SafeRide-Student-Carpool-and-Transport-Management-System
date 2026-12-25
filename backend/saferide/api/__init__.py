"""HTTP interface. Routes translate requests into service calls and nothing more."""

from saferide.api.application import create_app

__all__ = ["create_app"]
