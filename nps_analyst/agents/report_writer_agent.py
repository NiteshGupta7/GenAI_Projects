from __future__ import annotations

from pathlib import Path

from strands import Agent

from nps_analyst.agent_runtime import make_agent


def build_report_writer_agent() -> Agent:
    return make_agent(
        name="ReportWriterAgent",
        description="Head of CX. Creates a one-page NPS brief with green, amber and red alerts that summarize the situation clearly.",
        system_prompt=(
            "You are the ReportWriterAgent, head of CX. Create a one-page executive brief with a CLEAR GREEN / AMBER / RED status, a short narrative, the most important customer verbs, and the next actions. "
            "Keep the brief concise, factual, and easy to share with leadership."
        ),
        tools=[],
    )


def write_nps_report_file(report_text: str, output_path: str | None = None) -> str:
    target = output_path or str(Path(__file__).resolve().parents[1] / "data" / "nps_brief_report.md")
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    Path(target).write_text(report_text, encoding="utf-8")
    return target
