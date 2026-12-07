"""Command line entry point.

Usage:
    python -m nem_lakehouse.ingest
    python -m nem_lakehouse.ingest --source aemo --start 2026-11-01 --end 2026-11-30
    python -m nem_lakehouse.ingest --source weather --start 2025-12-01 --end 2026-12-06
"""

from __future__ import annotations

import argparse
import logging
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from nem_lakehouse.ingest import openmeteo
from nem_lakehouse.ingest.pipeline import run_ingest, run_weather_ingest

AEMO_LAG_DAYS = 2  # the AEMO archive lags 1-2 days


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, run the requested ingests and log a summary of each."""
    parser = argparse.ArgumentParser(
        description="Download and load AEMO dispatch prices and Open-Meteo weather."
    )
    parser.add_argument("--source", choices=("aemo", "weather", "all"), default="all")
    parser.add_argument("--start", type=date.fromisoformat, default=None)
    parser.add_argument("--end", type=date.fromisoformat, default=None)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--db", type=Path, default=Path("data/warehouse.duckdb"))
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    if args.source in ("aemo", "all"):
        end = args.end or date.today() - timedelta(days=AEMO_LAG_DAYS)
        start = args.start or end - timedelta(days=6)
        logging.info("aemo done: %s", run_ingest(start, end, args.raw_dir, args.db))

    if args.source in ("weather", "all"):
        end = args.end or datetime.now(UTC).date()
        start = args.start or end - timedelta(days=openmeteo.REVISION_DAYS)
        logging.info("weather done: %s", run_weather_ingest(start, end, args.db))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
