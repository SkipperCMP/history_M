from __future__ import annotations
import os

from contracts.intent import REAL_STRATEGY_ID_V070X
from contracts.real import ExecutionRequest, ExecutionResult, RealExecutorReasonCode
from real.adapters import BinanceSpotAdapter, BinanceSpotConfig
from real.enforcement import evaluate_real_execute_gate
from real.risk import evaluate_real_execution_risk_gate


def _env_truthy(name: str, default: str = "") -> bool:
    v = os.environ.get(name, default)
    v = str(v).strip().lower()
    return v in {"1", "true", "yes", "on"}


def _build_binance_spot_adapter() -> BinanceSpotAdapter:
    api_key = str(os.environ.get("MB_BINANCE_API_KEY", "")).strip()
    api_secret = str(os.environ.get("MB_BINANCE_API_SECRET", "")).strip()
    if not api_key or not api_secret:
        raise RuntimeError("missing Binance API credentials")

    base_url = str(os.environ.get("MB_BINANCE_BASE_URL", "https://api.binance.com")).strip() or "https://api.binance.com"
    timeout_raw = str(os.environ.get("MB_BINANCE_TIMEOUT_SEC", "10")).strip() or "10"
    try:
        timeout_sec = float(timeout_raw)
    except Exception as e:
        raise RuntimeError(f"invalid MB_BINANCE_TIMEOUT_SEC={timeout_raw!r}") from e

    adapter = BinanceSpotAdapter(
        BinanceSpotConfig(
            api_key=api_key,
            api_secret=api_secret,
            base_url=base_url,
            timeout_sec=timeout_sec,
        )
    )
    adapter.set_exchange_info(adapter.get_exchange_info())
    return adapter


def _is_allowed_autotrade_strategy(strategy_id: str) -> bool:
    return str(strategy_id or "").strip() == REAL_STRATEGY_ID_V070X


def _build_binance_order_payload(req: ExecutionRequest) -> dict:
    params = dict(req.params or {})
    symbol = params.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        raise RuntimeError("payload.symbol missing")

    action = str(req.action or "").strip().upper()
    side = params.get("side")
    if not isinstance(side, str) or not side.strip():
        if action == "OPEN":
            side = "BUY"
        elif action == "CLOSE":
            side = "SELL"
        else:
            raise RuntimeError("payload.side missing")
    side = str(side).strip().upper()
    if side not in {"BUY", "SELL"}:
        raise RuntimeError(f"unsupported side={side!r}")

    order_type = params.get("type", params.get("order_type", "MARKET"))
    order_type = str(order_type).strip().upper() or "MARKET"

    payload = {
        "symbol": symbol.strip().upper(),
        "side": side,
        "type": order_type,
        "newClientOrderId": str(req.command_id),
    }

    quantity = params.get("quantity", params.get("qty"))
    quote_order_qty = params.get("quoteOrderQty", params.get("quote_qty"))
    if quantity is not None:
        payload["quantity"] = quantity
    if quote_order_qty is not None:
        payload["quoteOrderQty"] = quote_order_qty

    if payload.get("type") == "MARKET":
        if ("quantity" not in payload) and ("quoteOrderQty" not in payload):
            raise RuntimeError("MARKET order requires quantity or quoteOrderQty")
        return payload

    price = params.get("price")
    tif = params.get("timeInForce", "GTC")
    if price is None or quantity is None:
        raise RuntimeError(f"{payload.get('type')} order requires price and quantity")
    payload["price"] = price
    payload["quantity"] = quantity
    payload["timeInForce"] = tif
    return payload


def execute(req: ExecutionRequest) -> ExecutionResult:
    """
    REAL execution entrypoint.

    Safety invariants:
    - Default must be SAFE (deny).
    - PANIC STOP has the highest priority.
    - SAFE MODE denies by default unless explicitly disabled by operator.
    - 0.6.0: "skeleton" mode supports a gated acceptance path (no network calls).
    - 1.0.3: bounded autotrade is allowed only for the single REAL strategy:
      * explicit mode enable (MB_REAL_MODE=skeleton|binance_spot)
      * arming gate (MB_REAL_ARMED=1)
      * either operator manual confirm (initiator=human) or explicit bounded autotrade (initiator=system)
      * policy must ALLOW REAL_EXECUTE for this exact context
    """
    # Highest priority: PANIC STOP
    if _env_truthy("MB_PANIC_STOP", default="0"):
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.PANIC_STOP_ACTIVE.value,
            details={"mode": "panic-stop"},
        )

    # SAFE MODE (still default ON)
    if _env_truthy("MB_REAL_SAFE_MODE", default="1"):
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.SAFE_MODE_OBSERVABILITY_ONLY.value,
            details={"mode": "safe-mode"},
        )

    # 1.0.1: execution mode gate (controlled REAL modes only)
    mode = str(os.environ.get("MB_REAL_MODE", "")).strip().lower()
    if mode not in {"skeleton", "binance_spot"}:
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.REAL_MODE_DISABLED.value,
            details={"mode": mode or "disabled", "allowed_modes": ["skeleton", "binance_spot"]},
        )

    # Arming gate (explicit opt-in)
    armed = _env_truthy("MB_REAL_ARMED", default="0")
    if not armed:
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.REAL_ARMING_REQUIRED.value,
            details={"mode": mode or "disabled"},
        )

    params = dict(req.params or {})
    strategy_id = str(params.get("strategy_id", "")).strip()
    manual_confirm = bool(req.initiator == "human" and bool(params.get("manual_confirm")))
    system_autotrade = bool(req.initiator == "system")
    autotrade_enabled = _env_truthy("MB_REAL_AUTOTRADE_ENABLED", default="0")

    # Human path keeps manual confirm boundary.
    if req.initiator == "human":
        if not manual_confirm:
            return ExecutionResult(
                allowed=False,
                status="DENIED",
                reason_code=RealExecutorReasonCode.REAL_MANUAL_CONFIRM_REQUIRED.value,
                details={"mode": mode or "disabled", "initiator": req.initiator},
            )

    # System path is allowed only for bounded autotrade of the single REAL strategy.
    if system_autotrade:
        if not autotrade_enabled:
            return ExecutionResult(
                allowed=False,
                status="DENIED",
                reason_code="REAL_AUTOTRADE_DISABLED",
                details={"mode": mode or "disabled", "initiator": req.initiator},
            )
        if not _is_allowed_autotrade_strategy(strategy_id):
            return ExecutionResult(
                allowed=False,
                status="DENIED",
                reason_code="REAL_AUTOTRADE_STRATEGY_NOT_ALLOWED",
                details={
                    "mode": mode or "disabled",
                    "initiator": req.initiator,
                    "strategy_id": strategy_id,
                    "allowed_strategy_id": REAL_STRATEGY_ID_V070X,
                },
            )

    # 0.7.11: deterministic execution-permit token gate.
    # Human path reads an explicit runtime token; bounded autotrade path must still carry exec_token=True.
    exec_token = bool(params.get("exec_token"))
    if not exec_token:
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.REAL_EXECUTE_TOKEN_REQUIRED.value,
            details={"mode": mode or "disabled", "note": "exec_token required"},
        )

    # Policy allow (deny-by-default preserved; explicit allow only for armed+confirm human path)
    gate = evaluate_real_execute_gate(
        initiator=str(req.initiator),
        manual_confirm=bool(manual_confirm),
        autotrade_enabled=bool(system_autotrade and autotrade_enabled),
        strategy_id=str(strategy_id),
    )

    if not gate.allowed:
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.REAL_POLICY_DENIED.value,
            details={
                "mode": mode or "disabled",
                **dict(gate.details or {}),
            },
        )

    # 0.9.3: explicit risk execution gate.
    risk_gate = evaluate_real_execution_risk_gate(risk_reason_code=str(req.reason_code or ""))
    if not risk_gate.allowed:
        mapped_reason = (
            RealExecutorReasonCode.REAL_RISK_REASON_UNKNOWN.value
            if str(risk_gate.reason_code) == "REAL_RISK_REASON_UNKNOWN"
            else RealExecutorReasonCode.REAL_RISK_DENIED.value
        )
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=mapped_reason,
            details={
                "mode": mode or "disabled",
                **dict(risk_gate.details or {}),
            },
        )

    if mode == "skeleton":
        # Skeleton acceptance: NO network call, NO side-effects.
        return ExecutionResult(
            allowed=True,
            status="ACCEPTED",
            reason_code=RealExecutorReasonCode.REAL_SKELETON_ACCEPTED.value,
            details={
                "mode": "skeleton",
                "note": "accepted-by-skeleton (no-network, no-side-effects)",
                "action": req.action,
                "command_id": req.command_id,
            },
        )

    try:
        payload = _build_binance_order_payload(
            ExecutionRequest(
                ts_utc=req.ts_utc,
                command_id=req.command_id,
                initiator=req.initiator,
                action=req.action,
                params=params,
                reason_code=req.reason_code,
            )
        )
    except Exception as e:
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.REAL_ORDER_PAYLOAD_INVALID.value,
            details={
                "mode": mode,
                "error": str(e),
                "action": req.action,
                "command_id": req.command_id,
            },
        )

    try:
        adapter = _build_binance_spot_adapter()
    except Exception as e:
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.REAL_EXCHANGE_CONFIG_MISSING.value,
            details={
                "mode": mode,
                "error": str(e),
                "adapter": "binance_spot",
            },
        )

    try:
        order_result = adapter.place_order(payload)
    except Exception as e:
        return ExecutionResult(
            allowed=False,
            status="DENIED",
            reason_code=RealExecutorReasonCode.REAL_EXCHANGE_SUBMIT_FAILED.value,
            details={
                "mode": mode,
                "error": repr(e),
                "adapter": "binance_spot",
                "order_payload": dict(payload),
            },
        )

    return ExecutionResult(
        allowed=True,
        status="ACCEPTED",
        reason_code=RealExecutorReasonCode.REAL_LIVE_ORDER_SUBMITTED.value,
        details={
            "mode": mode,
            "adapter": "binance_spot",
            "action": req.action,
            "command_id": req.command_id,
            "order_payload": dict(payload),
            "exchange_response": dict(order_result),
        },
    )