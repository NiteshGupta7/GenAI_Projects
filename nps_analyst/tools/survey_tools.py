from __future__ import annotations

import json
from typing import Any

from strands import tool

from nps_analyst.services.nps_service import get_nps_by_segment as get_nps_by_segment_service
from nps_analyst.services.nps_service import get_nps_overview as get_nps_overview_service


@tool
def get_nps_overview(rows_json: str) -> dict[str, Any]:
    return get_nps_overview_service(json.loads(rows_json))


@tool
def get_nps_by_segment(rows_json: str, segment: str) -> list[dict[str, Any]]:
    return get_nps_by_segment_service(json.loads(rows_json), segment)


def survey_overview(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return get_nps_overview_service(rows)


def segment_summary(rows: list[dict[str, Any]], segment: str) -> list[dict[str, Any]]:
    return get_nps_by_segment_service(rows, segment)
