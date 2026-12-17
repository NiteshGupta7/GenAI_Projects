from __future__ import annotations

import json
from typing import Any

from strands import tool

from nps_analyst.services.theme_service import get_comment_themes as get_comment_themes_service
from nps_analyst.services.theme_service import get_theme_examples as get_theme_examples_service


@tool
def get_comment_themes(rows_json: str) -> list[dict[str, Any]]:
    return get_comment_themes_service(json.loads(rows_json))


@tool
def get_theme_examples(rows_json: str, theme: str) -> list[str]:
    return get_theme_examples_service(json.loads(rows_json), theme)


def extract_themes(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in get_comment_themes_service(rows):
        counts[item["theme"]] = item["count"]
    return counts
