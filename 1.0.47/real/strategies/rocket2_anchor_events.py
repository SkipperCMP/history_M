from __future__ import annotations

from typing import Any, Dict, Optional


ROCKET2_EVENT_TRIPLE_FORMED = "ROCKET2_EVENT_TRIPLE_FORMED"
ROCKET2_EVENT_ENTERING_STARTED = "ROCKET2_EVENT_ENTERING_STARTED"
ROCKET2_EVENT_RESTORE_PENDING = "ROCKET2_EVENT_RESTORE_PENDING"
ROCKET2_EVENT_REPLACE_PENDING = "ROCKET2_EVENT_REPLACE_PENDING"
ROCKET2_EVENT_CONTROLLED_CLOSE = "ROCKET2_EVENT_CONTROLLED_CLOSE"


def build_rocket2_signal_explain(
    *,
    instance_id: str,
    origin_state: str,
    target_state: str,
    safe_mode_source: str,
    extra_explain: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    explain: Dict[str, Any] = {
        "producer": "rocket_2_anchors_handler",
        "signal_source": "snapshot.status.real_strategy_signal",
        "safe_mode_source": str(safe_mode_source),
        "instance": {
            "instance_id": str(instance_id),
            "origin_state": str(origin_state),
            "target_state": str(target_state),
        },
    }

    if isinstance(extra_explain, dict):
        explain["signal_explain"] = dict(extra_explain)

    return explain