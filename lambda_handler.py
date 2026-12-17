from __future__ import annotations

import json
from typing import Any

from mangum import Mangum

from app import app

handler = Mangum(app, lifespan="off")


def lambda_handler(event: dict[str, Any], context: Any) -> Any:
    records = event.get("Records", [])
    if records and records[0].get("eventSource") == "aws:sqs":
        from app import _execute_analysis_job

        for record in records:
            message = json.loads(record["body"])
            _execute_analysis_job(message["job_id"], message["request"])
        return {"batchItemFailures": []}

    return handler(event, context)
