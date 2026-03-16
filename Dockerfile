# Project 37 - Multi-Agent Orchestration System
# Multi-stage build: backend (FastAPI) + frontend (Streamlit). Ollama must run separately.

# ---------------------------------------------------------------------------
# Stage 1: Backend
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS backend

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY run_backend.py .

# Data directory for SQLite and Chroma (mounted at runtime if needed)
ENV DATA_DIR=/app/data
RUN mkdir -p /app/data

# Run FastAPI
ENV PYTHONPATH=/app
EXPOSE 8000
CMD ["uvicorn", "backend.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ---------------------------------------------------------------------------
# Stage 2: Frontend (optional; can run separately)
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS frontend

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY frontend ./frontend
COPY run_frontend.py .

EXPOSE 8501
CMD ["streamlit", "run", "frontend/app.py", "--server.port=8501", "--server.address=0.0.0.0"]

# ---------------------------------------------------------------------------
# Default: run backend only. For full stack, run backend + frontend + Ollama separately.
# ---------------------------------------------------------------------------
FROM backend
