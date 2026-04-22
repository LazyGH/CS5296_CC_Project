from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass

import numpy as np

from src.config import ExperimentConfig
from src.simulator.coldstart import LaplaceColdStartEstimator


@dataclass(slots=True)
class DecisionContext:
    arrival_time_ms: int
    observed_network_delay_ms: float
    idle_gap_ms: float | None
    expected_local_latency_ms: float


@dataclass(slots=True)
class PolicyDecision:
    action: str
    estimated_remote_latency_ms: float
    estimated_network_delay_ms: float
    predicted_cold_probability: float
    low_support_estimate: bool
    was_exploration: bool = False
    exploration_mode: str = "disabled"
    idle_gap_bin: int = -1
    bin_support_before: int = 0


class NetworkPredictor:
    def __init__(self, alpha: float, window: int) -> None:
        self.alpha = alpha
        self.window = window
        self.ema: float | None = None
        self.history: deque[float] = deque(maxlen=window)

    def preview(self, current_delay_ms: float) -> tuple[float, float]:
        if self.ema is None:
            ema = current_delay_ms
        else:
            ema = self.alpha * current_delay_ms + (1.0 - self.alpha) * self.ema

        history = list(self.history)
        history.append(current_delay_ms)
        jitter = float(np.std(history)) if len(history) > 1 else 0.0
        return ema, jitter

    def update(self, current_delay_ms: float) -> tuple[float, float]:
        ema, jitter = self.preview(current_delay_ms)
        self.ema = ema
        self.history.append(current_delay_ms)
        return ema, jitter


class BasePolicy(ABC):
    def __init__(self, policy_name: str, config: ExperimentConfig, seed: int = 0) -> None:
        self.policy_name = policy_name
        self.config = config
        self.previous_action = "local"
        self.seed = seed
        self.random = np.random.default_rng(seed)
        self.exploration_steps = 0
        self.network_predictor = NetworkPredictor(
            alpha=config.policy.ema_alpha,
            window=config.policy.jitter_window,
        )
        self.cold_estimator = LaplaceColdStartEstimator(
            bins_s=config.coldstart.idle_gap_bins_s,
            support_warning_threshold=config.policy.support_warning_threshold,
        )

    @abstractmethod
    def decide(self, context: DecisionContext) -> PolicyDecision:
        raise NotImplementedError

    def update(
        self,
        context: DecisionContext,
        decision: PolicyDecision,
        actual_remote_latency_ms: float,
        actual_local_latency_ms: float,
        was_cold: bool,
    ) -> None:
        self.network_predictor.update(context.observed_network_delay_ms)
        if decision.action == "offload":
            self.cold_estimator.update(context.idle_gap_ms, was_cold)
        self.previous_action = decision.action

    def _choose_action(self, estimated_remote_latency_ms: float, expected_local_latency_ms: float) -> str:
        margin = self.config.policy.hysteresis_ms
        return "offload" if estimated_remote_latency_ms < (expected_local_latency_ms - margin) else "local"

    def _exploration_allowed(self, estimated_remote_latency_ms: float, expected_local_latency_ms: float) -> bool:
        safety_margin = self.config.policy.exploration_safety_margin_ms
        return estimated_remote_latency_ms <= expected_local_latency_ms + safety_margin

    def _apply_coldstart_exploration(
        self,
        context: DecisionContext,
        estimated_remote_latency_ms: float,
        predicted_cold_probability: float,
        estimated_network_delay_ms: float,
        low_support_estimate: bool,
    ) -> PolicyDecision:
        bin_index = self.cold_estimator.estimate(context.idle_gap_ms)[1]
        support = self.cold_estimator.get_support(bin_index)
        action = self._choose_action(estimated_remote_latency_ms, context.expected_local_latency_ms)
        was_exploration = False
        exploration_mode = "disabled"

        if self._exploration_allowed(estimated_remote_latency_ms, context.expected_local_latency_ms):
            configured_mode = self.config.policy.exploration_mode
            if configured_mode == "per_bin_bootstrap":
                if support < self.config.policy.bootstrap_offloads_per_bin:
                    action = "offload"
                    was_exploration = True
                    exploration_mode = configured_mode
            elif configured_mode == "epsilon_greedy":
                epsilon = self.config.policy.epsilon_exploration * (
                    self.config.policy.exploration_decay ** self.exploration_steps
                )
                if self.random.random() < epsilon:
                    action = "offload"
                    was_exploration = True
                    exploration_mode = configured_mode

        self.exploration_steps += 1
        return PolicyDecision(
            action=action,
            estimated_remote_latency_ms=estimated_remote_latency_ms,
            estimated_network_delay_ms=estimated_network_delay_ms,
            predicted_cold_probability=predicted_cold_probability,
            low_support_estimate=low_support_estimate,
            was_exploration=was_exploration,
            exploration_mode=exploration_mode,
            idle_gap_bin=bin_index,
            bin_support_before=support,
        )
