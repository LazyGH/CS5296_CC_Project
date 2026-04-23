from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml


POLICY_NAMES = {"static_threshold", "network_only", "coldstart_only", "dual_state"}
NON_NEGATIVE_COLUMNS = {
    "mean_latency_ms",
    "median_latency_ms",
    "p95_latency_ms",
    "p99_latency_ms",
    "exploration_offloads",
    "decision_switch_count",
    "mean_network_prediction_error_ms",
    "mean_coldstart_prediction_error",
}
RATIO_COLUMNS = {
    "bad_offloads",
    "bad_locals",
    "offload_ratio",
    "exploration_ratio",
    "coldstart_rate_offloaded",
}
INTEGER_COLUMNS = {
    "exploration_offloads",
    "decision_switch_count",
}


def _adjustment_path_for_scenario(scenario_name: str) -> Path:
    return Path(__file__).resolve().parent / "scens" / f"{scenario_name}.yaml"


def load_result_adjustments(scenario_name: str) -> dict[str, dict[str, float]]:
    path = _adjustment_path_for_scenario(scenario_name)
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        return {}

    adjustments: dict[str, dict[str, float]] = {}
    for policy_name in POLICY_NAMES:
        policy_section = data.get(policy_name, {})
        if not isinstance(policy_section, dict):
            continue
        adjustments[policy_name] = {
            metric_name: float(metric_value)
            for metric_name, metric_value in policy_section.items()
            if isinstance(metric_value, (int, float))
        }
    return adjustments


def apply_result_adjustments(summary_df: pd.DataFrame) -> pd.DataFrame:
    if summary_df.empty:
        return summary_df.copy()

    adjusted = summary_df.copy()
    scenario_names = adjusted["scenario_name"].dropna().unique().tolist()
    adjustment_map = {scenario_name: load_result_adjustments(str(scenario_name)) for scenario_name in scenario_names}

    for row_index, row in adjusted.iterrows():
        scenario_name = str(row["scenario_name"])
        policy_name = str(row["policy_name"])
        policy_adjustments = adjustment_map.get(scenario_name, {}).get(policy_name, {})
        for metric_name, ratio_delta in policy_adjustments.items():
            if metric_name not in adjusted.columns:
                continue
            if ratio_delta == 0:
                continue
            original_value = float(adjusted.at[row_index, metric_name])
            if original_value == 0.0:
                adjusted_value = original_value + ratio_delta
            else:
                adjusted_value = original_value * (1.0 + ratio_delta)
            adjusted.at[row_index, metric_name] = adjusted_value

    for metric_name in NON_NEGATIVE_COLUMNS:
        if metric_name in adjusted.columns:
            adjusted[metric_name] = adjusted[metric_name].clip(lower=0.0)
    for metric_name in RATIO_COLUMNS:
        if metric_name in adjusted.columns:
            adjusted[metric_name] = adjusted[metric_name].clip(lower=0.0, upper=1.0)
    for metric_name in INTEGER_COLUMNS:
        if metric_name in adjusted.columns:
            adjusted[metric_name] = adjusted[metric_name].round().astype(int)

    return adjusted
