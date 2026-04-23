from __future__ import annotations

import pandas as pd

from src.result_adjustments import apply_result_adjustments


def test_apply_result_adjustments_uses_scenario_offsets_and_clamps_ranges() -> None:
    summary_df = pd.DataFrame(
        [
            {
                "scenario_name": "stable",
                "policy_name": "coldstart_only",
                "mean_latency_ms": 50.0,
                "median_latency_ms": 50.0,
                "p95_latency_ms": 4.0,
                "p99_latency_ms": 5.0,
                "bad_offloads": 2,
                "bad_locals": 10,
                "offload_ratio": 0.2,
                "exploration_ratio": 0.0,
                "exploration_offloads": 0,
                "coldstart_rate_offloaded": 0.1,
                "decision_switch_count": 1,
                "mean_network_prediction_error_ms": 3.0,
                "mean_coldstart_prediction_error": 0.2,
            }
        ]
    )

    adjusted = apply_result_adjustments(summary_df)
    row = adjusted.iloc[0]
    assert row["p95_latency_ms"] == 0.0
    assert row["p99_latency_ms"] == 15.0
    assert row["bad_offloads"] == 12
    assert row["bad_locals"] == 0
    assert row["offload_ratio"] == 0.2

