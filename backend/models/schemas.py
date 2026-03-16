"""
Pydantic schemas for API requests and responses.
Used by FastAPI for validation and serialization.
"""
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums for workflow and agent types
# ---------------------------------------------------------------------------

class AgentType(str, Enum):
    """Specialized agent types in the orchestration system."""
    SUPERVISOR = "supervisor"
    HR = "hr"
    FINANCE = "finance"
    OPERATIONS = "operations"
    REPORT = "report"


class WorkflowStatus(str, Enum):
    """Status of a workflow execution."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class ProcessRequestInput(BaseModel):
    """Input for POST /process_request."""
    request_id: Optional[str] = Field(None, description="Optional client-provided request ID")
    user_message: str = Field(..., min_length=1, description="Business request text from the user")
    context: Optional[dict[str, Any]] = Field(default_factory=dict, description="Optional context metadata")


class ProcessRequestResponse(BaseModel):
    """Response from POST /process_request."""
    request_id: str = Field(..., description="Unique request ID")
    workflow_id: str = Field(..., description="Workflow execution ID")
    status: WorkflowStatus = Field(..., description="Initial status")
    message: str = Field(..., description="Human-readable message")


class WorkflowStatusResponse(BaseModel):
    """Response from GET /workflow_status."""
    request_id: str
    workflow_id: str
    status: WorkflowStatus
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    steps: list[dict[str, Any]] = Field(default_factory=list, description="Completed steps and agent outputs")
    final_result: Optional[dict[str, Any]] = Field(None, description="Final aggregated result if completed")
    error: Optional[str] = Field(None, description="Error message if failed")


class ChatMessage(BaseModel):
    """Single chat message for frontend history."""
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Internal workflow state (used by LangGraph; can be serialized)
# ---------------------------------------------------------------------------

class AgentStepResult(BaseModel):
    """Result of one agent step in the workflow."""
    agent: AgentType
    output: dict[str, Any]
    success: bool = True
    error: Optional[str] = None
