"""Load parsed records into the DuckDB raw schema, idempotently."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from nem_lakehouse.ingest.aemo import DispatchPrice
from nem_lakehouse.ingest.openmeteo import WeatherHour

TABLE = "raw.aemo__dispatch_price"
WEATHER_TABLE = "raw.openmeteo__weather_hourly"

CREATE_TABLE = f"""
create table if not exists {TABLE} (
    settlementdate  timestamp not null,  -- interval END, market time (AEST), as published
    regionid        varchar   not null,
    intervention    integer   not null,
    rrp             double    not null,  -- $/MWh, ex GST; can be negative
    price_status    varchar,
    _source_file    varchar   not null,
    _loaded_at_utc  timestamp not null,
    primary key (settlementdate, regionid, intervention)
)
"""

CREATE_WEATHER_TABLE = f"""
create table if not exists {WEATHER_TABLE} (
    location              varchar   not null,  -- our name for the point, e.g. 'melbourne'
    time_utc              timestamp not null,  -- start of the hour, UTC
    temperature_2m        double,              -- °C
    apparent_temperature  double,              -- °C
    wind_speed_10m        double,              -- km/h
    cloud_cover           double,              -- %
    _loaded_at_utc        timestamp not null,
    primary key (location, time_utc)
)
"""

INSERT = f"""
insert into {TABLE} values (?, ?, ?, ?, ?, ?, ?)
on conflict (settlementdate, regionid, intervention) do nothing
"""

UPSERT_WEATHER = f"""
insert into {WEATHER_TABLE} values (?, ?, ?, ?, ?, ?, ?)
on conflict (location, time_utc) do update set
    temperature_2m       = excluded.temperature_2m,
    apparent_temperature = excluded.apparent_temperature,
    wind_speed_10m       = excluded.wind_speed_10m,
    cloud_cover          = excluded.cloud_cover,
    _loaded_at_utc       = excluded._loaded_at_utc
"""


def connect(db_path: Path) -> duckdb.DuckDBPyConnection:
    """Open (or create) the warehouse file and make sure the raw tables exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute("create schema if not exists raw")
    con.execute(CREATE_TABLE)
    con.execute(CREATE_WEATHER_TABLE)
    return con


def row_count(con: duckdb.DuckDBPyConnection, table: str = TABLE) -> int:
    """Return the number of rows in a raw table (dispatch prices by default)."""
    result = con.execute(f"select count(*) from {table}").fetchone()
    return int(result[0]) if result else 0


def load_dispatch_prices(
    con: duckdb.DuckDBPyConnection, records: Sequence[DispatchPrice], source_file: str
) -> int:
    """Insert records into the raw table and return how many rows were new.

    Raw data is append-only: a row whose natural key already exists is left untouched,
    so loading the same file twice inserts nothing the second time.
    """
    if not records:
        return 0
    loaded_at = datetime.now(UTC).replace(tzinfo=None)
    rows = [
        (
            r.settlementdate,
            r.regionid,
            r.intervention,
            r.rrp,
            r.price_status,
            source_file,
            loaded_at,
        )
        for r in records
    ]
    before = row_count(con)
    con.executemany(INSERT, rows)
    return row_count(con) - before


def load_weather_hours(con: duckdb.DuckDBPyConnection, records: Sequence[WeatherHour]) -> int:
    """Upsert weather rows and return how many were new.

    Unlike AEMO prices, recent archive weather is provisional (forecast-filled) and
    gets revised, so an existing (location, time_utc) row is overwritten with the
    latest values instead of kept. Re-loading still never adds duplicate rows.
    """
    if not records:
        return 0
    loaded_at = datetime.now(UTC).replace(tzinfo=None)
    rows = [
        (
            r.location,
            r.time_utc,
            r.temperature_2m,
            r.apparent_temperature,
            r.wind_speed_10m,
            r.cloud_cover,
            loaded_at,
        )
        for r in records
    ]
    before = row_count(con, WEATHER_TABLE)
    con.executemany(UPSERT_WEATHER, rows)
    return row_count(con, WEATHER_TABLE) - before
