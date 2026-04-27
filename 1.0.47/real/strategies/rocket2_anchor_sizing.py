from __future__ import annotations

from typing import Any, Dict

from real.strategies.rocket2_anchor_contract import ROCKET2_DEFAULT_TARGET_WEIGHTS


def asset_from_symbol(symbol: str) -> str:
    s = str(symbol or "").strip().upper()
    if not s:
        return ""
    for quote in ("USDT", "FDUSD", "USDC", "BUSD", "BTC", "ETH", "BNB"):
        if s.endswith(quote) and len(s) > len(quote):
            return s[: -len(quote)]
    return s


def normalize_rocket2_symbols(params: Dict[str, Any]) -> Dict[str, str]:
    out: Dict[str, str] = {}

    raw = params.get("symbols")
    if isinstance(raw, dict):
        for key in ("rocket", "anchor_a", "anchor_b"):
            value = str(raw.get(key) or "").strip().upper()
            if value:
                out[key] = value

    rocket_symbol = str(params.get("rocket_symbol") or "").strip().upper()
    anchor_a_symbol = str(params.get("anchor_a_symbol") or "").strip().upper()
    anchor_b_symbol = str(params.get("anchor_b_symbol") or "").strip().upper()
    legacy_symbol = str(params.get("symbol") or "").strip().upper()

    if rocket_symbol:
        out["rocket"] = rocket_symbol
    elif legacy_symbol and "rocket" not in out:
        out["rocket"] = legacy_symbol

    if anchor_a_symbol:
        out["anchor_a"] = anchor_a_symbol
    if anchor_b_symbol:
        out["anchor_b"] = anchor_b_symbol

    return out


def owned_assets_from_rocket2_symbols(symbols: Dict[str, str]) -> list[str]:
    out: list[str] = []
    for role in ("rocket", "anchor_a", "anchor_b"):
        symbol = str(symbols.get(role) or "").strip().upper()
        if not symbol:
            continue
        asset = asset_from_symbol(symbol)
        if asset:
            out.append(asset)
    return sorted(set(out))


def default_rocket2_target_weights(symbols: Dict[str, str]) -> Dict[str, float]:
    return {
        key: float(value)
        for key, value in ROCKET2_DEFAULT_TARGET_WEIGHTS.items()
        if str((symbols or {}).get(key) or "").strip()
    }