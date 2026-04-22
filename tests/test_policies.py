from __future__ import annotations

from src.config import load_config
from src.policies.base import DecisionContext, PolicyDecision
from src.policies.coldstart_only import ColdStartOnlyPolicy
from src.policies.dual_state import DualStatePolicy
from src.policies.network_only import NetworkOnlyPolicy
from src.policies.static_threshold import StaticThresholdPolicy


def test_static_threshold_policy_offloads_under_threshold() -> None:
    config = load_config("configs/base.yaml")
    policy = StaticThresholdPolicy(config)
    decision = policy.decide(DecisionContext(0, 20.0, None, config.local.latency_ms))
    assert decision.action == "offload"


def test_network_only_policy_prefers_local_when_delay_is_high() -> None:
    config = load_config("configs/base.yaml")
    policy = NetworkOnlyPolicy(config)
    decision = policy.decide(DecisionContext(0, 100.0, None, config.local.latency_ms))
    assert decision.action == "local"


def test_coldstart_only_policy_penalizes_long_idle_gaps() -> None:
    config = load_config("configs/base.yaml", "configs/scenarios/long_idle.yaml")
    config.policy.exploration_mode = "disabled"
    policy = ColdStartOnlyPolicy(config)
    decision = policy.decide(DecisionContext(0, 20.0, 900_000.0, config.local.latency_ms))
    assert decision.predicted_cold_probability == 0.5
    assert decision.action == "local"


def test_dual_state_updates_cold_estimator_after_offload() -> None:
    config = load_config("configs/base.yaml")
    policy = DualStatePolicy(config)
    context = DecisionContext(0, 10.0, 20_000.0, config.local.latency_ms)
    decision = PolicyDecision(
        action="offload",
        estimated_remote_latency_ms=40.0,
        estimated_network_delay_ms=10.0,
        predicted_cold_probability=0.5,
        low_support_estimate=True,
    )
    policy.update(context, decision, actual_remote_latency_ms=50.0, actual_local_latency_ms=80.0, was_cold=True)
    probability, _, _ = policy.cold_estimator.estimate(20_000.0)
    assert probability > 0.5


def test_per_bin_bootstrap_forces_initial_offloads() -> None:
    config = load_config("configs/base.yaml")
    config.policy.exploration_mode = "per_bin_bootstrap"
    config.policy.bootstrap_offloads_per_bin = 2
    policy = ColdStartOnlyPolicy(config)

    context = DecisionContext(0, 40.0, 10_000.0, config.local.latency_ms)
    first = policy.decide(context)
    assert first.action == "offload"
    assert first.was_exploration
    assert first.bin_support_before == 0

    policy.update(context, first, actual_remote_latency_ms=60.0, actual_local_latency_ms=80.0, was_cold=False)
    second = policy.decide(context)
    assert second.action == "offload"
    assert second.was_exploration
    assert second.bin_support_before == 1


def test_epsilon_exploration_can_force_offload_with_fixed_seed() -> None:
    config = load_config("configs/base.yaml")
    config.policy.exploration_mode = "epsilon_greedy"
    config.policy.epsilon_exploration = 1.0
    config.policy.exploration_decay = 1.0
    policy = DualStatePolicy(config, seed=123)

    decision = policy.decide(DecisionContext(0, 60.0, 900_000.0, config.local.latency_ms))
    assert decision.action == "offload"
    assert decision.was_exploration
    assert decision.exploration_mode == "epsilon_greedy"


def test_exploration_disabled_matches_previous_local_behavior() -> None:
    config = load_config("configs/base.yaml")
    config.policy.exploration_mode = "disabled"
    policy = ColdStartOnlyPolicy(config)

    decision = policy.decide(DecisionContext(0, 20.0, 900_000.0, config.local.latency_ms))
    assert decision.action == "local"
    assert decision.was_exploration is False
    assert decision.exploration_mode == "disabled"
