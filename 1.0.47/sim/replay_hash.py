from __future__ import annotations

import hashlib
import json
from typing import Any


def compute_replay_hash_v1(*, replay_context: dict[str, Any]) -> str:
    """
    Deterministic replay hash (spec v1).

    Design:
    - Hash is stable for the same replay_context (sorted JSON).
    - Hash must NOT depend on wall-clock timestamps.
    - Hash should encode run configuration (strategy/scenario/fidelity/hints/tpsl/etc.).
    """
    blob = json.dumps(replay_context, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    h = hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]
    return "replay_" + h