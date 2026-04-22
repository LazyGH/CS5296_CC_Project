from __future__ import annotations

import argparse

from src.batch import run_batch


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the full scenario batch.")
    parser.add_argument("--config", required=True, help="Base config YAML.")
    parser.add_argument("--scenarios", nargs="*", help="Optional explicit scenario override YAML paths.")
    args = parser.parse_args()

    output_dir = run_batch(args.config, args.scenarios)
    print(output_dir)


if __name__ == "__main__":
    main()
