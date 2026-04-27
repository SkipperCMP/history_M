from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, Literal, Optional


PolicyDecisionKind = Literal["ALLOW", "DENY"]


# --- Capability Matrix v1 ---------------------------------------------------

# Canonical set of actions that Policy layer may reason about in 0.2.x.
# Any extension MUST be explicit and versioned.
CAPABILITY_MATRIX_V1: FrozenSet[str] = frozenset(
    {
        "READ_STATE",
        "READ_SNAPSHOT",
        "READ_TRACE_TAIL",
        "SIM_OPEN",
        "SIM_CLOSE",
        "SIM_TICK",
        "REAL_EXECUTE",  # still deny-by-default in 0.2.x unless explicitly allowed
    }
)

# --- Capability Matrix v2 (0.3.x) -------------------------------------------
#
# 0.3.0: Strategy Sandbox (SIM) introduces explicit strategy capability declaration.
# This does NOT grant permission to trade. Policy remains deny-by-default.
CAPABILITY_MATRIX_V2: FrozenSet[str] = frozenset(set(CAPABILITY_MATRIX_V1) | {"SIM_STRATEGY"})


@dataclass(frozen=True)
class PolicyQuery:
    """
    Canonical query into Policy layer.

    0.2.0: action MUST be one of CAPABILITY_MATRIX_V1.
    """
    action: str
    initiator: str = "system"
    context: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class PolicyDecision:
    """
    Canonical policy decision.

    Invariant: any DENY/ALLOW must be explainable via reason_code.
    """
    decision: PolicyDecisionKind
    reason_code: str
    details: Dict[str, Any]


# Backward-compatible alias kept for existing imports.
@dataclass(frozen=True)
class PolicyResult:
    allowed: bool
    reason_code: str
    details: Dict[str, Any]


def decision_to_result(d: PolicyDecision) -> PolicyResult:
    return PolicyResult(
        allowed=(d.decision == "ALLOW"),
        reason_code=d.reason_code,
        details=dict(d.details),
    )


def deny_unknown_action(action: str) -> PolicyDecision:
    return PolicyDecision(
        decision="DENY",
        reason_code="POLICY_UNKNOWN_ACTION",
        details={"action": action},
    )

def deny_by_default(action: str, initiator: str = "system", context: Optional[Dict[str, Any]] = None) -> PolicyDecision:
    return PolicyDecision(
        decision="DENY",
        reason_code="POLICY_DENY_BY_DEFAULT",
        details={
            "action": action,
            "initiator": initiator,
            "context_keys": sorted(list((context or {}).keys())),
        },
    )

def deny_safe_hard_lock(action: str, initiator: str = "system", context: Optional[Dict[str, Any]] = None) -> PolicyDecision:
    return PolicyDecision(
        decision="DENY",
        reason_code="SAFE_HARD_LOCK",
        details={
            "action": action,
            "initiator": initiator,
            "context_keys": sorted(list((context or {}).keys())),
        },
    )

def allow_read_only(action: str, initiator: str = "system") -> PolicyDecision:
    return PolicyDecision(
        decision="ALLOW",
        reason_code="POLICY_ALLOW_READ_ONLY",
        details={
            "action": action,
            "initiator": initiator,
        },
    )

def allow_real_execute_armed(action: str, initiator: str = "system") -> PolicyDecision:
    """
    0.6.0: Explicit allow for REAL execution ONLY in armed + manual-confirm path.

    This is a narrow allow-rule to preserve deny-by-default:
    - action must be REAL_EXECUTE
    - initiator must be "human" (operator boundary)
    - arming + manual_confirm are checked in policy.evaluator via query context
    """
    return PolicyDecision(
        decision="ALLOW",
        reason_code="POLICY_ALLOW_REAL_ARMED",
        details={
            "action": action,
            "initiator": initiator,
        },
    )


def allow_real_execute_autotrade(action: str, initiator: str = "system") -> PolicyDecision:
    """
    1.0.3: Explicit allow for bounded REAL autotrade.

    Narrow allow-rule:
    - action must be REAL_EXECUTE
    - initiator must be "system"
    - arming + autotrade flag + allowed strategy are checked in policy.evaluator
    """
    return PolicyDecision(
        decision="ALLOW",
        reason_code="POLICY_ALLOW_REAL_AUTOTRADE",
        details={
            "action": action,
            "initiator": initiator,
        },
    )

# --- ReasonCode Registry v1 --------------------------------------------------
#
# Policy layer MUST emit only registered reason codes.
# This enables:
# - stable diagnostics & explainability (human-readable mapping)
# - trace tail interpretation
# - snapshot.status enrichment without importing policy into UI/core
#
# Any extension MUST be explicit and versioned (0.2.x: only v1).

POLICY_REASON_CODE_REGISTRY_VERSION: int = 1

POLICY_REASON_CODE_REGISTRY_V1: Dict[str, Dict[str, str]] = {
    # Unknown/invalid queries
    "POLICY_UNKNOWN_ACTION": {
        "decision": "DENY",
        "description": "Action is not in CAPABILITY_MATRIX_V1.",
    },
    # Default deny rule
    "POLICY_DENY_BY_DEFAULT": {
        "decision": "DENY",
        "description": "Known action without explicit allow (deny-by-default).",
    },
    # Safety hard lock (global deny signal)
    "SAFE_HARD_LOCK": {
        "decision": "DENY",
        "description": "SAFE MODE hard lock: deny all non read-only actions.",
    },
    # Explicit allow for read-only observability/explainability actions
    "POLICY_ALLOW_READ_ONLY": {
        "decision": "ALLOW",
        "description": "Explicit allow for read-only actions (snapshot / trace tail).",
    },
    "POLICY_ALLOW_REAL_ARMED": {
        "decision": "ALLOW",
        "description": "Explicit allow for REAL_EXECUTE only when armed + manual-confirm (operator boundary).",
    },
    "POLICY_ALLOW_REAL_AUTOTRADE": {
        "decision": "ALLOW",
        "description": "Explicit allow for REAL_EXECUTE only when armed + bounded autotrade is enabled for the single allowed REAL strategy.",
    },
    # Safety net for unexpected internal states (should not normally occur)
    "POLICY_INTERNAL_UNKNOWN_REASON_CODE": {
        "decision": "DENY",
        "description": "Internal error: produced an unregistered reason code.",
    },
}

def is_known_policy_reason_code(code: str) -> bool:
    return str(code) in POLICY_REASON_CODE_REGISTRY_V1

def policy_reason_description(code: str) -> str:
    meta = POLICY_REASON_CODE_REGISTRY_V1.get(str(code))
    if meta is None:
        return POLICY_REASON_CODE_REGISTRY_V1["POLICY_INTERNAL_UNKNOWN_REASON_CODE"]["description"]
    return meta.get("description", "")
