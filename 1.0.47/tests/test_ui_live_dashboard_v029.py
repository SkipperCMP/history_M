import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveDashboardV029(unittest.TestCase):
    def test_dashboard_includes_system_summary_health_notifications_operator_hints_journal_and_explain(self):
        status = {
            "now_utc": "2026-01-01T00:00:00+00:00",
            "clock_source": "test",
            "events_count": 0,
            "state_artifact_status": "OK",
            "market_chart_surface": {
                "version": 1,
                "status": "READY",
                "symbol": "BTCUSDT",
                "timeframe": "1m",
                "latest_price": 42000.5,
                "latest_close": 42000.5,
                "trend": "UP",
                "points_count": 2,
                "points": [
                    {"ts_utc": "2026-01-01T00:00:00+00:00", "timeframe": "1m", "price": 41950.0, "close": 41950.0},
                    {"ts_utc": "2026-01-01T00:01:00+00:00", "timeframe": "1m", "price": 42000.5, "close": 42000.5},
                ],
                "summary": "status=READY symbol=BTCUSDT tf=1m points=2 trend=UP latest_close=42000.5",
                "primary_reason_code": "OK",
                "recommended_operator_action": "Market chart surface is ready for operator review.",
                "sources_checked": ["events.jsonl", "SIM_OBSERVATION"],
            },
            "sim_positions_surface": {
                "version": 1,
                "status": "READY",
                "open_positions_count": 1,
                "gross_exposure": 42000.5,
                "positions": [
                    {
                        "position_id": "pos_1",
                        "symbol": "BTCUSDT",
                        "state": "OPEN",
                        "qty": 1.0,
                        "avg_price": 42000.5,
                        "gross_exposure": 42000.5,
                        "ts_position_utc": "2026-01-01T00:01:00+00:00",
                    }
                ],
                "summary": "status=READY open_positions=1 closed_trades=1 executions=2 realized_closed_pnl=500.0 gross_exposure=42000.5",
                "primary_reason_code": "OK",
                "recommended_operator_action": "SIM paper-trading telemetry is ready for operator review.",
                "sources_checked": ["events.jsonl", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "sim_trades_surface": {
                "version": 1,
                "status": "READY",
                "trades_count": 1,
                "recent_trades": [
                    {
                        "session_index": 0,
                        "symbol": "BTCUSDT",
                        "ts_start_utc": "2026-01-01T00:00:00+00:00",
                        "ts_end_utc": "2026-01-01T00:00:30+00:00",
                        "realized_pnl": 500.0,
                        "closed_by": "TP",
                        "total_events": 6,
                    }
                ],
                "realized_pnl_closed_total": 500.0,
                "summary": "status=READY open_positions=1 closed_trades=1 executions=2 realized_closed_pnl=500.0 gross_exposure=42000.5",
                "primary_reason_code": "OK",
                "recommended_operator_action": "SIM paper-trading telemetry is ready for operator review.",
                "sources_checked": ["events.jsonl", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "sim_portfolio_surface": {
                "version": 1,
                "status": "READY",
                "activity_state": "OPEN_POSITIONS",
                "operator_headline": "SIM trading active — 1 open position(s), realized closed pnl=500.0.",
                "operator_summary": "Open simulated positions detected across 1 symbol(s); gross_exposure=42000.5.",
                "open_positions_count": 1,
                "closed_trades_count": 1,
                "executions_count": 2,
                "gross_exposure": 42000.5,
                "realized_pnl_closed_total": 500.0,
                "symbols_seen": ["BTCUSDT"],
                "warnings": [],
                "summary": "status=READY open_positions=1 closed_trades=1 executions=2 realized_closed_pnl=500.0 gross_exposure=42000.5",
                "primary_reason_code": "OK",
                "recommended_operator_action": "SIM paper-trading telemetry is ready for operator review.",
                "sources_checked": ["events.jsonl", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "activity_feed_surface": {
                "version": 1,
                "status": "READY",
                "items_count": 3,
                "items": [
                    {
                        "ts_utc": "2026-01-01T00:00:00+00:00",
                        "event_type": "SYSTEM_BOOT",
                        "reason_code": "SYSTEM_BOOT_START",
                        "source": "SYSTEM",
                        "summary": "SYSTEM boot started (SYSTEM_BOOT_START).",
                    },
                    {
                        "ts_utc": "2026-01-01T00:00:10+00:00",
                        "event_type": "SIM_OBSERVATION",
                        "reason_code": "SIM_OBSERVATION_RECEIVED",
                        "source": "SIM",
                        "summary": "Market observation BTCUSDT price=42000.5 tf=1m.",
                    },
                    {
                        "ts_utc": "2026-01-01T00:00:30+00:00",
                        "event_type": "SIM_EXECUTION",
                        "reason_code": "SIM_EXECUTION_FILLED",
                        "source": "SIM",
                        "summary": "SIM execution BTCUSDT side=SELL qty=1.0 price=42500.5.",
                    },
                ],
                "summary": "status=READY items=3 latest_event=SIM_EXECUTION",
                "primary_reason_code": "OK",
                "recommended_operator_action": "Recent activity feed is ready for operator review.",
                "sources_checked": ["events.jsonl", "SYSTEM_BOOT", "SIM_OBSERVATION", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "signals_explain_surface": {
                "version": 1,
                "status": "READY",
                "market_status": "READY",
                "market_trend": "UP",
                "latest_price": 42000.5,
                "sim_activity": "OPEN_POSITIONS",
                "recent_activity_events": 3,
                "narrative_summary": "Market trend appears upward according to latest observations. SIM trading currently has open positions active. 3 recent operator-relevant event(s) are available in Recent Activity.",
                "primary_reason_code": "OK",
                "recommended_operator_action": "Use Signals / Explain together with Market, SIM and Recent Activity panels for operator review.",
                "sources_checked": ["market_chart_surface", "sim_portfolio_surface", "activity_feed_surface"],
            },
            "safe_mode_status": "DEGRADED",
            "snapshot_age_sec": 42,
            "snapshot_freshness": "STALE",
            "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
            "policy_reason_registry": {
                "version": 1,
                "codes": {
                    "POLICY_DENY_BY_DEFAULT": "Known action without explicit allow (deny-by-default).",
                    "SYSTEM_BOOT_START": "System boot sequence started.",
                },
            },
            "policy_trace_tail": [
                {"action": "REAL_EXECUTE", "initiator": "system", "decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"}
            ],
            "notifications": [
                {"code": "SNAPSHOT_STALE", "severity": "WARN", "message": "Snapshot is stale.", "details": {}},
            ],
            "journal_tail": [
                {
                    "ts_utc": "2026-01-01T00:00:01+00:00",
                    "event_type": "SYSTEM_BOOT",
                    "reason_code": "SYSTEM_BOOT_START",
                    "source": "SYSTEM",
                    "severity": "INFO",
                    "summary": "SYSTEM_BOOT started (SYSTEM_BOOT_START).",
                    "details": {},
                },
            ],
            "real_operator_gate": {
                "version": 1,
                "schema_version": 1,
                "ready": False,
                "summary": "SAFE_MODE_ON → set MB_REAL_SAFE_MODE=0; NOT_ARMED → set MB_REAL_ARMED=1",
                "actions": [
                    {"code": "SET_ENV", "key": "MB_REAL_SAFE_MODE", "value": "0"},
                    {"code": "SET_ENV", "key": "MB_REAL_ARMED", "value": "1"},
                ],
                "armed": False,
                "safe_mode": True,
                "panic_stop": False,
                "real_mode": "",
                "intent_id": None,
                "confirm": {"status": "EMPTY", "source": None, "details": {}},
                "blockers": [
                    {"code": "SAFE_MODE_ON", "severity": "BLOCK", "details": {}},
                    {"code": "NOT_ARMED", "severity": "BLOCK", "details": {}},
                ],
            },
        }
        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))

        self.assertIn("=== MontrixBot :: Live UI (read-only) ===", out)

        self.assertIn("### Market Chart", out)
        self.assertIn("=== MontrixBot :: Market Chart (read-only) ===", out)
        self.assertIn("points_tail", out)
        self.assertIn("operator_state:              STALE_MARKET", out)
        self.assertIn("Snapshot is stale — treat market chart as lagging diagnostics until freshness recovers.", out)

        self.assertIn("### SIM Portfolio", out)
        self.assertIn("=== MontrixBot :: SIM Portfolio (read-only) ===", out)
        self.assertIn("activity_state:              OPEN_POSITIONS", out)
        self.assertIn("headline:                    SIM trading active — 1 open position(s), realized closed pnl=500.0.", out)
        self.assertIn("operator_state:              OPEN_POSITIONS_SIM_PORTFOLIO", out)
        self.assertIn("realized_pnl_closed_total:   500.0", out)

        self.assertIn("### SIM Positions", out)
        self.assertIn("=== MontrixBot :: SIM Positions (read-only) ===", out)
        self.assertIn("operator_state:              ACTIVE_SIM_POSITIONS", out)
        self.assertIn("positions:", out)

        self.assertIn("### SIM Trades", out)
        self.assertIn("=== MontrixBot :: SIM Trades (read-only) ===", out)
        self.assertIn("operator_state:              ACTIVE_SIM_TRADES", out)
        self.assertIn("closed_by=TP", out)

        self.assertIn("### Recent Activity", out)
        self.assertIn("=== MontrixBot :: Recent Activity (read-only) ===", out)
        self.assertIn("items_count:                 3", out)
        self.assertIn("event=SIM_EXECUTION", out)
        self.assertIn("summary=SIM execution BTCUSDT side=SELL qty=1.0 price=42500.5.", out)

        self.assertIn("### Signals / Explain", out)
        self.assertIn("=== MontrixBot :: Signals / Explain (read-only) ===", out)
        self.assertIn("market_trend:                UP", out)
        self.assertIn("sim_activity:                OPEN_POSITIONS", out)
        self.assertIn("recent_activity_events:      3", out)

        self.assertIn("### System Status Summary", out)
        self.assertIn("=== MontrixBot :: System Status Summary (read-only) ===", out)
        self.assertIn("safe_mode:         DEGRADED", out)
        self.assertIn("snapshot_age_sec:  42", out)
        self.assertIn("snapshot_fresh:    STALE", out)
        self.assertIn("operator_ready:    False", out)
        self.assertIn("real_armed:        False", out)
        self.assertIn("panic_stop:        False", out)
        self.assertIn("active_blockers:   SAFE_MODE_ON, NOT_ARMED", out)

        self.assertIn("### Monitoring State", out)
        self.assertIn("=== MontrixBot :: Monitoring State (read-only) ===", out)

        self.assertIn("### Health", out)
        self.assertIn("=== MontrixBot :: Health ===", out)

        self.assertIn("### Notifications", out)
        self.assertIn("=== MontrixBot :: Notifications (read-only) ===", out)
        self.assertIn("SNAPSHOT_STALE", out)

        self.assertIn("### Operator Hints", out)
        self.assertIn("=== MontrixBot :: Operator Hints (read-only) ===", out)
        self.assertIn("summary:", out)
        self.assertIn("SAFE_MODE_ON", out)
        self.assertIn("NOT_ARMED", out)
        self.assertIn("SET_ENV MB_REAL_SAFE_MODE=0", out)
        self.assertIn("SET_ENV MB_REAL_ARMED=1", out)

        self.assertIn("### Journal", out)
        self.assertIn("=== MontrixBot :: Journal (read-only) ===", out)
        self.assertIn("SYSTEM_BOOT started", out)
        self.assertIn("reason=SYSTEM_BOOT_START", out)
        self.assertIn("explain: System boot sequence started.", out)

        self.assertIn("### Explain", out)
        self.assertIn("=== MontrixBot :: Explain (read-only) ===", out)
        self.assertIn("POLICY_DENY_BY_DEFAULT", out)
        self.assertIn("deny-by-default", out)

    def test_notifications_min_severity_filter_hides_info(self):
        status = {
            "now_utc": "2026-01-01T00:00:00+00:00",
            "clock_source": "test",
            "state_artifact_status": "OK",
            "notifications": [
                {"code": "A", "severity": "INFO", "message": "a", "details": {}},
                {"code": "B", "severity": "WARN", "message": "b", "details": {}},
                {"code": "C", "severity": "BLOCK", "message": "c", "details": {}},
            ],
        }
        out = render_live_dashboard(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            notifications_min_severity="WARN",
            notifications_max_items=10,
        )
        self.assertNotIn("A:", out)
        self.assertIn("B:", out)
        self.assertIn("C:", out)

    def test_operator_hints_panel_renders_empty_state_without_actions(self):
        status = {
            "state_artifact_status": "OK",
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
        }
        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))
        self.assertIn("### Operator Hints", out)
        self.assertIn("ready: True", out)
        self.assertIn("summary: READY", out)
        self.assertIn("blockers: -", out)
        self.assertIn("actions: (none)", out)

    def test_journal_panel_renders_empty_state(self):
        status = {
            "state_artifact_status": "OK",
            "journal_tail": [],
        }
        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))
        self.assertIn("### Journal", out)
        self.assertIn("entries: 0 (tail)", out)
        self.assertIn("(no journal entries)", out)

    def test_system_status_summary_renders_without_blockers(self):
        status = {
            "state_artifact_status": "OK",
            "safe_mode_status": "NORMAL",
            "snapshot_age_sec": 1,
            "snapshot_freshness": "FRESH",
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
        }
        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))
        self.assertIn("### System Status Summary", out)
        self.assertIn("safe_mode:         NORMAL", out)
        self.assertIn("snapshot_age_sec:  1", out)
        self.assertIn("snapshot_fresh:    FRESH", out)
        self.assertIn("operator_ready:    True", out)
        self.assertIn("real_armed:        True", out)
        self.assertIn("panic_stop:        False", out)
        self.assertIn("active_blockers:   -", out)
        

    def test_journal_panel_filters_by_min_severity_and_event_type(self):
        status = {
            "state_artifact_status": "OK",
            "journal_tail": [
                {
                    "ts_utc": "2026-01-01T00:00:01+00:00",
                    "event_type": "SYSTEM_BOOT",
                    "reason_code": "SYSTEM_BOOT_START",
                    "source": "SYSTEM",
                    "severity": "INFO",
                    "summary": "SYSTEM_BOOT started.",
                    "details": {},
                },
                {
                    "ts_utc": "2026-01-01T00:00:02+00:00",
                    "event_type": "REAL_EXECUTION_DECIDED",
                    "reason_code": "POLICY_DENY_BY_DEFAULT",
                    "source": "REAL",
                    "severity": "BLOCK",
                    "summary": "REAL execution denied.",
                    "details": {},
                },
                {
                    "ts_utc": "2026-01-01T00:00:03+00:00",
                    "event_type": "CONSISTENCY_CHECK",
                    "reason_code": "VIOLATIONS_PRESENT",
                    "source": "SYSTEM",
                    "severity": "WARN",
                    "summary": "Consistency check has violations.",
                    "details": {},
                },
            ],
        }
        out = render_live_dashboard(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            journal_min_severity="WARN",
            journal_event_type_filter="REAL_EXECUTION_DECIDED,CONSISTENCY_CHECK",
            journal_max_items=10,
        )
        self.assertIn("filter: min_severity=WARN event_types=CONSISTENCY_CHECK,REAL_EXECUTION_DECIDED", out)
        self.assertNotIn("SYSTEM_BOOT started", out)
        self.assertIn("REAL execution denied", out)
        self.assertIn("Consistency check has violations", out)

    def test_journal_panel_respects_max_items_after_filtering(self):
        status = {
            "state_artifact_status": "OK",
            "journal_tail": [
                {
                    "ts_utc": "2026-01-01T00:00:01+00:00",
                    "event_type": "REAL_INTENT_CREATED",
                    "reason_code": "OK",
                    "source": "REAL",
                    "severity": "INFO",
                    "summary": "REAL intent created.",
                    "details": {},
                },
                {
                    "ts_utc": "2026-01-01T00:00:02+00:00",
                    "event_type": "REAL_INTENT_CONFIRMED",
                    "reason_code": "OK",
                    "source": "REAL",
                    "severity": "INFO",
                    "summary": "REAL intent confirmed.",
                    "details": {},
                },
                {
                    "ts_utc": "2026-01-01T00:00:03+00:00",
                    "event_type": "REAL_EXECUTION_REQUESTED",
                    "reason_code": "OK",
                    "source": "REAL",
                    "severity": "INFO",
                    "summary": "REAL execution requested.",
                    "details": {},
                },
            ],
        }
        out = render_live_dashboard(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            journal_event_type_filter="REAL_INTENT_CREATED,REAL_INTENT_CONFIRMED,REAL_EXECUTION_REQUESTED",
            journal_max_items=2,
        )
        self.assertIn("entries: 2 (tail)", out)
        self.assertNotIn("REAL intent created.", out)
        self.assertIn("REAL intent confirmed.", out)
        self.assertIn("REAL execution requested.", out)
        

    def test_journal_panel_enriches_reason_code_with_policy_reason_registry(self):
        status = {
            "state_artifact_status": "OK",
            "policy_reason_registry": {
                "version": 1,
                "codes": {
                    "POLICY_DENY_BY_DEFAULT": "Known action without explicit allow (deny-by-default).",
                },
            },
            "journal_tail": [
                {
                    "ts_utc": "2026-01-01T00:00:03+00:00",
                    "event_type": "REAL_EXECUTION_DECIDED",
                    "reason_code": "POLICY_DENY_BY_DEFAULT",
                    "source": "REAL",
                    "severity": "BLOCK",
                    "summary": "REAL execution denied.",
                    "details": {},
                },
            ],
        }
        out = render_live_dashboard(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            journal_max_items=10,
        )
        self.assertIn("reason=POLICY_DENY_BY_DEFAULT", out)
        self.assertIn("explain: Known action without explicit allow (deny-by-default).", out)

    def test_journal_panel_keeps_reason_code_without_registry_match(self):
        status = {
            "state_artifact_status": "OK",
            "policy_reason_registry": {
                "version": 1,
                "codes": {
                    "SOME_OTHER_CODE": "Other description.",
                },
            },
            "journal_tail": [
                {
                    "ts_utc": "2026-01-01T00:00:03+00:00",
                    "event_type": "CONSISTENCY_CHECK",
                    "reason_code": "VIOLATIONS_PRESENT",
                    "source": "SYSTEM",
                    "severity": "WARN",
                    "summary": "Consistency check has violations.",
                    "details": {},
                },
            ],
        }
        out = render_live_dashboard(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            journal_max_items=10,
        )
        self.assertIn("reason=VIOLATIONS_PRESENT", out)
        self.assertNotIn("-> explain:", out)
        

    def test_journal_panel_filters_by_search_query(self):
        status = {
            "state_artifact_status": "OK",
            "journal_export": {
                "version": 1,
                "format": "text/plain",
                "generated_from": "journal_tail",
                "entries": 2,
                "body": "export body",
            },
            "journal_tail": [
                {
                    "ts_utc": "2026-01-01T00:00:01+00:00",
                    "event_type": "REAL_INTENT_CREATED",
                    "reason_code": "OK",
                    "source": "REAL",
                    "severity": "INFO",
                    "summary": "REAL intent created.",
                    "details": {"symbol": "BTCUSDT"},
                },
                {
                    "ts_utc": "2026-01-01T00:00:02+00:00",
                    "event_type": "CONSISTENCY_CHECK",
                    "reason_code": "VIOLATIONS_PRESENT",
                    "source": "SYSTEM",
                    "severity": "WARN",
                    "summary": "Consistency check has violations.",
                    "details": {"issues_count": 2},
                },
            ],
        }
        out = render_live_dashboard(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            journal_search_query="btcusdt",
            journal_max_items=10,
        )
        self.assertIn("filter: min_severity=INFO search=btcusdt", out)
        self.assertIn("REAL intent created.", out)
        self.assertNotIn("Consistency check has violations.", out)

    def test_journal_panel_shows_export_surface_metadata(self):
        status = {
            "state_artifact_status": "OK",
            "journal_export": {
                "version": 1,
                "format": "text/plain",
                "generated_from": "journal_tail",
                "entries": 1,
                "body": "2026-01-01T00:00:03+00:00 [WARN] CONSISTENCY_CHECK: Consistency check has violations.",
            },
            "journal_tail": [
                {
                    "ts_utc": "2026-01-01T00:00:03+00:00",
                    "event_type": "CONSISTENCY_CHECK",
                    "reason_code": "VIOLATIONS_PRESENT",
                    "source": "SYSTEM",
                    "severity": "WARN",
                    "summary": "Consistency check has violations.",
                    "details": {},
                },
            ],
        }
        out = render_live_dashboard(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            journal_max_items=10,
        )
        self.assertIn("export: ready format=text/plain entries=1 body=yes", out)


    def test_observability_layer_panel_renders_centralized_digest(self):
        status = {
            "state_artifact_status": "OK",
            "observability_layer": {
                "version": 1,
                "status": "ATTENTION",
                "headline": "Centralized observability layer requires operator attention.",
                "summary": "status=ATTENTION monitoring=ATTENTION cold_start=UNKNOWN notifications=WARN/2 activity=3 incidents=1 focus=NOTIFICATIONS,ACTIVITY,INCIDENTS,MONITORING",
                "primary_reason_code": "SNAPSHOT_STALE",
                "recommended_operator_action": "Refresh runtime snapshot before operator review.",
                "monitoring_status": "ATTENTION",
                "cold_start_status": "UNKNOWN",
                "highest_notification_severity": "WARN",
                "notifications_count": 2,
                "activity_items_count": 3,
                "incident_timeline_items": 1,
                "recent_event_types": ["SYSTEM_BOOT", "SIM_OBSERVATION"],
                "recent_notification_codes": ["SYSTEM_BOOT", "CONSISTENCY_CHECK"],
                "focus_streams": ["NOTIFICATIONS", "ACTIVITY", "INCIDENTS", "MONITORING"],
                "sources": [
                    "monitoring_state",
                    "cold_start_diagnostics",
                    "activity_feed_surface",
                    "incident_timeline",
                    "notification_history",
                    "journal_tail",
                ],
            },
        }
        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))
        self.assertIn("### Observability Layer", out)
        self.assertIn("=== MontrixBot :: Observability Layer (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("primary_reason_code:         SNAPSHOT_STALE", out)
        self.assertIn("monitoring_status:           ATTENTION", out)
        self.assertIn("highest_notification_severity: WARN", out)
        self.assertIn("notifications_count:         2", out)
        self.assertIn("activity_items_count:        3", out)
        self.assertIn("incident_timeline_items:     1", out)
        self.assertIn("recent_event_types:          SYSTEM_BOOT, SIM_OBSERVATION", out)
        self.assertIn("recent_notification_codes:   SYSTEM_BOOT, CONSISTENCY_CHECK", out)
        self.assertIn("focus_streams:               NOTIFICATIONS, ACTIVITY, INCIDENTS, MONITORING", out)

    def test_monitoring_state_panel_renders_snapshot_explain_and_notification_rollup(self):
        status = {
            "state_artifact_status": "OK",
            "monitoring_state": {
                "version": 1,
                "status": "ATTENTION",
                "headline": "Monitoring state needs fresher snapshot data.",
                "summary": "status=ATTENTION snapshot=STALE explain_ready=READY explain_freshness=FRESH notifications=WARN replay=READY focus=SNAPSHOT,NOTIFICATIONS",
                "primary_reason_code": "SNAPSHOT_STALE",
                "recommended_operator_action": "Refresh runtime snapshot before operator review.",
                "snapshot_freshness": "STALE",
                "explain_readiness": "READY",
                "explain_freshness": "FRESH",
                "notifications_highest_severity": "WARN",
                "focus_areas": ["SNAPSHOT", "NOTIFICATIONS"],
                "requires_operator_attention": True,
            },
        }
        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))
        self.assertIn("### Monitoring State", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("primary_reason_code:         SNAPSHOT_STALE", out)
        self.assertIn("snapshot_freshness:          STALE", out)
        self.assertIn("explain_readiness:           READY", out)
        self.assertIn("explain_freshness:           FRESH", out)
        self.assertIn("notifications_highest_severity: WARN", out)
        self.assertIn("focus_areas:                 SNAPSHOT, NOTIFICATIONS", out)

    def test_market_and_sim_panels_render_empty_state_hardening(self):
        status = {
            "state_artifact_status": "OK",
            "snapshot_freshness": "FRESH",
            "market_chart_surface": {
                "version": 1,
                "status": "EMPTY",
                "symbol": None,
                "timeframe": None,
                "latest_price": None,
                "latest_close": None,
                "trend": "UNKNOWN",
                "points_count": 0,
                "points": [],
                "summary": "status=EMPTY symbol=n/a tf=n/a points=0 trend=UNKNOWN latest_close=None",
                "primary_reason_code": "NO_MARKET_OBSERVATION",
                "recommended_operator_action": "Wait for SIM_OBSERVATION events before trusting Market chart diagnostics.",
                "sources_checked": ["events.jsonl", "SIM_OBSERVATION"],
            },
            "sim_positions_surface": {
                "version": 1,
                "status": "EMPTY",
                "open_positions_count": 0,
                "gross_exposure": 0.0,
                "positions": [],
                "summary": "status=EMPTY open_positions=0 closed_trades=0 executions=0 realized_closed_pnl=0.0 gross_exposure=0.0",
                "primary_reason_code": "NO_SIM_PAPER_ACTIVITY",
                "recommended_operator_action": "Run SIM until SIM_ORDER / SIM_EXECUTION / SIM_POSITION events appear.",
                "sources_checked": ["events.jsonl", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "sim_trades_surface": {
                "version": 1,
                "status": "EMPTY",
                "trades_count": 0,
                "recent_trades": [],
                "realized_pnl_closed_total": 0.0,
                "summary": "status=EMPTY open_positions=0 closed_trades=0 executions=0 realized_closed_pnl=0.0 gross_exposure=0.0",
                "primary_reason_code": "NO_SIM_PAPER_ACTIVITY",
                "recommended_operator_action": "Run SIM until SIM_ORDER / SIM_EXECUTION / SIM_POSITION events appear.",
                "sources_checked": ["events.jsonl", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "sim_portfolio_surface": {
                "version": 1,
                "status": "EMPTY",
                "activity_state": "IDLE",
                "operator_headline": "SIM paper-trading idle — no trading activity yet.",
                "operator_summary": "Run SIM until SIM_ORDER / SIM_EXECUTION / SIM_POSITION events appear.",
                "open_positions_count": 0,
                "closed_trades_count": 0,
                "executions_count": 0,
                "gross_exposure": 0.0,
                "realized_pnl_closed_total": 0.0,
                "symbols_seen": [],
                "warnings": [],
                "summary": "status=EMPTY open_positions=0 closed_trades=0 executions=0 realized_closed_pnl=0.0 gross_exposure=0.0",
                "primary_reason_code": "NO_SIM_PAPER_ACTIVITY",
                "recommended_operator_action": "Run SIM until SIM_ORDER / SIM_EXECUTION / SIM_POSITION events appear.",
                "sources_checked": ["events.jsonl", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "activity_feed_surface": {
                "version": 1,
                "status": "EMPTY",
                "items_count": 0,
                "items": [],
                "summary": "status=EMPTY items=0 latest_event=n/a",
                "primary_reason_code": "NO_OPERATOR_ACTIVITY",
                "recommended_operator_action": "Wait for SYSTEM_BOOT / SIM_* events before trusting Recent Activity.",
                "sources_checked": ["events.jsonl", "SYSTEM_BOOT", "SIM_OBSERVATION", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"],
            },
            "signals_explain_surface": {
                "version": 1,
                "status": "READY",
                "market_status": "EMPTY",
                "market_trend": "UNKNOWN",
                "latest_price": None,
                "sim_activity": "IDLE",
                "recent_activity_events": 0,
                "narrative_summary": "Market diagnostics are still empty. SIM trading is currently idle. No recent operator-relevant events are currently available.",
                "primary_reason_code": "OK",
                "recommended_operator_action": "Use Signals / Explain together with Market, SIM and Recent Activity panels for operator review.",
                "sources_checked": ["market_chart_surface", "sim_portfolio_surface", "activity_feed_surface"],
            },
        }
        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))
        self.assertIn("operator_state:              EMPTY_MARKET", out)
        self.assertIn("operator_state:              EMPTY_SIM_POSITIONS", out)
        self.assertIn("operator_state:              EMPTY_SIM_TRADES", out)
        self.assertIn("operator_state:              IDLE_SIM_PORTFOLIO", out)
        self.assertIn("### Recent Activity", out)
        self.assertIn("items:                       (no recent operator activity)", out)
        self.assertIn("### Signals / Explain", out)
        self.assertIn("market_status:               EMPTY", out)
        self.assertIn("sim_activity:                IDLE", out)


    def test_dashboard_includes_operator_attention_panel(self):
        status = {
            "state_artifact_status": "OK",
            "operator_attention_surface": {
                "version": 1,
                "status": "ATTENTION",
                "focus_zone": "SYSTEM",
                "priority": "HIGH",
                "headline": "Primary operator focus: System diagnostics (REPLAY_COMPARE_MISMATCH).",
                "why_now": "Operator attention required: REPLAY_COMPARE_MISMATCH.",
                "primary_reason_code": "REPLAY_COMPARE_MISMATCH",
                "attention_targets": [
                    "OPERATOR_STATUS_OVERVIEW",
                    "MONITORING_STATE",
                    "OPERATOR_EXPLAIN_SUMMARY",
                    "REPLAY_ANALYSIS",
                    "INCIDENT_MODE",
                    "INCIDENT_TIMELINE",
                ],
                "navigation_hints": [
                    {"target": "OPERATOR_STATUS_OVERVIEW", "panel_key": "operator_status_overview", "tab_key": "market", "tab_name": "Market", "panel_title": "Operator Status Overview"},
                    {"target": "MONITORING_STATE", "panel_key": "monitoring_state", "tab_key": "market", "tab_name": "Market", "panel_title": "Monitoring State"},
                    {"target": "OPERATOR_EXPLAIN_SUMMARY", "panel_key": "explain", "tab_key": "strategies", "tab_name": "Strategies", "panel_title": "Explain"},
                    {"target": "REPLAY_ANALYSIS", "panel_key": "incident_replay", "tab_key": "trades", "tab_name": "Trades", "panel_title": "Incident / Replay"},
                    {"target": "INCIDENT_MODE", "panel_key": "incident_replay", "tab_key": "trades", "tab_name": "Trades", "panel_title": "Incident / Replay"},
                    {"target": "INCIDENT_TIMELINE", "panel_key": "incident_replay", "tab_key": "trades", "tab_name": "Trades", "panel_title": "Incident / Replay"},
                ],
                "primary_navigation_hint": {
                    "target": "OPERATOR_STATUS_OVERVIEW",
                    "panel_key": "operator_status_overview",
                    "tab_key": "market",
                    "tab_name": "Market",
                    "panel_title": "Operator Status Overview",
                },
                "sources_checked": [
                    "monitoring_state",
                    "operator_status_overview",
                    "operator_explain_summary",
                    "market_chart_surface",
                    "sim_portfolio_surface",
                    "activity_feed_surface",
                    "signals_explain_surface",
                ],
                "recommended_operator_action": "Inspect compare diffs and incident artifacts before trusting replay parity.",
                "summary": "status=ATTENTION focus_zone=SYSTEM priority=HIGH reason=REPLAY_COMPARE_MISMATCH targets=OPERATOR_STATUS_OVERVIEW,MONITORING_STATE,OPERATOR_EXPLAIN_SUMMARY,REPLAY_ANALYSIS,INCIDENT_MODE,INCIDENT_TIMELINE",
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Operator Attention", out)
        self.assertIn("=== MontrixBot :: Operator Attention (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("focus_zone:                  SYSTEM", out)
        self.assertIn("priority:                    HIGH", out)
        self.assertIn("headline:                    Primary operator focus: System diagnostics (REPLAY_COMPARE_MISMATCH).", out)
        self.assertIn("why_now:                     Operator attention required: REPLAY_COMPARE_MISMATCH.", out)
        self.assertIn("primary_reason_code:         REPLAY_COMPARE_MISMATCH", out)
        self.assertIn("attention_targets:           OPERATOR_STATUS_OVERVIEW, MONITORING_STATE, OPERATOR_EXPLAIN_SUMMARY, REPLAY_ANALYSIS, INCIDENT_MODE, INCIDENT_TIMELINE", out)
        self.assertIn("navigation_hints:            OPERATOR_STATUS_OVERVIEW -> operator_status_overview -> Market -> Operator Status Overview | MONITORING_STATE -> monitoring_state -> Market -> Monitoring State | OPERATOR_EXPLAIN_SUMMARY -> explain -> Strategies -> Explain | REPLAY_ANALYSIS -> incident_replay -> Trades -> Incident / Replay | INCIDENT_MODE -> incident_replay -> Trades -> Incident / Replay | INCIDENT_TIMELINE -> incident_replay -> Trades -> Incident / Replay", out)
        self.assertIn("recommended_operator_action: Inspect compare diffs and incident artifacts before trusting replay parity.", out)
        self.assertIn("summary:                     status=ATTENTION focus_zone=SYSTEM priority=HIGH reason=REPLAY_COMPARE_MISMATCH targets=OPERATOR_STATUS_OVERVIEW,MONITORING_STATE,OPERATOR_EXPLAIN_SUMMARY,REPLAY_ANALYSIS,INCIDENT_MODE,INCIDENT_TIMELINE", out)

    def test_dashboard_includes_attention_strip_before_market(self):
        status = {
            "state_artifact_status": "OK",
            "operator_attention_surface": {
                "version": 1,
                "status": "ATTENTION",
                "focus_zone": "SYSTEM",
                "priority": "HIGH",
                "headline": "Primary operator focus: System diagnostics (REPLAY_COMPARE_MISMATCH).",
                "why_now": "Operator attention required: REPLAY_COMPARE_MISMATCH.",
                "primary_reason_code": "REPLAY_COMPARE_MISMATCH",
                "attention_targets": [
                    "OPERATOR_STATUS_OVERVIEW",
                    "MONITORING_STATE",
                    "OPERATOR_EXPLAIN_SUMMARY",
                ],
                "navigation_hints": [
                    {"target": "OPERATOR_STATUS_OVERVIEW", "panel_key": "operator_status_overview", "tab_key": "market", "tab_name": "Market", "panel_title": "Operator Status Overview"},
                    {"target": "MONITORING_STATE", "panel_key": "monitoring_state", "tab_key": "market", "tab_name": "Market", "panel_title": "Monitoring State"},
                    {"target": "OPERATOR_EXPLAIN_SUMMARY", "panel_key": "explain", "tab_key": "strategies", "tab_name": "Strategies", "panel_title": "Explain"},
                ],
                "primary_navigation_hint": {
                    "target": "OPERATOR_STATUS_OVERVIEW",
                    "panel_key": "operator_status_overview",
                    "tab_key": "market",
                    "tab_name": "Market",
                    "panel_title": "Operator Status Overview",
                },
                "sources_checked": [
                    "monitoring_state",
                    "operator_status_overview",
                    "operator_explain_summary",
                    "market_chart_surface",
                    "sim_portfolio_surface",
                    "activity_feed_surface",
                    "signals_explain_surface",
                ],
                "recommended_operator_action": "Inspect compare diffs and incident artifacts before trusting replay parity.",
                "summary": "status=ATTENTION focus_zone=SYSTEM priority=HIGH reason=REPLAY_COMPARE_MISMATCH targets=OPERATOR_STATUS_OVERVIEW,MONITORING_STATE,OPERATOR_EXPLAIN_SUMMARY",
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Attention Strip", out)
        self.assertIn("=== MontrixBot :: Attention Strip (read-only) ===", out)
        self.assertIn("focus_zone:                  SYSTEM", out)
        self.assertIn("priority:                    HIGH", out)
        self.assertIn("primary_reason_code:         REPLAY_COMPARE_MISMATCH", out)
        self.assertIn("primary_target:              OPERATOR_STATUS_OVERVIEW", out)
        self.assertIn("primary_navigation_hint:     OPERATOR_STATUS_OVERVIEW -> operator_status_overview -> Market -> Operator Status Overview", out)
        self.assertIn("recommended_operator_action: Inspect compare diffs and incident artifacts before trusting replay parity.", out)
        self.assertLess(out.index("### Attention Strip"), out.index("### Market Chart"))
        

    def test_dashboard_attention_strip_can_focus_real_operator_workflow(self):
        status = {
            "state_artifact_status": "OK",
            "operator_attention_surface": {
                "version": 1,
                "status": "ATTENTION",
                "focus_zone": "SYSTEM",
                "priority": "HIGH",
                "headline": "Primary operator focus: REAL operator workflow (CONFIRM_MISSING).",
                "why_now": "REAL intent intent_real_001 is waiting for operator confirmation or gate resolution before execution can be attempted.",
                "primary_reason_code": "CONFIRM_MISSING",
                "attention_targets": [
                    "OPERATOR_HINTS",
                    "SYSTEM_STATUS_SUMMARY",
                    "EXPLAIN",
                    "OPERATOR_STATUS_OVERVIEW",
                ],
                "navigation_hints": [
                    {"target": "OPERATOR_HINTS", "panel_key": "operator_hints", "tab_key": "trades", "tab_name": "Trades", "panel_title": "Operator Hints"},
                    {"target": "SYSTEM_STATUS_SUMMARY", "panel_key": "system_status_summary", "tab_key": "market", "tab_name": "Market", "panel_title": "System Status Summary"},
                    {"target": "EXPLAIN", "panel_key": "explain", "tab_key": "strategies", "tab_name": "Strategies", "panel_title": "Explain"},
                    {"target": "OPERATOR_STATUS_OVERVIEW", "panel_key": "operator_status_overview", "tab_key": "market", "tab_name": "Market", "panel_title": "Operator Status Overview"},
                ],
                "primary_navigation_hint": {
                    "target": "OPERATOR_HINTS",
                    "panel_key": "operator_hints",
                    "tab_key": "trades",
                    "tab_name": "Trades",
                    "panel_title": "Operator Hints",
                },
                "sources_checked": [
                    "monitoring_state",
                    "operator_status_overview",
                    "operator_explain_summary",
                    "market_chart_surface",
                    "sim_portfolio_surface",
                    "activity_feed_surface",
                    "signals_explain_surface",
                    "real_operator_gate",
                    "real_intent_chain",
                ],
                "recommended_operator_action": "Review Operator Hints and System Status Summary before attempting REAL execution: CONFIRM_MISSING → create runtime/confirm/intent_real_001.json",
                "summary": "status=ATTENTION focus_zone=SYSTEM priority=HIGH reason=CONFIRM_MISSING targets=OPERATOR_HINTS,SYSTEM_STATUS_SUMMARY,EXPLAIN,OPERATOR_STATUS_OVERVIEW",
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-14T00:00:00+00:00", status=status))

        self.assertIn("### Operator Attention", out)
        self.assertIn("headline:                    Primary operator focus: REAL operator workflow (CONFIRM_MISSING).", out)
        self.assertIn("attention_targets:           OPERATOR_HINTS, SYSTEM_STATUS_SUMMARY, EXPLAIN, OPERATOR_STATUS_OVERVIEW", out)
        self.assertIn("navigation_hints:            OPERATOR_HINTS -> operator_hints -> Trades -> Operator Hints | SYSTEM_STATUS_SUMMARY -> system_status_summary -> Market -> System Status Summary | EXPLAIN -> explain -> Strategies -> Explain | OPERATOR_STATUS_OVERVIEW -> operator_status_overview -> Market -> Operator Status Overview", out)
        self.assertIn("sources_checked:             monitoring_state, operator_status_overview, operator_explain_summary, market_chart_surface, sim_portfolio_surface, activity_feed_surface, signals_explain_surface, real_operator_gate, real_intent_chain", out)

        self.assertIn("### Attention Strip", out)
        self.assertIn("primary_target:              OPERATOR_HINTS", out)
        self.assertIn("primary_navigation_hint:     OPERATOR_HINTS -> operator_hints -> Trades -> Operator Hints", out)
        self.assertIn("recommended_operator_action: Review Operator Hints and System Status Summary before attempting REAL execution: CONFIRM_MISSING → create runtime/confirm/intent_real_001.json", out)


    def test_live_dashboard_includes_real_positions_and_trades_panels(self):
        snap = CoreSnapshot(
            ts_utc="2026-03-21T00:00:00+00:00",
            status={
                "real_positions_surface": {
                    "version": 1,
                    "status": "READY",
                    "open_positions_count": 1,
                    "positions": [
                        {
                            "symbol": "BTCUSDT",
                            "net_qty": 0.25,
                            "buy_qty": 0.25,
                            "sell_qty": 0.0,
                            "last_trade_ts_utc": "2026-03-21T00:00:00+00:00",
                            "last_reason_code": "REAL_SKELETON_ACCEPTED",
                        }
                    ],
                    "warnings": [],
                    "summary": "status=READY open_positions=1 trades=1 warnings=0",
                    "primary_reason_code": "OK",
                    "recommended_operator_action": "REAL execution activity is available for operator review.",
                    "sources_checked": ["events.jsonl", "REAL_EXECUTION_REQUESTED", "REAL_EXECUTION_DECIDED"],
                },
                "real_trades_surface": {
                    "version": 1,
                    "status": "READY",
                    "trades_count": 1,
                    "recent_trades": [
                        {
                            "ts_utc": "2026-03-21T00:00:00+00:00",
                            "intent_id": "intent_real_1",
                            "command_id": "cmd_real_1",
                            "symbol": "BTCUSDT",
                            "action": "OPEN",
                            "side": "BUY",
                            "quantity": 0.25,
                            "quote_qty": None,
                            "initiator": "system",
                            "mode": "skeleton",
                            "status": "ACCEPTED",
                            "reason_code": "REAL_SKELETON_ACCEPTED",
                        }
                    ],
                    "warnings": [],
                    "summary": "status=READY open_positions=1 trades=1 warnings=0",
                    "primary_reason_code": "OK",
                    "recommended_operator_action": "REAL execution activity is available for operator review.",
                    "sources_checked": ["events.jsonl", "REAL_EXECUTION_REQUESTED", "REAL_EXECUTION_DECIDED"],
                },
            },
        )

        out = render_live_dashboard(snap)

        self.assertIn("### REAL Positions", out)
        self.assertIn("=== MontrixBot :: REAL Positions (read-only) ===", out)
        self.assertIn("operator_state:              ACTIVE_REAL_POSITIONS", out)
        self.assertIn("BTCUSDT net_qty=0.25 buy_qty=0.25 sell_qty=0.0", out)

        self.assertIn("### REAL Trades", out)
        self.assertIn("=== MontrixBot :: REAL Trades (read-only) ===", out)
        self.assertIn("operator_state:              ACTIVE_REAL_TRADES", out)
        self.assertIn("BTCUSDT action=OPEN side=BUY qty=0.25 mode=skeleton reason=REAL_SKELETON_ACCEPTED", out)