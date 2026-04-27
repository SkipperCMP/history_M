from __future__ import annotations

from contracts.policy import PolicyQuery
from policy.evaluator import evaluate
from real.gate import GateDecision


def evaluate_real_execute_gate(
    *,
    initiator: str,
    manual_confirm: bool,
    autotrade_enabled: bool,
    strategy_id: str,
) -> GateDecision:
    """
    0.7.29: REAL enforcement layer (refactor).
    1.0.3: bounded autotrade allow-path for the single REAL strategy.

    IMPORTANT:
    - This does NOT change deny-by-default semantics.
    - It only centralizes policy evaluation context for executor paths.
    """
    pres = evaluate(
        PolicyQuery(
            action="REAL_EXECUTE",
            initiator=str(initiator),
            context={
                "real_armed": True,
                "manual_confirm": bool(manual_confirm),
                "autotrade_enabled": bool(autotrade_enabled),
                "strategy_id": str(strategy_id),
            },
        )
    )

    if not pres.allowed:
        return GateDecision(
            allowed=False,
            reason_code="REAL_POLICY_DENIED",
            would_block=True,
            details={
                "policy_reason_code": pres.reason_code,
                "policy_details": dict(pres.details or {}),
            },
        )

    return GateDecision(
        allowed=True,
        reason_code="REAL_POLICY_ALLOWED",
        would_block=False,
        details=None,
    )