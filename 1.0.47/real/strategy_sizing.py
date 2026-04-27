from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_DOWN
from typing import Dict, List, Mapping, Optional, Tuple


REJECTION_INSUFFICIENT_STRATEGY_CAPITAL = "INSUFFICIENT_STRATEGY_CAPITAL"
REJECTION_LEG_MIN_NOTIONAL_FAILED = "LEG_MIN_NOTIONAL_FAILED"
REJECTION_LEG_MIN_QTY_FAILED = "LEG_MIN_QTY_FAILED"
REJECTION_LEG_STEP_SIZE_NORMALIZED_TO_ZERO = "LEG_STEP_SIZE_NORMALIZED_TO_ZERO"
REJECTION_TRIPLE_ALLOCATION_INVALID_AFTER_NORMALIZATION = "TRIPLE_ALLOCATION_INVALID_AFTER_NORMALIZATION"
REJECTION_RESERVE_EXHAUSTED = "RESERVE_EXHAUSTED"
REJECTION_FILTER_DATA_UNAVAILABLE = "FILTER_DATA_UNAVAILABLE"


def _d(value: object) -> Decimal:
    return Decimal(str(value))


def _quantize_down(value: Decimal, step: Decimal) -> Decimal:
    if step <= 0:
        return value
    units = (value / step).to_integral_value(rounding=ROUND_DOWN)
    return units * step


@dataclass(frozen=True)
class StrategySymbolFilters:
    symbol: str
    min_qty: Decimal
    step_size: Decimal
    tick_size: Decimal
    min_notional: Decimal


@dataclass(frozen=True)
class StrategySizingLeg:
    leg_id: str
    symbol: str
    target_weight: Decimal
    quote_budget: Decimal
    price_raw: Decimal
    price_normalized: Decimal
    quantity_normalized: Decimal
    notional_normalized: Decimal
    rejection_reason: str = ""


@dataclass(frozen=True)
class StrategySizingPlan:
    status: str
    reason_code: str
    total_quote: Decimal
    reserve_quote: Decimal
    allocatable_quote: Decimal
    legs: List[StrategySizingLeg] = field(default_factory=list)


def validate_target_weights(
    weights: Mapping[str, float | int | Decimal],
    *,
    tolerance: Decimal = Decimal("0.000001"),
) -> Tuple[bool, str]:
    if not isinstance(weights, Mapping) or not weights:
        return False, REJECTION_TRIPLE_ALLOCATION_INVALID_AFTER_NORMALIZATION

    total = Decimal("0")
    for key, value in weights.items():
        try:
            weight = _d(value)
        except Exception:
            return False, REJECTION_TRIPLE_ALLOCATION_INVALID_AFTER_NORMALIZATION
        if weight <= 0:
            return False, REJECTION_TRIPLE_ALLOCATION_INVALID_AFTER_NORMALIZATION
        if not str(key or "").strip():
            return False, REJECTION_TRIPLE_ALLOCATION_INVALID_AFTER_NORMALIZATION
        total += weight

    if abs(total - Decimal("1")) > tolerance:
        return False, REJECTION_TRIPLE_ALLOCATION_INVALID_AFTER_NORMALIZATION
    return True, "OK"


def normalize_price(price: Decimal, tick_size: Decimal) -> Decimal:
    if tick_size <= 0:
        return price
    return _quantize_down(price, tick_size)


def normalize_quantity(quantity: Decimal, step_size: Decimal) -> Decimal:
    if step_size <= 0:
        return quantity
    return _quantize_down(quantity, step_size)


def build_symbol_filters_from_exchange_symbol(symbol_payload: Mapping[str, object]) -> Optional[StrategySymbolFilters]:
    symbol = str(symbol_payload.get("symbol") or "").strip().upper()
    if not symbol:
        return None

    filters = symbol_payload.get("filters")
    if not isinstance(filters, list):
        return None

    min_qty = Decimal("0")
    step_size = Decimal("0")
    tick_size = Decimal("0")
    min_notional = Decimal("0")

    for item in filters:
        if not isinstance(item, Mapping):
            continue
        filter_type = str(item.get("filterType") or "").strip().upper()
        if filter_type == "LOT_SIZE":
            min_qty = _d(item.get("minQty") or "0")
            step_size = _d(item.get("stepSize") or "0")
        elif filter_type == "PRICE_FILTER":
            tick_size = _d(item.get("tickSize") or "0")
        elif filter_type == "MIN_NOTIONAL":
            min_notional = _d(item.get("minNotional") or "0")

    return StrategySymbolFilters(
        symbol=symbol,
        min_qty=min_qty,
        step_size=step_size,
        tick_size=tick_size,
        min_notional=min_notional,
    )


def plan_weighted_entry(
    *,
    total_quote: float | int | Decimal,
    reserve_quote: float | int | Decimal,
    target_weights: Mapping[str, float | int | Decimal],
    symbol_by_leg: Mapping[str, str],
    price_by_symbol: Mapping[str, float | int | Decimal],
    filters_by_symbol: Mapping[str, StrategySymbolFilters],
) -> StrategySizingPlan:
    total_quote_d = _d(total_quote)
    reserve_quote_d = _d(reserve_quote)

    ok, reason = validate_target_weights(target_weights)
    if not ok:
        return StrategySizingPlan(
            status="REJECTED",
            reason_code=reason,
            total_quote=total_quote_d,
            reserve_quote=reserve_quote_d,
            allocatable_quote=Decimal("0"),
            legs=[],
        )

    allocatable_quote = total_quote_d - reserve_quote_d
    if allocatable_quote <= 0:
        return StrategySizingPlan(
            status="REJECTED",
            reason_code=REJECTION_RESERVE_EXHAUSTED,
            total_quote=total_quote_d,
            reserve_quote=reserve_quote_d,
            allocatable_quote=Decimal("0"),
            legs=[],
        )

    legs: List[StrategySizingLeg] = []
    first_rejection = ""

    for leg_id, weight_raw in target_weights.items():
        symbol = str(symbol_by_leg.get(str(leg_id)) or "").strip().upper()
        if not symbol:
            first_rejection = first_rejection or REJECTION_FILTER_DATA_UNAVAILABLE
            legs.append(
                StrategySizingLeg(
                    leg_id=str(leg_id),
                    symbol="",
                    target_weight=_d(weight_raw),
                    quote_budget=Decimal("0"),
                    price_raw=Decimal("0"),
                    price_normalized=Decimal("0"),
                    quantity_normalized=Decimal("0"),
                    notional_normalized=Decimal("0"),
                    rejection_reason=REJECTION_FILTER_DATA_UNAVAILABLE,
                )
            )
            continue

        filters = filters_by_symbol.get(symbol)
        if filters is None:
            first_rejection = first_rejection or REJECTION_FILTER_DATA_UNAVAILABLE
            legs.append(
                StrategySizingLeg(
                    leg_id=str(leg_id),
                    symbol=symbol,
                    target_weight=_d(weight_raw),
                    quote_budget=Decimal("0"),
                    price_raw=Decimal("0"),
                    price_normalized=Decimal("0"),
                    quantity_normalized=Decimal("0"),
                    notional_normalized=Decimal("0"),
                    rejection_reason=REJECTION_FILTER_DATA_UNAVAILABLE,
                )
            )
            continue

        if symbol not in price_by_symbol:
            first_rejection = first_rejection or REJECTION_FILTER_DATA_UNAVAILABLE
            legs.append(
                StrategySizingLeg(
                    leg_id=str(leg_id),
                    symbol=symbol,
                    target_weight=_d(weight_raw),
                    quote_budget=Decimal("0"),
                    price_raw=Decimal("0"),
                    price_normalized=Decimal("0"),
                    quantity_normalized=Decimal("0"),
                    notional_normalized=Decimal("0"),
                    rejection_reason=REJECTION_FILTER_DATA_UNAVAILABLE,
                )
            )
            continue

        target_weight = _d(weight_raw)
        quote_budget = allocatable_quote * target_weight
        price_raw = _d(price_by_symbol[symbol])
        price_normalized = normalize_price(price_raw, filters.tick_size)

        if price_normalized <= 0:
            first_rejection = first_rejection or REJECTION_FILTER_DATA_UNAVAILABLE
            legs.append(
                StrategySizingLeg(
                    leg_id=str(leg_id),
                    symbol=symbol,
                    target_weight=target_weight,
                    quote_budget=quote_budget,
                    price_raw=price_raw,
                    price_normalized=price_normalized,
                    quantity_normalized=Decimal("0"),
                    notional_normalized=Decimal("0"),
                    rejection_reason=REJECTION_FILTER_DATA_UNAVAILABLE,
                )
            )
            continue

        quantity_raw = quote_budget / price_normalized
        quantity_normalized = normalize_quantity(quantity_raw, filters.step_size)
        notional_normalized = quantity_normalized * price_normalized

        rejection_reason = ""
        if quantity_normalized <= 0:
            rejection_reason = REJECTION_LEG_STEP_SIZE_NORMALIZED_TO_ZERO
        elif quantity_normalized < filters.min_qty:
            rejection_reason = REJECTION_LEG_MIN_QTY_FAILED
        elif notional_normalized < filters.min_notional:
            rejection_reason = REJECTION_LEG_MIN_NOTIONAL_FAILED

        if rejection_reason and not first_rejection:
            first_rejection = rejection_reason

        legs.append(
            StrategySizingLeg(
                leg_id=str(leg_id),
                symbol=symbol,
                target_weight=target_weight,
                quote_budget=quote_budget,
                price_raw=price_raw,
                price_normalized=price_normalized,
                quantity_normalized=quantity_normalized,
                notional_normalized=notional_normalized,
                rejection_reason=rejection_reason,
            )
        )

    if first_rejection:
        return StrategySizingPlan(
            status="REJECTED",
            reason_code=first_rejection,
            total_quote=total_quote_d,
            reserve_quote=reserve_quote_d,
            allocatable_quote=allocatable_quote,
            legs=legs,
        )

    return StrategySizingPlan(
        status="READY",
        reason_code="OK",
        total_quote=total_quote_d,
        reserve_quote=reserve_quote_d,
        allocatable_quote=allocatable_quote,
        legs=legs,
    )