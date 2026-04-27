from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Any, Literal, Optional, List

Initiator = Literal["human", "system"]

@dataclass(frozen=True)
class ExecutionRequest:
    ts_utc: str
    command_id: str
    initiator: Initiator
    action: str
    params: Dict[str, Any]
    reason_code: str

@dataclass(frozen=True)
class ExecutionResult:
    allowed: bool
    status: str
    reason_code: str
    details: Dict[str, Any]
    correlation_id: Optional[str] = None


class RealExecutorReasonCode(str, Enum):
    """
    Canonical reason codes for real.executor.

    0.5.x: observability-only
    0.6.0: skeleton (gated)
    """
    PANIC_STOP_ACTIVE = "PANIC_STOP_ACTIVE"
    SAFE_MODE_OBSERVABILITY_ONLY = "SAFE_MODE_OBSERVABILITY_ONLY"
    REAL_NOT_IMPLEMENTED = "REAL_NOT_IMPLEMENTED"
    REAL_INTERNAL_UNKNOWN_REASON_CODE = "REAL_INTERNAL_UNKNOWN_REASON_CODE"

    # 0.6.0 — Skeleton gating
    REAL_MODE_DISABLED = "REAL_MODE_DISABLED"
    REAL_ARMING_REQUIRED = "REAL_ARMING_REQUIRED"
    REAL_MANUAL_CONFIRM_REQUIRED = "REAL_MANUAL_CONFIRM_REQUIRED"

    # 0.7.11 — deterministic execution-permit token (runtime/execute/<intent_id>.json)
    REAL_EXECUTE_TOKEN_REQUIRED = "REAL_EXECUTE_TOKEN_REQUIRED"
    REAL_RECONCILE_REQUIRED = "REAL_RECONCILE_REQUIRED"
    REAL_OWNERSHIP_REQUIRED = "REAL_OWNERSHIP_REQUIRED"

    REAL_POLICY_DENIED = "REAL_POLICY_DENIED"
    REAL_RISK_REASON_UNKNOWN = "REAL_RISK_REASON_UNKNOWN"
    REAL_RISK_DENIED = "REAL_RISK_DENIED"
    REAL_ORDER_PAYLOAD_INVALID = "REAL_ORDER_PAYLOAD_INVALID"
    REAL_EXCHANGE_CONFIG_MISSING = "REAL_EXCHANGE_CONFIG_MISSING"
    REAL_EXCHANGE_SUBMIT_FAILED = "REAL_EXCHANGE_SUBMIT_FAILED"
    REAL_SKELETON_ACCEPTED = "REAL_SKELETON_ACCEPTED"
    REAL_LIVE_ORDER_SUBMITTED = "REAL_LIVE_ORDER_SUBMITTED"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_
        
        
# --- Risk limits contract (0.5.x; contract + diagnostics only) ----------------

RISK_LIMITS_CONTRACT_VERSION: int = 1

# Minimal, execution-agnostic risk limits spec.
# Values are DEFAULTS for diagnostics; enforcement is out of scope for 0.5.x.
RISK_LIMITS_CONTRACT_V1 = [
    {
        "id": "MAX_ORDERS_PER_MINUTE",
        "kind": "rate",
        "unit": "orders/min",
        "default": 6,
        "description": "Upper bound for order submissions (any venue) per minute.",
    },
    {
        "id": "MAX_NOTIONAL_PER_ORDER",
        "kind": "notional",
        "unit": "quote",
        "default": 100.0,
        "description": "Upper bound for notional per single order (quote currency).",
    },
    {
        "id": "MAX_POSITION_NOTIONAL",
        "kind": "exposure",
        "unit": "quote",
        "default": 250.0,
        "description": "Upper bound for total open position notional (quote currency).",
    },
    {
        "id": "MAX_DAILY_LOSS",
        "kind": "loss",
        "unit": "quote",
        "default": 50.0,
        "description": "Daily loss limit (quote currency).",
    },
    {
        "id": "MAX_MARKET_DATA_STALENESS_SEC",
        "kind": "data_staleness",
        "unit": "sec",
        "default": 3.0,
        "description": "Max acceptable staleness for market data timestamps.",
    },
    {
        "id": "MAX_FEED_LATENCY_MS",
        "kind": "latency",
        "unit": "ms",
        "default": 1500,
        "description": "Max acceptable feed latency (derived diagnostics).",
    },
]


RISK_REASON_CODE_REGISTRY_VERSION: int = 1

RISK_REASON_CODE_REGISTRY_V1: Dict[str, Dict[str, str]] = {
    "RISK_OK": {
        "decision": "ALLOW",
        "description": "Risk checks passed (contract-only in 0.5.x).",
    },
    "RISK_LIMIT_MAX_ORDERS_PER_MINUTE": {
        "decision": "DENY",
        "description": "Rate limit exceeded: MAX_ORDERS_PER_MINUTE.",
    },
    "RISK_LIMIT_MAX_NOTIONAL_PER_ORDER": {
        "decision": "DENY",
        "description": "Order notional exceeds MAX_NOTIONAL_PER_ORDER.",
    },
    "RISK_LIMIT_MAX_POSITION_NOTIONAL": {
        "decision": "DENY",
        "description": "Exposure exceeds MAX_POSITION_NOTIONAL.",
    },
    "RISK_LIMIT_MAX_DAILY_LOSS": {
        "decision": "DENY",
        "description": "Loss exceeds MAX_DAILY_LOSS.",
    },
    "RISK_DATA_STALE": {
        "decision": "DENY",
        "description": "Market data is stale beyond MAX_MARKET_DATA_STALENESS_SEC.",
    },
    "RISK_FEED_LATENCY_HIGH": {
        "decision": "DENY",
        "description": "Feed latency exceeds MAX_FEED_LATENCY_MS.",
    },
    "RISK_PRECHECK_CONTRACT_INVALID": {
        "decision": "DENY",
        "description": "Risk precheck contract is invalid (validation issues present).",
    },
    "RISK_INTERNAL_UNKNOWN_REASON_CODE": {
        "decision": "DENY",
        "description": "Internal error: produced an unregistered risk reason code.",
    },
}


def is_known_risk_reason_code(code: str) -> bool:
    return str(code) in RISK_REASON_CODE_REGISTRY_V1


def risk_reason_description(code: str) -> str:
    meta = RISK_REASON_CODE_REGISTRY_V1.get(str(code))
    if meta is None:
        return RISK_REASON_CODE_REGISTRY_V1["RISK_INTERNAL_UNKNOWN_REASON_CODE"]["description"]
    return meta.get("description", "")


def validate_risk_precheck_v1(payload: Any) -> List[Dict[str, str]]:
    """
    Diagnostics-only contract validation for risk_precheck (v0.5.8).

    Returns a deterministic list of issues (empty => valid).
    Validation is observability-only; SAFE MODE may treat invalid contract as a degradation signal (v0.5.9).
    """
    issues: List[Dict[str, str]] = []

    def _issue(path: str, code: str, message: str) -> None:
        issues.append({"path": str(path), "code": str(code), "message": str(message)})

    if not isinstance(payload, dict):
        _issue("risk_precheck", "RISK_PRECHECK_BAD_TYPE", "risk_precheck must be an object")
        return issues

    # version
    v = payload.get("version")
    if not (isinstance(v, int) and int(v) == 1):
        _issue("risk_precheck.version", "RISK_PRECHECK_BAD_VERSION", "risk_precheck.version must be 1")

    # ok
    ok = payload.get("ok")
    if not isinstance(ok, bool):
        _issue("risk_precheck.ok", "RISK_PRECHECK_BAD_OK", "risk_precheck.ok must be boolean")

    # violations
    violations = payload.get("violations")
    if not isinstance(violations, list):
        _issue("risk_precheck.violations", "RISK_PRECHECK_BAD_VIOLATIONS", "risk_precheck.violations must be a list")
        return issues

    # invariant: ok <-> violations empty
    if isinstance(ok, bool):
        if ok is True and len(violations) != 0:
            _issue("risk_precheck", "RISK_PRECHECK_OK_WITH_VIOLATIONS", "ok=true requires empty violations")
        if ok is False and len(violations) == 0:
            _issue("risk_precheck", "RISK_PRECHECK_NOT_OK_WITHOUT_VIOLATIONS", "ok=false requires non-empty violations")

    # validate items deterministically by index
    for i, it in enumerate(violations):
        pfx = f"risk_precheck.violations[{i}]"
        if not isinstance(it, dict):
            _issue(pfx, "RISK_PRECHECK_VIOLATION_BAD_TYPE", "violation must be an object")
            continue

        limit_id = it.get("limit_id")
        if not (isinstance(limit_id, str) and limit_id):
            _issue(f"{pfx}.limit_id", "RISK_PRECHECK_VIOLATION_BAD_LIMIT_ID", "limit_id must be non-empty string")

        reason_code = it.get("reason_code")
        if not (isinstance(reason_code, str) and reason_code):
            _issue(f"{pfx}.reason_code", "RISK_PRECHECK_VIOLATION_BAD_REASON_CODE", "reason_code must be non-empty string")
        else:
            if not is_known_risk_reason_code(str(reason_code)):
                _issue(f"{pfx}.reason_code", "RISK_PRECHECK_VIOLATION_UNKNOWN_REASON_CODE", "reason_code must be registered")

        measured = it.get("measured")
        if not isinstance(measured, (int, float)):
            _issue(f"{pfx}.measured", "RISK_PRECHECK_VIOLATION_BAD_MEASURED", "measured must be number")
        else:
            try:
                if float(measured) < 0:
                    _issue(f"{pfx}.measured", "RISK_PRECHECK_VIOLATION_NEGATIVE_MEASURED", "measured must be >= 0")
            except Exception:
                _issue(f"{pfx}.measured", "RISK_PRECHECK_VIOLATION_BAD_MEASURED", "measured must be number")

        threshold = it.get("threshold")
        if not isinstance(threshold, (int, float)):
            _issue(f"{pfx}.threshold", "RISK_PRECHECK_VIOLATION_BAD_THRESHOLD", "threshold must be number")
        else:
            try:
                if float(threshold) <= 0:
                    _issue(f"{pfx}.threshold", "RISK_PRECHECK_VIOLATION_NON_POSITIVE_THRESHOLD", "threshold must be > 0")
            except Exception:
                _issue(f"{pfx}.threshold", "RISK_PRECHECK_VIOLATION_BAD_THRESHOLD", "threshold must be number")

        unit = it.get("unit")
        if not (isinstance(unit, str) and unit):
            _issue(f"{pfx}.unit", "RISK_PRECHECK_VIOLATION_BAD_UNIT", "unit must be non-empty string")

    return issues