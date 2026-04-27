import unittest

from sim.engine import run_strategy_sandbox


class TestSimStrategyRocket2AnchorsSimV037(unittest.TestCase):
    def test_noop_when_triple_missing(self):
        evs = run_strategy_sandbox(
            now_utc="2026-02-21T00:00:00+00:00",
            strategy_id="rocket_2_anchors_sim",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 1,
                "ts_observed_utc": "2026-02-21T00:00:00+00:00",
                "market_prices": {"ROCKET": 103.0, "ANCHOR1": 100.0},  # missing ANCHOR2
            },
        )
        self.assertEqual(evs, [])

    def test_emits_open_when_triple_present_and_rocket_over_anchor(self):
        evs = run_strategy_sandbox(
            now_utc="2026-02-21T00:00:00+00:00",
            strategy_id="rocket_2_anchors_sim",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 1,
                "ts_observed_utc": "2026-02-21T00:00:00+00:00",
                "market_prices": {"ANCHOR1": 100.0, "ANCHOR2": 100.0, "ROCKET": 103.0},
            },
        )
        self.assertEqual(len(evs), 1)
        self.assertEqual((evs[0].payload or {}).get("action"), "SIM_OPEN")

        pp = (evs[0].payload or {}).get("proposal_payload") or {}
        self.assertTrue(isinstance(pp, dict))
        self.assertTrue(float(pp.get("tp_price") or 0.0) > 0.0)
        self.assertTrue(float(pp.get("sl_price") or 0.0) > 0.0)