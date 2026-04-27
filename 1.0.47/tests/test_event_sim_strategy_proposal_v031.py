import unittest

from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId


class TestEventSimStrategyProposalV031(unittest.TestCase):
    def test_from_dict_ok(self):
        d = {
            "schema_version": 1,
            "ts_utc": "2026-02-15T00:00:00+00:00",
            "type": EventType.SIM_STRATEGY_PROPOSAL.value,
            "reason_code": SimStrategyProposalReasonCode.SIM_STRATEGY_PROPOSED.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SIM_STRATEGY.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "strategy_id": "noop",
                "strategy_title": "No-op (reference)",
                "symbol": "BTCUSDT",
                "action": "SIM_OPEN",
                "proposal_payload": {"x": 1},
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)
        assert ev is not None
        self.assertEqual(ev.type, EventType.SIM_STRATEGY_PROPOSAL.value)

    def test_from_dict_rejects_bad_payload(self):
        d = {
            "schema_version": 1,
            "ts_utc": "2026-02-15T00:00:00+00:00",
            "type": EventType.SIM_STRATEGY_PROPOSAL.value,
            "reason_code": SimStrategyProposalReasonCode.SIM_STRATEGY_PROPOSED.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SIM_STRATEGY.value,
            "why_not": None,
            "payload": {"payload_version": 1, "strategy_id": ""},  # missing required fields
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

        # Reason codes live in diagnostics-only rejection_reason()
        self.assertEqual(Event.rejection_reason(d), "BAD_PAYLOAD_FIELD")
