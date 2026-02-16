#!/usr/bin/env zsh
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"

# Ensure Redis is running (auto-start via Homebrew or Docker if possible)
zsh "$REPO_DIR/infra/run_redis.sh"

if command -v redis-cli >/dev/null 2>&1; then
  if ! redis-cli ping >/dev/null 2>&1; then
    echo "[WARN] Redis still not responding after attempt. Celery worker may fail to connect."
  fi
fi

# Start Celery in background
zsh "$REPO_DIR/infra/run_celery.sh" &
CELERY_PID=$!
echo "[INFO] Celery worker started (PID=$CELERY_PID)"

# Stop Celery when backend exits
cleanup() {
  echo "[INFO] Stopping Celery worker (PID=$CELERY_PID)"
  kill $CELERY_PID 2>/dev/null || true
}
trap cleanup EXIT

# Start backend (foreground)
zsh "$REPO_DIR/infra/run_backend.sh"
