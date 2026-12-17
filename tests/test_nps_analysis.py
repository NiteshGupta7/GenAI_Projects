import os
import time
from pathlib import Path

from fastapi.testclient import TestClient

import app as app_module
from app import app
from nps_analyst.core import compute_nps, build_report
from nps_analyst.agent_runtime import write_html_report


def test_compute_nps_uses_standard_rules():
    scores = [10, 9, 8, 7, 6, 0, 5, 4]
    assert compute_nps(scores) == -25.0


def test_build_report_contains_expected_sections():
    rows = [
        {"score": 10, "comment": "Excellent service", "annual_revenue_inr": 5000, "product": "Savings Account", "channel": "Branch"},
        {"score": 8, "comment": "Okay but slow", "annual_revenue_inr": 20000, "product": "Credit Card", "channel": "App"},
        {"score": 4, "comment": "OTP failed", "annual_revenue_inr": 30000, "product": "Savings Account", "channel": "App"},
    ]
    report = build_report(rows)
    assert report["executive_summary"]["nps"] == 0.0
    assert "validation" in report
    assert "callback_list" in report


def test_html_report_uses_writable_path_in_lambda(monkeypatch):
    monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "nps-analyst-test")
    report_path = Path(write_html_report({"executive_summary": {}, "summary": "Test report"}))
    try:
        assert report_path == Path("/tmp/nps_brief_report.html")
        assert report_path.is_file()
    finally:
        report_path.unlink(missing_ok=True)


def test_get_analysis_job_returns_accepted_while_processing(monkeypatch):
    monkeypatch.setattr(
        app_module,
        "_get_job",
        lambda job_id: {
            "job_id": job_id,
            "status": "processing",
            "created_at": "2026-10-30T00:00:00+00:00",
            "updated_at": "2026-10-30T00:00:01+00:00",
        },
    )

    response = TestClient(app).get("/jobs/pending-job")

    assert response.status_code == 202
    assert response.headers["retry-after"] == "3"
    assert response.json()["status"] == "processing"
    assert "result" not in response.json()


def test_async_job_trigger_and_fetch_round_trip(tmp_path):
    csv_path = tmp_path / "nps.csv"
    csv_path.write_text(
        "score,comment,annual_revenue_inr,product,channel\n"
        "10,Great service,5000,Savings Account,Branch\n"
        "4,OTP failed,30000,Savings Account,App\n",
        encoding="utf-8",
    )

    client = TestClient(app)
    response = client.post("/analyze-job", json={"data_path": str(csv_path)})
    assert response.status_code == 200
    job = response.json()
    assert "job_id" in job
    assert job["status"] in {"queued", "processing", "completed"}

    for _ in range(30):
        poll = client.get(f"/jobs/{job['job_id']}")
        if poll.status_code == 200 and poll.json().get("status") in {"completed", "failed"}:
            break
        time.sleep(0.2)

    payload = client.get(f"/jobs/{job['job_id']}").json()
    assert payload["job_id"] == job["job_id"]
    assert payload["status"] in {"completed", "failed"}
    if payload["status"] == "completed":
        assert "result" in payload
        assert payload["result"]["executive_summary"]["nps"] is not None


def test_upload_csv_returns_stored_path():
    client = TestClient(app)
    csv_bytes = b"score,comment\n10,Great service\n4,OTP failed\n"
    response = client.post("/upload", files={"file": ("nps.csv", csv_bytes, "text/csv")})
    assert response.status_code == 200
    payload = response.json()
    assert payload["filename"] == "nps.csv"
    assert payload["storage"] in {"local", "s3"}
    assert payload["data_path"]
