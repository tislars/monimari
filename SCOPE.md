# MoniMari — The Supply Chain Sentiment Ticker

## 1. Project Summary

MoniMari is a real-time dashboard that links live maritime AIS (Automatic Identification System) vessel telemetry to the stock market movements of companies whose business depends on the physical flow of goods through specific ports and shipping lanes. The core idea: when ships pile up at a chokepoint (a port anchorage or a strait), that is a leading physical-world signal of supply chain stress — and that stress eventually shows up in the share price of the shipping companies, retailers, and manufacturers who depend on that route.

MoniMari surfaces this correlation live: a map shows vessel density and congestion at a small number of hand-picked "tracked regions," side-by-side with live price charts of the stock tickers hypothesized to be affected by that region. It does not claim statistical proof of causation — Phase 1 is a visual/narrative correlation tool for a curated set of scenarios, not a general-purpose predictive model.

## 2. Data Model Strategy: The Mapping Table

### 2.1 Design Principle

The system needs to connect two different kinds of entities:

- **Physical entities**: ports, geographic bounding boxes (used to query/filter the AIS stream), and individual vessels (IMO numbers).
- **Financial entities**: stock tickers.

Rather than one giant flat "mapping table," Phase 1 uses a small normalized set of reference tables plus one true many-to-many junction table (`region_ticker_mappings`), which is the actual "mapping table" the requirements refer to. This keeps AIS bounding-box queries, port metadata, and ticker metadata independently reusable, while the junction table is the single place that encodes the business hypothesis ("this region affects this ticker").

Types below are written in PostgreSQL syntax (the Phase 1 recommended DB); all are trivially portable to MySQL (`SERIAL` → `INT AUTO_INCREMENT`, `NUMERIC` → `DECIMAL`, `TIMESTAMPTZ` → `TIMESTAMP`).

### 2.2 Table: `tracked_ports`

Reference data for real-world ports of interest. Not queried directly by the AIS filter (bounding boxes are), but used for map labels, congestion-index anchoring, and UI display.

| Column | Type | Description |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Internal ID |
| `un_locode` | `VARCHAR(5) UNIQUE NOT NULL` | UN/LOCODE, e.g. `NLRTM`, `TWKHH` |
| `port_name` | `VARCHAR(100) NOT NULL` | e.g. "Port of Rotterdam" |
| `country` | `VARCHAR(2) NOT NULL` | ISO 3166-1 alpha-2, e.g. `NL`, `TW` |
| `lat` | `NUMERIC(9,6) NOT NULL` | Point location, e.g. `51.922500` |
| `lon` | `NUMERIC(9,6) NOT NULL` | Point location, e.g. `4.479200` |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |

### 2.3 Table: `tracked_regions`

The bounding boxes actually sent to Aisstream.io as AIS subscription filters, and rendered as overlay rectangles on the map. A region optionally references a port (for a congestion scenario) but can also represent an open-water chokepoint like a strait (no single port).

| Column | Type | Description |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Internal ID |
| `slug` | `VARCHAR(60) UNIQUE NOT NULL` | e.g. `rotterdam-congestion`, `taiwan-strait` |
| `display_name` | `VARCHAR(100) NOT NULL` | e.g. "Rotterdam Port Congestion Index" |
| `region_type` | `VARCHAR(20) NOT NULL` | Enum-like: `port_anchorage` \| `shipping_lane` |
| `port_id` | `INTEGER NULL REFERENCES tracked_ports(id)` | Nullable — null for open-water lanes |
| `min_lat` | `NUMERIC(9,6) NOT NULL` | Bounding box south edge |
| `max_lat` | `NUMERIC(9,6) NOT NULL` | Bounding box north edge |
| `min_lon` | `NUMERIC(9,6) NOT NULL` | Bounding box west edge |
| `max_lon` | `NUMERIC(9,6) NOT NULL` | Bounding box east edge |
| `index_method` | `VARCHAR(30) NOT NULL` | `anchored_vessel_count` \| `transit_volume_delta` (see §3) |
| `is_active` | `BOOLEAN NOT NULL DEFAULT true` | Toggle a region on/off without deleting it |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |

### 2.4 Table: `tracked_tickers`

| Column | Type | Description |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Internal ID |
| `symbol` | `VARCHAR(15) UNIQUE NOT NULL` | Alpha Vantage `symbol` param, e.g. `TSM`, `AAPL`, `AMKBY` |
| `company_name` | `VARCHAR(100) NOT NULL` | e.g. "Taiwan Semiconductor Manufacturing Co." |
| `exchange` | `VARCHAR(20) NOT NULL` | e.g. `NYSE`, `NASDAQ`, `OTC` |
| `sector` | `VARCHAR(30) NOT NULL` | e.g. `Shipping`, `Semiconductors`, `Consumer Electronics` |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |

### 2.5 Table: `region_ticker_mappings` (the Mapping Table)

The actual many-to-many junction between physical regions and financial tickers. This is the table the app queries at runtime to know "which tickers do I chart next to this map region."

| Column | Type | Description |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Internal ID |
| `region_id` | `INTEGER NOT NULL REFERENCES tracked_regions(id)` | |
| `ticker_id` | `INTEGER NOT NULL REFERENCES tracked_tickers(id)` | |
| `relationship` | `VARCHAR(20) NOT NULL DEFAULT 'primary'` | `primary` \| `secondary` — controls default chart emphasis |
| `hypothesis` | `TEXT NOT NULL` | Human-readable rationale, shown in UI tooltip, e.g. "Maersk container vessels transit this anchorage; congestion delays cargo and freight revenue." |
| `display_order` | `SMALLINT NOT NULL DEFAULT 0` | Ordering in the ticker list/chart tabs |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |
| | | `UNIQUE (region_id, ticker_id)` |

### 2.6 Table: `tracked_vessels`

A small curated watchlist of individually named vessels (identified by real-world IMO number), shown with labels on the map and optionally used to refine the congestion index (e.g. weight known Maersk-operated vessels higher). Not required for the index math in Phase 1, but present so the "Vessel IMO number" entity from the requirements is a first-class, queryable record rather than only implicit in raw AIS messages.

| Column | Type | Description |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Internal ID |
| `imo_number` | `VARCHAR(7) UNIQUE NOT NULL` | IMO ship identification number, e.g. `9778792` |
| `mmsi` | `VARCHAR(9) NULL` | Maritime Mobile Service Identity — this is the key actually broadcast in most AIS position reports; nullable since it can be resolved after first sighting via `ShipStaticData` messages |
| `vessel_name` | `VARCHAR(100) NULL` | e.g. "MAERSK ESSEX" |
| `vessel_type` | `VARCHAR(40) NULL` | e.g. "Container Ship" |
| `operator` | `VARCHAR(60) NULL` | e.g. "Maersk" |
| `region_id` | `INTEGER NULL REFERENCES tracked_regions(id)` | Region this vessel is normally associated with |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |

> Note: AIS position reports key on MMSI, not IMO. IMO numbers only appear in `ShipStaticData` messages. `tracked_vessels` is deliberately seeded/updated manually or semi-manually in Phase 1 (no automated IMO↔MMSI reconciliation pipeline) to keep scope small.

### 2.7 Example Seed Data (illustrative, not exhaustive)

**`tracked_ports`**

| un_locode | port_name | country | lat | lon |
|---|---|---|---|---|
| NLRTM | Port of Rotterdam | NL | 51.9225 | 4.4792 |
| TWKHH | Port of Kaohsiung | TW | 22.6163 | 120.2811 |

**`tracked_regions`**

| slug | display_name | region_type | port_id | bbox (min_lat, max_lat, min_lon, max_lon) | index_method |
|---|---|---|---|---|---|
| rotterdam-congestion | Rotterdam Port Congestion Index | port_anchorage | (NLRTM) | 51.85, 52.00, 3.95, 4.60 | anchored_vessel_count |
| taiwan-strait | Taiwan Strait Tech Supply Line | shipping_lane | null | 22.00, 25.50, 117.50, 121.00 | transit_volume_delta |

**`tracked_tickers`**

| symbol | company_name | exchange | sector |
|---|---|---|---|
| AMKBY | A.P. Moller - Maersk A/S (ADR) | OTC | Shipping |
| ZIM | ZIM Integrated Shipping Services | NYSE | Shipping |
| TSM | Taiwan Semiconductor Mfg. Co. (ADR) | NYSE | Semiconductors |
| AAPL | Apple Inc. | NASDAQ | Consumer Electronics |

**`region_ticker_mappings`**

| region | ticker | relationship |
|---|---|---|
| rotterdam-congestion | AMKBY | primary |
| rotterdam-congestion | ZIM | secondary (optional) |
| taiwan-strait | TSM | primary |
| taiwan-strait | AAPL | secondary |

## 3. Phase 1 MVP Boundaries

Phase 1 tracks **exactly two** scenarios. No user-facing region/ticker creation UI exists — all mapping config is seeded via migration/seed scripts (Epic 1). Adding a third scenario later is "add rows," not "add features."

### Scenario A: Rotterdam Port Congestion Index

- **Port**: Port of Rotterdam, Netherlands (UN/LOCODE `NLRTM`).
- **AIS bounding box**: `51.85–52.00 N`, `3.95–4.60 E` — covers the Maasvlakte anchorage area and the approach channel from the North Sea into the port basin.
- **Congestion index (`anchored_vessel_count`)**: count of unique vessels (by MMSI) inside the bounding box whose AIS navigational status = `1` ("at anchor") or reported speed-over-ground < 1 knot, over a rolling window (e.g. last 15 minutes). A rising count = rising congestion.
- **Primary ticker**: `AMKBY` — A.P. Moller-Maersk ADR (OTC). Chosen over the native Copenhagen listing (`MAERSK-B.CPH`) because Alpha Vantage's free tier reliably covers US/OTC-listed symbols; the native listing requires a premium plan.
- **Optional secondary ticker**: `ZIM` (ZIM Integrated Shipping Services, NYSE) — a second real container carrier, useful to show the effect isn't Maersk-specific.

### Scenario B: Taiwan Strait Tech Supply Line

- **Anchor port for reference**: Port of Kaohsiung, Taiwan (UN/LOCODE `TWKHH`), Taiwan's largest port and a major export point for electronics/components.
- **AIS bounding box**: `22.00–25.50 N`, `117.50–121.00 E` — the Taiwan Strait chokepoint, from south of Kaohsiung up past the Taiwan/Fujian (mainland China) coastline.
- **Index (`transit_volume_delta`)**: count of unique vessels crossing the bounding box per hour, compared against a rolling baseline (e.g. trailing 24h average). A sharp drop (not a rise) is the disruption signal here — fewer transits implies blockage/rerouting/geopolitical disruption, unlike Rotterdam where more anchored vessels = worse.
- **Primary ticker**: `TSM` — Taiwan Semiconductor Manufacturing Co. ADR (NYSE). TSMC's fabs and Taiwan-based export logistics are directly exposed to strait disruption.
- **Secondary ticker**: `AAPL` — Apple Inc. (NASDAQ), as the major downstream OEM whose device supply chain depends heavily on Taiwan-sourced chips.

### Explicitly Out of Scope for Phase 1

- No user-facing UI to add/edit tracked regions, vessels, or tickers (seed-data only).
- No user accounts, authentication, or multi-tenant configuration.
- No alerting/notification system (email, SMS, webhook).
- No statistical correlation modeling (e.g. computed correlation coefficients, regression, ML forecasting) — Phase 1 is visual/side-by-side, not analytical.
- No historical backtesting UI beyond the live rolling window described above.
- No automated IMO↔MMSI reconciliation service; `tracked_vessels` is manually curated.
- No mobile app; a responsive web dashboard is sufficient.
- No support for scenarios beyond the two defined above.
