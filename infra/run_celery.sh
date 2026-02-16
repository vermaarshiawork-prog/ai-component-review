#!/usr/bin/env zsh
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR/backend"

# Ensure venv is present
if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install --upgrade pip
if [[ -f "requirements-dev.txt" ]]; then
  python -m pip install -r requirements-dev.txt
else
  python -m pip install -r requirements.txt
fi

# Default Redis broker/backends if not provided
export CELERY_BROKER_URL=${CELERY_BROKER_URL:-redis://localhost:6379/0}
export CELERY_RESULT_BACKEND=${CELERY_RESULT_BACKEND:-redis://localhost:6379/1}

# Start a Celery worker that listens on all queues
celery -A app.jobs.celery_app:celery_app worker -l info -Q validation,scan,detectors,aggregate,report
