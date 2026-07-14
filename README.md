# MoniMari

The Supply Chain Sentiment Ticker — see [SCOPE.md](SCOPE.md) for the project overview and [BACKLOG.md](BACKLOG.md) for the Phase 1 backlog.

## Required API keys

The backend fails fast at boot if these aren't set — copy `.env.example` to `.env` and fill them in:

- **`AISSTREAM_API_KEY`** — sign up at [aisstream.io](https://aisstream.io/), the free tier gives you an API key from your account dashboard.
- **`ALPHAVANTAGE_API_KEY`** — get a free key instantly at [alphavantage.co/support/#api-key](https://www.alphavantage.co/support/#api-key), no account needed beyond an email address.

## Quick start (backend + Postgres)

```
cp .env.example .env
docker compose up --build
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.db.seed
```

This starts a Postgres `db` service and the FastAPI `backend` service, applies the schema migrations, and seeds the two Phase 1 MVP scenarios (Rotterdam congestion, Taiwan Strait transit). The seed script is idempotent — safe to re-run. Once up, check `curl localhost:8000/health` returns `{"status":"ok"}`.

Full setup/run instructions (including the frontend) land in Epic 4 (README: Setup, Run, and Architecture Overview).
