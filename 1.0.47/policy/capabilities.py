from __future__ import annotations
from dataclasses import dataclass
from typing import Dict

@dataclass
class CapabilityMatrix:
    flags: Dict[str, bool]
