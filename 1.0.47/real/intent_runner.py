from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from contracts.events import Event, EventType
from contracts.ids import CorrelationId
from contracts.intent import IntentEvaluation, RealIntent, REAL_STRATEGY_ID_V070X
from contracts.real import ExecutionRequest, ExecutionResult, RealExecutorReasonCode
from real import executor
from real.intent_loop import emit_intent_events, evaluate_intent_from_status_and_runtime
from real.manual_execute import is_intent_execution_permitted
from real.strategy_ownership import evaluate_ownership_gate
from real.strategy_registry import REAL_STRATEGY_REGISTRY
from real.strategy_state_store import load_instance_state
from real.strategies.rocket2_anchor_handler import register_rocket2_handler


@dataclass(frozen=True)
class IntentRunResult:
    intent: Optional[RealIntent]
    evaluation: Optional[IntentEvaluation]
    correlation_id: Optional[CorrelationId]
    emitted: bool




def _env_truthy(name: str, default: str = "") -> bool:
    v = os.environ.get(name, default)
    v = str(v).strip().lower()
    return v in {"1", "true", "yes", "on"}


def _execution_risk_reason_from_status(status: dict | None) -> str:
    if not isinstance(status, dict):
        return "RISK_OK"
    gate = status.get("real_risk_execution_gate")
    if not isinstance(gate, dict):
        return "RISK_OK"
    code = str(gate.get("risk_reason_code") or "").strip()
    return code or "RISK_OK"


def _ownership_barrier_required(intent: RealIntent) -> bool:
    if str(intent.strategy_id) != REAL_STRATEGY_ID_V070X:
        return False
    action = str(intent.action or "").strip().upper()
    return action in {"MANAGE", "RESTORE", "REPLACE", "CLOSE", "CONTROLLED_CLOSE"}


def _reconcile_barrier_required(intent: RealIntent) -> bool:
    if str(intent.strategy_id) != REAL_STRATEGY_ID_V070X:
        return False
    action = str(intent.action or "").strip().upper()
    return action in {"MANAGE", "RESTORE", "REPLACE", "CLOSE", "CONTROLLED_CLOSE"}


def _evaluate_ownership_barrier(*, runtime_root: str, intent: RealIntent) -> tuple[bool, str, dict]:
    if not _ownership_barrier_required(intent):
        return True, "not_required", {
            "strategy_id": str(intent.strategy_id),
            "action": str(intent.action),
        }

    instance_id = str((intent.params or {}).get("instance_id") or "").strip()
    if not instance_id:
        return False, "missing_instance_id", {
            "strategy_id": str(intent.strategy_id),
            "action": str(intent.action),
        }

    state = load_instance_state(str(runtime_root), instance_id)
    if state is None:
        return False, "missing_state", {
            "instance_id": str(instance_id),
            "strategy_id": str(intent.strategy_id),
            "action": str(intent.action),
        }

    return evaluate_ownership_gate(state=state, intent=intent)


def _evaluate_reconcile_barrier(*, runtime_root: str, intent: RealIntent) -> tuple[bool, str, dict]:
    if not _reconcile_barrier_required(intent):
        return True, "not_required", {
            "strategy_id": str(intent.strategy_id),
            "action": str(intent.action),
        }

    instance_id = str((intent.params or {}).get("instance_id") or "").strip()
    if not instance_id:
        return False, "missing_instance_id", {
            "strategy_id": str(intent.strategy_id),
            "action": str(intent.action),
        }

    state = load_instance_state(str(runtime_root), instance_id)
    if state is None:
        return False, "missing_state", {
            "instance_id": str(instance_id),
            "strategy_id": str(intent.strategy_id),
            "action": str(intent.action),
        }

    recovery = state.recovery
    if recovery is None:
        return False, "recovery_missing", {
            "instance_id": str(instance_id),
            "strategy_id": str(intent.strategy_id),
            "state": str(state.state),
            "last_updated_utc": str(state.last_updated_utc or ""),
        }

    reconcile_status = str(recovery.reconcile_status or "").strip().upper() or "UNKNOWN"
    details = {
        "instance_id": str(instance_id),
        "strategy_id": str(intent.strategy_id),
        "state": str(state.state),
        "reconcile_status": reconcile_status,
        "safe_to_resume": bool(recovery.safe_to_resume),
        "recommended_action": str(recovery.recommended_action or ""),
        "last_updated_utc": str(state.last_updated_utc or ""),
    }

    if bool(recovery.safe_to_resume) and reconcile_status == "OK":
        return True, "persisted_recovery", details

    return False, "persisted_recovery", details


def run_intent_cycle(
    *,
    storage,
    runtime_root: str,
    ts_utc: str,
    status: dict | None,
    policy_allowed: bool,
    armed: bool,
    correlation_id: CorrelationId | None = None,
    autotrade_enabled: bool | None = None,
) -> IntentRunResult:
    """
    0.7.7: Single-step intent runner.
    1.0.3: may drive bounded autotrade for the single REAL strategy.

    Flow:
      producer (Rocket + 2 Anchors) -> evaluate_from_status_and_runtime -> emit events -> gated execution

    Notes:
      - SAFE-first: producer may return NOOP (None).
      - Execution remains fail-closed and deny-by-default outside the explicit allow-path.
    """
    register_rocket2_handler()
    handler = REAL_STRATEGY_REGISTRY.require(REAL_STRATEGY_ID_V070X)

    intent = handler(
        ts_utc=str(ts_utc),
        status=status,
        runtime_root=str(runtime_root),
    )
    if intent is None:
        return IntentRunResult(intent=None, evaluation=None, correlation_id=None, emitted=False)

    autotrade_flag = _env_truthy("MB_REAL_AUTOTRADE_ENABLED", default="0") if autotrade_enabled is None else bool(autotrade_enabled)

    ev = evaluate_intent_from_status_and_runtime(
        intent=intent,
        status=status,
        runtime_root=str(runtime_root),
        policy_allowed=bool(policy_allowed),
        armed=bool(armed),
        autotrade_enabled=bool(autotrade_flag),
    )

    cid = correlation_id or CorrelationId.new()
    emit_intent_events(storage=storage, intent=intent, evaluation=ev, correlation_id=cid)

    # 0.7.8 / 1.0.3: Execution attempt lifecycle.
    # Human path requires manual confirm token; bounded autotrade path is system-initiated and still carries exec_token=True.
    if bool(ev.allowed):
        if bool(ev.manual_confirm):
            exec_ok, exec_src, exec_det = is_intent_execution_permitted(
                runtime_root=str(runtime_root),
                intent_id=str(intent.intent_id),
            )
            initiator = "human"
            manual_confirm_flag = True
        else:
            exec_ok = bool(autotrade_flag and str(intent.strategy_id) == REAL_STRATEGY_ID_V070X)
            exec_src = "autotrade_loop" if exec_ok else "autotrade_disabled"
            exec_det = {
                "autotrade_enabled": bool(autotrade_flag),
                "strategy_id": str(intent.strategy_id),
            }
            initiator = "system"
            manual_confirm_flag = False

        ownership_ok, ownership_src, ownership_det = _evaluate_ownership_barrier(
            runtime_root=str(runtime_root),
            intent=intent,
        )

        reconcile_ok, reconcile_src, reconcile_det = _evaluate_reconcile_barrier(
            runtime_root=str(runtime_root),
            intent=intent,
        )

        command_id = f"exec::{intent.intent_id}"
        risk_reason_code = _execution_risk_reason_from_status(status)
        req = ExecutionRequest(
            ts_utc=str(intent.ts_utc),
            command_id=str(command_id),
            initiator=initiator,
            action=str(intent.action),
            params={
                **dict(intent.params),
                "strategy_id": str(intent.strategy_id),
                "manual_confirm": bool(manual_confirm_flag),
                "exec_token": bool(exec_ok),
            },
            reason_code=str(risk_reason_code),
        )

        storage.append_event(
            Event(
                ts_utc=str(intent.ts_utc),
                type=EventType.REAL_EXECUTION_REQUESTED.value,
                reason_code="OK",
                source="REAL",
                correlation_id=str(cid.value),
                payload={
                    "intent_id": str(intent.intent_id),
                    "command_id": str(req.command_id),
                    "initiator": str(req.initiator),
                    "action": str(req.action),
                    "params": dict(req.params),
                    "eval_reason_code": str(ev.reason_code),
                    "risk_reason_code": str(risk_reason_code),

                    # 0.7.11 / 1.0.3: deterministic execution permit source.
                    "exec_token_ok": bool(exec_ok),
                    "exec_token_source": str(exec_src),
                    "exec_token_details": dict(exec_det),

                    # 1.0.34: persisted ownership barrier for execution path.
                    "ownership_gate_ok": bool(ownership_ok),
                    "ownership_gate_source": str(ownership_src),
                    "ownership_gate_details": dict(ownership_det),

                    # 1.0.33: persisted reconcile barrier for execution path.
                    "reconcile_gate_ok": bool(reconcile_ok),
                    "reconcile_gate_source": str(reconcile_src),
                    "reconcile_gate_details": dict(reconcile_det),
                },
            )
        )

        if not ownership_ok:
            res = ExecutionResult(
                allowed=False,
                status="DENIED",
                reason_code=RealExecutorReasonCode.REAL_OWNERSHIP_REQUIRED.value,
                details={
                    "ownership_gate_source": str(ownership_src),
                    "ownership_gate_details": dict(ownership_det),
                },
            )
        elif not reconcile_ok:
            res = ExecutionResult(
                allowed=False,
                status="DENIED",
                reason_code=RealExecutorReasonCode.REAL_RECONCILE_REQUIRED.value,
                details={
                    "reconcile_gate_source": str(reconcile_src),
                    "reconcile_gate_details": dict(reconcile_det),
                },
            )
        else:
            res = executor.execute(req)

        storage.append_event(
            Event(
                ts_utc=str(intent.ts_utc),
                type=EventType.REAL_EXECUTION_DECIDED.value,
                reason_code=str(res.reason_code),
                source="REAL",
                correlation_id=str(cid.value),
                payload={
                    "intent_id": str(intent.intent_id),
                    "command_id": str(req.command_id),
                    "allowed": bool(res.allowed),
                    "status": str(res.status),
                    "details": dict(res.details),
                },
            )
        )

    return IntentRunResult(intent=intent, evaluation=ev, correlation_id=cid, emitted=True)