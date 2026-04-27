from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Callable


STATE_SCHEMA_VERSION_V1 = 1

# --- CoreState schema v1 (0.1.x) -------------------------------------------
# Canonical set of keys allowed in CoreState.data when schema_version == 1.
# Any extension MUST bump schema_version (no silent schema growth).
CORE_STATE_V1_DATA_KEYS = frozenset(
    {
        "boot_count",
        "clock_mode",
        "last_boot_mode",
        "last_boot_ts_utc",
        "last_runtime_root_hash",
        "last_sim_tick_kind",
        "last_sim_tick_ts_utc",
        "now_source",
        "obs_window_last_tick_kind",
        "obs_window_last_tick_ts_utc",
        "obs_window_opened_ts_utc",
        "obs_window_status",
        "obs_window_ticks_seen",
        "replay_hash",
        "sim_ticks_seen",
        "time_bucket_kind",
        "time_bucket_start_ts_utc",
        "time_bucket_ticks_seen",
    }
)


def validate_core_state_v1_data(data: Dict[str, Any]) -> Optional[str]:
    if not isinstance(data, dict):
        return "data_not_dict"
    for k in data.keys():
        if not isinstance(k, str):
            return "key_not_str"
        if k not in CORE_STATE_V1_DATA_KEYS:
            return f"unknown_key:{k}"
    return None

class StateArtifactStatus:
    """Diagnostic status for runtime/state.json."""

    OK = "OK"
    MISSING = "MISSING"
    CORRUPT = "CORRUPT"
    INCOMPATIBLE = "INCOMPATIBLE"

    @staticmethod
    def is_valid(v: object) -> bool:
        return v in {
            StateArtifactStatus.OK,
            StateArtifactStatus.MISSING,
            StateArtifactStatus.CORRUPT,
            StateArtifactStatus.INCOMPATIBLE,
        }


@dataclass(frozen=True)
class CoreState:
    """Core SSOT state artifact (0.1.x).

    Persisted to runtime/state.json with schema versioning.
    """

    schema_version: int = STATE_SCHEMA_VERSION_V1
    data: Dict[str, Any] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.data is None:
            object.__setattr__(self, "data", {})

        if int(self.schema_version) == STATE_SCHEMA_VERSION_V1:
            reason = validate_core_state_v1_data(self.data)
            if reason is not None:
                raise ValueError(f"CoreState v1 data violates canonical schema: {reason}")

    def to_dict(self) -> dict:
        return {
            "schema_version": int(self.schema_version),
            "data": dict(self.data),
        }

    @staticmethod
    def from_dict(d: dict) -> Optional["CoreState"]:
        if not isinstance(d, dict):
            return None
        v = d.get("schema_version", STATE_SCHEMA_VERSION_V1)
        try:
            v_int = int(v)
        except Exception:
            return None
        if v_int != STATE_SCHEMA_VERSION_V1:
            return None
        data = d.get("data", {})
        if not isinstance(data, dict):
            return None
        try:
            return CoreState(schema_version=v_int, data=dict(data))
        except Exception:
            return None


# --- State schema migrations (0.1.x) ---------------------------------------
# IMPORTANT: Must stay in contracts/, because infra/ cannot import core/.
_STATE_MIGRATIONS: Dict[int, Callable[[dict], dict]] = {}


def register_state_migration(from_version: int, fn: Callable[[dict], dict]) -> None:
    if not isinstance(from_version, int):
        raise ValueError("from_version must be int")
    if from_version in _STATE_MIGRATIONS:
        raise ValueError(f"state migration from v{from_version} already registered")
    _STATE_MIGRATIONS[from_version] = fn


def migrate_state_dict(raw: dict, target_version: int = STATE_SCHEMA_VERSION_V1) -> Optional[dict]:
    """
    Migrate a raw state dict to target_version, if possible.

    Rules:
    - If schema_version missing -> treated as v1 (already compatible).
    - If schema_version == target -> returned as-is.
    - If schema_version < target -> chained migrations must exist.
    - If schema_version > target -> incompatible -> None.
    """
    if not isinstance(raw, dict):
        return None

    v = raw.get("schema_version", STATE_SCHEMA_VERSION_V1)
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
        fn = _STATE_MIGRATIONS.get(cur_v)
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
    data = d.get("data", {})
    if not isinstance(data, dict):
        data = {}

    # v0 had no frozen schema; v1 is frozen. Drop unknown keys on migration.
    filtered = {k: v for k, v in data.items() if isinstance(k, str) and k in CORE_STATE_V1_DATA_KEYS}

    return {"schema_version": STATE_SCHEMA_VERSION_V1, "data": dict(filtered)}


register_state_migration(0, _migrate_v0_to_v1)
