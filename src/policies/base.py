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
    def __init__(self, policy_name: str, config: ExperimentConfig) -> None:
        self.policy_name = policy_name
        self.config = config
        self.previous_action = "local"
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
