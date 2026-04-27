from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List


TRACE_ITEM_SCHEMA_VERSION_V1: int = 1


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_trace_item_v1(item: Any) -> Dict[str, Any]:
    """
    0.5.16: Safety Trace Hardening (normalization).
    Guarantees minimal stable keys for UI/explain and diagnostics.

    Output keys (at minimum):
      - trace_schema_version (int)
      - ts_utc (str)
      - action (str)
      - initiator (str)
      - decision (str)
      - reason_code (str)
      - details (dict)
    """
    if not isinstance(item, dict):
        item = {"details": {"raw": str(item)}}

    out: Dict[str, Any] = dict(item)

    out["trace_schema_version"] = int(out.get("trace_schema_version", TRACE_ITEM_SCHEMA_VERSION_V1))

    ts = out.get("ts_utc")
    if not isinstance(ts, str) or not ts:
        out["ts_utc"] = _now_utc_iso()

    for k in ("action", "initiator", "decision", "reason_code"):
        v = out.get(k)
        if not isinstance(v, str) or not v:
            out[k] = "UNKNOWN"

    details = out.get("details")
    if not isinstance(details, dict):
        out["details"] = {"raw_details": str(details)}
    return out


class TraceStore:
    def __init__(self) -> None:
        self._items: List[Dict[str, Any]] = []

    def add(self, item: Dict[str, Any]) -> None:
        self._items.append(_normalize_trace_item_v1(item))

    def last(self, n: int = 200) -> List[Dict[str, Any]]:
        return self._items[-n:]
