from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Sequence


@dataclass(frozen=True)
class StrategyExchangeSnapshot:
    fetched_at_utc: str
    balances: List[Dict[str, Any]]
    open_orders_by_symbol: Dict[str, List[Dict[str, Any]]]
    all_orders_by_symbol: Dict[str, List[Dict[str, Any]]]
    trades_by_symbol: Dict[str, List[Dict[str, Any]]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fetched_at_utc": self.fetched_at_utc,
            "balances": list(self.balances or []),
            "open_orders_by_symbol": {str(k): list(v or []) for k, v in dict(self.open_orders_by_symbol or {}).items()},
            "all_orders_by_symbol": {str(k): list(v or []) for k, v in dict(self.all_orders_by_symbol or {}).items()},
            "trades_by_symbol": {str(k): list(v or []) for k, v in dict(self.trades_by_symbol or {}).items()},
        }

    def iter_open_orders(self) -> Iterable[Dict[str, Any]]:
        for bucket in list(self.open_orders_by_symbol.values()):
            for item in list(bucket or []):
                if isinstance(item, dict):
                    yield item

    def iter_all_orders(self) -> Iterable[Dict[str, Any]]:
        for bucket in list(self.all_orders_by_symbol.values()):
            for item in list(bucket or []):
                if isinstance(item, dict):
                    yield item

    def iter_trades(self) -> Iterable[Dict[str, Any]]:
        for bucket in list(self.trades_by_symbol.values()):
            for item in list(bucket or []):
                if isinstance(item, dict):
                    yield item


def build_strategy_exchange_snapshot(*, adapter: Any, symbols: Sequence[str]) -> StrategyExchangeSnapshot:
    uniq_symbols = sorted({str(s).strip().upper() for s in symbols if str(s).strip()})

    balances = adapter.get_balances()

    open_orders_by_symbol: Dict[str, List[Dict[str, Any]]] = {}
    all_orders_by_symbol: Dict[str, List[Dict[str, Any]]] = {}
    trades_by_symbol: Dict[str, List[Dict[str, Any]]] = {}

    for symbol in uniq_symbols:
        open_orders = adapter.get_open_orders(symbol=symbol) if hasattr(adapter, "get_open_orders") else []
        all_orders = adapter.get_all_orders(symbol=symbol) if hasattr(adapter, "get_all_orders") else []
        trades = adapter.get_my_trades(symbol=symbol) if hasattr(adapter, "get_my_trades") else []

        open_orders_by_symbol[symbol] = list(open_orders or [])
        all_orders_by_symbol[symbol] = list(all_orders or [])
        trades_by_symbol[symbol] = list(trades or [])

    return StrategyExchangeSnapshot(
        fetched_at_utc=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        balances=list(balances or []),
        open_orders_by_symbol=open_orders_by_symbol,
        all_orders_by_symbol=all_orders_by_symbol,
        trades_by_symbol=trades_by_symbol,
    )