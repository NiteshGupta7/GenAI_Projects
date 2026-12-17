from __future__ import annotations

import json
from typing import Any

from nps_analyst.core import classify_score, compute_nps


def get_nps_overview(rows: list[dict[str, Any]] | str) -> dict[str, Any]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    scores = [int(row.get("score")) for row in rows if row.get("score") is not None]
    promoters = sum(1 for s in scores if 9 <= int(s) <= 10)
    passives = sum(1 for s in scores if 7 <= int(s) <= 8)
    detractors = sum(1 for s in scores if 0 <= int(s) <= 6)
    return {
        "agent": "ScoreAnalystAgent",
        "nps": compute_nps(scores),
        "promoters": promoters,
        "passives": passives,
        "detractors": detractors,
        "segment_counts": {"promoters": promoters, "passives": passives, "detractors": detractors},
    }


def get_nps_by_segment(rows: list[dict[str, Any]] | str, segment: str) -> list[dict[str, Any]]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    selected = [row for row in rows if classify_score(row.get("score")) == segment]
    return [{
        "response_id": row.get("response_id", "unknown"),
        "score": int(row.get("score", 0)),
        "product": row.get("product"),
        "channel": row.get("channel"),
        "comment": row.get("comment"),
        "annual_revenue_inr": row.get("annual_revenue_inr"),
    } for row in selected]
