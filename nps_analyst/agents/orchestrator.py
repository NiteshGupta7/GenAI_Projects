from __future__ import annotations

import asyncio
import json
from typing import Any

from strands import Agent

from nps_analyst.agent_runtime import make_agent, write_html_report
from nps_analyst.core import build_report
from nps_analyst.tools.fact_check_tools import recheck_nps_numbers
from nps_analyst.tools.revenue_tools import get_revenue_at_risk
from nps_analyst.tools.theme_tools import get_comment_themes
from nps_analyst.tools.survey_tools import get_nps_by_segment, get_nps_overview


def build_orchestrator_agent():
    return make_agent(
        name="OrchestratorAgent",
        description="Director of CX. Calls each specialist tool and writes the final brief in one pass.",
        system_prompt=(
            "You are the OrchestratorAgent, the director of CX. Use the specialist tools in parallel, then synthesize a final NPS brief. "
            "The final output must be a single-page brief, using the exact NPS details, theme drivers, revenue risk, and actions. "
            "Use GREEN, AMBER, RED labels only in the brief and keep the wording crisp and executive-ready."
        ),
        tools=[get_nps_overview, get_comment_themes, get_revenue_at_risk, recheck_nps_numbers, get_nps_by_segment],
    )


def orchestrator_agent_result(rows: list[dict[str, Any]]) -> dict[str, Any]:
    payload = json.dumps(rows)
    nps_result = get_nps_overview(payload)
    theme_result = {"agent": "VoiceOfCustomerAgent", "themes": get_comment_themes(payload)}
    risk_result = get_revenue_at_risk(payload)
    fact_result = recheck_nps_numbers(payload)

    report = build_report(rows)
    report["agent_outputs"] = {
        "nps_agent": nps_result,
        "theme_agent": theme_result,
        "revenue_risk_agent": risk_result,
        "fact_check_agent": fact_result,
    }
    report["summary"] = (
        f"NPS={report['executive_summary']['nps']} | Revenue at risk={risk_result.get('total_risk', 0)} | "
        f"Top theme={theme_result['themes'][0]['theme'] if theme_result.get('themes') else 'none'}"
    )
    report["agent"] = "OrchestratorAgent"
    return report


async def _collect_specialist_results(rows: list[dict[str, Any]]) -> dict[str, Any]:
    payload = json.dumps(rows)
    nps_task = asyncio.to_thread(get_nps_overview, payload)
    theme_task = asyncio.to_thread(get_comment_themes, payload)
    risk_task = asyncio.to_thread(get_revenue_at_risk, payload)
    fact_task = asyncio.to_thread(recheck_nps_numbers, payload)

    nps_result, theme_result, risk_result, fact_result = await asyncio.gather(
        nps_task,
        theme_task,
        risk_task,
        fact_task,
    )
    return {
        "nps": nps_result,
        "themes": {"agent": "VoiceOfCustomerAgent", "themes": theme_result},
        "risk": risk_result,
        "fact": fact_result,
    }


def run_orchestrator(rows: list[dict[str, Any]]) -> dict[str, Any]:
    specialist = asyncio.run(_collect_specialist_results(rows))
    report = build_report(rows)
    report["agent_outputs"] = {
        "nps_agent": specialist["nps"],
        "theme_agent": specialist["themes"],
        "revenue_risk_agent": specialist["risk"],
        "fact_check_agent": specialist["fact"],
    }
    report["summary"] = (
        f"NPS={report['executive_summary']['nps']} | Revenue at risk={specialist['risk'].get('total_risk', 0)} | "
        f"Top theme={specialist['themes']['themes'][0]['theme'] if specialist['themes'].get('themes') else 'none'}"
    )
    report["agent"] = "OrchestratorAgent"
    write_html_report(report)
    return report


# Backward-compatible function name used by the API wrapper.
def orchestrator_agent(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return run_orchestrator(rows)
