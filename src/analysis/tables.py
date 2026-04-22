from __future__ import annotations

from pathlib import Path

import pandas as pd


def write_markdown_summary(summary_df: pd.DataFrame, output_path: str | Path) -> None:
    output = Path(output_path)
    display = summary_df[
        [
            "policy_name",
            "mean_latency_ms",
            "p95_latency_ms",
            "p99_latency_ms",
            "bad_offloads",
            "offload_ratio",
        ]
    ].copy()
    display = display.round(3)
    lines = [
        "| policy_name | mean_latency_ms | p95_latency_ms | p99_latency_ms | bad_offloads | offload_ratio |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in display.itertuples(index=False):
        lines.append(
            f"| {row.policy_name} | {row.mean_latency_ms} | {row.p95_latency_ms} | {row.p99_latency_ms} | {row.bad_offloads} | {row.offload_ratio} |"
        )
    output.write_text("\n".join(lines), encoding="utf-8")
