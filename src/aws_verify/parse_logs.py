from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

REPORT_RE = re.compile(r"REPORT RequestId: .*? Duration: (?P<duration_ms>[\d.]+) ms(?:.*?Init Duration: (?P<init_ms>[\d.]+) ms)?")


def parse_log_events(events: list[dict]) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for event in events:
        message = event.get("message", "").strip()
        if not message:
            continue
        try:
            payload = json.loads(message)
            rows.append(
                {
                    "timestamp_ms": event.get("timestamp"),
                    "invocation_id": payload.get("invocation_id"),
                    "request_id": payload.get("request_id"),
                    "container_id": payload.get("container_id"),
                    "logged_timestamp": payload.get("timestamp"),
                    "init_ts": payload.get("init_ts"),
                    "duration_ms": None,
                    "init_duration_ms": None,
                    "cold_observed": None,
                }
            )
            continue
        except json.JSONDecodeError:
            pass

        report_match = REPORT_RE.search(message)
        if report_match:
            rows.append(
                {
                    "timestamp_ms": event.get("timestamp"),
                    "invocation_id": None,
                    "request_id": None,
                    "container_id": None,
                    "logged_timestamp": None,
                    "init_ts": None,
                    "duration_ms": float(report_match.group("duration_ms")),
                    "init_duration_ms": (
                        float(report_match.group("init_ms")) if report_match.group("init_ms") else 0.0
                    ),
                    "cold_observed": bool(report_match.group("init_ms")),
                }
            )
    return pd.DataFrame(rows)


def summarize_verification(trace_df: pd.DataFrame) -> pd.DataFrame:
    if trace_df.empty:
        return pd.DataFrame(
            [
                {
                    "observations": 0,
                    "cold_reports": 0,
                    "mean_duration_ms": 0.0,
                    "mean_init_duration_ms": 0.0,
                }
            ]
        )
    return pd.DataFrame(
        [
            {
                "observations": int(len(trace_df)),
                "cold_reports": int(trace_df["cold_observed"].fillna(False).sum()),
                "mean_duration_ms": float(trace_df["duration_ms"].fillna(0.0).mean()),
                "mean_init_duration_ms": float(trace_df["init_duration_ms"].fillna(0.0).mean()),
            }
        ]
    )


def write_verification_report(summary_df: pd.DataFrame, output_path: str | Path) -> None:
    summary = summary_df.iloc[0].to_dict()
    lines = [
        "# AWS Verification Summary",
        "",
        f"- Observations: {int(summary['observations'])}",
        f"- Cold-start reports: {int(summary['cold_reports'])}",
        f"- Mean duration: {summary['mean_duration_ms']:.3f} ms",
        f"- Mean init duration: {summary['mean_init_duration_ms']:.3f} ms",
    ]
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")
