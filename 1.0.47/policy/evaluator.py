from __future__ import annotations

from typing import Any, Dict, Optional, Union

from contracts.policy import (
    CAPABILITY_MATRIX_V2,
    POLICY_REASON_CODE_REGISTRY_V1,
    PolicyDecision,
    PolicyQuery,
    PolicyResult,
    allow_read_only,
    decision_to_result,
    deny_by_default,
    deny_safe_hard_lock,
    deny_unknown_action,
    is_known_policy_reason_code,
)
from policy.trace.trace_store import TraceStore


def _is_real_armed_manual_confirm(context: Optional[Dict[str, Any]]) -> bool:
    """
    0.6.0: Narrow allow-signal for REAL execution.

    Canonical minimal context:
    - context["real_armed"] == True
    - context["manual_confirm"] == True
    """
    if not context:
        return False
    return bool(context.get("real_armed")) and bool(context.get("manual_confirm"))


def _is_real_bounded_autotrade(context: Optional[Dict[str, Any]]) -> bool:
    """
    1.0.3: Narrow allow-signal for bounded REAL autotrade.

    Canonical minimal context:
    - context["real_armed"] == True
    - context["autotrade_enabled"] == True
    - context["strategy_id"] == "rocket_2_anchors"
    """
    if not context:
        return False
    return (
        bool(context.get("real_armed"))
        and bool(context.get("autotrade_enabled"))
        and str(context.get("strategy_id", "")) == "rocket_2_anchors"
    )
    
    
def _is_safe_hard_lock(context: Optional[Dict[str, Any]]) -> bool:
    """
    0.2.14: Policy support for SAFE MODE signals (read-only, via query context).

    Canonical signal (minimal):
    - context["safe_mode"] == "HARD_LOCK"
    """
    if not context:
        return False
    return str(context.get("safe_mode", "")).upper() == "HARD_LOCK"


def evaluate(action_or_query: Union[str, PolicyQuery], trace: Optional[TraceStore] = None) -> PolicyResult:
    """
    0.2.0: Capability Matrix v1 + deny-by-default.

    - Unknown action -> DENY (POLICY_UNKNOWN_ACTION)
    - Known action without explicit allow -> DENY (POLICY_DENY_BY_DEFAULT)
    """
    if isinstance(action_or_query, PolicyQuery):
        q = action_or_query
        action = q.action
        initiator = q.initiator
        context = q.context
    else:
        action = str(action_or_query)
        initiator = "system"
        context = None

    # 0.2.14: Decision priority resolver:
    # UnknownAction > SafeHardLock > ExplicitAllow(read-only) > DefaultDeny
    if action not in CAPABILITY_MATRIX_V2:
        decision = deny_unknown_action(action=action)
    elif _is_safe_hard_lock(context) and action not in ("READ_SNAPSHOT", "READ_TRACE_TAIL"):
        decision = deny_safe_hard_lock(action=action, initiator=initiator, context=context)
    elif action in ("READ_SNAPSHOT", "READ_TRACE_TAIL"):
        # 0.2.3: explicit allow for read-only observability/explain
        decision = allow_read_only(action=action, initiator=initiator)
    elif action == "REAL_EXECUTE" and initiator == "human" and _is_real_armed_manual_confirm(context):
        # 0.6.0: explicit allow ONLY for armed + manual-confirm path (operator boundary)
        from contracts.policy import allow_real_execute_armed
        decision = allow_real_execute_armed(action=action, initiator=initiator)
    elif action == "REAL_EXECUTE" and initiator == "system" and _is_real_bounded_autotrade(context):
        # 1.0.3: explicit allow ONLY for bounded autotrade of the single allowed REAL strategy
        from contracts.policy import allow_real_execute_autotrade
        decision = allow_real_execute_autotrade(action=action, initiator=initiator)
    else:
        decision = deny_by_default(action=action, initiator=initiator, context=context)

    if not is_known_policy_reason_code(decision.reason_code):
        decision = PolicyDecision(
            decision="DENY",
            reason_code="POLICY_INTERNAL_UNKNOWN_REASON_CODE",
            details={
                "produced_reason_code": str(decision.reason_code),
                **dict(decision.details or {}),
            },
        )

    if trace is not None:
        trace.add(
            {
                "action": action,
                "initiator": initiator,
                "decision": decision.decision,
                "reason_code": decision.reason_code,
            }
        )

    return decision_to_result(decision)

