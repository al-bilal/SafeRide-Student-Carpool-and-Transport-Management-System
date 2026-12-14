"""Web server entry point: ``python -m saferide.main`` or ``uvicorn saferide.main:app``."""

from __future__ import annotations

import argparse

import uvicorn

from saferide.api import create_app


def __getattr__(name: str) -> object:
    """Build ``app`` only when a server asks for it, so importing this module is free."""
    if name == "app":
        return create_app()
    raise AttributeError(name)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the SafeRide web server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true", help="restart on code changes")
    args = parser.parse_args(argv)
    uvicorn.run(
        "saferide.api:create_app",
        factory=True,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
