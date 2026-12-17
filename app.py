from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import boto3
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from nps_analyst.agents.orchestrator import run_orchestrator
from nps_analyst.langsmith_logging import log_event

app = FastAPI(title="NPS Analyst API", version="0.1.0")

LOCAL_JOB_STORE: dict[str, dict[str, Any]] = {}


class AnalyzeRequest(BaseModel):
    data_path: str
    product: str | None = None
    channel: str | None = None


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_job_table():
    table_name = os.getenv("NPS_ANALYSIS_JOBS_TABLE", "nps-analysis-jobs")
    try:
        resource = boto3.resource("dynamodb", region_name=os.getenv("AWS_REGION", "us-east-1"))
        table = resource.Table(table_name)
        table.meta.client.describe_table(TableName=table_name)
        return table
    except Exception:
        return None


JOB_TABLE = _get_job_table()


def _read_dataframe_from_path(data_path: str) -> pd.DataFrame:
    if data_path.startswith("s3://"):
        parsed = urlparse(data_path)
        bucket = parsed.netloc
        key = parsed.path.lstrip("/")
        client = boto3.client("s3", region_name=os.getenv("AWS_REGION", "us-east-1"))
        obj = client.get_object(Bucket=bucket, Key=key)
        return pd.read_csv(BytesIO(obj["Body"].read()))

    return pd.read_csv(data_path)


def _store_uploaded_file(file: UploadFile) -> dict[str, Any]:
    filename = file.filename or "upload.csv"
    bucket_name = os.getenv("NPS_UPLOAD_BUCKET")
    key = f"uploads/{uuid.uuid4()}-{filename}"

    if bucket_name:
        try:
            s3_client = boto3.client("s3", region_name=os.getenv("AWS_REGION", "us-east-1"))
            file.file.seek(0)
            s3_client.upload_fileobj(file.file, bucket_name, key)
            return {
                "filename": filename,
                "storage": "s3",
                "bucket": bucket_name,
                "key": key,
                "data_path": f"s3://{bucket_name}/{key}",
            }
        except Exception:
            pass

    upload_dir = Path("/tmp/nps_uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    local_path = upload_dir / f"{uuid.uuid4()}-{filename}"
    file.file.seek(0)
    with local_path.open("wb") as fp:
        fp.write(file.file.read())

    return {
        "filename": filename,
        "storage": "local",
        "bucket": None,
        "key": str(local_path.name),
        "data_path": str(local_path),
    }


def _job_item_to_response(job: dict[str, Any]) -> dict[str, Any]:
    response: dict[str, Any] = {
        "job_id": job.get("job_id"),
        "status": job.get("status", "unknown"),
        "created_at": job.get("created_at"),
        "updated_at": job.get("updated_at"),
    }
    if job.get("error"):
        response["error"] = job["error"]
    if job.get("result") is not None:
        result = job["result"]
        if isinstance(result, str):
            try:
                response["result"] = json.loads(result)
            except json.JSONDecodeError:
                response["result"] = result
        else:
            response["result"] = result
    if job.get("request"):
        response["request"] = job["request"]
    return response


def _write_job(job_id: str, *, status: str, request: dict[str, Any] | None = None, result: Any = None, error: str | None = None) -> dict[str, Any]:
    item = {
        "job_id": job_id,
        "status": status,
        "created_at": _iso_now(),
        "updated_at": _iso_now(),
    }
    if request is not None:
        item["request"] = request
    if result is not None:
        item["result"] = result if isinstance(result, str) else json.dumps(result)
    if error is not None:
        item["error"] = error

    if JOB_TABLE is not None:
        try:
            JOB_TABLE.put_item(Item=item)
        except Exception:
            LOCAL_JOB_STORE[job_id] = item
    else:
        LOCAL_JOB_STORE[job_id] = item
    return item


def _get_job(job_id: str) -> dict[str, Any] | None:
    if JOB_TABLE is not None:
        try:
            record = JOB_TABLE.get_item(Key={"job_id": job_id}).get("Item")
            if record:
                return record
        except Exception:
            pass
    return LOCAL_JOB_STORE.get(job_id)


def _execute_analysis_job(job_id: str, request: dict[str, Any]) -> None:
    _write_job(job_id, status="processing", request=request)
    try:
        df = _read_dataframe_from_path(request["data_path"])
        if df.empty:
            raise ValueError("CSV file is empty.")

        rows = df.to_dict(orient="records")
        product = request.get("product")
        channel = request.get("channel")
        if product:
            rows = [row for row in rows if str(row.get("product", "")).lower() == str(product).lower()]
        if channel:
            rows = [row for row in rows if str(row.get("channel", "")).lower() == str(channel).lower()]

        report = run_orchestrator(rows)
        _write_job(job_id, status="completed", request=request, result=report)
        log_event("nps_analysis.response", nps=report["executive_summary"]["nps"])
    except Exception as exc:
        _write_job(job_id, status="failed", request=request, error=str(exc))
        log_event("nps_analysis.job_failed", job_id=job_id, error=str(exc))


@app.get("/")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "nps-analyst"}


@app.post("/analyze")
def analyze(request: AnalyzeRequest) -> dict[str, Any]:
    log_event("nps_analysis.request", data_path=request.data_path)

    try:
        df = _read_dataframe_from_path(request.data_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"CSV file not found: {request.data_path}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unable to read CSV: {exc}") from exc

    if df.empty:
        raise HTTPException(status_code=400, detail="CSV file is empty.")

    rows = df.to_dict(orient="records")
    if request.product:
        rows = [row for row in rows if str(row.get("product", "")).lower() == str(request.product).lower()]
    if request.channel:
        rows = [row for row in rows if str(row.get("channel", "")).lower() == str(request.channel).lower()]

    report = run_orchestrator(rows)
    log_event("nps_analysis.response", nps=report["executive_summary"]["nps"])
    return report


@app.post("/upload")
async def upload_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")
    stored = _store_uploaded_file(file)
    return stored


@app.post("/analyze-job")
@app.post("/jobs")
def create_analysis_job(request: AnalyzeRequest) -> dict[str, Any]:
    payload = request.model_dump() if hasattr(request, "model_dump") else request.dict()
    job_id = str(uuid.uuid4())
    _write_job(job_id, status="queued", request=payload)
    queue_url = os.getenv("NPS_ANALYSIS_QUEUE_URL")
    if queue_url:
        try:
            sqs = boto3.client("sqs", region_name=os.getenv("AWS_REGION", "us-east-1"))
            sqs.send_message(
                QueueUrl=queue_url,
                MessageBody=json.dumps({"job_id": job_id, "request": payload}),
            )
        except Exception as exc:
            _write_job(job_id, status="failed", request=payload, error=f"Unable to queue analysis job: {exc}")
            raise HTTPException(status_code=503, detail="Unable to queue analysis job.") from exc
        return {"job_id": job_id, "status": "queued"}

    _execute_analysis_job(job_id, payload)
    job = _get_job(job_id)
    return {"job_id": job_id, "status": job.get("status", "unknown") if job else "unknown"}


@app.get("/jobs/{job_id}")
@app.get("/jobs/{job_id}/result")
def get_analysis_job(job_id: str) -> Any:
    job = _get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
    response = _job_item_to_response(job)
    if response["status"] in {"queued", "processing"}:
        return JSONResponse(status_code=202, content=response, headers={"Retry-After": "3"})
    return response


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    from mangum import Mangum

    asgi_handler = Mangum(app)
    return asgi_handler(event, context)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)
