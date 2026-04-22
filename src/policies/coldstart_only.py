from __future__ import annotations

from src.policies.base import BasePolicy, DecisionContext, PolicyDecision


class ColdStartOnlyPolicy(BasePolicy):
    def __init__(self, config, seed: int = 0) -> None:
        super().__init__("coldstart_only", config, seed=seed)

    def decide(self, context: DecisionContext) -> PolicyDecision:
        cold_probability, _, low_support = self.cold_estimator.estimate(context.idle_gap_ms)
        estimated_remote = (
            context.observed_network_delay_ms
            + self.config.remote.warm_exec_ms
            + cold_probability * self.config.coldstart.cold_start_extra_ms
        )
        return self._apply_coldstart_exploration(
            context=context,
            estimated_remote_latency_ms=estimated_remote,
            predicted_cold_probability=cold_probability,
            estimated_network_delay_ms=context.observed_network_delay_ms,
            low_support_estimate=low_support,
        )
