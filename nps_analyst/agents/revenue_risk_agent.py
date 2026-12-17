from __future__ import annotations

from strands import Agent

from nps_analyst.agent_runtime import make_agent
from nps_analyst.tools.revenue_tools import find_score_comment_mismatches, get_revenue_at_risk, get_theme_hits


def build_churn_risk_agent() -> Agent:
    return make_agent(
        name="ChurnRiskAgent",
        description="Quantifies how much revenue is at risk and validates whether customer comments match the score they gave.",
        system_prompt=(
            "You are the ChurnRiskAgent. Use the revenue and mismatch tools to quantify the risk and call out mismatches that suggest real churn pressure."
        ),
        tools=[get_revenue_at_risk, find_score_comment_mismatches, get_theme_hits],
    )
