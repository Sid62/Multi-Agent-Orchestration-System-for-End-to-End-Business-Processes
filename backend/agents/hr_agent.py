"""
HR Agent: handles employee onboarding, leave, policies, and other HR-related requests.
Returns structured JSON suitable for storage and downstream agents.
"""
from typing import Any

from backend.agents.base import invoke_llm
from backend.logging_config import get_logger

logger = get_logger(__name__)

HR_SYSTEM = """You are an HR Agent in a business process system. You handle:
- Employee onboarding (checklists, documents, accounts)
- Leave requests and policies
- HR policies and guidelines
- Any human-resources-related query

Always respond with a valid JSON object only (no markdown, no extra text). Use this structure:
{
  "agent": "hr",
  "summary": "One-line summary of what was done or advised",
  "action_items": ["item1", "item2"],
  "data": { ... any structured data relevant to the request ... },
  "status": "completed"
}

If the request is not HR-related, set "status": "not_applicable" and put explanation in "summary"."""


def run_hr_agent(user_message: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute HR agent and return structured JSON."""
    context = context or {}
    user_prompt = f"User request: {user_message}"
    if context:
        user_prompt += f"\nContext: {context}"
    out = invoke_llm(HR_SYSTEM, user_prompt, expect_json=True)
    if not out.get("success"):
        return {"agent": "hr", "summary": "HR agent failed", "status": "error", "error": out.get("error") or out.get("parse_error")}
    out.setdefault("agent", "hr")
    out.setdefault("status", "completed")
    return out
