from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional

from sim.data_sources.market_hints import MarketHints, MarketHintsProvider


@dataclass(frozen=True)
class ScenarioMarketHintsProvider(MarketHintsProvider):
    """
    Deterministic, scenario-based market hints provider.

    Purpose:
    - Provide a reproducible "fake market tick stream" for SIM-only flows,
      without introducing REAL market data or IO.

    Behavior:
    - Each get_hints() returns the next MarketHints item from the scenario.
    - If loop=True, wraps around to the beginning.
    - If loop=False, returns None after scenario is exhausted.

    Invariants:
    - Safe/read-only: does not trigger any trading, no IO.
    - Deterministic given the same scenario inputs.
    """
    scenario: List[MarketHints]
    loop: bool = True
    _idx: int = 0

    @classmethod
    def from_dicts(
        cls,
        items: Iterable[dict],
        *,
        loop: bool = True,
    ) -> "ScenarioMarketHintsProvider":
        scenario: List[MarketHints] = []
        for it in items:
            if not isinstance(it, dict):
                continue
            scenario.append(
                MarketHints(
                    symbol=it.get("symbol"),
                    price=it.get("price"),
                    ohlc=it.get("ohlc"),
                )
            )
        return cls(scenario=scenario, loop=loop)

    def get_hints(self) -> Optional[MarketHints]:
        if not self.scenario:
            return None

        idx = int(self._idx)

        if idx >= len(self.scenario):
            if not self.loop:
                return None
            idx = 0

        hints = self.scenario[idx]
        object.__setattr__(self, "_idx", idx + 1)  # frozen dataclass: controlled internal mutation
        return hints