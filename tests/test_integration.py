from __future__ import annotations

from pathlib import Path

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
    assert (output_dir / "schedule.csv").exists()
    assert (output_dir / "invocations.csv").exists()
    assert (output_dir / "summary.csv").exists()
    assert (output_dir / "latency_cdf.png").exists()
