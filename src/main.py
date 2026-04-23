from __future__ import annotations

import argparse

from src.config import load_config
from src.runner import run_single_experiment


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a dual-state offloading simulation.")
    parser.add_argument("--config", required=True, help="Path to the base YAML config.")
    parser.add_argument("--override", help="Optional scenario override YAML.")
    parser.add_argument("--seed", type=int, help="Optional explicit seed. Defaults to the first config seed.")
    parser.add_argument("--output-dir", help="Optional explicit output directory.")
    parser.add_argument("--full_output", action="store_true", help="Write all auxiliary output artifacts.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    config = load_config(args.config, args.override)
    seed = args.seed if args.seed is not None else config.seeds[0]
    artifacts = run_single_experiment(
        config=config,
        seed=seed,
        output_dir=args.output_dir,
        full_output=args.full_output,
    )
    print(artifacts.output_dir)


if __name__ == "__main__":
    main()
