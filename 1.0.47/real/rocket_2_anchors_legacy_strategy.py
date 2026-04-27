from __future__ import annotations

from typing import Any, Dict, Optional

from contracts.intent import REAL_STRATEGY_ID_V070X, RealIntent
from real.intent_loop import create_intent, safe_mode_from_status


def produce_intent_from_status(
    *,
    ts_utc: str,
    status: dict | None,
) -> Optional[RealIntent]:
    """
    Legacy 0.7.4 scaffold producer.

    Source of decision is *explicit* runtime-provided signal in snapshot.status:
      status["real_strategy_signal"] = {"action": "...", "params": {...}, "explain": {...}}

    SAFE-first:
      if safe_mode is active (derived from status), produce NOOP (return None).

    NOTE:
      - This is not execution. It only produces intent.
      - Signal is intentionally explicit to avoid SIM indicator leakage into REAL.
      - Kept only as legacy/scaffold compatibility path after v1.0.30 split.
    """
    safe, source = safe_mode_from_status(status)
    if safe:
        return None

    if not isinstance(status, dict):
        return None

    sig = status.get("real_strategy_signal")
    if not isinstance(sig, dict):
        return None

    action = sig.get("action")
    if not isinstance(action, str) or not action.strip():
        return None

    params = sig.get("params")
    if not isinstance(params, dict):
        params = {}

    explain: Dict[str, Any] = {
        "producer": "rocket_2_anchors_legacy",
        "signal_source": "snapshot.status.real_strategy_signal",
        "safe_mode_source": source,
    }
    extra_explain = sig.get("explain")
    if isinstance(extra_explain, dict):
        explain["signal_explain"] = dict(extra_explain)

    return create_intent(
        ts_utc=str(ts_utc),
        strategy_id=REAL_STRATEGY_ID_V070X,
        action=str(action),
        params=dict(params),
        explain=explain,
    )