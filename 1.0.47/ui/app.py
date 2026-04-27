from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from contracts.snapshots import CoreSnapshot
from contracts.ui_navigation import (
    get_canonical_desktop_panel_registry,
    get_canonical_desktop_tabs,
)
from ui.widgets.explain_panel import render_explain_panel
from ui.widgets.health_panel import render_health_panel
from ui.widgets.live_dashboard import (
    render_activity_feed_panel,
    render_incident_replay_panel,
    render_journal_panel,
    render_market_chart_panel,
    render_monitoring_state_panel,
    render_notifications_panel,
    render_observability_layer_panel,
    render_operator_attention_panel,
    render_operator_attention_strip,
    render_operator_control_surface,
    render_operator_explain_summary_panel,
    render_operator_hints_panel,
    render_operator_status_overview_panel,
    render_performance_contracts_panel,
    render_portfolio_ownership_summary_panel,
    render_position_recovery_panel,
    render_real_orphan_positions_panel,
    render_real_positions_panel,
    render_real_strategy_ambiguous_ownership_panel,
    render_real_strategy_instances_panel,
    render_real_strategy_manual_assets_panel,
    render_real_final_acceptance_panel,
    render_real_strategy_operator_mode_panel,
    render_real_strategy_operator_summary_panel,
    render_real_strategy_ownership_panel,
    render_strategy_intelligence_panel,
    render_strategy_signaling_panel,
    render_real_strategy_protection_panel,
    render_real_strategy_recovery_panel,
    render_real_strategy_triple_panel,
    render_real_trades_panel,
    render_recovery_wizard_panel,
    render_safe_mode_explain_panel,
    render_sim_portfolio_panel,
    render_sim_positions_panel,
    render_sim_trades_panel,
    render_system_status_summary_panel,
)
from ui.widgets.portfolio_panel import render_portfolio_panel


@dataclass(frozen=True)
class DesktopTabSpec:
    name: str
    body: str


def _placeholder_snapshot(reason_code: str) -> CoreSnapshot:
    return CoreSnapshot(ts_utc="", status={"reason_code": str(reason_code)})


def build_desktop_panel_registry() -> dict[str, dict[str, str]]:
    return get_canonical_desktop_panel_registry()


def build_primary_desktop_entrypoint(snap: CoreSnapshot) -> dict[str, str]:
    """
    Resolve the canonical read-only desktop entrypoint from snapshot/status only.

    Contract:
    - uses snapshot.status.operator_attention_surface.primary_navigation_hint when valid
    - never writes to runtime/state
    - falls back deterministically to Market when hint is absent or incompatible
    """
    canonical_tabs = {
        str(item["tab_key"]): str(item["tab_name"])
        for item in get_canonical_desktop_tabs()
        if isinstance(item, dict) and item.get("tab_key") and item.get("tab_name")
    }

    status = getattr(snap, "status", {}) or {}
    if not isinstance(status, dict):
        status = {}

    attention = status.get("operator_attention_surface") or {}
    if not isinstance(attention, dict):
        attention = {}

    hint = attention.get("primary_navigation_hint") or {}
    if not isinstance(hint, dict):
        hint = {}

    tab_key = str(hint.get("tab_key") or "").strip()
    tab_name = str(hint.get("tab_name") or "").strip()
    panel_key = str(hint.get("panel_key") or "").strip()
    panel_title = str(hint.get("panel_title") or "").strip()
    target = str(hint.get("target") or "").strip()

    if tab_key in canonical_tabs and tab_name == canonical_tabs.get(tab_key):
        return {
            "target": target or "-",
            "panel_key": panel_key or "-",
            "tab_key": tab_key,
            "tab_name": tab_name,
            "panel_title": panel_title or "-",
            "source": "primary_navigation_hint",
        }

    return {
        "target": "OPERATOR_STATUS_OVERVIEW",
        "panel_key": "operator_status_overview",
        "tab_key": "market",
        "tab_name": canonical_tabs.get("market", "Market"),
        "panel_title": "Operator Status Overview",
        "source": "default_market",
    }


DESKTOP_THEME_NAME = "Futuristic Mission Control Dashboard (Dark Neon)"
DESKTOP_THEME_TOKENS = (
    "BG_DARK",
    "PANEL_NEON",
    "ACCENT_CYAN",
    "OK_GREEN",
    "WARN_AMBER",
    "BLOCK_RED",
)
DESKTOP_THEME_VISUAL_PRIORITY = "chart-first -> attention -> explain -> observability -> detail"


def format_desktop_window_header(
    snap: CoreSnapshot,
    *,
    runtime_root: str,
    refresh_ms: int,
) -> str:
    """
    Build the desktop-shell header from snapshot/status only.
    """
    ts = getattr(snap, "ts_utc", "") or "n/a"
    entrypoint = build_primary_desktop_entrypoint(snap)
    focus_tab = str(entrypoint.get("tab_name") or "-")
    focus_panel = str(entrypoint.get("panel_title") or "-")
    focus_source = str(entrypoint.get("source") or "-")

    status = getattr(snap, "status", {}) or {}
    if not isinstance(status, dict):
        status = {}

    attention = status.get("operator_attention_surface") or {}
    if not isinstance(attention, dict):
        attention = {}

    shell_priority = str(attention.get("priority") or "-")
    shell_focus_zone = str(attention.get("focus_zone") or "-")
    shell_reason = str(attention.get("primary_reason_code") or "-")

    return (
        f"MontrixBot Desktop (read-only) | runtime_root={runtime_root} | "
        f"refresh_ms={refresh_ms} | snapshot.ts_utc={ts} | "
        f"theme={DESKTOP_THEME_NAME} | "
        f"primary_entry={focus_tab} -> {focus_panel} | source={focus_source} | "
        f"shell_focus={shell_priority}/{shell_focus_zone}/{shell_reason}"
    )


def render_desktop_theme_banner() -> str:
    """
    Render the canonical desktop-shell theme contract as a read-only text banner.
    """
    lines = [
        "=== MontrixBot :: Mission Control Theme (read-only) ===",
        f"theme_name:                  {DESKTOP_THEME_NAME}",
        f"visual_priority:            {DESKTOP_THEME_VISUAL_PRIORITY}",
        f"theme_tokens:               {', '.join(DESKTOP_THEME_TOKENS)}",
        "style_contract:             dark surface | neon frame emphasis | operator-first mission-control hierarchy",
    ]
    return "\n".join(lines) + "\n"


def _toolbar_button_palette(label: str) -> tuple[str, str]:
    label_norm = str(label).strip().upper()
    if label_norm == "SIM START":
        return ("#0b3b2e", "#86efac")
    if label_norm == "SIM STOP":
        return ("#3f2a0b", "#fcd34d")
    if label_norm == "REAL START":
        return ("#123a5a", "#93c5fd")
    if label_norm == "REAL STOP":
        return ("#4c1d1d", "#fca5a5")
    return ("#111827", "#60a5fa")


def _toolbar_badge_palette(label: str, value: str) -> tuple[str, str]:
    label_norm = str(label).strip().upper()
    value_norm = str(value).strip().upper()

    if label_norm == "SAFE":
        if value_norm in {"NORMAL", "OFF"}:
            return ("#0b3b2e", "#86efac")
        return ("#3f2a0b", "#fcd34d")

    if label_norm == "ARMED":
        if value_norm == "ON":
            return ("#4c1d1d", "#fca5a5")
        return ("#1f2937", "#cbd5e1")

    if label_norm == "MONITOR":
        if value_norm in {"READY", "OK", "NORMAL"}:
            return ("#0b3b2e", "#86efac")
        if value_norm in {"ATTENTION", "WARN", "WARNING"}:
            return ("#3f2a0b", "#fcd34d")
        return ("#1f2937", "#cbd5e1")

    if label_norm == "SNAPSHOT":
        if value_norm in {"FRESH", "READY"}:
            return ("#0b3b2e", "#86efac")
        if value_norm in {"STALE", "ATTENTION", "WARN", "WARNING"}:
            return ("#3f2a0b", "#fcd34d")
        return ("#1f2937", "#cbd5e1")

    if label_norm == "BLOCKERS":
        if value_norm == "-":
            return ("#0b3b2e", "#86efac")
        return ("#4c1d1d", "#fca5a5")

    return ("#111827", "#e5e7eb")


_DESKTOP_NOTEBOOK_TAB_PADDING = (10, 5)
_DESKTOP_NOTEBOOK_TAB_FONT = ("TkDefaultFont", 9, "bold")

_DESKTOP_TOOLBAR_FIXED_ROW_1 = (
    "SIM START",
    "SIM STOP",
    "REAL START",
    "REAL STOP",
    "SAFE",
    "ARMED",
    "BLOCKERS",
)

_DESKTOP_TOOLBAR_FIXED_ROW_2 = (
    "TF",
    "MONITOR",
    "SNAPSHOT",
    "REAL",
    "BALANCE",
)


def _compute_desktop_window_geometry(*, screen_width: int, screen_height: int) -> str:
    width = max(1180, min(1600, int(screen_width) - 80))
    height = max(720, min(980, int(screen_height) - 140))
    x = max(0, (int(screen_width) - width) // 2)
    y = max(0, (int(screen_height) - height) // 2)
    return f"{width}x{height}+{x}+{y}"


def _normalize_strip_items(items: list[tuple[str, str]]) -> list[tuple[str, str]]:
    return [(str(label), str(value)) for label, value in items]


def _normalize_widget_text(text: str) -> str:
    return text.rstrip() + "\n"


def _should_replace_rendered_text(previous: str | None, new_text: str) -> bool:
    return previous != _normalize_widget_text(new_text)


def _estimate_strip_item_units(label: str, value: str) -> int:
    return max(16, len(str(label).strip()) + len(str(value).strip()) + 10)


def _wrap_strip_items(items: list[tuple[str, str]], *, available_width: int, px_per_unit: int = 8) -> list[list[tuple[str, str]]]:
    capacity = max(48, max(640, int(available_width) - 24) // max(1, int(px_per_unit)))

    rows: list[list[tuple[str, str]]] = []
    current: list[tuple[str, str]] = []
    used = 0

    for label, value in items:
        item = (str(label), str(value))
        item_units = _estimate_strip_item_units(item[0], item[1])
        if current and (used + item_units) > capacity:
            rows.append(current)
            current = []
            used = 0
        current.append(item)
        used += item_units

    if current:
        rows.append(current)

    return rows or [[]]


def _build_fixed_toolbar_rows(items: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    normalized = _normalize_strip_items(items)
    by_label: dict[str, tuple[str, str]] = {}
    for label, value in normalized:
        if label not in by_label:
            by_label[label] = (label, value)

    row_1 = [by_label[label] for label in _DESKTOP_TOOLBAR_FIXED_ROW_1 if label in by_label]
    row_2 = [by_label[label] for label in _DESKTOP_TOOLBAR_FIXED_ROW_2 if label in by_label]

    return [row_1, row_2]


def _format_balance_badge_usd(raw: float | int | str | None) -> str:
    try:
        value = float(raw if raw is not None else 0.0)
    except Exception:
        value = 0.0
    return f"${value:.2f}"
    
    
def _format_balance_badge_number(raw: str) -> str:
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


def _build_real_balance_badge_value(status: dict) -> str:
    rp = status.get("real_portfolio") or {}
    if not isinstance(rp, dict):
        return "n/a"
    if str(rp.get("status") or "") != "OK":
        return "n/a"

    balances = rp.get("balances") or []
    if not isinstance(balances, list):
        return "n/a"

    entries: dict[str, dict[str, float | None]] = {}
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
        return "n/a"

    total_usd_display_raw = rp.get("portfolio_total_usd_display")
    try:
        total_usd_display = float(total_usd_display_raw) if total_usd_display_raw is not None else total_usd
    except Exception:
        total_usd_display = total_usd

    parts = [_format_balance_badge_usd(total_usd_display)]

    usdt_total = float((entries.get("USDT") or {}).get("total") or 0.0)
    parts.append(f"USDT {_format_balance_badge_number(str(usdt_total))}")

    btc_total = float((entries.get("BTC") or {}).get("total") or 0.0)
    btc_usd = float((entries.get("BTC") or {}).get("usd_value") or 0.0)
    if btc_total > 0:
        parts.append(
            f"BTC {_format_balance_badge_number(str(btc_total))} ({_format_balance_badge_usd(btc_usd)})"
        )

    bnb_total = float((entries.get("BNB") or {}).get("total") or 0.0)
    bnb_usd = float((entries.get("BNB") or {}).get("usd_value") or 0.0)
    parts.append(
        f"BNB {_format_balance_badge_number(str(bnb_total))} ({_format_balance_badge_usd(bnb_usd)})"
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
            f"{asset} {_format_balance_badge_number(str(asset_total))} ({_format_balance_badge_usd(asset_usd)})"
        )
    elif len(other_assets) > 1:
        other_total_usd = sum(asset_usd for _, _, asset_usd in other_assets)
        parts.append(f"+{len(other_assets)} ASSETS ({_format_balance_badge_usd(other_total_usd)})")

    return " | ".join(parts)


def build_desktop_control_strip_items(snap: CoreSnapshot) -> list[tuple[str, str]]:
    """
    Build a compact read-only operator toolbar model from snapshot/status only.
    """
    status = getattr(snap, "status", {}) or {}
    if not isinstance(status, dict):
        status = {}

    market = status.get("market_chart_surface") or {}
    if not isinstance(market, dict):
        market = {}

    gate = status.get("real_operator_gate") or {}
    if not isinstance(gate, dict):
        gate = {}

    monitoring = status.get("monitoring_state") or {}
    if not isinstance(monitoring, dict):
        monitoring = {}

    blockers = gate.get("blockers") or []
    if not isinstance(blockers, list):
        blockers = []

    balance_badge = _build_real_balance_badge_value(status)

    blocker_codes = ",".join(
        str(item.get("code"))
        for item in blockers
        if isinstance(item, dict) and item.get("code")
    )

    return [
        ("SIM START", "display-only"),
        ("SIM STOP", "display-only"),
        ("REAL START", "display-only"),
        ("REAL STOP", "display-only"),
        ("TF", str(market.get("timeframe") or "n/a")),
        ("SAFE", str(status.get("safe_mode_status") or "n/a")),
        ("ARMED", "ON" if bool(gate.get("armed")) else "OFF"),
        ("REAL", str(gate.get("real_mode") or "n/a")),
        ("BALANCE", balance_badge),
        ("MONITOR", str(monitoring.get("status") or "n/a")),
        ("SNAPSHOT", str(status.get("snapshot_freshness") or "n/a")),
        ("BLOCKERS", blocker_codes or "-"),
    ]


def build_market_terminal_strip_items(snap: CoreSnapshot) -> list[tuple[str, str]]:
    """
    Build a compact market-first terminal strip from snapshot/status only.

    Contract:
    - read-only
    - snapshot-only
    - no runtime/state writes
    - no execution authority
    """
    status = getattr(snap, "status", {}) or {}
    if not isinstance(status, dict):
        status = {}

    market = status.get("market_chart_surface") or {}
    if not isinstance(market, dict):
        market = {}

    gate = status.get("real_operator_gate") or {}
    if not isinstance(gate, dict):
        gate = {}

    points = market.get("points") or []
    if not isinstance(points, list):
        points = []

    has_ohlc = any(
        isinstance(pt, dict)
        and any(pt.get(key) is not None for key in ("open", "high", "low", "close"))
        for pt in points
    )

    latest_close = market.get("latest_close")
    latest_price = market.get("latest_price")
    price_value = latest_close if latest_close is not None else latest_price

    return [
        ("MARKET", str(market.get("symbol") or "n/a")),
        ("TF", str(market.get("timeframe") or "n/a")),
        ("CHART", str(market.get("status") or "n/a")),
        ("TREND", str(market.get("trend") or "n/a")),
        ("PRICE", str(price_value if price_value is not None else "n/a")),
        ("MODE", "OHLC" if has_ohlc else "PRICE_ONLY"),
        ("SAFE", str(status.get("safe_mode_status") or "n/a")),
        ("ARMED", "ON" if bool(gate.get("armed")) else "OFF"),
        ("SYMBOL", str(market.get("symbol") or "n/a")),
    ]
    
    
def build_desktop_tab_sections(
    snap: CoreSnapshot,
    *,
    strategy: str | None = None,
    notes_min_severity: str = "INFO",
    notes_limit: int = 20,
    notes_history_limit: int = 30,
    notes_code_filter: str | None = None,
) -> dict[str, list[tuple[str, str]]]:
    """
    Build canonical desktop tab sections for the operator cockpit shell.

    Contract:
    - read-only
    - snapshot-only
    - no runtime/state writes
    - no execution authority
    """
    tab_name_by_key = {
        item["tab_key"]: item["tab_name"]
        for item in get_canonical_desktop_tabs()
        if isinstance(item, dict) and item.get("tab_key") and item.get("tab_name")
    }

    settings_text = "\n".join(
        [
            "=== MontrixBot :: Settings (desktop shell, read-only) ===",
            "",
            "mode: read-only",
            "theme: Futuristic Mission Control Dashboard (Dark Neon)",
            "navigation: canonical tabs",
            "data_source: snapshot.status surfaces only",
            f"snapshot.ts_utc: {getattr(snap, 'ts_utc', '') or 'n/a'}",
        ]
    ).rstrip() + "\n"

    return {
        tab_name_by_key.get("market", "Market"): [
            ("Operator Control Surface", render_operator_control_surface(snap)),
            ("Market Chart", render_market_chart_panel(snap)),
            ("Attention Strip", render_operator_attention_strip(snap)),
            ("REAL Positions", render_real_positions_panel(snap)),
            ("REAL Trades", render_real_trades_panel(snap)),
            ("Portfolio", render_portfolio_panel(snap)),
            ("Operator Status Overview", render_operator_status_overview_panel(snap)),
            ("System Status Summary", render_system_status_summary_panel(snap)),
        ],
        tab_name_by_key.get("trades", "Trades"): [
            ("SIM Portfolio", render_sim_portfolio_panel(snap)),
            ("SIM Positions", render_sim_positions_panel(snap)),
            ("SIM Trades", render_sim_trades_panel(snap)),
            (
                "Notifications",
                render_notifications_panel(
                    snap,
                    min_severity=notes_min_severity,
                    max_items=notes_limit,
                    history_max_items=notes_history_limit,
                    code_filter=notes_code_filter,
                ),
            ),
            ("Operator Hints", render_operator_hints_panel(snap)),
            ("Incident / Replay", render_incident_replay_panel(snap)),
        ],
        tab_name_by_key.get("strategies", "Strategies"): [
            ("Operator Attention", render_operator_attention_panel(snap)),
            ("Operator Explain Summary", render_operator_explain_summary_panel(snap)),
            ("REAL Strategy Operator Mode", render_real_strategy_operator_mode_panel(snap)),
            ("REAL Strategy Operator Summary", render_real_strategy_operator_summary_panel(snap)),
            ("Strategy Intelligence", render_strategy_intelligence_panel(snap)),
            ("Strategy Signaling", render_strategy_signaling_panel(snap)),
            ("REAL Final Acceptance", render_real_final_acceptance_panel(snap)),
            ("REAL Strategy Triple", render_real_strategy_triple_panel(snap)),
            ("REAL Strategy Instances", render_real_strategy_instances_panel(snap)),
            ("REAL Strategy Ownership", render_real_strategy_ownership_panel(snap)),
            ("REAL Strategy Protection", render_real_strategy_protection_panel(snap)),
            ("REAL Strategy Recovery", render_real_strategy_recovery_panel(snap)),
            ("REAL Orphan Positions", render_real_orphan_positions_panel(snap)),
            ("REAL Strategy Manual Assets", render_real_strategy_manual_assets_panel(snap)),
            ("REAL Strategy Ambiguous Ownership", render_real_strategy_ambiguous_ownership_panel(snap)),
            ("SAFE MODE Explain", render_safe_mode_explain_panel(snap)),
            (
                "Explain",
                render_explain_panel(
                    snap,
                    strategy_id=strategy,
                    max_tail_items=10,
                    max_line_len=180,
                    max_total_lines=80,
                ),
            ),
        ],
        tab_name_by_key.get("deposit_risk", "Deposit & Risk"): [
            ("Health", render_health_panel(snap)),
            ("Portfolio Ownership Summary", render_portfolio_ownership_summary_panel(snap)),
            ("Performance Contracts", render_performance_contracts_panel(snap)),
            ("Position Recovery", render_position_recovery_panel(snap)),
            ("Recovery Wizard", render_recovery_wizard_panel(snap)),
        ],
        tab_name_by_key.get("journal", "Journal"): [
            (
                "Journal",
                render_journal_panel(
                    snap,
                    min_severity="INFO",
                    max_items=20,
                    event_type_filter=None,
                    search_query=None,
                ),
            ),
            ("Recent Activity", render_activity_feed_panel(snap)),
        ],
        tab_name_by_key.get("settings", "Settings"): [
            ("Desktop Settings", settings_text),
            ("Mission Control Theme", render_desktop_theme_banner()),
            ("Monitoring State", render_monitoring_state_panel(snap)),
            ("Observability Layer", render_observability_layer_panel(snap)),
        ],
    }
    
    
def build_desktop_tab_specs(
    snap: CoreSnapshot,
    *,
    strategy: str | None = None,
    notes_min_severity: str = "INFO",
    notes_limit: int = 20,
    notes_history_limit: int = 30,
    notes_code_filter: str | None = None,
) -> list[DesktopTabSpec]:
    """
    Build canonical desktop tabs from snapshot/status only.

    Contract:
    - read-only
    - snapshot-only
    - no runtime/state writes
    - canonical operator navigation for desktop shell
    """
    tab_name_by_key = {
        item["tab_key"]: item["tab_name"]
        for item in get_canonical_desktop_tabs()
        if isinstance(item, dict) and item.get("tab_key") and item.get("tab_name")
    }

    sections_by_tab = build_desktop_tab_sections(
        snap,
        strategy=strategy,
        notes_min_severity=notes_min_severity,
        notes_limit=notes_limit,
        notes_history_limit=notes_history_limit,
        notes_code_filter=notes_code_filter,
    )

    ordered_names = [
        tab_name_by_key.get("market", "Market"),
        tab_name_by_key.get("trades", "Trades"),
        tab_name_by_key.get("strategies", "Strategies"),
        tab_name_by_key.get("deposit_risk", "Deposit & Risk"),
        tab_name_by_key.get("journal", "Journal"),
        tab_name_by_key.get("settings", "Settings"),
    ]

    out: list[DesktopTabSpec] = []
    for tab_name in ordered_names:
        body_lines = [f"=== MontrixBot :: {tab_name} (desktop shell, read-only) ===", ""]
        for section_title, section_body in sections_by_tab.get(tab_name, []):
            body_lines.append(f"--- {section_title} ---")
            body_lines.append(section_body.rstrip())
            body_lines.append("")
        out.append(DesktopTabSpec(name=tab_name, body="\n".join(body_lines).rstrip() + "\n"))
    return out


def launch_desktop_window(
    snapshot_provider: Callable[[], CoreSnapshot],
    *,
    runtime_root: str = "runtime",
    refresh_ms: int = 2000,
    strategy: str | None = None,
    notes_min_severity: str = "INFO",
    notes_limit: int = 20,
    notes_history_limit: int = 30,
    notes_code_filter: str | None = None,
) -> None:
    """
    Launch a read-only desktop window application.

    Source of truth:
    - snapshot only
    - no writes
    - no execution authority
    """
    import tkinter as tk
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText

    bg = "#0f172a"
    panel_bg = "#111827"
    fg = "#e5e7eb"
    accent = "#60a5fa"

    root = tk.Tk()
    root.title("MontrixBot Desktop (read-only)")
    root.geometry(
        _compute_desktop_window_geometry(
            screen_width=root.winfo_screenwidth(),
            screen_height=root.winfo_screenheight(),
        )
    )
    root.minsize(1180, 720)
    root.configure(bg=bg)
    root.withdraw()

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure("MB.TNotebook", background=bg, borderwidth=0)
    style.configure(
        "MB.TNotebook.Tab",
        background=panel_bg,
        foreground="#cbd5e1",
        padding=_DESKTOP_NOTEBOOK_TAB_PADDING,
        borderwidth=1,
        font=_DESKTOP_NOTEBOOK_TAB_FONT,
    )
    style.map(
        "MB.TNotebook.Tab",
        background=[("selected", "#111827"), ("active", "#172554")],
        foreground=[("selected", "#93c5fd"), ("active", "#bfdbfe")],
    )

    header_var = tk.StringVar(value="MontrixBot Desktop (read-only)")
    header = tk.Label(
        root,
        textvariable=header_var,
        bg=bg,
        fg=fg,
        anchor="w",
        padx=12,
        pady=10,
        font=("TkDefaultFont", 11, "bold"),
    )
    header.pack_forget()

    toolbar = tk.Frame(root, bg=bg)
    toolbar.pack(fill="x", padx=8, pady=(0, 6))

    market_strip = tk.Frame(root, bg=bg)
    market_strip.pack(fill="x", padx=8, pady=(0, 8))

    notebook = ttk.Notebook(root, style="MB.TNotebook")
    notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    widgets: dict[str, dict[str, ScrolledText]] = {}
    tab_id_by_name: dict[str, str] = {}
    auto_selected_primary_tab = False
    first_present_done = False
    last_header_text = ""
    latest_sections_by_tab: dict[str, dict[str, str]] = {}
    last_toolbar_items: list[tuple[str, str]] = []
    last_market_strip_items: list[tuple[str, str]] = []
    last_section_bodies: dict[tuple[str, str], str] = {}
    last_layout_width = 0

    def _set_text(w: ScrolledText, text: str, *, cache_key: tuple[str, str]) -> None:
        nonlocal last_section_bodies

        normalized = _normalize_widget_text(text)
        if last_section_bodies.get(cache_key) == normalized:
            return

        try:
            yview = w.yview()
        except Exception:
            yview = None

        try:
            xview = w.xview()
        except Exception:
            xview = None

        w.configure(state="normal")
        w.delete("1.0", "end")
        w.insert("1.0", normalized)

        if yview:
            try:
                w.yview_moveto(yview[0])
            except Exception:
                pass

        if xview:
            try:
                w.xview_moveto(xview[0])
            except Exception:
                pass

        w.configure(state="disabled")
        last_section_bodies[cache_key] = normalized

    def _rebuild_toolbar(items: list[tuple[str, str]]) -> None:
        nonlocal last_toolbar_items
        normalized_items = _normalize_strip_items(items)

        if normalized_items == last_toolbar_items and toolbar.winfo_children():
            return

        last_toolbar_items = normalized_items

        for child in toolbar.winfo_children():
            child.destroy()

        fixed_rows = _build_fixed_toolbar_rows(last_toolbar_items)

        for row_items in fixed_rows:
            row_frame = tk.Frame(toolbar, bg=bg)
            row_frame.pack(fill="x", anchor="w")

            for label, value in row_items:
                if label in {"SIM START", "SIM STOP", "REAL START", "REAL STOP"}:
                    btn_bg, btn_fg = _toolbar_button_palette(label)
                    btn = tk.Button(
                        row_frame,
                        text=label,
                        state="disabled",
                        bg=btn_bg,
                        fg=btn_fg,
                        activebackground=btn_bg,
                        activeforeground=btn_fg,
                        disabledforeground=btn_fg,
                        relief="groove",
                        padx=16,
                        pady=8,
                        borderwidth=1,
                        font=("TkDefaultFont", 10, "bold"),
                        highlightthickness=1,
                        highlightbackground="#1e293b",
                    )
                    btn.pack(side="left", padx=(0, 8), pady=4)
                    continue

                badge_bg, badge_fg = _toolbar_badge_palette(label, value)
                badge = tk.Frame(row_frame, bg=badge_bg, relief="groove", borderwidth=1)
                badge.pack(side="left", padx=(0, 8), pady=4)

                tk.Label(
                    badge,
                    text=f"{label}:",
                    bg=badge_bg,
                    fg="#93c5fd",
                    padx=8,
                    pady=6,
                    font=("TkDefaultFont", 9, "bold"),
                ).pack(side="left")

                tk.Label(
                    badge,
                    text=value,
                    bg=badge_bg,
                    fg=badge_fg,
                    padx=8,
                    pady=6,
                    font=("TkDefaultFont", 9, "bold"),
                ).pack(side="left")

    def _rebuild_market_strip(items: list[tuple[str, str]]) -> None:
        nonlocal last_market_strip_items
        normalized_items = _normalize_strip_items(items)

        if normalized_items == last_market_strip_items and market_strip.winfo_children():
            return

        last_market_strip_items = normalized_items

        for child in market_strip.winfo_children():
            child.destroy()

        single_row_items = last_market_strip_items

        for col_idx, (label, value) in enumerate(single_row_items):
            badge = tk.Frame(
                market_strip,
                bg="#0b1220",
                relief="groove",
                borderwidth=1,
                highlightthickness=1,
                highlightbackground="#1e3a8a",
            )
            badge.grid(row=0, column=col_idx, padx=(0, 8), pady=2, sticky="w")

            tk.Label(
                badge,
                text=label,
                bg="#0b1220",
                fg="#60a5fa",
                padx=8,
                pady=4,
                font=("Consolas", 10, "bold"),
            ).pack(side="left")

            tk.Label(
                badge,
                text=value,
                bg="#0b1220",
                fg="#e5e7eb",
                padx=8,
                pady=4,
                font=("Consolas", 10),
            ).pack(side="left")

    def _apply_responsive_shell_layout(width: int) -> None:
        # Header-only responsive pass.
        # Do NOT rebuild toolbar / market strip from <Configure>, otherwise
        # destroy/create loops cause geometry feedback and visible flicker.
        if not isinstance(width, int) or width < 400:
            return
        header.configure(wraplength=max(640, int(width) - 32), justify="left")

    def _on_root_configure(event: object) -> None:
        nonlocal last_layout_width
        try:
            width = int(getattr(event, "width", 0) or 0)
            if width < 400:
                return
            if abs(width - last_layout_width) < 24:
                return
            last_layout_width = width
            _apply_responsive_shell_layout(width)
        except Exception:
            return

    def _get_selected_tab_name() -> str:
        try:
            selected = notebook.select()
            return str(notebook.tab(selected, "text") or "")
        except Exception:
            return ""

    def _render_tab(tab_name: str) -> None:
        rendered = latest_sections_by_tab.get(tab_name, {})
        section_widgets = widgets.get(tab_name, {})
        for section_title, widget in section_widgets.items():
            _set_text(
                widget,
                rendered.get(section_title, ""),
                cache_key=(tab_name, section_title),
            )

    def _on_tab_changed(event: object) -> None:
        tab_name = _get_selected_tab_name()
        if tab_name:
            _render_tab(tab_name)

    def _read_widget_text(widget: ScrolledText) -> str:
        try:
            return str(widget.get("1.0", "end-1c") or "")
        except Exception:
            return ""

    def _copy_text_value(value: str) -> None:
        try:
            root.clipboard_clear()
            root.clipboard_append(str(value or ""))
            root.update_idletasks()
        except Exception:
            return

    def _open_section_window(title: str, widget: ScrolledText) -> None:
        detail = tk.Toplevel(root)
        detail.title(f"MontrixBot :: {title} (read-only)")
        detail.geometry("1180x760")
        detail.minsize(860, 520)
        detail.configure(bg=bg)

        shell = tk.Frame(detail, bg=bg)
        shell.pack(fill="both", expand=True, padx=8, pady=8)

        actions = tk.Frame(shell, bg=bg)
        actions.pack(fill="x", pady=(0, 6))

        detail_text = ScrolledText(
            shell,
            wrap="none",
            bg="#020617",
            fg=fg,
            insertbackground=fg,
            relief="flat",
            padx=12,
            pady=12,
            font=("Consolas", 10),
            borderwidth=0,
        )

        def _copy_detail_text() -> None:
            _copy_text_value(_read_widget_text(detail_text))

        copy_btn = tk.Button(
            actions,
            text="COPY",
            command=_copy_detail_text,
            bg=panel_bg,
            fg=fg,
            activebackground="#172554",
            activeforeground=fg,
            relief="flat",
            padx=10,
            pady=3,
            font=("TkDefaultFont", 9, "bold"),
        )
        copy_btn.pack(side="right")

        close_btn = tk.Button(
            actions,
            text="CLOSE",
            command=detail.destroy,
            bg=panel_bg,
            fg=fg,
            activebackground="#172554",
            activeforeground=fg,
            relief="flat",
            padx=10,
            pady=3,
            font=("TkDefaultFont", 9, "bold"),
        )
        close_btn.pack(side="right", padx=(0, 6))

        detail_text.pack(fill="both", expand=True)
        detail_text.insert("1.0", _normalize_widget_text(_read_widget_text(widget)))
        detail_text.configure(state="disabled")

    def _attach_section_actions(box: tk.LabelFrame, title: str, widget: ScrolledText) -> None:
        actions = tk.Frame(box, bg=panel_bg)
        actions.pack(fill="x", pady=(0, 6))

        copy_btn = tk.Button(
            actions,
            text="COPY",
            command=lambda: _copy_text_value(_read_widget_text(widget)),
            bg=panel_bg,
            fg=fg,
            activebackground="#172554",
            activeforeground=fg,
            relief="flat",
            padx=8,
            pady=2,
            font=("TkDefaultFont", 8, "bold"),
        )
        copy_btn.pack(side="right")

        open_btn = tk.Button(
            actions,
            text="OPEN",
            command=lambda: _open_section_window(title, widget),
            bg=panel_bg,
            fg=fg,
            activebackground="#172554",
            activeforeground=fg,
            relief="flat",
            padx=8,
            pady=2,
            font=("TkDefaultFont", 8, "bold"),
        )
        open_btn.pack(side="right", padx=(0, 6))

    def _make_section_widget(parent: tk.Frame, title: str, row: int, col: int) -> ScrolledText:
        box = tk.LabelFrame(
            parent,
            text=title,
            bg=panel_bg,
            fg=accent,
            bd=1,
            padx=6,
            pady=6,
            font=("TkDefaultFont", 10, "bold"),
            highlightthickness=1,
            highlightbackground="#1e3a8a",
        )
        box.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)

        text = ScrolledText(
            box,
            wrap="word",
            bg="#020617",
            fg=fg,
            insertbackground=fg,
            relief="flat",
            padx=12,
            pady=12,
            height=14,
            font=("Consolas", 10),
            borderwidth=0,
        )
        _attach_section_actions(box, title, text)
        text.pack(fill="both", expand=True)
        text.configure(state="disabled")
        return text

    def _place_section_widget(tab_name: str, frame: tk.Frame, title: str, row: int, col: int) -> ScrolledText:
        if tab_name == "Market":
            frame.columnconfigure(0, weight=3)
            frame.columnconfigure(1, weight=2)

            market_layout: dict[str, tuple[int, int, int, int]] = {
                "Operator Control Surface": (0, 0, 1, 1),
                "Market Chart": (1, 0, 3, 1),
                "Attention Strip": (0, 1, 1, 1),
                "REAL Positions": (1, 1, 1, 1),
                "REAL Trades": (2, 1, 1, 1),
                "Portfolio": (3, 1, 1, 1),
                "Operator Status Overview": (4, 0, 1, 1),
                "System Status Summary": (4, 1, 1, 1),
            }
            layout = market_layout.get(title)
            if layout is not None:
                grid_row, grid_col, row_span, col_span = layout
                for row_idx in range(grid_row, grid_row + row_span):
                    frame.rowconfigure(row_idx, weight=1)
                box = tk.LabelFrame(
                    frame,
                    text=title,
                    bg=panel_bg,
                    fg=accent,
                    bd=1,
                    padx=6,
                    pady=6,
                    font=("TkDefaultFont", 10, "bold"),
                    highlightthickness=1,
                    highlightbackground="#1e3a8a" if title == "Market Chart" else "#1e293b",
                )
                box.grid(
                    row=grid_row,
                    column=grid_col,
                    rowspan=row_span,
                    columnspan=col_span,
                    sticky="nsew",
                    padx=6,
                    pady=6,
                )
                text = ScrolledText(
                    box,
                    wrap="word",
                    bg="#020617" if title == "Market Chart" else panel_bg,
                    fg=fg,
                    insertbackground=fg,
                    relief="flat",
                    padx=12,
                    pady=12,
                    height=22 if title == "Market Chart" else 11,
                    font=("Consolas", 10),
                    borderwidth=0,
                )
                _attach_section_actions(box, title, text)
                text.pack(fill="both", expand=True)
                text.configure(state="disabled")
                return text

        return _make_section_widget(frame, title, row, col)

    placeholder = _placeholder_snapshot("DESKTOP_UI_BOOT")
    placeholder_sections = build_desktop_tab_sections(
        placeholder,
        strategy=strategy,
        notes_min_severity=notes_min_severity,
        notes_limit=notes_limit,
        notes_history_limit=notes_history_limit,
        notes_code_filter=notes_code_filter,
    )

    for tab_name, sections in placeholder_sections.items():
        frame = tk.Frame(notebook, bg=bg)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=2)
        frame.columnconfigure(1, weight=1)

        widgets[tab_name] = {}

        for idx, (section_title, _) in enumerate(sections):
            row = idx // 2
            col = idx % 2
            frame.rowconfigure(row, weight=1)
            widgets[tab_name][section_title] = _place_section_widget(tab_name, frame, section_title, row, col)

        notebook.add(frame, text=tab_name)
        tab_id_by_name[tab_name] = str(frame)

    root.bind("<Configure>", _on_root_configure)
    notebook.bind("<<NotebookTabChanged>>", _on_tab_changed)

    refresh_ms = max(250, int(refresh_ms))

    def _refresh() -> None:
        nonlocal auto_selected_primary_tab, first_present_done, last_header_text, latest_sections_by_tab
        try:
            snap = snapshot_provider()
        except Exception as exc:
            snap = _placeholder_snapshot(f"DESKTOP_UI_REFRESH_ERROR:{exc.__class__.__name__}")

        header_text = format_desktop_window_header(
            snap,
            runtime_root=runtime_root,
            refresh_ms=refresh_ms,
        )
        if header_text != last_header_text:
            header_var.set(header_text)
            last_header_text = header_text

        _rebuild_toolbar(build_desktop_control_strip_items(snap))
        _rebuild_market_strip(build_market_terminal_strip_items(snap))

        primary_entry = build_primary_desktop_entrypoint(snap)
        if not auto_selected_primary_tab:
            primary_tab_name = str(primary_entry.get("tab_name") or "")
            primary_tab_id = tab_id_by_name.get(primary_tab_name)
            if primary_tab_id is not None:
                try:
                    notebook.select(primary_tab_id)
                    auto_selected_primary_tab = True
                except Exception:
                    pass

        sections_by_tab = build_desktop_tab_sections(
            snap,
            strategy=strategy,
            notes_min_severity=notes_min_severity,
            notes_limit=notes_limit,
            notes_history_limit=notes_history_limit,
            notes_code_filter=notes_code_filter,
        )
        latest_sections_by_tab = {
            tab_name: {title: body for title, body in sections}
            for tab_name, sections in sections_by_tab.items()
        }

        active_tab_name = _get_selected_tab_name()
        if not active_tab_name:
            active_tab_name = str(primary_entry.get("tab_name") or "")
        if active_tab_name:
            _render_tab(active_tab_name)

        if not first_present_done:
            root.update_idletasks()
            _apply_responsive_shell_layout(root.winfo_width() or root.winfo_screenwidth())
            root.deiconify()
            first_present_done = True

        root.after(refresh_ms, _refresh)

    _refresh()
    root.mainloop()


def main() -> None:
    from scripts.ui_live import launch_desktop_ui

    launch_desktop_ui(runtime_root="runtime", snapshot_loop_ms=2000)


if __name__ == "__main__":
    main()