from __future__ import annotations

from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId
from sim.engine import simulate_execution_from_proposals, SimExecutionState


def _proposal_buy_market(now_utc: str) -> Event:
    return Event(
        ts_utc=now_utc,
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
            "action": "BUY",
            "proposal_payload": {"order_type": "MARKET", "qty": 1.0},
            "ts_proposal_utc": now_utc,
        },
    )


def test_execution_price_is_stable_for_same_replay_hash_even_if_now_utc_changes():
    obs = {"payload_version": 2, "price": 100.0, "symbol": "BTCUSDT"}

    st1 = SimExecutionState()
    out1 = simulate_execution_from_proposals(
        now_utc="2026-01-01T00:00:00+00:00",
        sim_observation=obs,
        proposal_events=[_proposal_buy_market("2026-01-01T00:00:00+00:00")],
        state=st1,
        fidelity="high",
        replay_hash="replay_test_hash",
        tick_index=0,
    )

    st2 = SimExecutionState()
    out2 = simulate_execution_from_proposals(
        now_utc="2026-01-02T00:00:00+00:00",
        sim_observation=obs,
        proposal_events=[_proposal_buy_market("2026-01-02T00:00:00+00:00")],
        state=st2,
        fidelity="high",
        replay_hash="replay_test_hash",
        tick_index=0,
    )

    p1 = [e.payload for e in out1 if e.type == EventType.SIM_EXECUTION.value][0]
    p2 = [e.payload for e in out2 if e.type == EventType.SIM_EXECUTION.value][0]

    assert float(p1["price"]) == float(p2["price"])
    assert str(p1["order_id"]) == str(p2["order_id"])
    assert str(p1["exec_id"]) == str(p2["exec_id"])


def test_regression_gate_same_replay_hash_same_realized_pnl_and_event_type_sequence():
    """
    Regression gate (0.4.x):
    same replay_hash -> same realized_pnl + same event type sequence
    """
    obs = {"payload_version": 2, "price": 100.0, "symbol": "BTCUSDT"}

    out1 = simulate_execution_from_proposals(
        now_utc="2026-01-01T00:00:00+00:00",
        sim_observation=obs,
        proposal_events=[_proposal_buy_market("2026-01-01T00:00:00+00:00")],
        state=SimExecutionState(),
        fidelity="high",
        replay_hash="replay_regression_gate",
        tick_index=0,
    )

    out2 = simulate_execution_from_proposals(
        now_utc="2026-01-02T00:00:00+00:00",
        sim_observation=obs,
        proposal_events=[_proposal_buy_market("2026-01-02T00:00:00+00:00")],
        state=SimExecutionState(),
        fidelity="high",
        replay_hash="replay_regression_gate",
        tick_index=0,
    )

    def realized_pnl(events: list[Event]) -> float:
        pnl = 0.0
        for e in events:
            if e.type == EventType.SIM_EXECUTION.value and isinstance(e.payload, dict):
                v = e.payload.get("realized_pnl")
                if isinstance(v, (int, float)):
                    pnl += float(v)
        return pnl

    seq1 = [e.type for e in out1]
    seq2 = [e.type for e in out2]

    assert realized_pnl(out1) == realized_pnl(out2)
    assert seq1 == seq2
    
    
def test_replay_hash_regression_gate_same_pnl_and_event_types():
    """
    Regression gate:
    same replay_hash -> same realized_pnl + same sequence of event types
    """
    from sim.engine import simulate_execution_from_proposals
    from contracts.events import Event, EventType, SimStrategyProposalReasonCode, SystemCorrelationId

    # Один и тот же BUY MARKET при одинаковом replay_hash должен дать
    # детерминированный результат независимо от now_utc.
    obs = {"payload_version": 2, "price": 100.0, "symbol": "BTCUSDT"}

    buy = Event(
        ts_utc="2026-02-21T00:00:00+00:00",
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
            "action": "BUY",
            "proposal_payload": {"order_type": "MARKET", "qty": 1.0},
            "ts_proposal_utc": "2026-02-21T00:00:00+00:00",
        },
    )

    out1 = simulate_execution_from_proposals(
        now_utc="2026-01-01T00:00:00+00:00",
        sim_observation=obs,
        proposal_events=[buy],
        fidelity="high",
        replay_hash="replay_regression_gate",
        tick_index=0,
    )

    out2 = simulate_execution_from_proposals(
        now_utc="2026-01-02T00:00:00+00:00",
        sim_observation=obs,
        proposal_events=[buy],
        fidelity="high",
        replay_hash="replay_regression_gate",
        tick_index=0,
    )

    def realized_pnl(events):
        # Берём realized_pnl из SIM_EXECUTION (если несколько — суммируем)
        pnl = 0.0
        for e in events:
            if e.type == EventType.SIM_EXECUTION.value:
                v = e.payload.get("realized_pnl")
                if isinstance(v, (int, float)):
                    pnl += float(v)
        return pnl

    seq1 = [e.type for e in out1]
    seq2 = [e.type for e in out2]

    assert realized_pnl(out1) == realized_pnl(out2)
    assert seq1 == seq2