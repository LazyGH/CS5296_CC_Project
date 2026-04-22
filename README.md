# Dual-State Probabilistic Offloading Simulator

This repository contains a reproducible local simulator for evaluating edge offloading policies under synthetic invocation schedules. It compares a dual-state policy against three baselines while measuring tail latency and bad decisions.

## Requirements

- PowerShell 7 (`pwsh`)
- `uv`
- Python 3.12 managed through the workspace virtual environment

## Setup

```powershell
uv sync --python 3.12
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

## Full 4-Policy Evaluation

The default config already enables all four policies:

- `static_threshold`
- `network_only`
- `coldstart_only`
- `dual_state`

To run the full evaluation across all scenario overrides in `configs/scenarios/`:

```powershell
uv run --python 3.12 python scripts/run_all.py --config configs/base.yaml
```

This creates a batch folder under `outputs/runs/`, for example:

```text
outputs/runs/batch_YYYYMMDD_HHMMSS/
```

Inside it, the main analysis files are:

- `summary_all.csv`: all per-run, per-policy summary rows. Use this if you want every seed preserved.
- `aggregate_summary.csv`: mean metrics grouped by `scenario_name` and `policy_name`. This is the main comparison table for report writing.
- `aggregate_p95_p99.png`: cross-policy tail latency comparison.
- `aggregate_bad_decisions.png`: cross-policy decision-quality comparison.
- `runs.txt`: list of the individual run directories that fed the aggregate.

Each per-seed run folder also contains:

- `config.yaml`: resolved config used for that run.
- `schedule.csv`: generated invocation schedule.
- `invocations.csv`: invocation-level ground truth, decisions, predicted values, and chosen latency.
- `invocations.csv` also includes exploration fields: `was_exploration`, `exploration_mode`, `idle_gap_bin`, and `bin_support_before`.
- `summary.csv`: one row per policy for that run.
- `summary_aggregate.csv`: same run grouped by scenario and policy.
- `latency_cdf.png`: full latency distribution by policy.
- `p95_p99.png`: p95 and p99 within that run.
- `bad_decisions.png`: bad offloads and bad local decisions within that run.
- `summary.md` and `notes.md`: short human-readable summaries.

If you want one scenario only, run:

```powershell
uv run --python 3.12 python scripts/run_all.py --config configs/base.yaml --scenarios configs/scenarios/stable.yaml
```

If you want one single run only, run:

```powershell
uv run --python 3.12 python -m src.main --config configs/base.yaml --override configs/scenarios/stable.yaml --seed 7
```

## Metrics

The main metrics are:

- `mean_latency_ms`: average end-to-end latency after the policy decision.
- `median_latency_ms`: median end-to-end latency.
- `p95_latency_ms`: 95th percentile latency. This is one of the main tail-latency metrics.
- `p99_latency_ms`: 99th percentile latency. This is the strictest tail-latency metric in this project.
- `bad_offloads`: number of times the policy chose offload when actual remote latency was worse than actual local latency.
- `bad_locals`: number of times the policy stayed local when offloading would have been faster.
- `offload_ratio`: fraction of invocations sent remote.
- `exploration_ratio`: fraction of invocations that were forced exploration probes.
- `exploration_offloads`: count of exploratory offloads.
- `coldstart_rate_offloaded`: cold-start rate among only the invocations that were actually offloaded.
- `decision_switch_count`: how often the policy flipped between local and offload.
- `mean_network_prediction_error_ms`: average error between predicted network delay and observed network delay.
- `mean_coldstart_prediction_error`: average absolute error between predicted cold-start probability and the actual cold/warm outcome.

For the main thesis-style comparison, focus first on:

1. `aggregate_summary.csv`
2. `aggregate_p95_p99.png`
3. `aggregate_bad_decisions.png`
4. selected per-run `invocations.csv` files when you need to explain why a policy behaved that way

## AWS Verification

AWS verification is a qualitative sanity check. The simulator remains the main experiment.

### 1. Create a Lambda function

In AWS Console:

1. Open `AWS Lambda`.
2. Click `Create function`.
3. Choose `Author from scratch`.
4. Use a function name such as `ccpj-lambda-ping`.
5. Runtime: `Python 3.12`.
6. Create or select an execution role with at least CloudWatch Logs permissions.

For a minimal test case, use:

```text
--function-name ccpj-lambda-ping
```

That should match the Lambda function name you created in the console.

### 2. Deploy the handler

The handler source is:

```text
src/aws_verify/lambda_handler.py
```

Use either of these methods:

Method A: inline paste in the Lambda console

1. Open the function code editor.
2. Paste the contents of `src/aws_verify/lambda_handler.py`.
3. Set the handler entry point to:

```text
lambda_handler.handler
```

4. Deploy.

Method B: zip upload

1. Create a zip that contains `lambda_handler.py` at the zip root.
2. Upload it in Lambda.
3. Set the handler entry point to `lambda_handler.handler`.

### 3. Connect credentials locally

The verification script uses `boto3`, so local AWS credentials must be available. The simplest paths are:

- `aws configure`
- environment variables such as `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`

If your Lambda is in a non-default region, pass `--region`.

### 4. Run the verification script

```powershell
uv run --python 3.12 python scripts/verify_aws.py --function-name ccpj-lambda-ping --region ap-east-1
```

For a faster minimum check, shorten the gaps:

```powershell
uv run --python 3.12 python scripts/verify_aws.py --function-name ccpj-lambda-ping --region ap-east-1 --gaps-s 5 10 20
```

The script will:

1. invoke the Lambda repeatedly with controlled idle gaps,
2. fetch CloudWatch log events,
3. parse JSON lines and Lambda `REPORT` lines,
4. write a short summary.

### 5. AWS result files to analyze

The script writes to `outputs/aws_verify/` by default:

- `invoke_trace.csv`: the request sequence sent from the local client.
- `parsed_logs.csv`: parsed CloudWatch log events and `REPORT` entries.
- `verification_summary.csv`: compact numeric summary.
- `verification_report.md`: short readable report.

For AWS verification, inspect these first:

1. `verification_report.md`
2. `verification_summary.csv`
3. `parsed_logs.csv`

In `parsed_logs.csv`, look for:

- `cold_observed`
- `init_duration_ms`
- `duration_ms`
- repeated `container_id` values

Those fields help show whether warm reuse exists and whether larger idle gaps appear alongside more cold-start evidence.

## Demo Recording Steps

The code now prints progress lines during simulation and AWS verification, which makes screen recording easier.

### Recommended local demo flow

1. Show the config and the four policies in `configs/base.yaml`.
2. Run one scenario with visible progress:

```powershell
uv run --python 3.12 python -m src.main --config configs/base.yaml --override configs/scenarios/stable.yaml --seed 7
```

3. Point out console progress such as:

```text
[run] scenario=stable seed=7 output=...
[run] wrote config.yaml
[run] generated schedule.csv with 240 invocations
[run] evaluating policy=static_threshold
[run] evaluating policy=network_only
[run] evaluating policy=coldstart_only
[run] evaluating policy=dual_state
[run] completed policies=4 best_p95=... p95=...ms
```

4. Open the produced `summary.csv`, `p95_p99.png`, and `bad_decisions.png`.
5. Explain one row from `summary.csv`, especially `p95_latency_ms`, `p99_latency_ms`, and `bad_offloads`.
6. Then run the full batch:

```powershell
uv run --python 3.12 python scripts/run_all.py --config configs/base.yaml
```

7. Open `aggregate_summary.csv`, `aggregate_p95_p99.png`, and `aggregate_bad_decisions.png`.
8. If needed, finish with the AWS verification command.

### Shortest useful demo

If you only need a short project demo video, record:

1. `uv sync --python 3.12`
2. one single-run command
3. one batch command
4. opening the generated plots and CSV files

## Run a Single Experiment Helper

This is equivalent to `python -m src.main`, but sometimes easier to remember:

```powershell
uv run --python 3.12 python scripts/run_one.py --config configs/base.yaml --override configs/scenarios/stable.yaml --seed 7
```

## Tests

```powershell
uv run --python 3.12 pytest
```



### Smoke test 1 case

  Second, even the new smoke run is still not directly comparable to the
  new batch:

  - smoke run: outputs/runs/exploration_smoke/summary.csv
  - new batch: outputs/runs/batch_20260422_225058/aggregate_summary.csv

  They differ in scope:

  - exploration_smoke is one run only: base config, mixed schedule, seed=7
  - batch_20260422_225058 is an aggregate over multiple scenarios and
    seeds: stable, bursty, long_idle x 7, 13, 29

  So:

  - smoke run = one specific case
  - batch run = average over many cases

To reproduce my smoke result exactly, run:

```
uv run --python 3.12 python -m src.main --config configs/base.yaml --seed 7 --output-dir outputs/runs/base_1
```

  Then inspect:

  - outputs/runs/exploration_smoke/summary.csv
  - outputs/runs/exploration_smoke/p95_p99.png
  - outputs/runs/exploration_smoke/bad_decisions.png
