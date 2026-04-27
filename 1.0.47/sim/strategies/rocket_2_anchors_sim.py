from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from contracts.sim import SimProposal


@dataclass
class Rocket2AnchorsSimStrategy:
    """
    SIM-only demo/prototype strategy for catalog concept "Rocket + 2 Anchors".

    IMPORTANT:
    - This is NOT the product/REAL implementation.
    - Opt-in only via Strategy Sandbox registry (run_strategy_sandbox).
    - Emits SIM proposals only (SIM_OPEN / SIM_CLOSE), no REAL.
    - Enforces the core catalog invariant: "works only with full triple".
      In SIM, "full triple" is represented by `market_prices` injected into observation.

    Observation contract (SIM_OBSERVATION payload v2 + compat extras):
      - payload_version: 2
      - market_prices: {symbol: price, ...}   (injected by headless_smoke; ignored if missing)

    Symbols (SIM demo):
      - rocket_symbol: "ROCKET"
      - anchor1_symbol: "ANCHOR1"
      - anchor2_symbol: "ANCHOR2"
    """

    rocket_symbol: str = "ROCKET"
    anchor1_symbol: str = "ANCHOR1"
    anchor2_symbol: str = "ANCHOR2"

    # Deterministic thresholds (demo-grade)
    rocket_open_over_anchor_pct: float = 0.02   # open if rocket >= anchor_avg * (1+2%)
    rocket_close_under_anchor_pct: float = 0.00 # close if rocket <= anchor_avg * (1+0%)

    # TPSL payload defaults (demo-grade)
    tp_pct: float = 0.05
    sl_pct: float = 0.05
    trailing_step: float = 1.0
    trailing_offset: float = 1.0
    dynamic_sl_pct: float = 0.05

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

        mp = obs.get("market_prices")
        if not isinstance(mp, dict) or not mp:
            # No full triple possible without injected price cache.
            return []

        rp = mp.get(self.rocket_symbol)
        a1 = mp.get(self.anchor1_symbol)
        a2 = mp.get(self.anchor2_symbol)
        if not isinstance(rp, (int, float)) or not isinstance(a1, (int, float)) or not isinstance(a2, (int, float)):
            # Enforce "full triple": all 3 prices must exist and be typed.
            return []

        rocket_price = float(rp)
        anchor_avg = (float(a1) + float(a2)) / 2.0
        if anchor_avg <= 0 or rocket_price <= 0:
            return []

        open_threshold = anchor_avg * (1.0 + float(self.rocket_open_over_anchor_pct))
        close_threshold = anchor_avg * (1.0 + float(self.rocket_close_under_anchor_pct))

        if rocket_price >= open_threshold:
            # Open Rocket position with attached TPSL (SIM executor understands these keys).
            tp_price = rocket_price * (1.0 + float(self.tp_pct))
            sl_price = rocket_price * (1.0 - float(self.sl_pct))

            return [
                SimProposal(
                    ts_utc="1970-01-01T00:00:00+00:00",
                    symbol=self.rocket_symbol,
                    action="SIM_OPEN",
                    payload={
                        "note": "rocket_2_anchors_sim",
                        "rocket_price": rocket_price,
                        "anchor_avg": anchor_avg,
                        "tp_price": float(tp_price),
                        "sl_price": float(sl_price),
                        "trailing_step": float(self.trailing_step),
                        "trailing_offset": float(self.trailing_offset),
                        "dynamic_sl_pct": float(self.dynamic_sl_pct),
                    },
                    reason_code="SIM_STRATEGY",
                )
            ]

        if rocket_price <= close_threshold:
            return [
                SimProposal(
                    ts_utc="1970-01-01T00:00:00+00:00",
                    symbol=self.rocket_symbol,
                    action="SIM_CLOSE",
                    payload={
                        "note": "rocket_2_anchors_sim",
                        "rocket_price": rocket_price,
                        "anchor_avg": anchor_avg,
                    },
                    reason_code="SIM_STRATEGY",
                )
            ]

        return []

    def propose(self) -> List[SimProposal]:
        # Without observation the strategy is silent.
        return []