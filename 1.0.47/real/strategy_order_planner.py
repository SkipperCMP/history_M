from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from real.strategy_sizing import StrategySizingPlan, StrategySymbolFilters, plan_weighted_entry


@dataclass(frozen=True)
class StrategyOrderPlanningInput:
    total_quote: float
    reserve_quote: float
    target_weights: Dict[str, float]
    symbol_by_leg: Dict[str, str]
    price_by_symbol: Dict[str, float]
    filters_by_symbol: Dict[str, StrategySymbolFilters]


def plan_strategy_entry_bundle(payload: StrategyOrderPlanningInput) -> StrategySizingPlan:
    return plan_weighted_entry(
        total_quote=payload.total_quote,
        reserve_quote=payload.reserve_quote,
        target_weights=dict(payload.target_weights or {}),
        symbol_by_leg=dict(payload.symbol_by_leg or {}),
        price_by_symbol=dict(payload.price_by_symbol or {}),
        filters_by_symbol=dict(payload.filters_by_symbol or {}),
    )