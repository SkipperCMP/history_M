from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol, Dict, Any


@dataclass(frozen=True)
class MarketHints:
    """
    Optional SIM-side market hints.
    MUST be safe/read-only and may be absent entirely.
    """
    symbol: Optional[str] = None
    price: Optional[float] = None
    ohlc: Optional[Dict[str, Any]] = None  # e.g. {"open":..., "high":..., "low":..., "close":..., "tf":"1m"}


class MarketHintsProvider(Protocol):
    def get_hints(self) -> Optional[MarketHints]:
        raise NotImplementedError


@dataclass(frozen=True)
class NullMarketHintsProvider:
    """
    Default provider: no market hints available.
    (Avoids synthetic data.)
    """
    def get_hints(self) -> Optional[MarketHints]:
        return None
