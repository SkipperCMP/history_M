from __future__ import annotations

from datetime import datetime, timedelta, timezone

from contracts.clock import Clock


class ReplayClock(Clock):
    """
    Deterministic clock for SIM/replay scenarios.

    - start_utc is derived from replay_hash (stable for the same replay_context)
    - each now_utc_iso() advances by step_ms
    """

    def __init__(self, *, start_utc: datetime, step_ms: int = 1000) -> None:
        self._start_utc = start_utc
        self._step_ms = int(step_ms)
        self._ticks = 0

    @staticmethod
    def from_replay_hash(replay_hash: str, *, step_ms: int = 1000) -> "ReplayClock":
        base = datetime(2000, 1, 1, tzinfo=timezone.utc)
        h = (replay_hash or "").strip()
        try:
            # replay_<hex...> -> take up to 8 hex chars for seconds offset
            hh = h.replace("replay_", "")[:8]
            offset_s = int(hh, 16) if hh else 0
        except Exception:
            offset_s = 0
        return ReplayClock(start_utc=base + timedelta(seconds=offset_s), step_ms=step_ms)

    def now_utc_iso(self) -> str:
        dt = self._start_utc + timedelta(milliseconds=self._ticks * self._step_ms)
        self._ticks += 1
        return dt.isoformat()