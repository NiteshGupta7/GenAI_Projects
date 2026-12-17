from __future__ import annotations

import json
from typing import Any

from strands import tool

from nps_analyst.services.revenue_service import find_score_comment_mismatches as find_score_comment_mismatches_service
from nps_analyst.services.revenue_service import get_revenue_at_risk as get_revenue_at_risk_service
from nps_analyst.services.revenue_service import get_theme_hits as get_theme_hits_service


@tool
def get_revenue_at_risk(rows_json: str) -> dict[str, Any]:
    return get_revenue_at_risk_service(json.loads(rows_json))


@tool
def find_score_comment_mismatches(rows_json: str) -> list[dict[str, Any]]:
    return find_score_comment_mismatches_service(json.loads(rows_json))


@tool
def get_theme_hits(rows_json: str) -> dict[str, int]:
    return get_theme_hits_service(json.loads(rows_json))


def revenue_at_risk(rows: list[dict[str, Any]]) -> float:
    return get_revenue_at_risk_service(rows)["total_risk"]
