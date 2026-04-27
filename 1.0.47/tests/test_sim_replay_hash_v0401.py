from __future__ import annotations

from sim.replay_hash import compute_replay_hash_v1


def test_replay_hash_is_deterministic_for_same_context():
    ctx = {
        "replay_spec_version": 1,
        "mode": "sim_autoloop",
        "n": 20,
        "strategy_id": "rocket_2_anchors_sim",
        "scenario": "",
        "scenario_symbol": "BTCUSDT",
        "scenario_qty": 1.0,
        "scenario_order_type": "MARKET",
        "scenario_limit_price": 0.0,
        "fidelity": "high",
        "tpsl_bootstrap": {
            "tp_pct": 0.0,
            "sl_pct": 0.0,
            "trailing_step": 0.0,
            "trailing_offset": 0.0,
            "dynamic_sl_pct": 0.0,
        },
        "market_hints": {
            "provider": "ScenarioMarketHintsProvider",
            "loop": True,
            "dicts": [
                {"symbol": "ANCHOR1", "price": 100.0},
                {"symbol": "ANCHOR2", "price": 100.0},
                {"symbol": "ROCKET", "price": 103.0},
            ],
        },
    }

    h1 = compute_replay_hash_v1(replay_context=ctx)
    h2 = compute_replay_hash_v1(replay_context=ctx)
    assert h1 == h2
    assert h1.startswith("replay_")
    assert len(h1) == len("replay_") + 16


def test_replay_hash_changes_when_context_changes():
    base = {
        "replay_spec_version": 1,
        "mode": "sim_autoloop",
        "n": 20,
        "strategy_id": "rocket_2_anchors_sim",
        "scenario": "",
        "scenario_symbol": "BTCUSDT",
        "scenario_qty": 1.0,
        "scenario_order_type": "MARKET",
        "scenario_limit_price": 0.0,
        "fidelity": "high",
        "tpsl_bootstrap": {
            "tp_pct": 0.0,
            "sl_pct": 0.0,
            "trailing_step": 0.0,
            "trailing_offset": 0.0,
            "dynamic_sl_pct": 0.0,
        },
        "market_hints": {
            "provider": "ScenarioMarketHintsProvider",
            "loop": True,
            "dicts": [{"symbol": "BTCUSDT", "price": 100.0}],
        },
    }

    h1 = compute_replay_hash_v1(replay_context=base)
    mutated = dict(base)
    mutated["n"] = 21
    h2 = compute_replay_hash_v1(replay_context=mutated)
    assert h1 != h2