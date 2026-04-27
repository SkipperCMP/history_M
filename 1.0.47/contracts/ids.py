from __future__ import annotations
from dataclasses import dataclass
import uuid

@dataclass(frozen=True)
class CorrelationId:
    value: str

    @staticmethod
    def new() -> "CorrelationId":
        return CorrelationId(str(uuid.uuid4()))
