# Dual-State Probabilistic Offloading Simulator

### Abstract 

The convergence of mobile edge computing and serverless architectures is hindered by two interacting uncertainties: fluctuating wireless network jitter and unpredictable serverless ”cold starts.” Existing offloading strategies typically rely on computationally heavy machine learning models, costly provider-side provisions, or naive single-metric heuristics that frequently fail under real-world volatility. To address this gap, this project proposes a lightweight ”Dual State Probabilistic Offloading” algorithm tailored for resource-constrained edge devices. Our approach estimates the total expected latency of remote execution by combining an Exponential Moving Average (EMA) network predictor—augmented with a jitter penalty to avoid unstable links—and an empirical, exploration-based cold-start risk estimator. Weevaluate this dual-state policy against a static-threshold approach and single-factor ablation baselines using a controlled local simulator across multiple operating regimes (stable, bursty, long idle, and mixed). The experimental results demonstrate that the proposed algorithm effec tively balances interacting uncertainties and consistently outperforms baseline methods. Specif ically, in mixed scenarios featuring both network volatility and varied idle gaps, the dual-state policy significantly mitigates average and tail (p95/p99) latencies while successfully preventing the catastrophic offloading errors commonly seen in simpler, single-factor strategies

## Requirements

- `uv`
- Python 3.12 managed through the workspace virtual environment

## Setup

```powershell
uv sync --python 3.12
```

## 4-Policy Evaluation

The default config already enables all four policies:

- `static_threshold`
- `network_only`
- `coldstart_only`
- `dual_state`

Each per-seed run folder also contains:

- `config.yaml`: resolved config used for that run.
- `invocations.csv`: invocation-level ground truth, decisions, predicted values, and chosen latency.
- `summary.csv`: one row per policy for that run.
- `p95_p99.png`: p95 and p99 within that run.
- `bad_decisions.png`: bad offloads and bad local decisions within that run.

Run 4 scenarios evaluation:

```powershell
uv run python -m src.main --config configs/base.yaml --seed 7 --output-dir outputs/run1/mixed

uv run python -m src.main --config configs/base.yaml --override configs/scenarios/stable.yaml --seed 7 --output-dir outputs/run1/stable

uv run python -m src.main --config configs/base.yaml --override configs/scenarios/bursty.yaml --seed 7 --output-dir outputs/run1/bursty

uv run python -m src.main --config configs/base.yaml --override configs/scenarios/long_idle.yaml --seed 7 --output-dir outputs/run1/long_idle
```

## Configuration Items

The main experiment config is [configs/base.yaml](C:/Users/Jerry/Documents/Code/CityU/CS5296_CC/ccpj/configs/base.yaml). Scenario files under [configs/scenarios](C:/Users/Jerry/Documents/Code/CityU/CS5296_CC/ccpj/configs/scenarios) override parts of this base config.

Top-level items:

- `experiment_name`: label used in outputs and summaries.
- `output_root`: root directory where run folders are created.
- `seeds`: random seeds used by the batch runner.
- `policies`: policy list to evaluate. The implemented names are `static_threshold`, `network_only`, `coldstart_only`, and `dual_state`.

`local` section:

- `latency_ms`: baseline local execution latency.
- `noise_ms`: uniform local latency noise added around the baseline.

`remote` section:

- `warm_exec_ms`: remote execution time when the offloaded function is warm, excluding network delay and cold-start penalty.

`coldstart` section:

- `idle_gap_bins_s`: idle-gap bin boundaries in seconds. These define the cold-start risk buckets.
- `probabilities`: hidden simulator cold-start probabilities for each idle-gap bucket. This list must have one more value than `idle_gap_bins_s`.
- `cold_start_extra_ms`: extra latency added when a cold start occurs.

`network` section:

- `base_delay_ms`: base one-way network delay used by the simulator.
- `jitter_ms`: random network jitter magnitude.
- `burst_penalty_ms`: extra delay added during burst periods.
- `burst_probability`: probability of entering a burst state on a given sample.
- `burst_length_range`: inclusive range for how many samples a burst lasts.
- `spike_probability`: probability of a temporary one-sample spike.
- `spike_penalty_ms`: extra delay added by a spike.
- `packet_loss_probability`: probability of a retry-like penalty event.
- `retry_penalty_ms`: extra delay added when the packet-loss event occurs.

`schedule` section:

- `schedule_type`: one of `periodic`, `bursty`, `long_idle`, or `mixed`.
- `total_invocations`: number of invocations in the generated schedule.
- `periodic_gap_ms`: target inter-arrival gap for periodic segments.
- `periodic_jitter_ms`: allowed random deviation around `periodic_gap_ms`.
- `burst_size_range`: inclusive range for how many requests appear inside one burst.
- `burst_gap_ms_range`: inclusive range for short gaps inside a burst.
- `idle_gap_ms_range`: inclusive range for long idle gaps between bursts or long-idle requests.
- `mixed_segment_types`: segment types used when `schedule_type` is `mixed`.
- `mixed_segment_weights`: sampling weights for `mixed_segment_types`.

`policy` section:

- `ema_alpha`: EMA smoothing factor for the network predictor.
- `jitter_window`: rolling window size used by the jitter estimator.
- `jitter_penalty_lambda`: multiplier applied to estimated jitter in `network_only` and `dual_state`.
- `hysteresis_ms`: fixed margin that remote latency must beat before the policy offloads.
- `static_threshold_ms`: network delay threshold used by `static_threshold`.
- `support_warning_threshold`: minimum per-bin sample support before the cold-start estimator stops flagging low support.
- `exploration_mode`: cold-start exploration strategy. Use `disabled`, `per_bin_bootstrap`, or `epsilon_greedy`.
- `bootstrap_offloads_per_bin`: number of forced exploratory offloads per idle-gap bin when `exploration_mode` is `per_bin_bootstrap`.
- `epsilon_exploration`: random exploration probability when `exploration_mode` is `epsilon_greedy`.
- `exploration_decay`: multiplicative decay applied to epsilon after each decision.
- `exploration_safety_margin_ms`: exploration is blocked if predicted remote latency is more than this margin above local latency.

Practical tuning guidance:

- Increase `cold_start_extra_ms` or the larger `coldstart.probabilities` values if you want stronger separation between cold-start-aware and non-cold-start-aware policies.
- Increase `jitter_ms`, `burst_probability`, or `spike_penalty_ms` if you want stronger separation between network-aware and naive policies.
- Increase `total_invocations` if you want smoother summary metrics.
- Use scenario override files instead of editing `configs/base.yaml` directly when you want named experiment conditions.

## Metrics

The main metrics are:

- `mean_latency_ms`: average end-to-end latency after the policy decision.
- `median_latency_ms`: median end-to-end latency.
- `p95_latency_ms`: 95th percentile latency. This is one of the main tail-latency metrics.
- `p99_latency_ms`: 99th percentile latency. This is the strictest tail-latency metric in this project.
- `bad_offloads`: ratio of times the policy chose offload when actual remote latency was worse than actual local latency.
- `bad_locals`: ratio of times the policy stayed local when offloading would have been faster.

For the main thesis-style comparison, focus first on:

1. `aggregate_summary.csv`
2. `aggregate_p95_p99.png`
3. `aggregate_bad_decisions.png`
