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

## Run a Single Experiment

```powershell
uv run --python 3.12 python -m src.main --config configs/base.yaml
```

This creates a timestamped run directory under `outputs/runs/` containing:

- the resolved config,
- the generated schedule,
- invocation-level records,
- summary metrics,
- plots,
- short notes.

## Run the Batch Sweep

```powershell
uv run --python 3.12 python scripts/run_all.py --config configs/base.yaml
```

The batch runner iterates through the scenario override files in `configs/scenarios/`.

## Generate a Specific Schedule CSV

```powershell
uv run --python 3.12 python scripts/run_one.py --config configs/base.yaml --seed 7
```

## AWS Verification

The simulator is the primary experiment platform. AWS is only a qualitative sanity check.

1. Deploy `src/aws_verify/lambda_handler.py` as a Lambda handler.
2. Run:

```powershell
uv run --python 3.12 python scripts/verify_aws.py --function-name your-function-name
```

The AWS tooling invokes the function with controlled gaps, downloads logs, and produces a small verification summary.

## Tests

```powershell
uv run --python 3.12 pytest
```
