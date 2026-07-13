# MoniMari

The Supply Chain Sentiment Ticker — see [SCOPE.md](SCOPE.md) for the project overview and [BACKLOG.md](BACKLOG.md) for the Phase 1 backlog.

## Quick start (backend + Postgres)

```
cp .env.example .env
docker compose up --build
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.db.seed
```

This starts a Postgres `db` service and the FastAPI `backend` service, applies the schema migrations, and seeds the two Phase 1 MVP scenarios (Rotterdam congestion, Taiwan Strait transit). The seed script is idempotent — safe to re-run. Once up, check `curl localhost:8000/health` returns `{"status":"ok"}`.

Full setup/run instructions (including the frontend) land in Epic 4 (README: Setup, Run, and Architecture Overview).
