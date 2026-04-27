from __future__ import annotations

import argparse
import hashlib
import os
import datetime
import json
import time

from contracts.snapshots import CoreSnapshot
from contracts.state import CoreState
from contracts.events import (
    BootMode,
    Event,
    EventType,
    SnapshotBuiltReasonCode,
    SnapshotKind,
    SnapshotVersion,
    SystemBootReasonCode,
    SystemCorrelationId,
)
from contracts.policy import (
    POLICY_REASON_CODE_REGISTRY_V1,
    POLICY_REASON_CODE_REGISTRY_VERSION,
    PolicyQuery,
)
from contracts.real import (
    RISK_LIMITS_CONTRACT_V1,
    RISK_LIMITS_CONTRACT_VERSION,
    RISK_REASON_CODE_REGISTRY_V1,
    RISK_REASON_CODE_REGISTRY_VERSION,
    validate_risk_precheck_v1,
)
from policy.evaluator import evaluate
from policy.trace.trace_store import TraceStore
from core.health.live_consistency_checker import run_live_consistency_check_v1
from real.adapters.binance_spot import BinanceSpotAdapter, BinanceSpotConfig
from real.manual_confirm import is_intent_confirmed
from real.manual_execute import is_intent_execution_permitted
from real.strategy_allocator import list_reservations, reserved_capital
from real.strategy_outcomes import list_outcome_records
from real.strategy_ranking import rank_strategies
from real.strategy_scoring import score_all_strategies
from real.strategy_selection import select_strategies
from real.strategy_state_store import list_instance_states

try:
    from bootstrap.wiring import _load_local_env_file, build_core_services
except ModuleNotFoundError:
    # Canonical invocation is module mode:
    #   python -m scripts.build_snapshot
    if __name__ == "__main__":
        print("Run this as a module from project root:")
        print("  python -m scripts.build_snapshot")
        raise SystemExit(2)
    raise


def _runtime_root_hash(runtime_root: str) -> str:
    norm = os.path.normcase(os.path.abspath(runtime_root)).replace("\\", "/")
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def _env_truthy(name: str, default: str = "") -> bool:
    v = os.environ.get(name, default)
    v = str(v).strip().lower()
    return v in {"1", "true", "yes", "on"}


def _build_real_intent_chain_status(events: list[Event]) -> dict:
    """
    0.7.9: Explain chain for REAL actions (snapshot-only; read-only).
    Builds a compact, explain-friendly lifecycle chain from events log.

    Contract:
      real_intent_chain:
        version: int
        status: EMPTY | OK
        intent_id: str | None
        steps: list[dict]
    """
    types = {
        EventType.REAL_INTENT_CREATED.value,
        EventType.REAL_INTENT_EVALUATED.value,
        EventType.REAL_INTENT_CONFIRMED.value,
        EventType.REAL_EXECUTION_REQUESTED.value,
        EventType.REAL_EXECUTION_DECIDED.value,
    }

    # pick last observed intent_id from relevant events
    target_intent_id: str | None = None
    for e in reversed(events or []):
        if not isinstance(e, Event):
            continue
        if str(e.type) not in types:
            continue
        p = e.payload or {}
        if isinstance(p, dict):
            iid = p.get("intent_id")
            if isinstance(iid, str) and iid:
                target_intent_id = iid
                break

    if target_intent_id is None:
        return {"version": 1, "status": "EMPTY", "intent_id": None, "steps": []}

    # collect chain events for that intent_id in chronological order
    chain: list[Event] = []
    for e in events or []:
        if not isinstance(e, Event):
            continue
        if str(e.type) not in types:
            continue
        p = e.payload or {}
        if not isinstance(p, dict):
            continue
        if p.get("intent_id") != target_intent_id:
            continue
        chain.append(e)

    steps: list[dict] = []
    for e in chain:
        p = e.payload or {}
        if not isinstance(p, dict):
            p = {}

        note = None
        if e.type == EventType.REAL_INTENT_EVALUATED.value:
            note = f"stage={p.get('stage')} allowed={p.get('allowed')} policy_allowed={p.get('policy_allowed')} safe_mode={p.get('safe_mode')} armed={p.get('armed')} manual_confirm={p.get('manual_confirm')}"
        elif e.type == EventType.REAL_INTENT_CONFIRMED.value:
            note = f"manual_confirm_source={p.get('manual_confirm_source')}"
        elif e.type == EventType.REAL_EXECUTION_REQUESTED.value:
            note = f"action={p.get('action')} initiator={p.get('initiator')}"
        elif e.type == EventType.REAL_EXECUTION_DECIDED.value:
            note = f"allowed={p.get('allowed')} status={p.get('status')}"

        steps.append(
            {
                "ts_utc": str(e.ts_utc),
                "type": str(e.type),
                "reason_code": str(e.reason_code),
                "note": note,
            }
        )

    return {"version": 1, "status": "OK", "intent_id": str(target_intent_id), "steps": steps}


def _build_real_execution_attempt_status(events: list[Event], real_intent_chain: dict) -> dict:
    """
    0.7.27: Compact status for the last REAL execution attempt (snapshot-only; read-only).

    Derived from events log (REAL_EXECUTION_REQUESTED / REAL_EXECUTION_DECIDED).

    Contract:
      real_execution_attempt:
        version: int
        status: NONE | DECIDED
        ts_utc: str | None
        intent_id: str | None
        command_id: str | None
        allowed: bool | None
        decision: ALLOW | DENY | n/a
        reason_code: str | n/a
        details: dict
    """
    # Prefer the latest intent_id from intent_chain, if present.
    target_intent_id: str | None = None
    if isinstance(real_intent_chain, dict) and str(real_intent_chain.get("status")) == "OK":
        iid = real_intent_chain.get("intent_id")
        if isinstance(iid, str) and iid:
            target_intent_id = iid

    decided_type = EventType.REAL_EXECUTION_DECIDED.value

    # Find last DECIDED (prefer matching target_intent_id if we have one).
    chosen: Event | None = None
    for e in reversed(events or []):
        if not isinstance(e, Event):
            continue
        if str(e.type) != decided_type:
            continue
        p = e.payload or {}
        if not isinstance(p, dict):
            p = {}
        if target_intent_id is not None and p.get("intent_id") != target_intent_id:
            continue
        chosen = e
        break

    # Fallback: any last DECIDED if no matching intent_id was found.
    if chosen is None and target_intent_id is not None:
        for e in reversed(events or []):
            if not isinstance(e, Event):
                continue
            if str(e.type) != decided_type:
                continue
            chosen = e
            break

    if chosen is None:
        return {
            "version": 1,
            "status": "NONE",
            "ts_utc": None,
            "intent_id": None,
            "command_id": None,
            "allowed": None,
            "decision": "n/a",
            "reason_code": "n/a",
            "details": {},
        }

    p = chosen.payload or {}
    if not isinstance(p, dict):
        p = {}

    allowed = p.get("allowed")
    if not isinstance(allowed, bool):
        allowed = None

    decision = "n/a"
    if allowed is True:
        decision = "ALLOW"
    elif allowed is False:
        decision = "DENY"

    details = p.get("details") or {}
    if not isinstance(details, dict):
        details = {}

    return {
        "version": 1,
        "status": "DECIDED",
        "ts_utc": str(chosen.ts_utc),
        "intent_id": str(p.get("intent_id")) if isinstance(p.get("intent_id"), str) else None,
        "command_id": str(p.get("command_id")) if isinstance(p.get("command_id"), str) else None,
        "allowed": allowed,
        "decision": decision,
        "reason_code": str(chosen.reason_code),
        "details": dict(details),
    }


def _build_real_operator_gate_status(*, runtime_root: str, real_intent_chain: dict, real_safety_summary: dict) -> dict:
    """
    0.7.22: Operator readiness surface (snapshot-only; read-only).

    Contract:
      real_operator_gate:
        version: int
        schema_version: int
        ready: bool
        summary: str
        actions: list[dict]
        armed: bool
        safe_mode: bool
        panic_stop: bool
        real_mode: str
        intent_id: str | None
        confirm:
          status: EMPTY | READY | NEED_CONFIRM
          source: str | None
          details: dict
        blockers:
          - code: str
            severity: INFO | WARN | BLOCK
            details: dict
    """
    armed = _env_truthy("MB_REAL_ARMED", default="0")
    safe_mode = _env_truthy("MB_REAL_SAFE_MODE", default="1")
    panic_stop = _env_truthy("MB_PANIC_STOP", default="0")
    real_mode = str(os.environ.get("MB_REAL_MODE", "")).strip().lower()

    intent_id: str | None = None
    if isinstance(real_intent_chain, dict) and str(real_intent_chain.get("status")) == "OK":
        iid = real_intent_chain.get("intent_id")
        if isinstance(iid, str) and iid:
            intent_id = iid

    confirm: dict = {"status": "EMPTY", "source": None, "details": {}}
    if intent_id is not None:
        ok, src, details = is_intent_confirmed(runtime_root=str(runtime_root), intent_id=str(intent_id))
        confirm = {
            "status": "READY" if bool(ok) else "NEED_CONFIRM",
            "source": str(src),
            "details": dict(details) if isinstance(details, dict) else {},
        }

    blockers: list[dict] = []
    # Env / mode blockers (deterministic order).
    if bool(panic_stop):
        blockers.append({"code": "PANIC_STOP_ON", "severity": "BLOCK", "details": {}})
    if bool(safe_mode):
        blockers.append({"code": "SAFE_MODE_ON", "severity": "BLOCK", "details": {}})
    if not bool(armed):
        blockers.append({"code": "NOT_ARMED", "severity": "BLOCK", "details": {}})
    if str(real_mode or "") not in {"skeleton", "binance_spot"}:
        blockers.append(
            {
                "code": "REAL_MODE_NOT_CONTROLLED_REAL",
                "severity": "BLOCK",
                "details": {"real_mode": str(real_mode or ""), "expected": "skeleton|binance_spot", "recommended": "binance_spot"},
            }
        )

    # Policy blocker (operator-boundary preview).
    op = {}
    if isinstance(real_safety_summary, dict):
        op = real_safety_summary.get("operator_preview") or {}
    if isinstance(op, dict) and bool(op.get("would_block", False)):
        blockers.append(
            {
                "code": "POLICY_WOULD_BLOCK",
                "severity": "BLOCK",
                "details": {"reason_code": str(op.get("reason_code", "n/a"))},
            }
        )

    # Confirm blocker (only when an intent exists).
    if intent_id is not None and str(confirm.get("status")) == "NEED_CONFIRM":
        blockers.append({"code": "CONFIRM_MISSING", "severity": "BLOCK", "details": {"intent_id": str(intent_id)}})

    ready = bool(len(blockers) == 0)

    # 0.7.25: concise operator hint (read-only; derived from blockers/confirm).
    if bool(ready):
        summary = "READY"
    else:
        hints: list[str] = []
        for it in blockers:
            if not isinstance(it, dict):
                continue
            code = it.get("code")
            if not isinstance(code, str) or not code:
                continue
            if code == "PANIC_STOP_ON":
                hints.append("PANIC_STOP_ON → set MB_PANIC_STOP=0")
            elif code == "SAFE_MODE_ON":
                hints.append("SAFE_MODE_ON → set MB_REAL_SAFE_MODE=0")
            elif code == "NOT_ARMED":
                hints.append("NOT_ARMED → set MB_REAL_ARMED=1")
            elif code == "REAL_MODE_NOT_CONTROLLED_REAL":
                hints.append("REAL_MODE_NOT_CONTROLLED_REAL → set MB_REAL_MODE=binance_spot")
            elif code == "CONFIRM_MISSING":
                iid = None
                details = it.get("details") or {}
                if isinstance(details, dict):
                    iid = details.get("intent_id")
                if isinstance(iid, str) and iid:
                    hints.append(f"CONFIRM_MISSING → create runtime/confirm/{iid}.json")
                else:
                    hints.append("CONFIRM_MISSING → create runtime/confirm/<intent_id>.json")
            elif code == "POLICY_WOULD_BLOCK":
                hints.append("POLICY_WOULD_BLOCK → check reason_code")
            else:
                hints.append(code)
        summary = "; ".join(hints) if hints else "NOT_READY"

    # 0.7.26: machine-readable operator actions (snapshot-only; read-only).
    actions: list[dict] = []
    for it in blockers:
        if not isinstance(it, dict):
            continue
        code = it.get("code")
        if not isinstance(code, str) or not code:
            continue

        if code == "PANIC_STOP_ON":
            actions.append({"code": "SET_ENV", "key": "MB_PANIC_STOP", "value": "0"})
        elif code == "SAFE_MODE_ON":
            actions.append({"code": "SET_ENV", "key": "MB_REAL_SAFE_MODE", "value": "0"})
        elif code == "NOT_ARMED":
            actions.append({"code": "SET_ENV", "key": "MB_REAL_ARMED", "value": "1"})
        elif code == "REAL_MODE_NOT_CONTROLLED_REAL":
            actions.append({"code": "SET_ENV", "key": "MB_REAL_MODE", "value": "binance_spot"})
        elif code == "CONFIRM_MISSING":
            iid = None
            details = it.get("details") or {}
            if isinstance(details, dict):
                iid = details.get("intent_id")
            if isinstance(iid, str) and iid:
                actions.append({"code": "CREATE_CONFIRM", "path": f"runtime/confirm/{iid}.json"})
            else:
                actions.append({"code": "CREATE_CONFIRM", "path": "runtime/confirm/<intent_id>.json"})
        elif code == "POLICY_WOULD_BLOCK":
            reason_code = None
            details = it.get("details") or {}
            if isinstance(details, dict):
                reason_code = details.get("reason_code")
            actions.append({"code": "CHECK_POLICY", "reason_code": str(reason_code or "n/a")})
        else:
            actions.append({"code": "UNKNOWN", "blocker": code})

    return {
        "version": 1,
        "schema_version": 1,
        "ready": bool(ready),
        "summary": str(summary),
        "actions": actions,
        "armed": bool(armed),
        "safe_mode": bool(safe_mode),
        "panic_stop": bool(panic_stop),
        "real_mode": str(real_mode or ""),
        "intent_id": intent_id,
        "confirm": confirm,
        "blockers": blockers,
    }


def _build_real_operator_workflow_status(*, runtime_root: str, real_operator_gate: dict, real_risk_execution_gate: dict, real_intent_chain: dict, real_execution_attempt: dict) -> dict:
    """
    0.9.4: stabilized REAL operator workflow digest (snapshot-only; read-only).

    Contract:
      real_operator_workflow:
        version: int
        schema_version: int
        status: IDLE | WAIT_CONFIRM | WAIT_OPERATOR_GATE | WAIT_RISK_GATE | READY | EXECUTION_DECIDED
        summary: str
        intent_id: str | None
        confirm_status: str
        execution_permit_status: str
        operator_gate_ready: bool
        risk_gate_ready: bool
        execution_status: str
        last_step_type: str
        blockers: list[str]
        next_action: str
        sources: list[str]
    """
    rog = dict(real_operator_gate) if isinstance(real_operator_gate, dict) else {}
    rreg = dict(real_risk_execution_gate) if isinstance(real_risk_execution_gate, dict) else {}
    ric = dict(real_intent_chain) if isinstance(real_intent_chain, dict) else {}
    rea = dict(real_execution_attempt) if isinstance(real_execution_attempt, dict) else {}

    confirm = rog.get("confirm") or {}
    if not isinstance(confirm, dict):
        confirm = {}
    confirm_status = str(confirm.get("status") or "EMPTY")

    operator_gate_ready = bool(rog.get("ready", False))
    risk_gate_ready = bool(rreg.get("ready", False))
    execution_status = str(rea.get("status") or "NONE")

    intent_id = rea.get("intent_id") or rog.get("intent_id") or ric.get("intent_id")
    if not isinstance(intent_id, str) or not intent_id:
        intent_id = None

    execution_permit = {"status": "EMPTY", "source": None, "details": {}}
    if intent_id is not None:
        exec_ok, exec_src, exec_det = is_intent_execution_permitted(
            runtime_root=str(runtime_root),
            intent_id=str(intent_id),
        )
        execution_permit = {
            "status": "READY" if bool(exec_ok) else "NEED_EXECUTE_PERMIT",
            "source": str(exec_src),
            "details": dict(exec_det) if isinstance(exec_det, dict) else {},
        }
    execution_permit_status = str(execution_permit.get("status") or "EMPTY")

    steps = ric.get("steps") or []
    if not isinstance(steps, list):
        steps = []
    last_step_type = "-"
    if steps:
        last = steps[-1]
        if isinstance(last, dict) and last.get("type"):
            last_step_type = str(last.get("type"))

    operator_blockers: list[str] = []
    raw_operator_blockers = rog.get("blockers") or []
    if isinstance(raw_operator_blockers, list):
        operator_blockers = [
            str(b.get("code"))
            for b in raw_operator_blockers
            if isinstance(b, dict) and isinstance(b.get("code"), str) and b.get("code")
        ]

    risk_blockers: list[str] = []
    raw_risk_blockers = rreg.get("blockers") or []
    if isinstance(raw_risk_blockers, list):
        risk_blockers = [
            str(b.get("code"))
            for b in raw_risk_blockers
            if isinstance(b, dict) and isinstance(b.get("code"), str) and b.get("code")
        ]

    blockers: list[str] = []
    if execution_status not in {"", "NONE"}:
        status = "EXECUTION_DECIDED"
        next_action = "Inspect execution decision and reason code before any retry or re-arm action."
    elif confirm_status == "NEED_CONFIRM" or "CONFIRM_MISSING" in operator_blockers:
        status = "WAIT_CONFIRM"
        blockers = ["CONFIRM_MISSING"]
        next_action = "Create the manual confirm artifact for the active REAL intent before execution can proceed."
    elif execution_permit_status == "NEED_EXECUTE_PERMIT":
        status = "WAIT_EXECUTE_PERMIT"
        blockers = ["EXECUTE_PERMIT_MISSING"]
        next_action = "Create the execution-permit artifact for the active REAL intent before execution can proceed."
    elif not operator_gate_ready:
        status = "WAIT_OPERATOR_GATE"
        blockers = operator_blockers
        next_action = "Resolve REAL operator gate blockers before execution can proceed."
    elif not risk_gate_ready:
        status = "WAIT_RISK_GATE"
        blockers = risk_blockers
        next_action = "Resolve REAL risk gate blockers before execution can proceed."
    elif intent_id is not None or steps:
        status = "READY"
        next_action = "Operator workflow is ready for an execution attempt under current skeleton gates."
    else:
        status = "IDLE"
        next_action = "No active REAL intent is present."

    summary = (
        f"status={status} intent_id={intent_id or '-'} confirm={confirm_status} exec_permit={execution_permit_status} "
        f"operator_gate_ready={'yes' if operator_gate_ready else 'no'} "
        f"risk_gate_ready={'yes' if risk_gate_ready else 'no'} "
        f"execution_status={execution_status} blockers={','.join(blockers) or '-'}"
    )

    return {
        "version": 1,
        "schema_version": 1,
        "status": status,
        "summary": summary,
        "intent_id": intent_id,
        "confirm_status": confirm_status,
        "execution_permit": execution_permit,
        "execution_permit_status": execution_permit_status,
        "operator_gate_ready": operator_gate_ready,
        "risk_gate_ready": risk_gate_ready,
        "execution_status": execution_status,
        "last_step_type": last_step_type,
        "blockers": blockers,
        "next_action": next_action,
        "sources": [
            "real_operator_gate",
            "real_risk_execution_gate",
            "real_intent_chain",
            "real_execution_attempt",
        ],
    }


def _build_real_risk_execution_gate_status(*, real_operator_gate: dict, risk_precheck: dict, risk_precheck_validation: dict) -> dict:
    """
    0.9.3: REAL risk execution gate (snapshot-only; read-only).

    Contract:
      real_risk_execution_gate:
        version: int
        schema_version: int
        status: READY | BLOCKED
        ready: bool
        summary: str
        risk_reason_code: str
        operator_gate_ready: bool
        blockers:
          - code: str
            severity: BLOCK
            details: dict
        actions: list[dict]
    """
    blockers: list[dict] = []
    actions: list[dict] = []

    operator_ready = False
    operator_blockers: list[str] = []
    if isinstance(real_operator_gate, dict):
        operator_ready = bool(real_operator_gate.get("ready", False))
        raw_blockers = real_operator_gate.get("blockers") or []
        if isinstance(raw_blockers, list):
            operator_blockers = [
                str(b.get("code"))
                for b in raw_blockers
                if isinstance(b, dict) and isinstance(b.get("code"), str) and b.get("code")
            ]

    if not operator_ready:
        blockers.append(
            {
                "code": "OPERATOR_GATE_NOT_READY",
                "severity": "BLOCK",
                "details": {"blockers": operator_blockers},
            }
        )
        actions.append({"code": "CHECK_OPERATOR_GATE", "blockers": operator_blockers})

    validation_ok = False
    issues: list[dict] = []
    if isinstance(risk_precheck_validation, dict):
        validation_ok = bool(risk_precheck_validation.get("ok") is True)
        raw_issues = risk_precheck_validation.get("issues") or []
        if isinstance(raw_issues, list):
            issues = [dict(x) for x in raw_issues if isinstance(x, dict)]

    if not validation_ok:
        blockers.append(
            {
                "code": "RISK_PRECHECK_CONTRACT_INVALID",
                "severity": "BLOCK",
                "details": {"issues": issues},
            }
        )
        actions.append({"code": "FIX_RISK_PRECHECK_CONTRACT", "issues_count": int(len(issues))})

    risk_reason_code = "RISK_OK"
    violations: list[dict] = []
    if isinstance(risk_precheck, dict):
        raw_violations = risk_precheck.get("violations") or []
        if isinstance(raw_violations, list):
            violations = [dict(x) for x in raw_violations if isinstance(x, dict)]

    if violations:
        risk_reason_code = str(violations[0].get("reason_code") or "RISK_INTERNAL_UNKNOWN_REASON_CODE")
        for v in violations:
            code = str(v.get("reason_code") or "RISK_INTERNAL_UNKNOWN_REASON_CODE")
            blockers.append(
                {
                    "code": code,
                    "severity": "BLOCK",
                    "details": dict(v),
                }
            )
        actions.append(
            {
                "code": "REVIEW_RISK_VIOLATIONS",
                "reason_codes": [str(v.get("reason_code") or "") for v in violations],
            }
        )

    ready = bool(len(blockers) == 0)
    status = "READY" if ready else "BLOCKED"

    if ready:
        summary = "READY"
    else:
        summary = "; ".join(
            [
                str(b.get("code") or "")
                for b in blockers
                if isinstance(b, dict) and isinstance(b.get("code"), str) and b.get("code")
            ]
        ) or "BLOCKED"

    return {
        "version": 1,
        "schema_version": 1,
        "status": status,
        "ready": bool(ready),
        "summary": str(summary),
        "risk_reason_code": str(risk_reason_code),
        "operator_gate_ready": bool(operator_ready),
        "blockers": blockers,
        "actions": actions,
    }


def _build_real_portfolio_status() -> dict:
    """
    Snapshot-only portfolio surface (read-only for UI).

    Contract:
      real_portfolio:
        status: SKIPPED | OK | ERROR
        fee_asset: str
        source: str | None
        reason: str | None
        error: str | None
        balances: list[dict] | None
        portfolio_total_usd_raw: float | None
        portfolio_total_usd_display: float | None
        fetched_at_utc: str | None
        fetch_latency_ms: int | None

      balances[] item:
        asset: str
        free: str
        locked: str
        usd_value: float | None
    """
    fee_asset = str(os.environ.get("MB_REAL_FEE_ASSET", "BNB") or "BNB").strip().upper() or "BNB"

    def _result(
        *,
        status: str,
        source: str | None,
        reason: str | None,
        error: str | None,
        balances: list[dict] | None,
        portfolio_total_usd_raw: float | None = None,
        portfolio_total_usd_display: float | None = None,
        fetched_at_utc: str | None = None,
        fetch_latency_ms: int | None = None,
    ) -> dict:
        return {
            "status": status,
            "fee_asset": fee_asset,
            "source": source,
            "reason": reason,
            "error": error,
            "balances": balances,
            "portfolio_total_usd_raw": portfolio_total_usd_raw,
            "portfolio_total_usd_display": portfolio_total_usd_display,
            "fetched_at_utc": fetched_at_utc,
            "fetch_latency_ms": fetch_latency_ms,
        }

    # Deny-by-default gates (mirror REAL safety envelope)
    if _env_truthy("MB_PANIC_STOP", default="0"):
        return _result(
            status="SKIPPED",
            source=None,
            reason="PANIC_STOP_ACTIVE",
            error=None,
            balances=None,
        )

    if _env_truthy("MB_REAL_SAFE_MODE", default="1"):
        return _result(
            status="SKIPPED",
            source=None,
            reason="SAFE_MODE_OBSERVABILITY_ONLY",
            error=None,
            balances=None,
        )

    mode = str(os.environ.get("MB_REAL_MODE", "")).strip().lower()
    if mode != "binance_spot":
        return _result(
            status="SKIPPED",
            source=None,
            reason="REAL_MODE_DISABLED",
            error=None,
            balances=None,
        )

    if not _env_truthy("MB_REAL_ARMED", default="0"):
        return _result(
            status="SKIPPED",
            source=None,
            reason="REAL_ARMING_REQUIRED",
            error=None,
            balances=None,
        )

    api_key = str(os.environ.get("MB_BINANCE_API_KEY", "")).strip()
    api_secret = str(os.environ.get("MB_BINANCE_API_SECRET", "")).strip()
    if not api_key or not api_secret:
        return _result(
            status="ERROR",
            source="binance_spot",
            reason="MISSING_API_KEYS",
            error=None,
            balances=None,
        )

    started = time.perf_counter()
    fetched_at_utc = None

    def _safe_total(free_raw: str, locked_raw: str) -> float:
        try:
            return float(str(free_raw).strip() or "0") + float(str(locked_raw).strip() or "0")
        except Exception:
            return 0.0

    def _safe_usd_value(ad: BinanceSpotAdapter, asset: str, total: float) -> float | None:
        if total <= 0:
            return 0.0
        if asset == "USDT":
            return float(total)

        symbol = f"{asset}USDT"
        try:
            px = ad.get_ticker_price(symbol)
            return float(px) * float(total)
        except Exception:
            return None

    try:
        ad = BinanceSpotAdapter(BinanceSpotConfig(api_key=api_key, api_secret=api_secret))
        raw = ad.get_balances()
        fetched_at_utc = datetime.datetime.now(datetime.UTC).isoformat()
        fetch_latency_ms = int(round((time.perf_counter() - started) * 1000.0))

        balances: list[dict] = []
        seen_fee = False

        for b in raw or []:
            if not isinstance(b, dict):
                continue
            asset = str(b.get("asset", "")).strip().upper()
            if not asset:
                continue
            free = str(b.get("free", "0"))
            locked = str(b.get("locked", "0"))

            if asset == fee_asset:
                seen_fee = True

            # Keep: fee asset always + any non-zero balances
            is_nonzero = free not in {"0", "0.0", "0.00000000"} or locked not in {"0", "0.0", "0.00000000"}
            if asset == fee_asset or is_nonzero:
                total = _safe_total(free, locked)
                balances.append(
                    {
                        "asset": asset,
                        "free": free,
                        "locked": locked,
                        "usd_value": _safe_usd_value(ad, asset, total),
                    }
                )

        if not seen_fee:
            balances.append({"asset": fee_asset, "free": "0", "locked": "0", "usd_value": 0.0})

        balances.sort(key=lambda x: (0 if x.get("asset") == fee_asset else 1, str(x.get("asset", ""))))

        portfolio_total_usd_raw = 0.0
        portfolio_total_usd_display = 0.0
        for item in balances:
            usd_value = item.get("usd_value")
            if usd_value is None:
                continue
            try:
                usd_value_f = float(usd_value)
            except Exception:
                continue
            portfolio_total_usd_raw += usd_value_f
            portfolio_total_usd_display += round(usd_value_f, 2)

        portfolio_total_usd_raw = float(portfolio_total_usd_raw)
        portfolio_total_usd_display = float(round(portfolio_total_usd_display, 2))

        return _result(
            status="OK",
            source="binance_spot",
            reason=None,
            error=None,
            balances=balances,
            portfolio_total_usd_raw=portfolio_total_usd_raw,
            portfolio_total_usd_display=portfolio_total_usd_display,
            fetched_at_utc=fetched_at_utc,
            fetch_latency_ms=fetch_latency_ms,
        )
    except Exception as e:
        fetch_latency_ms = int(round((time.perf_counter() - started) * 1000.0))
        return _result(
            status="ERROR",
            source="binance_spot",
            reason="FETCH_FAILED",
            error=repr(e),
            balances=None,
            fetched_at_utc=fetched_at_utc,
            fetch_latency_ms=fetch_latency_ms,
        )


def _safe_float(value: object) -> float | None:
    try:
        return float(value)
    except Exception:
        return None


def _collect_real_strategy_asset_context(runtime_root: str, real_portfolio: dict) -> dict:
    items = list_instance_states(str(runtime_root))
    fee_asset = str(os.environ.get("MB_REAL_FEE_ASSET", "BNB") or "BNB").strip().upper() or "BNB"
    dust_threshold_usd = 1.0

    claimed_by_asset: dict[str, list[dict]] = {}
    for item in items:
        for raw_asset in list(item.owned_assets or []):
            asset = str(raw_asset or "").strip().upper()
            if not asset:
                continue
            claimed_by_asset.setdefault(asset, []).append(
                {
                    "strategy_id": str(item.strategy_id),
                    "instance_id": str(item.instance_id),
                    "state": str(item.state),
                }
            )

    balances = []
    if isinstance(real_portfolio, dict):
        raw_balances = real_portfolio.get("balances")
        if isinstance(raw_balances, list):
            balances = raw_balances

    strategy_owned_items: list[dict] = []
    service_items: list[dict] = []
    manual_items: list[dict] = []
    orphan_items: list[dict] = []
    ambiguous_items: list[dict] = []
    dust_items: list[dict] = []

    for item in balances:
        if not isinstance(item, dict):
            continue
        asset = str(item.get("asset") or "").strip().upper()
        if not asset:
            continue

        free = str(item.get("free") or "0")
        locked = str(item.get("locked") or "0")
        usd_value = _safe_float(item.get("usd_value"))
        claims = list(claimed_by_asset.get(asset) or [])

        payload = {
            "asset": asset,
            "free": free,
            "locked": locked,
            "usd_value": usd_value,
        }

        if asset == fee_asset:
            service_items.append(dict(payload))
            continue

        if len(claims) > 1:
            p = dict(payload)
            p["claimed_by"] = list(claims)
            ambiguous_items.append(p)
            continue

        if len(claims) == 1:
            p = dict(payload)
            p["owner_strategy_id"] = str(claims[0].get("strategy_id") or "")
            p["owner_instance_id"] = str(claims[0].get("instance_id") or "")
            strategy_owned_items.append(p)
            continue

        if usd_value is not None and usd_value <= dust_threshold_usd:
            p = dict(payload)
            p["dust_threshold_usd"] = dust_threshold_usd
            dust_items.append(p)
            continue

        p = dict(payload)
        p["classification"] = "MANUAL_OR_UNCLAIMED"
        manual_items.append(dict(p))
        p2 = dict(p)
        p2["possible_reason"] = "UNCLAIMED_BALANCE"
        orphan_items.append(p2)

    return {
        "fee_asset": fee_asset,
        "claimed_by_asset": claimed_by_asset,
        "strategy_owned_items": strategy_owned_items,
        "service_items": service_items,
        "manual_items": manual_items,
        "orphan_items": orphan_items,
        "ambiguous_items": ambiguous_items,
        "dust_items": dust_items,
    }


def _build_real_strategy_triple_status(runtime_root: str) -> dict:
    items = list_instance_states(str(runtime_root))
    if not items:
        return {
            "version": 1,
            "status": "EMPTY",
            "items_count": 0,
            "items": [],
            "summary": "No REAL strategy triple items.",
        }

    rows = []
    any_attention = False
    for item in items:
        symbols = dict(item.symbols or {})
        rocket_symbol = str(symbols.get("rocket") or "")
        anchor_a_symbol = str(symbols.get("anchor_a") or "")
        anchor_b_symbol = str(symbols.get("anchor_b") or "")
        target_weights = dict(item.target_weights or {})
        allocated_qty = dict(item.allocated_qty or {})
        stop_orders_count = sum(
            1
            for x in list(item.protective_orders or [])
            if str(x.protective_role or "").strip().upper() == "STOP"
        )
        take_profit_orders_count = sum(
            1
            for x in list(item.protective_orders or [])
            if str(x.protective_role or "").strip().upper() == "TP"
        )
        entry_order_prices: dict[str, float] = {}
        for order in list(item.owned_orders or []):
            if str(order.order_role or "").strip().upper() == "ENTRY" and order.price is not None:
                entry_order_prices[str(order.leg_id)] = float(order.price)

        if not rocket_symbol or not anchor_a_symbol or not anchor_b_symbol:
            any_attention = True

        rows.append(
            {
                "strategy_id": str(item.strategy_id),
                "instance_id": str(item.instance_id),
                "state": str(item.state),
                "rocket_symbol": rocket_symbol,
                "anchor_a_symbol": anchor_a_symbol,
                "anchor_b_symbol": anchor_b_symbol,
                "target_weights": target_weights,
                "allocated_qty": allocated_qty,
                "entry_order_prices": entry_order_prices,
                "stop_orders_count": stop_orders_count,
                "take_profit_orders_count": take_profit_orders_count,
                "safe_to_resume": bool(item.recovery.safe_to_resume) if item.recovery is not None else False,
            }
        )

    rows.sort(key=lambda x: (str(x.get("strategy_id") or ""), str(x.get("instance_id") or "")))
    return {
        "version": 1,
        "status": "ATTENTION" if any_attention else "OK",
        "items_count": len(rows),
        "items": rows,
        "summary": "REAL strategy triple attention required." if any_attention else "REAL strategy triple visibility ready.",
    }


def _build_real_orphan_positions_status(runtime_root: str, real_portfolio: dict) -> dict:
    if str(real_portfolio.get("status") or "") != "OK":
        return {
            "version": 1,
            "status": str(real_portfolio.get("status") or "SKIPPED"),
            "items_count": 0,
            "items": [],
            "summary": "REAL orphan positions unavailable because portfolio snapshot is not ready.",
        }

    ctx = _collect_real_strategy_asset_context(runtime_root, real_portfolio)
    items = list(ctx.get("orphan_items") or [])
    return {
        "version": 1,
        "status": "EMPTY" if not items else "ATTENTION",
        "items_count": len(items),
        "items": items,
        "summary": "No REAL orphan positions." if not items else f"REAL orphan positions detected: {len(items)}.",
    }


def _build_real_strategy_manual_assets_status(runtime_root: str, real_portfolio: dict) -> dict:
    if str(real_portfolio.get("status") or "") != "OK":
        return {
            "version": 1,
            "status": str(real_portfolio.get("status") or "SKIPPED"),
            "items_count": 0,
            "items": [],
            "summary": "REAL manual assets unavailable because portfolio snapshot is not ready.",
        }

    ctx = _collect_real_strategy_asset_context(runtime_root, real_portfolio)
    items = list(ctx.get("manual_items") or [])
    return {
        "version": 1,
        "status": "EMPTY" if not items else "ATTENTION",
        "items_count": len(items),
        "items": items,
        "summary": "No REAL manual/unclaimed assets." if not items else f"REAL manual/unclaimed assets detected: {len(items)}.",
    }


def _build_real_strategy_ambiguous_ownership_status(runtime_root: str, real_portfolio: dict) -> dict:
    if str(real_portfolio.get("status") or "") != "OK":
        return {
            "version": 1,
            "status": str(real_portfolio.get("status") or "SKIPPED"),
            "items_count": 0,
            "items": [],
            "summary": "REAL ambiguous ownership unavailable because portfolio snapshot is not ready.",
        }

    ctx = _collect_real_strategy_asset_context(runtime_root, real_portfolio)
    items = list(ctx.get("ambiguous_items") or [])
    return {
        "version": 1,
        "status": "EMPTY" if not items else "ATTENTION",
        "items_count": len(items),
        "items": items,
        "summary": "No REAL ambiguous ownership items." if not items else f"REAL ambiguous ownership items detected: {len(items)}.",
    }


def _build_portfolio_ownership_summary_status(runtime_root: str, real_portfolio: dict) -> dict:
    reservations = list_reservations(str(runtime_root))
    reserved_capital_usd = float(round(reserved_capital(str(runtime_root)), 8))
    manage_only_enabled = _env_truthy("MB_REAL_MANAGE_ONLY", default="0")
    autotrade_enabled = _env_truthy("MB_REAL_AUTOTRADE_ENABLED", default="0")

    portfolio_status = str(real_portfolio.get("status") or "SKIPPED")
    total_equity_usd = _safe_float(real_portfolio.get("portfolio_total_usd_display"))
    ctx = _collect_real_strategy_asset_context(runtime_root, real_portfolio) if portfolio_status == "OK" else {
        "strategy_owned_items": [],
        "service_items": [],
        "manual_items": [],
        "orphan_items": [],
        "ambiguous_items": [],
        "dust_items": [],
    }

    capital_by_strategy_map: dict[str, float] = {}
    capital_by_strategy_instances: dict[str, set[str]] = {}
    for item in reservations:
        strategy_id = str(item.strategy_id or "")
        if not strategy_id:
            continue
        capital_by_strategy_map[strategy_id] = capital_by_strategy_map.get(strategy_id, 0.0) + float(item.amount_quote)
        capital_by_strategy_instances.setdefault(strategy_id, set()).add(str(item.instance_id or ""))

    capital_by_strategy = [
        {
            "strategy_id": k,
            "reserved_capital_usd": round(v, 8),
            "instances_count": len(capital_by_strategy_instances.get(k) or set()),
        }
        for k, v in sorted(capital_by_strategy_map.items())
    ]

    if total_equity_usd is None:
        free_capital_usd = None
    else:
        free_capital_usd = round(max(float(total_equity_usd) - float(reserved_capital_usd), 0.0), 8)

    if portfolio_status != "OK":
        return {
            "version": 1,
            "status": portfolio_status,
            "total_equity_usd": total_equity_usd,
            "free_capital_usd": free_capital_usd,
            "reserved_capital_usd": reserved_capital_usd,
            "capital_by_strategy": capital_by_strategy,
            "strategy_owned_assets_count": 0,
            "manual_assets_count": 0,
            "orphan_assets_count": 0,
            "ambiguous_assets_count": 0,
            "service_assets_count": 0,
            "dust_assets_count": 0,
            "manage_only_enabled": manage_only_enabled,
            "autotrade_enabled": autotrade_enabled,
            "summary": "Portfolio ownership summary unavailable because portfolio snapshot is not ready.",
        }

    strategy_owned_assets_count = len(list(ctx.get("strategy_owned_items") or []))
    manual_assets_count = len(list(ctx.get("manual_items") or []))
    orphan_assets_count = len(list(ctx.get("orphan_items") or []))
    ambiguous_assets_count = len(list(ctx.get("ambiguous_items") or []))
    service_assets_count = len(list(ctx.get("service_items") or []))
    dust_assets_count = len(list(ctx.get("dust_items") or []))

    requires_attention = bool(orphan_assets_count or ambiguous_assets_count)
    return {
        "version": 1,
        "status": "ATTENTION" if requires_attention else "OK",
        "total_equity_usd": total_equity_usd,
        "free_capital_usd": free_capital_usd,
        "reserved_capital_usd": reserved_capital_usd,
        "capital_by_strategy": capital_by_strategy,
        "strategy_owned_assets_count": strategy_owned_assets_count,
        "manual_assets_count": manual_assets_count,
        "orphan_assets_count": orphan_assets_count,
        "ambiguous_assets_count": ambiguous_assets_count,
        "service_assets_count": service_assets_count,
        "dust_assets_count": dust_assets_count,
        "manage_only_enabled": manage_only_enabled,
        "autotrade_enabled": autotrade_enabled,
        "summary": (
            "Portfolio ownership attention required."
            if requires_attention
            else "Portfolio ownership summary ready."
        ),
    }


def _build_strategy_intelligence_status(runtime_root: str) -> dict:
    outcomes = list_outcome_records(str(runtime_root))
    scores = score_all_strategies(outcomes)
    ranked = rank_strategies(scores, top_n=5)
    active_instances = list_instance_states(str(runtime_root))
    max_active_strategies = max(int(os.environ.get("MB_STRATEGY_MAX_ACTIVE", "1") or "1"), 0)
    decisions = select_strategies(
        ranked,
        active_instances=active_instances,
        max_active_strategies=max_active_strategies,
        top_n=5,
    )

    if not outcomes:
        return {
            "version": 1,
            "status": "EMPTY",
            "top_strategies": [],
            "scores": {},
            "selection_decisions": [],
            "outcomes_count": 0,
            "strategies_count": 0,
            "max_active_strategies": max_active_strategies,
            "summary": "Strategy intelligence unavailable because no persisted strategy outcomes exist.",
        }

    return {
        "version": 1,
        "status": "OK",
        "top_strategies": [item.to_dict() for item in ranked],
        "scores": {k: v.to_dict() for k, v in sorted(scores.items())},
        "selection_decisions": [item.to_dict() for item in decisions],
        "outcomes_count": len(outcomes),
        "strategies_count": len(scores),
        "max_active_strategies": max_active_strategies,
        "summary": f"Strategy intelligence ready for {len(scores)} strategies from {len(outcomes)} persisted outcomes.",
    }
    
    
def _build_real_strategy_operator_mode_status() -> dict:
    manage_only_enabled = _env_truthy("MB_REAL_MANAGE_ONLY", default="0")
    autotrade_enabled = _env_truthy("MB_REAL_AUTOTRADE_ENABLED", default="0")

    if manage_only_enabled:
        status = "MANAGE_ONLY"
        new_entries_allowed = False
        allowed_actions = ["RECONCILE", "RESTORE_PROTECTION", "CLOSE", "REVIEW"]
        summary = "MANAGE_ONLY enabled: new entries blocked, existing strategy management allowed."
    elif autotrade_enabled:
        status = "AUTOTRADE"
        new_entries_allowed = True
        allowed_actions = ["ENTRY", "RECONCILE", "RESTORE_PROTECTION", "CLOSE", "REVIEW"]
        summary = "AUTOTRADE enabled for REAL strategies."
    else:
        status = "OBSERVE_ONLY"
        new_entries_allowed = False
        allowed_actions = ["REVIEW"]
        summary = "Observe-only mode: no new REAL strategy entries."

    return {
        "version": 1,
        "status": status,
        "manage_only_enabled": manage_only_enabled,
        "autotrade_enabled": autotrade_enabled,
        "new_entries_allowed": new_entries_allowed,
        "allowed_actions": allowed_actions,
        "summary": summary,
    }


def _build_real_strategy_instances_status(runtime_root: str) -> dict:
    items = list_instance_states(str(runtime_root))
    if not items:
        return {
            "version": 1,
            "status": "EMPTY",
            "instances_count": 0,
            "items": [],
            "summary": "No persisted REAL strategy instances.",
        }

    rows = []
    for item in items:
        rows.append(
            {
                "strategy_id": str(item.strategy_id),
                "instance_id": str(item.instance_id),
                "state": str(item.state),
                "symbols": dict(item.symbols or {}),
                "owned_assets_count": len(list(item.owned_assets or [])),
                "owned_orders_count": len(list(item.owned_orders or [])),
                "protective_orders_count": len(list(item.protective_orders or [])),
                "owner_type": str(item.ownership.owner_type) if item.ownership is not None else "UNKNOWN",
                "ownership_status": str(item.ownership.ownership_status) if item.ownership is not None else "UNKNOWN",
                "takeover_required": bool(item.ownership.takeover_required) if item.ownership is not None else False,
                "safe_to_resume": bool(item.recovery.safe_to_resume) if item.recovery is not None else False,
                "last_updated_utc": str(item.last_updated_utc or ""),
            }
        )

    rows.sort(key=lambda x: (str(x.get("strategy_id") or ""), str(x.get("instance_id") or "")))
    return {
        "version": 1,
        "status": "OK",
        "instances_count": len(rows),
        "items": rows,
        "summary": f"Persisted REAL strategy instances: {len(rows)}",
    }


def _build_real_strategy_ownership_status(runtime_root: str) -> dict:
    items = list_instance_states(str(runtime_root))
    if not items:
        return {
            "version": 1,
            "status": "EMPTY",
            "items_count": 0,
            "items": [],
            "summary": "No REAL strategy ownership items.",
        }

    rows = []
    any_attention = False
    for item in items:
        ownership = item.ownership
        owner_type = str(ownership.owner_type) if ownership is not None else "UNKNOWN"
        owner_strategy_id = str(ownership.owner_strategy_id) if ownership is not None else ""
        owner_instance_id = str(ownership.owner_instance_id) if ownership is not None else ""
        ownership_status = str(ownership.ownership_status) if ownership is not None else "UNKNOWN"
        takeover_required = bool(ownership.takeover_required) if ownership is not None else False
        details = dict(ownership.details or {}) if ownership is not None else {}

        if owner_type != "STRATEGY" or takeover_required or owner_strategy_id != str(item.strategy_id) or owner_instance_id != str(item.instance_id):
            any_attention = True

        rows.append(
            {
                "instance_id": str(item.instance_id),
                "strategy_id": str(item.strategy_id),
                "owner_type": owner_type,
                "owner_strategy_id": owner_strategy_id,
                "owner_instance_id": owner_instance_id,
                "ownership_status": ownership_status,
                "takeover_required": takeover_required,
                "details": details,
            }
        )

    rows.sort(key=lambda x: (str(x.get("strategy_id") or ""), str(x.get("instance_id") or "")))
    return {
        "version": 1,
        "status": "ATTENTION" if any_attention else "OK",
        "items_count": len(rows),
        "items": rows,
        "summary": "Ownership attention required." if any_attention else "Ownership metadata ready.",
    }


def _build_real_strategy_protection_status(runtime_root: str) -> dict:
    items = list_instance_states(str(runtime_root))
    if not items:
        return {
            "version": 1,
            "status": "EMPTY",
            "items_count": 0,
            "items": [],
            "summary": "No REAL strategy protection items.",
        }

    rows = []
    any_attention = False
    for item in items:
        recovery = item.recovery
        details = dict(recovery.details or {}) if recovery is not None else {}
        protection_status = str(details.get("protective_status") or ("UNCONFIGURED" if not list(item.protective_orders or []) else "PENDING"))
        protective_orders_count = len(list(item.protective_orders or []))
        open_protective_orders_count = int(details.get("open_protective_orders_count") or 0)
        missing_protective_order_ids = list(details.get("missing_protective_order_ids") or [])
        recommended_action = str(recovery.recommended_action) if recovery is not None else "RUN_RECONCILE_BEFORE_RESUME"

        if protection_status not in {"OK", "NOT_REQUIRED"}:
            any_attention = True

        rows.append(
            {
                "instance_id": str(item.instance_id),
                "strategy_id": str(item.strategy_id),
                "state": str(item.state),
                "protection_status": protection_status,
                "protective_orders_count": protective_orders_count,
                "open_protective_orders_count": open_protective_orders_count,
                "missing_protective_order_ids": missing_protective_order_ids,
                "offline_protective_fill_detected": bool(details.get("offline_protective_fill_detected")),
                "triggered_protective_order_ids_count": len(list(details.get("triggered_protective_order_ids") or [])),
                "recommended_action": recommended_action,
            }
        )

    rows.sort(key=lambda x: (str(x.get("strategy_id") or ""), str(x.get("instance_id") or "")))
    return {
        "version": 1,
        "status": "ATTENTION" if any_attention else "OK",
        "items_count": len(rows),
        "items": rows,
        "summary": "Protection attention required." if any_attention else "Protective linkage ready.",
    }


def _build_real_strategy_recovery_status(runtime_root: str) -> dict:
    items = list_instance_states(str(runtime_root))
    if not items:
        return {
            "version": 1,
            "status": "EMPTY",
            "items_count": 0,
            "items": [],
            "summary": "No REAL strategy recovery items.",
        }

    rows = []
    any_attention = False
    for item in items:
        recovery = item.recovery
        reconcile_status = str(recovery.reconcile_status) if recovery is not None else "PENDING"
        safe_to_resume = bool(recovery.safe_to_resume) if recovery is not None else False
        owned_confidence = float(recovery.owned_confidence) if recovery is not None else 0.0
        external_mutation_detected = bool(recovery.external_mutation_detected) if recovery is not None else False
        recommended_action = str(recovery.recommended_action) if recovery is not None else "RUN_RECONCILE_BEFORE_RESUME"
        details = dict(recovery.details or {}) if recovery is not None else {}
        if not safe_to_resume or external_mutation_detected or reconcile_status != "OK":
            any_attention = True
        rows.append(
            {
                "instance_id": str(item.instance_id),
                "strategy_id": str(item.strategy_id),
                "reconcile_status": reconcile_status,
                "safe_to_resume": safe_to_resume,
                "owned_confidence": round(owned_confidence, 4),
                "external_mutation_detected": external_mutation_detected,
                "recommended_action": recommended_action,
                "snapshot_freshness_status": str(details.get("snapshot_freshness_status") or "UNKNOWN"),
                "snapshot_age_sec": details.get("snapshot_age_sec"),
                "state_age_sec": details.get("state_age_sec"),
                "protective_status": str(details.get("protective_status") or "NOT_REQUIRED"),
                "offline_protective_fill_detected": bool(details.get("offline_protective_fill_detected")),
                "triggered_protective_order_ids_count": len(list(details.get("triggered_protective_order_ids") or [])),
                "details": details,
            }
        )

    rows.sort(key=lambda x: (str(x.get("strategy_id") or ""), str(x.get("instance_id") or "")))
    return {
        "version": 1,
        "status": "ATTENTION" if any_attention else "OK",
        "items_count": len(rows),
        "items": rows,
        "summary": "Recovery attention required." if any_attention else "Recovery metadata ready.",
    }
    
 
def _build_real_strategy_operator_summary_status(runtime_root: str) -> dict:
    inst = _build_real_strategy_instances_status(runtime_root)
    own = _build_real_strategy_ownership_status(runtime_root)
    prot = _build_real_strategy_protection_status(runtime_root)
    rec = _build_real_strategy_recovery_status(runtime_root)

    instance_items = inst.get("items") or []
    if not isinstance(instance_items, list):
        instance_items = []

    ownership_items = own.get("items") or []
    if not isinstance(ownership_items, list):
        ownership_items = []

    protection_items = prot.get("items") or []
    if not isinstance(protection_items, list):
        protection_items = []

    recovery_items = rec.get("items") or []
    if not isinstance(recovery_items, list):
        recovery_items = []

    instances_count = int(inst.get("instances_count") or len(instance_items))
    if instances_count == 0:
        return {
            "version": 1,
            "status": "EMPTY",
            "instances_count": 0,
            "attention_count": 0,
            "safe_to_resume_count": 0,
            "protection_alerts_count": 0,
            "recovery_alerts_count": 0,
            "strategy_requires_attention": False,
            "included_in_operator_attention": False,
            "attention_source_scope": "NONE",
            "summary": "No REAL strategy operator summary items.",
            "recommended_operator_action": "NONE",
        }

    safe_to_resume_count = sum(1 for item in instance_items if bool(item.get("safe_to_resume")))

    ownership_attention = sum(
        1
        for item in ownership_items
        if (
            bool(item.get("takeover_required"))
            or str(item.get("ownership_status") or "") in {"CONFLICT", "MANUAL", "ORPHAN"}
            or str(item.get("owner_type") or "") in {"MANUAL", "ORPHAN", "AMBIGUOUS"}
        )
    )

    protection_alerts_count = sum(
        1
        for item in protection_items
        if str(item.get("protection_status") or "") not in {"OK", "NOT_REQUIRED"}
    )

    recovery_alerts_count = sum(
        1
        for item in recovery_items
        if (
            str(item.get("reconcile_status") or "") != "OK"
            or not bool(item.get("safe_to_resume"))
            or bool(item.get("external_mutation_detected"))
        )
    )

    attention_count = ownership_attention + protection_alerts_count + recovery_alerts_count

    recommended_operator_action = "NONE"
    if ownership_attention > 0:
        recommended_operator_action = "VERIFY_STRATEGY_OWNERSHIP"
    else:
        for item in recovery_items:
            if (
                str(item.get("reconcile_status") or "") != "OK"
                or not bool(item.get("safe_to_resume"))
                or bool(item.get("external_mutation_detected"))
            ):
                recommended_operator_action = str(
                    item.get("recommended_action") or "RUN_RECONCILE_BEFORE_RESUME"
                )
                break

        if recommended_operator_action == "NONE":
            for item in protection_items:
                if str(item.get("protection_status") or "") not in {"OK", "NOT_REQUIRED"}:
                    recommended_operator_action = str(
                        item.get("recommended_action") or "RESTORE_PROTECTION"
                    )
                    break

    if attention_count > 0:
        status = "ATTENTION"
        summary = (
            "REAL strategy attention required: "
            f"ownership={ownership_attention}, "
            f"protection={protection_alerts_count}, "
            f"recovery={recovery_alerts_count}."
        )
    else:
        status = "OK"
        summary = f"REAL strategies ready: safe_to_resume={safe_to_resume_count}/{instances_count}."

    strategy_requires_attention = bool(attention_count > 0)
    return {
        "version": 1,
        "status": status,
        "instances_count": instances_count,
        "attention_count": attention_count,
        "safe_to_resume_count": safe_to_resume_count,
        "protection_alerts_count": protection_alerts_count,
        "recovery_alerts_count": recovery_alerts_count,
        "strategy_requires_attention": strategy_requires_attention,
        "included_in_operator_attention": strategy_requires_attention,
        "attention_source_scope": "STRATEGY" if strategy_requires_attention else "NONE",
        "summary": summary,
        "recommended_operator_action": recommended_operator_action,
    }

 
def build_snapshot(runtime_root: str, events_limit: int = 200, *, load_local_env: bool = False) -> str:
    """
    Build and persist CoreSnapshot artifact from recent events.

    Goal:
    - Replay recent events (read-only input)
    - Write snapshot artifact via Storage.write_snapshot (runtime/status.json)
    - Keep UI read-only; this is a headless artifact builder.
    """
    # Explicit operator path only:
    # local .env is opt-in for operator scripts and must not leak into generic tests / library calls.
    if load_local_env:
        _load_local_env_file()
    services = build_core_services(runtime_root=runtime_root)

    events = list(services.storage.iter_events(limit=events_limit))

    # 0.7.15: deterministic ordering for downstream explain/status builders.
    try:
        events = sorted(events, key=lambda e: str(getattr(e, "ts_utc", "")))
    except Exception:
        pass

    # 0.1.x: initialize/update minimal CoreState artifact (write-enabled script).
    st_status = services.storage.probe_state()
    state = None
    if st_status == "OK":
        state = services.storage.read_state()

    if state is None:
        state = CoreState(schema_version=1, data={"boot_count": 0})

    data = dict(state.data)

    # 0.1.2: clock modes (SYSTEM / FIXED / SIM) + deterministic now_utc selection.
    # clock_mode is persisted in state (user/configurable); default is SYSTEM.
    raw_clock_mode = data.get("clock_mode", "SYSTEM")
    clock_mode = str(raw_clock_mode).upper() if raw_clock_mode is not None else "SYSTEM"
    if clock_mode not in {"SYSTEM", "FIXED", "SIM"}:
        clock_mode = "SYSTEM"
    data["clock_mode"] = clock_mode

    def _deterministic_now_for_events() -> str:
        # For deterministic builds, prefer last replay event timestamp.
        if events:
            return events[-1].ts_utc
        return services.clock.now_utc_iso()

    # 0.1.x: SYSTEM_BOOT telemetry is guaranteed for every build_snapshot run.
    # If producers didn't emit it, we emit it here (canonical schema v1).
    has_boot = any(ev.type == EventType.SYSTEM_BOOT.value for ev in events)
    if not has_boot:
        now_boot = _deterministic_now_for_events()
        services.storage.append_event(
            Event(
                ts_utc=now_boot,
                type=EventType.SYSTEM_BOOT.value,
                reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                source="SYSTEM",
                correlation_id=SystemCorrelationId.CID_BUILD_SNAPSHOT.value,
                why_not=None,
                payload={
                    "payload_version": 1,
                    "boot_mode": BootMode.UNKNOWN.value,
                    "runtime_root_hash": _runtime_root_hash(runtime_root),
                    "ts_boot_utc": now_boot,
                },
            )
        )
        # Refresh replay list to include the emitted boot event.
        events = list(services.storage.iter_events(limit=events_limit))


    # Replay events first; then derive minimal state from last SYSTEM_BOOT payload.
    if not events:
        # If events.jsonl exists but all events are rejected by canonicalization,
        # surface an explicit reason instead of a silent NO_EVENTS.
        events_path = getattr(services.storage, "_events_path", None)
        rejected = int(getattr(services.storage, "last_iter_rejected_count", 0) or 0)
        if events_path is not None:
            try:
                if events_path.exists() and events_path.stat().st_size > 0:
                    return "NO_VALID_EVENTS" if rejected > 0 else "NO_EVENTS"
            except Exception:
                pass
        return "NO_EVENTS"

    last_boot = None
    for ev in reversed(events):
        if ev.type == EventType.SYSTEM_BOOT.value:
            last_boot = ev
            break

    data["boot_count"] = int(data.get("boot_count", 0)) + 1

    if last_boot is not None and isinstance(last_boot.payload, dict):
        p = last_boot.payload
        # Keep keys small and stable; values are canonicalized elsewhere (events schema v1).
        if "ts_boot_utc" in p:
            data["last_boot_ts_utc"] = p["ts_boot_utc"]
        if "boot_mode" in p:
            data["last_boot_mode"] = p["boot_mode"]
        if "runtime_root_hash" in p:
            data["last_runtime_root_hash"] = p["runtime_root_hash"]

    # 0.1.x: derived SIM tick telemetry (replay-derived, deterministic for the replay window).
    sim_ticks = [ev for ev in events if ev.type == EventType.SIM_TICK.value]
    data["sim_ticks_seen"] = len(sim_ticks)

    last_sim_tick_ts_utc = None
    last_sim_tick_kind = None

    if sim_ticks:
        last_tick = sim_ticks[-1]
        last_sim_tick_ts_utc = last_tick.ts_utc
        if isinstance(last_tick.payload, dict):
            if "ts_tick_utc" in last_tick.payload:
                last_sim_tick_ts_utc = last_tick.payload["ts_tick_utc"]
            if "tick_kind" in last_tick.payload:
                last_sim_tick_kind = last_tick.payload["tick_kind"]

    if last_sim_tick_ts_utc is not None:
        data["last_sim_tick_ts_utc"] = last_sim_tick_ts_utc
    if last_sim_tick_kind is not None:
        data["last_sim_tick_kind"] = last_sim_tick_kind

    # 0.1.2: choose deterministic "now_utc" based on clock_mode.
    now_source = "SYSTEM_CLOCK"
    if clock_mode == "SIM" and last_sim_tick_ts_utc is not None:
        now_source = "SIM_LAST_TICK"
        now_utc = last_sim_tick_ts_utc
    elif clock_mode == "FIXED" and events:
        now_source = "FIXED_LAST_EVENT"
        now_utc = events[-1].ts_utc
    elif clock_mode == "SIM" and events:
        now_source = "SIM_FALLBACK_LAST_EVENT"
        now_utc = events[-1].ts_utc
    else:
        now_utc = services.clock.now_utc_iso()

    data["now_source"] = now_source

    # 0.1.x: Observation Window v1 (derived from SIM_TICK replay; session-scoped from last SYSTEM_BOOT)
    last_boot_idx = -1
    for i, ev in enumerate(events):
        if ev.type == EventType.SYSTEM_BOOT.value:
            last_boot_idx = i

    window_ticks = [ev for i, ev in enumerate(events) if i > last_boot_idx and ev.type == EventType.SIM_TICK.value]

    if window_ticks:
        first_tick = window_ticks[0]
        first_ts = first_tick.ts_utc
        if isinstance(first_tick.payload, dict) and "ts_tick_utc" in first_tick.payload:
            first_ts = first_tick.payload["ts_tick_utc"]

        last_tick = window_ticks[-1]
        last_ts = last_tick.ts_utc
        last_kind = None
        if isinstance(last_tick.payload, dict):
            if "ts_tick_utc" in last_tick.payload:
                last_ts = last_tick.payload["ts_tick_utc"]
            if "tick_kind" in last_tick.payload:
                last_kind = last_tick.payload["tick_kind"]

        data["obs_window_status"] = "OPEN"
        data["obs_window_opened_ts_utc"] = first_ts
        data["obs_window_last_tick_ts_utc"] = last_ts
        data["obs_window_ticks_seen"] = len(window_ticks)
        if last_kind is not None:
            data["obs_window_last_tick_kind"] = last_kind
    else:
        data["obs_window_status"] = "CLOSED"
        data["obs_window_ticks_seen"] = 0

    # 0.1.3: TimeBucket v1 (1m) — minimal time aggregation foundation (no OHLC yet).
    # Bucket is derived from deterministic now_utc and counts session-scoped SIM_TICKs in that minute.
    try:
        dt_now = datetime.datetime.fromisoformat(str(now_utc))
        if dt_now.tzinfo is None:
            dt_now = dt_now.replace(tzinfo=datetime.timezone.utc)
        dt_now = dt_now.astimezone(datetime.timezone.utc)
        bucket_start = dt_now.replace(second=0, microsecond=0).isoformat()
    except Exception:
        bucket_start = None

    data["time_bucket_kind"] = "1m"
    if bucket_start is not None:
        data["time_bucket_start_ts_utc"] = bucket_start

        def _tick_ts_utc(ev: Event) -> str:
            if isinstance(ev.payload, dict) and "ts_tick_utc" in ev.payload:
                return str(ev.payload["ts_tick_utc"])
            return str(ev.ts_utc)

        ticks_in_bucket = 0
        for ev in window_ticks:
            try:
                dt_tick = datetime.datetime.fromisoformat(_tick_ts_utc(ev))
                if dt_tick.tzinfo is None:
                    dt_tick = dt_tick.replace(tzinfo=datetime.timezone.utc)
                dt_tick = dt_tick.astimezone(datetime.timezone.utc)
                if dt_tick.replace(second=0, microsecond=0).isoformat() == bucket_start:
                    ticks_in_bucket += 1
            except Exception:
                continue

        data["time_bucket_ticks_seen"] = ticks_in_bucket
    else:
        data["time_bucket_ticks_seen"] = 0

    # 0.1.4: Deterministic Replay Contract — stable hash of replay-derived state.
    # Excludes non-deterministic counters like boot_count.
    replay_keys = [
        "clock_mode",
        "now_source",
        "sim_ticks_seen",
        "last_sim_tick_ts_utc",
        "last_sim_tick_kind",
        "obs_window_status",
        "obs_window_opened_ts_utc",
        "obs_window_last_tick_ts_utc",
        "obs_window_last_tick_kind",
        "obs_window_ticks_seen",
        "time_bucket_kind",
        "time_bucket_start_ts_utc",
        "time_bucket_ticks_seen",
        "last_boot_ts_utc",
        "last_boot_mode",
        "last_runtime_root_hash",
    ]
    replay_state = {k: data.get(k) for k in replay_keys if k in data}
    replay_blob = json.dumps(replay_state, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    data["replay_hash"] = hashlib.sha256(replay_blob.encode("utf-8")).hexdigest()

    services.storage.write_state(CoreState(schema_version=1, data=data))
    
    # 0.1.x: snapshot -> UI sync: embed current CoreState into snapshot status.
    # UI remains read-only and simply displays snapshot fields.
    state_for_snapshot = CoreState(schema_version=1, data=data)

    last = events[-1]

    # 0.1.9: Policy wiring (read-only) — embed last decision + trace tail for UI/diagnostics.
    # IMPORTANT: core/ui do not import policy. We only write extra fields into snapshot.status here.
    tr = TraceStore()
    pr = evaluate(
        PolicyQuery(
            action="REAL_EXECUTE",
            initiator="system",
            context={"runtime_root_hash": _runtime_root_hash(runtime_root)},
        ),
        trace=tr,
    )
    policy_last_decision = {
        "decision": "ALLOW" if bool(pr.allowed) else "DENY",
        "reason_code": str(pr.reason_code),
        "details": dict(pr.details or {}),
    }
    policy_trace_tail = list(tr.last(20))

    # 0.3.9: Policy & Permissions MVP (read-only observability).
    # We expose a compact decision matrix into snapshot.status (UI reads only snapshot).
    def _mvp_decision(
        action: str,
        scope: str,
        context: Optional[Dict[str, Any]] = None,
        initiator: str = "system",
    ) -> Dict[str, Any]:
        r = evaluate(
            PolicyQuery(
                action=action,
                initiator=initiator,
                context=context,
            ),
            trace=None,
        )
        allowed = bool(r.allowed)
        decision = "ALLOW" if allowed else "DENY"
        # Surface "WARN" for deny-by-default actions (signals "not wired / not enabled yet"),
        # BUT keep strict DENY where contract requires it: READ_STATE stays DENY (snapshot-only).
        if (
            (not allowed)
            and str(r.reason_code) == "POLICY_DENY_BY_DEFAULT"
            and action != "READ_STATE"
        ):
            decision = "WARN"
        out = {
            "policy_id": f"capability:{action}",
            "scope": scope,
            "action": action,
            "decision": decision,
            "reason_code": str(r.reason_code),
        }
        # 0.3.10: soft enforcement preview (no blocking): would this action be blocked by policy?
        # IMPORTANT: would_block reflects actual policy allowance, even if decision is surfaced as WARN.
        if action == "REAL_EXECUTE" and scope in {"REAL", "REAL_OPERATOR"}:
            out["would_block"] = bool(not allowed)
        return out

    policy_mvp = {
        "version": 1,
        "decisions": [
            _mvp_decision("READ_SNAPSHOT", "UI"),
            _mvp_decision("READ_TRACE_TAIL", "UI"),
            _mvp_decision("READ_STATE", "UI"),
            _mvp_decision("SIM_STRATEGY", "SIM"),
            _mvp_decision(
                "REAL_EXECUTE",
                "REAL",
                context={"runtime_root_hash": _runtime_root_hash(runtime_root)},
            ),
            # 0.7.18: Operator-boundary preview (armed + manual-confirm path).
            # This is still snapshot-only observability (no execution).
            _mvp_decision(
                "REAL_EXECUTE",
                "REAL_OPERATOR",
                initiator="human",
                context={
                    "runtime_root_hash": _runtime_root_hash(runtime_root),
                    "real_armed": True,
                    "manual_confirm": True,
                },
            ),
        ],
    }

    # 0.3.10: REAL safety summary (soft enforcement preview; no blocking).
    _real_exec = None
    _real_exec_operator = None
    for _d in policy_mvp.get("decisions", []):
        if not isinstance(_d, dict):
            continue
        if _d.get("action") != "REAL_EXECUTE":
            continue
        if _d.get("scope") == "REAL" and _real_exec is None:
            _real_exec = _d
        elif _d.get("scope") == "REAL_OPERATOR" and _real_exec_operator is None:
            _real_exec_operator = _d
        if _real_exec is not None and _real_exec_operator is not None:
            break

    real_safety_summary = {
        "version": 1,
        "would_block": bool((_real_exec or {}).get("would_block", False)),
        "decision": str((_real_exec or {}).get("decision", "n/a")),
        "reason_code": str((_real_exec or {}).get("reason_code", "n/a")),
        "policy_id": str((_real_exec or {}).get("policy_id", "n/a")),
        "runtime_root_hash": _runtime_root_hash(runtime_root),
        # 0.7.18: operator-boundary preview (initiator=human, armed+manual_confirm).
        "operator_preview": {
            "would_block": bool((_real_exec_operator or {}).get("would_block", False)),
            "decision": str((_real_exec_operator or {}).get("decision", "n/a")),
            "reason_code": str((_real_exec_operator or {}).get("reason_code", "n/a")),
            "policy_id": str((_real_exec_operator or {}).get("policy_id", "n/a")),
        },
    }

    sim_strategy_tail = [
        {
            "ts_utc": e.ts_utc,
            "reason_code": e.reason_code,
            "payload": dict(e.payload or {}),
        }
        for e in events
        if e.type == EventType.SIM_STRATEGY_PROPOSAL.value
    ][-20:]

    sim_strategy_by_id: dict[str, int] = {}
    sim_strategy_by_action: dict[str, int] = {}
    sim_strategy_by_symbol: dict[str, int] = {}
    sim_strategy_total = 0
    for e in events:
        if e.type != EventType.SIM_STRATEGY_PROPOSAL.value:
            continue
        sim_strategy_total += 1
        payload = e.payload or {}
        if not isinstance(payload, dict):
            payload = {}

        sid = payload.get("strategy_id")
        sid_s = str(sid) if isinstance(sid, str) and sid else "n/a"
        sim_strategy_by_id[sid_s] = int(sim_strategy_by_id.get(sid_s, 0)) + 1

        act = payload.get("action")
        act_s = str(act) if isinstance(act, str) and act else "n/a"
        sim_strategy_by_action[act_s] = int(sim_strategy_by_action.get(act_s, 0)) + 1

        sym = payload.get("symbol")
        sym_s = str(sym) if isinstance(sym, str) and sym else "n/a"
        sim_strategy_by_symbol[sym_s] = int(sim_strategy_by_symbol.get(sym_s, 0)) + 1

    # session = build_snapshot events window (events_limit)
    # keep stats aligned with sim_strategy_tail expectations
    sim_strategy_stats = {
        "total": int(sim_strategy_total),
        "by_strategy": {k: int(sim_strategy_by_id[k]) for k in sorted(sim_strategy_by_id.keys())},
        "by_action": {k: int(sim_strategy_by_action[k]) for k in sorted(sim_strategy_by_action.keys())},
        "by_symbol": {k: int(sim_strategy_by_symbol[k]) for k in sorted(sim_strategy_by_symbol.keys())},
    }

    # 0.3.8: SIM self-quality metrics (session-scoped; derived from replay window).
    try:
        reg = __import__("sim.strategies.default_registry", fromlist=["build_default_registry_v030"]).build_default_registry_v030()
        known_strategy_ids = {s.id for s in reg.all()}
    except Exception:
        known_strategy_ids = set()

    q_bad_payload = 0
    q_missing_strategy_id = 0
    q_missing_action = 0
    q_missing_symbol = 0
    q_unknown_strategy_id = 0

    for e in events:
        if e.type != EventType.SIM_STRATEGY_PROPOSAL.value:
            continue
        payload = e.payload or {}
        if not isinstance(payload, dict):
            q_bad_payload += 1
            continue

        sid = payload.get("strategy_id")
        if not (isinstance(sid, str) and sid):
            q_missing_strategy_id += 1
        else:
            if known_strategy_ids and sid not in known_strategy_ids:
                q_unknown_strategy_id += 1

        act = payload.get("action")
        if not (isinstance(act, str) and act):
            q_missing_action += 1

        sym = payload.get("symbol")
        if not (isinstance(sym, str) and sym):
            q_missing_symbol += 1

    sim_strategy_quality = {
        "version": 1,
        "bad_payload": int(q_bad_payload),
        "missing_strategy_id": int(q_missing_strategy_id),
        "missing_action": int(q_missing_action),
        "missing_symbol": int(q_missing_symbol),
        "unknown_strategy_id": int(q_unknown_strategy_id),
    }

    # 0.7.9: REAL explain chain (snapshot-only; derived from events log).
    real_intent_chain = _build_real_intent_chain_status(events)
    # 0.7.27: last execution attempt status (snapshot-only; derived from events log).
    real_execution_attempt = _build_real_execution_attempt_status(events, dict(real_intent_chain))

    clock_source = f"{services.clock.__class__.__module__}.{services.clock.__class__.__name__}"

    # 0.6.11: SIM ↔ REAL modes (surface-only; diagnostics-only).
    real_mode_raw = str(os.environ.get("MB_REAL_MODE", "")).strip().lower()
    runtime_mode = "REAL" if real_mode_raw else "SIM"

    if _env_truthy("MB_PANIC_STOP", default="0"):
        execution_mode = "PANIC"
    elif _env_truthy("MB_REAL_SAFE_MODE", default="1"):
        execution_mode = "SAFE"
    else:
        if runtime_mode == "REAL":
            execution_mode = "ARMED" if _env_truthy("MB_REAL_ARMED", default="0") else "DISARMED"
        else:
            execution_mode = "READ_ONLY"

    system_boot_mode = data.get("last_boot_mode")
    mode_source = {
        "runtime_mode": "env:MB_REAL_MODE",
        "execution_mode": "env:MB_PANIC_STOP/MB_REAL_SAFE_MODE/MB_REAL_ARMED + derived(runtime_mode)",
        "system_boot_mode": "state:last_boot_mode (from SYSTEM_BOOT payload)",
    }

    # 0.6.12: Mode consistency diagnostics (no enforcement).
    # Detect configuration conflicts / surprising combos and surface them for operator/UI.
    mode_reasons: list[dict] = []

    safe_env = _env_truthy("MB_REAL_SAFE_MODE", default="1")
    armed_env = _env_truthy("MB_REAL_ARMED", default="0")
    panic_env = _env_truthy("MB_PANIC_STOP", default="0")

    if panic_env:
        mode_reasons.append({"code": "MODE_PANIC_STOP_ACTIVE", "detail": "MB_PANIC_STOP=1"})
    if safe_env and armed_env:
        mode_reasons.append({"code": "MODE_SAFE_AND_ARMED_FLAGS_SET", "detail": "MB_REAL_SAFE_MODE=1 and MB_REAL_ARMED=1"})
    if runtime_mode == "SIM" and armed_env:
        mode_reasons.append({"code": "MODE_SIM_BUT_REAL_ARMED_FLAG_SET", "detail": "runtime_mode=SIM but MB_REAL_ARMED=1"})
    if runtime_mode == "REAL" and safe_env:
        mode_reasons.append({"code": "MODE_REAL_BUT_SAFE_FORCED", "detail": "runtime_mode=REAL but MB_REAL_SAFE_MODE=1 (SAFE forced)"})

    if system_boot_mode is not None:
        sb = str(system_boot_mode).strip().upper()
        if runtime_mode == "REAL" and sb == "SIM":
            mode_reasons.append({"code": "MODE_BOOT_SIM_BUT_RUNTIME_REAL", "detail": "state:last_boot_mode=SIM but runtime_mode=REAL"})
        if runtime_mode == "SIM" and sb == "REAL":
            mode_reasons.append({"code": "MODE_BOOT_REAL_BUT_RUNTIME_SIM", "detail": "state:last_boot_mode=REAL but runtime_mode=SIM"})

    # 0.6.15: stable ordering for UI "top reason" (diagnostics-only).
    priority_map = {
        "MODE_PANIC_STOP_ACTIVE": 0,
        "MODE_SAFE_AND_ARMED_FLAGS_SET": 10,
        "MODE_SIM_BUT_REAL_ARMED_FLAG_SET": 20,
        "MODE_REAL_BUT_SAFE_FORCED": 30,
        "MODE_BOOT_SIM_BUT_RUNTIME_REAL": 40,
        "MODE_BOOT_REAL_BUT_RUNTIME_SIM": 40,
    }

    # 0.6.17: normalize reason schema (diagnostics-only).
    normalized_mode_reasons: list[dict] = []
    for r in mode_reasons:
        if not isinstance(r, dict):
            continue
        code = str(r.get("code") or "").strip()
        if not code:
            continue
        detail = str(r.get("detail") or "")
        normalized_mode_reasons.append({"code": code, "detail": detail})

    sorted_mode_reasons = sorted(
        normalized_mode_reasons,
        key=lambda r: int(priority_map.get(str(r.get("code") or ""), 999)),
    )

    # 0.6.16: expose priority metadata for explainability (diagnostics-only).
    top_code = str(sorted_mode_reasons[0].get("code") or "") if sorted_mode_reasons else ""
    top_priority = int(priority_map.get(top_code, 999)) if sorted_mode_reasons else None

    # 0.6.18: expose full priority inventory for explain/replay (diagnostics-only).
    reason_priority_inventory = sorted(
        ({"code": str(code), "priority": int(prio)} for code, prio in priority_map.items()),
        key=lambda x: (int(x["priority"]), str(x["code"])),
    )

    # 0.6.19: explicit top_reason object for downstream/UI stability (diagnostics-only).
    top_reason = None
    if sorted_mode_reasons:
        top_reason = {
            "code": str(sorted_mode_reasons[0].get("code") or ""),
            "detail": str(sorted_mode_reasons[0].get("detail") or ""),
            "priority": int(top_priority) if top_priority is not None else 999,
        }

    mode_consistency = {
        "version": 1,
        "decision": "WARN" if sorted_mode_reasons else "OK",
        "reasons": list(sorted_mode_reasons),
        "reason_priority_version": 1,
        "top_priority": top_priority,
        "top_priority_source": "build_snapshot.priority_map",
        "reason_priority_inventory_version": 1,
        "reason_priority_inventory": list(reason_priority_inventory),
        "top_reason": top_reason,
    }

    # 0.5.3: Data staleness + feed latency diagnostics (contract-only; derived from replay window).
    def _parse_dt_utc(ts: str) -> Optional[datetime.datetime]:
        try:
            dt = datetime.datetime.fromisoformat(str(ts))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            return dt.astimezone(datetime.timezone.utc)
        except Exception:
            return None

    dt_now = _parse_dt_utc(str(now_utc))
    dt_last = _parse_dt_utc(str(last.ts_utc))

    # 0.6.6: market-based staleness/latency (prefer SIM_TICK.payload.ts_tick_utc when available)
    last_sim_tick_ts_utc = None
    for e in reversed(events):
        try:
            if getattr(e, "type", None) == EventType.SIM_TICK.value:
                payload = getattr(e, "payload", None) or {}
                if isinstance(payload, dict):
                    ts = payload.get("ts_tick_utc")
                    if isinstance(ts, str) and ts:
                        last_sim_tick_ts_utc = ts
                        break
        except Exception:
            continue

    dt_tick = _parse_dt_utc(str(last_sim_tick_ts_utc)) if last_sim_tick_ts_utc else None

    data_staleness_sec = None
    feed_latency_ms = None
    market_data_staleness_sec = None
    market_feed_latency_ms = None

    if dt_now is not None and dt_last is not None:
        delta = (dt_now - dt_last).total_seconds()
        if delta < 0:
            delta = 0.0
        data_staleness_sec = float(delta)
        feed_latency_ms = int(round(delta * 1000.0))

    if dt_now is not None and dt_tick is not None:
        delta = (dt_now - dt_tick).total_seconds()
        if delta < 0:
            delta = 0.0
        market_data_staleness_sec = float(delta)
        market_feed_latency_ms = int(round(delta * 1000.0))

    # 0.5.3: Risk precheck (dry-run) against risk limits contract (no enforcement).
    def _limit_default(limit_id: str):
        for it in RISK_LIMITS_CONTRACT_V1:
            if isinstance(it, dict) and str(it.get("id")) == str(limit_id):
                return it.get("default"), it.get("unit")
        return None, None

    st_thr, st_unit = _limit_default("MAX_MARKET_DATA_STALENESS_SEC")
    lat_thr, lat_unit = _limit_default("MAX_FEED_LATENCY_MS")

    violations: list[dict] = []

    st_measured = market_data_staleness_sec if market_data_staleness_sec is not None else data_staleness_sec
    if st_measured is not None and st_thr is not None:
        try:
            thr = float(st_thr)
            if float(st_measured) > thr:
                violations.append(
                    {
                        "limit_id": "MAX_MARKET_DATA_STALENESS_SEC",
                        "reason_code": "RISK_DATA_STALE",
                        "measured": float(st_measured),
                        "threshold": thr,
                        "unit": str(st_unit or "sec"),
                    }
                )
        except Exception:
            pass

    lat_measured = market_feed_latency_ms if market_feed_latency_ms is not None else feed_latency_ms
    if lat_measured is not None and lat_thr is not None:
        try:
            thr = float(lat_thr)
            if float(lat_measured) > thr:
                violations.append(
                    {
                        "limit_id": "MAX_FEED_LATENCY_MS",
                        "reason_code": "RISK_FEED_LATENCY_HIGH",
                        "measured": float(lat_measured),
                        "threshold": thr,
                        "unit": str(lat_unit or "ms"),
                    }
                )
        except Exception:
            pass

    risk_precheck = {
        "version": 1,
        "ok": bool(len(violations) == 0),
        "violations": list(violations),
    }

    # 0.5.8: contract validation for risk_precheck (diagnostics-only; must not affect SAFE MODE).
    rp_issues = validate_risk_precheck_v1(risk_precheck)
    risk_precheck_validation = {
        "version": 1,
        "ok": bool(len(rp_issues) == 0),
        "issues": list(rp_issues),
    }

    # 0.5.5: severity level for precheck (contract-only).
    # Rule (minimal): HARD if stale data, WARN if any other violation, OK if none.
    risk_precheck_severity = "OK"
    if any((isinstance(v, dict) and v.get("reason_code") == "RISK_DATA_STALE") for v in violations):
        risk_precheck_severity = "HARD"
    elif len(violations) > 0:
        risk_precheck_severity = "WARN"

    # 0.5.4: aggregated counters for UI/ops (contract-only).
    risk_precheck_violation_count = int(len(violations))

    # 0.6.7: Market latency summary (explain-only).
    # Derived from already computed metrics + risk_precheck. No enforcement.
    def _sev_for_violation(v: dict) -> str:
        rc = str(v.get("reason_code") or "")
        return "HARD" if rc == "RISK_DATA_STALE" else "WARN"

    summary_violations: list[dict] = []
    for v in violations:
        if not isinstance(v, dict):
            continue
        limit_id = str(v.get("limit_id") or "")
        metric = "market_feed_latency_ms"
        if limit_id == "MAX_MARKET_DATA_STALENESS_SEC":
            metric = "market_data_staleness_sec"
        summary_violations.append(
            {
                "code": str(v.get("reason_code") or ""),
                "severity": _sev_for_violation(v),
                "metric": metric,
                "measured": v.get("measured"),
                "threshold": v.get("threshold"),
                "details": "",
            }
        )

    source = "none"
    if market_data_staleness_sec is not None or market_feed_latency_ms is not None:
        source = "market"
    elif data_staleness_sec is not None or feed_latency_ms is not None:
        source = "replay_fallback"

    decision = str(risk_precheck_severity or "OK")
    reason_code = "OK"
    if decision != "OK":
        reason_code = str(summary_violations[0].get("code") if summary_violations else "UNKNOWN")

    market_latency_summary = {
        "version": 1,
        "decision": decision,
        "measured": {
            "market_feed_latency_ms": market_feed_latency_ms if market_feed_latency_ms is not None else feed_latency_ms,
            "market_data_staleness_sec": market_data_staleness_sec if market_data_staleness_sec is not None else data_staleness_sec,
            "market_last_tick_ts_utc": last_sim_tick_ts_utc,
            "source": source,
            "measured_at_ts_utc": now_utc,
        },
        # RISK_LIMITS_CONTRACT_V1 defines only single (hard) defaults; warn thresholds are not specified.
        "threshold": {
            "warn": {"market_feed_latency_ms": None, "market_data_staleness_sec": None},
            "hard": {"market_feed_latency_ms": lat_thr, "market_data_staleness_sec": st_thr},
        },
        "threshold_source": {
            "market_feed_latency_ms": "RISK_LIMITS_CONTRACT_V1:MAX_FEED_LATENCY_MS.default",
            "market_data_staleness_sec": "RISK_LIMITS_CONTRACT_V1:MAX_MARKET_DATA_STALENESS_SEC.default",
        },
        "reason_code": reason_code,
        # Echo of risk_precheck.violations (no transforms) for explain/replay stability.
        "violations_echo": list(violations),
        # Normalized/derived overlay for UI convenience.
        "violations": list(summary_violations),
    }

    # 0.6.21: staleness protection scaffold (diagnostics-only; no enforcement).
    # This is a stable schema surface for UI/explain/replay. It must not affect SAFE MODE or REAL execution.
    sp_hard_thr = None
    try:
        sp_hard_thr = float(st_thr) if st_thr is not None else None
    except Exception:
        sp_hard_thr = None

    sp_warn_thr = None
    if sp_hard_thr is not None:
        sp_warn_thr = float(sp_hard_thr) * 0.8

    sp_observed = None
    try:
        sp_observed = float(st_measured) if st_measured is not None else None
    except Exception:
        sp_observed = None

    sp_decision = "OK"
    sp_reason_codes: list[str] = []
    if sp_observed is not None and sp_hard_thr is not None:
        if sp_observed > sp_hard_thr:
            sp_decision = "HARD"
            sp_reason_codes = ["RISK_DATA_STALE"]
        elif sp_warn_thr is not None and sp_observed > sp_warn_thr:
            sp_decision = "WARN"
            sp_reason_codes = ["STALE_NEAR_THRESHOLD"]

    staleness_protection = {
        "version": 1,
        "decision": sp_decision,
        "sources": {
            "market": {"staleness_sec": market_data_staleness_sec},
            "replay": {"staleness_sec": data_staleness_sec},
        },
        "threshold_sec": {"warn": sp_warn_thr, "hard": sp_hard_thr},
        "observed_sec": sp_observed,
        "observed_source": source,
        "reason_codes": list(sp_reason_codes),
    }


    # 0.6.20: TP/SL gap diagnostics scaffold (diagnostics-only; no enforcement).
    # NOTE: Real TP/SL order inspection is not wired yet. This is a stable schema surface for UI/explain/replay.
    gap_diagnostics = {
        "version": 1,
        "risk_hint": "OK",
        "has_open_orders": False,
        "tp_orders": 0,
        "sl_orders": 0,
        "last_price_ts_utc": None,
        "last_price": None,
        "reasons": [],
        "source": "NOT_IMPLEMENTED",
    }

    real_operator_gate = _build_real_operator_gate_status(
        runtime_root=str(runtime_root),
        real_intent_chain=dict(real_intent_chain),
        real_safety_summary=dict(real_safety_summary),
    )

    real_risk_execution_gate = _build_real_risk_execution_gate_status(
        real_operator_gate=dict(real_operator_gate),
        risk_precheck=dict(risk_precheck),
        risk_precheck_validation=dict(risk_precheck_validation),
    )

    real_operator_workflow = _build_real_operator_workflow_status(
        runtime_root=str(runtime_root),
        real_operator_gate=dict(real_operator_gate),
        real_risk_execution_gate=dict(real_risk_execution_gate),
        real_intent_chain=dict(real_intent_chain),
        real_execution_attempt=dict(real_execution_attempt),
    )

    real_portfolio = _build_real_portfolio_status()

    snap = CoreSnapshot(
        ts_utc=now_utc,
        status={
            "now_utc": now_utc,
            # 0.3.8: snapshot.status schema marker (UI must be able to degrade safely).
            "status_payload_version": "v1",
            # 0.6.3: read-only portfolio surface (snapshot-driven; may be SKIPPED by default)
            "real_portfolio": real_portfolio,
            "now_source": data.get("now_source"),
            "replay_hash": data.get("replay_hash"),
            "clock_source": clock_source,
            "runtime_mode": runtime_mode,
            "execution_mode": execution_mode,
            "system_boot_mode": system_boot_mode,
            "mode_source": dict(mode_source),
            "mode_consistency": dict(mode_consistency),
            "policy_last_decision": policy_last_decision,
            "policy_trace_tail": policy_trace_tail,
            # 0.3.9: Policy & Permissions MVP (read-only observability).
            "policy_mvp": policy_mvp,
            # 0.3.10: REAL safety summary (soft enforcement preview; no blocking).
            "real_safety_summary": real_safety_summary,
            # 0.7.20: Operator readiness surface (snapshot-only).
            "real_operator_gate": dict(real_operator_gate),
            # 0.9.3: REAL risk execution gate (snapshot-only).
            "real_risk_execution_gate": dict(real_risk_execution_gate),
            # 0.9.4: Stabilized REAL operator workflow digest (snapshot-only).
            "real_operator_workflow": dict(real_operator_workflow),
            # 0.7.9: Explain chain for REAL intent → execution attempt (snapshot-only).
            "real_intent_chain": dict(real_intent_chain),
            # 0.7.27: last execution attempt status (snapshot-only).
            "real_execution_attempt": dict(real_execution_attempt),
            # 1.0.31 / 1.0.34 / 1.0.37 / 1.0.40: persisted REAL strategy kernel visibility (snapshot-only).
            "real_strategy_operator_mode": _build_real_strategy_operator_mode_status(),
            "real_strategy_triple": _build_real_strategy_triple_status(str(runtime_root)),
            "real_strategy_instances": _build_real_strategy_instances_status(str(runtime_root)),
            "real_strategy_operator_summary": _build_real_strategy_operator_summary_status(str(runtime_root)),
            "real_strategy_ownership": _build_real_strategy_ownership_status(str(runtime_root)),
            "real_strategy_protection": _build_real_strategy_protection_status(str(runtime_root)),
            "real_strategy_recovery": _build_real_strategy_recovery_status(str(runtime_root)),
            "real_orphan_positions": _build_real_orphan_positions_status(str(runtime_root), real_portfolio),
            "real_strategy_manual_assets": _build_real_strategy_manual_assets_status(str(runtime_root), real_portfolio),
            "real_strategy_ambiguous_ownership": _build_real_strategy_ambiguous_ownership_status(str(runtime_root), real_portfolio),
            "portfolio_ownership_summary": _build_portfolio_ownership_summary_status(str(runtime_root), real_portfolio),
            "strategy_intelligence": _build_strategy_intelligence_status(str(runtime_root)),
            "sim_strategy_tail": sim_strategy_tail,
            "sim_strategy_stats": sim_strategy_stats,
            # 0.3.8: SIM self-quality metrics (session-scoped; derived).
            "sim_strategy_quality": sim_strategy_quality,
            # 0.3.7: Strategy Sandbox — read-only params for Explain (snapshot-only).
            "sim_strategy_params": {
                "version": 1,
                "strategies": __import__("sim.strategies.registry", fromlist=["SIM_STRATEGY_PARAMS_SPEC_V1"]).SIM_STRATEGY_PARAMS_SPEC_V1,
            },
            "policy_reason_registry": {
                "version": int(POLICY_REASON_CODE_REGISTRY_VERSION),
                "codes": {k: v.get("description", "") for k, v in POLICY_REASON_CODE_REGISTRY_V1.items()},
            },
            # 0.5.2: Risk limits contract + reason registry (contract-only; no enforcement).
            "risk_limits_contract": {
                "version": int(RISK_LIMITS_CONTRACT_VERSION),
                "limits": list(RISK_LIMITS_CONTRACT_V1),
            },
            "risk_reason_registry": {
                "version": int(RISK_REASON_CODE_REGISTRY_VERSION),
                "codes": {k: v.get("description", "") for k, v in RISK_REASON_CODE_REGISTRY_V1.items()},
            },
            # 0.5.3: staleness/latency diagnostics + dry-run risk precheck (no enforcement).
            "data_staleness_sec": data_staleness_sec,
            "feed_latency_ms": feed_latency_ms,
            # 0.6.6: market-based (SIM_TICK-based) staleness/latency
            "market_last_tick_ts_utc": last_sim_tick_ts_utc,
            "market_data_staleness_sec": market_data_staleness_sec,
            "market_feed_latency_ms": market_feed_latency_ms,
            "market_latency_summary": dict(market_latency_summary),
            "staleness_protection": dict(staleness_protection),
            "gap_diagnostics": dict(gap_diagnostics),
            "risk_precheck": dict(risk_precheck),
            # 0.5.8: contract validation (diagnostics-only; must not affect SAFE MODE).
            "risk_precheck_validation": dict(risk_precheck_validation),
            # 0.5.4: aggregated counters for precheck.
            "risk_precheck_violation_count": int(risk_precheck_violation_count),
            # 0.5.5: severity level for precheck (OK/WARN/HARD).
            "risk_precheck_severity": str(risk_precheck_severity),
            # 0.5.12: Live Consistency Checker (diagnostics-only; snapshot.status self-check).
            "live_consistency_check": run_live_consistency_check_v1({
                "now_utc": now_utc,
                "status_payload_version": "v1",
                "risk_precheck": dict(risk_precheck),
                "risk_precheck_validation": dict(risk_precheck_validation),
                "risk_precheck_violation_count": int(risk_precheck_violation_count),
            }),
            "events_count": len(events),
            "state_artifact_status": "OK",
            "state_schema_version": int(state_for_snapshot.schema_version),
            "state": dict(state_for_snapshot.data),
            "last_event": {
                "ts_utc": last.ts_utc,
                "type": last.type,
                "reason_code": last.reason_code,
                "source": last.source,
                "correlation_id": last.correlation_id,
                "why_not": last.why_not,
            },
        },
    )
    services.storage.write_snapshot(snap)

    # 0.5.12: Live Consistency Checker (diagnostics-only).
    lcc = snap.status.get("live_consistency_check") or {}
    lcc_ok = bool(isinstance(lcc, dict) and lcc.get("ok") is True)
    lcc_issues = lcc.get("issues") if isinstance(lcc, dict) else None
    issues_count = int(len(lcc_issues)) if isinstance(lcc_issues, list) else 0
    services.storage.append_event(
        Event(
            ts_utc=snap.ts_utc,
            type=EventType.CONSISTENCY_CHECK.value,
            reason_code=(
                "CONSISTENCY_OK" if lcc_ok else "CONSISTENCY_VIOLATION"
            ),
            source="CORE",
            correlation_id=SystemCorrelationId.CID_CONSISTENCY_CHECK.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "ok": bool(lcc_ok),
                "issues_count": int(issues_count),
                "ts_snapshot_utc": snap.ts_utc,
            },
        )
    )

    # Record snapshot build as an event (telemetry, read-only).
    services.storage.append_event(
        Event(
            ts_utc=snap.ts_utc,
            type=EventType.SNAPSHOT_BUILT.value,
            reason_code=SnapshotBuiltReasonCode.SNAPSHOT_BUILT_FULL_CYCLE.value,
            source="CORE",
            correlation_id=SystemCorrelationId.CID_BUILD_SNAPSHOT.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "snapshot_kind": SnapshotKind.STATUS_V1.value,
                "snapshot_version": SnapshotVersion.STATUS_V1.value,
                "events_count": len(events),
                "ts_snapshot_utc": snap.ts_utc,
            },
        )
    )

    return "WROTE_SNAPSHOT"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="MontrixBot: build snapshot artifact from recent events")
    p.add_argument(
        "--runtime-root",
        default="runtime",
        help="Path to runtime artifacts root (writes status.json).",
    )
    p.add_argument(
        "--events-limit",
        type=int,
        default=200,
        help="How many recent events to replay into the snapshot.",
    )
    args = p.parse_args(argv)

    reason = build_snapshot(args.runtime_root, events_limit=args.events_limit, load_local_env=True)
    print(reason)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
