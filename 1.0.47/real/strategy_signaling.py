from __future__ import annotations

from typing import Any, Dict

from real.strategy_features import extract_strategy_features
from real.strategy_regime import assess_strategy_regime
from real.strategy_signal_scoring import score_strategy_signal_candidates


def build_strategy_signaling_surface(status: Dict[str, Any]) -> Dict[str, Any]:
    st = dict(status or {})
    features = extract_strategy_features(st)
    regime = assess_strategy_regime(features)

    intelligence = st.get("strategy_intelligence") or {}
    if not isinstance(intelligence, dict):
        intelligence = {}

    signals = score_strategy_signal_candidates(
        intelligence,
        features=features,
        regime=regime,
        top_n=3,
    )
    top_signal = signals[0].to_dict() if signals else None

    if features.strategy_intelligence_status == "EMPTY" and features.market_status == "EMPTY":
        return {
            "version": 1,
            "status": "EMPTY",
            "signal_generation_mode": "DETERMINISTIC_FOUNDATION_V1",
            "feature_snapshot": features.to_dict(),
            "regime": regime.to_dict(),
            "signals": [],
            "top_signal": None,
            "primary_reason_code": "NO_SIGNALING_INPUTS",
            "recommended_operator_action": "Wait for market observations and persisted strategy outcomes before trusting strategy signaling.",
            "summary": "Strategy signaling unavailable because market and strategy intelligence inputs are empty.",
            "sources_checked": [
                "market_chart_surface",
                "strategy_intelligence",
                "monitoring_state",
                "real_strategy_operator_mode",
                "real_strategy_instances",
            ],
        }

    if regime.regime == "UNSAFE":
        status_value = "BLOCKED"
    elif signals:
        status_value = "READY"
    else:
        status_value = "PARTIAL"

    recommended_map = {
        "PRIORITIZE_REVIEW": "Review the top-ranked strategy under the current regime before enabling execution.",
        "WATCHLIST": "Keep the current strategy set on watchlist until the regime improves.",
        "DEPRIORITIZE": "Deprioritize long-biased strategy starts while the market regime trends downward.",
        "WAIT": "Wait for clearer regime confirmation before trusting strategy signaling.",
        "HOLD": "Hold new strategy starts because the current regime or selection gate blocks signaling.",
    }

    if top_signal is None:
        primary_reason_code = str(regime.reason_code)
        recommended_operator_action = "Review strategy intelligence and market diagnostics before trusting strategy signaling."
        summary = f"regime={regime.regime} no_strategy_signal_generated"
    else:
        primary_reason_code = str(top_signal.get("reason_code") or regime.reason_code)
        recommended_operator_action = recommended_map.get(
            str(top_signal.get("recommended_action") or ""),
            "Review strategy signaling diagnostics before acting.",
        )
        summary = (
            f"regime={regime.regime} "
            f"top_strategy={top_signal.get('strategy_id', '-')} "
            f"bias={top_signal.get('signal_bias', '-')} "
            f"action={top_signal.get('recommended_action', '-')} "
            f"confidence={top_signal.get('signal_confidence', 0.0)}"
        )

    return {
        "version": 1,
        "status": status_value,
        "signal_generation_mode": "DETERMINISTIC_FOUNDATION_V1",
        "feature_snapshot": features.to_dict(),
        "regime": regime.to_dict(),
        "signals": [item.to_dict() for item in signals],
        "top_signal": top_signal,
        "primary_reason_code": primary_reason_code,
        "recommended_operator_action": recommended_operator_action,
        "summary": summary,
        "sources_checked": [
            "market_chart_surface",
            "strategy_intelligence",
            "monitoring_state",
            "real_strategy_operator_mode",
            "real_strategy_instances",
        ],
    }