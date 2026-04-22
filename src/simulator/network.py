from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from src.config import NetworkConfig


@dataclass(slots=True)
class NetworkDelayModel:
    config: NetworkConfig
    rng: np.random.Generator
    burst_remaining: int = field(default=0, init=False)

    def sample_delay_ms(self) -> float:
        if self.burst_remaining == 0 and self.rng.random() < self.config.burst_probability:
            low, high = self.config.burst_length_range
            self.burst_remaining = int(self.rng.integers(low, high + 1))

        in_burst = self.burst_remaining > 0
        if in_burst:
            self.burst_remaining -= 1

        delay = self.config.base_delay_ms
        delay += max(0.0, float(self.rng.normal(0.0, self.config.jitter_ms)))
        if in_burst:
            delay += self.config.burst_penalty_ms
        if self.rng.random() < self.config.spike_probability:
            delay += self.config.spike_penalty_ms
        if self.rng.random() < self.config.packet_loss_probability:
            delay += self.config.retry_penalty_ms
        return max(0.0, delay)
