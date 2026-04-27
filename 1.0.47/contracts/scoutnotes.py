from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import json
from typing import Any, Dict, List


def _parse_iso8601_utc(s: str) -> datetime:
    """Parse ISO-8601 UTC timestamp. Accepts 'Z'. Raises ValueError on failure."""
    s2 = s
    if s2.endswith("Z"):
        s2 = s2[:-1] + "+00:00"
    dt = datetime.fromisoformat(s2)
    if dt.tzinfo is None:
        raise ValueError("naive timestamp")
    off = dt.utcoffset()
    if off is None or off.total_seconds() != 0:
        raise ValueError("non-utc timestamp")
    return dt


@dataclass(frozen=True)
class ScoutNote:
    """ScoutNote: read-only analytical output of SIM.

    Contract source: docs/SIM_FRAMEWORK.md (ScoutNotes section).

    IMPORTANT:
    - MUST NOT contain trade commands (BUY/SELL/HOLD), targets, stops, or directional bias.
    - This is analytical context for diagnostics and strategy sandboxing.
    """

    timestamp_utc: str
    scope: str
    regime_summary: str
    key_metrics_snapshot: Dict[str, Any]
    anomaly_flags: List[str]
    confidence_level: int
    ttl_seconds: int
    source: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp_utc": self.timestamp_utc,
            "scope": self.scope,
            "regime_summary": self.regime_summary,
            "key_metrics_snapshot": dict(self.key_metrics_snapshot),
            "anomaly_flags": list(self.anomaly_flags),
            "confidence_level": int(self.confidence_level),
            "ttl_seconds": int(self.ttl_seconds),
            "source": self.source,
        }

    def expires_at_utc(self) -> datetime:
        dt = _parse_iso8601_utc(self.timestamp_utc)
        return dt + timedelta(seconds=int(self.ttl_seconds))

    def is_expired(self, *, now_utc: str) -> bool:
        now_dt = _parse_iso8601_utc(now_utc)
        return now_dt >= self.expires_at_utc()

    def fingerprint(self) -> str:
        """Stable fingerprint for hygiene (dedupe). Excludes timestamp and ttl."""
        data = {
            "scope": self.scope,
            "regime_summary": self.regime_summary,
            "key_metrics_snapshot": self.key_metrics_snapshot,
            "anomaly_flags": self.anomaly_flags,
            "confidence_level": self.confidence_level,
            "source": self.source,
        }
        raw = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:16]