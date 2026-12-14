"""Terminal input and output. Injectable so tests can script a whole session."""

from __future__ import annotations

import getpass
import sys
from collections.abc import Callable, Sequence


class EndOfInput(Exception):
    """The input stream closed (Ctrl+Z / Ctrl+D or an exhausted test script)."""


class Console:
    def __init__(
        self,
        read: Callable[[str], str] | None = None,
        write: Callable[[str], None] = print,
        read_secret: Callable[[str], str] | None = None,
    ) -> None:
        interactive = read is None and sys.stdin.isatty()
        self._read = read or input
        self._write = write
        self._read_secret = read_secret or (getpass.getpass if interactive else self._read)

    def say(self, text: str = "") -> None:
        self._write(text)

    def heading(self, title: str) -> None:
        self.say()
        self.say(f"=== {title} " + "=" * max(4, 60 - len(title)))

    def ask(self, prompt: str, default: str = "") -> str:
        suffix = f" [{default}]" if default else ""
        try:
            answer = self._read(f"{prompt}{suffix}: ").strip()
        except (EOFError, StopIteration):
            raise EndOfInput from None
        return answer or default

    def ask_secret(self, prompt: str) -> str:
        try:
            return self._read_secret(f"{prompt}: ")
        except (EOFError, StopIteration):
            raise EndOfInput from None

    def confirm(self, prompt: str) -> bool:
        return self.ask(f"{prompt} (y/N)").lower() in {"y", "yes"}

    def choose(self, labels: Sequence[str], prompt: str = "Choose a number") -> int | None:
        """Show a numbered list; return the chosen index, or ``None`` to go back."""
        if not labels:
            return None
        for number, label in enumerate(labels, start=1):
            self.say(f"  {number}. {label}")
        self.say("  0. Back")
        while True:
            answer = self.ask(prompt)
            if answer in {"0", ""}:
                return None
            if answer.isdigit() and 1 <= int(answer) <= len(labels):
                return int(answer) - 1
            self.say(f"Enter a number from 0 to {len(labels)}.")

    def table(self, headers: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
        cells = [[str(value) for value in row] for row in rows]
        widths = [
            max(len(h), *(len(r[i]) for r in cells)) if cells else len(h)
            for i, h in enumerate(headers)
        ]
        for row in (headers, ["-" * w for w in widths], *cells):
            self.say("  ".join(value.ljust(w) for value, w in zip(row, widths, strict=True)))
