"""
Streamlit chat frontend for Project 37.
Sends user messages to the FastAPI backend and polls for workflow status.
"""
import json
import time
from typing import Any

import requests
import streamlit as st

# ---------------------------------------------------------------------------
# Config: point to your backend (default: local FastAPI)
# ---------------------------------------------------------------------------
BACKEND_URL = "http://localhost:8000"
API_PREFIX = "/api/v1"


def process_request(user_message: str, context: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """POST /process_request and return JSON or None on error."""
    url = f"{BACKEND_URL}{API_PREFIX}/process_request"
    try:
        r = requests.post(
            url,
            json={"user_message": user_message, "context": context or {}},
            timeout=30,
        )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Backend error: {e}")
        return None


def get_workflow_status(workflow_id: str) -> dict[str, Any] | None:
    """GET /workflow_status/{workflow_id} and return JSON or None on error."""
    url = f"{BACKEND_URL}{API_PREFIX}/workflow_status/{workflow_id}"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Backend error: {e}")
        return None


def poll_until_done(workflow_id: str, max_wait_seconds: float = 300, poll_interval: float = 1.5) -> dict[str, Any] | None:
    """Poll workflow status until completed/failed or timeout. Returns last status."""
    start = time.time()
    while time.time() - start < max_wait_seconds:
        status = get_workflow_status(workflow_id)
        if status is None:
            return None
        s = status.get("status", "").lower()
        if s in ("completed", "failed", "cancelled"):
            return status
        time.sleep(poll_interval)
    return get_workflow_status(workflow_id)


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Project 37 – Multi-Agent Orchestration",
    page_icon="🤖",
    layout="centered",
)

st.title("Project 37 – Multi-Agent Orchestration")
st.markdown("Enter a business request below. The system will route it through a **Supervisor** and specialized agents (HR, Finance, Operations, Report) running locally with Ollama.")

# Chat history in session state
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("workflow_id"):
            st.caption(f"Workflow: `{msg['workflow_id']}`")

prompt = st.chat_input("e.g., Onboard a new employee named John in Engineering")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.status("Sending request to backend...", expanded=True) as status:
            resp = process_request(prompt)
            if resp is None:
                status.update(label="Error", state="error")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": "Failed to start workflow. Is the backend running at " + BACKEND_URL + "?",
                })
            else:
                workflow_id = resp.get("workflow_id", "")
                request_id = resp.get("request_id", "")
                status.update(label="Workflow started – polling for result...", state="running")
                result = poll_until_done(workflow_id)
                if result is None:
                    status.update(label="Timeout or error", state="error")
                    st.write("Workflow started but status could not be retrieved. You can check manually with workflow ID: " + workflow_id)
                else:
                    status.update(label="Done", state="complete")
                    st.write("**Status:** ", result.get("status", "unknown"))
                    steps = result.get("steps", [])
                    if steps:
                        st.write("**Steps:**")
                        for step in steps:
                            agent = step.get("agent_name") or step.get("agent", "?")
                            out = step.get("output")
                            if isinstance(out, dict):
                                st.json(out)
                            else:
                                st.write(f"- **{agent}**: {out}")
                    final = result.get("final_result")
                    if final:
                        st.write("**Final result:**")
                        st.json(final)
                    # Build a concise summary for chat history
                    # Build a concise summary for chat history
                    summary = ""

                    if isinstance(result, dict):
                        final_result = result.get("final_result") or {}
                        if isinstance(final_result, dict):
                            summary = final_result.get("summary", "")
                        summary = summary or str(result.get("status", ""))
                    else:
                        summary = "Workflow failed or returned no data."

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": summary or f"Workflow {result.get('status')}.",
                        "workflow_id": workflow_id,
                    })
st.sidebar.markdown("### Backend")
st.sidebar.code(BACKEND_URL, language=None)
st.sidebar.markdown("Ensure the FastAPI backend and Ollama are running.")
