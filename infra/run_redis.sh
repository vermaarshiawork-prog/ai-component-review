#!/usr/bin/env zsh
set -euo pipefail

# Try Homebrew install/start first
if command -v brew >/dev/null 2>&1; then
  if ! brew list --formula | grep -q '^redis$'; then
    echo "[INFO] Installing Redis via Homebrew..."
    brew install redis || true
  fi
  if ! brew services list | grep -q '^redis\s.*started'; then
    echo "[INFO] Starting Redis via Homebrew services..."
    brew services start redis || true
    sleep 2
  fi
fi

# If redis-cli is present, check health
if command -v redis-cli >/dev/null 2>&1; then
  if redis-cli ping >/dev/null 2>&1; then
    echo "[INFO] Redis is responding to ping."
    exit 0
  fi
fi

# Fallback to Docker
if command -v docker >/dev/null 2>&1; then
  echo "[INFO] Starting Redis via Docker (redis:7-alpine) on port 6379..."
  # Create container if missing
  if ! docker ps -a --format '{{.Names}}' | grep -q '^ai-review-redis$'; then
    docker run --name ai-review-redis -p 6379:6379 -d redis:7-alpine || true
  else
    # Start existing container
    docker start ai-review-redis || true
  fi
  # Wait for availability
  for i in {1..10}; do
    if command -v redis-cli >/dev/null 2>&1; then
      if redis-cli ping >/dev/null 2>&1; then
        echo "[INFO] Redis is up."
        exit 0
      fi
    fi
    echo "[INFO] Waiting for Redis (attempt $i)..."
    sleep 1
  done
  echo "[WARN] Redis docker container created but not responding yet."
  exit 0
fi

echo "[WARN] Could not auto-start Redis. Please run one of the following in another terminal:"
echo "  brew services start redis"
echo "  # or"
echo "  redis-server"
echo "  # or"
echo "  docker run --name ai-review-redis -p 6379:6379 -d redis:7-alpine"
exit 0
