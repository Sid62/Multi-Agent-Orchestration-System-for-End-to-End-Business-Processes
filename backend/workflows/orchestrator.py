"""
LangGraph state machine: Supervisor -> HR / Finance / Operations / Report agents.
Runs fully locally via Ollama; persists to SQLite and optionally Chroma.
"""
import uuid
from typing import Any, Literal

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from backend.agents import supervisor, hr_agent, finance_agent, operations_agent, report_agent
from backend.logging_config import get_logger
from backend.memory import sqlite_store
from backend.memory.chroma_store import add_memory
from backend.tools.agent_tools import persist_agent_step
from backend.workflows.state import WorkflowState

logger = get_logger(__name__)

# Map agent name (str) to run function
AGENT_RUNNERS = {
    "hr": hr_agent.run_hr_agent,
    "finance": finance_agent.run_finance_agent,
    "operations": operations_agent.run_operations_agent,
    "report": report_agent.run_report_agent,
}


def _supervisor_node(state: WorkflowState) -> dict[str, Any]:
    """Run supervisor to get intent and agent list."""
    user_message = state["user_message"]
    context = state.get("context") or {}
    plan = supervisor.run_supervisor(user_message, context)
    return {
        "intent": plan.get("intent", ""),
        "agents": plan.get("agents", []),
        "reasoning": plan.get("reasoning", ""),
        "status": "running",
        "step_results": [],
        "current_agent_index": 0,
    }


def _run_specialist_node(state: WorkflowState) -> dict[str, Any]:
    """Run the next specialist agent in the list and append result to step_results."""
    agents = state.get("agents") or []
    step_results = list(state.get("step_results") or [])
    current_agent_index = state.get("current_agent_index", 0)
    user_message = state["user_message"]
    context = state.get("context") or {}
    workflow_id = state.get("workflow_id", "")
    request_id = state.get("request_id", "")

    if current_agent_index >= len(agents):
        # All agents done; build final result and go to end
        final = {
            "intent": state.get("intent"),
            "reasoning": state.get("reasoning"),
            "steps": step_results,
            "summary": _build_summary(step_results),
        }
        sqlite_store.save_workflow_complete(workflow_id, result=final)
        return {
            "final_result": final,
            "status": "completed",
            "step_results": step_results,
        }

    agent_name = agents[current_agent_index]
    runner = AGENT_RUNNERS.get(agent_name)
    if not runner:
        step_results.append({"agent": agent_name, "error": "Unknown agent", "status": "error"})
        return {
            "step_results": step_results,
            "current_agent_index": current_agent_index + 1,
        }

    # Run agent; for report agent, pass prior outputs
    prior_outputs = [s.get("output", s) for s in step_results]
    if agent_name == "report":
        result = runner(user_message, context, prior_outputs)
    else:
        result = runner(user_message, context)

    step_results.append({"agent": agent_name, "output": result})
    persist_agent_step(workflow_id, agent_name, current_agent_index, result)
    add_memory(workflow_id, agent_name, str(result))

    next_index = current_agent_index + 1
    if next_index >= len(agents):
        final = {
            "intent": state.get("intent"),
            "reasoning": state.get("reasoning"),
            "steps": step_results,
            "summary": _build_summary(step_results),
        }
        sqlite_store.save_workflow_complete(workflow_id, result=final)
        return {
            "step_results": step_results,
            "current_agent_index": next_index,
            "final_result": final,
            "status": "completed",
        }

    return {
        "step_results": step_results,
        "current_agent_index": next_index,
    }


def _build_summary(step_results: list[dict]) -> str:
    """Build a short summary from step results."""
    parts = []
    for s in step_results:
        out = s.get("output") or s
        if isinstance(out, dict) and out.get("summary"):
            parts.append(out["summary"])
    return " | ".join(parts) if parts else "Workflow completed."


def _should_continue(state: WorkflowState) -> Literal["continue", "end"]:
    """Conditional edge: run next agent or end."""
    agents = state.get("agents") or []
    idx = state.get("current_agent_index", 0)
    if idx < len(agents):
        return "continue"
    return "end"


def build_graph(checkpointer: Any = None):
    """
    Build the LangGraph workflow graph.
    - Node: supervisor -> runs supervisor node
    - Node: specialists -> runs one specialist at a time (we loop by re-invoking)
    We use a single "specialists" node that runs the current agent and advances index;
    we need to loop until all agents are done. So we'll use a conditional edge from
    specialists back to specialists (continue) or to END (end).
    """
    graph = StateGraph(WorkflowState)

    graph.add_node("supervisor", _supervisor_node)
    graph.add_node("specialists", _run_specialist_node)

    graph.set_entry_point("supervisor")
    graph.add_edge("supervisor", "specialists")
    graph.add_conditional_edges("specialists", _should_continue, {"continue": "specialists", "end": END})

    return graph.compile(checkpointer=checkpointer or MemorySaver())


# Singleton compiled graph (optional checkpointer for persistence across requests)
_compiled_graph = None


def get_graph():
    """Return compiled workflow graph."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


async def run_workflow(
    user_message: str,
    request_id: str | None = None,
    workflow_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Run the full workflow asynchronously. Invokes the graph with the given state.
    Returns dict with workflow_id, status, steps, final_result, error.
    """
    request_id = request_id or str(uuid.uuid4())
    workflow_id = workflow_id or str(uuid.uuid4())
    context = context or {}

    initial_state: WorkflowState = {
        "user_message": user_message,
        "context": context,
        "request_id": request_id,
        "workflow_id": workflow_id,
        "status": "pending",
    }
    sqlite_store.save_workflow_start(workflow_id, request_id, user_message)

    graph = get_graph()
    config = {"configurable": {"thread_id": workflow_id}}
    try:
        # Run graph to completion (prefer async invoke; fallback to sync in thread)
        if hasattr(graph, "ainvoke"):
            final_state = await graph.ainvoke(initial_state, config)
        else:
            import asyncio
            final_state = await asyncio.to_thread(graph.invoke, initial_state, config)
        status = final_state.get("status", "completed")
        return {
            "workflow_id": workflow_id,
            "request_id": request_id,
            "status": status,
            "steps": final_state.get("step_results", []),
            "final_result": final_state.get("final_result"),
            "error": final_state.get("error"),
        }
    except Exception as e:
        logger.exception("workflow_failed", workflow_id=workflow_id, error=str(e))
        sqlite_store.save_workflow_complete(workflow_id, error_message=str(e))
        return {
            "workflow_id": workflow_id,
            "request_id": request_id,
            "status": "failed",
            "steps": [],
            "final_result": None,
            "error": str(e),
        }
