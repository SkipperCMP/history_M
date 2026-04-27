from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


def _safe_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except Exception:
        return None


def _pct_change(first_value: float | None, last_value: float | None) -> float:
    if first_value is None or last_value is None:
        return 0.0
    if first_value == 0.0:
        return 0.0
    return (float(last_value) - float(first_value)) / abs(float(first_value))


@dataclass(frozen=True)
class StrategyFeatureSet:
    market_status: str
    market_symbol: str
    market_timeframe: str
    market_trend: str
    points_count: int
    latest_price: float | None
    latest_close: float | None
    price_return_pct: float
    price_range_pct: float
    strategy_intelligence_status: str
    top_strategy_id: str
    top_strategy_score: float
    strategies_count: int
    active_instances_count: int
    monitoring_status: str
    safe_mode_status: str
    real_operator_mode: str

    def to_dict(self) -> Dict[str, float | int | str | None]:
        return {
            "market_status": self.market_status,
            "market_symbol": self.market_symbol,
            "market_timeframe": self.market_timeframe,
            "market_trend": self.market_trend,
            "points_count": int(self.points_count),
            "latest_price": None if self.latest_price is None else float(round(self.latest_price, 8)),
            "latest_close": None if self.latest_close is None else float(round(self.latest_close, 8)),
            "price_return_pct": float(round(self.price_return_pct, 8)),
            "price_range_pct": float(round(self.price_range_pct, 8)),
            "strategy_intelligence_status": self.strategy_intelligence_status,
            "top_strategy_id": self.top_strategy_id,
            "top_strategy_score": float(round(self.top_strategy_score, 8)),
            "strategies_count": int(self.strategies_count),
            "active_instances_count": int(self.active_instances_count),
            "monitoring_status": self.monitoring_status,
            "safe_mode_status": self.safe_mode_status,
            "real_operator_mode": self.real_operator_mode,
        }


def extract_strategy_features(status: Dict[str, Any]) -> StrategyFeatureSet:
    st = dict(status or {})

    market = st.get("market_chart_surface") or {}
    if not isinstance(market, dict):
        market = {}

    strategy_intelligence = st.get("strategy_intelligence") or {}
    if not isinstance(strategy_intelligence, dict):
        strategy_intelligence = {}

    instances = st.get("real_strategy_instances") or {}
    if not isinstance(instances, dict):
        instances = {}

    monitoring = st.get("monitoring_state") or {}
    if not isinstance(monitoring, dict):
        monitoring = {}

    operator_mode = st.get("real_strategy_operator_mode") or {}
    if not isinstance(operator_mode, dict):
        operator_mode = {}

    points = market.get("points") or []
    if not isinstance(points, list):
        points = []

    closes: list[float] = []
    for item in points:
        if not isinstance(item, dict):
            continue
        close = _safe_float(item.get("close"))
        if close is not None:
            closes.append(close)

    latest_price = _safe_float(market.get("latest_price"))
    latest_close = _safe_float(market.get("latest_close"))
    first_close = closes[0] if closes else latest_close
    last_close = closes[-1] if closes else latest_close

    if closes:
        lo = min(closes)
        hi = max(closes)
        price_range_pct = _pct_change(lo, hi)
    else:
        price_range_pct = 0.0

    top_rows = strategy_intelligence.get("top_strategies") or []
    if not isinstance(top_rows, list):
        top_rows = []

    top_first = top_rows[0] if top_rows and isinstance(top_rows[0], dict) else {}
    top_strategy_id = str(top_first.get("strategy_id") or "")
    top_strategy_score = _safe_float(top_first.get("score")) or 0.0

    instances_count = instances.get("instances_count")
    if instances_count is None:
        items = instances.get("items") or []
        instances_count = len(items) if isinstance(items, list) else 0

    return StrategyFeatureSet(
        market_status=str(market.get("status") or "EMPTY"),
        market_symbol=str(market.get("symbol") or ""),
        market_timeframe=str(market.get("timeframe") or ""),
        market_trend=str(market.get("trend") or "UNKNOWN"),
        points_count=int(market.get("points_count") or len(points) or 0),
        latest_price=latest_price,
        latest_close=latest_close,
        price_return_pct=_pct_change(first_close, last_close),
        price_range_pct=float(price_range_pct),
        strategy_intelligence_status=str(strategy_intelligence.get("status") or "EMPTY"),
        top_strategy_id=top_strategy_id,
        top_strategy_score=float(top_strategy_score),
        strategies_count=int(strategy_intelligence.get("strategies_count") or 0),
        active_instances_count=int(instances_count or 0),
        monitoring_status=str(monitoring.get("status") or "UNKNOWN"),
        safe_mode_status=str(st.get("safe_mode_status") or "UNKNOWN"),
        real_operator_mode=str(operator_mode.get("status") or "UNKNOWN"),
    )