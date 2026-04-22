from __future__ import annotations

from src.policies.base import BasePolicy, DecisionContext, PolicyDecision


class NetworkOnlyPolicy(BasePolicy):
    def __init__(self, config, seed: int = 0) -> None:
        super().__init__("network_only", config, seed=seed)

    def decide(self, context: DecisionContext) -> PolicyDecision:
        ema, jitter = self.network_predictor.preview(context.observed_network_delay_ms)
        estimated_remote = (
            ema
            + self.config.policy.jitter_penalty_lambda * jitter
            + self.config.remote.warm_exec_ms
        )
        action = self._choose_action(estimated_remote, context.expected_local_latency_ms)
        return PolicyDecision(
            action=action,
            estimated_remote_latency_ms=estimated_remote,
            estimated_network_delay_ms=ema,
            predicted_cold_probability=0.0,
            low_support_estimate=False,
        )
