from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any, Dict, Literal, Optional


IntentStage = Literal[
    "CREATED",
    "DENIED",
    "NEED_ARM",
    "NEED_CONFIRM",
    "READY",
]


# 0.7.x (One Real Strategy): единственная допустимая REAL стратегия по каталогу.
# Rocket + 2 Anchors (docs/STRATEGY_CATALOG.md).
REAL_STRATEGY_ID_V070X = "rocket_2_anchors"


def _canon_json(obj: Any) -> str:
    # Deterministic canonical JSON for stable hashing/replay.
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def make_intent_id(seed: Dict[str, Any]) -> str:
    # Deterministic id (replay-friendly): sha256 of canonical seed.
    h = hashlib.sha256(_canon_json(seed).encode("utf-8")).hexdigest()
    return f"intent_{h[:16]}"


@dataclass(frozen=True)
class RealIntent:
    """
    REAL intent: decision surface, NOT execution.

    0.7.0 scaffold notes:
    - Must be deterministic/replay-friendly.
    - Must not cause side effects by itself.

    1.0.38 foundation notes:
    - intent carries first-class strategy correlation fields for recovery / execution planning;
    - these fields duplicate canonical values that may also be present in params,
      but the explicit attributes make downstream integration safer and more observable.
    """
    intent_id: str
    ts_utc: str
    strategy_id: str
    action: str
    params: Dict[str, Any]
    explain: Dict[str, Any]
    instance_id: Optional[str] = None
    leg_id: Optional[str] = None
    order_role: Optional[str] = None
    restart_reconcile: bool = False
    origin_state: Optional[str] = None


@dataclass(frozen=True)
class IntentEvaluation:
    """
    Intent-loop evaluation result (diagnostics-first).

    0.7.0: no execution. READY means "could proceed to manual confirm/execute path",
    but the actual execution remains gated elsewhere.
    """
    version: int
    stage: IntentStage
    allowed: bool
    reason_code: str
    details: Dict[str, Any]
    policy_allowed: Optional[bool] = None
    safe_mode: Optional[bool] = None
    armed: Optional[bool] = None
    manual_confirm: Optional[bool] = None