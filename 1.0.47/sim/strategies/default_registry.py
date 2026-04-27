from __future__ import annotations

from .contracts import StrategySpec
from .noop import NoopStrategy
from .heartbeat import HeartbeatStrategy
from .threshold_latency import ThresholdLatencyStrategy
from .threshold_price import ThresholdPriceStrategy
from .rocket_2_anchors_sim import Rocket2AnchorsSimStrategy
from .registry import StrategyRegistry


def build_default_registry_v030() -> StrategyRegistry:
    """Build default Strategy Sandbox registry for v0.3.x."""
    reg = StrategyRegistry()
    reg.register(
        StrategySpec(
            id="noop",
            title="No-op (reference)",
            capabilities=frozenset(),
            factory=NoopStrategy,
        )
    )
    reg.register(
        StrategySpec(
            id="heartbeat",
            title="Heartbeat (deterministic)",
            capabilities=frozenset({"SIM_OPEN", "SIM_CLOSE"}),
            factory=HeartbeatStrategy,
        )
    )
    reg.register(
        StrategySpec(
            id="threshold_latency",
            title="Threshold Latency (deterministic, observation-driven)",
            capabilities=frozenset({"SIM_OPEN", "SIM_CLOSE"}),
            factory=ThresholdLatencyStrategy,
        )
    )
    reg.register(
        StrategySpec(
            id="threshold_price",
            title="Threshold Price (deterministic, observation-driven)",
            capabilities=frozenset({"SIM_OPEN", "SIM_CLOSE"}),
            factory=ThresholdPriceStrategy,
        )
    )
    reg.register(
        StrategySpec(
            id="rocket_2_anchors_sim",
            title="Rocket + 2 Anchors (SIM demo, triple-required)",
            capabilities=frozenset({"SIM_OPEN", "SIM_CLOSE"}),
            factory=Rocket2AnchorsSimStrategy,
        )
    )
    return reg

