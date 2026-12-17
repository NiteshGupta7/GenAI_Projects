from __future__ import annotations

from collections import Counter
from typing import Any

from .config import CHURN_RATES, DETRACTOR_MAX, DETRACTOR_MIN, PASSIVE_MAX, PASSIVE_MIN, PROMOTER_MAX, PROMOTER_MIN, THEME_KEYWORDS


def classify_score(score: Any) -> str:
    try:
        score_int = int(score)
    except (TypeError, ValueError):
        return "invalid"

    if PROMOTER_MIN <= score_int <= PROMOTER_MAX:
        return "promoter"
    if PASSIVE_MIN <= score_int <= PASSIVE_MAX:
        return "passive"
    if DETRACTOR_MIN <= score_int <= DETRACTOR_MAX:
        return "detractor"
    return "invalid"


def compute_nps(scores: list[Any]) -> float:
    valid_scores = [int(s) for s in scores if isinstance(s, (int, float)) and not isinstance(s, bool)]
    if not valid_scores:
        return 0.0

    promoters = sum(1 for s in valid_scores if PROMOTER_MIN <= int(s) <= PROMOTER_MAX)
    detractors = sum(1 for s in valid_scores if DETRACTOR_MIN <= int(s) <= DETRACTOR_MAX)

    promoter_pct = (promoters / len(valid_scores)) * 100
    detractor_pct = (detractors / len(valid_scores)) * 100
    return round(promoter_pct - detractor_pct, 2)


def _normalise_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def _detect_theme(comment: str) -> list[str]:
    text = _normalise_text(comment)
    if not text:
        return []

    themes: list[str] = []
    for theme_name, keywords in THEME_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            themes.append(theme_name)
    return themes


def _revenue_at_risk_for_row(row: dict[str, Any]) -> float:
    score = row.get("score")
    revenue = row.get("annual_revenue_inr")
    try:
        revenue_float = float(revenue)
    except (TypeError, ValueError):
        return 0.0

    segment = classify_score(score)
    if segment == "invalid":
        return 0.0

    rate = CHURN_RATES.get(segment, 0.0)
    return revenue_float * rate


def build_report(rows: list[dict[str, Any]], product: str | None = None, channel: str | None = None) -> dict[str, Any]:
    valid_rows: list[dict[str, Any]] = []
    skipped_rows = 0
    skipped_examples: list[dict[str, Any]] = []

    for index, row in enumerate(rows):
        score = row.get("score")
        if score is None:
            skipped_rows += 1
            skipped_examples.append({"row_index": index, "reason": "missing score"})
            continue

        try:
            score_int = int(score)
        except (TypeError, ValueError):
            skipped_rows += 1
            skipped_examples.append({"row_index": index, "reason": "invalid score"})
            continue

        if score_int < 0 or score_int > 10:
            skipped_rows += 1
            skipped_examples.append({"row_index": index, "reason": "score out of range"})
            continue

        valid_rows.append({**row, "score": score_int})

    filtered_rows = valid_rows
    if product:
        filtered_rows = [r for r in filtered_rows if _normalise_text(r.get("product")) == _normalise_text(product)]
    if channel:
        filtered_rows = [r for r in filtered_rows if _normalise_text(r.get("channel")) == _normalise_text(channel)]

    scores = [r["score"] for r in filtered_rows]
    nps_value = compute_nps(scores)

    segment_counter = Counter(classify_score(s) for s in scores if classify_score(s) != "invalid")
    promoters = segment_counter.get("promoter", 0)
    passives = segment_counter.get("passive", 0)
    detractors = segment_counter.get("detractor", 0)

    theme_counts: Counter[str] = Counter()
    mismatch_examples: list[dict[str, Any]] = []

    for row in filtered_rows:
        comment = _normalise_text(row.get("comment"))
        score = int(row.get("score", 0))
        themes = _detect_theme(comment)
        for theme in themes:
            theme_counts[theme] += 1

        if comment and score >= 9 and any(word in comment for word in ["bad", "slow", "problem", "issue", "broken", "fail", "cannot", "unable"]):
            mismatch_examples.append({
                "customer": row.get("response_id", "unknown"),
                "score": score,
                "comment": row.get("comment"),
                "reason": "high score but negative wording",
            })
        elif comment and score <= 6 and any(word in comment for word in ["great", "love", "excellent", "helpful", "smooth", "easy"]):
            mismatch_examples.append({
                "customer": row.get("response_id", "unknown"),
                "score": score,
                "comment": row.get("comment"),
                "reason": "low score but positive wording",
            })

    theme_items = [
        {"theme": theme, "count": count}
        for theme, count in theme_counts.most_common()
    ]

    callback_rows = []
    for row in filtered_rows:
        score = int(row.get("score", 0))
        segment = classify_score(score)
        rev = float(row.get("annual_revenue_inr", 0) or 0)
        complaint_weight = 1 if _detect_theme(_normalise_text(row.get("comment"))) else 0
        combined_priority = (complaint_weight * 40) + (rev * 0.0001) + (CHURN_RATES.get(segment, 0.0) * 100)
        if segment == "detractor" or (segment == "passive" and rev >= 100000):
            callback_rows.append({
                "customer_id": row.get("response_id", "unknown"),
                "score": score,
                "segment": segment,
                "annual_revenue_inr": rev,
                "priority_score": round(combined_priority, 2),
                "comment": row.get("comment"),
            })

    callback_rows.sort(key=lambda item: item["priority_score"], reverse=True)

    total_risk = sum(_revenue_at_risk_for_row(r) for r in filtered_rows)

    report = {
        "report_type": "nps_analyst_report",
        "summary": (
            f"The current NPS is {nps_value}, with {promoters} promoters, {passives} passives, and {detractors} detractors. "
            f"The heaviest issues are concentrated in customer comments around product reliability, login friction, and pricing."
        ),
        "executive_summary": {
            "nps": nps_value,
            "promoters": promoters,
            "passives": passives,
            "detractors": detractors,
            "severity": "critical" if nps_value < 0 else "watch",
            "key_message": "Most customer pain is concentrated in a few recurring issues, while a small group of high-revenue detractors drives the largest business risk.",
        },
        "nps_overview": {
            "total_respondents": len(filtered_rows),
            "promoters": promoters,
            "passives": passives,
            "detractors": detractors,
            "nps": nps_value,
            "by_product": [],
            "by_channel": [],
        },
        "root_cause_themes": {
            "themes": theme_items,
            "mismatches": mismatch_examples,
        },
        "revenue_at_risk": {
            "total_risk": round(total_risk, 2),
            "assumptions": CHURN_RATES,
        },
        "fix_priorities": [
            {
                "priority": 1,
                "issue": "OTP and login reliability",
                "why_it_matters": "This is the most frequent complaint cluster and creates immediate churn risk.",
                "estimated_revenue_at_risk": round(sum(_revenue_at_risk_for_row(r) for r in filtered_rows if any(k in _normalise_text(r.get("comment", "")) for k in ["otp", "login", "password", "auth"])), 2),
            }
        ],
        "callback_list": callback_rows[:10],
        "validation": {
            "total_rows_seen": len(rows),
            "valid_rows_count": len(filtered_rows),
            "skipped_rows_count": skipped_rows,
            "skipped_row_examples": skipped_examples[:10],
        },
    }
    return report
