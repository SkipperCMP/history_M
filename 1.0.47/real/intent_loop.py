from __future__ import annotations

from typing import Any, Dict, Optional

from contracts.events import Event, EventType
from contracts.ids import CorrelationId
from contracts.intent import IntentEvaluation, RealIntent, REAL_STRATEGY_ID_V070X, make_intent_id
from real.manual_confirm import is_intent_confirmed


INTENT_EVAL_VERSION_V1 = 1


def safe_mode_from_status(status: dict | None) -> tuple[bool, str]:
    """
    Determine safe_mode from snapshot.status.
    Priority:
      safe_mode_v2.status == "DEGRADED"
      legacy safe_mode == True
    """
    if not isinstance(status, dict):
        # 0.7.13: under uncertainty, prefer inactivity (SAFE-first).
        return True, "missing"

    sm2 = status.get("safe_mode_v2")
    if isinstance(sm2, dict):
        if str(sm2.get("status")).upper() == "DEGRADED":
            return True, "safe_mode_v2"

    if bool(status.get("safe_mode")):
        return True, "legacy_safe_mode"

    # 0.7.14: full submission to SAFE MODE and risk limits.
    # snapshot.status from build_snapshot includes risk_precheck/validation; treat violations as SAFE MODE.
    rp = status.get("risk_precheck")
    if isinstance(rp, dict):
        vios = rp.get("violations")
        if isinstance(vios, list) and len(vios) > 0:
            return True, "risk_precheck"
        if vios is not None and not isinstance(vios, list):
            # Invalid contract shape => uncertainty => SAFE.
            return True, "risk_precheck_bad"

    rpv = status.get("risk_precheck_validation")
    if isinstance(rpv, dict):
        ok = rpv.get("ok")
        if ok is False:
            return True, "risk_precheck_validation"

    return False, "normal"
    
    
def create_intent(
    *,
    ts_utc: str,
    strategy_id: str,
    action: str,
    params: Optional[Dict[str, Any]] = None,
    explain: Optional[Dict[str, Any]] = None,
) -> RealIntent:
    params2 = dict(params or {})
    explain2 = dict(explain or {})

    # 0.7.2: hard gate — ровно одна REAL стратегия (Rocket + 2 Anchors).
    if str(strategy_id) != REAL_STRATEGY_ID_V070X:
        raise ValueError(
            f"REAL_STRATEGY_NOT_ALLOWED: strategy_id={strategy_id!r} allowed={REAL_STRATEGY_ID_V070X!r}"
        )

    seed = {
        "ts_utc": str(ts_utc),
        "strategy_id": str(strategy_id),
        "action": str(action),
        "params": params2,
    }
    intent_id = make_intent_id(seed)

    return RealIntent(
        intent_id=str(intent_id),
        ts_utc=str(ts_utc),
        strategy_id=str(strategy_id),
        action=str(action),
        params=params2,
        explain=explain2,
        instance_id=None if not str(params2.get("instance_id") or "").strip() else str(params2.get("instance_id")),
        leg_id=None if not str(params2.get("leg_id") or "").strip() else str(params2.get("leg_id")),
        order_role=None if not str(params2.get("order_role") or "").strip() else str(params2.get("order_role")),
        restart_reconcile=bool(params2.get("restart_reconcile")),
        origin_state=None if not str(params2.get("origin_state") or "").strip() else str(params2.get("origin_state")),
    )


def evaluate_intent(
    *,
    intent: RealIntent,
    safe_mode: bool,
    policy_allowed: bool,
    armed: bool,
    manual_confirm: bool,
    autotrade_enabled: bool = False,
) -> IntentEvaluation:
    """
    0.7.0 intent-loop scaffold (no execution):
      decision -> policy evaluation -> arming -> manual confirm -> READY

    SAFE-first:
    - Any uncertainty/deny => do nothing (DENIED/NEED_* stages).
    """
    details: Dict[str, Any] = {
        "intent_id": intent.intent_id,
        "strategy_id": intent.strategy_id,
        "action": intent.action,
    }

    if bool(safe_mode):
        return IntentEvaluation(
            version=INTENT_EVAL_VERSION_V1,
            stage="DENIED",
            allowed=False,
            reason_code="SAFE_MODE",
            details={**details, "note": "safe_mode denies intent lifecycle (0.7.0 scaffold)"},
            policy_allowed=bool(policy_allowed),
            safe_mode=True,
            armed=bool(armed),
            manual_confirm=bool(manual_confirm),
        )

    if not bool(policy_allowed):
        return IntentEvaluation(
            version=INTENT_EVAL_VERSION_V1,
            stage="DENIED",
            allowed=False,
            reason_code="POLICY_DENIED",
            details={**details, "note": "policy denied intent (0.7.0 scaffold)"},
            policy_allowed=False,
            safe_mode=False,
            armed=bool(armed),
            manual_confirm=bool(manual_confirm),
        )

    if not bool(armed):
        return IntentEvaluation(
            version=INTENT_EVAL_VERSION_V1,
            stage="NEED_ARM",
            allowed=False,
            reason_code="ARMING_REQUIRED",
            details={**details, "note": "requires explicit arming before confirm"},
            policy_allowed=True,
            safe_mode=False,
            armed=False,
            manual_confirm=bool(manual_confirm),
        )

    if not bool(manual_confirm):
        if bool(autotrade_enabled) and str(intent.strategy_id) == REAL_STRATEGY_ID_V070X:
            return IntentEvaluation(
                version=INTENT_EVAL_VERSION_V1,
                stage="READY",
                allowed=True,
                reason_code="AUTOTRADE_READY",
                details={**details, "note": "ready-for-bounded-autotrade path"},
                policy_allowed=True,
                safe_mode=False,
                armed=True,
                manual_confirm=False,
            )

        return IntentEvaluation(
            version=INTENT_EVAL_VERSION_V1,
            stage="NEED_CONFIRM",
            allowed=False,
            reason_code="MANUAL_CONFIRM_REQUIRED",
            details={**details, "note": "manual confirm required"},
            policy_allowed=True,
            safe_mode=False,
            armed=True,
            manual_confirm=False,
        )

    return IntentEvaluation(
        version=INTENT_EVAL_VERSION_V1,
        stage="READY",
        allowed=True,
        reason_code="READY",
        details={**details, "note": "ready-for-manual-confirm path (no execution in 0.7.0 scaffold)"},
        policy_allowed=True,
        safe_mode=False,
        armed=True,
        manual_confirm=True,
    )


def evaluate_intent_from_status(
    *,
    intent: RealIntent,
    status: dict | None,
    policy_allowed: bool,
    armed: bool,
    manual_confirm: bool,
    autotrade_enabled: bool = False,
) -> IntentEvaluation:
    safe_mode, source = safe_mode_from_status(status)

    ev = evaluate_intent(
        intent=intent,
        safe_mode=safe_mode,
        policy_allowed=policy_allowed,
        armed=armed,
        manual_confirm=manual_confirm,
        autotrade_enabled=autotrade_enabled,
    )

    details = dict(ev.details or {})
    details["safe_mode_source"] = source

    return IntentEvaluation(
        version=ev.version,
        stage=ev.stage,
        allowed=ev.allowed,
        reason_code=ev.reason_code,
        details=details,
        policy_allowed=ev.policy_allowed,
        safe_mode=ev.safe_mode,
        armed=ev.armed,
        manual_confirm=ev.manual_confirm,
    )


def evaluate_intent_from_status_and_runtime(
    *,
    intent: RealIntent,
    status: dict | None,
    runtime_root: str,
    policy_allowed: bool,
    armed: bool,
    autotrade_enabled: bool = False,
) -> IntentEvaluation:
    """
    0.7.5: Evaluate intent using a single SAFE MODE source (snapshot.status)
    and deterministic manual confirm artifact (runtime token file).
    No execution. Diagnostics-only wiring.
    """
    safe_mode, safe_src = safe_mode_from_status(status)

    confirmed, confirm_src, confirm_details = is_intent_confirmed(
        runtime_root=str(runtime_root),
        intent_id=str(intent.intent_id),
    )

    ev = evaluate_intent(
        intent=intent,
        safe_mode=safe_mode,
        policy_allowed=policy_allowed,
        armed=armed,
        manual_confirm=bool(confirmed),
        autotrade_enabled=autotrade_enabled,
    )

    details = dict(ev.details or {})
    details["safe_mode_source"] = safe_src
    details["manual_confirm_source"] = confirm_src
    details["manual_confirm_details"] = dict(confirm_details)

    return IntentEvaluation(
        version=ev.version,
        stage=ev.stage,
        allowed=ev.allowed,
        reason_code=ev.reason_code,
        details=details,
        policy_allowed=ev.policy_allowed,
        safe_mode=ev.safe_mode,
        armed=ev.armed,
        manual_confirm=ev.manual_confirm,
    )
    

def emit_intent_events(
    *,
    storage,
    intent: RealIntent,
    evaluation: IntentEvaluation,
    correlation_id: CorrelationId,
) -> None:
    """
    0.7.1: Write intent lifecycle events into runtime events log (diagnostics-only).
    Must not trigger execution.
    """
    cid = str(correlation_id.value)

    storage.append_event(
        Event(
            ts_utc=str(intent.ts_utc),
            type=EventType.REAL_INTENT_CREATED.value,
            reason_code="OK",
            source="REAL",
            correlation_id=cid,
            payload={
                "intent_id": str(intent.intent_id),
                "strategy_id": str(intent.strategy_id),
                "action": str(intent.action),
                "params": dict(intent.params),
            },
        )
    )

    storage.append_event(
        Event(
            ts_utc=str(intent.ts_utc),
            type=EventType.REAL_INTENT_EVALUATED.value,
            reason_code=str(evaluation.reason_code),
            source="REAL",
            correlation_id=cid,
            payload={
                "intent_id": str(intent.intent_id),
                "version": int(evaluation.version),
                "stage": str(evaluation.stage),
                "allowed": bool(evaluation.allowed),
                "policy_allowed": evaluation.policy_allowed,
                "safe_mode": evaluation.safe_mode,
                "armed": evaluation.armed,
                "manual_confirm": evaluation.manual_confirm,
                "details": dict(evaluation.details),
            },
        )
    )

    # 0.7.6: Explicit confirmation event (replay/explain).
    if bool(evaluation.manual_confirm):
        det = dict(evaluation.details or {})
        mc_src = det.get("manual_confirm_source")
        mc_details = det.get("manual_confirm_details")
        if not isinstance(mc_details, dict):
            mc_details = {}

        storage.append_event(
            Event(
                ts_utc=str(intent.ts_utc),
                type=EventType.REAL_INTENT_CONFIRMED.value,
                reason_code="OK",
                source="REAL",
                correlation_id=cid,
                payload={
                    "intent_id": str(intent.intent_id),
                    "strategy_id": str(intent.strategy_id),
                    "manual_confirm_source": mc_src,
                    "manual_confirm_details": dict(mc_details),
                },
            )
        )