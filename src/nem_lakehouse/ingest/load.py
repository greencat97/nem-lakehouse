"""Load parsed records into the DuckDB raw schema, idempotently."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from nem_lakehouse.ingest.aemo import DispatchPrice

TABLE = "raw.aemo__dispatch_price"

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

INSERT = f"""
insert into {TABLE} values (?, ?, ?, ?, ?, ?, ?)
on conflict (settlementdate, regionid, intervention) do nothing
"""


def connect(db_path: Path) -> duckdb.DuckDBPyConnection:
    """Open (or create) the warehouse file and make sure the raw table exists."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute("create schema if not exists raw")
    con.execute(CREATE_TABLE)
    return con


def row_count(con: duckdb.DuckDBPyConnection) -> int:
    """Return the number of rows in the raw dispatch price table."""
    result = con.execute(f"select count(*) from {TABLE}").fetchone()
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
