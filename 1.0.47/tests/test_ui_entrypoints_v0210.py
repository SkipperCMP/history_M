import unittest
from unittest import mock


class TestUiEntrypointsV0210(unittest.TestCase):
    def test_ui_live_health_delegates_to_ui_live_main(self):
        import scripts.ui_live_health as w

        with mock.patch("scripts.ui_live.main") as m:
            w.main()
            m.assert_called_once()

    def test_ui_explain_delegates_to_ui_live_main(self):
        import scripts.ui_explain as w

        with mock.patch("scripts.ui_live.main") as m:
            w.main()
            m.assert_called_once()

    def test_ui_app_main_delegates_to_desktop_launcher(self):
        import ui.app as w

        with mock.patch("scripts.ui_live.launch_desktop_ui") as m:
            w.main()
            m.assert_called_once_with(runtime_root="runtime", snapshot_loop_ms=2000)

    def test_ui_live_desktop_flag_delegates_to_launch_desktop_ui(self):
        import scripts.ui_live as w

        with mock.patch("scripts.ui_live.launch_desktop_ui") as m:
            w.main(["--desktop", "--runtime-root", "runtime", "--refresh-ms", "1500"])
            m.assert_called_once_with(
                "runtime",
                refresh_ms=1500,
                strategy=None,
                notes_min_severity="INFO",
                notes_limit=20,
                notes_history_limit=30,
                notes_code_filter=None,
            )

    def test_ui_live_desktop_snapshot_loop_flag_delegates_to_launch_desktop_ui(self):
        import scripts.ui_live as w

        with mock.patch("scripts.ui_live.launch_desktop_ui") as m:
            w.main(
                [
                    "--desktop",
                    "--runtime-root",
                    "runtime",
                    "--refresh-ms",
                    "1500",
                    "--snapshot-loop-ms",
                    "2000",
                    "--snapshot-events-limit",
                    "250",
                ]
            )
            m.assert_called_once_with(
                "runtime",
                refresh_ms=1500,
                strategy=None,
                notes_min_severity="INFO",
                notes_limit=20,
                notes_history_limit=30,
                notes_code_filter=None,
                snapshot_loop_ms=2000,
                snapshot_events_limit=250,
            )


def test_normalize_strip_items_stringifies_stably():
    from ui.app import _normalize_strip_items

    assert _normalize_strip_items([("SAFE", "DEGRADED"), ("ARMED", 1), (2, None)]) == [
        ("SAFE", "DEGRADED"),
        ("ARMED", "1"),
        ("2", "None"),
    ]

def test_build_fixed_toolbar_rows_uses_deterministic_grouping():
    from ui.app import _build_fixed_toolbar_rows

    rows = _build_fixed_toolbar_rows(
        [
            ("SIM START", "display-only"),
            ("SIM STOP", "display-only"),
            ("REAL START", "display-only"),
            ("REAL STOP", "display-only"),
            ("TF", "1m"),
            ("SAFE", "NORMAL"),
            ("ARMED", "ON"),
            ("REAL", "binance_spot"),
            ("BALANCE", "USDT:10|BNB:0.1|BTC:0"),
            ("MONITOR", "READY"),
            ("SNAPSHOT", "FRESH"),
            ("BLOCKERS", "-"),
            ("SYMBOL", "BTCUSDT"),
        ]
    )

    assert rows == [
        [
            ("SIM START", "display-only"),
            ("SIM STOP", "display-only"),
            ("REAL START", "display-only"),
            ("REAL STOP", "display-only"),
            ("SAFE", "NORMAL"),
            ("ARMED", "ON"),
            ("BLOCKERS", "-"),
        ],
        [
            ("TF", "1m"),
            ("MONITOR", "READY"),
            ("SNAPSHOT", "FRESH"),
            ("REAL", "binance_spot"),
            ("BALANCE", "USDT:10|BNB:0.1|BTC:0"),
        ],
    ]
    
    
def test_desktop_notebook_tab_style_constants_are_compact():
    from ui.app import _DESKTOP_NOTEBOOK_TAB_PADDING, _DESKTOP_NOTEBOOK_TAB_FONT

    assert _DESKTOP_NOTEBOOK_TAB_PADDING == (10, 5)
    assert _DESKTOP_NOTEBOOK_TAB_FONT == ("TkDefaultFont", 9, "bold")


def test_normalize_widget_text_appends_single_terminal_newline():
    from ui.app import _normalize_widget_text

    assert _normalize_widget_text("abc") == "abc\n"
    assert _normalize_widget_text("abc\n") == "abc\n"
    assert _normalize_widget_text("") == "\n"
    
    
def test_should_replace_rendered_text_detects_effective_change_only():
    from ui.app import _should_replace_rendered_text

    assert _should_replace_rendered_text(None, "abc") is True
    assert _should_replace_rendered_text("abc\n", "abc") is False
    assert _should_replace_rendered_text("abc\n", "abcd") is True


def test_build_desktop_tab_specs_exposes_canonical_tabs():
    from contracts.snapshots import CoreSnapshot
    from ui.app import (
        build_desktop_control_strip_items,
        build_desktop_panel_registry,
        build_desktop_tab_sections,
        build_desktop_tab_specs,
        build_market_terminal_strip_items,
    )

    snap = CoreSnapshot(
        ts_utc="2026-03-11T12:00:00+00:00",
        status={
            "now_utc": "2026-03-11T12:00:00+00:00",
            "clock_source": "test",
            "state_artifact_status": "OK",
            "safe_mode_status": "NORMAL",
            "snapshot_age_sec": 1,
            "snapshot_freshness": "FRESH",
            "market_chart_surface": {
                "status": "READY",
                "symbol": "BTCUSDT",
                "timeframe": "1m",
                "trend": "UP",
                "points": [
                    {
                        "ts_utc": "2026-03-11T11:59:00+00:00",
                        "timeframe": "1m",
                        "open": 100.0,
                        "high": 101.0,
                        "low": 99.0,
                        "close": 100.5,
                        "price": 100.5,
                    }
                ],
            },
            "monitoring_state": {"status": "READY"},
            "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
            "policy_reason_registry": {
                "version": 1,
                "codes": {"POLICY_DENY_BY_DEFAULT": "Known action without explicit allow (deny-by-default)."},
            },
            "policy_trace_tail": [],
            "notifications": [
                {"code": "SNAPSHOT_FRESH", "severity": "INFO", "message": "Snapshot is fresh.", "details": {}},
            ],
            "journal_tail": [],
            "real_operator_gate": {
                "version": 1,
                "schema_version": 1,
                "ready": True,
                "summary": "READY",
                "actions": [],
                "armed": True,
                "safe_mode": False,
                "panic_stop": False,
                "real_mode": "skeleton",
                "intent_id": None,
                "confirm": {"status": "EMPTY", "source": None, "details": {}},
                "blockers": [],
            },
            "real_positions_surface": {
                "status": "READY",
                "open_positions_count": 1,
                "positions": [
                    {
                        "symbol": "BTCUSDT",
                        "net_qty": 0.10,
                        "buy_qty": 0.10,
                        "sell_qty": 0.0,
                        "last_trade_ts_utc": "2026-03-11T12:00:00+00:00",
                        "last_reason_code": "REAL_SKELETON_ACCEPTED",
                    }
                ],
                "warnings": [],
                "summary": "status=READY open_positions=1 trades=1 warnings=0",
                "primary_reason_code": "OK",
                "recommended_operator_action": "REAL execution activity is available for operator review.",
            },
            "real_portfolio": {
                "status": "OK",
                "fee_asset": "BNB",
                "source": "binance_spot",
                "reason": None,
                "error": None,
                "balances": [
                    {"asset": "USDT", "free": "1234", "locked": "0", "usd_value": 1234.0},
                    {"asset": "BNB", "free": "1.2", "locked": "0", "usd_value": 360.0},
                    {"asset": "BTC", "free": "0.01", "locked": "0", "usd_value": 500.0},
                ],
            },
            "real_trades_surface": {
                "status": "READY",
                "trades_count": 1,
                "recent_trades": [
                    {
                        "ts_utc": "2026-03-11T12:00:00+00:00",
                        "intent_id": "intent_real_1",
                        "command_id": "cmd_real_1",
                        "symbol": "BTCUSDT",
                        "action": "OPEN",
                        "side": "BUY",
                        "quantity": 0.10,
                        "quote_qty": None,
                        "initiator": "human",
                        "mode": "skeleton",
                        "status": "ACCEPTED",
                        "reason_code": "REAL_SKELETON_ACCEPTED",
                    }
                ],
                "warnings": [],
                "summary": "status=READY trades=1 warnings=0",
                "primary_reason_code": "OK",
                "recommended_operator_action": "REAL execution activity is available for operator review.",
            },
        },
    )

    tabs = build_desktop_tab_specs(snap)
    assert [t.name for t in tabs] == [
        "Market",
        "Trades",
        "Strategies",
        "Deposit & Risk",
        "Journal",
        "Settings",
    ]

    bodies = "\n".join(t.body for t in tabs)
    assert "=== MontrixBot :: Market (desktop shell, read-only) ===" in bodies
    assert "=== MontrixBot :: Operator Control Surface (read-only) ===" in bodies
    assert "=== MontrixBot :: Market Chart (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Positions (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Trades (read-only) ===" in bodies
    assert "=== MontrixBot :: SIM Portfolio (read-only) ===" in bodies
    assert "=== MontrixBot :: Trades (desktop shell, read-only) ===" in bodies
    assert "=== MontrixBot :: SIM Positions (read-only) ===" in bodies
    assert "=== MontrixBot :: SIM Trades (read-only) ===" in bodies
    assert "=== MontrixBot :: Strategies (desktop shell, read-only) ===" in bodies
    assert "=== MontrixBot :: Operator Explain Summary (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Operator Mode (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Operator Summary (read-only) ===" in bodies
    assert "=== MontrixBot :: Strategy Intelligence (read-only) ===" in bodies
    assert "=== MontrixBot :: Strategy Signaling (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Final Acceptance (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Triple (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Instances (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Orphan Positions (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Manual Assets (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Ambiguous Ownership (read-only) ===" in bodies
    assert "=== MontrixBot :: Portfolio Ownership Summary (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Ownership (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Protection (read-only) ===" in bodies
    assert "=== MontrixBot :: REAL Strategy Recovery (read-only) ===" in bodies
    assert "=== MontrixBot :: Deposit & Risk (desktop shell, read-only) ===" in bodies
    assert "=== MontrixBot :: Health ===" in bodies
    assert "=== MontrixBot :: Journal (desktop shell, read-only) ===" in bodies
    assert "=== MontrixBot :: Settings (desktop shell, read-only) ===" in bodies
    assert "theme: Futuristic Mission Control Dashboard (Dark Neon)" in bodies
    assert "data_source: snapshot.status surfaces only" in bodies

    sections = build_desktop_tab_sections(snap)
    assert "Deposit & Risk" in sections
    deposit_titles = [title for title, _ in sections["Deposit & Risk"]]
    assert "Portfolio Ownership Summary" in deposit_titles
    assert "Market" in sections
    market_titles = [title for title, _ in sections["Market"]]
    assert "Operator Control Surface" in market_titles
    assert market_titles[:4] == [
        "Operator Control Surface",
        "Market Chart",
        "Attention Strip",
        "REAL Positions",
    ]

    assert "Strategies" in sections
    strategies_titles = [title for title, _ in sections["Strategies"]]
    assert strategies_titles[:15] == [
        "Operator Attention",
        "Operator Explain Summary",
        "REAL Strategy Operator Mode",
        "REAL Strategy Operator Summary",
        "Strategy Intelligence",
        "Strategy Signaling",
        "REAL Final Acceptance",
        "REAL Strategy Triple",
        "REAL Strategy Instances",
        "REAL Strategy Ownership",
        "REAL Strategy Protection",
        "REAL Strategy Recovery",
        "REAL Orphan Positions",
        "REAL Strategy Manual Assets",
        "REAL Strategy Ambiguous Ownership",
    ]

    panel_registry = build_desktop_panel_registry()
    assert panel_registry["strategy_intelligence"]["tab_name"] == "Strategies"
    assert panel_registry["strategy_intelligence"]["panel_title"] == "Strategy Intelligence"
    assert panel_registry["strategy_signaling"]["tab_name"] == "Strategies"
    assert panel_registry["strategy_signaling"]["panel_title"] == "Strategy Signaling"
    assert panel_registry["real_final_acceptance"]["tab_name"] == "Strategies"
    assert panel_registry["real_final_acceptance"]["panel_title"] == "REAL Final Acceptance"
    strip = build_desktop_control_strip_items(snap)
    assert strip[0] == ("SIM START", "display-only")
    assert strip[1] == ("SIM STOP", "display-only")
    assert strip[2] == ("REAL START", "display-only")
    assert strip[3] == ("REAL STOP", "display-only")
    assert ("SYMBOL", "BTCUSDT") not in strip
    assert ("TF", "1m") in strip
    assert ("SAFE", "NORMAL") in strip
    assert ("ARMED", "ON") in strip
    assert ("REAL", "skeleton") in strip
    assert ("SNAPSHOT", "FRESH") in strip
    assert ("BALANCE", "$2094.00 | USDT 1234 | BTC 0.01 ($500.00) | BNB 1.2 ($360.00)") in strip

    market_strip = build_market_terminal_strip_items(snap)
    assert ("MARKET", "BTCUSDT") in market_strip
    assert ("TF", "1m") in market_strip
    assert ("CHART", "READY") in market_strip
    assert ("TREND", "UP") in market_strip
    assert ("MODE", "OHLC") in market_strip
    assert ("ARMED", "ON") in market_strip
    assert ("SYMBOL", "BTCUSDT") in market_strip


def test_desktop_toolbar_visual_palettes_are_state_aware():
    from ui.app import _toolbar_badge_palette, _toolbar_button_palette

    assert _toolbar_button_palette("SIM START") == ("#0b3b2e", "#86efac")
    assert _toolbar_button_palette("REAL STOP") == ("#4c1d1d", "#fca5a5")

    assert _toolbar_badge_palette("SAFE", "NORMAL") == ("#0b3b2e", "#86efac")
    assert _toolbar_badge_palette("ARMED", "ON") == ("#4c1d1d", "#fca5a5")
    assert _toolbar_badge_palette("BLOCKERS", "-") == ("#0b3b2e", "#86efac")
    
    
def test_build_primary_desktop_entrypoint_prefers_canonical_primary_navigation_hint():
    from contracts.snapshots import CoreSnapshot
    from ui.app import build_primary_desktop_entrypoint

    snap = CoreSnapshot(
        ts_utc="2026-03-14T10:00:00+00:00",
        status={
            "operator_attention_surface": {
                "primary_navigation_hint": {
                    "target": "OPERATOR_HINTS",
                    "panel_key": "operator_hints",
                    "tab_key": "trades",
                    "tab_name": "Trades",
                    "panel_title": "Operator Hints",
                }
            }
        },
    )

    entry = build_primary_desktop_entrypoint(snap)
    assert entry["tab_key"] == "trades"
    assert entry["tab_name"] == "Trades"
    assert entry["panel_key"] == "operator_hints"
    assert entry["panel_title"] == "Operator Hints"
    assert entry["source"] == "primary_navigation_hint"


def test_build_primary_desktop_entrypoint_falls_back_to_market_on_incompatible_hint():
    from contracts.snapshots import CoreSnapshot
    from ui.app import build_primary_desktop_entrypoint

    snap = CoreSnapshot(
        ts_utc="2026-03-14T10:05:00+00:00",
        status={
            "operator_attention_surface": {
                "primary_navigation_hint": {
                    "target": "UNKNOWN",
                    "panel_key": "mystery",
                    "tab_key": "mystery",
                    "tab_name": "Mystery",
                    "panel_title": "Mystery Panel",
                }
            }
        },
    )

    entry = build_primary_desktop_entrypoint(snap)
    assert entry["tab_key"] == "market"
    assert entry["tab_name"] == "Market"
    assert entry["panel_key"] == "operator_status_overview"
    assert entry["source"] == "default_market"


def test_format_desktop_window_header_includes_primary_entrypoint():
    from contracts.snapshots import CoreSnapshot
    from ui.app import format_desktop_window_header

    snap = CoreSnapshot(
        ts_utc="2026-03-14T10:10:00+00:00",
        status={
            "operator_attention_surface": {
                "focus_zone": "SYSTEM",
                "priority": "HIGH",
                "primary_reason_code": "CONFIRM_MISSING",
                "primary_navigation_hint": {
                    "target": "OPERATOR_HINTS",
                    "panel_key": "operator_hints",
                    "tab_key": "trades",
                    "tab_name": "Trades",
                    "panel_title": "Operator Hints",
                },
            }
        },
    )

    header = format_desktop_window_header(
        snap,
        runtime_root="runtime",
        refresh_ms=1500,
    )
    assert "runtime_root=runtime" in header
    assert "refresh_ms=1500" in header
    assert "snapshot.ts_utc=2026-03-14T10:10:00+00:00" in header
    assert "theme=Futuristic Mission Control Dashboard (Dark Neon)" in header
    assert "primary_entry=Trades -> Operator Hints" in header
    assert "source=primary_navigation_hint" in header
    assert "shell_focus=HIGH/SYSTEM/CONFIRM_MISSING" in header


def test_desktop_window_geometry_fits_available_screen_work_area():
    from ui.app import _compute_desktop_window_geometry

    geometry = _compute_desktop_window_geometry(screen_width=1536, screen_height=864)
    assert geometry == "1456x724+40+70"


def test_wrap_strip_items_splits_dense_toolbar_for_scaled_screen_widths():
    from ui.app import _wrap_strip_items

    items = [
        ("SIM START", "display-only"),
        ("SIM STOP", "display-only"),
        ("REAL START", "display-only"),
        ("REAL STOP", "display-only"),
        ("SYMBOL", "n/a"),
        ("TF", "n/a"),
        ("SAFE", "DEGRADED"),
        ("ARMED", "ON"),
        ("REAL", "binance_spot"),
        ("BALANCE", "$24.71 | USDT 24.51 | BNB 0.00004996 ($0.20)"),
        ("MONITOR", "DEGRADED"),
        ("SNAPSHOT", "FRESH"),
        ("BLOCKERS", "-"),
    ]

    wrapped = _wrap_strip_items(items, available_width=1456)
    assert len(wrapped) >= 2
    assert wrapped[0][0] == ("SIM START", "display-only")
    assert wrapped[-1][-1] == ("BLOCKERS", "-")
    assert sum(len(row) for row in wrapped) == len(items)
    

def test_build_real_balance_badge_value_uses_total_btc_bnb_and_other_assets_aggregation():
    from ui.app import _build_real_balance_badge_value

    status = {
        "real_portfolio": {
            "status": "OK",
            "balances": [
                {"asset": "USDT", "free": "24.61", "locked": "0", "usd_value": 24.61},
                {"asset": "BNB", "free": "0.00003", "locked": "0", "usd_value": 0.20},
                {"asset": "BTC", "free": "0.00014", "locked": "0", "usd_value": 8.50},
                {"asset": "ETH", "free": "0.001", "locked": "0", "usd_value": 1.00},
                {"asset": "SOL", "free": "0.01", "locked": "0", "usd_value": 0.20},
            ],
        }
    }

    assert _build_real_balance_badge_value(status) == (
        "$34.51 | USDT 24.61 | BTC 0.00014 ($8.50) | BNB 0.00003 ($0.20) | +2 ASSETS ($1.20)"
    )


def test_build_real_balance_badge_value_hides_zero_btc_and_keeps_usdt_bnb():
    from ui.app import _build_real_balance_badge_value

    status = {
        "real_portfolio": {
            "status": "OK",
            "balances": [
                {"asset": "USDT", "free": "24.61", "locked": "0", "usd_value": 24.61},
                {"asset": "BNB", "free": "0.00003", "locked": "0", "usd_value": 0.20},
                {"asset": "BTC", "free": "0", "locked": "0", "usd_value": 0.0},
            ],
        }
    }

    assert _build_real_balance_badge_value(status) == "$24.81 | USDT 24.61 | BNB 0.00003 ($0.20)"


def test_build_real_balance_badge_value_prefers_snapshot_display_total_when_present():
    from ui.app import _build_real_balance_badge_value

    status = {
        "real_portfolio": {
            "status": "OK",
            "portfolio_total_usd_display": 24.63,
            "balances": [
                {"asset": "USDT", "free": "24.61", "locked": "0", "usd_value": 24.614},
                {"asset": "BNB", "free": "0.00003", "locked": "0", "usd_value": 0.016},
            ],
        }
    }

    assert _build_real_balance_badge_value(status) == "$24.63 | USDT 24.61 | BNB 0.00003 ($0.02)"
    
    
def test_build_desktop_panel_registry_exposes_canonical_primary_entry_points():
    from ui.app import build_desktop_panel_registry

    registry = build_desktop_panel_registry()

    assert registry["operator_status_overview"]["tab_key"] == "market"
    assert registry["operator_status_overview"]["tab_name"] == "Market"
    assert registry["operator_hints"]["tab_key"] == "trades"
    assert registry["operator_hints"]["tab_name"] == "Trades"
    assert registry["explain"]["tab_key"] == "strategies"
    assert registry["explain"]["tab_name"] == "Strategies"
    assert registry["sim_portfolio"]["tab_key"] == "deposit_risk"
    assert registry["sim_portfolio"]["tab_name"] == "Deposit & Risk"
    assert registry["journal"]["tab_key"] == "journal"
    assert registry["journal"]["tab_name"] == "Journal"