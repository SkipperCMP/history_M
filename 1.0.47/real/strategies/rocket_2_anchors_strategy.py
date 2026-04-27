from __future__ import annotations

from typing import Optional

from contracts.intent import RealIntent
from real.strategies.rocket2_anchor_handler import (
    produce_rocket2_intent,
    register_rocket2_handler,
)


def produce_intent_from_status(
    *,
    ts_utc: str,
    status: dict | None,
    runtime_root: str | None = None,
) -> Optional[RealIntent]:
    """
    Thin compatibility wrapper.

    v1.0.29:
    - strategy-specific logic moved into real.strategies.rocket2_anchor_handler
    - this module remains as a stable import path for existing tests/callers
    """
    register_rocket2_handler()
    return produce_rocket2_intent(
        ts_utc=str(ts_utc),
        status=status,
        runtime_root=None if runtime_root is None else str(runtime_root),
    )