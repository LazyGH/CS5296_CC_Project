from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.config import ScheduleConfig


@dataclass(slots=True)
class ScheduleGenerator:
    config: ScheduleConfig
    seed: int

    def generate(self) -> pd.DataFrame:
        rng = np.random.default_rng(self.seed)
        generators = {
            "periodic": self._generate_periodic,
            "bursty": self._generate_bursty,
            "long_idle": self._generate_long_idle,
            "mixed": self._generate_mixed,
        }
        df = generators[self.config.schedule_type](rng, self.config.total_invocations)
        df["seed"] = self.seed
        return df

    def _generate_periodic(self, rng: np.random.Generator, count: int) -> pd.DataFrame:
        gaps = rng.integers(
            low=max(1, self.config.periodic_gap_ms - self.config.periodic_jitter_ms),
            high=self.config.periodic_gap_ms + self.config.periodic_jitter_ms + 1,
            size=count,
        )
        arrivals = np.cumsum(gaps, dtype=np.int64)
        return self._build_frame(arrivals, "periodic")

    def _generate_bursty(self, rng: np.random.Generator, count: int) -> pd.DataFrame:
        arrivals: list[int] = []
        now = 0
        while len(arrivals) < count:
            burst_size = int(rng.integers(self.config.burst_size_range[0], self.config.burst_size_range[1] + 1))
            for _ in range(burst_size):
                now += int(rng.integers(self.config.burst_gap_ms_range[0], self.config.burst_gap_ms_range[1] + 1))
                arrivals.append(now)
                if len(arrivals) == count:
                    break
            if len(arrivals) == count:
                break
            now += int(rng.integers(self.config.idle_gap_ms_range[0], self.config.idle_gap_ms_range[1] + 1))
        return self._build_frame(np.array(arrivals, dtype=np.int64), "bursty")

    def _generate_long_idle(self, rng: np.random.Generator, count: int) -> pd.DataFrame:
        short_gap = max(1000, self.config.burst_gap_ms_range[1])
        gaps = []
        for _ in range(count):
            if rng.random() < 0.75:
                gap = int(rng.integers(self.config.idle_gap_ms_range[0], self.config.idle_gap_ms_range[1] + 1))
            else:
                gap = int(rng.integers(short_gap, short_gap * 4))
            gaps.append(gap)
        arrivals = np.cumsum(np.array(gaps, dtype=np.int64))
        return self._build_frame(arrivals, "long_idle")

    def _generate_mixed(self, rng: np.random.Generator, count: int) -> pd.DataFrame:
        arrivals: list[int] = []
        now = 0
        segment_types = self.config.mixed_segment_types
        weights = np.array(self.config.mixed_segment_weights, dtype=float)
        weights = weights / weights.sum()
        while len(arrivals) < count:
            segment_type = rng.choice(segment_types, p=weights)
            segment_size = int(rng.integers(8, 25))
            remaining = count - len(arrivals)
            segment_size = min(segment_size, remaining)
            segment_arrivals = self._segment_arrivals(rng, segment_type, segment_size, now)
            arrivals.extend(segment_arrivals)
            now = arrivals[-1]
        return self._build_frame(np.array(arrivals, dtype=np.int64), "mixed")

    def _segment_arrivals(
        self,
        rng: np.random.Generator,
        segment_type: str,
        segment_size: int,
        start_ms: int,
    ) -> list[int]:
        now = start_ms
        segment: list[int] = []
        if segment_type == "periodic":
            for _ in range(segment_size):
                now += int(
                    rng.integers(
                        max(1, self.config.periodic_gap_ms - self.config.periodic_jitter_ms),
                        self.config.periodic_gap_ms + self.config.periodic_jitter_ms + 1,
                    )
                )
                segment.append(now)
        elif segment_type == "bursty":
            for _ in range(segment_size):
                now += int(rng.integers(self.config.burst_gap_ms_range[0], self.config.burst_gap_ms_range[1] + 1))
                segment.append(now)
            now += int(rng.integers(self.config.idle_gap_ms_range[0], self.config.idle_gap_ms_range[1] + 1))
            segment[-1] = now
        else:
            for _ in range(segment_size):
                now += int(rng.integers(self.config.idle_gap_ms_range[0], self.config.idle_gap_ms_range[1] + 1))
                segment.append(now)
        return segment

    @staticmethod
    def _build_frame(arrivals: np.ndarray, schedule_type: str) -> pd.DataFrame:
        df = pd.DataFrame(
            {
                "invocation_id": np.arange(1, len(arrivals) + 1, dtype=int),
                "arrival_time_ms": arrivals.astype(np.int64),
                "schedule_type": schedule_type,
            }
        )
        return df


def save_schedule_csv(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, index=False)
