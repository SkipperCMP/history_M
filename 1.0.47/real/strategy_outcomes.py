from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


OUTCOMES_DIR_NAME = "real_strategy_outcomes"
INDEX_FILENAME = "index.json"


@dataclass(frozen=True)
class StrategyOutcomeRecord:
    instance_id: str
    strategy_id: str
    pnl_quote: float
    duration_sec: float
    success: bool
    exit_reason: str
    closed_at_utc: str = ""
    metadata: Dict[str, Any] | None = None
    schema_version: int = 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": str(self.instance_id or ""),
            "strategy_id": str(self.strategy_id or ""),
            "pnl_quote": float(self.pnl_quote),
            "duration_sec": float(self.duration_sec),
            "success": bool(self.success),
            "exit_reason": str(self.exit_reason or ""),
            "closed_at_utc": str(self.closed_at_utc or ""),
            "metadata": dict(self.metadata or {}),
            "schema_version": int(self.schema_version),
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "StrategyOutcomeRecord":
        return cls(
            instance_id=str(payload.get("instance_id") or ""),
            strategy_id=str(payload.get("strategy_id") or ""),
            pnl_quote=float(payload.get("pnl_quote") or 0.0),
            duration_sec=float(payload.get("duration_sec") or 0.0),
            success=bool(payload.get("success")),
            exit_reason=str(payload.get("exit_reason") or ""),
            closed_at_utc=str(payload.get("closed_at_utc") or ""),
            metadata=dict(payload.get("metadata") or {}) if isinstance(payload.get("metadata"), dict) else {},
            schema_version=int(payload.get("schema_version") or 1),
        )


def _outcomes_dir(runtime_root: str) -> str:
    return os.path.join(str(runtime_root), OUTCOMES_DIR_NAME)


def _index_path(runtime_root: str) -> str:
    return os.path.join(_outcomes_dir(runtime_root), INDEX_FILENAME)


def _record_path(runtime_root: str, instance_id: str) -> str:
    return os.path.join(_outcomes_dir(runtime_root), f"outcome_{instance_id}.json")


def _atomic_write_json(path: str, payload: object) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp_path, path)


def _list_ids_from_index(path: str) -> List[str]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if not isinstance(payload, dict):
        return []
    items = payload.get("instance_ids")
    if not isinstance(items, list):
        return []
    out: List[str] = []
    for item in items:
        s = str(item or "").strip()
        if s:
            out.append(s)
    return sorted(set(out))


def list_outcome_instance_ids(runtime_root: str) -> List[str]:
    return _list_ids_from_index(_index_path(runtime_root))


def _write_index(runtime_root: str, instance_ids: List[str]) -> None:
    _atomic_write_json(
        _index_path(runtime_root),
        {
            "schema_version": 1,
            "instance_ids": sorted(set(str(x) for x in instance_ids if str(x).strip())),
        },
    )


def save_outcome_record(runtime_root: str, record: StrategyOutcomeRecord) -> None:
    instance_id = str(record.instance_id or "").strip()
    if not instance_id:
        raise ValueError("instance_id is required")
    if not str(record.strategy_id or "").strip():
        raise ValueError("strategy_id is required")
    _atomic_write_json(_record_path(runtime_root, instance_id), record.to_dict())
    ids = list_outcome_instance_ids(runtime_root)
    if instance_id not in ids:
        ids.append(instance_id)
    _write_index(runtime_root, ids)


def load_outcome_record(runtime_root: str, instance_id: str) -> Optional[StrategyOutcomeRecord]:
    path = _record_path(runtime_root, str(instance_id or ""))
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if not isinstance(payload, dict):
        return None
    return StrategyOutcomeRecord.from_dict(payload)


def list_outcome_records(runtime_root: str) -> List[StrategyOutcomeRecord]:
    out: List[StrategyOutcomeRecord] = []
    for instance_id in list_outcome_instance_ids(runtime_root):
        item = load_outcome_record(runtime_root, instance_id)
        if item is not None:
            out.append(item)
    return out


def classify_outcome_success(*, pnl_quote: float, exit_reason: str) -> bool:
    reason = str(exit_reason or "").strip().upper()
    if reason in {"TAKE_PROFIT", "TARGET_HIT", "WIN"}:
        return True
    if reason in {"STOP_LOSS", "CONTROLLED_CLOSE", "ERROR_HALT", "TIMEOUT", "LOSS"}:
        return False
    return float(pnl_quote) >= 0.0


def build_outcome_record(
    *,
    instance_id: str,
    strategy_id: str,
    pnl_quote: float,
    duration_sec: float,
    exit_reason: str,
    closed_at_utc: str = "",
    metadata: Optional[Dict[str, Any]] = None,
) -> StrategyOutcomeRecord:
    pnl_value = float(pnl_quote)
    duration_value = float(duration_sec)
    if not math.isfinite(pnl_value):
        raise ValueError("pnl_quote must be finite")
    if not math.isfinite(duration_value) or duration_value < 0.0:
        raise ValueError("duration_sec must be finite and non-negative")
    return StrategyOutcomeRecord(
        instance_id=str(instance_id or ""),
        strategy_id=str(strategy_id or ""),
        pnl_quote=pnl_value,
        duration_sec=duration_value,
        success=classify_outcome_success(pnl_quote=pnl_value, exit_reason=exit_reason),
        exit_reason=str(exit_reason or ""),
        closed_at_utc=str(closed_at_utc or ""),
        metadata=dict(metadata or {}),
    )