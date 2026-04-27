from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Optional


VALID_SIM_FIDELITY_LEVELS = ("low", "medium", "high")


def normalize_sim_fidelity(level: str | None) -> str:
    lv = (level or "").strip().lower()
    if lv not in VALID_SIM_FIDELITY_LEVELS:
        return "low"
    return lv


def _det_u01(key: str) -> float:
    # Deterministic pseudo-random in [0,1) based on key (stable across runs).
    h = hashlib.sha1(key.encode("utf-8")).hexdigest()
    # take first 12 hex chars -> 48 bits
    v = int(h[:12], 16)
    return (v % (10**12)) / float(10**12)


@dataclass(frozen=True)
class SimFidelityConfig:
    level: str
    spread_bps: float
    max_slippage_bps: float


def get_sim_fidelity_config(level: str | None) -> SimFidelityConfig:
    lv = normalize_sim_fidelity(level)
    if lv == "medium":
        return SimFidelityConfig(level=lv, spread_bps=5.0, max_slippage_bps=0.0)
    if lv == "high":
        return SimFidelityConfig(level=lv, spread_bps=10.0, max_slippage_bps=20.0)
    return SimFidelityConfig(level="low", spread_bps=0.0, max_slippage_bps=0.0)


def compute_fill_price(
    *,
    fidelity: str | None,
    mid_price: float,
    side: str,
    order_id: str,
    limit_price: Optional[float],
) -> float:
    """
    Compute SIM fill price from observed mid_price.

    Rules:
    - low: fill at mid_price
    - medium: apply spread (adverse): BUY higher, SELL lower
    - high: spread + deterministic adverse slippage (bounded by max_slippage_bps)
    - limit orders respect limit: BUY fill_price <= limit; SELL fill_price >= limit
    """
    if mid_price <= 0:
        return 0.0

    cfg = get_sim_fidelity_config(fidelity)
    s = side.upper().strip()
    if s not in {"BUY", "SELL"}:
        return float(mid_price)

    spread = float(cfg.spread_bps) / 10_000.0
    slip = 0.0
    if cfg.max_slippage_bps > 0:
        # adverse slippage magnitude in [0, max_slippage]
        u = _det_u01(order_id)
        slip = (float(cfg.max_slippage_bps) / 10_000.0) * float(u)

    if s == "BUY":
        px = float(mid_price) * (1.0 + spread + slip)
        if isinstance(limit_price, (int, float)) and float(limit_price) > 0:
            px = min(px, float(limit_price))
        return float(px)

    # SELL
    px = float(mid_price) * (1.0 - spread - slip)
    if isinstance(limit_price, (int, float)) and float(limit_price) > 0:
        px = max(px, float(limit_price))
    return float(px)