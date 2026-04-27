from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Tick:
    """
    Data tick (0.1.x): minimal "time pulse" unit.

    Note:
    - This is NOT market data yet.
    - It exists to formalize the "source of ticks" contract for SIM-only loops.
    """
    ts_utc: str
    source: str
    kind: str
    seq: int


class DataSource(Protocol):
    """
    Data Source Contract (0.1.x): provides ticks for SIM-only.

    Invariants:
    - Contract lives in contracts/ (no IO here)
    - Implementations may live in sim/ or infra/ depending on nature
    """

    def next_tick(self) -> Tick:
        ...
