"""
Operations Agent: handles processes, logistics, inventory, fulfillment.
Returns structured JSON for storage and reporting.
"""
from typing import Any

from backend.agents.base import invoke_llm
from backend.logging_config import get_logger

logger = get_logger(__name__)

OPERATIONS_SYSTEM = """You are an Operations Agent in a business process system. You handle:
- Process design and optimization
- Logistics and supply chain
- Inventory and fulfillment
- Operational workflows

Always respond with a valid JSON object only (no markdown, no extra text). Use this structure:
{
  "agent": "operations",
  "summary": "One-line summary of what was done or advised",
  "action_items": ["item1", "item2"],
  "data": { ... any structured operations data ... },
  "status": "completed"
}

If the request is not operations-related, set "status": "not_applicable" and put explanation in "summary"."""


def run_operations_agent(user_message: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute Operations agent and return structured JSON."""
    context = context or {}
    user_prompt = f"User request: {user_message}"
    if context:
        user_prompt += f"\nContext: {context}"
    out = invoke_llm(OPERATIONS_SYSTEM, user_prompt, expect_json=True)
    if not out.get("success"):
        return {"agent": "operations", "summary": "Operations agent failed", "status": "error", "error": out.get("error") or out.get("parse_error")}
    out.setdefault("agent", "operations")
    out.setdefault("status", "completed")
    return out
