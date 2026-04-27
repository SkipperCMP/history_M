from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .contracts import StrategySpec


@dataclass
class StrategyRegistry:
    """
    0.3.0: Strategy Sandbox registry.

    Stores StrategySpec (declarative), keyed by spec.id for deterministic listing and replay.
    """

    _items: Dict[str, StrategySpec]

    def __init__(self) -> None:
        self._items = {}

    def register(self, spec: StrategySpec) -> None:
        spec.validate()
        if spec.id in self._items:
            raise ValueError(f"Duplicate strategy id: {spec.id}")
        self._items[spec.id] = spec

    def get(self, strategy_id: str) -> StrategySpec:
        return self._items[strategy_id]

    def all(self) -> List[StrategySpec]:
        # deterministic order
        return [self._items[k] for k in sorted(self._items.keys())]


# 0.3.7: Strategy Sandbox — read-only params spec (display-only via snapshot.status).
# IMPORTANT: UI must remain read-only; params here are descriptive defaults, not runtime overrides.
# Schema (v1):
#   { strategy_id: [ {key,type,default,constraints?,unit?,description?}, ... ] }
SIM_STRATEGY_PARAMS_SPEC_V1: Dict[str, List[dict]] = {
    "threshold_latency": [
        {
            "key": "threshold_ms",
            "type": "int",
            "default": 250,
            "constraints": {"min": 1, "max": 60000, "step": 1},
            "unit": "ms",
            "description": "Latency threshold in milliseconds",
        }
    ],
    "threshold_price": [
        {
            "key": "threshold_price",
            "type": "float",
            "default": 0.5,
            "constraints": {"min": 0.0},
            "unit": "price",
            "description": "Absolute price delta threshold",
        }
    ],
    "rocket_2_anchors_sim": [
        {
            "key": "rocket_symbol",
            "type": "str",
            "default": "ROCKET",
            "description": "SIM demo symbol for Rocket leg",
        },
        {
            "key": "anchor1_symbol",
            "type": "str",
            "default": "ANCHOR1",
            "description": "SIM demo symbol for Anchor #1",
        },
        {
            "key": "anchor2_symbol",
            "type": "str",
            "default": "ANCHOR2",
            "description": "SIM demo symbol for Anchor #2",
        },
        {
            "key": "rocket_open_over_anchor_pct",
            "type": "float",
            "default": 0.02,
            "constraints": {"min": 0.0, "max": 1.0},
            "unit": "ratio",
            "description": "Open when Rocket >= anchor_avg*(1+pct)",
        },
        {
            "key": "tp_pct",
            "type": "float",
            "default": 0.05,
            "constraints": {"min": 0.0, "max": 1.0},
            "unit": "ratio",
            "description": "TP percent from Rocket price (demo)",
        },
        {
            "key": "sl_pct",
            "type": "float",
            "default": 0.05,
            "constraints": {"min": 0.0, "max": 1.0},
            "unit": "ratio",
            "description": "SL percent from Rocket price (demo)",
        },
    ],
}
