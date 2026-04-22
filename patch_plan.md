## Patch plan: add exploration to cold-start estimator workflow

### Goal

Prevent the cold-start-aware policies from getting stuck in all-local mode when cold-start probabilities are uncertain or pessimistic.

### Scope

Patch the **policy decision path**, not only the estimator. The estimator already updates from observed offloads; the missing part is deliberate data collection.

### Changes

1. **Add exploration settings to config**

   - `exploration_mode`: `"per_bin_bootstrap"` or `"epsilon_greedy"`
   - `bootstrap_offloads_per_bin`: default `3`
   - `epsilon_exploration`: default `0.05`
   - `exploration_decay`: optional, default `1.0` or small decay

2. **Expose support counts from estimator**

   - Add methods in `src/simulator/coldstart.py`:
     - `get_total_count(bin_id) -> int`
     - `get_cold_count(bin_id) -> int`
     - `get_support(bin_id) -> int`
   - Keep current Laplace estimate unchanged.

3. **Add exploration hook in policy action selection**

   - In the offloading policy, after computing the normal decision score, check exploration conditions before returning the action.
   - For `per_bin_bootstrap`:
     - determine current idle-gap bin
     - if `support(bin_id) < bootstrap_offloads_per_bin`, force `offload`
   - For `epsilon_greedy`:
     - with probability `epsilon_exploration`, force `offload`

4. **Restrict exploration to cold-start-aware policies**

   - Apply the hook only to `coldstart_only` and `dual_state`
   - Do not modify `static_threshold` or `network_only`

5. **Tag exploratory actions in logs**

   - Add fields such as:
     - `was_exploration`
     - `exploration_mode`
     - `idle_gap_bin`
     - `bin_support_before`
   - This makes later analysis easy.

6. **Optionally add a safety guard**

   - Do not explore if predicted remote cost is catastrophically high, for example above a hard cap such as
     $$
     E[T_{\text{remote}}] > T_{\text{local}} + M
     $$

   - This keeps exploration bounded.

### Acceptance checks

1. `coldstart_only` and `dual_state` should no longer have offload ratio exactly `0.0`
2. Per-bin support counts should increase over time
3. `dual_state` should become numerically different from `coldstart_only` under variable network conditions
4. Logs should show which offloads were normal decisions and which were exploration probes

### Minimal tests

1. **Bootstrap test**
   - For a fresh estimator, each idle-gap bin should force the first `k` offloads
2. **Epsilon test**
   - With fixed random seed and `epsilon=0.1`, some forced offloads should appear
3. **Update test**
   - After exploratory offloads, bin support and estimated $p_{\text{cold}}$ must change
4. **Regression test**
   - With exploration disabled, behavior should match the previous implementation