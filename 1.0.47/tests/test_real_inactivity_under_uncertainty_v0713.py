import tempfile
import unittest

from contracts.intent import REAL_STRATEGY_ID_V070X
from real.intent_loop import create_intent, evaluate_intent_from_status_and_runtime


class TestRealInactivityUnderUncertaintyV0713(unittest.TestCase):
    def test_missing_status_denies_intent_as_safe_mode(self):
        with tempfile.TemporaryDirectory() as td:
            it = create_intent(
                ts_utc="2026-03-05T00:00:00+00:00",
                strategy_id=REAL_STRATEGY_ID_V070X,
                action="PLACE_ORDER",
                params={"symbol": "TEST/USDT", "side": "BUY"},
                explain={"note": "unit test"},
            )

            ev = evaluate_intent_from_status_and_runtime(
                intent=it,
                status=None,  # uncertainty
                runtime_root=str(td),
                policy_allowed=True,
                armed=True,
            )

            self.assertFalse(ev.allowed)
            self.assertEqual(ev.stage, "DENIED")
            self.assertEqual(ev.reason_code, "SAFE_MODE")
            self.assertEqual((ev.details or {}).get("safe_mode_source"), "missing")