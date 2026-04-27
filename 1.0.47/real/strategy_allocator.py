from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import List, Tuple


ALLOCATOR_DIR_NAME = "real_strategy_allocator"
RESERVATIONS_FILENAME = "reservations.json"


@dataclass(frozen=True)
class CapitalReservation:
    strategy_id: str
    instance_id: str
    amount_quote: float
    reserve_reason: str
    ts_utc: str

    def to_dict(self) -> dict:
        return {
            "strategy_id": str(self.strategy_id),
            "instance_id": str(self.instance_id),
            "amount_quote": float(self.amount_quote),
            "reserve_reason": str(self.reserve_reason),
            "ts_utc": str(self.ts_utc),
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "CapitalReservation":
        return cls(
            strategy_id=str(payload.get("strategy_id") or ""),
            instance_id=str(payload.get("instance_id") or ""),
            amount_quote=float(payload.get("amount_quote") or 0.0),
            reserve_reason=str(payload.get("reserve_reason") or ""),
            ts_utc=str(payload.get("ts_utc") or ""),
        )


def _allocator_dir(runtime_root: str) -> str:
    return os.path.join(str(runtime_root), ALLOCATOR_DIR_NAME)


def _reservations_path(runtime_root: str) -> str:
    return os.path.join(_allocator_dir(runtime_root), RESERVATIONS_FILENAME)


def _write_json(path: str, payload: object) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def list_reservations(runtime_root: str) -> List[CapitalReservation]:
    path = _reservations_path(runtime_root)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if not isinstance(payload, dict):
        return []
    items = payload.get("items")
    if not isinstance(items, list):
        return []
    out: List[CapitalReservation] = []
    for item in items:
        if isinstance(item, dict):
            out.append(CapitalReservation.from_dict(item))
    return out


def _save_reservations(runtime_root: str, items: List[CapitalReservation]) -> None:
    normalized: List[CapitalReservation] = []
    seen_instance_ids: set[str] = set()

    for item in items:
        instance_id = str(item.instance_id)
        if instance_id in seen_instance_ids:
            continue
        seen_instance_ids.add(instance_id)
        normalized.append(item)

    _write_json(
        _reservations_path(runtime_root),
        {
            "schema_version": 1,
            "items": [item.to_dict() for item in normalized],
        },
    )


def reserved_capital(runtime_root: str) -> float:
    return round(sum(float(item.amount_quote) for item in list_reservations(runtime_root)), 8)


def available_capital(*, runtime_root: str, equity_quote: float) -> float:
    return round(max(float(equity_quote) - reserved_capital(runtime_root), 0.0), 8)


def reserve_capital(
    *,
    runtime_root: str,
    reservation: CapitalReservation,
    equity_quote: float,
) -> Tuple[bool, dict]:
    requested = float(reservation.amount_quote)
    if requested <= 0:
        return False, {
            "reason_code": "RESERVE_AMOUNT_INVALID",
            "requested": requested,
        }

    all_items = list_reservations(runtime_root)
    same_instance = [item for item in all_items if str(item.instance_id) == str(reservation.instance_id)]
    other_items = [item for item in all_items if str(item.instance_id) != str(reservation.instance_id)]

    if same_instance:
        existing_strategy_ids = {str(item.strategy_id) for item in same_instance}
        if existing_strategy_ids != {str(reservation.strategy_id)}:
            return False, {
                "reason_code": "RESERVE_INSTANCE_STRATEGY_MISMATCH",
                "instance_id": str(reservation.instance_id),
                "existing_strategy_ids": sorted(existing_strategy_ids),
                "requested_strategy_id": str(reservation.strategy_id),
            }

    used_excluding_current = sum(float(item.amount_quote) for item in other_items)
    remaining_before = float(equity_quote) - used_excluding_current

    if requested > remaining_before:
        return False, {
            "reason_code": "RESERVE_EXHAUSTED",
            "requested": requested,
            "remaining": round(max(remaining_before, 0.0), 8),
        }

    items = list(other_items)
    items.append(reservation)
    _save_reservations(runtime_root, items)

    remaining_after = float(equity_quote) - sum(float(item.amount_quote) for item in items)
    return True, {
        "reason_code": "OK",
        "requested": requested,
        "remaining_after": round(max(remaining_after, 0.0), 8),
    }


def release_capital(*, runtime_root: str, instance_id: str) -> None:
    items = [item for item in list_reservations(runtime_root) if str(item.instance_id) != str(instance_id)]
    _save_reservations(runtime_root, items)