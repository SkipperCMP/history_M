from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional


ENTRY_TIMEOUT = "ENTRY_TIMEOUT"
PROTECTIVE_ORDER_STALE = "PROTECTIVE_ORDER_STALE"
RECOVERY_TIMEOUT = "RECOVERY_TIMEOUT"
RECONCILE_DATA_TOO_OLD = "RECONCILE_DATA_TOO_OLD"

ENTRY_TIMEOUT_SEC = 300.0
RECOVERY_TIMEOUT_SEC = 900.0
RECONCILE_DATA_TOO_OLD_SEC = 180.0


def parse_utc(value: object) -> Optional[datetime]:
    s = str(value or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def seconds_between_utc(older_utc: object, newer_utc: object) -> Optional[float]:
    older = parse_utc(older_utc)
    newer = parse_utc(newer_utc)
    if older is None or newer is None:
        return None
    return max(0.0, (newer - older).total_seconds())


def snapshot_age_sec(fetched_at_utc: object, *, now_utc: object | None = None) -> Optional[float]:
    now = parse_utc(now_utc) if now_utc is not None else datetime.now(timezone.utc)
    fetched = parse_utc(fetched_at_utc)
    if fetched is None:
        return None
    return max(0.0, (now - fetched).total_seconds())


def snapshot_freshness_status(
    fetched_at_utc: object,
    *,
    now_utc: object | None = None,
    max_age_sec: float = RECONCILE_DATA_TOO_OLD_SEC,
) -> str:
    age = snapshot_age_sec(fetched_at_utc, now_utc=now_utc)
    if age is None:
        return "UNKNOWN"
    if age > float(max_age_sec):
        return "STALE"
    return "FRESH"