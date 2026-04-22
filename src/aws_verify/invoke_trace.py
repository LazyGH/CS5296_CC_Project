from __future__ import annotations

import time
from dataclasses import dataclass

import pandas as pd

from src.aws_verify.lambda_client import LambdaVerifierClient


@dataclass(slots=True)
class VerificationTraceRunner:
    client: LambdaVerifierClient
    gaps_s: list[int]

    def run(self) -> pd.DataFrame:
        rows: list[dict[str, object]] = []
        for index, gap_s in enumerate(self.gaps_s, start=1):
            if index > 1:
                time.sleep(gap_s)
            started_at = time.time()
            response = self.client.invoke({"gap_s": gap_s, "step": index})
            rows.append(
                {
                    "step": index,
                    "gap_s": gap_s,
                    "invoke_ts": started_at,
                    "status_code": response.get("status_code"),
                    "executed_version": response.get("executed_version"),
                    "body": response.get("body"),
                }
            )
        return pd.DataFrame(rows)
