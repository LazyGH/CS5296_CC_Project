from __future__ import annotations

from src.policies.base import BasePolicy, DecisionContext, PolicyDecision


class DualStatePolicy(BasePolicy):
    def __init__(self, config) -> None:
        super().__init__("dual_state", config)

    def decide(self, context: DecisionContext) -> PolicyDecision:
        ema, jitter = self.network_predictor.preview(context.observed_network_delay_ms)
        cold_probability, _, low_support = self.cold_estimator.estimate(context.idle_gap_ms)
        estimated_remote = (
            ema
            + self.config.policy.jitter_penalty_lambda * jitter
            + self.config.remote.warm_exec_ms
            + cold_probability * self.config.coldstart.cold_start_extra_ms
        )
        action = self._choose_action(estimated_remote, context.expected_local_latency_ms)
        return PolicyDecision(
            action=action,
            estimated_remote_latency_ms=estimated_remote,
            estimated_network_delay_ms=ema,
            predicted_cold_probability=cold_probability,
            low_support_estimate=low_support,
        )
