from __future__ import annotations

import json
from typing import Any

from nps_analyst.config import CHURN_RATES
from nps_analyst.core import _detect_theme, classify_score


def get_revenue_at_risk(rows: list[dict[str, Any]] | str) -> dict[str, Any]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    total = 0.0
    by_product: dict[str, float] = {}
    for row in rows:
        try:
            revenue = float(row.get("annual_revenue_inr") or 0)
        except (TypeError, ValueError):
            continue
        segment = classify_score(row.get("score"))
        if segment == "invalid":
            continue
        risk = revenue * CHURN_RATES[segment]
        total += risk
        product = str(row.get("product") or "Unknown")
        by_product[product] = by_product.get(product, 0.0) + risk
    return {
        "agent": "ChurnRiskAgent",
        "total_risk": round(total, 2),
        "by_product": [
            {"product": product, "revenue_at_risk": round(value, 2)}
            for product, value in sorted(by_product.items(), key=lambda item: item[1], reverse=True)
        ],
    }


def find_score_comment_mismatches(rows: list[dict[str, Any]] | str) -> list[dict[str, Any]]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    mismatches: list[dict[str, Any]] = []
    for row in rows:
        comment = str(row.get("comment") or "")
        score = int(row.get("score", 0))
        if comment and score >= 9 and any(word in comment.lower() for word in ["bad", "slow", "problem", "issue", "broken", "fail", "cannot", "unable"]):
            mismatches.append({"response_id": row.get("response_id", "unknown"), "score": score, "comment": comment, "reason": "high score but negative wording"})
        elif comment and score <= 6 and any(word in comment.lower() for word in ["great", "love", "excellent", "helpful", "smooth", "easy"]):
            mismatches.append({"response_id": row.get("response_id", "unknown"), "score": score, "comment": comment, "reason": "low score but positive wording"})
    return mismatches


def get_theme_hits(rows: list[dict[str, Any]] | str) -> dict[str, int]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    counts: dict[str, int] = {}
    for row in rows:
        for theme in _detect_theme(str(row.get("comment") or "")):
            counts[theme] = counts.get(theme, 0) + 1
    return counts
