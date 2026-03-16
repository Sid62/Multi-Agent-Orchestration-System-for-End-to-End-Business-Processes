"""
Run the Streamlit frontend. Usage:
  python run_frontend.py

Or: streamlit run frontend/app.py
"""
import os
import subprocess
import sys

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "streamlit", "run", "frontend/app.py", "--server.port=8501"], check=True, cwd=os.path.dirname(os.path.abspath(__file__)))
