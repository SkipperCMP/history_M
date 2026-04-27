from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Tuple


CONFIRM_DIRNAME = "confirm"


def _token_path(runtime_root: str, intent_id: str) -> Path:
    root = Path(runtime_root)
    return root / CONFIRM_DIRNAME / f"{intent_id}.json"


def is_intent_confirmed(*, runtime_root: str, intent_id: str) -> Tuple[bool, str, Dict[str, Any]]:
    """
    0.7.5: Deterministic manual confirm artifact (read-only).

    Confirmed iff token file exists:
      <runtime_root>/confirm/<intent_id>.json

    The file is human-created (e.g. via scripts/confirm_intent.py).
    Runtime/REAL code only reads this file.
    """
    p = _token_path(runtime_root, str(intent_id))

    if not p.exists():
        return False, "missing", {"path": str(p)}

    try:
        raw = p.read_text(encoding="utf-8")
    except Exception as e:
        return False, "read_error", {"path": str(p), "error": str(e)}

    try:
        data = json.loads(raw)
    except Exception:
        # Presence-only is deterministic, but malformed JSON is treated as NOT confirmed.
        return False, "invalid_json", {"path": str(p)}

    if not isinstance(data, dict):
        return False, "invalid_payload", {"path": str(p)}

    # Minimal sanity: must match intent_id.
    if str(data.get("intent_id", "")) != str(intent_id):
        return False, "intent_id_mismatch", {"path": str(p)}

    return True, "token_file", {"path": str(p), "actor": data.get("actor"), "ts_utc": data.get("ts_utc")}