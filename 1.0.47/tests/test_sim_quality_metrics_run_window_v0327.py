import unittest

from contracts.events import Event
from sim.quality_metrics import compute_sim_self_quality_metrics


class TestSimSelfQualityMetricsRunWindowV0327(unittest.TestCase):
    def test_filters_by_run_id(self):
        ev_a = Event(
            ts_utc="2026-02-21T00:00:00+00:00",
            type="SIM_EXECUTION",
            reason_code="SIM_EXECUTION_FILLED",
            source="SIM",
            correlation_id="CID_SIM_EXECUTION",
            why_not=None,
            payload={"payload_version": 1, "run_id": "run_A", "symbol": "ROCKET", "side": "BUY", "qty": 1.0, "price": 100.0},
        )
        ev_b = Event(
            ts_utc="2026-02-21T00:00:01+00:00",
            type="SIM_EXECUTION",
            reason_code="SIM_EXECUTION_FILLED",
            source="SIM",
            correlation_id="CID_SIM_EXECUTION",
            why_not=None,
            payload={"payload_version": 1, "run_id": "run_B", "symbol": "ROCKET", "side": "SELL", "qty": 1.0, "price": 105.0},
        )

        m_all = compute_sim_self_quality_metrics([ev_a, ev_b])
        self.assertEqual(m_all.executions, 2)

        m_a = compute_sim_self_quality_metrics([ev_a, ev_b], run_id="run_A")
        self.assertEqual(m_a.executions, 1)
        self.assertAlmostEqual(m_a.realized_pnl, -100.0, places=6)

        m_b = compute_sim_self_quality_metrics([ev_a, ev_b], run_id="run_B")
        self.assertEqual(m_b.executions, 1)
        self.assertAlmostEqual(m_b.realized_pnl, 105.0, places=6)