import unittest

from sim.engine import run_strategy_sandbox, simulate_execution_from_proposals, SimExecutionState, bootstrap_tpsl


class TestSimEngineStrategySandboxV031(unittest.TestCase):
    def test_noop_emits_no_events(self):
        evs = run_strategy_sandbox(now_utc="2026-02-15T00:00:00+00:00", strategy_id="noop")
        self.assertEqual(evs, [])

    def test_heartbeat_emits_two_events_open_close(self):
        evs = run_strategy_sandbox(now_utc="2026-02-15T00:00:00+00:00", strategy_id="heartbeat")
        self.assertEqual(len(evs), 2)
        self.assertEqual(evs[0].type, "SIM_STRATEGY_PROPOSAL")
        self.assertEqual(evs[1].type, "SIM_STRATEGY_PROPOSAL")
        self.assertEqual(evs[0].source, "SIM")
        self.assertEqual(evs[1].source, "SIM")
        self.assertEqual((evs[0].payload or {}).get("action"), "SIM_OPEN")
        self.assertEqual((evs[1].payload or {}).get("action"), "SIM_CLOSE")

    def test_executor_market_creates_order_execution_and_position(self):
        # Use heartbeat proposals (SIM_OPEN then SIM_CLOSE)
        proposals = run_strategy_sandbox(now_utc="2026-02-15T00:00:00+00:00", strategy_id="heartbeat")

        obs = {
            "payload_version": 2,
            "snapshot_state": "NO_SNAPSHOT",
            "events_seen": 0,
            "ts_observed_utc": "2026-02-15T00:00:00+00:00",
            "symbol": "BTCUSDT",
            "price": 100.0,
        }

        evs = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:00+00:00", sim_observation=obs, proposal_events=list(proposals))
        types = [e.type for e in evs]

        self.assertIn("SIM_ORDER", types)
        self.assertIn("SIM_EXECUTION", types)
        self.assertIn("SIM_POSITION", types)

    def test_executor_limit_open_or_fill_is_deterministic(self):
        from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId

        # Craft a single LIMIT BUY proposal via a proposal event
        p = Event(
            ts_utc="2026-02-15T00:00:00+00:00",
            type=EventType.SIM_STRATEGY_PROPOSAL.value,
            reason_code=SimStrategyProposalReasonCode.SIM_STRATEGY_PROPOSED.value,
            source="SIM",
            correlation_id=SystemCorrelationId.CID_SIM_STRATEGY.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "strategy_id": "test",
                "strategy_title": "test",
                "symbol": "BTCUSDT",
                "action": "SIM_OPEN",
                "proposal_payload": {"order_type": "LIMIT", "limit_price": 100.0, "qty": 1.0},
                "ts_proposal_utc": "2026-02-15T00:00:00+00:00",
            },
        )

        # price above limit => OPEN (not filled)
        obs1 = {
            "payload_version": 2,
            "snapshot_state": "NO_SNAPSHOT",
            "events_seen": 0,
            "ts_observed_utc": "2026-02-15T00:00:00+00:00",
            "price": 101.0,
        }
        evs1 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:00+00:00", sim_observation=obs1, proposal_events=[p])
        self.assertTrue(any(e.type == "SIM_ORDER" and (e.payload or {}).get("status") == "OPEN" for e in evs1))

        # price at/below limit => FILLED
        obs2 = dict(obs1)
        obs2["price"] = 100.0
        evs2 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:00+00:00", sim_observation=obs2, proposal_events=[p])
        self.assertTrue(any(e.type == "SIM_ORDER" and (e.payload or {}).get("status") == "FILLED" for e in evs2))
        self.assertTrue(any(e.type == "SIM_EXECUTION" for e in evs2))

    def test_executor_accepts_buy_close_actions(self):
        from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId

        buy = Event(
            ts_utc="2026-02-15T00:00:00+00:00",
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
                "ts_proposal_utc": "2026-02-15T00:00:00+00:00",
            },
        )
        close = Event(
            ts_utc="2026-02-15T00:00:00+00:00",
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
                "action": "CLOSE",
                "proposal_payload": {"order_type": "MARKET", "qty": 1.0},
                "ts_proposal_utc": "2026-02-15T00:00:00+00:00",
            },
        )

        obs = {
            "payload_version": 2,
            "snapshot_state": "NO_SNAPSHOT",
            "events_seen": 0,
            "ts_observed_utc": "2026-02-15T00:00:00+00:00",
            "price": 100.0,
        }

        evs = simulate_execution_from_proposals(
            now_utc="2026-02-15T00:00:00+00:00",
            sim_observation=obs,
            proposal_events=[buy, close],
        )
        self.assertTrue(any(e.type == "SIM_EXECUTION" for e in evs))
        self.assertTrue(any(e.type == "SIM_POSITION" and (e.payload or {}).get("state") == "CLOSED" for e in evs))

    def test_executor_panic_sell_rejected_when_no_position(self):
        from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId

        panic = Event(
            ts_utc="2026-02-15T00:00:00+00:00",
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
                "action": "PANIC_SELL",
                "proposal_payload": {"order_type": "MARKET", "qty": 0.0},
                "ts_proposal_utc": "2026-02-15T00:00:00+00:00",
            },
        )

        obs = {
            "payload_version": 2,
            "snapshot_state": "NO_SNAPSHOT",
            "events_seen": 0,
            "ts_observed_utc": "2026-02-15T00:00:00+00:00",
            "price": 100.0,
        }

        evs = simulate_execution_from_proposals(
            now_utc="2026-02-15T00:00:00+00:00",
            sim_observation=obs,
            proposal_events=[panic],
        )
        self.assertTrue(any(e.type == "SIM_ORDER" and (e.payload or {}).get("status") == "REJECTED" for e in evs))
        self.assertTrue(any(e.type == "SIM_ORDER" and e.why_not == "NO_POSITION" for e in evs))
        self.assertFalse(any(e.type == "SIM_EXECUTION" for e in evs))


    def test_tpsl_take_profit_closes_position_across_ticks(self):
        from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId

        st = SimExecutionState()

        buy = Event(
            ts_utc="2026-02-15T00:00:00+00:00",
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
                "proposal_payload": {"order_type": "MARKET", "qty": 1.0, "tp_price": 105.0, "sl_price": 95.0},
                "ts_proposal_utc": "2026-02-15T00:00:00+00:00",
            },
        )

        obs1 = {"payload_version": 2, "snapshot_state": "NO_SNAPSHOT", "events_seen": 0, "ts_observed_utc": "2026-02-15T00:00:00+00:00", "price": 100.0}
        evs1 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:00+00:00", sim_observation=obs1, proposal_events=[buy], state=st)
        self.assertTrue(any(e.type == "SIM_POSITION" and (e.payload or {}).get("state") == "OPEN" for e in evs1))

        # Next tick: price hits TP, no proposals, TPSL should close.
        obs2 = {"payload_version": 2, "snapshot_state": "NO_SNAPSHOT", "events_seen": 0, "ts_observed_utc": "2026-02-15T00:00:01+00:00", "price": 105.0}
        evs2 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:01+00:00", sim_observation=obs2, proposal_events=[], state=st)
        self.assertTrue(any(e.type == "SIM_ORDER" and (e.payload or {}).get("trigger") == "TP" for e in evs2))
        self.assertTrue(any(e.type == "SIM_POSITION" and (e.payload or {}).get("state") == "CLOSED" for e in evs2))

    def test_tpsl_dynamic_and_trailing_updates_sl_and_can_trigger(self):
        from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId

        st = SimExecutionState()

        buy = Event(
            ts_utc="2026-02-15T00:00:00+00:00",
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
                "proposal_payload": {
                    "order_type": "MARKET",
                    "qty": 1.0,
                    "sl_price": 90.0,
                    "trailing_step": 1.0,
                    "trailing_offset": 1.0,
                    "dynamic_sl_pct": 0.05,
                },
                "ts_proposal_utc": "2026-02-15T00:00:00+00:00",
            },
        )

        # Entry
        obs1 = {"payload_version": 2, "snapshot_state": "NO_SNAPSHOT", "events_seen": 0, "ts_observed_utc": "2026-02-15T00:00:00+00:00", "price": 100.0}
        simulate_execution_from_proposals(now_utc="2026-02-15T00:00:00+00:00", sim_observation=obs1, proposal_events=[buy], state=st)

        # Price up: SL should tighten (dynamic + trailing), no close.
        obs2 = {"payload_version": 2, "snapshot_state": "NO_SNAPSHOT", "events_seen": 0, "ts_observed_utc": "2026-02-15T00:00:01+00:00", "price": 110.0}
        evs2 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:01+00:00", sim_observation=obs2, proposal_events=[], state=st)
        self.assertFalse(any(e.type == "SIM_POSITION" and (e.payload or {}).get("state") == "CLOSED" for e in evs2))

        # Price drops below tightened SL => SL trigger should close.
        # We don't assert exact SL value; we assert closure by SL trigger.
        obs3 = {"payload_version": 2, "snapshot_state": "NO_SNAPSHOT", "events_seen": 0, "ts_observed_utc": "2026-02-15T00:00:02+00:00", "price": 100.0}
        evs3 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:02+00:00", sim_observation=obs3, proposal_events=[], state=st)
        self.assertTrue(any(e.type == "SIM_ORDER" and (e.payload or {}).get("trigger") == "SL" for e in evs3))
        self.assertTrue(any(e.type == "SIM_POSITION" and (e.payload or {}).get("state") == "CLOSED" for e in evs3))


    def test_tpsl_bootstrap_attaches_tp_sl_and_tp_can_trigger(self):
        from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId

        st = SimExecutionState()

        buy = Event(
            ts_utc="2026-02-15T00:00:00+00:00",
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
                "ts_proposal_utc": "2026-02-15T00:00:00+00:00",
            },
        )

        # Entry at 100
        obs1 = {"payload_version": 2, "snapshot_state": "NO_SNAPSHOT", "events_seen": 0, "ts_observed_utc": "2026-02-15T00:00:00+00:00", "price": 100.0}
        evs1 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:00+00:00", sim_observation=obs1, proposal_events=[buy], state=st)
        self.assertTrue(any(e.type == "SIM_POSITION" and (e.payload or {}).get("state") == "OPEN" for e in evs1))

        # Bootstrap TP=+5%, SL=-5% from entry
        bootstrap_tpsl(st, entry_price=float(st.pos_avg), tp_pct=0.05, sl_pct=0.05)
        self.assertIsNotNone(st.tp_price)
        self.assertIsNotNone(st.sl_price)

        # Next tick hits TP => closes
        obs2 = {"payload_version": 2, "snapshot_state": "NO_SNAPSHOT", "events_seen": 0, "ts_observed_utc": "2026-02-15T00:00:01+00:00", "price": float(st.tp_price)}
        evs2 = simulate_execution_from_proposals(now_utc="2026-02-15T00:00:01+00:00", sim_observation=obs2, proposal_events=[], state=st)
        self.assertTrue(any(e.type == "SIM_ORDER" and (e.payload or {}).get("trigger") == "TP" for e in evs2))
        self.assertTrue(any(e.type == "SIM_POSITION" and (e.payload or {}).get("state") == "CLOSED" for e in evs2))