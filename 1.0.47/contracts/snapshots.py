from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Callable


SNAPSHOT_SCHEMA_VERSION_V1 = 1


@dataclass(frozen=True)
class CoreSnapshot:
    """
    Core Snapshot artifact (runtime/status.json).

    Top-level is schema-versioned to support deterministic replay across versions.
    """

    ts_utc: str
    status: Dict[str, Any]
    schema_version: int = SNAPSHOT_SCHEMA_VERSION_V1

    def to_dict(self) -> dict:
        return {
            "schema_version": int(self.schema_version),
            "ts_utc": str(self.ts_utc),
            "status": dict(self.status),
        }

    @staticmethod
    def from_dict(d: dict) -> Optional["CoreSnapshot"]:
        if not isinstance(d, dict):
            return None
        v = d.get("schema_version", 0)
        try:
            v_int = int(v)
        except Exception:
            return None
        if v_int != SNAPSHOT_SCHEMA_VERSION_V1:
            return None
        ts = d.get("ts_utc", "")
        status = d.get("status", {})
        if not isinstance(status, dict):
            return None
        return CoreSnapshot(ts_utc=str(ts), status=dict(status), schema_version=v_int)


# --- Snapshot schema migrations (0.4.12) -----------------------------------
# IMPORTANT: Must stay in contracts/, because infra/ cannot import core/.
_SNAPSHOT_MIGRATIONS: Dict[int, Callable[[dict], dict]] = {}


def register_snapshot_migration(from_version: int, fn: Callable[[dict], dict]) -> None:
    if not isinstance(from_version, int):
        raise ValueError("from_version must be int")
    if from_version in _SNAPSHOT_MIGRATIONS:
        raise ValueError(f"snapshot migration from v{from_version} already registered")
    _SNAPSHOT_MIGRATIONS[from_version] = fn


def migrate_snapshot_dict(raw: dict, target_version: int = SNAPSHOT_SCHEMA_VERSION_V1) -> Optional[dict]:
    """
    Migrate a raw snapshot dict to target_version, if possible.

    Rules:
    - If schema_version missing -> treated as v0.
    - If schema_version == target -> returned as-is.
    - If schema_version < target -> chained migrations must exist.
    - If schema_version > target -> incompatible -> None.
    """
    if not isinstance(raw, dict):
        return None

    v = raw.get("schema_version", 0)
    try:
        v_int = int(v)
    except Exception:
        return None

    if v_int == target_version:
        return raw
    if v_int > target_version:
        return None

    cur = dict(raw)
    cur_v = v_int
    while cur_v < target_version:
        fn = _SNAPSHOT_MIGRATIONS.get(cur_v)
        if fn is None:
            return None
        cur = fn(cur)
        v2 = cur.get("schema_version")
        try:
            cur_v = int(v2)
        except Exception:
            return None

    return cur if cur_v == target_version else None


def _migrate_v0_to_v1(d: dict) -> dict:
    # v0 snapshot had no schema_version and typically stored {"ts_utc": ..., "status": {...}}.
    ts = d.get("ts_utc", "")
    status = d.get("status", {})
    if not isinstance(status, dict):
        status = {}
    return {
        "schema_version": SNAPSHOT_SCHEMA_VERSION_V1,
        "ts_utc": str(ts),
        "status": dict(status),
    }


register_snapshot_migration(0, _migrate_v0_to_v1)
