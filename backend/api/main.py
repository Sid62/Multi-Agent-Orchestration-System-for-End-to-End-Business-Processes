"""
FastAPI application: process_request and workflow_status endpoints.
Starts the LangGraph workflow in the background and serves status from SQLite.
"""
import asyncio
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.logging_config import configure_logging, get_logger
from backend.models.schemas import (
    ProcessRequestInput,
    ProcessRequestResponse,
    WorkflowStatus,
    WorkflowStatusResponse,
)
from backend.workflows.orchestrator import run_workflow
from backend.memory.sqlite_store import get_workflow

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: configure logging. Shutdown: nothing to do."""
    configure_logging()
    logger.info("backend_started", ollama=settings.ollama_base_url, model=settings.ollama_model)
    yield
    logger.info("backend_stopped")


app = FastAPI(
    title="Project 37 – Multi-Agent Orchestration API",
    description="Backend API for end-to-end business process orchestration using LangGraph and Ollama.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _run_workflow_sync(user_message: str, request_id: str, context: dict):
    """Run workflow in a thread (blocking). Used by background task."""
    import asyncio
    return asyncio.run(run_workflow(user_message=user_message, request_id=request_id, context=context))


@app.post(
    f"{settings.api_prefix}/process_request",
    response_model=ProcessRequestResponse,
    summary="Submit a business request",
)
async def process_request(body: ProcessRequestInput):
    """
    Accept a user message (e.g., onboard an employee, generate report, process refund),
    start the multi-agent workflow in the background, and return request_id and workflow_id for status polling.
    """
    request_id = body.request_id or str(uuid.uuid4())
    workflow_id = str(uuid.uuid4())
    # Start workflow in background so we return immediately
    async def run():
        await run_workflow(
            user_message=body.user_message,
            request_id=request_id,
            workflow_id=workflow_id,
            context=body.context or {},
        )
    asyncio.create_task(run())
    return ProcessRequestResponse(
        request_id=request_id,
        workflow_id=workflow_id,
        status=WorkflowStatus.RUNNING,
        message="Workflow started. Poll GET /workflow_status/{workflow_id} for results.",
    )


@app.get(
    f"{settings.api_prefix}/workflow_status/{{workflow_id}}",
    response_model=WorkflowStatusResponse,
    summary="Get workflow status",
)
def workflow_status(workflow_id: str):
    """
    Return current status, steps, and final result for a workflow.
    Data is read from SQLite (and in-memory graph state if applicable).
    """
    row = get_workflow(workflow_id)
    if not row:
        raise HTTPException(status_code=404, detail="Workflow not found")
    steps = []
    for s in row.get("steps", []):
        steps.append({
            "agent_name": s.get("agent_name"),
            "step_order": s.get("step_order"),
            "output": _safe_json(s.get("output_json")),
            "success": bool(s.get("success")),
            "error_message": s.get("error_message"),
            "created_at": s.get("created_at"),
        })
    result = row.get("result")
    return WorkflowStatusResponse(
        request_id=row["request_id"],
        workflow_id=row["id"],
        status=WorkflowStatus(row["status"]),
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
        steps=steps,
        final_result=result,
        error=row.get("error_message"),
    )


def _safe_json(s: str | None) -> dict | None:
    if not s:
        return None
    try:
        import json
        return json.loads(s)
    except Exception:
        return {"raw": s}


@app.get("/health")
def health():
    """Health check for load balancers and Docker."""
    return {"status": "ok"}
