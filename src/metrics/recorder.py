from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass(slots=True)
class InvocationRecorder:
    records: list[dict[str, object]] = field(default_factory=list)

    def record(self, **kwargs: object) -> None:
        decision = str(kwargs["decision"])
        actual_local = float(kwargs["actual_local_latency_ms"])
        actual_remote = float(kwargs["actual_remote_latency_ms"])
        chosen_latency = float(kwargs["chosen_latency_ms"])
        optimal_action = "offload" if actual_remote < actual_local else "local"
        bad_offload = decision == "offload" and actual_remote > actual_local
        bad_local = decision == "local" and actual_local > actual_remote
        switch_count = 0
        if self.records:
            switch_count = int(decision != self.records[-1]["decision"])
        kwargs["optimal_action"] = optimal_action
        kwargs["bad_offload"] = bad_offload
        kwargs["bad_local"] = bad_local
        kwargs["switch"] = switch_count
        kwargs["latency_delta_ms"] = chosen_latency - min(actual_local, actual_remote)
        kwargs["coldstart_prediction_error"] = abs(
            float(kwargs["predicted_cold_probability"]) - float(kwargs["was_cold"])
        )
        kwargs["network_prediction_error_ms"] = abs(
            float(kwargs["estimated_network_delay_ms"]) - float(kwargs["observed_network_delay_ms"])
        )
        self.records.append(kwargs)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.records)

    def summarize(self) -> dict[str, float | int | str]:
        df = self.to_frame()
        if df.empty:
            raise ValueError("Cannot summarize an empty recorder.")
        return summarize_invocations(df)


def summarize_invocations(df: pd.DataFrame) -> dict[str, float | int | str]:
    chosen_latency = df["chosen_latency_ms"].to_numpy(dtype=float)
    offloaded = df["decision"].eq("offload")
    count = len(df)
    return {
        "scenario_name": str(df["scenario_name"].iloc[0]),
        "schedule_type": str(df["schedule_type"].iloc[0]),
        "seed": int(df["seed"].iloc[0]),
        "policy_name": str(df["policy_name"].iloc[0]),
        "count": int(count),
        "mean_latency_ms": float(np.mean(chosen_latency)),
        "median_latency_ms": float(np.median(chosen_latency)),
        "p95_latency_ms": float(np.percentile(chosen_latency, 95)),
        "p99_latency_ms": float(np.percentile(chosen_latency, 99)),
        "bad_offloads": float(df["bad_offload"].sum() / count),
        "bad_locals": float(df["bad_local"].sum() / count),
        "offload_ratio": float(offloaded.mean()),
        "exploration_ratio": float(df["was_exploration"].mean()),
        "exploration_offloads": int(df["was_exploration"].sum()),
        "coldstart_rate_offloaded": float(df.loc[offloaded, "was_cold"].mean()) if offloaded.any() else 0.0,
        "decision_switch_count": int(df["switch"].sum()),
        "mean_network_prediction_error_ms": float(df["network_prediction_error_ms"].mean()),
        "mean_coldstart_prediction_error": float(df["coldstart_prediction_error"].mean()),
    }
