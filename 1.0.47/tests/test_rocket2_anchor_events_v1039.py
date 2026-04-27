import unittest

from real.strategies.rocket2_anchor_events import build_rocket2_signal_explain


class TestRocket2AnchorEventsV1039(unittest.TestCase):
    def test_build_signal_explain_contains_strategy_transition_context(self):
        payload = build_rocket2_signal_explain(
            instance_id="inst-1",
            origin_state="TRIPLE_FORMED",
            target_state="ENTERING",
            safe_mode_source="snapshot.status.safe_mode_v2",
            extra_explain={"signal_strength": "HIGH"},
        )

        self.assertEqual(payload["producer"], "rocket_2_anchors_handler")
        self.assertEqual(payload["signal_source"], "snapshot.status.real_strategy_signal")
        self.assertEqual(payload["safe_mode_source"], "snapshot.status.safe_mode_v2")
        self.assertEqual(payload["instance"]["instance_id"], "inst-1")
        self.assertEqual(payload["instance"]["origin_state"], "TRIPLE_FORMED")
        self.assertEqual(payload["instance"]["target_state"], "ENTERING")
        self.assertEqual(payload["signal_explain"]["signal_strength"], "HIGH")