from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

import numpy as np

from src.config import ColdStartConfig


def gap_to_bin_index(idle_gap_ms: float | None, bins_s: Iterable[float]) -> int:
    if idle_gap_ms is None:
        return len(list(bins_s))
    gap_s = idle_gap_ms / 1000.0
    for index, upper_s in enumerate(bins_s):
        if gap_s < upper_s:
            return index
    return len(list(bins_s))


@dataclass(slots=True)
class ColdStartModel:
    config: ColdStartConfig
    rng: np.random.Generator

    def sample_cold(self, idle_gap_ms: float | None) -> tuple[bool, float]:
        bin_index = gap_to_bin_index(idle_gap_ms, self.config.idle_gap_bins_s)
        probability = self.config.probabilities[bin_index]
        is_cold = bool(self.rng.random() < probability)
        return is_cold, probability


@dataclass(slots=True)
class LaplaceColdStartEstimator:
    bins_s: list[float]
    support_warning_threshold: int = 3
    total_counts: list[int] = field(init=False)
    cold_counts: list[int] = field(init=False)

    def __post_init__(self) -> None:
        size = len(self.bins_s) + 1
        self.total_counts = [0 for _ in range(size)]
        self.cold_counts = [0 for _ in range(size)]

    def estimate(self, idle_gap_ms: float | None) -> tuple[float, int, bool]:
        bin_index = gap_to_bin_index(idle_gap_ms, self.bins_s)
        total = self.total_counts[bin_index]
        cold = self.cold_counts[bin_index]
        probability = (cold + 1) / (total + 2)
        low_support = total < self.support_warning_threshold
        return probability, bin_index, low_support

    def get_total_count(self, bin_id: int) -> int:
        return self.total_counts[bin_id]

    def get_cold_count(self, bin_id: int) -> int:
        return self.cold_counts[bin_id]

    def get_support(self, bin_id: int) -> int:
        return self.get_total_count(bin_id)

    def update(self, idle_gap_ms: float | None, was_cold: bool) -> None:
        bin_index = gap_to_bin_index(idle_gap_ms, self.bins_s)
        self.total_counts[bin_index] += 1
        self.cold_counts[bin_index] += int(was_cold)
