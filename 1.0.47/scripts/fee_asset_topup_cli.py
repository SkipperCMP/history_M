from __future__ import annotations

import argparse
import json
import os
from decimal import Decimal

from real.adapters.binance_spot import BinanceSpotAdapter, BinanceSpotConfig
from real.fee_asset_topup import build_fee_topup_plan


def _env(name: str, default: str) -> str:
    v = os.environ.get(name, default)
    return str(v).strip() if v is not None else default


def _d(name: str, default: str) -> Decimal:
    return Decimal(_env(name, default))


def main() -> int:
    p = argparse.ArgumentParser(
        prog="fee_asset_topup",
        description="0.6.4: Fee asset top-up (gated + explainable). Default: plan only; use --execute to place order.",
    )
    p.add_argument("--execute", action="store_true", help="Actually place the MARKET BUY order (still gated).")
    args = p.parse_args()

    fee_asset = _env("MB_REAL_FEE_ASSET", "BNB").upper()
    quote_asset = _env("MB_REAL_FEE_TOPUP_QUOTE_ASSET", "USDT").upper()
    symbol = f"{fee_asset}{quote_asset}"

    min_free = _d("MB_REAL_FEE_TOPUP_MIN_FREE", "0.02")
    target_free = _d("MB_REAL_FEE_TOPUP_TARGET_FREE", "0.05")
    buffer_pct = _d("MB_REAL_FEE_TOPUP_BUFFER_PCT", "0.05")

    api_key = _env("MB_BINANCE_API_KEY", "")
    api_secret = _env("MB_BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        print(json.dumps({"status": "ERROR", "reason": "MISSING_API_KEYS"}, ensure_ascii=False, indent=2))
        return 2

    ad = BinanceSpotAdapter(BinanceSpotConfig(api_key=api_key, api_secret=api_secret))

    # NOTE: adapter itself enforces REAL gating via env (deny-by-default).
    balances = ad.get_balances()
    price = ad.get_ticker_price(symbol)

    # Fetch minNotional from exchangeInfo for the symbol
    ex = ad.get_exchange_info()
    min_notional = Decimal("10")
    for s in (ex.get("symbols") or []):
        if isinstance(s, dict) and str(s.get("symbol")) == symbol:
            for f in (s.get("filters") or []):
                if isinstance(f, dict) and f.get("filterType") == "MIN_NOTIONAL" and f.get("minNotional") is not None:
                    min_notional = Decimal(str(f.get("minNotional")))
            break

    plan = build_fee_topup_plan(
        balances=balances,
        fee_asset=fee_asset,
        quote_asset=quote_asset,
        min_free=min_free,
        target_free=target_free,
        price=price,
        buffer_pct=buffer_pct,
        min_notional=min_notional,
    )

    out = {
        "kind": "fee_asset_topup_plan",
        "symbol": symbol,
        "execute_requested": bool(args.execute),
        "plan": plan.to_dict(),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))

    if plan.status != "OK":
        return 0

    if not args.execute:
        return 2

    # Execute (still gated by adapter safety envelope)
    assert plan.order_payload is not None
    res = ad.place_order(plan.order_payload)
    print(json.dumps({"kind": "fee_asset_topup_execute_result", "result": res}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())