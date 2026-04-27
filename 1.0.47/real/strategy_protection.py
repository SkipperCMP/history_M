from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from real.strategy_runtime import StrategyInstanceState


_PROTECTED_STATES = {
    "ACTIVE",
    "RESTORE_PENDING",
    "REPLACE_PENDING",
    "CONTROLLED_CLOSE",
}


@dataclass(frozen=True)
class StrategyProtectionDecision:
    status: str
    allowed: bool
    reason_code: str
    details: Dict[str, object]


def evaluate_strategy_protection(
    *,
    state: StrategyInstanceState,
    intent_action: str,
) -> StrategyProtectionDecision:
    action = str(intent_action or "").strip().upper()
    state_name = str(state.state or "").strip().upper()
    protective_orders_count = len(list(state.protective_orders or []))
    recovery = state.recovery

    details: Dict[str, object] = {
        "instance_id": str(state.instance_id),
        "strategy_id": str(state.strategy_id),
        "state": state_name,
        "intent_action": action,
        "protective_orders_count": protective_orders_count,
    }

    if action in {"MANAGE", "RESTORE", "REPLACE", "CLOSE", "CONTROLLED_CLOSE"}:
        if recovery is not None:
            details["reconcile_status"] = str(recovery.reconcile_status or "")
            details["safe_to_resume"] = bool(recovery.safe_to_resume)
            if not bool(recovery.safe_to_resume):
                return StrategyProtectionDecision(
                    status="BLOCKED",
                    allowed=False,
                    reason_code="RECOVERY_NOT_READY",
                    details=details,
                )

    if state_name in _PROTECTED_STATES and protective_orders_count == 0:
        return StrategyProtectionDecision(
            status="BLOCKED",
            allowed=False,
            reason_code="PROTECTIVE_PLAN_MISSING",
            details=details,
        )

    return StrategyProtectionDecision(
        status="OK",
        allowed=True,
        reason_code="OK",
        details=details,
    )