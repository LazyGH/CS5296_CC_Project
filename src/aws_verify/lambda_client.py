from __future__ import annotations

import json
from dataclasses import dataclass

import boto3


@dataclass(slots=True)
class LambdaVerifierClient:
    function_name: str
    region_name: str | None = None

    def __post_init__(self) -> None:
        self.lambda_client = boto3.client("lambda", region_name=self.region_name)
        self.logs_client = boto3.client("logs", region_name=self.region_name)

    def invoke(self, payload: dict) -> dict:
        response = self.lambda_client.invoke(
            FunctionName=self.function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode("utf-8"),
            LogType="Tail",
        )
        body = response["Payload"].read().decode("utf-8")
        return {
            "status_code": response.get("StatusCode"),
            "executed_version": response.get("ExecutedVersion"),
            "body": json.loads(body) if body else {},
        }

    def filter_log_events(self, log_group_name: str, start_time_ms: int, end_time_ms: int) -> list[dict]:
        paginator = self.logs_client.get_paginator("filter_log_events")
        events: list[dict] = []
        for page in paginator.paginate(
            logGroupName=log_group_name,
            startTime=start_time_ms,
            endTime=end_time_ms,
        ):
            events.extend(page.get("events", []))
        return events
