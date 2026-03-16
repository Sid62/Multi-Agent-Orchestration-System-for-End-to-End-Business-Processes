"""
Run the FastAPI backend. Usage:
  python run_backend.py

Or with uvicorn directly:
  uvicorn backend.api.main:app --host 0.0.0.0 --port 8000
"""
import os
import sys

# Ensure project root is on path when running as script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

from backend.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "backend.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
