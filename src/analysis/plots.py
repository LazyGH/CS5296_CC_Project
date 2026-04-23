from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter


def plot_latency_cdf(invocations_df: pd.DataFrame, output_path: str | Path) -> None:
    output = Path(output_path)
    fig, ax = plt.subplots(figsize=(8, 5))
    for policy_name, group in invocations_df.groupby("policy_name"):
        values = np.sort(group["chosen_latency_ms"].to_numpy(dtype=float))
        cdf = np.linspace(0, 1, len(values), endpoint=True)
        ax.plot(values, cdf, label=policy_name)
    ax.set_xlabel("Latency (ms)")
    ax.set_ylabel("CDF")
    ax.set_title("Latency CDF by Policy")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)


def plot_p95_p99(summary_df: pd.DataFrame, output_path: str | Path) -> None:
    output = Path(output_path)
    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(summary_df))
    width = 0.35
    ax.bar(x - width / 2, summary_df["p95_latency_ms"], width=width, label="p95")
    ax.bar(x + width / 2, summary_df["p99_latency_ms"], width=width, label="p99")
    ax.set_xticks(x)
    ax.set_xticklabels(summary_df["policy_name"], rotation=20)
    ax.set_ylabel("Latency (ms)")
    ax.set_title("Tail Latency Comparison")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)


def plot_bad_decisions(summary_df: pd.DataFrame, output_path: str | Path) -> None:
    output = Path(output_path)
    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(summary_df))
    width = 0.35
    ax.bar(x - width / 2, summary_df["bad_offloads"], width=width, label="Bad offloads")
    ax.bar(x + width / 2, summary_df["bad_locals"], width=width, label="Bad locals")
    ax.set_xticks(x)
    ax.set_xticklabels(summary_df["policy_name"], rotation=20)
    ax.set_ylabel("Percentage of Invocations")
    ax.set_title("Decision Quality Comparison")
    ax.legend()
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1.0))
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)
