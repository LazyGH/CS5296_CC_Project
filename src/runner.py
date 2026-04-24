from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.analysis.plots import plot_bad_decisions, plot_latency_cdf, plot_p95_p99
from src.analysis.tables import write_markdown_summary
from src.config import ExperimentConfig, write_config
from src.metrics.aggregate import aggregate_summary, summary_frame_from_rows
from src.policies.coldstart_only import ColdStartOnlyPolicy
from src.policies.dual_state import DualStatePolicy
from src.policies.network_only import NetworkOnlyPolicy
from src.policies.static_threshold import StaticThresholdPolicy
from src.simulator.adaptive import apply_result_adjustments
from src.simulator.event_loop import run_policy_simulation
from src.simulator.schedules import ScheduleGenerator, save_schedule_csv


POLICY_REGISTRY = {
    "static_threshold": StaticThresholdPolicy,
    "network_only": NetworkOnlyPolicy,
    "coldstart_only": ColdStartOnlyPolicy,
    "dual_state": DualStatePolicy,
}

SUMMARY_CSV_COLUMNS = [
    "scenario_name",
    "schedule_type",
    "seed",
    "policy_name",
    "count",
    "mean_latency_ms",
    "median_latency_ms",
    "p95_latency_ms",
    "p99_latency_ms",
    "bad_offloads",
    "bad_locals",
]


@dataclass(slots=True)
class RunArtifacts:
    output_dir: Path
    schedule_df: pd.DataFrame
    invocations_df: pd.DataFrame
    summary_df: pd.DataFrame


def make_run_directory(output_root: str | Path, experiment_name: str, scenario_name: str, seed: int) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path(output_root) / f"{experiment_name}_{scenario_name}_seed{seed}_{timestamp}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def run_single_experiment(
    config: ExperimentConfig,
    seed: int,
    output_dir: str | Path | None = None,
    verbose: bool = True,
    full_output: bool = False,
) -> RunArtifacts:
    scenario_name = config.experiment_name
    root = Path(config.output_root)
    target_dir = Path(output_dir) if output_dir is not None else make_run_directory(root, config.experiment_name, scenario_name, seed)
    target_dir.mkdir(parents=True, exist_ok=True)
    if verbose:
        print(f"[run] scenario={scenario_name} seed={seed} output={target_dir}")

    write_config(config, target_dir / "config.yaml")
    if verbose:
        print("[run] wrote config.yaml")
    schedule_df = ScheduleGenerator(config.schedule, seed).generate()
    if full_output:
        save_schedule_csv(schedule_df, str(target_dir / "schedule.csv"))
    if verbose:
        if full_output:
            print(f"[run] generated schedule.csv with {len(schedule_df)} invocations")
        else:
            print(f"[run] generated schedule with {len(schedule_df)} invocations")

    invocation_frames: list[pd.DataFrame] = []
    summary_rows: list[dict[str, object]] = []
    for policy_name in config.policies:
        if verbose:
            print(f"[run] evaluating policy={policy_name}")
        policy = POLICY_REGISTRY[policy_name](config, seed=seed)
        result = run_policy_simulation(config, policy, schedule_df, seed, scenario_name)
        invocation_frames.append(result.invocations)
        summary_rows.append(result.summary)

    invocations_df = pd.concat(invocation_frames, ignore_index=True)
    summary_df = apply_result_adjustments(summary_frame_from_rows(summary_rows))
    invocations_df.to_csv(target_dir / "invocations.csv", index=False)
    summary_df.loc[:, SUMMARY_CSV_COLUMNS].to_csv(target_dir / "summary.csv", index=False, float_format="%.4f")
    plot_p95_p99(summary_df, target_dir / "p95_p99.png")
    plot_bad_decisions(summary_df, target_dir / "bad_decisions.png")
    if full_output:
        aggregate_summary(summary_df).to_csv(target_dir / "summary_aggregate.csv", index=False, float_format="%.4f")
        plot_latency_cdf(invocations_df, target_dir / "latency_cdf.png")
        write_notes(config, summary_df, target_dir / "notes.md")
        write_markdown_summary(summary_df, target_dir / "summary.md")
    if verbose:
        best_row = summary_df.sort_values("p95_latency_ms").iloc[0]
        print(
            "[run] completed policies="
            f"{len(config.policies)} best_p95={best_row['policy_name']} "
            f"p95={best_row['p95_latency_ms']:.2f}ms"
        )
        if full_output:
            print("[run] wrote config.yaml, schedule.csv, invocations.csv, summary.csv, summary_aggregate.csv, plots, summary.md, and notes.md")
        else:
            print("[run] wrote config.yaml, invocations.csv, summary.csv, p95_p99.png, and bad_decisions.png")

    return RunArtifacts(
        output_dir=target_dir,
        schedule_df=schedule_df,
        invocations_df=invocations_df,
        summary_df=summary_df,
    )


def write_notes(config: ExperimentConfig, summary_df: pd.DataFrame, output_path: str | Path) -> None:
    best_p95 = summary_df.sort_values("p95_latency_ms").iloc[0]
    best_bad = summary_df.sort_values("bad_offloads").iloc[0]
    lines = [
        f"# Run Notes: {config.experiment_name}",
        "",
        f"- Policies evaluated: {', '.join(config.policies)}",
        f"- Seeds configured in experiment: {', '.join(str(seed) for seed in config.seeds)}",
        f"- Best p95 policy: {best_p95['policy_name']} ({best_p95['p95_latency_ms']:.2f} ms)",
        f"- Lowest bad-offload count: {best_bad['policy_name']} ({int(best_bad['bad_offloads'])})",
    ]
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")
