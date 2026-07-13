# MoniMari

The Supply Chain Sentiment Ticker — see [SCOPE.md](SCOPE.md) for the project overview and [BACKLOG.md](BACKLOG.md) for the Phase 1 backlog.

## Quick start (backend + Postgres)

```
cp .env.example .env
docker compose up --build
```

This starts a Postgres `db` service and the FastAPI `backend` service. Once up, check `curl localhost:8000/health` returns `{"status":"ok"}`.

Full setup/run instructions (including the frontend) land in Epic 4 (README: Setup, Run, and Architecture Overview).
