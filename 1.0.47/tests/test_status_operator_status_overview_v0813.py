import unittest

from contracts.events import Event
from contracts.snapshots import CoreSnapshot
from core.services import CoreServices
from core.status_service import StatusService


class _DummyClock:
    def __init__(self, now_utc_iso: str) -> None:
        self._now = str(now_utc_iso)

    def now_utc_iso(self) -> str:
        return self._now


class _StorageWithOverviewSnapshot:
    def read_snapshot(self):
        return CoreSnapshot(
            ts_utc="2026-03-09T00:00:00+00:00",
            status={
                "state_artifact_status": "OK",
                "snapshot_artifact_status": "OK",
                "snapshot_freshness": "FRESH",
                "policy_reason_registry": {
                    "version": 1,
                    "codes": {
                        "RISK_DATA_STALE": "Market data is stale; re-arm only after freshness is restored.",
                    },
                },
                "risk_precheck": {
                    "violations": [
                        {"reason_code": "RISK_DATA_STALE"},
                    ]
                },
                "real_operator_gate": {
                    "version": 1,
                    "schema_version": 1,
                    "ready": False,
                    "summary": "SAFE_MODE_ON → set MB_REAL_SAFE_MODE=0",
                    "actions": [
                        {"code": "SET_ENV", "key": "MB_REAL_SAFE_MODE", "value": "0"},
                    ],
                    "armed": False,
                    "safe_mode": True,
                    "panic_stop": False,
                    "real_mode": "skeleton",
                    "intent_id": None,
                    "confirm": {"status": "EMPTY", "source": None, "details": {}},
                    "blockers": [
                        {"code": "SAFE_MODE_ON", "severity": "BLOCK", "details": {}},
                    ],
                },
            },
        )

    def read_state(self):
        return None

    def write_state(self, state):
        raise AssertionError("read-only test: write_state must not be called")

    def probe_state(self):
        return "MISSING"

    def append_event(self, event):
        raise AssertionError("read-only test: append_event must not be called")

    def iter_events(self, limit: int = 200):
        return [
            Event(
                ts_utc="2026-03-09T00:00:10+00:00",
                type="SIM_OBSERVATION",
                reason_code="SIM_OBSERVATION_OK",
                source="SIM",
                correlation_id="CID_SIM_OBSERVATION",
                payload={
                    "payload_version": 2,
                    "snapshot_state": "OK",
                    "events_seen": 1,
                    "ts_observed_utc": "2026-03-09T00:00:10+00:00",
                    "symbol": "BTCUSDT",
                    "price": 100.0,
                    "ohlc": {"open": 99.0, "high": 101.0, "low": 98.0, "close": 100.0, "tf": "1m"},
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:20+00:00",
                type="SIM_OBSERVATION",
                reason_code="SIM_OBSERVATION_OK",
                source="SIM",
                correlation_id="CID_SIM_OBSERVATION",
                payload={
                    "payload_version": 2,
                    "snapshot_state": "OK",
                    "events_seen": 2,
                    "ts_observed_utc": "2026-03-09T00:00:20+00:00",
                    "symbol": "BTCUSDT",
                    "price": 101.0,
                    "ohlc": {"open": 100.0, "high": 102.0, "low": 99.0, "close": 101.0, "tf": "1m"},
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:21+00:00",
                type="SIM_ORDER",
                reason_code="SIM_ORDER_FILLED",
                source="SIM",
                correlation_id="CID_SIM_ORDER",
                payload={
                    "payload_version": 1,
                    "order_id": "ord_1",
                    "symbol": "BTCUSDT",
                    "side": "BUY",
                    "order_type": "MARKET",
                    "status": "FILLED",
                    "qty": 1.0,
                    "limit_price": None,
                    "ts_order_utc": "2026-03-09T00:00:21+00:00",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:21+00:00",
                type="SIM_EXECUTION",
                reason_code="SIM_EXECUTION_FILLED",
                source="SIM",
                correlation_id="CID_SIM_EXECUTION",
                payload={
                    "payload_version": 1,
                    "exec_id": "exe_1",
                    "order_id": "ord_1",
                    "symbol": "BTCUSDT",
                    "side": "BUY",
                    "qty": 1.0,
                    "price": 100.0,
                    "ts_exec_utc": "2026-03-09T00:00:21+00:00",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:21+00:00",
                type="SIM_POSITION",
                reason_code="SIM_POSITION_OPENED",
                source="SIM",
                correlation_id="CID_SIM_POSITION",
                payload={
                    "payload_version": 1,
                    "position_id": "pos_1",
                    "symbol": "BTCUSDT",
                    "state": "OPEN",
                    "qty": 1.0,
                    "avg_price": 100.0,
                    "ts_position_utc": "2026-03-09T00:00:21+00:00",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:40+00:00",
                type="SIM_ORDER",
                reason_code="SIM_ORDER_FILLED",
                source="SIM",
                correlation_id="CID_SIM_ORDER",
                payload={
                    "payload_version": 1,
                    "order_id": "ord_2",
                    "symbol": "BTCUSDT",
                    "side": "SELL",
                    "order_type": "MARKET",
                    "status": "FILLED",
                    "qty": 1.0,
                    "limit_price": None,
                    "ts_order_utc": "2026-03-09T00:00:40+00:00",
                    "trigger": "TP",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:40+00:00",
                type="SIM_EXECUTION",
                reason_code="SIM_EXECUTION_FILLED",
                source="SIM",
                correlation_id="CID_SIM_EXECUTION",
                payload={
                    "payload_version": 1,
                    "exec_id": "exe_2",
                    "order_id": "ord_2",
                    "symbol": "BTCUSDT",
                    "side": "SELL",
                    "qty": 1.0,
                    "price": 105.0,
                    "ts_exec_utc": "2026-03-09T00:00:40+00:00",
                    "trigger": "TP",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:40+00:00",
                type="SIM_POSITION",
                reason_code="SIM_POSITION_CLOSED",
                source="SIM",
                correlation_id="CID_SIM_POSITION",
                payload={
                    "payload_version": 1,
                    "position_id": "pos_1",
                    "symbol": "BTCUSDT",
                    "state": "CLOSED",
                    "qty": 0.0,
                    "avg_price": 0.0,
                    "ts_position_utc": "2026-03-09T00:00:40+00:00",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:50+00:00",
                type="SIM_ORDER",
                reason_code="SIM_ORDER_FILLED",
                source="SIM",
                correlation_id="CID_SIM_ORDER",
                payload={
                    "payload_version": 1,
                    "order_id": "ord_3",
                    "symbol": "BTCUSDT",
                    "side": "BUY",
                    "order_type": "MARKET",
                    "status": "FILLED",
                    "qty": 0.5,
                    "limit_price": None,
                    "ts_order_utc": "2026-03-09T00:00:50+00:00",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:50+00:00",
                type="SIM_EXECUTION",
                reason_code="SIM_EXECUTION_FILLED",
                source="SIM",
                correlation_id="CID_SIM_EXECUTION",
                payload={
                    "payload_version": 1,
                    "exec_id": "exe_3",
                    "order_id": "ord_3",
                    "symbol": "BTCUSDT",
                    "side": "BUY",
                    "qty": 0.5,
                    "price": 102.0,
                    "ts_exec_utc": "2026-03-09T00:00:50+00:00",
                },
            ),
            Event(
                ts_utc="2026-03-09T00:00:50+00:00",
                type="SIM_POSITION",
                reason_code="SIM_POSITION_OPENED",
                source="SIM",
                correlation_id="CID_SIM_POSITION",
                payload={
                    "payload_version": 1,
                    "position_id": "pos_2",
                    "symbol": "BTCUSDT",
                    "state": "OPEN",
                    "qty": 0.5,
                    "avg_price": 102.0,
                    "ts_position_utc": "2026-03-09T00:00:50+00:00",
                },
            ),
        ]


class TestStatusOperatorStatusOverviewV0813(unittest.TestCase):
    def test_status_includes_operator_status_overview_surface(self):
        services = CoreServices(
            clock=_DummyClock("2026-03-09T00:01:00+00:00"),
            storage=_StorageWithOverviewSnapshot(),
        )
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "OK")
        self.assertIsNotNone(res.snapshot)

        st = res.snapshot.status
        self.assertIn("operator_status_overview", st)

        ovs = st["operator_status_overview"]
        self.assertEqual(ovs["version"], 1)
        self.assertEqual(ovs["status"], "DEGRADED")
        self.assertEqual(ovs["focus_area"], "SAFE_MODE")
        self.assertEqual(ovs["headline"], "SAFE MODE requires operator attention.")
        self.assertEqual(ovs["primary_reason_code"], "RISK_DATA_STALE")
        self.assertEqual(
            ovs["recommended_operator_action"],
            "Verify market/risk inputs before re-arming REAL.",
        )
        self.assertEqual(ovs["requires_operator_attention"], True)
        self.assertEqual(ovs["snapshot_freshness"], "FRESH")
        self.assertEqual(ovs["active_blockers"], ["SAFE_MODE_ON"])
        self.assertIn("status=DEGRADED", ovs["summary"])
        self.assertIn("focus=SAFE_MODE", ovs["summary"])
        self.assertIn("primary=RISK_DATA_STALE", ovs["summary"])

        self.assertIn("market_chart_surface", st)
        mcs = st["market_chart_surface"]
        self.assertEqual(mcs["version"], 1)
        self.assertEqual(mcs["status"], "READY")
        self.assertEqual(mcs["symbol"], "BTCUSDT")
        self.assertEqual(mcs["timeframe"], "1m")
        self.assertEqual(mcs["latest_price"], 101.0)
        self.assertEqual(mcs["latest_close"], 101.0)
        self.assertEqual(mcs["trend"], "UP")
        self.assertEqual(mcs["points_count"], 2)
        self.assertEqual(mcs["primary_reason_code"], "OK")
        self.assertEqual(mcs["sources_checked"], ["events.jsonl", "SIM_OBSERVATION"])
        self.assertIn("status=READY", mcs["summary"])
        self.assertIn("points=2", mcs["summary"])

        self.assertIn("sim_positions_surface", st)
        sps = st["sim_positions_surface"]
        self.assertEqual(sps["version"], 1)
        self.assertEqual(sps["status"], "READY")
        self.assertEqual(sps["open_positions_count"], 1)
        self.assertEqual(sps["gross_exposure"], 51.0)
        self.assertEqual(len(sps["positions"]), 1)
        self.assertEqual(sps["positions"][0]["symbol"], "BTCUSDT")
        self.assertEqual(sps["positions"][0]["qty"], 0.5)
        self.assertEqual(sps["positions"][0]["avg_price"], 102.0)
        self.assertEqual(sps["primary_reason_code"], "OK")
        self.assertIn("open_positions=1", sps["summary"])

        self.assertIn("sim_trades_surface", st)
        sts = st["sim_trades_surface"]
        self.assertEqual(sts["version"], 1)
        self.assertEqual(sts["status"], "READY")
        self.assertEqual(sts["trades_count"], 1)
        self.assertEqual(sts["realized_pnl_closed_total"], 5.0)
        self.assertEqual(len(sts["recent_trades"]), 1)
        self.assertEqual(sts["recent_trades"][0]["symbol"], "BTCUSDT")
        self.assertEqual(sts["recent_trades"][0]["closed_by"], "TP")
        self.assertEqual(sts["recent_trades"][0]["realized_pnl"], 5.0)

        self.assertIn("sim_portfolio_surface", st)
        spf = st["sim_portfolio_surface"]
        self.assertEqual(spf["version"], 1)
        self.assertEqual(spf["status"], "READY")
        self.assertEqual(spf["activity_state"], "OPEN_POSITIONS")
        self.assertIn("SIM trading active", spf["operator_headline"])
        self.assertIn("gross_exposure=51.0", spf["operator_summary"])
        self.assertEqual(spf["open_positions_count"], 1)
        self.assertEqual(spf["closed_trades_count"], 1)
        self.assertEqual(spf["executions_count"], 3)
        self.assertEqual(spf["gross_exposure"], 51.0)
        self.assertEqual(spf["realized_pnl_closed_total"], 5.0)
        self.assertEqual(spf["symbols_seen"], ["BTCUSDT"])
        self.assertEqual(spf["warnings"], [])
        self.assertIn("closed_trades=1", spf["summary"])

        self.assertIn("monitoring_state", st)
        ms = st["monitoring_state"]
        self.assertEqual(ms["version"], 1)
        self.assertEqual(ms["status"], "DEGRADED")
        self.assertEqual(ms["primary_reason_code"], "RISK_DATA_STALE")
        self.assertEqual(ms["snapshot_freshness"], "FRESH")
        self.assertEqual(ms["explain_readiness"], "ATTENTION")
        self.assertEqual(ms["explain_freshness"], "ATTENTION")
        self.assertEqual(ms["notifications_highest_severity"], "NONE")
        self.assertNotIn("notifications=BLOCK", ms["summary"])
        self.assertNotIn("notifications=WARN", ms["summary"])
        self.assertEqual(ms["requires_operator_attention"], True)
        self.assertIn("SAFE_MODE", ms["focus_areas"])
        self.assertIn("EXPLAIN", ms["focus_areas"])
        self.assertIn("status=DEGRADED", ms["summary"])


class _StorageWithRealCockpitSnapshot:
    def read_snapshot(self):
        return CoreSnapshot(
            ts_utc="2026-03-21T00:00:00+00:00",
            status={
                "state_artifact_status": "OK",
                "snapshot_artifact_status": "OK",
                "snapshot_freshness": "FRESH",
            },
        )

    def read_state(self):
        return None

    def write_state(self, state):
        raise AssertionError("read-only test: write_state must not be called")

    def probe_state(self):
        return "MISSING"

    def append_event(self, event):
        raise AssertionError("read-only test: append_event must not be called")

    def iter_events(self, limit: int = 200):
        return [
            Event(
                ts_utc="2026-03-21T00:00:00+00:00",
                type="REAL_EXECUTION_REQUESTED",
                reason_code="OK",
                source="REAL",
                correlation_id="CID_REAL_EXECUTION",
                payload={
                    "intent_id": "intent_real_1",
                    "command_id": "cmd_real_1",
                    "initiator": "system",
                    "action": "OPEN",
                    "params": {
                        "symbol": "BTCUSDT",
                        "qty": 0.25,
                        "side": "BUY",
                        "strategy_id": "rocket_2_anchors",
                    },
                    "eval_reason_code": "OK",
                    "risk_reason_code": "RISK_OK",
                    "exec_token_ok": True,
                    "exec_token_source": "status",
                    "exec_token_details": {"source": "status"},
                },
            ),
            Event(
                ts_utc="2026-03-21T00:00:00+00:00",
                type="REAL_EXECUTION_DECIDED",
                reason_code="REAL_SKELETON_ACCEPTED",
                source="REAL",
                correlation_id="CID_REAL_EXECUTION",
                payload={
                    "intent_id": "intent_real_1",
                    "command_id": "cmd_real_1",
                    "allowed": True,
                    "status": "ACCEPTED",
                    "details": {
                        "mode": "skeleton",
                        "action": "OPEN",
                        "command_id": "cmd_real_1",
                    },
                },
            ),
        ]


class TestStatusRealCockpitSurfacesV104(unittest.TestCase):
    def test_status_includes_real_positions_and_trades_surfaces(self):
        services = CoreServices(
            clock=_DummyClock("2026-03-21T00:01:00+00:00"),
            storage=_StorageWithRealCockpitSnapshot(),
        )
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "OK")
        self.assertIsNotNone(res.snapshot)
        st = res.snapshot.status

        self.assertIn("real_positions_surface", st)
        rps = st["real_positions_surface"]
        self.assertEqual(rps["version"], 1)
        self.assertEqual(rps["status"], "READY")
        self.assertEqual(rps["open_positions_count"], 1)
        self.assertEqual(len(rps["positions"]), 1)
        self.assertEqual(rps["positions"][0]["symbol"], "BTCUSDT")
        self.assertEqual(rps["positions"][0]["net_qty"], 0.25)
        self.assertEqual(rps["primary_reason_code"], "OK")
        self.assertEqual(rps["sources_checked"], ["events.jsonl", "REAL_EXECUTION_REQUESTED", "REAL_EXECUTION_DECIDED"])

        self.assertIn("real_trades_surface", st)
        rts = st["real_trades_surface"]
        self.assertEqual(rts["version"], 1)
        self.assertEqual(rts["status"], "READY")
        self.assertEqual(rts["trades_count"], 1)
        self.assertEqual(len(rts["recent_trades"]), 1)
        self.assertEqual(rts["recent_trades"][0]["symbol"], "BTCUSDT")
        self.assertEqual(rts["recent_trades"][0]["action"], "OPEN")
        self.assertEqual(rts["recent_trades"][0]["side"], "BUY")
        self.assertEqual(rts["recent_trades"][0]["quantity"], 0.25)
        self.assertEqual(rts["recent_trades"][0]["mode"], "skeleton")
        self.assertEqual(rts["recent_trades"][0]["reason_code"], "REAL_SKELETON_ACCEPTED")
        self.assertEqual(rts["primary_reason_code"], "OK")