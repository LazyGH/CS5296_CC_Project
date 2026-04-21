# Codex Implementation Plan: Dual-State Probabilistic Offloading Simulator

## 1. Objective

Build a **single-PC experimental framework** for a post-graduate Cloud Computing project on edge offloading. The system should compare a lightweight **dual-state offloading policy** against simpler baselines under controlled synthetic invocation schedules.

The implementation must prioritize:
- simple and reproducible experiments,
- low implementation complexity,
- explicit measurement of **tail latency** and **bad offloading decisions**,
- a clean separation between **simulator**, **decision policies**, **schedule generator**, and **analysis**,
- optional **AWS Lambda verification** with a minimal ping function.

This project does **not** require full real edge hardware or full cloud deployment. The main result should come from a local simulator. AWS Lambda is used only to verify that the simplified cold-start model is qualitatively reasonable.

---

## 2. Research Question

Can a lightweight client-side offloading policy that jointly uses:
1. **EMA + jitter penalty + hysteresis** for network prediction, and
2. **empirical idle-gap cold-start probabilities** for serverless risk,

reduce **p95/p99 latency** and reduce **mis-offloading decisions** compared with simpler methods?

---

## 3. Target Algorithm

At decision time \(t\), estimate remote latency as:

\[
E[T_{remote}] = \hat d_t + \lambda \sigma_t + T_{exec,warm} + p_{cold}(g_t) \cdot \Delta_{cold}
\]

where:
- \(\hat d_t\): EMA-predicted network delay,
- \(\sigma_t\): recent jitter estimate,
- \(\lambda\): jitter penalty coefficient,
- \(T_{exec,warm}\): warm remote execution time,
- \(g_t\): current idle gap,
- \(p_{cold}(g_t)\): empirical cold-start probability for the idle-gap bin,
- \(\Delta_{cold}\): expected extra cold-start delay.

EMA update:

\[
\hat d_t = \alpha d_t + (1-\alpha) \hat d_{t-1}
\]

Idle-gap probability estimate for bin \(b\):

\[
p_{cold}(b) = \frac{N_{cold,b}+1}{N_b+2}
\]

Decision rule with hysteresis margin \(h\):

\[
\text{offload if } E[T_{remote}] < T_{local} - h
\]

---

## 4. Experimental Scope

### Main experiment
Run all policies on **one local PC** using a simulator with:
- synthetic invocation schedules,
- controllable network delay/jitter/loss,
- configurable cold-start rules,
- local execution latency model,
- remote execution latency model.

### AWS verification
Deploy a **minimal Lambda ping function** and run a small trace collection job to confirm:
- cold starts are observable in logs/metrics,
- warm reuse exists but is not deterministic,
- idle gaps correlate with cold-start likelihood.

The AWS verification is only a sanity check. The thesis result should not depend on exact AWS internals.

---

## 5. System Architecture

### 5.1 Components

1. **Schedule generator**
   - produces invocation timestamps for different patterns,
   - outputs deterministic datasets from fixed random seeds.

2. **Environment simulator**
   - computes simulated local latency,
   - computes simulated network delay,
   - computes simulated remote warm latency,
   - injects cold-start delay based on idle-gap rules.

3. **Policy engine**
   - implements all offloading policies,
   - receives only observable measurements,
   - outputs `local` or `offload` decision per invocation.

4. **Metrics collector**
   - records decision, actual latency, estimated latency, cold/warm state, idle gap, and whether the decision was optimal.

5. **Analysis scripts**
   - compute mean, median, p95, p99,
   - count bad offloads,
   - generate plots and summary tables.

6. **AWS verification module**
   - deploys/invokes minimal Lambda function,
   - fetches logs,
   - extracts per-invocation indicators relevant to cold starts.

---

## 6. Policies to Implement

### 6.1 Policy A: Static Threshold baseline
Offload if current measured delay \(d_t\) is below a fixed threshold \(\theta\).

Example:
\[
\text{offload if } d_t < \theta
\]

Purpose: represent a naive and common offloading rule.

### 6.2 Policy B: Network-only ablation
Use:
- EMA delay predictor,
- jitter penalty,
- hysteresis,

but set:
\[
p_{cold}(g_t)=0
\]

Purpose: isolate the value of the network side only.

### 6.3 Policy C: Cold-start-only ablation
Use:
- empirical idle-gap cold-start probability,

but no predictive network smoothing or jitter modeling. Use current delay only.

Example:
\[
E[T_{remote}] = d_t + T_{exec,warm} + p_{cold}(g_t)\cdot\Delta_{cold}
\]

Purpose: isolate the value of cold-start awareness only.

### 6.4 Policy D: Dual-state method
Use the full formula:
\[
E[T_{remote}] = \hat d_t + \lambda\sigma_t + T_{exec,warm} + p_{cold}(g_t)\cdot\Delta_{cold}
\]

Purpose: main proposed method.

---

## 7. Simulation Design

### 7.1 Time model
Use event-driven simulation rather than real wall-clock execution. Each invocation has:
- scheduled arrival time,
- idle gap since previous remote invocation,
- observable network sample,
- actual local latency,
- actual remote latency.

This keeps runs fast, reproducible, and easy to parameter sweep.

### 7.2 Local execution model
Keep this simple and stable.

Recommended first version:
- constant local latency, e.g. 80 ms,
- optional mild noise, e.g. \(\pm 5\) ms.

Later optional extension:
- two task classes: short local task and longer local task.

### 7.3 Network model
Model network delay directly instead of bandwidth.

Recommended parameters:
- base delay \(d_{base}\),
- Gaussian or bounded random jitter,
- optional burst/no-burst state changes,
- optional packet-loss penalty or retry penalty.

Suggested initial formula:
\[
d_t = d_{base} + \epsilon_t + b_t
\]
where:
- \(\epsilon_t\): random jitter term,
- \(b_t\): burst penalty term active during unstable periods.

Recommended scenario families:
1. stable network,
2. moderate jitter,
3. bursty jitter,
4. unstable network with temporary spikes.

### 7.4 Remote warm execution model
Use a minimal warm execution time, e.g. 20 to 40 ms.

This should represent a tiny serverless ping function.

### 7.5 Cold-start model
The simulator should not assume AWS internals exactly. Use an explicit configurable rule.

Recommended first version:
- define idle-gap bins:
  - 0–30 s,
  - 30–120 s,
  - 120–600 s,
  - >600 s.
- assign cold-start probabilities per bin, e.g.:
  - 0.05,
  - 0.15,
  - 0.40,
  - 0.75.
- if a cold start occurs, add extra delay \(\Delta_{cold}\), e.g. 200–800 ms depending on scenario.

This produces a transparent and adjustable simulator.

---

## 8. Synthetic Invocation Schedules

The schedule generator must output reproducible invocation traces.

### Required schedule types

1. **Periodic short-gap schedule**
   - nearly constant inter-arrival times,
   - mainly warm remote invocations.

2. **Bursty schedule**
   - clusters of dense invocations followed by idle periods,
   - useful for exposing cold-start behavior.

3. **Long-idle schedule**
   - many long gaps,
   - stresses the cold-start estimator.

4. **Mixed realistic schedule**
   - combines short bursts and long idle gaps.

### Output format
Use CSV or Parquet with fields such as:
- `invocation_id`
- `arrival_time_ms`
- `schedule_type`
- `seed`

---

## 9. Cold-Start Estimation Logic

The policy must estimate cold-start risk from observations, not from hidden simulator parameters.

### Observable state
At each invocation, the policy may use:
- current idle gap since previous offload attempt,
- historical counts per idle-gap bin,
- historical warm/cold outcomes.

### Estimator structure
Maintain per-bin counts:
- `N_total[b]`
- `N_cold[b]`

Estimate:
\[
p_{cold}(b) = \frac{N_{cold,b}+1}{N_{total,b}+2}
\]

### Bootstrapping rule
At startup, the bins will be data-sparse. Use either:
- uniform prior via Laplace smoothing only, or
- a configurable prior probability table.

Recommended first version:
- use Laplace smoothing only,
- log a warning if total count in a bin is below a minimum support threshold.

---

## 10. Network Prediction Logic

### Delay predictor
Maintain EMA:
\[
\hat d_t = \alpha d_t + (1-\alpha)\hat d_{t-1}
\]

### Jitter estimator
Use either:
- rolling standard deviation, or
- rolling mean absolute deviation.

Recommended first version:
- rolling standard deviation over last \(k\) observations.

Then penalty term:
\[
J_t = \lambda \sigma_t
\]

### Hysteresis
To prevent decision flapping, use:
\[
\text{offload if } E[T_{remote}] < T_{local} - h
\]

If the previous decision was offload, optionally use asymmetric hysteresis to keep state stable.

Recommended first version:
- symmetric fixed margin \(h\).

---

## 11. Metrics

### Primary metrics
1. mean latency,
2. median latency,
3. p95 latency,
4. p99 latency,
5. number of bad offloading decisions.

### Definition: bad offloading decision
An offload is bad if:
\[
T_{remote,actual} > T_{local,actual}
\]
when the chosen action was offload.

Optionally also count bad local decisions:
\[
T_{local,actual} > T_{remote,actual}
\]
when the chosen action was local.

### Secondary metrics
- offload ratio,
- cold-start rate among offloaded invocations,
- decision-switch count,
- prediction error of network delay,
- calibration error of cold-start probability.

---

## 12. Output Artifacts

Each full run should generate:
- raw invocation-level result file,
- aggregated summary CSV,
- latency CDF plot,
- p95/p99 comparison plot,
- bad-decision bar chart,
- parameter configuration record.

Recommended output structure:

```text
outputs/
  runs/
    run_YYYYMMDD_HHMMSS/
      config.yaml
      invocations.csv
      summary.csv
      latency_cdf.png
      p95_p99.png
      bad_decisions.png
      notes.md
```

---

## 13. Suggested Repository Layout

```text
project/
  README.md
  pyproject.toml
  configs/
    base.yaml
    scenarios/
      stable.yaml
      bursty.yaml
      long_idle.yaml
  src/
    main.py
    simulator/
      event_loop.py
      environment.py
      network.py
      coldstart.py
      schedules.py
    policies/
      base.py
      static_threshold.py
      network_only.py
      coldstart_only.py
      dual_state.py
    metrics/
      recorder.py
      aggregate.py
    analysis/
      plots.py
      tables.py
    aws_verify/
      lambda_client.py
      parse_logs.py
      invoke_trace.py
  scripts/
    run_all.py
    run_one.py
    verify_aws.py
  data/
    schedules/
  outputs/
  tests/
    test_schedules.py
    test_coldstart_estimator.py
    test_network_predictor.py
    test_policies.py
```

---

## 15. Milestone Plan for Codex

## Milestone 1: Repository skeleton

### Goal
Create the initial repository with package structure, config loading, and a simple CLI entry point.

### Tasks for Codex
1. Create the directory tree shown above.
2. Add `pyproject.toml` or `requirements.txt`.
3. Add a minimal `README.md` with setup and run instructions.
4. Implement a CLI entry point:
   - `python -m src.main --config configs/base.yaml`
5. Add config parsing and validation.

### Acceptance criteria
- Project installs and runs.
- CLI loads a config file successfully.
- A dummy run produces an output folder.

---

## Milestone 2: Schedule generator

### Goal
Generate deterministic synthetic invocation schedules.

### Tasks for Codex
1. Implement schedule generators for:
   - periodic,
   - bursty,
   - long-idle,
   - mixed.
2. Support random seeds.
3. Export schedules to CSV.
4. Add tests verifying determinism for fixed seeds.

### Acceptance criteria
- Schedule CSV is generated for each scenario.
- Same seed produces identical traces.
- Different scenarios show visibly different gap distributions.

---

## Milestone 3: Environment simulator

### Goal
Simulate local latency, network delay, warm remote latency, and cold-start penalties.

### Tasks for Codex
1. Implement network delay generator.
2. Implement cold-start simulator based on hidden scenario probabilities.
3. Implement local execution latency generator.
4. Implement actual remote latency calculator.
5. Record true warm/cold outcome for each invocation.

### Acceptance criteria
- A schedule run produces invocation-level actual latencies.
- Cold starts occur at expected approximate frequencies by idle-gap bin.
- Stable and bursty network scenarios produce clearly different delay traces.

---

## Milestone 4: Policy engine

### Goal
Implement all four policies.

### Tasks for Codex
1. Implement abstract base policy interface.
2. Implement `StaticThresholdPolicy`.
3. Implement `NetworkOnlyPolicy`.
4. Implement `ColdStartOnlyPolicy`.
5. Implement `DualStatePolicy`.
6. Add policy state update functions after each invocation.

### Acceptance criteria
- Each policy can process the same schedule and environment.
- Decisions are logged for every invocation.
- Unit tests validate basic decision behavior under simple toy inputs.

---

## Milestone 5: Metrics and analysis

### Goal
Compute evaluation metrics and generate publication-ready figures.

### Tasks for Codex
1. Implement raw invocation recorder.
2. Implement summary aggregation.
3. Implement p95/p99 computation.
4. Implement bad-decision counting.
5. Generate comparison plots across policies.

### Acceptance criteria
- Each run produces summary tables and plots.
- p95 and p99 are reported per policy and scenario.
- The analysis code can compare multiple runs automatically.

---

## Milestone 6: Parameter sweep framework

### Goal
Run controlled experiments across multiple scenario settings.

### Tasks for Codex
1. Implement batch runner over:
   - seeds,
   - network scenarios,
   - cold-start scenarios,
   - policy parameters.
2. Save all configurations and outputs.
3. Add aggregate result tables across repeated runs.

### Acceptance criteria
- One command runs all scenarios.
- Repeated seeds produce stable summary trends.
- Aggregate tables are exportable to CSV.

---

## Milestone 7: AWS Lambda verification

### Goal
Deploy and test a minimal Lambda ping function. Actual AWS lambda will be deployed manually and verification script will be run manually.

### Tasks for Codex
1. Create a minimal Lambda handler in Python.
2. Ensure it returns quickly and emits clear logs.
3. Write an invocation script that triggers controlled idle-gap patterns.
4. Fetch CloudWatch logs and parse invocation traces.
5. Produce a short verification summary:
   - observed cold/warm indicators,
   - observed latency spread,
   - rough relation between idle gap and cold start occurrence.

### Acceptance criteria
- Lambda can be invoked from the script.
- Logs can be downloaded and parsed.
- A small verification report is generated.

---

## 16. Suggested AWS Verification Design

### Minimal Lambda function behavior
The function should:
- return immediately,
- log a timestamp,
- log a unique invocation ID,
- log any information useful for inferring warm vs cold behavior.

### Verification procedure
1. Invoke the function with controlled gaps, e.g.:
   - 5 s,
   - 30 s,
   - 2 min,
   - 10 min.
2. Repeat several times.
3. Extract observed duration and any initialization-related indicators from logs.
4. Produce a simple idle-gap vs cold-observation summary.

### Important note
Do not try to build the main algorithm directly around undocumented AWS behavior. The AWS step is only used to justify that the simulator is directionally reasonable.

---

## 17. Parameter Defaults

Recommended starting defaults:

```yaml
local_latency_ms: 80
local_latency_noise_ms: 5
warm_remote_exec_ms: 25
cold_start_extra_ms: 400
ema_alpha: 0.3
jitter_window: 10
jitter_penalty_lambda: 1.0
hysteresis_ms: 20
static_threshold_ms: 60
idle_gap_bins_s: [30, 120, 600]
network:
  base_delay_ms: 25
  jitter_ms: 10
  burst_penalty_ms: 60
```

Use these only as initial values. Codex should make them configurable.

---

## 18. Minimal Testing Plan

### Unit tests
- EMA update correctness,
- idle-gap binning correctness,
- Laplace-smoothed cold-start probability correctness,
- hysteresis decision correctness,
- bad-decision metric correctness.

### Integration tests
- one end-to-end run per scenario,
- multi-policy comparison on the same schedule,
- output files generated correctly.

### Sanity checks
- when cold-start penalty is zero, dual-state should behave similarly to network-only,
- when network jitter is negligible, dual-state should behave similarly to cold-start-only if cold-start dominates,
- when both cold-start penalty and network jitter are low, all policies should converge.

---

## 19. Risks and Simplifications

### Risk 1: Overcomplicated simulator
Mitigation: start with direct delay modeling and fixed local latency.

### Risk 2: Weak distinction between policies
Mitigation: use bursty schedules and long-idle schedules where policy differences are visible.

### Risk 3: AWS verification noise
Mitigation: keep AWS verification small and qualitative.

### Risk 4: Parameter tuning instability
Mitigation: use coarse grid search over a few settings rather than continuous optimization.

---

## 20. Suggested Execution Order for Codex

Codex should implement in this exact order:

1. repository skeleton,
2. config system,
3. schedule generator,
4. environment simulator,
5. static threshold policy,
6. dual-state policy,
7. network-only and cold-start-only ablations,
8. metrics and plots,
9. batch runner,
10. tests,
11. AWS verification.

This order minimizes rework and gets a usable experiment loop early.

---

## 22. Final Deliverables

The finished project should produce:
1. runnable simulator code,
2. four implemented policies,
3. reproducible schedules,
4. invocation-level and summary outputs,
5. plots for p95/p99 and bad decisions,
6. a small AWS Lambda verification script and report,
7. a README describing setup and experiment commands.

---

## 23. Definition of Done

The project is complete when:
- all four policies run on all target scenarios,
- the simulator is reproducible by seed,
- the outputs include mean, p95, p99, and bad-decision counts,
- at least one scenario clearly shows the advantage or trade-off of the dual-state method,
- AWS Lambda verification runs successfully at least once,
- the repository is clean enough for report writing and figure extraction.

