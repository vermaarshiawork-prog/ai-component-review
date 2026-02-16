# Alembic Migrations

This folder contains the Alembic migration environment and versioned migrations for the AI Compliance platform.

## Prerequisites
- The `DATABASE_URL` environment variable should point to your database (e.g., PostgreSQL). If not set, the app falls back to a local SQLite file.
- Ensure `alembic` is installed in your Python environment (listed in `backend/requirements.txt`).

## Usage

Initialize and upgrade the database schema:

```bash
# From the project root
export DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/ai_review"

# Create the database if needed, then apply migrations
alembic -c backend/alembic.ini upgrade head
```

Autogenerate a new revision from model changes:

```bash
# After editing SQLAlchemy models in backend/app/models
alembic -c backend/alembic.ini revision --autogenerate -m "your change message"

# Review the generated migration under backend/alembic/versions/, adjust if needed
alembic -c backend/alembic.ini upgrade head
```

Downgrade:

```bash
alembic -c backend/alembic.ini downgrade -1
```

## Notes
- For SQLite, Alembic may require batch mode for certain operations. Set `ALEMBIC_SQLITE_BATCH=1` in env if you encounter issues.
- Enums are created with named types to support PostgreSQL clean upgrades/downgrades.
