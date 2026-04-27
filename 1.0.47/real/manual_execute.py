from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Tuple


EXECUTE_DIRNAME = "execute"


def _token_path(runtime_root: str, intent_id: str) -> Path:
    root = Path(runtime_root)
    return root / EXECUTE_DIRNAME / f"{intent_id}.json"


def is_intent_execution_permitted(*, runtime_root: str, intent_id: str) -> Tuple[bool, str, Dict[str, Any]]:
    """
    0.7.11: Deterministic manual execution-permit artifact (read-only).

    Permitted iff token file exists and minimally validates:
      <runtime_root>/execute/<intent_id>.json

    The file is human-created (e.g. via scripts/permit_execute.py).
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
        return False, "invalid_json", {"path": str(p)}

    if not isinstance(data, dict):
        return False, "invalid_payload", {"path": str(p)}

    if str(data.get("intent_id", "")) != str(intent_id):
        return False, "intent_id_mismatch", {"path": str(p)}

    allowed = data.get("allow")
    if allowed is not True:
        return False, "not_allowed", {"path": str(p), "allow": allowed}

    return True, "token_file", {"path": str(p), "actor": data.get("actor"), "ts_utc": data.get("ts_utc")}