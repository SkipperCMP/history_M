from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any

@dataclass(frozen=True)
class SimProposal:
    ts_utc: str
    symbol: str
    action: str
    payload: Dict[str, Any]
    reason_code: str
