"""Command line entry point.

Usage: python -m nem_lakehouse.ingest --start 2026-11-01 --end 2026-11-30
"""

from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

from nem_lakehouse.ingest.pipeline import run_ingest


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, run the ingest and log a summary."""
    default_end = date.today() - timedelta(days=2)  # the archive lags 1-2 days
    parser = argparse.ArgumentParser(description="Download, parse and load AEMO dispatch prices.")
    parser.add_argument("--start", type=date.fromisoformat, default=default_end - timedelta(days=6))
    parser.add_argument("--end", type=date.fromisoformat, default=default_end)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--db", type=Path, default=Path("data/warehouse.duckdb"))
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    summary = run_ingest(args.start, args.end, args.raw_dir, args.db)
    logging.info("done: %s", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
