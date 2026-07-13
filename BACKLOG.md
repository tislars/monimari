# MoniMari — Phase 1 Backlog

Format per story: Title, User Story, Technical Tasks / Acceptance Criteria.

---

## Epic 1: Project Setup & Core Mapping Config

### 1.1 Repository & Local Dev Environment Scaffold
**User Story**: As a solo developer, I want a working local project skeleton with backend and frontend folders, linting, and env-var handling, so that I can start building features without wrestling with setup.

- [ ] Initialize repo structure (`/backend`, `/frontend`, `/db` or equivalent)
- [ ] Add `.env.example` documenting required vars (`AISSTREAM_API_KEY`, `ALPHAVANTAGE_API_KEY`, `DATABASE_URL`)
- [ ] Add `.gitignore` for node_modules/vendor/.env
- [ ] Backend framework installed and boots with a health-check route (`GET /health` returns 200)
- [ ] Frontend framework installed and renders a placeholder page
- [ ] Basic linter/formatter config committed (e.g. ESLint/Prettier or PHP-CS-Fixer depending on chosen stack)

### 1.2 Docker Compose for Local Postgres + Backend
**User Story**: As a solo developer, I want `docker compose up` to give me a running Postgres instance and backend service, so that onboarding a fresh machine takes minutes, not hours.

- [ ] `docker-compose.yml` defines `db` (Postgres) and `backend` services
- [ ] Postgres data persisted via named volume
- [ ] Backend container connects to `db` using `DATABASE_URL` from `.env`
- [ ] `docker compose up` succeeds from a clean checkout and health-check endpoint responds
- [ ] README snippet documents the one-command startup (cross-referenced from Epic 4)

### 1.3 Migration: Core Reference Tables
**User Story**: As a developer, I want migrations for `tracked_ports`, `tracked_regions`, and `tracked_tickers`, so that the physical and financial reference data has a durable, versioned schema.

- [ ] Migration creates `tracked_ports` with columns per SCOPE.md §2.2
- [ ] Migration creates `tracked_regions` with columns per SCOPE.md §2.3, FK to `tracked_ports`
- [ ] Migration creates `tracked_tickers` with columns per SCOPE.md §2.4
- [ ] Migrations are reversible (down-migration drops tables cleanly)
- [ ] Migration runs successfully against the Docker Postgres from 1.2

### 1.4 Migration: Mapping & Vessel Watchlist Tables
**User Story**: As a developer, I want the `region_ticker_mappings` junction table and `tracked_vessels` watchlist table, so that regions and tickers can be linked and individual vessels tracked by IMO number.

- [ ] Migration creates `region_ticker_mappings` with FKs to `tracked_regions` and `tracked_tickers`, unique constraint on `(region_id, ticker_id)`
- [ ] Migration creates `tracked_vessels` with `imo_number` unique constraint, nullable `mmsi`, FK to `tracked_regions`
- [ ] Foreign key `ON DELETE` behavior decided and documented (e.g. `CASCADE` for mappings, `SET NULL` for vessel→region)
- [ ] Migrations run cleanly on top of 1.3 in order

### 1.5 Seed Script for the Two MVP Scenarios
**User Story**: As a developer, I want a seed script that inserts Rotterdam and Taiwan Strait scenario data, so that the app has real, demo-ready data immediately after setup.

- [ ] Seed inserts `NLRTM` and `TWKHH` into `tracked_ports`
- [ ] Seed inserts `rotterdam-congestion` and `taiwan-strait` into `tracked_regions` with bounding boxes from SCOPE.md §2.7
- [ ] Seed inserts `AMKBY`, `ZIM`, `TSM`, `AAPL` into `tracked_tickers`
- [ ] Seed inserts the four rows into `region_ticker_mappings` with `hypothesis` text populated
- [ ] Seed script is idempotent (safe to re-run without duplicate rows or FK errors)
- [ ] Running seed script end-to-end on a fresh DB is a documented single command

### 1.6 Secrets & Environment Configuration
**User Story**: As a developer, I want a clear, consistent way to inject API keys and DB credentials at runtime, so that secrets never end up committed to git and switching between local/prod is trivial.

- [ ] Backend reads `AISSTREAM_API_KEY`, `ALPHAVANTAGE_API_KEY`, `DATABASE_URL` from environment only (no hardcoded fallbacks with real values)
- [ ] App fails fast with a clear error message if a required env var is missing at boot
- [ ] `.env` is git-ignored; `.env.example` kept up to date
- [ ] Documented in README how to obtain a free Aisstream.io API key and a free Alpha Vantage API key

---

## Epic 2: Data Ingestion Layer / Backend

### 2.1 Aisstream.io WebSocket Connection & Auth
**User Story**: As a developer, I want the backend to open and maintain an authenticated WebSocket connection to Aisstream.io, so that the app can receive live AIS messages.

- [ ] Backend opens a WebSocket connection to `wss://stream.aisstream.io/v0/stream`
- [ ] On connect, sends a subscription message containing `APIKey` from env
- [ ] Connection auto-reconnects with backoff on drop/error
- [ ] Errors/auth failures are logged with enough detail to debug (without logging the raw API key)
- [ ] Manual test: connection stays alive for at least 10 minutes without crashing

### 2.2 Bounding-Box Subscription per Tracked Region
**User Story**: As a developer, I want the AIS subscription to filter by the bounding boxes stored in `tracked_regions`, so that the backend only receives (and processes) messages relevant to the two MVP scenarios.

- [ ] On startup, backend loads all `is_active = true` rows from `tracked_regions`
- [ ] Subscription message's `BoundingBoxes` array is built from the loaded regions' `min_lat/max_lat/min_lon/max_lon`
- [ ] Incoming messages are tagged internally with which `region_id` bounding box they matched (a vessel may match more than one region)
- [ ] Adding/disabling a region via the DB and restarting the backend changes what's subscribed to, without code changes

### 2.3 AIS Message Parser & Normalizer
**User Story**: As a developer, I want raw Aisstream.io JSON messages parsed into a consistent internal shape, so that downstream code doesn't need to know about AIS wire-format quirks.

- [ ] Parser handles `MessageType: "PositionReport"` (extracts `MMSI`, `Latitude`, `Longitude`, `Sog`, `Cog`, `NavigationalStatus`, `time_utc` from `MetaData`)
- [ ] Parser handles `MessageType: "ShipStaticData"` (extracts `MMSI`, `ImoNumber`, `ShipName`, `Type`) to opportunistically enrich/update `tracked_vessels`
- [ ] Malformed/unexpected message types are ignored without crashing the connection
- [ ] Normalized messages are held in an in-memory per-region store (most-recent-position-per-MMSI), no need for full historical DB persistence in Phase 1

### 2.4 Rolling Congestion / Transit Index Calculator
**User Story**: As a developer, I want a background calculation that turns raw vessel positions into the two index numbers defined in SCOPE.md, so that the frontend has a single meaningful metric per region instead of raw AIS noise.

- [ ] `anchored_vessel_count` implemented for `rotterdam-congestion`: count of distinct MMSIs in-bbox with `NavigationalStatus == 1` or `Sog < 1` within the last 15 minutes
- [ ] `transit_volume_delta` implemented for `taiwan-strait`: count of distinct MMSIs seen in-bbox in the last 60 minutes, compared to a stored/rolling trailing-24h average
- [ ] Index values recomputed on an interval (e.g. every 30–60 seconds) and cached in memory (or a lightweight `region_index_snapshots` table if persistence across restarts is desired)
- [ ] Unit-testable calculation function takes a list of normalized positions + region config and returns a single numeric index (pure function, no I/O)

### 2.5 Alpha Vantage Client & Price Polling Job
**User Story**: As a developer, I want a scheduled job that fetches current price data for all `tracked_tickers` from Alpha Vantage and caches it, so that the frontend never hits Alpha Vantage directly (avoiding rate-limit exhaustion).

- [ ] Client calls `GLOBAL_QUOTE` (`https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={key}`) for each active ticker
- [ ] Polling interval respects Alpha Vantage free-tier rate limits (documented in code comments/README; poll infrequently enough, e.g. every few minutes, and stagger requests across tickers)
- [ ] Latest quote per ticker cached in memory or a small `ticker_price_cache` table (`ticker_id`, `price`, `fetched_at`)
- [ ] Handles Alpha Vantage error/"Note" (rate-limit) responses gracefully — logs and retries later rather than crashing
- [ ] Manual test: after startup, cache is populated for all 4 seeded tickers within one polling cycle

### 2.6 Internal Combined Snapshot API Endpoint
**User Story**: As a frontend developer, I want a single backend endpoint that returns everything needed to render one scenario (region info, live vessels, index value, linked ticker prices), so that the frontend doesn't need to orchestrate multiple API calls or know about AIS/Alpha Vantage directly.

- [ ] `GET /api/regions/:slug/snapshot` returns: region metadata, bounding box, current index value, list of in-region vessels (MMSI, lat/lon, name if known, nav status), and an array of linked tickers with cached price + hypothesis text
- [ ] `GET /api/regions` returns the list of active regions (for a scenario switcher)
- [ ] Response shape documented (e.g. in README or an OpenAPI/JSON comment block) so frontend work can proceed independently
- [ ] Endpoint returns within acceptable latency (sub-second) since it reads from caches/in-memory state, not live external calls

### 2.7 Live Push to Frontend (WebSocket or SSE)
**User Story**: As a user, I want the map and index numbers to update without refreshing the page, so that the dashboard feels "live."

- [ ] Backend exposes a WebSocket or Server-Sent-Events endpoint that pushes vessel position updates and index recalculations per subscribed region
- [ ] Frontend can subscribe to a specific region slug and receive only relevant updates
- [ ] Reconnect logic on the push channel mirrors the resilience built in 2.1
- [ ] Manual test: opening the dashboard and watching real Aisstream.io traffic updates vessel markers within a few seconds of receipt

---

## Epic 3: Interactive Dashboard / Frontend

### 3.1 App Shell & Layout
**User Story**: As a user, I want a dashboard layout with a map panel and a chart panel visible at the same time, so that I can visually compare vessel activity and stock price side by side.

- [ ] Two-panel (or split) responsive layout: map on one side/top, ticker chart(s) on the other side/bottom
- [ ] Scenario name and short hypothesis text displayed prominently
- [ ] Loading and error states implemented for both panels (e.g. "waiting for AIS data...", "price data unavailable")
- [ ] Layout usable on a standard laptop screen width (desktop-first is acceptable for Phase 1)

### 3.2 Map Component with Region Overlay
**User Story**: As a user, I want to see the tracked region's bounding box drawn on a real map, so that I understand what geographic area the index is measuring.

- [ ] Map library (Mapbox GL JS or Leaflet) integrated and renders a base map
- [ ] Selected region's bounding box drawn as a rectangle/polygon overlay
- [ ] Map auto-centers/zooms to fit the active region's bounding box
- [ ] Port marker (from `tracked_ports`, if present) shown with a label

### 3.3 Live Vessel Plotting
**User Story**: As a user, I want to see vessel markers on the map that move/update in near-real-time, so that I can visually observe congestion building up or transit volume changing.

- [ ] Vessel markers rendered at their reported lat/lon, sourced from the snapshot endpoint (3.2) and/or live push channel (2.7)
- [ ] Marker icon/color differentiates "at anchor / stationary" vessels from "underway" vessels (relevant to the Rotterdam index)
- [ ] Hovering/clicking a marker shows vessel name (if known), MMSI, and nav status in a tooltip/popup
- [ ] Marker positions update without a full page reload as new AIS data arrives

### 3.4 Congestion / Transit Index Widget
**User Story**: As a user, I want a clear numeric/visual readout of the current index value, so that I don't have to infer congestion just by eyeballing dots on a map.

- [ ] Widget displays the current index value (e.g. "14 vessels at anchor" or "Transit volume: -32% vs. 24h avg")
- [ ] Widget updates live as new index calculations arrive from the backend
- [ ] Simple visual treatment (e.g. color threshold: green/yellow/red) communicates severity at a glance
- [ ] Widget text is scenario-aware (different label/units for Rotterdam vs. Taiwan Strait, matching their different `index_method`)

### 3.5 Stock Price Chart Component
**User Story**: As a user, I want a live-updating line chart of each linked ticker's price, so that I can visually track whether price is moving in tandem with the physical congestion signal.

- [ ] Chart library (Chart.js or D3.js) integrated, one chart (or one line per ticker on a shared chart) per scenario
- [ ] Chart populated from the `snapshot` endpoint's ticker price data, refreshed on each polling cycle
- [ ] Chart shows at minimum: latest price, and a short rolling history (e.g. intraday points accumulated client-side since page load, since Alpha Vantage free tier limits historical intraday calls)
- [ ] Primary vs. secondary tickers (per `region_ticker_mappings.relationship`) are visually distinguished (e.g. bold line vs. dashed line)

### 3.6 Map-to-Chart Interaction Linking
**User Story**: As a user, I want clicking a vessel on the map to highlight its associated ticker's chart, so that the connection between "this ship" and "this stock" feels direct and intentional rather than just two panels that happen to be near each other.

- [ ] Clicking a vessel marker (or, for `tracked_vessels` watchlist entries, its known `operator`) highlights the matching ticker's line/panel in the chart component
- [ ] If a vessel has no direct operator/ticker match, clicking it highlights all tickers linked to the current region instead (graceful fallback)
- [ ] Visual highlight is clearly noticeable (e.g. line thickness/opacity change, highlight border) and clears on deselect/click-elsewhere
- [ ] Interaction works without a backend round-trip (pure frontend state, since the mapping is already present in the snapshot payload)

### 3.7 Scenario Switcher
**User Story**: As a user, I want to switch between the Rotterdam and Taiwan Strait scenarios from the UI, so that I can explore both MVP use cases without needing separate URLs memorized or a code change.

- [ ] A dropdown/tab control lists active regions from `GET /api/regions`
- [ ] Switching scenario re-centers the map, reloads the vessel set, and swaps the chart's tickers to match the newly selected region
- [ ] Selected scenario reflected in the URL (e.g. `/dashboard/rotterdam-congestion`) so it's shareable/bookmarkable
- [ ] Switching is fast (uses already-fetched snapshot data or a fresh single API call, no full page reload)

---

## Epic 4: Deployment & Readme

### 4.1 Production Deployment Configuration
**User Story**: As a solo developer, I want a straightforward, low-maintenance way to deploy MoniMari to a single small server, so that I can put a live demo online without managing enterprise infrastructure.

- [ ] Production `docker-compose.yml` (or equivalent) defines backend, frontend (built static assets or SSR service), and Postgres
- [ ] Reverse proxy config (e.g. Caddy or Nginx) documented for TLS + routing to backend/frontend
- [ ] Environment variables for production (API keys, DB URL) are injected via host env/secrets file, never committed
- [ ] Documented deploy target assumption (e.g. single VPS — DigitalOcean/Hetzner droplet) with minimum spec recommendation

### 4.2 Database Backup & Migration-on-Deploy
**User Story**: As a solo developer, I want migrations to run automatically (or via one documented command) on deploy, and a simple backup approach for the Postgres data, so that I don't lose the seeded mapping config or accidentally deploy with a stale schema.

- [ ] Deploy process runs pending migrations before starting the app (documented command or startup hook)
- [ ] Simple backup approach documented (e.g. scheduled `pg_dump` to a file/object storage) — script or cron entry, no dedicated backup service required
- [ ] Restore procedure documented (even if manual) and tested at least once

### 4.3 Health Checks & Basic Logging
**User Story**: As a solo developer, I want basic health checks and structured logs in production, so that when the AIS or Alpha Vantage connection silently dies at 2am, I can find out from logs rather than from a user complaint.

- [ ] `/health` endpoint checks DB connectivity and reports AIS WebSocket connection status (connected/disconnected/last-message-timestamp)
- [ ] Key events (AIS reconnects, Alpha Vantage failures, ingestion errors) logged with timestamps in a consistent format
- [ ] Logs accessible via `docker compose logs` or equivalent without extra tooling required for Phase 1

### 4.4 README: Setup, Run, and Architecture Overview
**User Story**: As a future contributor (or future me), I want a README that explains what MoniMari is, how the two MVP scenarios work, and how to get it running locally, so that the project is understandable without re-deriving the architecture from source.

- [ ] README includes: one-paragraph project pitch, architecture diagram or bullet list (AIS ingest → mapping table → API → dashboard)
- [ ] Local setup instructions: clone, `.env` setup, `docker compose up`, run migrations, run seed script, start frontend
- [ ] Explanation of the two MVP scenarios (Rotterdam / Taiwan Strait) and where their config lives (`tracked_regions`/`tracked_tickers`/`region_ticker_mappings`) so adding a third scenario later is self-service
- [ ] Links to where to obtain Aisstream.io and Alpha Vantage API keys

### 4.5 Deployment Runbook
**User Story**: As a solo developer, I want a short, step-by-step runbook for pushing a new version live and rolling back if something breaks, so that deploys don't require re-remembering the process each time.

- [ ] Documented step-by-step deploy sequence (pull, build, migrate, restart services)
- [ ] Documented rollback approach (e.g. redeploy previous image tag / git revert + redeploy)
- [ ] Documented "known limitations" section (free-tier API rate limits, no auth, single-instance only) so future-you (or collaborators) don't mistake Phase 1 for production-hardened
