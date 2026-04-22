from __future__ import annotations

from src.config import load_config
from src.simulator.schedules import ScheduleGenerator


def test_schedule_generation_is_deterministic_for_fixed_seed() -> None:
    config = load_config("configs/base.yaml")
    generator_a = ScheduleGenerator(config.schedule, seed=7)
    generator_b = ScheduleGenerator(config.schedule, seed=7)

    df_a = generator_a.generate()
    df_b = generator_b.generate()

    assert df_a.equals(df_b)


def test_different_schedule_types_produce_different_gap_patterns() -> None:
    periodic = load_config("configs/base.yaml", "configs/scenarios/stable.yaml")
    bursty = load_config("configs/base.yaml", "configs/scenarios/bursty.yaml")

    periodic_df = ScheduleGenerator(periodic.schedule, seed=3).generate()
    bursty_df = ScheduleGenerator(bursty.schedule, seed=3).generate()

    periodic_gaps = periodic_df["arrival_time_ms"].diff().dropna()
    bursty_gaps = bursty_df["arrival_time_ms"].diff().dropna()
    assert periodic_gaps.std() < bursty_gaps.std()
