from __future__ import annotations

from typing import Any, Dict, Tuple

from contracts.intent import RealIntent
from real.strategy_runtime import StrategyInstanceState, StrategyOwnershipView


OWNER_TYPE_STRATEGY = "STRATEGY"
OWNER_TYPE_MANUAL = "MANUAL"
OWNER_TYPE_RECOVERED = "RECOVERED"
OWNER_TYPE_UNKNOWN = "UNKNOWN"

OWNERSHIP_STATUS_OWNED = "OWNED"
OWNERSHIP_STATUS_MANUAL = "MANUAL"
OWNERSHIP_STATUS_RECOVERED = "RECOVERED"
OWNERSHIP_STATUS_UNKNOWN = "UNKNOWN"


def build_strategy_ownership(
    *,
    strategy_id: str,
    instance_id: str,
    source: str = "strategy_instance_seed",
) -> StrategyOwnershipView:
    return StrategyOwnershipView(
        owner_type=OWNER_TYPE_STRATEGY,
        owner_strategy_id=str(strategy_id),
        owner_instance_id=str(instance_id),
        ownership_status=OWNERSHIP_STATUS_OWNED,
        takeover_required=False,
        details={"source": str(source)},
    )


def evaluate_ownership_gate(
    *,
    state: StrategyInstanceState,
    intent: RealIntent,
) -> Tuple[bool, str, Dict[str, Any]]:
    params = dict(intent.params or {})
    explicit_takeover = bool(params.get("ownership_takeover"))

    ownership = state.ownership
    if ownership is None:
        return False, "ownership_missing", {
            "instance_id": str(state.instance_id),
            "strategy_id": str(intent.strategy_id),
            "state": str(state.state),
            "explicit_takeover": bool(explicit_takeover),
        }

    owner_type = str(ownership.owner_type or "").strip().upper() or OWNER_TYPE_UNKNOWN
    owner_strategy_id = str(ownership.owner_strategy_id or "")
    owner_instance_id = str(ownership.owner_instance_id or "")
    ownership_status = str(ownership.ownership_status or "").strip().upper() or OWNERSHIP_STATUS_UNKNOWN
    takeover_required = bool(ownership.takeover_required)

    details = {
        "instance_id": str(state.instance_id),
        "strategy_id": str(intent.strategy_id),
        "state": str(state.state),
        "owner_type": owner_type,
        "owner_strategy_id": owner_strategy_id,
        "owner_instance_id": owner_instance_id,
        "ownership_status": ownership_status,
        "takeover_required": takeover_required,
        "explicit_takeover": bool(explicit_takeover),
        "last_updated_utc": str(state.last_updated_utc or ""),
    }

    if explicit_takeover:
        return True, "explicit_takeover", details

    if (
        owner_type == OWNER_TYPE_STRATEGY
        and owner_strategy_id == str(intent.strategy_id)
        and owner_instance_id == str(state.instance_id)
        and not takeover_required
    ):
        return True, "persisted_ownership", details

    return False, "persisted_ownership", details