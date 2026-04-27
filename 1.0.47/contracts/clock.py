from __future__ import annotations

from typing import Protocol


class Clock(Protocol):
    """Time source abstraction.

    Core code should depend on this interface (and/or pure functions),
    while bootstrap wires a concrete implementation.
    """

    def now_utc_iso(self) -> str: ...
