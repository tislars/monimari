from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.config import require_env
from app.db.tables import (
    region_ticker_mappings,
    tracked_ports,
    tracked_regions,
    tracked_tickers,
)

PORTS = [
    {
        "un_locode": "NLRTM",
        "port_name": "Port of Rotterdam",
        "country": "NL",
        "lat": 51.9225,
        "lon": 4.4792,
    },
    {
        "un_locode": "TWKHH",
        "port_name": "Port of Kaohsiung",
        "country": "TW",
        "lat": 22.6163,
        "lon": 120.2811,
    },
]

REGIONS = [
    {
        "slug": "rotterdam-congestion",
        "display_name": "Rotterdam Port Congestion Index",
        "region_type": "port_anchorage",
        "port_un_locode": "NLRTM",
        "min_lat": 51.85,
        "max_lat": 52.00,
        "min_lon": 3.95,
        "max_lon": 4.60,
        "index_method": "anchored_vessel_count",
    },
    {
        "slug": "taiwan-strait",
        "display_name": "Taiwan Strait Tech Supply Line",
        "region_type": "shipping_lane",
        "port_un_locode": None,
        "min_lat": 22.00,
        "max_lat": 25.50,
        "min_lon": 117.50,
        "max_lon": 121.00,
        "index_method": "transit_volume_delta",
    },
]

TICKERS = [
    {
        "symbol": "AMKBY",
        "company_name": "A.P. Moller - Maersk A/S (ADR)",
        "exchange": "OTC",
        "sector": "Shipping",
    },
    {
        "symbol": "ZIM",
        "company_name": "ZIM Integrated Shipping Services",
        "exchange": "NYSE",
        "sector": "Shipping",
    },
    {
        "symbol": "TSM",
        "company_name": "Taiwan Semiconductor Mfg. Co. (ADR)",
        "exchange": "NYSE",
        "sector": "Semiconductors",
    },
    {
        "symbol": "AAPL",
        "company_name": "Apple Inc.",
        "exchange": "NASDAQ",
        "sector": "Consumer Electronics",
    },
]

MAPPINGS = [
    {
        "region_slug": "rotterdam-congestion",
        "ticker_symbol": "AMKBY",
        "relationship": "primary",
        "hypothesis": (
            "Maersk container vessels transit this anchorage; congestion delays "
            "cargo and freight revenue."
        ),
        "display_order": 0,
    },
    {
        "region_slug": "rotterdam-congestion",
        "ticker_symbol": "ZIM",
        "relationship": "secondary",
        "hypothesis": (
            "ZIM container vessels also transit the Rotterdam anchorage; tracking a "
            "second carrier shows the congestion effect isn't Maersk-specific."
        ),
        "display_order": 1,
    },
    {
        "region_slug": "taiwan-strait",
        "ticker_symbol": "TSM",
        "relationship": "primary",
        "hypothesis": (
            "TSMC's fabs and Taiwan-based export logistics are directly exposed to "
            "strait disruption; falling transit volume signals shipment delays."
        ),
        "display_order": 0,
    },
    {
        "region_slug": "taiwan-strait",
        "ticker_symbol": "AAPL",
        "relationship": "secondary",
        "hypothesis": (
            "Apple's device supply chain depends heavily on Taiwan-sourced chips "
            "transiting the strait; disruption here can ripple into component "
            "availability."
        ),
        "display_order": 1,
    },
]


def upsert_returning_id(conn, table, values, conflict_cols):
    update_cols = {k: v for k, v in values.items() if k not in conflict_cols}
    stmt = (
        pg_insert(table)
        .values(**values)
        .on_conflict_do_update(index_elements=conflict_cols, set_=update_cols)
        .returning(table.c.id)
    )
    return conn.execute(stmt).scalar_one()


def seed(conn) -> None:
    port_ids = {
        row["un_locode"]: upsert_returning_id(conn, tracked_ports, row, ["un_locode"])
        for row in PORTS
    }

    region_ids = {}
    for region in REGIONS:
        port_un_locode = region["port_un_locode"]
        values = {k: v for k, v in region.items() if k != "port_un_locode"}
        values["port_id"] = port_ids[port_un_locode] if port_un_locode else None
        region_ids[region["slug"]] = upsert_returning_id(conn, tracked_regions, values, ["slug"])

    ticker_ids = {
        row["symbol"]: upsert_returning_id(conn, tracked_tickers, row, ["symbol"])
        for row in TICKERS
    }

    for mapping in MAPPINGS:
        values = {
            "region_id": region_ids[mapping["region_slug"]],
            "ticker_id": ticker_ids[mapping["ticker_symbol"]],
            "relationship": mapping["relationship"],
            "hypothesis": mapping["hypothesis"],
            "display_order": mapping["display_order"],
        }
        upsert_returning_id(conn, region_ticker_mappings, values, ["region_id", "ticker_id"])


def main() -> None:
    engine = create_engine(require_env("DATABASE_URL"))
    with engine.begin() as conn:
        seed(conn)
    print("Seed complete.")


if __name__ == "__main__":
    main()
