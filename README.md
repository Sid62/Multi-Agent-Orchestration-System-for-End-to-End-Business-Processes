Multi-Agent Orchestration System for End-to-End Business Processes

A **fully local, 100% free** multi-agent orchestration system for business process automation. Users submit business requests (e.g., employee onboarding, financial reports, refunds) through a Streamlit chat interface. A **Supervisor Agent** decomposes each request and orchestrates specialized agents (**HR**, **Finance**, **Operations**, **Report**) using a LangGraph state machine. All agents use **Ollama** (e.g., Llama 3) as the LLM, with **SQLite** for relational storage and **Chroma** for vector memory.

---

## Architecture Overview

- **Frontend**: Streamlit chat UI → calls Backend API
- **Backend**: FastAPI → LangGraph workflow → Supervisor + specialist agents
- **LLM**: Ollama (local, e.g. `llama3`)
- **Storage**: SQLite (workflows, steps), Chroma (embeddings for long-term memory)
- **Orchestration**: LangGraph state machine with conditional routing

No paid APIs; everything runs on your machine.

---

## Project Structure

```
project-root/
├── backend/
│   ├── agents/           # Supervisor + HR, Finance, Operations, Report agents
│   │   ├── base.py       # Ollama LLM invocation, JSON parsing
│   │   ├── supervisor.py
│   │   ├── hr_agent.py
│   │   ├── finance_agent.py
│   │   ├── operations_agent.py
│   │   └── report_agent.py
│   ├── api/
│   │   └── main.py       # FastAPI app: process_request, workflow_status
│   ├── memory/
│   │   ├── sqlite_store.py
│   │   └── chroma_store.py
│   ├── models/
│   │   └── schemas.py    # Pydantic request/response models
│   ├── tools/
│   │   └── agent_tools.py
│   ├── workflows/
│   │   ├── state.py      # LangGraph state
│   │   └── orchestrator.py
│   ├── config.py
│   └── logging_config.py
├── frontend/
│   └── app.py            # Streamlit chat UI
├── data/                 # Created at runtime: SQLite DB, Chroma persistence
├── requirements.txt
├── run_backend.py
├── run_frontend.py
├── Dockerfile
└── README.md
```

---

## Prerequisites

- **Python 3.10+**
- **Ollama** installed and running locally ([ollama.ai](https://ollama.ai))
- **Llama 3** (or another model) pulled in Ollama: `ollama pull llama3`

---

## Setup Instructions

### 1. Clone / open the project

```bash
cd c:\end-to end_business
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate   # Linux/macOS
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start Ollama (if not already running)

- Install from [ollama.ai](https://ollama.ai).
- Start the Ollama service (often runs in the background after install).
- Pull the model:
  ```bash
  ollama pull llama3
  ```
- Ensure Ollama is reachable at `http://localhost:11434` (default).

### 5. Run the backend

From the project root:

```bash
python run_backend.py
```

Or with uvicorn directly:

```bash
uvicorn backend.api.main:app --host 0.0.0.0 --port 8000
```

The API will be at `http://localhost:8000`. Docs: `http://localhost:8000/docs`.

### 6. Run the Streamlit frontend

In a **second** terminal (with the same venv activated):

```bash
streamlit run frontend/app.py
```

Or:

```bash
python run_frontend.py
```

Open the URL shown (default `http://localhost:8501`) and enter business requests in the chat.

---

## Usage

1. **Frontend**: Type a business request, e.g.:
   - “Onboard a new employee named John in Engineering”
   - “Generate a financial report for Q1”
   - “Process a refund for order #12345”
2. The frontend calls **POST /api/v1/process_request** and then polls **GET /api/v1/workflow_status/{workflow_id}** until the workflow completes.
3. The **Supervisor** decomposes the request and selects a sequence of agents (e.g. `hr`, `finance`, `report`).
4. Each **specialist agent** runs with Ollama, returns structured JSON, and results are stored in SQLite; embeddings can be stored in Chroma.
5. The chat shows status, steps, and final result when done.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST   | `/api/v1/process_request` | Submit a business request (body: `user_message`, optional `request_id`, `context`). Returns `request_id`, `workflow_id`, `status`. |
| GET    | `/api/v1/workflow_status/{workflow_id}` | Get workflow status, steps, and final result. |
| GET    | `/health` | Health check. |

---

## Configuration

Environment variables (or a `.env` file in the project root):

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API base URL. |
| `OLLAMA_MODEL` | `llama3` | Model name in Ollama. |
| `SQLITE_PATH` | `./data/project37.db` | SQLite database path. |
| `CHROMA_PERSIST_DIR` | `./data/chroma` | Chroma persistence directory. |
| `API_HOST` | `0.0.0.0` | FastAPI bind host. |
| `API_PORT` | `8000` | FastAPI port. |
| `LOG_LEVEL` | `INFO` | Logging level. |

---

## Docker

The Dockerfile builds the backend (and optionally the frontend). Ollama is **not** included in the image; run it on the host or in a separate container.

Build and run backend only:

```bash
docker build -t project37-backend .
docker run -p 8000:8000 -v "%cd%\data:/app/data" project37-backend
```

Run the frontend locally (or build from the `frontend` stage) and set the backend URL in `frontend/app.py` if needed (e.g. `http://host.docker.internal:8000` when the backend is in Docker).

---

## Design Notes

- **Clean architecture**: Backend is modular (agents, workflows, memory, tools, models); frontend only talks to the API.
- **Extensibility**: Add new agents by implementing a `run_*_agent` function and registering it in `backend/workflows/orchestrator.py` and in the Supervisor prompt.
- **Structured outputs**: Agents return JSON; the Supervisor returns a plan with `intent`, `agents`, and `reasoning`.
- **Persistence**: Workflows and steps are written to SQLite; optional vector memory via Chroma for semantic search.
- **No paid APIs**: Ollama, SQLite, Chroma, and sentence-transformers (for Chroma embeddings) are all local and free.


