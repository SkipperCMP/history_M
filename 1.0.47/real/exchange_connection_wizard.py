from __future__ import annotations

import os
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Dict, Iterable, List, Optional


def _env_truthy(name: str, default: str = "") -> bool:
    v = os.environ.get(name, default)
    v = str(v).strip().lower()
    return v in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class ConnectionWizardReport:
    status: str  # OK | WARN | BLOCKED
    reason: str
    gates: Dict[str, Any]
    keys: Dict[str, Any]
    mode: Dict[str, Any]
    ping: Optional[Dict[str, Any]]
    balances: Optional[List[Dict[str, Any]]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "reason": self.reason,
            "gates": self.gates,
            "keys": self.keys,
            "mode": self.mode,
            "ping": self.ping,
            "balances": self.balances,
        }


def _to_decimal_or_zero(v: Any) -> Decimal:
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def _select_balances(balances: Any, assets: Iterable[str]) -> List[Dict[str, Any]]:
    wanted = [str(a).strip().upper() for a in assets if str(a).strip()]
    if not wanted:
        wanted = ["USDT", "BNB", "BTC"]

    rows_by_asset: Dict[str, Dict[str, Any]] = {}
    for item in balances or []:
        if not isinstance(item, dict):
            continue
        asset = str(item.get("asset") or "").strip().upper()
        if not asset or asset not in wanted:
            continue
        free = _to_decimal_or_zero(item.get("free"))
        locked = _to_decimal_or_zero(item.get("locked"))
        total = free + locked
        rows_by_asset[asset] = {
            "asset": asset,
            "free": format(free, "f"),
            "locked": format(locked, "f"),
            "total": format(total, "f"),
        }

    rows: List[Dict[str, Any]] = []
    for asset in wanted:
        row = rows_by_asset.get(asset)
        if row is None:
            row = {"asset": asset, "free": "0", "locked": "0", "total": "0"}
        rows.append(row)
    return rows


def build_connection_wizard_report(
    *,
    do_ping: bool,
    ping_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    do_balances: bool = False,
    balances_fn: Optional[Callable[[], List[Dict[str, Any]]]] = None,
    balance_assets: Optional[Iterable[str]] = None,
) -> ConnectionWizardReport:
    panic = _env_truthy("MB_PANIC_STOP", default="0")
    safe = _env_truthy("MB_REAL_SAFE_MODE", default="1")
    armed = _env_truthy("MB_REAL_ARMED", default="0")
    mode = str(os.environ.get("MB_REAL_MODE", "")).strip().lower()
    api_key = str(os.environ.get("MB_BINANCE_API_KEY", "")).strip()
    api_secret = str(os.environ.get("MB_BINANCE_API_SECRET", "")).strip()

    gates = {
        "panic_stop": panic,
        "safe_mode": safe,
        "armed": armed,
    }
    mode_info = {"mb_real_mode": mode, "required_mode": "binance_spot", "mode_ok": (mode == "binance_spot")}
    keys = {
        "api_key_present": bool(api_key),
        "api_secret_present": bool(api_secret),
    }

    # Default deny-by-default semantics:
    if panic:
        return ConnectionWizardReport(
            status="BLOCKED",
            reason="PANIC_STOP_ACTIVE",
            gates=gates,
            keys=keys,
            mode=mode_info,
            ping=None,
            balances=None,
        )

    if safe:
        return ConnectionWizardReport(
            status="BLOCKED",
            reason="SAFE_MODE_OBSERVABILITY_ONLY",
            gates=gates,
            keys=keys,
            mode=mode_info,
            ping=None,
            balances=None,
        )

    if mode != "binance_spot":
        return ConnectionWizardReport(
            status="BLOCKED",
            reason="REAL_MODE_DISABLED",
            gates=gates,
            keys=keys,
            mode=mode_info,
            ping=None,
            balances=None,
        )

    if not armed:
        return ConnectionWizardReport(
            status="BLOCKED",
            reason="REAL_ARMING_REQUIRED",
            gates=gates,
            keys=keys,
            mode=mode_info,
            ping=None,
            balances=None,
        )

    if not api_key or not api_secret:
        return ConnectionWizardReport(
            status="WARN",
            reason="MISSING_API_KEYS",
            gates=gates,
            keys=keys,
            mode=mode_info,
            ping=None,
            balances=None,
        )

    balances: Optional[List[Dict[str, Any]]] = None
    if do_balances:
        if balances_fn is None:
            return ConnectionWizardReport(
                status="WARN",
                reason="BALANCES_FN_NOT_PROVIDED",
                gates=gates,
                keys=keys,
                mode=mode_info,
                ping=None,
                balances=None,
            )
        try:
            balances = _select_balances(balances_fn(), balance_assets or ["USDT", "BNB", "BTC"])
        except Exception as e:
            return ConnectionWizardReport(
                status="WARN",
                reason=f"BALANCES_FAILED: {e!r}",
                gates=gates,
                keys=keys,
                mode=mode_info,
                ping=None,
                balances=None,
            )

    if do_ping:
        if ping_fn is None:
            return ConnectionWizardReport(
                status="WARN",
                reason="PING_FN_NOT_PROVIDED",
                gates=gates,
                keys=keys,
                mode=mode_info,
                ping=None,
                balances=balances,
            )
        try:
            pong = ping_fn()
            return ConnectionWizardReport(
                status="OK",
                reason="PING_OK",
                gates=gates,
                keys=keys,
                mode=mode_info,
                ping=pong,
                balances=balances,
            )
        except Exception as e:
            return ConnectionWizardReport(
                status="WARN",
                reason=f"PING_FAILED: {e!r}",
                gates=gates,
                keys=keys,
                mode=mode_info,
                ping=None,
                balances=balances,
            )

    return ConnectionWizardReport(
        status="OK",
        reason="READY_NO_PING",
        gates=gates,
        keys=keys,
        mode=mode_info,
        ping=None,
        balances=balances,
    )