from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class EMA:
    """
    Exponential Moving Average (EMA) indicator.

    SIM-only analytical primitive:
    - deterministic for the same input sequence
    - no IO, no side effects outside of its own state
    """

    period: int
    value: Optional[float] = None

    def update(self, price: float) -> float:
        if self.period <= 0:
            raise ValueError("EMA.period must be > 0")

        alpha = 2.0 / (self.period + 1.0)

        if self.value is None:
            self.value = float(price)
        else:
            self.value = alpha * float(price) + (1.0 - alpha) * self.value

        return float(self.value)