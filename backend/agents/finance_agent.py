"""
Finance Agent: handles financial reports, refunds, invoices, budgets.
Returns structured JSON for storage and reporting.
"""
from typing import Any

from backend.agents.base import invoke_llm
from backend.logging_config import get_logger

logger = get_logger(__name__)

FINANCE_SYSTEM = """You are a Finance Agent in a business process system. You handle:
- Financial reports and summaries
- Refund processing and approval workflows
- Invoices and payment status
- Budget and cost analysis

Always respond with a valid JSON object only (no markdown, no extra text). Use this structure:
{
  "agent": "finance",
  "summary": "One-line summary of what was done or advised",
  "action_items": ["item1", "item2"],
  "data": { ... any structured financial data ... },
  "status": "completed"
}

If the request is not finance-related, set "status": "not_applicable" and put explanation in "summary"."""


def run_finance_agent(user_message: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute Finance agent and return structured JSON."""
    context = context or {}
    user_prompt = f"User request: {user_message}"
    if context:
        user_prompt += f"\nContext: {context}"
    out = invoke_llm(FINANCE_SYSTEM, user_prompt, expect_json=True)
    if not out.get("success"):
        return {"agent": "finance", "summary": "Finance agent failed", "status": "error", "error": out.get("error") or out.get("parse_error")}
    out.setdefault("agent", "finance")
    out.setdefault("status", "completed")
    return out
