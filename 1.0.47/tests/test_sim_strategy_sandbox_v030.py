import unittest

from contracts.sim import SimProposal
from sim.strategies.contracts import StrategySpec
from sim.strategies.registry import StrategyRegistry


class _DummyStrategy:
    def propose(self):
        return [
            SimProposal(
                ts_utc="2026-02-15T00:00:00+00:00",
                symbol="BTCUSDT",
                action="SIM_OPEN",
                payload={"note": "dummy"},
                reason_code="SIM_STRATEGY",
            )
        ]


class TestSimStrategySandboxV030(unittest.TestCase):
    def test_registry_is_deterministic_and_unique(self):
        reg = StrategyRegistry()

        s1 = StrategySpec(
            id="rocket_2_anchors",
            title="Rocket + 2 Anchors",
            capabilities=frozenset({"SIM_OPEN", "SIM_CLOSE"}),
            factory=_DummyStrategy,
        )
        s2 = StrategySpec(
            id="range_reversion",
            title="Range Reversion",
            capabilities=frozenset({"SIM_OPEN"}),
            factory=_DummyStrategy,
        )

        reg.register(s1)
        reg.register(s2)

        ids = [x.id for x in reg.all()]
        self.assertEqual(ids, ["range_reversion", "rocket_2_anchors"])

        with self.assertRaises(ValueError):
            reg.register(s1)  # duplicate id

    def test_spec_rejects_invalid_id(self):
        reg = StrategyRegistry()
        bad = StrategySpec(
            id="BAD-ID!",
            title="Bad",
            capabilities=frozenset({"SIM_OPEN"}),
            factory=_DummyStrategy,
        )
        with self.assertRaises(ValueError):
            reg.register(bad)

    def test_spec_rejects_disallowed_capability(self):
        reg = StrategyRegistry()
        bad = StrategySpec(
            id="bad_caps",
            title="Bad caps",
            capabilities=frozenset({"REAL_EXECUTE"}),  # forbidden for SIM sandbox
            factory=_DummyStrategy,
        )
        with self.assertRaises(ValueError):
            reg.register(bad)
