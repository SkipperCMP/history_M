import unittest

from core.health.real_final_acceptance import build_real_final_acceptance_surface


class TestRealFinalAcceptanceV1046(unittest.TestCase):
    def test_surface_ready_when_all_acceptance_inputs_are_green(self):
        surface = build_real_final_acceptance_surface(
            {
                "real_operator_gate": {
                    "ready": True,
                    "real_mode": "skeleton",
                },
                "real_risk_execution_gate": {
                    "risk_reason_code": "RISK_OK",
                },
                "real_operator_workflow": {
                    "status": "READY_FOR_EXECUTION",
                },
                "real_execution_attempt": {
                    "status": "NONE",
                },
                "real_strategy_operator_mode": {
                    "status": "AUTOTRADE",
                },
                "strategy_signaling": {
                    "status": "READY",
                    "top_signal": {
                        "strategy_id": "rocket_2_anchors",
                    },
                },
                "performance_contracts": {
                    "status": "OK",
                    "checkpoint": "STABLE",
                },
                "market_latency_summary": {
                    "decision": "OK",
                    "reason_code": "OK",
                },
            }
        )

        self.assertEqual(surface["status"], "READY")
        self.assertTrue(surface["autonomous_trading_ready"])
        self.assertEqual(surface["operator_mode"], "AUTOTRADE")
        self.assertEqual(surface["execution_mode"], "skeleton")
        self.assertEqual(surface["risk_reason_code"], "RISK_OK")
        self.assertEqual(surface["signaling_status"], "READY")
        self.assertEqual(surface["latency_decision"], "OK")
        self.assertEqual(surface["batching_mode"], "SERIAL_SINGLE_STRATEGY_V1")
        self.assertEqual(surface["cancel_replace_mode"], "EXPLICIT_REPLACE_CLOSE_ONLY")
        self.assertEqual(surface["overload_protection_status"], "OK")
        self.assertEqual(surface["primary_reason_code"], "FINAL_ACCEPTANCE_READY")

    def test_surface_requires_attention_when_signaling_is_not_ready(self):
        surface = build_real_final_acceptance_surface(
            {
                "real_operator_gate": {
                    "ready": True,
                    "real_mode": "skeleton",
                },
                "real_risk_execution_gate": {
                    "risk_reason_code": "RISK_OK",
                },
                "real_strategy_operator_mode": {
                    "status": "AUTOTRADE",
                },
                "strategy_signaling": {
                    "status": "EMPTY",
                    "top_signal": None,
                },
                "performance_contracts": {
                    "status": "OK",
                    "checkpoint": "STABLE",
                },
                "market_latency_summary": {
                    "decision": "OK",
                    "reason_code": "OK",
                },
            }
        )

        self.assertEqual(surface["status"], "ATTENTION")
        self.assertFalse(surface["autonomous_trading_ready"])
        self.assertEqual(surface["primary_reason_code"], "SIGNALING_NOT_READY")