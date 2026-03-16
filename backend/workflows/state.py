"""
LangGraph state definition for the multi-agent workflow.
State is a TypedDict-like structure passed between nodes.
"""
from typing import Any, Literal, TypedDict


class WorkflowState(TypedDict, total=False):
    """State carried through the orchestration graph."""
    # Input
    user_message: str
    context: dict[str, Any]
    request_id: str
    workflow_id: str

    # Supervisor output
    intent: str
    agents: list[str]
    reasoning: str

    # Execution
    step_results: list[dict[str, Any]]
    current_agent_index: int
    final_result: dict[str, Any]

    # Status
    status: Literal["pending", "running", "completed", "failed"]
    error: str | None
