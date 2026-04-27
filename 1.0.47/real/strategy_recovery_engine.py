from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, List, Set

from real.strategy_exchange_snapshot import StrategyExchangeSnapshot
from real.strategy_runtime import (
    StrategyInstanceState,
    StrategyRecoveryView,
    client_order_id_prefix,
    parse_client_order_id,
)
from real.strategy_state_store import save_instance_state
from real.strategy_timeout_policy import (
    ENTRY_TIMEOUT,
    ENTRY_TIMEOUT_SEC,
    RECOVERY_TIMEOUT,
    RECOVERY_TIMEOUT_SEC,
    RECONCILE_DATA_TOO_OLD,
    RECONCILE_DATA_TOO_OLD_SEC,
    seconds_between_utc,
    snapshot_age_sec,
    snapshot_freshness_status,
)


_FILLED_ORDER_STATUSES = {"FILLED"}
_ENTRY_PENDING_STATES = {"ENTERING"}
_PENDING_RECOVERY_STATES = {"RESTORE_PENDING", "REPLACE_PENDING", "CONTROLLED_CLOSE"}


def _is_filled_order_status(value: Any) -> bool:
    return str(value or "").strip().upper() in _FILLED_ORDER_STATUSES


def _asset_qty_positive(item: Dict[str, Any]) -> bool:
    try:
        free = float(item.get("free", 0.0) or 0.0)
        locked = float(item.get("locked", 0.0) or 0.0)
    except Exception:
        return False
    return (free + locked) > 0.0


def reconcile_instance(
    *,
    state: StrategyInstanceState,
    exchange_snapshot: StrategyExchangeSnapshot,
) -> Dict[str, Any]:
    prefix = client_order_id_prefix(strategy_id=state.strategy_id, instance_id=state.instance_id)

    owned_orders: List[Dict[str, Any]] = []
    malformed_owned_orders: List[Dict[str, Any]] = []
    seen_legs: Set[str] = set()
    open_protective_ids: Set[str] = set()
    tracked_protective_ids: Set[str] = set()
    triggered_protective_ids: Set[str] = set()

    for item in exchange_snapshot.iter_open_orders():
        coid = item.get("clientOrderId")
        if not isinstance(coid, str):
            continue
        if not coid.startswith(prefix + ":"):
            continue

        parsed = parse_client_order_id(coid)
        if parsed is None:
            malformed_owned_orders.append(dict(item))
            continue

        owned_orders.append(dict(item))
        leg_id = str(parsed.get("leg_id") or "")
        if leg_id:
            seen_legs.add(leg_id)

        order_role = str(parsed.get("order_role") or "").strip().upper()
        if order_role in {"STOP", "TP"}:
            open_protective_ids.add(str(coid))
            tracked_protective_ids.add(str(coid))

    for item in exchange_snapshot.iter_all_orders():
        coid = item.get("clientOrderId")
        if not isinstance(coid, str):
            continue
        if not coid.startswith(prefix + ":"):
            continue

        parsed = parse_client_order_id(coid)
        if parsed is None:
            malformed_owned_orders.append(dict(item))
            continue

        owned_orders.append(dict(item))
        leg_id = str(parsed.get("leg_id") or "")
        if leg_id:
            seen_legs.add(leg_id)

        order_role = str(parsed.get("order_role") or "").strip().upper()
        if order_role in {"STOP", "TP"}:
            tracked_protective_ids.add(str(coid))
            if _is_filled_order_status(item.get("status")):
                triggered_protective_ids.add(str(coid))

    for item in exchange_snapshot.iter_trades():
        coid = item.get("clientOrderId")
        if not isinstance(coid, str):
            continue
        if coid in tracked_protective_ids or coid.startswith(prefix + ":"):
            parsed = parse_client_order_id(coid)
            if parsed is None:
                continue
            order_role = str(parsed.get("order_role") or "").strip().upper()
            if order_role in {"STOP", "TP"}:
                triggered_protective_ids.add(str(coid))

    expected_assets = {str(x).upper() for x in (state.owned_assets or []) if str(x).strip()}
    present_assets: Set[str] = set()

    for item in exchange_snapshot.balances:
        if not isinstance(item, dict):
            continue
        asset = str(item.get("asset") or "").upper()
        if asset in expected_assets and _asset_qty_positive(item):
            present_assets.add(asset)

    if expected_assets:
        owned_confidence = float(len(present_assets)) / float(len(expected_assets))
    else:
        owned_confidence = 1.0 if owned_orders else 0.0

    external_mutation_detected = bool(malformed_owned_orders)

    expected_protective_ids = {
        str(link.client_order_id)
        for link in (state.protective_orders or [])
        if str(link.client_order_id or "").strip()
    }
    protected_state = str(state.state or "").strip().upper() in {
        "ACTIVE",
        "RESTORE_PENDING",
        "REPLACE_PENDING",
        "CONTROLLED_CLOSE",
    }
    protective_required = bool(expected_protective_ids) and protected_state and bool(present_assets)
    missing_protective_ids = sorted(expected_protective_ids - open_protective_ids)

    state_last_updated_utc = str(state.last_updated_utc or "").strip()
    if state_last_updated_utc:
        snapshot_age = snapshot_age_sec(
            exchange_snapshot.fetched_at_utc,
            now_utc=state_last_updated_utc,
        )
        snapshot_freshness = snapshot_freshness_status(
            exchange_snapshot.fetched_at_utc,
            now_utc=state_last_updated_utc,
            max_age_sec=RECONCILE_DATA_TOO_OLD_SEC,
        )
    else:
        snapshot_age = None
        snapshot_freshness = "UNKNOWN"

    state_age = seconds_between_utc(state.last_updated_utc, exchange_snapshot.fetched_at_utc)

    if triggered_protective_ids:
        protective_status = "TRIGGERED_OFFLINE"
    elif not protective_required:
        protective_status = "NOT_REQUIRED"
    elif missing_protective_ids:
        protective_status = "MISSING"
    else:
        protective_status = "OK"

    state_name = str(state.state or "").strip().upper()
    offline_protective_fill_detected = bool(triggered_protective_ids)

    if snapshot_freshness == "STALE":
        reconcile_status = RECONCILE_DATA_TOO_OLD
        safe_to_resume = False
        recommended_action = "WAIT_FOR_FRESH_EXCHANGE_SNAPSHOT"
    elif state_name in _ENTRY_PENDING_STATES and (state_age is not None and state_age > ENTRY_TIMEOUT_SEC) and not present_assets:
        reconcile_status = ENTRY_TIMEOUT
        safe_to_resume = False
        recommended_action = "REVIEW_ENTRY_TIMEOUT"
    elif state_name in _PENDING_RECOVERY_STATES and (state_age is not None and state_age > RECOVERY_TIMEOUT_SEC):
        reconcile_status = RECOVERY_TIMEOUT
        safe_to_resume = False
        recommended_action = "REVIEW_RECOVERY_TIMEOUT"
    elif external_mutation_detected:
        reconcile_status = "EXTERNAL_MUTATION"
        safe_to_resume = False
        recommended_action = "REVIEW_EXTERNAL_MUTATION"
    elif offline_protective_fill_detected:
        reconcile_status = "PROTECTIVE_TRIGGERED_OFFLINE"
        safe_to_resume = False
        recommended_action = "REVIEW_PROTECTIVE_OUTCOME"
    elif protective_status == "MISSING":
        reconcile_status = "PROTECTIVE_MISSING"
        safe_to_resume = False
        recommended_action = "RESTORE_PROTECTION"
    elif owned_confidence >= 1.0:
        reconcile_status = "OK"
        safe_to_resume = True
        recommended_action = "RESUME_STRATEGY"
    elif owned_confidence > 0.0:
        reconcile_status = "PARTIAL"
        safe_to_resume = False
        recommended_action = "REVIEW_AND_RESTORE"
    elif owned_orders:
        reconcile_status = "DIVERGED"
        safe_to_resume = False
        recommended_action = "REVIEW_ORDER_OWNERSHIP"
    else:
        reconcile_status = "UNSAFE"
        safe_to_resume = False
        recommended_action = "CONTROLLED_REVIEW_REQUIRED"

    return {
        "instance_id": state.instance_id,
        "strategy_id": state.strategy_id,
        "reconcile_status": reconcile_status,
        "safe_to_resume": safe_to_resume,
        "owned_confidence": round(float(owned_confidence), 4),
        "external_mutation_detected": external_mutation_detected,
        "recommended_action": recommended_action,
        "expected_assets": sorted(expected_assets),
        "present_assets": sorted(present_assets),
        "owned_orders_count": len(owned_orders),
        "owned_leg_ids": sorted(seen_legs),
        "malformed_owned_orders_count": len(malformed_owned_orders),
        "protective_status": protective_status,
        "protective_orders_count": len(expected_protective_ids),
        "open_protective_orders_count": len(open_protective_ids),
        "tracked_protective_orders_count": len(tracked_protective_ids),
        "missing_protective_order_ids": list(missing_protective_ids),
        "offline_protective_fill_detected": offline_protective_fill_detected,
        "triggered_protective_order_ids": sorted(triggered_protective_ids),
        "snapshot_age_sec": None if snapshot_age is None else round(float(snapshot_age), 3),
        "snapshot_freshness_status": snapshot_freshness,
        "state_age_sec": None if state_age is None else round(float(state_age), 3),
        "fetched_at_utc": str(exchange_snapshot.fetched_at_utc or ""),
    }


def build_recovery_view(
    *,
    state: StrategyInstanceState,
    exchange_snapshot: StrategyExchangeSnapshot,
) -> StrategyRecoveryView:
    result = reconcile_instance(state=state, exchange_snapshot=exchange_snapshot)
    return StrategyRecoveryView(
        reconcile_status=str(result.get("reconcile_status") or "UNSAFE"),
        safe_to_resume=bool(result.get("safe_to_resume")),
        owned_confidence=float(result.get("owned_confidence") or 0.0),
        external_mutation_detected=bool(result.get("external_mutation_detected")),
        recommended_action=str(result.get("recommended_action") or "CONTROLLED_REVIEW_REQUIRED"),
        details={
            "expected_assets": list(result.get("expected_assets") or []),
            "present_assets": list(result.get("present_assets") or []),
            "owned_orders_count": int(result.get("owned_orders_count") or 0),
            "owned_leg_ids": list(result.get("owned_leg_ids") or []),
            "malformed_owned_orders_count": int(result.get("malformed_owned_orders_count") or 0),
            "protective_status": str(result.get("protective_status") or "NOT_REQUIRED"),
            "protective_orders_count": int(result.get("protective_orders_count") or 0),
            "open_protective_orders_count": int(result.get("open_protective_orders_count") or 0),
            "tracked_protective_orders_count": int(result.get("tracked_protective_orders_count") or 0),
            "missing_protective_order_ids": list(result.get("missing_protective_order_ids") or []),
            "offline_protective_fill_detected": bool(result.get("offline_protective_fill_detected")),
            "triggered_protective_order_ids": list(result.get("triggered_protective_order_ids") or []),
            "snapshot_age_sec": result.get("snapshot_age_sec"),
            "snapshot_freshness_status": str(result.get("snapshot_freshness_status") or "UNKNOWN"),
            "state_age_sec": result.get("state_age_sec"),
            "fetched_at_utc": str(result.get("fetched_at_utc") or ""),
        },
    )


def reconcile_and_persist_instance(
    *,
    runtime_root: str,
    state: StrategyInstanceState,
    exchange_snapshot: StrategyExchangeSnapshot,
) -> StrategyInstanceState:
    recovery = build_recovery_view(state=state, exchange_snapshot=exchange_snapshot)
    updated = replace(
        state,
        recovery=recovery,
        last_updated_utc=str(exchange_snapshot.fetched_at_utc or state.last_updated_utc or ""),
    )
    save_instance_state(str(runtime_root), updated)
    return updated