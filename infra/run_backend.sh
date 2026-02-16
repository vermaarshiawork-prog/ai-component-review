#!/usr/bin/env zsh
set -euo pipefail

# Resolve repo root
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR/backend"

# Setup Python venv if missing
if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
fi
source .venv/bin/activate

# Ensure pip and packages installed
python -m pip install --upgrade pip
if [[ -f "requirements-dev.txt" ]]; then
  python -m pip install -r requirements-dev.txt
else
  python -m pip install -r requirements.txt
fi

export PYTHONUNBUFFERED=1
# Start FastAPI via Uvicorn (reload for dev). Use python -m to avoid PATH issues.
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
