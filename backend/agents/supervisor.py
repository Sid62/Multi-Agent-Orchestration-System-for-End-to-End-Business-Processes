"""
Supervisor Agent: decomposes the user request and decides which specialized agents
to call and in what order. Returns a structured plan as JSON.
"""
from typing import Any

from backend.agents.base import invoke_llm
from backend.logging_config import get_logger
from backend.models.schemas import AgentType

logger = get_logger(__name__)

SUPERVISOR_SYSTEM = """You are a Supervisor Agent for a business process orchestration system.
Your role is to analyze the user's business request and produce a structured execution plan.

Available specialized agents:
- hr: Human Resources (employee onboarding, leave, policies, HR queries)
- finance: Finance (reports, budgets, refunds, invoices, financial data)
- operations: Operations (processes, logistics, inventory, fulfillment)
- report: Report (aggregate data into reports, summaries, dashboards)

Output ONLY a valid JSON object with this exact structure (no markdown, no extra text):
{
  "intent": "short summary of what the user wants",
  "agents": ["agent_name1", "agent_name2", ...],
  "reasoning": "brief explanation of why this sequence"
}

Use only agent names: hr, finance, operations, report. Order matters: list agents in the order they should run.
If the request is unclear or not business-related, set "agents" to [] and explain in "reasoning"."""


def run_supervisor(user_message: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Run the supervisor to get an execution plan. Returns dict with intent, agents list, reasoning.
    """
    context = context or {}
    user_prompt = f"User request: {user_message}"
    if context:
        user_prompt += f"\nContext: {context}"
    out = invoke_llm(SUPERVISOR_SYSTEM, user_prompt, expect_json=True)
    if out.get("success") and "agents" in out:
        # Normalize agent names to enum-like strings
        agents = [a.strip().lower() for a in out.get("agents", [])]
        out["agents"] = [a for a in agents if a in ("hr", "finance", "operations", "report")]
        return out
    # Fallback: single agent based on keywords
    msg_lower = user_message.lower()
    if any(k in msg_lower for k in ["onboard", "employee", "hr", "leave", "policy"]):
        out["agents"] = ["hr"]
        out["intent"] = out.get("intent", "HR-related request")
    elif any(k in msg_lower for k in ["refund", "report", "financial", "invoice", "budget"]):
        out["agents"] = ["finance"]
        out["intent"] = out.get("intent", "Finance-related request")
    elif any(k in msg_lower for k in ["process", "operation", "inventory", "fulfill"]):
        out["agents"] = ["operations"]
        out["intent"] = out.get("intent", "Operations-related request")
    else:
        out["agents"] = ["report"]
        out["intent"] = out.get("intent", "General report/summary")
    return out
