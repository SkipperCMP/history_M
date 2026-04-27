from __future__ import annotations

from dataclasses import dataclass
from typing import List

from contracts.sim import SimProposal


@dataclass(frozen=True)
class HeartbeatStrategy:
    """
    0.3.2: Minimal deterministic strategy for Strategy Sandbox.

    Emits exactly one fixed proposal (no IO, no clock, no state reads).
    This is intentionally simple to prove end-to-end wiring (SIM -> events -> snapshot -> UI Explain).
    """

    def propose(self) -> List[SimProposal]:
        return [
            SimProposal(
                ts_utc="1970-01-01T00:00:00+00:00",
                symbol="BTCUSDT",
                action="SIM_OPEN",
                payload={"note": "heartbeat", "phase": "open"},
                reason_code="SIM_STRATEGY",
            ),
            SimProposal(
                ts_utc="1970-01-01T00:00:00+00:00",
                symbol="BTCUSDT",
                action="SIM_CLOSE",
                payload={"note": "heartbeat", "phase": "close"},
                reason_code="SIM_STRATEGY",
            ),
        ]

