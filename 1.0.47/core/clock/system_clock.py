from __future__ import annotations

from datetime import datetime, timezone

from contracts.clock import Clock


def now_utc_iso() -> str:
    """Convenience function for callers that don't want DI."""
    return datetime.now(timezone.utc).isoformat()


class SystemClock(Clock):
    """Default time source."""

    def now_utc_iso(self) -> str:
        return now_utc_iso()
