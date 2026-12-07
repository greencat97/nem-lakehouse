"""Integration tests: parsed records load into DuckDB exactly once."""

from datetime import datetime
from pathlib import Path

from nem_lakehouse.ingest import load
from nem_lakehouse.ingest.aemo import DispatchPrice


def _records() -> list[DispatchPrice]:
    interval_end = datetime(2026, 11, 29, 0, 5)
    return [
        DispatchPrice(
            settlementdate=interval_end,
            regionid="VIC1",
            intervention=0,
            rrp=-12.5,
            price_status="FIRM",
        ),
        DispatchPrice(
            settlementdate=interval_end,
            regionid="NSW1",
            intervention=0,
            rrp=98.12,
            price_status="FIRM",
        ),
    ]


def test_loading_twice_inserts_nothing_the_second_time(tmp_path: Path) -> None:
    con = load.connect(tmp_path / "test.duckdb")
    assert load.load_dispatch_prices(con, _records(), "a.zip") == 2
    assert load.load_dispatch_prices(con, _records(), "a.zip") == 0
    assert load.row_count(con) == 2
    con.close()


def test_existing_rows_are_never_overwritten(tmp_path: Path) -> None:
    con = load.connect(tmp_path / "test.duckdb")
    load.load_dispatch_prices(con, _records(), "first.zip")
    load.load_dispatch_prices(con, _records(), "second.zip")
    sources = con.execute(f"select distinct _source_file from {load.TABLE}").fetchall()
    assert sources == [("first.zip",)]
    con.close()


def test_table_survives_reconnect(tmp_path: Path) -> None:
    db = tmp_path / "test.duckdb"
    con = load.connect(db)
    load.load_dispatch_prices(con, _records(), "a.zip")
    con.close()

    con = load.connect(db)
    assert load.row_count(con) == 2
    con.close()


def test_empty_input_inserts_nothing(tmp_path: Path) -> None:
    con = load.connect(tmp_path / "test.duckdb")
    assert load.load_dispatch_prices(con, [], "empty.zip") == 0
    con.close()


def test_raw_table_has_primary_key(tmp_path: Path) -> None:
    con = load.connect(tmp_path / "test.duckdb")
    constraints = con.execute(
        "select constraint_type from duckdb_constraints() where table_name = 'aemo__dispatch_price'"
    ).fetchall()
    assert ("PRIMARY KEY",) in constraints
    con.close()
