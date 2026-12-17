from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
from strands import Agent
from strands.models.openai import OpenAIModel

from nps_analyst.config import MODEL_NAME


DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "nps_survey.csv"


@lru_cache(maxsize=1)
def load_cached_survey_rows(csv_path: str = str(DATA_PATH)) -> list[dict[str, Any]]:
    df = pd.read_csv(csv_path)
    rows: list[dict[str, Any]] = []
    for row in df.to_dict(orient="records"):
        score = row.get("score")
        if score is None:
            continue
        try:
            row["score"] = int(score)
        except (TypeError, ValueError):
            continue
        if row["score"] < 0 or row["score"] > 10:
            continue
        rows.append(row)
    return rows


def get_model() -> OpenAIModel:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is required to run the agent layer.")

    return OpenAIModel(
        client_args={
            "api_key": api_key,
            "max_retries": 3,
        },
        model_id=os.getenv("OPENAI_MODEL", MODEL_NAME or "gpt-4o-mini"),
        params={"temperature": 0.2},
    )


def make_agent(name: str, description: str, system_prompt: str, tools: list[Any] | None = None) -> Agent:
    return Agent(
        name=name,
        description=description,
        model=get_model(),
        tools=tools or [],
        system_prompt=system_prompt,
        callback_handler=None,
    )


def write_html_report(report: dict[str, Any], output_path: str | None = None) -> str:
    color = {
        "GREEN": "#e8f5e9",
        "AMBER": "#fff8e1",
        "RED": "#ffebee",
    }
    severity = str(report.get("executive_summary", {}).get("severity", "GREEN")).upper()
    bg = color.get(severity, "#eef2ff")
    title = report.get("summary") or "NPS brief"
    if output_path:
        target = output_path
    elif os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        target = "/tmp/nps_brief_report.html"
    else:
        target = str(Path(__file__).resolve().parents[1] / "data" / "nps_brief_report.html")
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    html = f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"UTF-8\" />
  <title>NPS Brief</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 0; background: #f3f4f6; color: #111827; }}
    .page {{ max-width: 1100px; margin: 32px auto; background: {bg}; border: 1px solid #d1d5db; border-radius: 16px; padding: 32px; box-shadow: 0 8px 24px rgba(0,0,0,0.08); }}
    h1 {{ margin-top: 0; font-size: 2.2rem; }}
    .pill {{ display: inline-block; padding: 6px 12px; border-radius: 999px; background: #ffffffcc; font-weight: 700; border: 1px solid #d1d5db; }}
    .grid {{ display: grid; grid-template-columns: repeat(3, minmax(180px, 1fr)); gap: 16px; margin: 20px 0; }}
    .card {{ background: rgba(255,255,255,0.55); border: 1px solid #d1d5db; border-radius: 12px; padding: 16px; }}
    .big {{ font-size: 2rem; font-weight: 700; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ border: 1px solid #d1d5db; padding: 10px 12px; text-align: left; }}
    th {{ background: rgba(255,255,255,0.5); }}
  </style>
</head>
<body>
  <div class=\"page\">
    <div class=\"pill\">{severity} ALERT</div>
    <h1>NPS Brief</h1>
    <p>{title}</p>
    <div class=\"grid\">
      <div class=\"card\"><div>NPS</div><div class=\"big\">{report.get('executive_summary', {}).get('nps', 0)}</div></div>
      <div class=\"card\"><div>Promoters</div><div class=\"big\">{report.get('executive_summary', {}).get('promoters', 0)}</div></div>
      <div class=\"card\"><div>Detractors</div><div class=\"big\">{report.get('executive_summary', {}).get('detractors', 0)}</div></div>
    </div>
    <h2>Executive summary</h2>
    <p>{report.get('executive_summary', {}).get('key_message', '')}</p>
    <h2>Key drivers</h2>
    <table>
      <tr><th>Theme</th><th>Evidence</th></tr>
      {''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k,v in (report.get('root_cause_themes', {}).get('themes', [])[:5] or []))}
    </table>
    <h2>Priority actions</h2>
    <ul>
      {''.join(f'<li>{item}</li>' for item in [p.get('issue','') for p in report.get('fix_priorities', [])[:5]])}
    </ul>
  </div>
</body>
</html>
"""
    Path(target).write_text(html, encoding="utf-8")
    return target


def _coerce_rows(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return []
    if isinstance(raw, list):
        return raw
    return []
