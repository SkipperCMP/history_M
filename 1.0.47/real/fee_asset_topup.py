from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Mapping, Optional


def _d(v: Any) -> Decimal:
    if isinstance(v, Decimal):
        return v
    if v is None:
        raise InvalidOperation("None")
    return Decimal(str(v))


def _get_free(balances: List[Dict[str, Any]], asset: str) -> Decimal:
    asset = str(asset).strip().upper()
    for b in balances or []:
        if not isinstance(b, dict):
            continue
        if str(b.get("asset", "")).strip().upper() == asset:
            return _d(b.get("free", "0"))
    return Decimal("0")


@dataclass(frozen=True)
class FeeTopupPlan:
    status: str  # OK | SKIPPED | ERROR
    reason: Optional[str]
    fee_asset: str
    quote_asset: str
    current_free: str
    min_free: str
    target_free: str
    price: Optional[str]
    quote_order_qty: Optional[str]
    order_payload: Optional[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "reason": self.reason,
            "fee_asset": self.fee_asset,
            "quote_asset": self.quote_asset,
            "current_free": self.current_free,
            "min_free": self.min_free,
            "target_free": self.target_free,
            "price": self.price,
            "quote_order_qty": self.quote_order_qty,
            "order_payload": self.order_payload,
        }


def build_fee_topup_plan(
    *,
    balances: List[Dict[str, Any]],
    fee_asset: str,
    quote_asset: str,
    min_free: Decimal,
    target_free: Decimal,
    price: Decimal,
    buffer_pct: Decimal,
    min_notional: Decimal,
) -> FeeTopupPlan:
    fee_asset_u = str(fee_asset).strip().upper()
    quote_asset_u = str(quote_asset).strip().upper()
    symbol = f"{fee_asset_u}{quote_asset_u}"

    try:
        cur = _get_free(balances, fee_asset_u)
    except Exception:
        return FeeTopupPlan(
            status="ERROR",
            reason="BAD_BALANCES",
            fee_asset=fee_asset_u,
            quote_asset=quote_asset_u,
            current_free="0",
            min_free=str(min_free),
            target_free=str(target_free),
            price=str(price),
            quote_order_qty=None,
            order_payload=None,
        )

    if cur >= min_free:
        return FeeTopupPlan(
            status="SKIPPED",
            reason="ENOUGH_FEE_ASSET",
            fee_asset=fee_asset_u,
            quote_asset=quote_asset_u,
            current_free=str(cur),
            min_free=str(min_free),
            target_free=str(target_free),
            price=str(price),
            quote_order_qty=None,
            order_payload=None,
        )

    need = target_free - cur
    if need <= 0:
        need = (min_free - cur)

    # quote required ~= need * price * (1 + buffer)
    q = need * price * (Decimal("1") + buffer_pct)
    if q < min_notional:
        q = min_notional

    payload = {
        "symbol": symbol,
        "side": "BUY",
        "type": "MARKET",
        "quoteOrderQty": str(q),
    }

    return FeeTopupPlan(
        status="OK",
        reason="TOPUP_PLANNED",
        fee_asset=fee_asset_u,
        quote_asset=quote_asset_u,
        current_free=str(cur),
        min_free=str(min_free),
        target_free=str(target_free),
        price=str(price),
        quote_order_qty=str(q),
        order_payload=payload,
    )