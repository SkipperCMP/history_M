from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from .exchange_base import ExchangeAdapter


def _env_truthy(name: str, default: str = "") -> bool:
    v = os.environ.get(name, default)
    v = str(v).strip().lower()
    return v in {"1", "true", "yes", "on"}


def _require_network_allowed() -> None:
    # Keep the same safety envelope as real.executor:
    # - PANIC STOP blocks everything
    # - SAFE MODE denies by default
    # - Explicit mode enable + arming required
    if _env_truthy("MB_PANIC_STOP", default="0"):
        raise RuntimeError("REAL network calls blocked: MB_PANIC_STOP=1")

    if _env_truthy("MB_REAL_SAFE_MODE", default="1"):
        raise RuntimeError("REAL network calls blocked: MB_REAL_SAFE_MODE=1")

    mode = str(os.environ.get("MB_REAL_MODE", "")).strip().lower()
    if mode != "binance_spot":
        raise RuntimeError(f"REAL network calls blocked: MB_REAL_MODE={mode or 'disabled'}")

    if not _env_truthy("MB_REAL_ARMED", default="0"):
        raise RuntimeError("REAL network calls blocked: MB_REAL_ARMED=0")


def _qs_sorted(params: Mapping[str, Any]) -> str:
    items: List[Tuple[str, str]] = []
    for k, v in params.items():
        if v is None:
            continue
        items.append((str(k), str(v)))
    items.sort(key=lambda kv: kv[0])
    return urllib.parse.urlencode(items, doseq=True)


def _hmac_sha256_hex(secret: str, msg: str) -> str:
    return hmac.new(secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class BinanceSpotConfig:
    api_key: str
    api_secret: str
    base_url: str = "https://api.binance.com"
    timeout_sec: float = 10.0


@dataclass(frozen=True)
class _SymbolRules:
    min_qty: Decimal | None
    step_size: Decimal | None
    min_notional: Decimal | None


def _to_decimal(v: Any) -> Decimal:
    if isinstance(v, Decimal):
        return v
    if v is None:
        raise InvalidOperation("None")
    return Decimal(str(v))


def _parse_exchange_info_rules(exchange_info: Mapping[str, Any]) -> Dict[str, _SymbolRules]:
    # exchangeInfo.symbols[*].filters[*]
    symbols = exchange_info.get("symbols") if isinstance(exchange_info, dict) else None
    if not isinstance(symbols, list):
        raise RuntimeError("BinanceSpotAdapter: exchangeInfo.symbols missing or invalid")

    out: Dict[str, _SymbolRules] = {}
    for s in symbols:
        if not isinstance(s, dict):
            continue
        sym = s.get("symbol")
        if not isinstance(sym, str) or not sym:
            continue

        filters = s.get("filters")
        if not isinstance(filters, list):
            continue

        min_qty: Decimal | None = None
        step_size: Decimal | None = None
        min_notional: Decimal | None = None

        for f in filters:
            if not isinstance(f, dict):
                continue
            ft = f.get("filterType")
            if ft == "LOT_SIZE":
                try:
                    min_qty = _to_decimal(f.get("minQty"))
                    step_size = _to_decimal(f.get("stepSize"))
                except Exception:
                    # keep None -> validation will fail loudly later if required
                    pass
            elif ft == "MIN_NOTIONAL":
                # Binance uses minNotional
                try:
                    min_notional = _to_decimal(f.get("minNotional"))
                except Exception:
                    pass

        out[sym] = _SymbolRules(min_qty=min_qty, step_size=step_size, min_notional=min_notional)

    return out


def _is_step_aligned(qty: Decimal, step: Decimal) -> bool:
    # True iff qty is a multiple of step (within Decimal exact arithmetic)
    if step == 0:
        return True
    return (qty % step) == 0
    
    
class _UrllibTransport:
    def __init__(self, *, timeout_sec: float):
        self._timeout = timeout_sec

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str],
        body: Optional[bytes],
    ) -> Tuple[int, Dict[str, str], bytes]:
        req = urllib.request.Request(url=url, method=method, data=body, headers=dict(headers))
        with urllib.request.urlopen(req, timeout=self._timeout) as resp:
            status = int(getattr(resp, "status", 200))
            resp_headers = {k: v for (k, v) in resp.headers.items()}
            data = resp.read()
            return status, resp_headers, data


class BinanceSpotAdapter(ExchangeAdapter):
    """Binance Spot adapter (0.6.1).

    Design goals:
    - Standard library only (no external deps).
    - Deterministic signing / query encoding.
    - Deny-by-default: refuses network calls unless explicitly armed and mode-enabled.
    """

    def __init__(
        self,
        cfg: BinanceSpotConfig,
        *,
        transport: Optional[Any] = None,
        now_ms: Optional[Callable[[], int]] = None,
        exchange_info: Optional[Mapping[str, Any]] = None,
    ):
        self._cfg = cfg
        self._transport = transport or _UrllibTransport(timeout_sec=cfg.timeout_sec)
        self._now_ms = now_ms or (lambda: int(time.time() * 1000))
        self._rules_by_symbol: Dict[str, _SymbolRules] = {}

        if exchange_info is not None:
            self.set_exchange_info(exchange_info)

    def set_exchange_info(self, exchange_info: Mapping[str, Any]) -> None:
        self._rules_by_symbol = _parse_exchange_info_rules(exchange_info)

    # --- Public contract -----------------------------------------------------

    def get_exchange_info(self) -> Dict[str, Any]:
        _require_network_allowed()
        status, _, data = self._request("GET", "/api/v3/exchangeInfo", params={}, signed=False)
        return self._decode_json(status, data)

    def get_balances(self) -> List[Dict[str, Any]]:
        _require_network_allowed()
        status, _, data = self._request("GET", "/api/v3/account", params={}, signed=True)
        payload = self._decode_json(status, data)
        balances = payload.get("balances") or []
        if not isinstance(balances, list):
            raise RuntimeError("BinanceSpotAdapter: unexpected account.balances shape")
        return balances

    def ping(self) -> Dict[str, Any]:
        _require_network_allowed()
        status, _, data = self._request("GET", "/api/v3/ping", params={}, signed=False)
        # Binance returns {} on success; keep JSON object
        return self._decode_json(status, data)

    def get_ticker_price(self, symbol: str) -> Decimal:
        _require_network_allowed()
        if not isinstance(symbol, str) or not symbol:
            raise TypeError("symbol must be a non-empty str")

        status, _, data = self._request("GET", "/api/v3/ticker/price", params={"symbol": symbol}, signed=False)
        payload = self._decode_json(status, data)
        p = payload.get("price")
        try:
            return _to_decimal(p)
        except Exception as e:
            raise RuntimeError("BinanceSpotAdapter: unexpected ticker price payload") from e

    def place_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        _require_network_allowed()
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dict")

        if _env_truthy("MB_REAL_VALIDATE_FILTERS", default="1"):
            self._validate_order_payload(payload)

        # Pass-through order params; caller must provide required fields (symbol, side, type, quantity/quoteOrderQty, etc.)
        status, _, data = self._request("POST", "/api/v3/order", params=payload, signed=True)
        return self._decode_json(status, data)

    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        _require_network_allowed()
        params: Dict[str, Any] = {}
        if symbol is not None:
            sym = str(symbol).strip().upper()
            if not sym:
                raise TypeError("symbol must be non-empty when provided")
            params["symbol"] = sym
        status, _, data = self._request("GET", "/api/v3/openOrders", params=params, signed=True)
        payload = self._decode_json_any(status, data)
        if not isinstance(payload, list):
            raise RuntimeError("BinanceSpotAdapter: expected JSON list for openOrders")
        return [dict(x) for x in payload if isinstance(x, dict)]

    def get_order(
        self,
        *,
        symbol: str,
        order_id: Optional[str] = None,
        client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        _require_network_allowed()
        sym = str(symbol).strip().upper()
        if not sym:
            raise TypeError("symbol must be non-empty")
        if not order_id and not client_order_id:
            raise TypeError("either order_id or client_order_id must be provided")

        params: Dict[str, Any] = {"symbol": sym}
        if order_id:
            params["orderId"] = str(order_id)
        if client_order_id:
            params["origClientOrderId"] = str(client_order_id)

        status, _, data = self._request("GET", "/api/v3/order", params=params, signed=True)
        payload = self._decode_json_any(status, data)
        if not isinstance(payload, dict):
            raise RuntimeError("BinanceSpotAdapter: expected JSON object for order")
        return dict(payload)

    def get_all_orders(
        self,
        *,
        symbol: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        _require_network_allowed()
        sym = str(symbol).strip().upper()
        if not sym:
            raise TypeError("symbol must be non-empty")

        params: Dict[str, Any] = {
            "symbol": sym,
            "limit": int(limit),
        }
        if start_time is not None:
            params["startTime"] = int(start_time)
        if end_time is not None:
            params["endTime"] = int(end_time)

        status, _, data = self._request("GET", "/api/v3/allOrders", params=params, signed=True)
        payload = self._decode_json_any(status, data)
        if not isinstance(payload, list):
            raise RuntimeError("BinanceSpotAdapter: expected JSON list for allOrders")
        return [dict(x) for x in payload if isinstance(x, dict)]

    def get_my_trades(
        self,
        *,
        symbol: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        _require_network_allowed()
        sym = str(symbol).strip().upper()
        if not sym:
            raise TypeError("symbol must be non-empty")

        params: Dict[str, Any] = {
            "symbol": sym,
            "limit": int(limit),
        }
        if start_time is not None:
            params["startTime"] = int(start_time)
        if end_time is not None:
            params["endTime"] = int(end_time)

        status, _, data = self._request("GET", "/api/v3/myTrades", params=params, signed=True)
        payload = self._decode_json_any(status, data)
        if not isinstance(payload, list):
            raise RuntimeError("BinanceSpotAdapter: expected JSON list for myTrades")
        return [dict(x) for x in payload if isinstance(x, dict)]

    def get_asset_balance(self, asset: str) -> Dict[str, Any]:
        _require_network_allowed()
        wanted = str(asset).strip().upper()
        if not wanted:
            raise TypeError("asset must be non-empty")
        for item in self.get_balances():
            if not isinstance(item, dict):
                continue
            if str(item.get("asset") or "").upper() == wanted:
                return dict(item)
        return {"asset": wanted, "free": "0", "locked": "0"}

    def _validate_order_payload(self, payload: Mapping[str, Any]) -> None:
        sym = payload.get("symbol")
        if not isinstance(sym, str) or not sym:
            raise RuntimeError("BinanceSpotAdapter: validation failed: payload.symbol missing")

        rules = self._rules_by_symbol.get(sym)
        if rules is None:
            raise RuntimeError(f"BinanceSpotAdapter: validation failed: no exchangeInfo rules for symbol={sym}")

        # LOT_SIZE: quantity >= minQty and aligned to stepSize
        if "quantity" in payload and payload.get("quantity") is not None:
            try:
                qty = _to_decimal(payload.get("quantity"))
            except Exception as e:
                raise RuntimeError("BinanceSpotAdapter: validation failed: invalid quantity") from e

            if rules.min_qty is not None and qty < rules.min_qty:
                raise RuntimeError(f"BinanceSpotAdapter: validation failed: quantity<{rules.min_qty} (minQty)")

            if rules.step_size is not None and not _is_step_aligned(qty, rules.step_size):
                raise RuntimeError(f"BinanceSpotAdapter: validation failed: quantity not aligned to stepSize={rules.step_size}")

        # MIN_NOTIONAL: prefer quoteOrderQty, else use price*quantity if both present
        if rules.min_notional is not None:
            if "quoteOrderQty" in payload and payload.get("quoteOrderQty") is not None:
                try:
                    qoq = _to_decimal(payload.get("quoteOrderQty"))
                except Exception as e:
                    raise RuntimeError("BinanceSpotAdapter: validation failed: invalid quoteOrderQty") from e
                if qoq < rules.min_notional:
                    raise RuntimeError(f"BinanceSpotAdapter: validation failed: quoteOrderQty<{rules.min_notional} (minNotional)")
            else:
                # If price and quantity exist, validate notionally
                if payload.get("price") is not None and payload.get("quantity") is not None:
                    try:
                        price = _to_decimal(payload.get("price"))
                        qty = _to_decimal(payload.get("quantity"))
                    except Exception as e:
                        raise RuntimeError("BinanceSpotAdapter: validation failed: invalid price/quantity") from e
                    notional = price * qty
                    if notional < rules.min_notional:
                        raise RuntimeError(f"BinanceSpotAdapter: validation failed: notional<{rules.min_notional} (minNotional)")

    # --- Internals -----------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any],
        signed: bool,
    ) -> Tuple[int, Dict[str, str], bytes]:
        base = self._cfg.base_url.rstrip("/")
        url = f"{base}{path}"

        headers: Dict[str, str] = {
            "Accept": "application/json",
            "X-MBX-APIKEY": self._cfg.api_key,
        }

        q_params: Dict[str, Any] = dict(params or {})
        body: Optional[bytes] = None

        if signed:
            q_params.setdefault("timestamp", self._now_ms())
            qs = _qs_sorted(q_params)
            sig = _hmac_sha256_hex(self._cfg.api_secret, qs)
            qs = f"{qs}&signature={sig}"
        else:
            qs = _qs_sorted(q_params)

        if method.upper() == "GET":
            if qs:
                url = f"{url}?{qs}"
        else:
            # Binance expects application/x-www-form-urlencoded for many endpoints
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            body = qs.encode("utf-8")

        status, resp_headers, data = self._transport.request(method.upper(), url, headers=headers, body=body)
        return int(status), dict(resp_headers or {}), data

    def _decode_json(self, status: int, data: bytes) -> Dict[str, Any]:
        obj = self._decode_json_any(status, data)
        if not isinstance(obj, dict):
            raise RuntimeError("BinanceSpotAdapter: expected JSON object")
        return obj

    def _decode_json_any(self, status: int, data: bytes) -> Any:
        try:
            obj = json.loads((data or b"{}").decode("utf-8"))
        except Exception as e:
            raise RuntimeError(f"BinanceSpotAdapter: invalid JSON (status={status})") from e

        if not (200 <= int(status) < 300):
            # Preserve error payload for diagnostics
            raise RuntimeError(f"BinanceSpotAdapter: HTTP {status}: {obj}")
        return obj