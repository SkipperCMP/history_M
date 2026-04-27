from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Optional

from contracts.intent import REAL_STRATEGY_ID_V070X
from real.strategy_runtime import (
    StrategyInstanceState,
    StrategyProtectiveOrderLink,
    StrategyRecoveryView,
    make_client_order_id,
)
from real.strategy_state_store import list_instance_states, load_instance_state
from real.strategies.rocket2_anchor_contract import ROCKET2_TERMINAL_STATES


def _canon_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def derive_rocket2_instance_id(ts_utc: str, params: Dict[str, Any], symbols: Dict[str, str]) -> str:
    explicit = str(params.get("instance_id") or "").strip()
    if explicit:
        return explicit

    seed = {
        "strategy_id": REAL_STRATEGY_ID_V070X,
        "ts_utc": str(ts_utc),
        "symbols": dict(symbols or {}),
        "portfolio_id": params.get("portfolio_id"),
        "symbol": params.get("symbol"),
    }
    digest = hashlib.sha256(_canon_json(seed).encode("utf-8")).hexdigest()
    return f"r2a_{digest[:12]}"


def find_existing_rocket2_instance(
    *,
    runtime_root: Optional[str],
    instance_id_hint: str,
    symbols: Dict[str, str],
) -> Optional[StrategyInstanceState]:
    if not runtime_root:
        return None

    if instance_id_hint:
        direct = load_instance_state(str(runtime_root), instance_id_hint)
        if direct is not None and str(direct.strategy_id) == REAL_STRATEGY_ID_V070X:
            return direct

    candidates = [
        item
        for item in list_instance_states(str(runtime_root))
        if str(item.strategy_id) == REAL_STRATEGY_ID_V070X and str(item.state) not in ROCKET2_TERMINAL_STATES
    ]

    if symbols:
        matched = []
        for item in candidates:
            ok = True
            for key, value in symbols.items():
                if not value:
                    continue
                if str((item.symbols or {}).get(key) or "").strip().upper() != str(value).strip().upper():
                    ok = False
                    break
            if ok:
                matched.append(item)
        if len(matched) == 1:
            return matched[0]

    if len(candidates) == 1:
        return candidates[0]

    return None


def seed_rocket2_recovery_view() -> StrategyRecoveryView:
    return StrategyRecoveryView(
        reconcile_status="PENDING",
        safe_to_resume=False,
        owned_confidence=0.0,
        external_mutation_detected=False,
        recommended_action="RUN_RECONCILE_BEFORE_RESUME",
        details={"source": "strategy_instance_seed"},
    )


def build_default_rocket2_protective_orders(
    *,
    strategy_id: str,
    instance_id: str,
    symbols: Dict[str, str],
) -> list[StrategyProtectiveOrderLink]:
    out: list[StrategyProtectiveOrderLink] = []
    for leg_id, symbol in sorted((symbols or {}).items()):
        sym = str(symbol or "").strip().upper()
        if not sym:
            continue

        parent_client_order_id = make_client_order_id(
            strategy_id=strategy_id,
            instance_id=str(instance_id),
            leg_id=str(leg_id),
            order_role="ENTRY",
            seq=1,
        )

        out.append(
            StrategyProtectiveOrderLink(
                parent_leg_id=str(leg_id),
                symbol=sym,
                protective_role="STOP",
                client_order_id=make_client_order_id(
                    strategy_id=strategy_id,
                    instance_id=str(instance_id),
                    leg_id=str(leg_id),
                    order_role="STOP",
                    seq=1,
                ),
                status="PLANNED",
                parent_client_order_id=parent_client_order_id,
            )
        )
        out.append(
            StrategyProtectiveOrderLink(
                parent_leg_id=str(leg_id),
                symbol=sym,
                protective_role="TP",
                client_order_id=make_client_order_id(
                    strategy_id=strategy_id,
                    instance_id=str(instance_id),
                    leg_id=str(leg_id),
                    order_role="TP",
                    seq=1,
                ),
                status="PLANNED",
                parent_client_order_id=parent_client_order_id,
            )
        )
    return out