from __future__ import annotations

from dataclasses import dataclass

from contracts.clock import Clock
from contracts.data_source import DataSource, Tick
from contracts.events import SimTickKind


@dataclass(frozen=True)
class TimerDataSource(DataSource):
    """
    SIM-only timer tick source.

    Produces Tick(kind=TIMER) using the injected Clock.
    """
    clock: Clock
    source: str = "SIM"
    _seq: int = 0

    def next_tick(self) -> Tick:
        seq = int(self._seq) + 1
        object.__setattr__(self, "_seq", seq)  # frozen dataclass: controlled internal mutation

        return Tick(
            ts_utc=self.clock.now_utc_iso(),
            source=self.source,
            kind=SimTickKind.TIMER.value,
            seq=seq,
        )
