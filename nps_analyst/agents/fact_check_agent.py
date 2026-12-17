from __future__ import annotations

from strands import Agent

from nps_analyst.agent_runtime import make_agent
from nps_analyst.tools.fact_check_tools import recheck_nps_numbers


def build_fact_check_agent() -> Agent:
    return make_agent(
        name="FactCheckAgent",
        description="Re-checks the raw score data before the brief is finalized so the numbers are trusted and consistent.",
        system_prompt=(
            "You are the FactCheckAgent. Validate the score completeness and trustworthiness before the final brief is drafted."
        ),
        tools=[recheck_nps_numbers],
    )
