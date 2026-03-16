"""
SQLite storage for workflow results and business records.
Provides a simple relational store for agent outputs and audit trail.
"""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from backend.config import settings
from backend.logging_config import get_logger

logger = get_logger(__name__)


@contextmanager
def get_connection():
    """Context manager for SQLite connection. Creates DB file and tables if needed."""
    path = Path(settings.sqlite_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        _ensure_tables(conn)
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error("sqlite_error", error=str(e))
        raise
    finally:
        conn.close()


def _ensure_tables(conn: sqlite3.Connection) -> None:
    """Create tables if they do not exist."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS workflows (
            id TEXT PRIMARY KEY,
            request_id TEXT NOT NULL,
            status TEXT NOT NULL,
            user_message TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            result_json TEXT,
            error_message TEXT
        );
        CREATE TABLE IF NOT EXISTS workflow_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workflow_id TEXT NOT NULL,
            agent_name TEXT NOT NULL,
            step_order INTEGER NOT NULL,
            output_json TEXT,
            success INTEGER NOT NULL,
            error_message TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (workflow_id) REFERENCES workflows(id)
        );
        CREATE INDEX IF NOT EXISTS idx_workflows_request_id ON workflows(request_id);
        CREATE INDEX IF NOT EXISTS idx_workflow_steps_workflow_id ON workflow_steps(workflow_id);
    """)


def save_workflow_start(workflow_id: str, request_id: str, user_message: str) -> None:
    """Record that a workflow has started."""
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO workflows (id, request_id, status, user_message, created_at, updated_at)
               VALUES (?, ?, 'running', ?, ?, ?)""",
            (workflow_id, request_id, user_message, now, now),
        )
    logger.info("workflow_started", workflow_id=workflow_id, request_id=request_id)


def save_workflow_complete(
    workflow_id: str,
    result: Optional[dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> None:
    """Mark workflow as completed or failed and store result."""
    now = datetime.utcnow().isoformat()
    status = "failed" if error_message else "completed"
    result_json = json.dumps(result) if result else None
    with get_connection() as conn:
        conn.execute(
            """UPDATE workflows SET status = ?, updated_at = ?, result_json = ?, error_message = ?
               WHERE id = ?""",
            (status, now, result_json, error_message, workflow_id),
        )
    logger.info("workflow_finished", workflow_id=workflow_id, status=status)


def save_workflow_step(
    workflow_id: str,
    agent_name: str,
    step_order: int,
    output: Optional[dict[str, Any]] = None,
    success: bool = True,
    error_message: Optional[str] = None,
) -> None:
    """Append a step (agent output) to the workflow."""
    now = datetime.utcnow().isoformat()
    output_json = json.dumps(output) if output else None
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO workflow_steps (workflow_id, agent_name, step_order, output_json, success, error_message, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (workflow_id, agent_name, step_order, output_json, 1 if success else 0, error_message, now),
        )


def get_workflow(workflow_id: str) -> Optional[dict[str, Any]]:
    """Fetch workflow by ID with its steps. Returns None if not found."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM workflows WHERE id = ?", (workflow_id,)).fetchone()
        if not row:
            return None
        w = dict(row)
        steps = conn.execute(
            "SELECT * FROM workflow_steps WHERE workflow_id = ? ORDER BY step_order",
            (workflow_id,),
        ).fetchall()
        w["steps"] = [dict(s) for s in steps]
        if w.get("result_json"):
            try:
                w["result"] = json.loads(w["result_json"])
            except json.JSONDecodeError:
                w["result"] = None
        return w
