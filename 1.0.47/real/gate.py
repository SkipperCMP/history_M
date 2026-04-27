from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class GateDecision:
    """
    Internal decision object for REAL gating (0.7.x).

    - allowed: final allow/deny
    - reason_code: canonical reason code for the caller
    - would_block: enforcement signal (kept for compatibility with older roadmap wording)
    - details: optional structured details for observability
    """
    allowed: bool
    reason_code: str
    would_block: bool = False
    details: Optional[Dict[str, Any]] = None
