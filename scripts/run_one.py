from __future__ import annotations

import argparse

from src.config import load_config
from src.runner import run_single_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one simulator experiment.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--override")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--output-dir")
    parser.add_argument("--full_output", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config, args.override)
    seed = args.seed if args.seed is not None else config.seeds[0]
    artifacts = run_single_experiment(config, seed=seed, output_dir=args.output_dir, full_output=args.full_output)
    print(artifacts.output_dir)


if __name__ == "__main__":
    main()
