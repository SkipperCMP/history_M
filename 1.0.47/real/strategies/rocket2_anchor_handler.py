from __future__ import annotations

from typing import Any, Dict, Optional

from contracts.intent import REAL_STRATEGY_ID_V070X, RealIntent
from real.intent_loop import create_intent, safe_mode_from_status
from real.strategy_ownership import build_strategy_ownership
from real.strategy_registry import REAL_STRATEGY_REGISTRY
from real.strategy_runtime import StrategyInstanceState, client_order_id_prefix
from real.strategy_state_store import save_instance_state
from real.strategies.rocket2_anchor_contract import (
    ROCKET2_STATE_ENTERING,
    ROCKET2_STATE_TRIPLE_FORMED,
    infer_target_state,
    require_transition,
)
from real.strategies.rocket2_anchor_events import build_rocket2_signal_explain
from real.strategies.rocket2_anchor_recovery import (
    build_default_rocket2_protective_orders,
    derive_rocket2_instance_id,
    find_existing_rocket2_instance,
    seed_rocket2_recovery_view,
)
from real.strategies.rocket2_anchor_sizing import (
    default_rocket2_target_weights,
    normalize_rocket2_symbols,
    owned_assets_from_rocket2_symbols,
)


def produce_rocket2_intent(
    *,
    ts_utc: str,
    status: dict | None,
    runtime_root: Optional[str] = None,
) -> Optional[RealIntent]:
    safe, source = safe_mode_from_status(status)
    if safe:
        return None

    if not isinstance(status, dict):
        return None

    sig = status.get("real_strategy_signal")
    if not isinstance(sig, dict):
        return None

    action = str(sig.get("action") or "").strip().upper()
    if not action:
        return None

    params = sig.get("params")
    if not isinstance(params, dict):
        params = {}
    params = dict(params)

    symbols = normalize_rocket2_symbols(params)

    instance_id_hint = str(sig.get("instance_id") or params.get("instance_id") or "").strip()
    existing = find_existing_rocket2_instance(
        runtime_root=str(runtime_root) if runtime_root else None,
        instance_id_hint=instance_id_hint,
        symbols=symbols,
    )

    if existing is None:
        if action != "OPEN":
            return None

        instance_id = derive_rocket2_instance_id(ts_utc=str(ts_utc), params=params, symbols=symbols)
        origin_state = ROCKET2_STATE_TRIPLE_FORMED
        target_state = ROCKET2_STATE_ENTERING

        require_transition("IDLE", origin_state)
        require_transition(origin_state, target_state)

        merged_symbols = dict(symbols or {})
        target_weights = default_rocket2_target_weights(merged_symbols)
        owned_assets = owned_assets_from_rocket2_symbols(merged_symbols)
        allocated_qty: Dict[str, float] = {}
        owned_orders = []
    else:
        instance_id = str(existing.instance_id)
        origin_state = str(existing.state or "")
        target_state = infer_target_state(action)
        require_transition(origin_state, target_state)

        merged_symbols = dict(existing.symbols or {})
        for key, value in symbols.items():
            if str(value or "").strip():
                merged_symbols[key] = str(value).strip().upper()

        target_weights = dict(existing.target_weights or {})
        if not target_weights:
            target_weights = default_rocket2_target_weights(merged_symbols)

        owned_assets = list(existing.owned_assets or [])
        if not owned_assets:
            owned_assets = owned_assets_from_rocket2_symbols(merged_symbols)

        allocated_qty = dict(existing.allocated_qty or {})
        owned_orders = list(existing.owned_orders or [])

    recovery = existing.recovery if existing is not None else None
    if recovery is None:
        recovery = seed_rocket2_recovery_view()

    ownership = existing.ownership if existing is not None else None
    if ownership is None:
        ownership = build_strategy_ownership(
            strategy_id=REAL_STRATEGY_ID_V070X,
            instance_id=str(instance_id),
            source="strategy_instance_seed",
        )

    protective_orders = list(existing.protective_orders or []) if existing is not None else []
    if not protective_orders:
        protective_orders = build_default_rocket2_protective_orders(
            strategy_id=REAL_STRATEGY_ID_V070X,
            instance_id=str(instance_id),
            symbols=dict(merged_symbols),
        )

    state = StrategyInstanceState(
        instance_id=str(instance_id),
        strategy_id=REAL_STRATEGY_ID_V070X,
        state=str(target_state),
        symbols=dict(merged_symbols),
        owned_assets=list(owned_assets),
        target_weights=dict(target_weights),
        allocated_qty=dict(allocated_qty),
        owned_orders=list(owned_orders),
        protective_orders=list(protective_orders),
        recovery=recovery,
        ownership=ownership,
        schema_version=1,
        last_updated_utc=str(ts_utc),
    )

    if runtime_root:
        save_instance_state(str(runtime_root), state)

    out_params = dict(params)
    out_params["strategy_id"] = REAL_STRATEGY_ID_V070X
    out_params["instance_id"] = str(instance_id)
    out_params["origin_state"] = str(origin_state)
    out_params["target_state"] = str(target_state)
    out_params["symbols"] = dict(merged_symbols)
    out_params["target_weights"] = dict(target_weights)
    out_params["owned_assets"] = list(owned_assets)
    out_params["client_order_id_prefix"] = client_order_id_prefix(
        strategy_id=REAL_STRATEGY_ID_V070X,
        instance_id=str(instance_id),
    )

    explain = build_rocket2_signal_explain(
        instance_id=str(instance_id),
        origin_state=str(origin_state),
        target_state=str(target_state),
        safe_mode_source=str(source),
        extra_explain=sig.get("explain") if isinstance(sig.get("explain"), dict) else None,
    )

    return create_intent(
        ts_utc=str(ts_utc),
        strategy_id=REAL_STRATEGY_ID_V070X,
        action=str(action),
        params=out_params,
        explain=explain,
    )


def register_rocket2_handler() -> None:
    if REAL_STRATEGY_REGISTRY.get(REAL_STRATEGY_ID_V070X) is None:
        REAL_STRATEGY_REGISTRY.register(REAL_STRATEGY_ID_V070X, produce_rocket2_intent)