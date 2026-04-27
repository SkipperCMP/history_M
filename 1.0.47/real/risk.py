from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Optional

from contracts.real import is_known_risk_reason_code, risk_reason_description


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason_code: str
    details: Optional[Dict[str, Any]] = None


def evaluate_real_execution_risk_gate(*, risk_reason_code: str) -> RiskDecision:
    """
    0.9.3: REAL execution must pass an explicit risk gate.

    Rules:
    - Unknown risk reason codes are denied.
    - Only RISK_OK may pass to executor acceptance.
    - Any deny-level risk code blocks execution deterministically.
    """
    code = str(risk_reason_code or "").strip()

    if not is_known_risk_reason_code(code):
        return RiskDecision(
            allowed=False,
            reason_code="REAL_RISK_REASON_UNKNOWN",
            details={
                "risk_reason_code": code or "",
                "known": False,
                "message": "Risk reason code is not registered.",
            },
        )

    if code != "RISK_OK":
        return RiskDecision(
            allowed=False,
            reason_code="REAL_RISK_DENIED",
            details={
                "risk_reason_code": code,
                "known": True,
                "risk_reason_description": risk_reason_description(code),
            },
        )

    return RiskDecision(
        allowed=True,
        reason_code="RISK_OK",
        details={
            "risk_reason_code": "RISK_OK",
            "known": True,
            "risk_reason_description": risk_reason_description("RISK_OK"),
        },
    )