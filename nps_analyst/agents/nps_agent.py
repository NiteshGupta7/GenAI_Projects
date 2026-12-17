from __future__ import annotations

from strands import Agent

from nps_analyst.agent_runtime import make_agent
from nps_analyst.tools.survey_tools import get_nps_by_segment, get_nps_overview


def build_score_analyst_agent() -> Agent:
    return make_agent(
        name="ScoreAnalystAgent",
        description="Measures how bad the NPS drop is and drills into promoter/passive/detractor segments.",
        system_prompt=(
            "You are the ScoreAnalystAgent. Use the provided tools to calculate the NPS overview and segment drill-down. "
            "Return an answer focused on how bad the drop is and which segment is driving it."
        ),
        tools=[get_nps_overview, get_nps_by_segment],
    )
