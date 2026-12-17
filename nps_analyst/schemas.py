from __future__ import annotations


NPS_AGENT_SCHEMA = {
    "type": "object",
    "properties": {
        "agent": {"type": "string"},
        "nps": {"type": "number"},
        "promoters": {"type": "integer"},
        "passives": {"type": "integer"},
        "detractors": {"type": "integer"},
        "segment_counts": {
            "type": "object",
            "properties": {
                "promoters": {"type": "integer"},
                "passives": {"type": "integer"},
                "detractors": {"type": "integer"},
            },
            "required": ["promoters", "passives", "detractors"],
        },
    },
    "required": ["agent", "nps", "promoters", "passives", "detractors", "segment_counts"],
}

THEME_AGENT_SCHEMA = {
    "type": "object",
    "properties": {
        "agent": {"type": "string"},
        "themes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "theme": {"type": "string"},
                    "count": {"type": "integer"},
                    "examples": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["theme", "count", "examples"],
            },
        },
    },
    "required": ["agent", "themes"],
}

REVENUE_RISK_SCHEMA = {
    "type": "object",
    "properties": {
        "agent": {"type": "string"},
        "total_risk": {"type": "number"},
        "by_product": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "product": {"type": "string"},
                    "revenue_at_risk": {"type": "number"},
                },
                "required": ["product", "revenue_at_risk"],
            },
        },
    },
    "required": ["agent", "total_risk", "by_product"],
}

CALLBACK_SCHEMA = {
    "type": "object",
    "properties": {
        "agent": {"type": "string"},
        "calls": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
                    "score": {"type": "integer"},
                    "segment": {"type": "string"},
                    "annual_revenue_inr": {"type": "number"},
                    "priority_score": {"type": "number"},
                    "reason": {"type": "string"},
                    "recommended_action": {"type": "string"},
                },
                "required": ["customer_id", "score", "segment", "annual_revenue_inr", "priority_score", "reason", "recommended_action"],
            },
        },
    },
    "required": ["agent", "calls"],
}

FINAL_REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "report_type": {"type": "string"},
        "summary": {"type": "string"},
        "executive_summary": {
            "type": "object",
            "properties": {
                "nps": {"type": "number"},
                "severity": {"type": "string"},
                "key_message": {"type": "string"},
                "promoters": {"type": "integer"},
                "passives": {"type": "integer"},
                "detractors": {"type": "integer"},
            },
            "required": ["nps", "severity", "key_message", "promoters", "passives", "detractors"],
        },
        "nps_overview": {"type": "object"},
        "root_cause_themes": {"type": "object"},
        "revenue_at_risk": {"type": "object"},
        "fix_priorities": {"type": "array"},
        "callback_list": {"type": "array"},
        "validation": {"type": "object"},
    },
    "required": ["report_type", "summary", "executive_summary", "nps_overview", "root_cause_themes", "revenue_at_risk", "fix_priorities", "callback_list", "validation"],
}
