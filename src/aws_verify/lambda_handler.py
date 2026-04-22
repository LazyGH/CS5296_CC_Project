from __future__ import annotations

import json
import os
import time
import uuid

INIT_TS = time.time()
CONTAINER_ID = str(uuid.uuid4())


def handler(event, context):
    now = time.time()
    payload = {
        "invocation_id": str(uuid.uuid4()),
        "request_id": getattr(context, "aws_request_id", "unknown"),
        "timestamp": now,
        "init_ts": INIT_TS,
        "container_id": CONTAINER_ID,
        "is_cold_hint": bool(os.environ.get("AWS_LAMBDA_INITIALIZATION_TYPE")),
        "event": event,
    }
    print(json.dumps(payload))
    return {
        "statusCode": 200,
        "body": json.dumps(payload),
    }
