from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.config import ExperimentConfig
from src.metrics.recorder import InvocationRecorder
from src.policies.base import BasePolicy, DecisionContext
from src.simulator.environment import SimulatorEnvironment


@dataclass(slots=True)
class SimulationResult:
    invocations: pd.DataFrame
    summary: dict[str, float | int | str]


def run_policy_simulation(
    config: ExperimentConfig,
    policy: BasePolicy,
    schedule_df: pd.DataFrame,
    seed: int,
    scenario_name: str,
) -> SimulationResult:
    environment = SimulatorEnvironment(config=config, seed=seed)
    recorder = InvocationRecorder()
    last_remote_arrival_ms: float | None = None

    for row in schedule_df.itertuples(index=False):
        truth = environment.sample_invocation_truth(
            arrival_time_ms=int(row.arrival_time_ms),
            last_remote_arrival_ms=last_remote_arrival_ms,
        )
        context = DecisionContext(
            arrival_time_ms=int(row.arrival_time_ms),
            observed_network_delay_ms=truth.network_delay_ms,
            idle_gap_ms=truth.idle_gap_ms,
            expected_local_latency_ms=config.local.latency_ms,
        )
        decision = policy.decide(context)
        if decision.action == "offload":
            chosen_latency_ms = truth.actual_remote_latency_ms
            last_remote_arrival_ms = float(row.arrival_time_ms)
        else:
            chosen_latency_ms = truth.actual_local_latency_ms

        recorder.record(
            invocation_id=int(row.invocation_id),
            schedule_type=str(row.schedule_type),
            scenario_name=scenario_name,
            seed=seed,
            policy_name=policy.policy_name,
            arrival_time_ms=int(row.arrival_time_ms),
            idle_gap_ms=truth.idle_gap_ms,
            decision=decision.action,
            estimated_remote_latency_ms=decision.estimated_remote_latency_ms,
            estimated_network_delay_ms=decision.estimated_network_delay_ms,
            predicted_cold_probability=decision.predicted_cold_probability,
            low_support_estimate=decision.low_support_estimate,
            was_exploration=decision.was_exploration,
            exploration_mode=decision.exploration_mode,
            idle_gap_bin=decision.idle_gap_bin,
            bin_support_before=decision.bin_support_before,
            observed_network_delay_ms=truth.network_delay_ms,
            actual_local_latency_ms=truth.actual_local_latency_ms,
            actual_remote_latency_ms=truth.actual_remote_latency_ms,
            chosen_latency_ms=chosen_latency_ms,
            was_cold=truth.was_cold,
            hidden_cold_probability=truth.hidden_cold_probability,
        )

        policy.update(
            context=context,
            decision=decision,
            actual_remote_latency_ms=truth.actual_remote_latency_ms,
            actual_local_latency_ms=truth.actual_local_latency_ms,
            was_cold=truth.was_cold,
        )

    df = recorder.to_frame()
    return SimulationResult(invocations=df, summary=recorder.summarize())
