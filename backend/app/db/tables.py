from sqlalchemy import (
    Boolean,
    Column,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Table,
    TIMESTAMP,
    func,
)

from app.db.base import metadata

tracked_ports = Table(
    "tracked_ports",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("un_locode", String(5), nullable=False, unique=True),
    Column("port_name", String(100), nullable=False),
    Column("country", String(2), nullable=False),
    Column("lat", Numeric(9, 6), nullable=False),
    Column("lon", Numeric(9, 6), nullable=False),
    Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=func.now()),
)

tracked_regions = Table(
    "tracked_regions",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("slug", String(60), nullable=False, unique=True),
    Column("display_name", String(100), nullable=False),
    Column("region_type", String(20), nullable=False),
    Column("port_id", ForeignKey("tracked_ports.id", ondelete="SET NULL"), nullable=True),
    Column("min_lat", Numeric(9, 6), nullable=False),
    Column("max_lat", Numeric(9, 6), nullable=False),
    Column("min_lon", Numeric(9, 6), nullable=False),
    Column("max_lon", Numeric(9, 6), nullable=False),
    Column("index_method", String(30), nullable=False),
    Column("is_active", Boolean, nullable=False, server_default="true"),
    Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=func.now()),
)

tracked_tickers = Table(
    "tracked_tickers",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("symbol", String(15), nullable=False, unique=True),
    Column("company_name", String(100), nullable=False),
    Column("exchange", String(20), nullable=False),
    Column("sector", String(30), nullable=False),
    Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=func.now()),
)
