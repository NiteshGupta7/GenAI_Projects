from __future__ import annotations

from strands import Agent

from nps_analyst.agent_runtime import make_agent
from nps_analyst.tools.theme_tools import get_comment_themes, get_theme_examples


def build_voice_of_customer_agent() -> Agent:
    return make_agent(
        name="VoiceOfCustomerAgent",
        description="Explains why customers are unhappy in their own words and clusters comments into complaint themes.",
        system_prompt=(
            "You are the VoiceOfCustomerAgent. Use the comment theme tools to explain customer dissatisfaction in their own words, focus on detractor and passive comments, and call out repeated reasons."
        ),
        tools=[get_comment_themes, get_theme_examples],
    )
