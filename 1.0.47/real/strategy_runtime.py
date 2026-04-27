from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


CLIENT_ORDER_ID_PREFIX = "mb"


def _clean_part(value: str) -> str:
    s = str(value or "").strip()
    if not s:
        raise ValueError("clientOrderId part must be non-empty")
    if ":" in s:
        raise ValueError("clientOrderId parts must not contain ':'")
    return s


def make_client_order_id(
    *,
    strategy_id: str,
    instance_id: str,
    leg_id: str,
    order_role: str,
    seq: int | str,
) -> str:
    return ":".join(
        [
            CLIENT_ORDER_ID_PREFIX,
            _clean_part(strategy_id),
            _clean_part(instance_id),
            _clean_part(leg_id),
            _clean_part(order_role),
            _clean_part(str(seq)),
        ]
    )


def client_order_id_prefix(*, strategy_id: str, instance_id: str) -> str:
    return ":".join(
        [
            CLIENT_ORDER_ID_PREFIX,
            _clean_part(strategy_id),
            _clean_part(instance_id),
        ]
    )


def parse_client_order_id(value: Any) -> Optional[Dict[str, str]]:
    if not isinstance(value, str):
        return None
    parts = value.strip().split(":")
    if len(parts) != 6:
        return None
    prefix, strategy_id, instance_id, leg_id, order_role, seq = parts
    if prefix != CLIENT_ORDER_ID_PREFIX:
        return None
    if not all(parts):
        return None
    return {
        "prefix": prefix,
        "strategy_id": strategy_id,
        "instance_id": instance_id,
        "leg_id": leg_id,
        "order_role": order_role,
        "seq": seq,
    }


@dataclass(frozen=True)
class StrategyOrderLink:
    order_id: Optional[str]
    client_order_id: str
    symbol: str
    leg_id: str
    order_role: str
    status: str
    qty: Optional[float] = None
    filled_qty: Optional[float] = None
    price: Optional[float] = None
    stop_price: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self.order_id,
            "client_order_id": self.client_order_id,
            "symbol": self.symbol,
            "leg_id": self.leg_id,
            "order_role": self.order_role,
            "status": self.status,
            "qty": self.qty,
            "filled_qty": self.filled_qty,
            "price": self.price,
            "stop_price": self.stop_price,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "StrategyOrderLink":
        return cls(
            order_id=None if payload.get("order_id") is None else str(payload.get("order_id")),
            client_order_id=str(payload.get("client_order_id") or ""),
            symbol=str(payload.get("symbol") or ""),
            leg_id=str(payload.get("leg_id") or ""),
            order_role=str(payload.get("order_role") or ""),
            status=str(payload.get("status") or ""),
            qty=None if payload.get("qty") is None else float(payload.get("qty")),
            filled_qty=None if payload.get("filled_qty") is None else float(payload.get("filled_qty")),
            price=None if payload.get("price") is None else float(payload.get("price")),
            stop_price=None if payload.get("stop_price") is None else float(payload.get("stop_price")),
        )


@dataclass(frozen=True)
class StrategyProtectiveOrderLink:
    parent_leg_id: str
    symbol: str
    protective_role: str
    client_order_id: str
    status: str
    parent_client_order_id: Optional[str] = None
    stop_price: Optional[float] = None
    target_price: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "parent_leg_id": self.parent_leg_id,
            "symbol": self.symbol,
            "protective_role": self.protective_role,
            "client_order_id": self.client_order_id,
            "status": self.status,
            "parent_client_order_id": self.parent_client_order_id,
            "stop_price": self.stop_price,
            "target_price": self.target_price,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "StrategyProtectiveOrderLink":
        return cls(
            parent_leg_id=str(payload.get("parent_leg_id") or ""),
            symbol=str(payload.get("symbol") or ""),
            protective_role=str(payload.get("protective_role") or ""),
            client_order_id=str(payload.get("client_order_id") or ""),
            status=str(payload.get("status") or ""),
            parent_client_order_id=None if payload.get("parent_client_order_id") is None else str(payload.get("parent_client_order_id")),
            stop_price=None if payload.get("stop_price") is None else float(payload.get("stop_price")),
            target_price=None if payload.get("target_price") is None else float(payload.get("target_price")),
        )


@dataclass(frozen=True)
class StrategyRecoveryView:
    reconcile_status: str
    safe_to_resume: bool
    owned_confidence: float
    external_mutation_detected: bool
    recommended_action: str
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "reconcile_status": self.reconcile_status,
            "safe_to_resume": bool(self.safe_to_resume),
            "owned_confidence": float(self.owned_confidence),
            "external_mutation_detected": bool(self.external_mutation_detected),
            "recommended_action": self.recommended_action,
            "details": dict(self.details or {}),
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "StrategyRecoveryView":
        return cls(
            reconcile_status=str(payload.get("reconcile_status") or ""),
            safe_to_resume=bool(payload.get("safe_to_resume")),
            owned_confidence=float(payload.get("owned_confidence") or 0.0),
            external_mutation_detected=bool(payload.get("external_mutation_detected")),
            recommended_action=str(payload.get("recommended_action") or ""),
            details=dict(payload.get("details") or {}) if isinstance(payload.get("details"), dict) else {},
        )


@dataclass(frozen=True)
class StrategyOwnershipView:
    owner_type: str
    owner_strategy_id: str
    owner_instance_id: str
    ownership_status: str
    takeover_required: bool = False
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "owner_type": self.owner_type,
            "owner_strategy_id": self.owner_strategy_id,
            "owner_instance_id": self.owner_instance_id,
            "ownership_status": self.ownership_status,
            "takeover_required": bool(self.takeover_required),
            "details": dict(self.details or {}),
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "StrategyOwnershipView":
        return cls(
            owner_type=str(payload.get("owner_type") or ""),
            owner_strategy_id=str(payload.get("owner_strategy_id") or ""),
            owner_instance_id=str(payload.get("owner_instance_id") or ""),
            ownership_status=str(payload.get("ownership_status") or ""),
            takeover_required=bool(payload.get("takeover_required")),
            details=dict(payload.get("details") or {}) if isinstance(payload.get("details"), dict) else {},
        )


@dataclass(frozen=True)
class StrategyInstanceState:
    instance_id: str
    strategy_id: str
    state: str
    symbols: Dict[str, str]
    owned_assets: List[str] = field(default_factory=list)
    target_weights: Dict[str, float] = field(default_factory=dict)
    allocated_qty: Dict[str, float] = field(default_factory=dict)
    owned_orders: List[StrategyOrderLink] = field(default_factory=list)
    protective_orders: List[StrategyProtectiveOrderLink] = field(default_factory=list)
    recovery: Optional[StrategyRecoveryView] = None
    ownership: Optional[StrategyOwnershipView] = None
    schema_version: int = 1
    last_updated_utc: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "strategy_id": self.strategy_id,
            "state": self.state,
            "symbols": dict(self.symbols or {}),
            "owned_assets": list(self.owned_assets or []),
            "target_weights": dict(self.target_weights or {}),
            "allocated_qty": dict(self.allocated_qty or {}),
            "owned_orders": [x.to_dict() for x in self.owned_orders],
            "protective_orders": [x.to_dict() for x in self.protective_orders],
            "recovery": None if self.recovery is None else self.recovery.to_dict(),
            "ownership": None if self.ownership is None else self.ownership.to_dict(),
            "schema_version": int(self.schema_version),
            "last_updated_utc": str(self.last_updated_utc or ""),
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "StrategyInstanceState":
        raw_orders = payload.get("owned_orders")
        orders: List[StrategyOrderLink] = []
        if isinstance(raw_orders, list):
            for item in raw_orders:
                if isinstance(item, dict):
                    orders.append(StrategyOrderLink.from_dict(item))

        raw_protective_orders = payload.get("protective_orders")
        protective_orders: List[StrategyProtectiveOrderLink] = []
        if isinstance(raw_protective_orders, list):
            for item in raw_protective_orders:
                if isinstance(item, dict):
                    protective_orders.append(StrategyProtectiveOrderLink.from_dict(item))

        raw_symbols = payload.get("symbols")
        raw_owned_assets = payload.get("owned_assets")
        raw_target_weights = payload.get("target_weights")
        raw_allocated_qty = payload.get("allocated_qty")
        raw_recovery = payload.get("recovery")
        raw_ownership = payload.get("ownership")

        return cls(
            instance_id=str(payload.get("instance_id") or ""),
            strategy_id=str(payload.get("strategy_id") or ""),
            state=str(payload.get("state") or ""),
            symbols=dict(raw_symbols or {}) if isinstance(raw_symbols, dict) else {},
            owned_assets=[str(x) for x in (raw_owned_assets or [])] if isinstance(raw_owned_assets, list) else [],
            target_weights={str(k): float(v) for k, v in dict(raw_target_weights or {}).items()} if isinstance(raw_target_weights, dict) else {},
            allocated_qty={str(k): float(v) for k, v in dict(raw_allocated_qty or {}).items()} if isinstance(raw_allocated_qty, dict) else {},
            owned_orders=orders,
            protective_orders=protective_orders,
            recovery=StrategyRecoveryView.from_dict(raw_recovery) if isinstance(raw_recovery, dict) else None,
            ownership=StrategyOwnershipView.from_dict(raw_ownership) if isinstance(raw_ownership, dict) else None,
            schema_version=int(payload.get("schema_version") or 1),
            last_updated_utc=str(payload.get("last_updated_utc") or ""),
        )