from __future__ import annotations

import json
from typing import Any

from nps_analyst.core import _detect_theme


def get_comment_themes(rows: list[dict[str, Any]] | str) -> list[dict[str, Any]]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    theme_counts: dict[str, int] = {}
    for row in rows:
        comment = str(row.get("comment") or "")
        for theme in _detect_theme(comment):
            theme_counts[theme] = theme_counts.get(theme, 0) + 1
    return [{"theme": theme, "count": count} for theme, count in sorted(theme_counts.items(), key=lambda item: (-item[1], item[0]))]


def get_theme_examples(rows: list[dict[str, Any]] | str, theme: str) -> list[str]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    examples: list[str] = []
    for row in rows:
        comment = str(row.get("comment") or "")
        if theme in _detect_theme(comment):
            examples.append(comment)
    return examples[:5]
