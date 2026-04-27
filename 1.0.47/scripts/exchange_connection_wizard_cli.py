from __future__ import annotations

import argparse
import json
import os

from bootstrap.wiring import _load_local_env_file
from real.adapters.binance_spot import BinanceSpotAdapter, BinanceSpotConfig
from real.exchange_connection_wizard import build_connection_wizard_report


def _env(name: str, default: str) -> str:
    v = os.environ.get(name, default)
    return str(v).strip() if v is not None else default


def _print_balance_block(rows: list[dict] | None) -> None:
    if not isinstance(rows, list) or not rows:
        return
    print("=== ACCOUNT BALANCE ===")
    for row in rows:
        if not isinstance(row, dict):
            continue
        asset = str(row.get("asset") or "").upper()
        total = str(row.get("total") or "0")
        print(f"{asset:<4}: {total}")


def main() -> int:
    p = argparse.ArgumentParser(
        prog="exchange_connection_wizard",
        description="0.6.5: Exchange connection wizard (read-only). Prints readiness JSON. Optional --ping is gated.",
    )
    p.add_argument("--ping", action="store_true", help="Perform Binance /api/v3/ping (still gated).")
    p.add_argument(
        "--balances",
        action="store_true",
        help="Fetch and print read-only balances for selected assets (still gated; defaults: USDT,BNB,BTC).",
    )
    p.add_argument(
        "--assets",
        default="USDT,BNB,BTC",
        help="Comma-separated asset list for --balances (default: USDT,BNB,BTC).",
    )
    args = p.parse_args()

    _load_local_env_file()

    api_key = _env("MB_BINANCE_API_KEY", "")
    api_secret = _env("MB_BINANCE_API_SECRET", "")

    def _ping() -> dict:
        ad = BinanceSpotAdapter(BinanceSpotConfig(api_key=api_key, api_secret=api_secret))
        return ad.ping()

    def _balances() -> list[dict]:
        ad = BinanceSpotAdapter(BinanceSpotConfig(api_key=api_key, api_secret=api_secret))
        return ad.get_balances()

    assets = [part.strip().upper() for part in str(args.assets).split(",") if part.strip()]

    report = build_connection_wizard_report(
        do_ping=bool(args.ping),
        ping_fn=_ping,
        do_balances=bool(args.balances),
        balances_fn=_balances,
        balance_assets=assets,
    )

    print(json.dumps({"kind": "exchange_connection_wizard", "report": report.to_dict()}, ensure_ascii=False, indent=2))
    if args.balances:
        _print_balance_block(report.balances)
    # Exit code: 0 OK, 2 WARN, 5 BLOCKED
    if report.status == "OK":
        return 0
    if report.status == "WARN":
        return 2
    return 5


if __name__ == "__main__":
    raise SystemExit(main())