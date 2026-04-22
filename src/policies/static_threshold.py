from __future__ import annotations

from src.policies.base import BasePolicy, DecisionContext, PolicyDecision


class StaticThresholdPolicy(BasePolicy):
    def __init__(self, config, seed: int = 0) -> None:
        super().__init__("static_threshold", config, seed=seed)

    def decide(self, context: DecisionContext) -> PolicyDecision:
        action = (
            "offload"
            if context.observed_network_delay_ms < self.config.policy.static_threshold_ms
            else "local"
        )
        estimated_remote = context.observed_network_delay_ms + self.config.remote.warm_exec_ms
        return PolicyDecision(
            action=action,
            estimated_remote_latency_ms=estimated_remote,
            estimated_network_delay_ms=context.observed_network_delay_ms,
            predicted_cold_probability=0.0,
            low_support_estimate=False,
        )
