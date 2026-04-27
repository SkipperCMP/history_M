from __future__ import annotations

from contracts.snapshots import CoreSnapshot


def _format_portfolio_usd(raw: float | int | str | None) -> str:
    try:
        value = float(raw if raw is not None else 0.0)
    except Exception:
        value = 0.0
    return f"${value:.2f}"


def _format_portfolio_number(raw: str) -> str:
    try:
        value = float(str(raw).strip())
    except Exception:
        return "n/a"

    if value == 0:
        return "0"
    if abs(value) >= 1000:
        return f"{value:.0f}"
    if abs(value) >= 1:
        return f"{value:.2f}".rstrip("0").rstrip(".")
    if abs(value) >= 0.001:
        return f"{value:.5f}".rstrip("0").rstrip(".")
    return f"{value:.8f}".rstrip("0").rstrip(".")


def _build_portfolio_balance_summary(real_portfolio: dict) -> str | None:
    if str(real_portfolio.get("status") or "") != "OK":
        return None

    balances = real_portfolio.get("balances") or []
    if not isinstance(balances, list):
        return None

    entries: dict[str, dict[str, float]] = {}
    total_usd = 0.0

    for item in balances:
        if not isinstance(item, dict):
            continue

        asset = str(item.get("asset") or "").strip().upper()
        if not asset:
            continue

        free = str(item.get("free") or "0").strip() or "0"
        locked = str(item.get("locked") or "0").strip() or "0"

        try:
            total = float(free) + float(locked)
        except Exception:
            total = 0.0

        usd_value_raw = item.get("usd_value")
        try:
            usd_value = float(usd_value_raw) if usd_value_raw is not None else (total if asset == "USDT" else 0.0)
        except Exception:
            usd_value = total if asset == "USDT" else 0.0

        entries[asset] = {"total": total, "usd_value": usd_value}
        total_usd += usd_value

    if not entries:
        return None

    total_usd_display_raw = real_portfolio.get("portfolio_total_usd_display")
    try:
        total_usd_display = float(total_usd_display_raw) if total_usd_display_raw is not None else total_usd
    except Exception:
        total_usd_display = total_usd

    parts = [_format_portfolio_usd(total_usd_display)]

    usdt_total = float((entries.get("USDT") or {}).get("total") or 0.0)
    parts.append(f"USDT {_format_portfolio_number(str(usdt_total))}")

    btc_total = float((entries.get("BTC") or {}).get("total") or 0.0)
    btc_usd = float((entries.get("BTC") or {}).get("usd_value") or 0.0)
    if btc_total > 0:
        parts.append(
            f"BTC {_format_portfolio_number(str(btc_total))} ({_format_portfolio_usd(btc_usd)})"
        )

    bnb_total = float((entries.get("BNB") or {}).get("total") or 0.0)
    bnb_usd = float((entries.get("BNB") or {}).get("usd_value") or 0.0)
    parts.append(
        f"BNB {_format_portfolio_number(str(bnb_total))} ({_format_portfolio_usd(bnb_usd)})"
    )

    other_assets: list[tuple[str, float, float]] = []
    for asset, payload in entries.items():
        if asset in {"USDT", "BTC", "BNB"}:
            continue
        asset_total = float(payload.get("total") or 0.0)
        asset_usd = float(payload.get("usd_value") or 0.0)
        if asset_usd < 0.01:
            continue
        other_assets.append((asset, asset_total, asset_usd))

    if len(other_assets) == 1:
        asset, asset_total, asset_usd = other_assets[0]
        parts.append(
            f"{asset} {_format_portfolio_number(str(asset_total))} ({_format_portfolio_usd(asset_usd)})"
        )
    elif len(other_assets) > 1:
        other_total_usd = sum(asset_usd for _, _, asset_usd in other_assets)
        parts.append(f"+{len(other_assets)} ASSETS ({_format_portfolio_usd(other_total_usd)})")

    return " | ".join(parts)


def render_portfolio_panel(snap: CoreSnapshot, *, max_items: int = 12) -> str:
    rp = (snap.status or {}).get("real_portfolio") or {}
    if not isinstance(rp, dict):
        return "real_portfolio: (invalid)\n"

    status = str(rp.get("status", "UNKNOWN"))
    fee_asset = str(rp.get("fee_asset", "") or "")
    source = rp.get("source")
    fetched_at_utc = rp.get("fetched_at_utc")
    fetch_latency_ms = rp.get("fetch_latency_ms")
    portfolio_total_usd_raw = rp.get("portfolio_total_usd_raw")
    portfolio_total_usd_display = rp.get("portfolio_total_usd_display")
    reason = rp.get("reason")
    err = rp.get("error")
    balance_summary = _build_portfolio_balance_summary(rp)

    lines: list[str] = []
    lines.append(f"real_portfolio.status: {status}")
    if fee_asset:
        lines.append(f"fee_asset: {fee_asset}")
    if source:
        lines.append(f"source: {source}")
    if fetched_at_utc:
        lines.append(f"fetched_at_utc: {fetched_at_utc}")
    if isinstance(fetch_latency_ms, int):
        lines.append(f"fetch_latency_ms: {fetch_latency_ms}")
    if isinstance(portfolio_total_usd_raw, (int, float)):
        lines.append(f"portfolio_total_usd_raw: {float(portfolio_total_usd_raw):.8f}".rstrip("0").rstrip("."))
    if isinstance(portfolio_total_usd_display, (int, float)):
        lines.append(f"portfolio_total_usd_display: {float(portfolio_total_usd_display):.2f}")
    if balance_summary:
        lines.append(f"balance_summary: {balance_summary}")
    if reason:
        lines.append(f"reason: {reason}")
    if err:
        lines.append(f"error: {err}")

    balances = rp.get("balances")
    if isinstance(balances, list) and balances:
        lines.append("balances:")
        shown = 0
        for b in balances:
            if not isinstance(b, dict):
                continue
            asset = str(b.get("asset", "") or "")
            free = str(b.get("free", "0"))
            locked = str(b.get("locked", "0"))
            if not asset:
                continue

            line = f"  - {asset}: free={free} locked={locked}"
            usd_value = b.get("usd_value")
            if usd_value is not None:
                try:
                    line += f" usd_value={_format_portfolio_usd(usd_value)}"
                except Exception:
                    pass

            lines.append(line)
            shown += 1
            if shown >= int(max_items):
                break

        if len(balances) > shown:
            lines.append(f"  ... ({len(balances) - shown} more)")
    else:
        lines.append("balances: (none)")

    return "\n".join(lines).rstrip() + "\n"