import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveExplainReasonRegistryCoveragePanelV0822(unittest.TestCase):
    def test_dashboard_includes_explain_reason_registry_coverage_panel(self):
        status = {
            "state_artifact_status": "OK",
            "explain_reason_registry_coverage": {
                "version": 1,
                "status": "ATTENTION",
                "coverage_ratio": "1/3",
                "missing_reason_codes": ["OK", "SIM_STRATEGY_SIGNAL_PRESENT"],
                "summary": "status=ATTENTION coverage=1/3 checked=3 missing=2",
                "primary_reason_code": "EXPLAIN_REASON_REGISTRY_GAPS",
                "recommended_operator_action": "Register missing explain-facing reason codes before trusting full operator diagnostics.",
                "reason_codes_checked": [
                    "POLICY_ALLOW_READ_SNAPSHOT",
                    "OK",
                    "SIM_STRATEGY_SIGNAL_PRESENT",
                ],
                "covered_reason_codes": [
                    "POLICY_ALLOW_READ_SNAPSHOT",
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Explain Reason Registry Coverage", out)
        self.assertIn("=== MontrixBot :: Explain Reason Registry Coverage (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("coverage_ratio:              1/3", out)
        self.assertIn("primary_reason_code:         EXPLAIN_REASON_REGISTRY_GAPS", out)
        self.assertIn("missing_reason_codes:        OK, SIM_STRATEGY_SIGNAL_PRESENT", out)
        self.assertIn(
            "recommended_operator_action: Register missing explain-facing reason codes before trusting full operator diagnostics.",
            out,
        )
        self.assertIn(
            "summary:                     status=ATTENTION coverage=1/3 checked=3 missing=2",
            out,
        )