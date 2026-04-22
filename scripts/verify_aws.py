from __future__ import annotations

import argparse
from pathlib import Path

from src.aws_verify.invoke_trace import VerificationTraceRunner
from src.aws_verify.lambda_client import LambdaVerifierClient
from src.aws_verify.parse_logs import parse_log_events, summarize_verification, write_verification_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a qualitative AWS Lambda verification trace.")
    parser.add_argument("--function-name", required=True)
    parser.add_argument("--region")
    parser.add_argument("--log-group", help="Defaults to /aws/lambda/<function-name>")
    parser.add_argument("--gaps-s", nargs="*", type=int, default=[5, 30, 120, 600])
    parser.add_argument("--output-dir", default="outputs/aws_verify")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"[aws] output={output_dir}")
    print(f"[aws] function={args.function_name} region={args.region or 'default'}")

    client = LambdaVerifierClient(function_name=args.function_name, region_name=args.region)
    trace_runner = VerificationTraceRunner(client=client, gaps_s=args.gaps_s, verbose=True)
    trace_df = trace_runner.run()
    trace_df.to_csv(output_dir / "invoke_trace.csv", index=False)
    print("[aws] wrote invoke_trace.csv")

    log_group = args.log_group or f"/aws/lambda/{args.function_name}"
    start_ms = int(trace_df["invoke_ts"].min() * 1000) - 60_000
    end_ms = int(trace_df["invoke_ts"].max() * 1000) + 60_000
    print(f"[aws] reading logs from {log_group}")
    events = client.filter_log_events(log_group, start_ms, end_ms)
    parsed_df = parse_log_events(events)
    parsed_df.to_csv(output_dir / "parsed_logs.csv", index=False)
    print(f"[aws] wrote parsed_logs.csv rows={len(parsed_df)}")

    summary_df = summarize_verification(parsed_df)
    summary_df.to_csv(output_dir / "verification_summary.csv", index=False)
    write_verification_report(summary_df, output_dir / "verification_report.md")
    print("[aws] wrote verification_summary.csv and verification_report.md")
    print(output_dir)


if __name__ == "__main__":
    main()
