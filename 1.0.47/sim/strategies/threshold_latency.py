from __future__ import annotations

from dataclasses import dataclass
from typing import List

from contracts.sim import SimProposal


@dataclass(frozen=True)
class ThresholdLatencyStrategy:
    """
    0.3.5: Observation-driven deterministic strategy for Strategy Sandbox.

    Input: SIM_OBSERVATION payload v2 (read-only telemetry).
    Rule:
      - if latency_ms is present and >= threshold_ms -> SIM_OPEN
      - if latency_ms is present and <  threshold_ms -> SIM_CLOSE
      - if latency_ms is missing -> no proposals
    Emits SIM proposals only. No REAL.
    """

    threshold_ms: int = 1000
    default_symbol: str = "BTCUSDT"

    def propose_with_observation(self, obs: dict) -> List[SimProposal]:
        if not isinstance(obs, dict):
            return []

        pv = obs.get("payload_version")
        try:
            pv_int = int(pv)
        except Exception:
            return []
        if pv_int != 2:
            return []

        # Optional v2 telemetry; if absent -> deterministic noop.
        if "latency_ms" not in obs:
            return []
        latency_ms = obs.get("latency_ms")
        if not isinstance(latency_ms, int) or latency_ms < 0:
            return []

        symbol = obs.get("symbol")
        if not isinstance(symbol, str) or not symbol.strip():
            symbol = self.default_symbol

        action = "SIM_OPEN" if latency_ms >= int(self.threshold_ms) else "SIM_CLOSE"

        return [
            SimProposal(
                ts_utc="1970-01-01T00:00:00+00:00",
                symbol=symbol,
                action=action,
                payload={"note": "threshold_latency", "latency_ms": latency_ms, "threshold_ms": int(self.threshold_ms)},
                reason_code="SIM_STRATEGY",
            )
        ]

    def propose(self) -> List[SimProposal]:
        # Back-compat: without observation this strategy is silent.
        return []
