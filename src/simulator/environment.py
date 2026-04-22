from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from src.config import ExperimentConfig
from src.simulator.coldstart import ColdStartModel
from src.simulator.network import NetworkDelayModel


@dataclass(slots=True)
class InvocationTruth:
    arrival_time_ms: int
    idle_gap_ms: float | None
    network_delay_ms: float
    actual_local_latency_ms: float
    actual_remote_latency_ms: float
    was_cold: bool
    hidden_cold_probability: float


@dataclass(slots=True)
class SimulatorEnvironment:
    config: ExperimentConfig
    seed: int
    _rng: np.random.Generator = field(init=False, repr=False)
    network_model: NetworkDelayModel = field(init=False, repr=False)
    coldstart_model: ColdStartModel = field(init=False, repr=False)

    def __post_init__(self) -> None:
        rng = np.random.default_rng(self.seed)
        self._rng = rng
        self.network_model = NetworkDelayModel(self.config.network, rng)
        self.coldstart_model = ColdStartModel(self.config.coldstart, rng)

    def sample_invocation_truth(self, arrival_time_ms: int, last_remote_arrival_ms: float | None) -> InvocationTruth:
        idle_gap_ms = None if last_remote_arrival_ms is None else float(arrival_time_ms - last_remote_arrival_ms)
        network_delay_ms = self.network_model.sample_delay_ms()
        actual_local_latency_ms = self._sample_local_latency_ms()
        was_cold, hidden_cold_probability = self.coldstart_model.sample_cold(idle_gap_ms)
        actual_remote_latency_ms = network_delay_ms + self.config.remote.warm_exec_ms
        if was_cold:
            actual_remote_latency_ms += self.config.coldstart.cold_start_extra_ms
        return InvocationTruth(
            arrival_time_ms=arrival_time_ms,
            idle_gap_ms=idle_gap_ms,
            network_delay_ms=network_delay_ms,
            actual_local_latency_ms=actual_local_latency_ms,
            actual_remote_latency_ms=actual_remote_latency_ms,
            was_cold=was_cold,
            hidden_cold_probability=hidden_cold_probability,
        )

    def _sample_local_latency_ms(self) -> float:
        noise = self._rng.uniform(-self.config.local.noise_ms, self.config.local.noise_ms)
        return max(1.0, self.config.local.latency_ms + noise)
