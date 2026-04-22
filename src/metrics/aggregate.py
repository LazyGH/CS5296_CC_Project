from __future__ import annotations

from pathlib import Path

import pandas as pd


def summary_frame_from_rows(rows: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def aggregate_summary(summary_df: pd.DataFrame) -> pd.DataFrame:
    metric_columns = [
        "mean_latency_ms",
        "median_latency_ms",
        "p95_latency_ms",
        "p99_latency_ms",
        "bad_offloads",
        "bad_locals",
        "offload_ratio",
        "exploration_ratio",
        "exploration_offloads",
        "coldstart_rate_offloaded",
        "decision_switch_count",
        "mean_network_prediction_error_ms",
        "mean_coldstart_prediction_error",
    ]
    grouped = summary_df.groupby(["scenario_name", "policy_name"], dropna=False)[metric_columns]
    result = grouped.mean(numeric_only=True).reset_index()
    result["runs"] = summary_df.groupby(["scenario_name", "policy_name"]).size().values
    return result


def load_summary_csvs(summary_paths: list[str | Path]) -> pd.DataFrame:
    frames = [pd.read_csv(path) for path in summary_paths]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
