"""TradeBook — простой журнал сделок для UI.

Задачи:
- хранить открытые позиции (по символам);
- фиксировать закрытые сделки с расчётом PnL;
- отдавать список строк в формате, совместимом с DealsJournal.
"""

from __future__ import annotations

import time
from typing import Dict, List, Any, Optional


class TradeBook:
    """Мини-журнал сделок для UI.

    Формат строки (совместим с DealsJournal.update):
        {
            "time": str,
            "symbol": str,
            "tier": int | str,
            "action": str,   # BUY / SELL / PANIC / CLOSE / ...
            "tp": float | None,
            "sl": float | None,
            "pnl_pct": float | None,
            "pnl_abs": float | None,
            "qty": float | None,
            "entry": float | None,
            "exit": float | None,
        }
    """

    def __init__(self) -> None:
        # открытые позиции по символам
        self._open: Dict[str, Dict[str, Any]] = {}
        # закрытые сделки (история)
        self._closed: List[Dict[str, Any]] = []

    def has_open(self, symbol: str) -> bool:
        """True if TradeBook currently tracks an OPEN position for this symbol."""
        return symbol in self._open

    def count_open(self) -> int:
        """Number of currently OPEN positions tracked by TradeBook (SSOT for Open:N)."""
        try:
            return len(self._open)
        except Exception:
            return 0

    # ------------------------------------------------------------------ #
    # helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _now_ts() -> int:
        return int(time.time())

    @staticmethod
    def _fmt_time(ts: Optional[int]) -> str:
        if not ts:
            ts = int(time.time())
        try:
            return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
        except Exception:
            return str(ts)

    @staticmethod
    def _normalize_action(action: Optional[str]) -> str:
        """Normalize deals journal action to one of: OPEN/CLOSE/TP/SL."""
        a = (action or "").strip().upper()
        if a in {"OPEN", "BUY", "RECO_BUY", "ENTRY"}:
            return "OPEN"
        if a in {"TP", "TAKE_PROFIT"}:
            return "TP"
        if a in {"SL", "STOP_LOSS", "STOP"}:
            return "SL"
        # everything else (SELL/CLOSE/RECO_SELL/EXIT/...) -> CLOSE
        return "CLOSE"

    # ------------------------------------------------------------------ #
    # public API
    # ------------------------------------------------------------------ #

    def reset(self) -> None:
        """Полная очистка журнала."""
        self._open.clear()
        self._closed.clear()

    def open(self, symbol: str, price: float, qty: float, side: str = "BUY") -> None:
        """Зафиксировать открытие позиции.

        Используется, когда UIAPI/Executor делает BUY (SIM / DRY).
        """
        try:
            sym = (symbol or "").upper()
            side_u = (side or "BUY").upper()
            price_f = float(price)
            qty_f = float(qty)
        except Exception:
            return

        ts = self._now_ts()

        # Простейшая логика tier: если по символу уже была открытая позиция —
        # увеличиваем tier, иначе ставим 1.
        prev = self._open.get(sym)
        if prev is not None:
            try:
                tier = int(prev.get("tier", 1)) + 1
            except Exception:
                tier = 2
        else:
            tier = 1

        self._open[sym] = {
            "symbol": sym,
            "side": side_u,
            "qty": qty_f,
            "entry": price_f,
            "ts_open": ts,
            "tier": tier,
            # tp/sl пока не считаем — резерв на будущее
            "tp": None,
            "sl": None,
        }

    def close(self, symbol: str, price: float, reason: str = "CLOSE") -> None:
        """Зафиксировать закрытие позиции + добавить строку в историю.

        Вызывается при SELL / TP / SL / PANIC и т.п.

        v2.3.24: action нормализуется для UI (OPEN/CLOSE/TP/SL),
        исходное значение сохраняем как action_raw.
        """
        try:
            sym = (symbol or "").upper()
            price_f = float(price)
        except Exception:
            return

        ts = self._now_ts()
        pos = self._open.pop(sym, None)

        entry: Optional[float] = None
        qty: Optional[float] = None
        side: str = "BUY"
        tier: Any = "-"
        pnl_cash: Optional[float] = None
        pnl_pct: Optional[float] = None
        tp: Optional[float] = None
        sl: Optional[float] = None

        if pos:
            entry = pos.get("entry")
            qty = pos.get("qty")
            side = str(pos.get("side") or "BUY").upper()
            tier = pos.get("tier", "-")
            tp = pos.get("tp")
            sl = pos.get("sl")

        if entry and qty:
            pnl_cash = (price_f - float(entry)) * float(qty)
            if float(entry) != 0:
                pnl_pct = (price_f / float(entry) - 1.0) * 100.0
            else:
                pnl_pct = 0.0
            if side == "SELL":
                pnl_cash = -pnl_cash
                pnl_pct = -pnl_pct

        raw_action = (reason or "").strip()
        action = self._normalize_action(raw_action)

        self._closed.append(
            {
                "ts": ts,
                "time": self._fmt_time(ts),
                "symbol": sym,
                "tier": tier,
                "action": action,
                "action_raw": raw_action,
                "tp": tp,
                "sl": sl,
                "pnl_pct": pnl_pct,
                "pnl_abs": pnl_cash,
                "qty": qty,
                "entry": entry,
                "exit": price_f,
            }
        )

        if len(self._closed) > 5000:
            self._closed = self._closed[-5000:]

    def export_rows(self, max_rows: int = 300) -> List[Dict[str, Any]]:
        """Вернуть строки для DealsJournal.

        Возвращает:
        - все закрытые сделки (ограничение max_rows);
        - плюс действующие открытые позиции как строки с action="OPEN".
        """
        rows: List[Dict[str, Any]] = []

        # закрытые сделки (история) — normalize action for UI filters
        for r in self._closed[-max_rows:]:
            row = dict(r)
            norm = self._normalize_action(str(row.get("action") or ""))
            if norm != str(row.get("action") or ""):
                row["action_raw"] = row.get("action")
                row["action"] = norm

            # make sure we have a displayable time
            if not row.get("time"):
                ts = row.get("ts")
                try:
                    ts_int = int(ts) if ts is not None else self._now_ts()
                except Exception:
                    ts_int = self._now_ts()
                row["time"] = self._fmt_time(ts_int)

            rows.append(row)

        # открытые позиции как псевдо-сделки (чтобы были видны в журнале)
        for sym, pos in self._open.items():
            ts_open = pos.get("ts_open") or self._now_ts()
            time_str = self._fmt_time(int(ts_open))

            rows.append(
                {
                    "time": time_str,
                    "symbol": sym,
                    "tier": pos.get("tier", "-"),
                    "action": "OPEN",
                    "tp": pos.get("tp"),
                    "sl": pos.get("sl"),
                    "pnl_pct": None,
                    "pnl_abs": None,
                    "qty": pos.get("qty"),
                    "entry": pos.get("entry"),
                    "exit": None,
                }
            )

        if len(rows) > max_rows:
            rows = rows[-max_rows:]

        return rows
