from __future__ import annotations

from typing import Any, Dict


CURRENT_STRATEGY_STATE_SCHEMA_VERSION = 1
SUPPORTED_STRATEGY_STATE_SCHEMA_VERSIONS = {1}


def migrate_instance_state_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise TypeError("strategy state payload must be a dict")

    raw_version = payload.get("schema_version", 1)
    try:
        version = int(raw_version)
    except Exception as e:
        raise RuntimeError(f"invalid strategy state schema_version={raw_version!r}") from e

    if version not in SUPPORTED_STRATEGY_STATE_SCHEMA_VERSIONS:
        raise RuntimeError(
            f"unsupported strategy state schema_version={version}; "
            f"supported={sorted(SUPPORTED_STRATEGY_STATE_SCHEMA_VERSIONS)}"
        )

    out = dict(payload)

    if not isinstance(out.get("symbols"), dict):
        out["symbols"] = {}

    if not isinstance(out.get("owned_assets"), list):
        out["owned_assets"] = []

    if not isinstance(out.get("target_weights"), dict):
        out["target_weights"] = {}

    if not isinstance(out.get("allocated_qty"), dict):
        out["allocated_qty"] = {}

    if not isinstance(out.get("owned_orders"), list):
        out["owned_orders"] = []

    if not isinstance(out.get("protective_orders"), list):
        out["protective_orders"] = []

    if "recovery" not in out:
        out["recovery"] = None
    elif out.get("recovery") is not None and not isinstance(out.get("recovery"), dict):
        out["recovery"] = None

    if "ownership" not in out:
        out["ownership"] = None
    elif out.get("ownership") is not None and not isinstance(out.get("ownership"), dict):
        out["ownership"] = None

    out["instance_id"] = str(out.get("instance_id") or "")
    out["strategy_id"] = str(out.get("strategy_id") or "")
    out["state"] = str(out.get("state") or "")
    out["last_updated_utc"] = str(out.get("last_updated_utc") or "")
    out["schema_version"] = CURRENT_STRATEGY_STATE_SCHEMA_VERSION
    return out