"""
Report Agent: aggregates outputs from other agents into a final report or summary.
Can also handle standalone "generate a report" style requests.
"""
from typing import Any

from backend.agents.base import invoke_llm
from backend.logging_config import get_logger

logger = get_logger(__name__)

REPORT_SYSTEM = """You are a Report Agent in a business process system. You:
- Aggregate results from other agents into a clear report or summary
- Generate standalone reports when the user asks for a report/dashboard/summary
- Format information in a professional, readable way

Always respond with a valid JSON object only (no markdown, no extra text). Use this structure:
{
  "agent": "report",
  "summary": "One-line summary of the report",
  "sections": [{ "title": "...", "content": "..." }],
  "data": { ... any structured report data ... },
  "status": "completed"
}

If you are given prior agent outputs to aggregate, include their key points in "sections" and "data"."""


def run_report_agent(
    user_message: str,
    context: dict[str, Any] | None = None,
    prior_outputs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute Report agent; optionally pass prior_outputs from other agents to aggregate."""
    context = context or {}
    prior_outputs = prior_outputs or []
    user_prompt = f"User request: {user_message}"
    if context:
        user_prompt += f"\nContext: {context}"
    if prior_outputs:
        user_prompt += "\n\nPrior agent outputs to incorporate into the report:\n" + str(prior_outputs)
    out = invoke_llm(REPORT_SYSTEM, user_prompt, expect_json=True)
    if not out.get("success"):
        return {"agent": "report", "summary": "Report agent failed", "status": "error", "error": out.get("error") or out.get("parse_error")}
    out.setdefault("agent", "report")
    out.setdefault("status", "completed")
    return out
