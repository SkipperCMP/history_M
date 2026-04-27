from __future__ import annotations

from dataclasses import dataclass
from typing import List

from contracts.sim import SimProposal


@dataclass(frozen=True)
class ThresholdPriceStrategy:
    """
    Observation-driven deterministic SIM strategy.

    Input: SIM_OBSERVATION payload v2 with optional market hints:
      - symbol: str (optional)
      - price: float (optional)

    Rule:
      - if price >= threshold_price -> SIM_OPEN
      - if price <  threshold_price -> SIM_CLOSE
      - if price missing/invalid -> no proposals

    Emits SIM proposals only. No REAL.
    """

    threshold_price: float = 0.0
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

        price = obs.get("price")
        if not isinstance(price, (int, float)):
            return []

        symbol = obs.get("symbol")
        if not isinstance(symbol, str) or not symbol.strip():
            symbol = self.default_symbol

        action = "SIM_OPEN" if float(price) >= float(self.threshold_price) else "SIM_CLOSE"

        return [
            SimProposal(
                ts_utc="1970-01-01T00:00:00+00:00",
                symbol=symbol,
                action=action,
                payload={"note": "threshold_price", "price": float(price), "threshold_price": float(self.threshold_price)},
                reason_code="SIM_STRATEGY",
            )
        ]

    def propose(self) -> List[SimProposal]:
        # Without observation the strategy is silent.
        return []
