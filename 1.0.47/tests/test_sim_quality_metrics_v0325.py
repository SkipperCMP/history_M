import unittest

from contracts.events import Event
from sim.quality_metrics import compute_sim_self_quality_metrics


class TestSimSelfQualityMetricsV0325(unittest.TestCase):
    def test_empty_events_has_warning(self):
        m = compute_sim_self_quality_metrics([])
        self.assertEqual(m.total_events, 0)
        self.assertTrue(any(w == "NO_EVENTS" for w in m.warnings))

    def test_counts_symbols_triggers_and_pnl(self):
        evs = [
            Event(
                ts_utc="2026-02-21T00:00:00+00:00",
                type="SIM_TICK",
                reason_code="SIM_TICK_TIMER",
                source="SIM",
                correlation_id="CID_SIM_TICK",
                why_not=None,
                payload={"payload_version": 1, "tick_kind": "TIMER"},
            ),
            Event(
                ts_utc="2026-02-21T00:00:00+00:00",
                type="SIM_OBSERVATION",
                reason_code="SIM_OBSERVATION_PUBLISHED",
                source="SIM",
                correlation_id="CID_SIM_OBSERVATION",
                why_not=None,
                payload={"payload_version": 2, "symbol": "ROCKET", "price": 100.0},
            ),
            Event(
                ts_utc="2026-02-21T00:00:01+00:00",
                type="SIM_ORDER",
                reason_code="SIM_ORDER_FILLED",
                source="SIM",
                correlation_id="CID_SIM_ORDER",
                why_not=None,
                payload={"payload_version": 1, "symbol": "ROCKET", "status": "FILLED", "trigger": "TP"},
            ),
            Event(
                ts_utc="2026-02-21T00:00:01+00:00",
                type="SIM_EXECUTION",
                reason_code="SIM_EXECUTION_FILLED",
                source="SIM",
                correlation_id="CID_SIM_EXECUTION",
                why_not=None,
                payload={"payload_version": 1, "symbol": "ROCKET", "side": "BUY", "qty": 1.0, "price": 100.0},
            ),
            Event(
                ts_utc="2026-02-21T00:00:02+00:00",
                type="SIM_EXECUTION",
                reason_code="SIM_EXECUTION_FILLED",
                source="SIM",
                correlation_id="CID_SIM_EXECUTION",
                why_not=None,
                payload={"payload_version": 1, "symbol": "ROCKET", "side": "SELL", "qty": 1.0, "price": 105.0},
            ),
        ]

        m = compute_sim_self_quality_metrics(evs)
        self.assertEqual(m.total_events, 5)
        self.assertEqual(m.by_type.get("SIM_EXECUTION"), 2)
        self.assertEqual(m.tp_triggers, 1)
        self.assertEqual(m.sl_triggers, 0)
        self.assertIn("ROCKET", m.symbols_seen)
        # realized pnl: -100 + 105 = 5
        self.assertAlmostEqual(m.realized_pnl, 5.0, places=6)