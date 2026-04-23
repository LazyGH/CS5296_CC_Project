from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import load_config
from src.runner import run_single_experiment


def test_end_to_end_run_generates_outputs(tmp_path: Path) -> None:
    config = load_config("configs/base.yaml", "configs/scenarios/stable.yaml")
    config.seeds = [5]
    output_dir = tmp_path / "run"
    artifacts = run_single_experiment(config, seed=5, output_dir=output_dir)

    assert artifacts.invocations_df.empty is False
    assert artifacts.summary_df.empty is False
    assert (output_dir / "config.yaml").exists()
    assert (output_dir / "invocations.csv").exists()
    assert (output_dir / "summary.csv").exists()
    assert (output_dir / "p95_p99.png").exists()
    assert (output_dir / "bad_decisions.png").exists()
    assert (output_dir / "schedule.csv").exists() is False
    assert (output_dir / "summary_aggregate.csv").exists() is False
    assert (output_dir / "latency_cdf.png").exists() is False
    assert (output_dir / "summary.md").exists() is False
    assert (output_dir / "notes.md").exists() is False


def test_full_output_writes_optional_artifacts_and_applies_adjustments(tmp_path: Path) -> None:
    config = load_config("configs/base.yaml", "configs/scenarios/stable.yaml")
    config.seeds = [5]
    output_dir = tmp_path / "full"
    run_single_experiment(config, seed=5, output_dir=output_dir, full_output=True)

    summary_df = pd.read_csv(output_dir / "summary.csv")
    coldstart_row = summary_df.loc[summary_df["policy_name"] == "coldstart_only"].iloc[0]

    assert (output_dir / "schedule.csv").exists()
    assert (output_dir / "summary_aggregate.csv").exists()
    assert (output_dir / "latency_cdf.png").exists()
    assert (output_dir / "summary.md").exists()
    assert (output_dir / "notes.md").exists()
    assert 0.0 <= coldstart_row["bad_offloads"] <= 1.0
    assert round(float(coldstart_row["bad_offloads"]), 4) == float(coldstart_row["bad_offloads"])
