import unittest

from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId
from sim.engine import simulate_execution_from_proposals


class TestSimFidelityLevelsV0326(unittest.TestCase):
    def _buy_market(self):
        return Event(
            ts_utc="2026-02-21T00:00:00+00:00",
            type=EventType.SIM_STRATEGY_PROPOSAL.value,
            reason_code=SimStrategyProposalReasonCode.SIM_STRATEGY_PROPOSED.value,
            source="SIM",
            correlation_id=SystemCorrelationId.CID_SIM_STRATEGY.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "strategy_id": "scenario",
                "strategy_title": "Scenario",
                "symbol": "BTCUSDT",
                "action": "BUY",
                "proposal_payload": {"order_type": "MARKET", "qty": 1.0},
                "ts_proposal_utc": "2026-02-21T00:00:00+00:00",
            },
        )

    def _buy_limit(self, limit_price: float):
        return Event(
            ts_utc="2026-02-21T00:00:00+00:00",
            type=EventType.SIM_STRATEGY_PROPOSAL.value,
            reason_code=SimStrategyProposalReasonCode.SIM_STRATEGY_PROPOSED.value,
            source="SIM",
            correlation_id=SystemCorrelationId.CID_SIM_STRATEGY.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "strategy_id": "scenario",
                "strategy_title": "Scenario",
                "symbol": "BTCUSDT",
                "action": "BUY",
                "proposal_payload": {"order_type": "LIMIT", "qty": 1.0, "limit_price": float(limit_price)},
                "ts_proposal_utc": "2026-02-21T00:00:00+00:00",
            },
        )

    def test_market_fill_price_monotonic_low_medium_high(self):
        obs = {
            "payload_version": 2,
            "snapshot_state": "NO_SNAPSHOT",
            "events_seen": 0,
            "ts_observed_utc": "2026-02-21T00:00:00+00:00",
            "symbol": "BTCUSDT",
            "price": 100.0,
        }

        evs_low = simulate_execution_from_proposals(
            now_utc="2026-02-21T00:00:00+00:00",
            sim_observation=obs,
            proposal_events=[self._buy_market()],
            fidelity="low",
        )
        px_low = [e.payload.get("price") for e in evs_low if e.type == "SIM_EXECUTION"][0]

        evs_med = simulate_execution_from_proposals(
            now_utc="2026-02-21T00:00:00+00:00",
            sim_observation=obs,
            proposal_events=[self._buy_market()],
            fidelity="medium",
        )
        px_med = [e.payload.get("price") for e in evs_med if e.type == "SIM_EXECUTION"][0]

        evs_high = simulate_execution_from_proposals(
            now_utc="2026-02-21T00:00:00+00:00",
            sim_observation=obs,
            proposal_events=[self._buy_market()],
            fidelity="high",
        )
        px_high = [e.payload.get("price") for e in evs_high if e.type == "SIM_EXECUTION"][0]

        self.assertAlmostEqual(float(px_low), 100.0, places=9)
        self.assertTrue(float(px_med) >= float(px_low))
        self.assertTrue(float(px_high) >= float(px_med))

    def test_limit_buy_respects_limit_price(self):
        obs = {
            "payload_version": 2,
            "snapshot_state": "NO_SNAPSHOT",
            "events_seen": 0,
            "ts_observed_utc": "2026-02-21T00:00:00+00:00",
            "symbol": "BTCUSDT",
            "price": 100.0,
        }

        evs = simulate_execution_from_proposals(
            now_utc="2026-02-21T00:00:00+00:00",
            sim_observation=obs,
            proposal_events=[self._buy_limit(100.0)],
            fidelity="high",
        )
        px = [e.payload.get("price") for e in evs if e.type == "SIM_EXECUTION"][0]
        self.assertTrue(float(px) <= 100.0 + 1e-9)