from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.analysis.plots import plot_bad_decisions, plot_p95_p99
from src.config import load_config
from src.metrics.aggregate import aggregate_summary
from src.runner import run_single_experiment


def run_batch(base_config_path: str, scenario_paths: list[str] | None = None, full_output: bool = False) -> Path:
    scenario_files = (
        [Path(path) for path in scenario_paths]
        if scenario_paths
        else sorted(Path("configs/scenarios").glob("*.yaml"))
    )
    batch_root = Path("outputs/runs") / f"batch_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}"
    batch_root.mkdir(parents=True, exist_ok=False)
    print(f"[batch] output={batch_root}")

    summary_frames: list[pd.DataFrame] = []
    run_dirs: list[str] = []
    for scenario_file in scenario_files:
        config = load_config(base_config_path, scenario_file)
        scenario_dir = batch_root / config.experiment_name
        scenario_dir.mkdir(parents=True, exist_ok=True)
        print(f"[batch] scenario={config.experiment_name} seeds={config.seeds}")
        for seed in config.seeds:
            run_dir = scenario_dir / f"seed_{seed}"
            artifacts = run_single_experiment(
                config=config,
                seed=seed,
                output_dir=run_dir,
                verbose=True,
                full_output=full_output,
            )
            summary_frames.append(artifacts.summary_df)
            run_dirs.append(str(artifacts.output_dir))

    combined_summary = pd.concat(summary_frames, ignore_index=True)
    combined_summary.to_csv(batch_root / "summary_all.csv", index=False, float_format="%.4f")
    aggregate = aggregate_summary(combined_summary)
    aggregate.to_csv(batch_root / "aggregate_summary.csv", index=False, float_format="%.4f")
    plot_p95_p99(aggregate.rename(columns={"policy_name": "policy_name"}), batch_root / "aggregate_p95_p99.png")
    plot_bad_decisions(aggregate.fillna(0), batch_root / "aggregate_bad_decisions.png")
    (batch_root / "runs.txt").write_text("\n".join(run_dirs), encoding="utf-8")
    print("[batch] wrote summary_all.csv, aggregate_summary.csv, aggregate plots, and runs.txt")
    return batch_root
