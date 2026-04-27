from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from real.strategy_features import StrategyFeatureSet


def _clamp01(value: float) -> float:
    return max(0.0, min(float(value), 1.0))


@dataclass(frozen=True)
class StrategyRegimeAssessment:
    regime: str
    confidence: float
    reason_code: str
    summary: str

    def to_dict(self) -> Dict[str, float | str]:
        return {
            "regime": self.regime,
            "confidence": float(round(self.confidence, 8)),
            "reason_code": self.reason_code,
            "summary": self.summary,
        }


def assess_strategy_regime(features: StrategyFeatureSet) -> StrategyRegimeAssessment:
    safe_mode_status = str(features.safe_mode_status or "UNKNOWN")
    monitoring_status = str(features.monitoring_status or "UNKNOWN")
    market_status = str(features.market_status or "EMPTY")
    market_trend = str(features.market_trend or "UNKNOWN")

    if safe_mode_status not in {"NORMAL", "OK"}:
        return StrategyRegimeAssessment(
            regime="UNSAFE",
            confidence=0.0,
            reason_code="SAFE_MODE_DEGRADED",
            summary="Strategy regime blocked because SAFE MODE is not NORMAL.",
        )

    if monitoring_status not in {"READY", "OK", "NORMAL"}:
        return StrategyRegimeAssessment(
            regime="UNSAFE",
            confidence=0.0,
            reason_code="MONITORING_NOT_READY",
            summary="Strategy regime blocked because monitoring is not ready.",
        )

    if market_status == "EMPTY" or int(features.points_count) < 2:
        return StrategyRegimeAssessment(
            regime="UNKNOWN",
            confidence=0.0,
            reason_code="NO_MARKET_FEATURES",
            summary="Strategy regime is unknown because market observations are insufficient.",
        )

    ret = abs(float(features.price_return_pct))
    spread = abs(float(features.price_range_pct))

    if market_trend == "UP":
        confidence = _clamp01(0.45 + min(ret * 20.0, 0.35) + min(spread * 5.0, 0.20))
        return StrategyRegimeAssessment(
            regime="TREND_UP",
            confidence=confidence,
            reason_code="TREND_UP_CONFIRMED",
            summary="Market features indicate an upward trend regime.",
        )

    if market_trend == "DOWN":
        confidence = _clamp01(0.45 + min(ret * 20.0, 0.35) + min(spread * 5.0, 0.20))
        return StrategyRegimeAssessment(
            regime="TREND_DOWN",
            confidence=confidence,
            reason_code="TREND_DOWN_CONFIRMED",
            summary="Market features indicate a downward trend regime.",
        )

    if market_trend == "FLAT" or ret <= 0.002:
        confidence = _clamp01(0.40 + min(max(0.0, 0.02 - spread) * 10.0, 0.35) + min(int(features.points_count) * 0.03, 0.20))
        return StrategyRegimeAssessment(
            regime="RANGE",
            confidence=confidence,
            reason_code="RANGE_CONFIRMED",
            summary="Market features indicate a range/flat regime.",
        )

    return StrategyRegimeAssessment(
        regime="UNKNOWN",
        confidence=0.25,
        reason_code="REGIME_INCONCLUSIVE",
        summary="Market features are present but regime remains inconclusive.",
    )