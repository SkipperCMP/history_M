from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from real.strategy_features import StrategyFeatureSet
from real.strategy_regime import StrategyRegimeAssessment


def _clamp01(value: float) -> float:
    return max(0.0, min(float(value), 1.0))


def _safe_float(value: Any) -> float:
    try:
        if value is None:
            return 0.0
        return float(value)
    except Exception:
        return 0.0


def _normalize_intelligence_score(value: Any) -> float:
    score = _safe_float(value)
    if score <= 0.0:
        return 0.0
    return _clamp01(score / 150.0)


@dataclass(frozen=True)
class StrategySignalCandidate:
    strategy_id: str
    signal_bias: str
    regime: str
    regime_confidence: float
    intelligence_rank: int | None
    intelligence_score: float
    selection_decision: str
    selection_reason_code: str
    signal_confidence: float
    signal_strength: float
    recommended_action: str
    reason_code: str

    def to_dict(self) -> Dict[str, float | int | str | None]:
        return {
            "strategy_id": self.strategy_id,
            "signal_bias": self.signal_bias,
            "regime": self.regime,
            "regime_confidence": float(round(self.regime_confidence, 8)),
            "intelligence_rank": None if self.intelligence_rank is None else int(self.intelligence_rank),
            "intelligence_score": float(round(self.intelligence_score, 8)),
            "selection_decision": self.selection_decision,
            "selection_reason_code": self.selection_reason_code,
            "signal_confidence": float(round(self.signal_confidence, 8)),
            "signal_strength": float(round(self.signal_strength, 8)),
            "recommended_action": self.recommended_action,
            "reason_code": self.reason_code,
        }


def score_strategy_signal_candidates(
    strategy_intelligence: Dict[str, Any],
    *,
    features: StrategyFeatureSet,
    regime: StrategyRegimeAssessment,
    top_n: int = 3,
) -> List[StrategySignalCandidate]:
    intelligence = dict(strategy_intelligence or {})
    top_rows = intelligence.get("top_strategies") or []
    if not isinstance(top_rows, list):
        top_rows = []

    decisions_rows = intelligence.get("selection_decisions") or []
    if not isinstance(decisions_rows, list):
        decisions_rows = []

    decision_by_strategy: Dict[str, Dict[str, Any]] = {}
    for item in decisions_rows:
        if not isinstance(item, dict):
            continue
        strategy_id = str(item.get("strategy_id") or "").strip()
        if strategy_id:
            decision_by_strategy[strategy_id] = dict(item)

    candidates: List[StrategySignalCandidate] = []
    for item in top_rows[: max(int(top_n), 0)]:
        if not isinstance(item, dict):
            continue

        strategy_id = str(item.get("strategy_id") or "").strip()
        if not strategy_id:
            continue

        intelligence_rank = item.get("rank")
        intelligence_score = _safe_float(item.get("score"))
        selection = decision_by_strategy.get(strategy_id) or {}
        selection_decision = str(selection.get("decision") or "NONE")
        selection_reason_code = str(selection.get("reason_code") or "NONE")

        if regime.regime == "UNSAFE":
            signal_bias = "BLOCKED"
            recommended_action = "HOLD"
            reason_code = "UNSAFE_REGIME_GATE"
        elif regime.regime == "UNKNOWN":
            signal_bias = "NEUTRAL"
            recommended_action = "WAIT"
            reason_code = "REGIME_UNKNOWN"
        elif regime.regime == "TREND_UP":
            signal_bias = "LONG_BIAS"
            recommended_action = "PRIORITIZE_REVIEW"
            reason_code = "TREND_UP_SIGNAL"
        elif regime.regime == "TREND_DOWN":
            signal_bias = "DEFENSIVE"
            recommended_action = "DEPRIORITIZE"
            reason_code = "TREND_DOWN_SIGNAL"
        else:
            signal_bias = "WATCH"
            recommended_action = "WATCHLIST"
            reason_code = "RANGE_SIGNAL"

        if selection_decision == "BLOCK":
            recommended_action = "HOLD"
            reason_code = "SELECTION_BLOCKED"

        intelligence_conf = _normalize_intelligence_score(intelligence_score)
        selection_adj = 0.10 if selection_decision == "ALLOW" else (-0.20 if selection_decision == "BLOCK" else 0.0)
        signal_confidence = _clamp01((float(regime.confidence) * 0.60) + (intelligence_conf * 0.40) + selection_adj)

        if signal_bias == "LONG_BIAS":
            strength_multiplier = 1.0
        elif signal_bias == "WATCH":
            strength_multiplier = 0.70
        elif signal_bias == "DEFENSIVE":
            strength_multiplier = 0.30
        else:
            strength_multiplier = 0.0

        signal_strength = _clamp01(signal_confidence * strength_multiplier)

        candidates.append(
            StrategySignalCandidate(
                strategy_id=strategy_id,
                signal_bias=signal_bias,
                regime=regime.regime,
                regime_confidence=float(regime.confidence),
                intelligence_rank=(None if intelligence_rank is None else int(intelligence_rank)),
                intelligence_score=float(intelligence_score),
                selection_decision=selection_decision,
                selection_reason_code=selection_reason_code,
                signal_confidence=signal_confidence,
                signal_strength=signal_strength,
                recommended_action=recommended_action,
                reason_code=reason_code,
            )
        )

    candidates.sort(
        key=lambda x: (
            -float(x.signal_strength),
            -float(x.signal_confidence),
            str(x.strategy_id),
        )
    )
    return candidates