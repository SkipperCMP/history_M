from __future__ import annotations

from typing import Any


def _as_dict(value: Any) -> dict:
    return dict(value) if isinstance(value, dict) else {}


def build_real_final_acceptance_surface(status: dict | None) -> dict:
    """
    1.0.46: final acceptance / latency surface (derived; read-only).

    This surface does NOT add execution authority.
    It summarizes whether the current bounded REAL stack is ready for
    the already-allowed single-strategy autonomous trading mode.

    Inputs:
      - real_operator_gate
      - real_risk_execution_gate
      - real_operator_workflow
      - real_execution_attempt
      - real_strategy_operator_mode
      - strategy_signaling
      - performance_contracts
      - market_latency_summary
    """
    st = dict(status or {})

    operator_gate = _as_dict(st.get("real_operator_gate"))
    risk_gate = _as_dict(st.get("real_risk_execution_gate"))
    workflow = _as_dict(st.get("real_operator_workflow"))
    execution_attempt = _as_dict(st.get("real_execution_attempt"))
    operator_mode = _as_dict(st.get("real_strategy_operator_mode"))
    signaling = _as_dict(st.get("strategy_signaling"))
    performance = _as_dict(st.get("performance_contracts"))
    latency = _as_dict(st.get("market_latency_summary"))

    operator_mode_status = str(operator_mode.get("status") or "UNKNOWN")
    execution_mode = str(operator_gate.get("real_mode") or "disabled")
    operator_gate_ready = bool(operator_gate.get("ready"))
    workflow_status = str(workflow.get("status") or "NONE")
    execution_status = str(execution_attempt.get("status") or workflow.get("execution_status") or "NONE")
    risk_reason_code = str(risk_gate.get("risk_reason_code") or "RISK_OK")
    signaling_status = str(signaling.get("status") or "EMPTY")
    performance_status = str(performance.get("status") or "UNKNOWN")
    performance_checkpoint = str(performance.get("checkpoint") or "UNKNOWN")
    latency_decision = str(latency.get("decision") or "UNKNOWN")
    latency_reason_code = str(latency.get("reason_code") or "UNKNOWN")

    top_signal = _as_dict(signaling.get("top_signal"))
    top_strategy_id = str(top_signal.get("strategy_id") or "")

    batching_mode = "SERIAL_SINGLE_STRATEGY_V1"
    cancel_replace_mode = "EXPLICIT_REPLACE_CLOSE_ONLY"

    if performance_status == "OK" and latency_decision == "OK":
        overload_protection_status = "OK"
    elif performance_status == "DEGRADED" or latency_decision == "HARD":
        overload_protection_status = "BLOCKED"
    else:
        overload_protection_status = "ATTENTION"

    if operator_mode_status == "OBSERVE_ONLY":
        status_value = "BLOCKED"
        autonomous_trading_ready = False
        primary_reason_code = "OPERATOR_MODE_OBSERVE_ONLY"
        recommended_operator_action = (
            "Enable AUTOTRADE only after reviewing operator, latency, risk, and signaling surfaces."
        )
    elif operator_mode_status == "MANAGE_ONLY":
        status_value = "ATTENTION"
        autonomous_trading_ready = False
        primary_reason_code = "MANAGE_ONLY_ACTIVE"
        recommended_operator_action = (
            "Disable MANAGE_ONLY when you are ready for bounded autonomous REAL trading."
        )
    elif execution_mode not in {"skeleton", "binance_spot"}:
        status_value = "BLOCKED"
        autonomous_trading_ready = False
        primary_reason_code = "REAL_MODE_NOT_CONTROLLED_REAL"
        recommended_operator_action = (
            "Set MB_REAL_MODE to a controlled REAL mode before treating the stack as final-acceptance ready."
        )
    elif not operator_gate_ready:
        status_value = "BLOCKED"
        autonomous_trading_ready = False
        primary_reason_code = str(operator_gate.get("primary_reason_code") or "OPERATOR_GATE_NOT_READY")
        recommended_operator_action = str(
            operator_gate.get("summary")
            or "Resolve real operator gate blockers before trusting final acceptance readiness."
        )
    elif risk_reason_code != "RISK_OK":
        status_value = "BLOCKED"
        autonomous_trading_ready = False
        primary_reason_code = risk_reason_code
        recommended_operator_action = (
            "Resolve real risk execution gate blockers before enabling bounded autonomous REAL trading."
        )
    elif performance_status == "DEGRADED":
        status_value = "BLOCKED"
        autonomous_trading_ready = False
        primary_reason_code = str(performance.get("primary_reason_code") or "PERFORMANCE_DEGRADED")
        recommended_operator_action = str(
            performance.get("recommended_operator_action")
            or "Resolve degraded performance-contract diagnostics before final acceptance."
        )
    elif latency_decision == "HARD":
        status_value = "BLOCKED"
        autonomous_trading_ready = False
        primary_reason_code = latency_reason_code or "LATENCY_HARD_LIMIT"
        recommended_operator_action = (
            "Reduce market-data staleness / latency before treating the REAL stack as final-acceptance ready."
        )
    elif latency_decision == "UNKNOWN":
        status_value = "ATTENTION"
        autonomous_trading_ready = False
        primary_reason_code = "LATENCY_UNOBSERVABLE"
        recommended_operator_action = (
            "Wait for observable market latency diagnostics before treating final acceptance as complete."
        )
    elif signaling_status != "READY":
        status_value = "ATTENTION"
        autonomous_trading_ready = False
        primary_reason_code = "SIGNALING_NOT_READY"
        recommended_operator_action = (
            "Wait for strategy signaling inputs and a ready top signal before trusting autonomous REAL starts."
        )
    elif latency_decision == "WARN":
        status_value = "ATTENTION"
        autonomous_trading_ready = False
        primary_reason_code = latency_reason_code or "LATENCY_WARN"
        recommended_operator_action = (
            "Latency is observable but above the ideal acceptance threshold; review before enabling autonomous REAL trading."
        )
    else:
        status_value = "READY"
        autonomous_trading_ready = True
        primary_reason_code = "FINAL_ACCEPTANCE_READY"
        recommended_operator_action = (
            "Bounded autonomous REAL trading is ready for the single allowed strategy under current operator/risk/signaling constraints."
        )

    summary = (
        f"status={status_value} "
        f"operator_mode={operator_mode_status} "
        f"execution_mode={execution_mode} "
        f"operator_gate_ready={'YES' if operator_gate_ready else 'NO'} "
        f"risk={risk_reason_code} "
        f"signaling={signaling_status} "
        f"latency={latency_decision} "
        f"performance={performance_status} "
        f"overload={overload_protection_status} "
        f"top_strategy={top_strategy_id or '-'}"
    )

    return {
        "version": 1,
        "status": status_value,
        "release_line": "1.0.x",
        "autonomous_trading_ready": autonomous_trading_ready,
        "strategy_scope": "SINGLE_REAL_STRATEGY",
        "operator_mode": operator_mode_status,
        "execution_mode": execution_mode,
        "workflow_status": workflow_status,
        "execution_status": execution_status,
        "operator_gate_ready": operator_gate_ready,
        "risk_reason_code": risk_reason_code,
        "signaling_status": signaling_status,
        "top_strategy_id": top_strategy_id,
        "performance_status": performance_status,
        "performance_checkpoint": performance_checkpoint,
        "latency_decision": latency_decision,
        "latency_reason_code": latency_reason_code,
        "batching_mode": batching_mode,
        "cancel_replace_mode": cancel_replace_mode,
        "overload_protection_status": overload_protection_status,
        "primary_reason_code": primary_reason_code,
        "recommended_operator_action": recommended_operator_action,
        "summary": summary,
        "sources_checked": [
            "real_operator_gate",
            "real_risk_execution_gate",
            "real_operator_workflow",
            "real_execution_attempt",
            "real_strategy_operator_mode",
            "strategy_signaling",
            "performance_contracts",
            "market_latency_summary",
        ],
    }