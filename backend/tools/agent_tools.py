"""
Shared tools that agents can use: memory search and optional persistence.
Kept minimal so all logic stays in agents/workflow.
"""
from typing import Any

from backend.memory.chroma_store import search_memory
from backend.memory.sqlite_store import save_workflow_step


def search_long_term_memory(query: str, top_k: int = 5) -> list[dict[str, Any]]:
    """Search Chroma for relevant past context. Returns list of {content, metadata, distance}."""
    return search_memory(query, n_results=top_k)


def persist_agent_step(workflow_id: str, agent_name: str, step_order: int, output: dict[str, Any]) -> None:
    """Persist one agent step to SQLite for audit trail."""
    save_workflow_step(workflow_id, agent_name, step_order, output=output, success=True)
