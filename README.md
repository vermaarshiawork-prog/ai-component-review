# AI Review / Governance Platform

This repo contains a FastAPI backend with Celery/Redis for background jobs and a React+Vite frontend for the governance dashboard.

## Prerequisites

- macOS with zsh
- Python 3.10+ (recommended 3.11)
- Node.js 18+ and npm
- Redis 6+ (Homebrew or Docker)
- Optional: PostgreSQL (set `DATABASE_URL`) — otherwise SQLite dev file is used

## Quick Start (Dev)

Open two or three terminals for backend, workers, and frontend, or use the provided scripts.

### Using scripts (recommended)

Terminal 1 (backend + Celery):

```zsh
# From repo root
zsh infra/run_all.sh
```

Terminal 2 (frontend):

```zsh
zsh infra/run_frontend.sh
```

Visit the frontend at http://localhost:5173 and the API at http://localhost:8000.
If Redis isn’t running, the script will attempt to start it via Homebrew or Docker; otherwise, it will warn.

### Manual steps

Backend (FastAPI):

```zsh
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Optional: Postgres instead of SQLite
# export DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/ai_review"
# Apply migrations (recommended with Postgres)
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Celery worker:

```zsh
cd backend
source .venv/bin/activate
# Ensure Redis is running (use our helper)
zsh ../infra/run_redis.sh
celery -A app.jobs.celery_app:celery_app worker -l info -Q validation,scan,detectors,aggregate,report
```

Frontend:

```zsh
cd frontend
npm install
# Optionally set API base in .env
# echo "VITE_API_BASE_URL=http://localhost:8000" > .env
npm run dev
```

## Environment variables

- `DATABASE_URL`: Postgres connection string; default is SQLite file `./backend/ai_review_dev.db`.
- `CELERY_BROKER_URL`: defaults to `redis://localhost:6379/0`.
- `CELERY_RESULT_BACKEND`: defaults to `redis://localhost:6379/1`.
- Frontend `VITE_API_BASE_URL`: defaults to `http://localhost:8000`.

## Notes

- CORS is enabled in the backend for `http://localhost:5173` to allow local frontend calls.
- The workflow stages progress automatically after submission; you can trigger reruns and cancellation from the UI.
- If Redis isn’t installed, use Docker as an alternative:

```zsh
docker run --name redis -p 6379:6379 -d redis:7-alpine
```

## Troubleshooting

- Celery tasks stuck: ensure Redis is running and worker listens on all queues.
- DB errors: set `DATABASE_URL` and run `alembic upgrade head`.
- CORS: already configured for local dev; verify frontend runs on port 5173.
