import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class TestDocsAudit(unittest.TestCase):
    def test_docs_audit(self):
        p = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "docs_audit.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, p.stdout + "\n" + p.stderr)

    def test_recovery_wizard_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Recovery Wizard Surface (v0.9.9)", observability)
        self.assertIn("`recovery_wizard`", observability)
        self.assertIn("`status: READY | ATTENTION | BLOCKED`", observability)
        self.assertIn("`wizard_step: NONE | VERIFY | INVESTIGATE | COMPLETE`", observability)
        self.assertIn("`next_steps[]`", observability)
        self.assertIn("`navigation_hints[]`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать recovery wizard surface как read-only diagnostics:", ui_contract)
        self.assertIn("`recovery_wizard.status`", ui_contract)
        self.assertIn("`recovery_wizard.wizard_step`", ui_contract)
        self.assertIn("`recovery_wizard.next_steps[]`", ui_contract)
        self.assertIn("`recovery_wizard.navigation_hints[]`", ui_contract)

    def test_position_recovery_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Position Recovery Surface (v0.9.8)", observability)
        self.assertIn("`position_recovery`", observability)
        self.assertIn("`status: EMPTY | RECOVERED | PARTIAL | INCONSISTENT | UNKNOWN`", observability)
        self.assertIn("`recovery_source: SNAPSHOT | STATE | REPLAY | NONE`", observability)
        self.assertIn("`positions_detected`", observability)
        self.assertIn("`positions_recovered`", observability)
        self.assertIn("`recovery_confidence: HIGH | MEDIUM | LOW`", observability)
        self.assertIn("`inconsistencies[]`", observability)
        self.assertIn("`warnings[]`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать position recovery surface как read-only diagnostics:", ui_contract)
        self.assertIn("`position_recovery.status`", ui_contract)
        self.assertIn("`position_recovery.recovery_source`", ui_contract)
        self.assertIn("`position_recovery.positions_detected`", ui_contract)
        self.assertIn("`position_recovery.positions_recovered`", ui_contract)
        self.assertIn("`position_recovery.recovery_confidence`", ui_contract)
        self.assertIn("`position_recovery.inconsistencies[]`", ui_contract)
        self.assertIn("`position_recovery.warnings[]`", ui_contract)

    def test_performance_contracts_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Performance Contracts Surface (v0.9.7)", observability)
        self.assertIn("`performance_contracts`", observability)
        self.assertIn("`contract_mode: RUNTIME_ENFORCEMENT`", observability)
        self.assertIn("`checkpoint: STABLE | SNAPSHOT_STALE | EXPLAIN_STALE | MONITORING_DEGRADED | MARKET_DATA_PARTIAL | ENFORCEMENT_UNOBSERVABLE`", observability)
        self.assertIn("`cold_start_budget_sec`", observability)
        self.assertIn("`ram_budget_mb`", observability)
        self.assertIn("`ui_fps_budget`", observability)
        self.assertIn("`enforcement_status`", observability)
        self.assertIn("`cold_start_contract_ok`", observability)
        self.assertIn("`memory_contract_ok`", observability)
        self.assertIn("`ui_fps_contract_ok`", observability)
        self.assertIn("`enforcement_summary`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать performance contracts surface как read-only diagnostics:", ui_contract)
        self.assertIn("`performance_contracts.status`", ui_contract)
        self.assertIn("`performance_contracts.contract_mode`", ui_contract)
        self.assertIn("`performance_contracts.checkpoint`", ui_contract)
        self.assertIn("`performance_contracts.cold_start_budget_sec`", ui_contract)
        self.assertIn("`performance_contracts.ram_budget_mb`", ui_contract)
        self.assertIn("`performance_contracts.ui_fps_budget`", ui_contract)
        self.assertIn("`performance_contracts.enforcement_status`", ui_contract)
        self.assertIn("`performance_contracts.cold_start_contract_ok`", ui_contract)
        self.assertIn("`performance_contracts.memory_contract_ok`", ui_contract)
        self.assertIn("`performance_contracts.ui_fps_contract_ok`", ui_contract)
        self.assertIn("`performance_contracts.enforcement_summary`", ui_contract)

    def test_monitoring_state_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Monitoring State Surface", observability)
        self.assertIn("`snapshot.status.monitoring_state`", observability)
        self.assertIn("`notifications_highest_severity`", observability)
        self.assertIn("`focus_areas[]`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать monitoring state surface как read-only diagnostics:", ui_contract)
        self.assertIn("`monitoring_state.status`", ui_contract)
        self.assertIn("`monitoring_state.notifications_highest_severity`", ui_contract)
        self.assertIn("`monitoring_state.requires_operator_attention`", ui_contract)

    def test_state_incompatibility_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### State incompatibility (v0.9.1)", observability)
        self.assertIn("`state_artifact_status = INCOMPATIBLE`", observability)
        self.assertIn("`state_reject_reason = FUTURE_SCHEMA | INCOMPATIBLE`", observability)
        self.assertIn("`state_observed_schema_version`", observability)
        self.assertIn("`state_supported_schema_version`", observability)
        self.assertIn("`STATE_INCOMPATIBLE`", observability)

    def test_invariant_validation_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Invariant Validation Surface (v0.9.2)", observability)
        self.assertIn("`snapshot.status.invariant_validation`", observability)
        self.assertIn("`status: OK | ATTENTION | BLOCKED`", observability)
        self.assertIn("`violations[]`", observability)
        self.assertIn("`SNAPSHOT_INCOMPATIBLE_WITHOUT_REASON`", observability)
        self.assertIn("`LAST_EVENT_WITHOUT_REASON_CODE`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать invariant validation surface как read-only diagnostics:", ui_contract)
        self.assertIn("`invariant_validation.status`", ui_contract)
        self.assertIn("`invariant_validation.violations[]`", ui_contract)
        self.assertIn("`invariant_validation.invariants_checked[]`", ui_contract)

    def test_behavior_change_control_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Behavior Change Control Surface (v0.9.5)", observability)
        self.assertIn("`real_behavior_change_control`", observability)
        self.assertIn("`checkpoint: STABLE | REPLAY_DRIFT | EXPLAIN_DRIFT | EXECUTION_PATH_DRIFT`", observability)
        self.assertIn("`requires_attention`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать behavior change control surface как read-only diagnostics:", ui_contract)
        self.assertIn("`real_behavior_change_control.status`", ui_contract)
        self.assertIn("`real_behavior_change_control.checkpoint`", ui_contract)
        self.assertIn("`real_behavior_change_control.summary`", ui_contract)

    def test_real_operator_workflow_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### REAL Operator Workflow Surface (v0.9.4)", observability)
        self.assertIn("`real_operator_workflow`", observability)
        self.assertIn("`status: IDLE | WAIT_CONFIRM | WAIT_OPERATOR_GATE | WAIT_RISK_GATE | READY | EXECUTION_DECIDED`", observability)
        self.assertIn("`next_action`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать REAL operator workflow surface как read-only diagnostics:", ui_contract)
        self.assertIn("`real_operator_workflow.status`", ui_contract)
        self.assertIn("`real_operator_workflow.blockers[]`", ui_contract)
        self.assertIn("`real_operator_workflow.next_action`", ui_contract)

    def test_real_risk_execution_gate_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### REAL Risk Execution Gate Surface (v0.9.3)", observability)
        self.assertIn("`real_risk_execution_gate`", observability)
        self.assertIn("`status: READY | BLOCKED`", observability)
        self.assertIn("`OPERATOR_GATE_NOT_READY`", observability)
        self.assertIn("`RISK_PRECHECK_CONTRACT_INVALID`", observability)
        self.assertIn("`REAL_RISK_GATE_*`", observability)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("Full risk execution gate", real_execution)
        self.assertIn("только `RISK_OK` может пройти к skeleton acceptance", real_execution)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать REAL risk execution gate surface как read-only diagnostics:", ui_contract)
        self.assertIn("`real_risk_execution_gate.status`", ui_contract)
        self.assertIn("`real_risk_execution_gate.blockers[]`", ui_contract)
        self.assertIn("`real_risk_execution_gate.actions[]`", ui_contract)

    def test_real_strategy_operator_summary_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### REAL Strategy Operator Summary Surface (v1.0.37)", observability)
        self.assertIn("`real_strategy_operator_summary`", observability)
        self.assertIn("`status: EMPTY | OK | ATTENTION`", observability)
        self.assertIn("`attention_count`", observability)
        self.assertIn("`recommended_operator_action`", observability)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## REAL Strategy Operator Summary Surface v1 (v1.0.37)", real_execution)
        self.assertIn("`real_strategy_operator_summary`", real_execution)
        self.assertIn("`attention_count`", real_execution)
        self.assertIn("`recommended_operator_action`", real_execution)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("### `real_strategy_operator_summary`", ui_contract)
        self.assertIn("`real_strategy_operator_summary.attention_count`", ui_contract)
        self.assertIn("`real_strategy_operator_summary.recommended_operator_action`", ui_contract)

    def test_generic_real_foundation_v1038_documented(self):
        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## Generic REAL Foundation v1 (v1.0.38)", real_execution)
        self.assertIn("`real/strategy_sizing.py`", real_execution)
        self.assertIn("`real/strategy_order_planner.py`", real_execution)
        self.assertIn("`real/strategy_protection.py`", real_execution)
        self.assertIn("`real/strategy_events.py`", real_execution)
        self.assertIn("`real/strategy_locks.py`", real_execution)
        self.assertIn("`real/strategy_allocator.py`", real_execution)
        self.assertIn("`real/strategy_state_migrations.py`", real_execution)

    def test_rocket2_full_decomposition_v1039_documented(self):
        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## Rocket+2Anchors Full Decomposition v1 (v1.0.39)", real_execution)
        self.assertIn("`real/strategies/rocket2_anchor_sizing.py`", real_execution)
        self.assertIn("`real/strategies/rocket2_anchor_recovery.py`", real_execution)
        self.assertIn("`real/strategies/rocket2_anchor_events.py`", real_execution)

    def test_operator_snapshot_ui_completion_v1040_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### REAL Strategy UI Completion Surfaces (v1.0.40)", observability)
        self.assertIn("`real_strategy_triple`", observability)
        self.assertIn("`real_orphan_positions`", observability)
        self.assertIn("`real_strategy_manual_assets`", observability)
        self.assertIn("`real_strategy_ambiguous_ownership`", observability)
        self.assertIn("`portfolio_ownership_summary`", observability)
        self.assertIn("`real_strategy_operator_mode`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("### `real_strategy_triple`", ui_contract)
        self.assertIn("### `real_orphan_positions`", ui_contract)
        self.assertIn("### `real_strategy_manual_assets`", ui_contract)
        self.assertIn("### `real_strategy_ambiguous_ownership`", ui_contract)
        self.assertIn("### `portfolio_ownership_summary`", ui_contract)
        self.assertIn("### `real_strategy_operator_mode`", ui_contract)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## Operator / Snapshot / UI Completion v1 (v1.0.40)", real_execution)
        self.assertIn("`real_strategy_triple`", real_execution)
        self.assertIn("`portfolio_ownership_summary`", real_execution)

    def test_recovery_protective_offline_hardening_v1041_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### REAL Strategy Recovery / Protection Hardening (v1.0.41)", observability)
        self.assertIn("`snapshot_freshness_status`", observability)
        self.assertIn("`offline_protective_fill_detected`", observability)
        self.assertIn("`triggered_protective_order_ids_count`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("`real_strategy_protection.items[].offline_protective_fill_detected`", ui_contract)
        self.assertIn("`real_strategy_recovery.items[].snapshot_freshness_status`", ui_contract)
        self.assertIn("`real_strategy_recovery.items[].offline_protective_fill_detected`", ui_contract)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## Recovery / Protective / Offline Hardening v1 (v1.0.41)", real_execution)
        self.assertIn("`ENTRY_TIMEOUT`", real_execution)
        self.assertIn("`RECOVERY_TIMEOUT`", real_execution)
        self.assertIn("`RECONCILE_DATA_TOO_OLD`", real_execution)

    def test_strategy_intelligence_layer_v1043_documented(self):
        architecture = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
        self.assertIn("### Strategy Intelligence Layer v1 (v1.0.43)", architecture)
        self.assertIn("`real/strategy_outcomes.py`", architecture)
        self.assertIn("`real/strategy_scoring.py`", architecture)
        self.assertIn("`real/strategy_ranking.py`", architecture)
        self.assertIn("`real/strategy_selection.py`", architecture)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## Strategy Intelligence Layer v1 (v1.0.43)", real_execution)
        self.assertIn("`snapshot.status.strategy_intelligence`", real_execution)
        self.assertIn("`selection_decisions`", real_execution)

        ssot = (ROOT / "SSOT.md").read_text(encoding="utf-8")
        self.assertIn("✅ DONE v1.0.43 - Strategy Intelligence Layer v1", ssot)
        self.assertIn("план 8/8 завершён полностью", ssot)

    def test_desktop_strategy_intelligence_inspectability_v1044_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("desktop shell Strategies tab может дополнительно рендерить отдельный read-only panel `Strategy Intelligence`", ui_contract)
        self.assertIn("per-panel inspect affordances `OPEN` / `COPY`", ui_contract)
        self.assertIn("`strategy_intelligence.top_strategies[]`", ui_contract)
        self.assertIn("`strategy_intelligence.selection_decisions[]`", ui_contract)

        ssot = (ROOT / "SSOT.md").read_text(encoding="utf-8")
        self.assertIn("✅ DONE v1.0.44 - Desktop panel inspection hardening v1", ssot)
        self.assertIn("✅ DONE v1.0.45 - ML / Signaling Foundation v1", ssot)
        self.assertIn("план 8/8 завершён полностью", ssot)

    def test_ml_signaling_foundation_v1045_documented(self):
        architecture = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
        self.assertIn("### ML / Signaling Foundation v1 (v1.0.45)", architecture)
        self.assertIn("`real/strategy_features.py`", architecture)
        self.assertIn("`real/strategy_regime.py`", architecture)
        self.assertIn("`real/strategy_signal_scoring.py`", architecture)
        self.assertIn("`real/strategy_signaling.py`", architecture)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## ML / Signaling Foundation v1 (v1.0.45)", real_execution)
        self.assertIn("`snapshot.status.strategy_signaling`", real_execution)
        self.assertIn("`real_strategy_signal`", real_execution)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("`strategy_signaling.signals[]`", ui_contract)
        self.assertIn("`strategy_signaling.top_signal`", ui_contract)
        self.assertIn("`snapshot.status.strategy_signaling`", ui_contract)
        self.assertIn("panel `Strategy Signaling`", ui_contract)

        ssot = (ROOT / "SSOT.md").read_text(encoding="utf-8")
        self.assertIn("✅ DONE v1.0.45 - ML / Signaling Foundation v1", ssot)
        self.assertIn("## Назначение SSOT v1.0.46", ssot)
        self.assertIn("план 8/8 завершён полностью", ssot)

    def test_latency_final_acceptance_v1046_documented(self):
        architecture = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
        self.assertIn("### Latency / Final Acceptance v1 (v1.0.46)", architecture)
        self.assertIn("`core/health/real_final_acceptance.py`", architecture)
        self.assertIn("`snapshot.status.real_final_acceptance`", architecture)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## Latency / Final Acceptance v1 (v1.0.46)", real_execution)
        self.assertIn("`snapshot.status.real_final_acceptance`", real_execution)
        self.assertIn("serial batching mode", real_execution)
        self.assertIn("explicit cancel/replace mode", real_execution)

        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### REAL Final Acceptance Surface (v1.0.46)", observability)
        self.assertIn("`snapshot.status.real_final_acceptance`", observability)
        self.assertIn("`autonomous_trading_ready`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("`real_final_acceptance.status`", ui_contract)
        self.assertIn("`real_final_acceptance.batching_mode`", ui_contract)
        self.assertIn("`real_final_acceptance.cancel_replace_mode`", ui_contract)
        self.assertIn("panel `REAL Final Acceptance`", ui_contract)

        ssot = (ROOT / "SSOT.md").read_text(encoding="utf-8")
        self.assertIn("## Назначение SSOT v1.0.46", ssot)
        self.assertIn("✅ DONE v1.0.46 - Latency / Final Acceptance v1", ssot)
        self.assertIn("план 8/8 завершён полностью", ssot)

    def test_archive_allocator_final_base_acceptance_v1042_documented(self):
        architecture = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
        self.assertIn("### Active / Archive Split for REAL Strategy State (v1.0.42)", architecture)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("## Archive / Allocator / Final Base Acceptance v1 (v1.0.42)", real_execution)
        self.assertIn("`real_strategy_state`", real_execution)
        self.assertIn("`real_strategy_state_archive`", real_execution)
        self.assertIn("`RESERVE_INSTANCE_STRATEGY_MISMATCH`", real_execution)

        ssot = (ROOT / "SSOT.md").read_text(encoding="utf-8")
        self.assertIn("✅ DONE v1.0.42 - Archive / Allocator / Final Base Acceptance v1", ssot)
        self.assertIn("план 8/8 завершён полностью", ssot)

    def test_market_chart_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Market Chart Surface", observability)
        self.assertIn("`snapshot.status.market_chart_surface`", observability)
        self.assertIn("`points[]`", observability)
        self.assertIn("`sources_checked[]`", observability)
        self.assertIn("empty/stale/degraded banner", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать market chart surface как read-only diagnostics:", ui_contract)
        self.assertIn("`market_chart_surface.status`", ui_contract)
        self.assertIn("`market_chart_surface.points_count`", ui_contract)
        self.assertIn("`market_chart_surface.points[]`", ui_contract)
        self.assertIn("`snapshot_freshness`", ui_contract)
        self.assertIn("`monitoring_state.status`", ui_contract)

    def test_sim_paper_trading_surfaces_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### SIM Paper Trading Surfaces", observability)
        self.assertIn("`snapshot.status.sim_positions_surface`", observability)
        self.assertIn("`snapshot.status.sim_trades_surface`", observability)
        self.assertIn("`snapshot.status.sim_portfolio_surface`", observability)
        self.assertIn("`recent_trades[]`", observability)
        self.assertIn("`activity_state`", observability)
        self.assertIn("`operator_headline`", observability)
        self.assertIn("`operator_summary`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать SIM paper-trading surfaces как read-only diagnostics:", ui_contract)
        self.assertIn("`sim_positions_surface.open_positions_count`", ui_contract)
        self.assertIn("`sim_trades_surface.recent_trades[]`", ui_contract)
        self.assertIn("`sim_portfolio_surface.realized_pnl_closed_total`", ui_contract)
        self.assertIn("`sim_portfolio_surface.activity_state`", ui_contract)
        self.assertIn("`sim_portfolio_surface.operator_headline`", ui_contract)
        self.assertIn("empty/partial/active banners", ui_contract)

    def test_real_operator_cockpit_surfaces_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### REAL Operator Cockpit Surfaces", observability)
        self.assertIn("`snapshot.status.real_positions_surface`", observability)
        self.assertIn("`snapshot.status.real_trades_surface`", observability)
        self.assertIn("`REAL_EXECUTION_REQUESTED`", observability)
        self.assertIn("`REAL_EXECUTION_DECIDED`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать REAL operator cockpit surfaces как read-only diagnostics:", ui_contract)
        self.assertIn("`real_positions_surface.open_positions_count`", ui_contract)
        self.assertIn("`real_trades_surface.recent_trades[]`", ui_contract)
        self.assertIn("`real_trades_surface.trades_count`", ui_contract)
        self.assertIn("REAL operator cockpit", ui_contract)

    def test_real_portfolio_provenance_documented(self):
        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("`portfolio_total_usd_raw`", real_execution)
        self.assertIn("`portfolio_total_usd_display`", real_execution)
        self.assertIn("`fetched_at_utc`", real_execution)
        self.assertIn("`fetch_latency_ms`", real_execution)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("`real_portfolio.portfolio_total_usd_raw`", ui_contract)
        self.assertIn("`real_portfolio.portfolio_total_usd_display`", ui_contract)
        self.assertIn("`real_portfolio.fetched_at_utc`", ui_contract)
        self.assertIn("`real_portfolio.fetch_latency_ms`", ui_contract)

    def test_activity_feed_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Operator Activity Feed Surface", observability)
        self.assertIn("`snapshot.status.activity_feed_surface`", observability)
        self.assertIn("`items[]`", observability)
        self.assertIn("`SYSTEM_BOOT`", observability)
        self.assertIn("`SIM_OBSERVATION`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать operator activity feed surface как read-only diagnostics:", ui_contract)
        self.assertIn("`activity_feed_surface.status`", ui_contract)
        self.assertIn("`activity_feed_surface.items_count`", ui_contract)
        self.assertIn("`activity_feed_surface.items[]`", ui_contract)

    def test_signals_explain_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Signals / Narrative Explain Surface", observability)
        self.assertIn("`snapshot.status.signals_explain_surface`", observability)
        self.assertIn("`market_trend`", observability)
        self.assertIn("`narrative_summary`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать signals / narrative explain surface как read-only diagnostics:", ui_contract)
        self.assertIn("`signals_explain_surface.market_trend`", ui_contract)
        self.assertIn("`signals_explain_surface.narrative_summary`", ui_contract)

    def test_operator_attention_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Operator Attention Surface", observability)
        self.assertIn("`snapshot.status.operator_attention_surface`", observability)
        self.assertIn("`focus_zone: MARKET | SIM | SYSTEM`", observability)
        self.assertIn("`attention_targets[]`", observability)
        self.assertIn("`navigation_hints[]`", observability)
        self.assertIn("`panel_key`", observability)
        self.assertIn("`tab_key`", observability)
        self.assertIn("`tab_name`", observability)
        self.assertIn("`primary_navigation_hint`", observability)
        self.assertIn("`real_operator_gate`", observability)
        self.assertIn("`real_intent_chain`", observability)
        self.assertIn("OPERATOR_HINTS", observability)
        self.assertIn("compact attention-strip / top-banner", observability)
        self.assertIn("auto-select the canonical tab named by `primary_navigation_hint`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать operator attention surface как read-only diagnostics:", ui_contract)
        self.assertIn("`operator_attention_surface.focus_zone`", ui_contract)
        self.assertIn("`operator_attention_surface.attention_targets[]`", ui_contract)
        self.assertIn("`operator_attention_surface.navigation_hints[]`", ui_contract)
        self.assertIn("`operator_attention_surface.navigation_hints[].panel_key`", ui_contract)
        self.assertIn("`operator_attention_surface.navigation_hints[].tab_key`", ui_contract)
        self.assertIn("`operator_attention_surface.navigation_hints[].tab_name`", ui_contract)
        self.assertIn("`operator_attention_surface.primary_navigation_hint`", ui_contract)
        self.assertIn("`operator_attention_surface.primary_navigation_hint.panel_key`", ui_contract)
        self.assertIn("`operator_attention_surface.primary_navigation_hint.tab_key`", ui_contract)
        self.assertIn("`operator_attention_surface.primary_navigation_hint.tab_name`", ui_contract)
        self.assertIn("`real_operator_gate`", ui_contract)
        self.assertIn("`real_intent_chain`", ui_contract)
        self.assertIn("OPERATOR_HINTS", ui_contract)
        self.assertIn("compact attention-strip / top-banner", ui_contract)
        self.assertIn("auto-select the canonical tab named by `operator_attention_surface.primary_navigation_hint`", ui_contract)

    def test_operator_explain_summary_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Operator Explain Summary Surface", observability)
        self.assertIn("`workflow_status: IDLE | INTENT_ACTIVE | READY | BLOCKED | EXECUTION`", observability)
        self.assertIn("`workflow_stage: NONE | INTENT | CONFIRM | GATE | EXECUTION`", observability)
        self.assertIn("`workflow_actions_preview[]`", observability)
        self.assertIn("`workflow_checkpoint`", observability)
        self.assertIn("`workflow_next_action`", observability)
        self.assertIn("`behavior_checkpoint`", observability)
        self.assertIn("`behavior_summary`", observability)
        self.assertIn("`real_execution_attempt`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать operator explain summary surface как read-only diagnostics:", ui_contract)
        self.assertIn("`operator_explain_summary.workflow_status`", ui_contract)
        self.assertIn("`operator_explain_summary.workflow_stage`", ui_contract)
        self.assertIn("`operator_explain_summary.workflow_actions_preview[]`", ui_contract)
        self.assertIn("`operator_explain_summary.workflow_checkpoint`", ui_contract)
        self.assertIn("`operator_explain_summary.workflow_next_action`", ui_contract)
        self.assertIn("`operator_explain_summary.behavior_checkpoint`", ui_contract)
        self.assertIn("`operator_explain_summary.behavior_summary`", ui_contract)
        self.assertIn("real_execution_attempt", ui_contract)
        self.assertIn("explain-first entry digest", ui_contract)
        
    def test_observability_layer_surface_documented(self):
        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("### Centralized Observability Layer Surface", observability)
        self.assertIn("`snapshot.status.observability_layer`", observability)
        self.assertIn("`notifications_count`", observability)
        self.assertIn("`recent_event_types[]`", observability)
        self.assertIn("`notification_history` / `journal_tail`", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("UI также может отображать centralized observability layer surface как read-only diagnostics:", ui_contract)
        self.assertIn("`observability_layer.status`", ui_contract)
        self.assertIn("`observability_layer.recent_notification_codes[]`", ui_contract)
        self.assertIn("`observability_layer.focus_streams[]`", ui_contract)
        self.assertIn("centralized observability digest", ui_contract)

    def test_desktop_shell_finished_ux_documented(self):
        roadmap = (ROOT / "docs" / "PRODUCT_ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("shell-level attention/top-banner UX реально присутствует в desktop shell", roadmap)
        self.assertIn("explain-first landing flow (`attention -> explain summary -> detailed explain`) реально присутствует in desktop shell".replace(" in ", " в "), roadmap)

        observability = (ROOT / "docs" / "OBSERVABILITY_AND_DIAGNOSTICS.md").read_text(encoding="utf-8")
        self.assertIn("desktop shell header/top zone также может отражать shell-level focus", observability)
        self.assertIn("desktop shell `Strategies` tab может использовать `Operator Attention` как shell-level focus bridge", observability)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("desktop shell header/top zone также может отражать shell-level focus", ui_contract)
        self.assertIn("finished desktop-shell UX в рамках 0.8.x", ui_contract)
        self.assertIn("shell-level explain-first focus bridge", ui_contract)

    def test_desktop_shell_stable_refresh_rendering_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("desktop shell refresh/polling loop не должен выполнять destructive repaint toolbar / market strip / text panels", ui_contract)
        self.assertIn("stable snapshot/status content не должен вызывать visible flicker", ui_contract)
        self.assertIn("partial repaint", ui_contract)
        self.assertIn("scroll reset", ui_contract)

    def test_desktop_shell_active_tab_refresh_contract_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("refresh loop должен обновлять только активную вкладку", ui_contract)
        self.assertIn("redraw невидимых вкладок на каждом poll cycle недопустим", ui_contract)
        self.assertIn("смена вкладки должна вызывать только локальный redraw выбранной вкладки", ui_contract)
        self.assertIn("verbose diagnostic shell header", ui_contract)

    def test_real_portfolio_aggregated_balance_badge_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("compact aggregated format `$TOTAL | USDT ... | BTC ... ($...) | BNB ... ($...) | +N ASSETS ($...)`", ui_contract)
        self.assertIn("`USDT` показывается всегда", ui_contract)
        self.assertIn("`BNB` показывается всегда", ui_contract)
        self.assertIn("`BTC` скрывается при нулевом total", ui_contract)
        self.assertIn("`real_portfolio.balances[].usd_value`", ui_contract)
        self.assertIn("`real_portfolio.portfolio_total_usd_display`", ui_contract)
        self.assertIn("compact `balance_summary` projection", ui_contract)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("`usd_value`", real_execution)
        self.assertIn("`portfolio_total_usd_display`", real_execution)
        self.assertIn("compact `balance_summary` projection", real_execution)
        self.assertIn("Desktop top control strip также может рендерить compact aggregated balance UX", real_execution)
        
    def test_canonical_ui_app_entrypoint_snapshot_pump_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("canonical desktop entrypoint `python -m ui.app`", ui_contract)
        self.assertIn("snapshot pump по умолчанию", ui_contract)

        real_execution = (ROOT / "docs" / "REAL_EXECUTION.md").read_text(encoding="utf-8")
        self.assertIn("canonical convenience entrypoint `python -m ui.app`", real_execution)
        self.assertIn("snapshot_loop_ms=2000", real_execution)

    def test_desktop_shell_fixed_top_strip_grouping_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("top toolbar в desktop shell может использовать deterministic fixed grouping", ui_contract)
        self.assertIn("SIM/REAL/SAFE/ARMED/BLOCKERS", ui_contract)
        self.assertIn("TF/MONITOR/SNAPSHOT/REAL/BALANCE", ui_contract)
        self.assertIn("SYMBOL` может быть перенесён в market strip", ui_contract)
        
    def test_desktop_shell_compact_notebook_tabs_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("notebook tab bar в desktop shell может быть compact/dense", ui_contract)
        self.assertIn("selected tab не должен менять геометрию tab bar", ui_contract)
        self.assertIn("expand/push эффекты", ui_contract)
        
    def test_desktop_shell_screen_fit_contract_documented(self):
        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("desktop shell обязан выбирать стартовую geometry в пределах доступного экрана/work area", ui_contract)
        self.assertIn("`1920x1080`", ui_contract)
        self.assertIn("display scale `125%`", ui_contract)
        self.assertIn("горизонтальный overflow badge-strip недопустим", ui_contract)
        
    def test_desktop_shell_theme_contract_documented(self):
        roadmap = (ROOT / "docs" / "PRODUCT_ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("style-contract `Futuristic Mission Control Dashboard (Dark Neon)` формализован и проверяем для text desktop shell", roadmap)
        self.assertIn("chart-first visual priority и operator-first mission-control hierarchy явно закреплены в desktop shell", roadmap)

        ui_contract = (ROOT / "docs" / "UI_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn("style completion для 0.8.x фиксируется как `Futuristic Mission Control Dashboard (Dark Neon)`", ui_contract)
        self.assertIn("theme banner в `Market` tab и явная индикация темы в desktop header", ui_contract)
        self.assertIn("canonical theme tokens для text desktop shell", ui_contract)
        self.assertIn("`BG_DARK`, `PANEL_NEON`, `ACCENT_CYAN`, `OK_GREEN`, `WARN_AMBER`, `BLOCK_RED`", ui_contract)

    def test_architectural_cohesion_rule_documented(self):
        architecture = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
        self.assertIn("### Architectural Cohesion of Files", architecture)
        self.assertIn("держать файлы архитектурно цельными", architecture)
        self.assertIn("god-files", architecture)
        self.assertIn("file-fragmentation", architecture)
        self.assertIn("создание нового пути", architecture)

        governance = (ROOT / "docs" / "GOVERNANCE.md").read_text(encoding="utf-8")
        self.assertIn("### Architectural Cohesion Rule for Code Changes", governance)
        self.assertIn("выносить только **естественные подответственности**", governance)
        self.assertIn("не создавать ни **god-files**, ни **file-fragmentation**", governance)
        self.assertIn("Создание новых путей (директорий / модулей / файлов) **разрешено**", governance)
        self.assertIn("не является гипотезой о несуществующей структуре", governance)

        invariants = (ROOT / "docs" / "INVARIANTS.md").read_text(encoding="utf-8")
        self.assertIn("### Structural Integrity of Modules and Files", invariants)
        self.assertIn("архитектурно цельным", invariants)
        self.assertIn("создание нового пути допускается только", invariants)
        self.assertIn("искусственное дробление", invariants)

        readme = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("**Architectural cohesion over both god-files and file-fragmentation**", readme)
        self.assertIn("**New paths are allowed only when they represent a real architectural responsibility**", readme)

if __name__ == "__main__":
    unittest.main()
