# Devlog: nem-lakehouse

A weekly record of what was planned, shipped and learned. Newest week first.

---

## Week 1 (30 Nov – 7 Dec 2026): setup and AEMO ingestion

**Planned:** Setup week (tools, template repo, project board), then Week 1 issues #1–#7:
rename placeholders, protect main, explore AEMO files, download, parse, load, `make ingest`.

**Shipped:**
- Dev environment: uv, gh, Docker, pre-commit, signed commits, `~/code/portfolio` outside iCloud.
- `python-project-template`: src layout, ruff, mypy (strict), pytest + coverage, pre-commit
  (ruff, gitleaks, nbstripout), GitHub Actions CI, Makefile.
- Repo protections: `main` ruleset (PR + green CI required, no force push), squash-only merges.
- #3 `notebooks/01_explore_prices.ipynb`: documented the AEMO DISPATCHIS file format.
- #4 `aemo.list_files` / `aemo.download`: daily archive URLs; skips files already on disk;
  writes via `.part` so interrupted downloads never look complete.
- #5 `aemo.parse_dispatch_price`: pydantic `DispatchPrice` model, nested-zip reader, column
  names taken from each file's own `I` header row, `zip(strict=True)`, errors name file and line.
- #6 `load.load_dispatch_prices`: DuckDB `raw.aemo__dispatch_price` with primary key
  `(settlementdate, regionid, intervention)` and `ON CONFLICT DO NOTHING`, plus
  `_source_file` and `_loaded_at_utc` lineage columns.
- #7 `make ingest`: download → parse → load for any date range.
- Loaded all of November 2026: 30 files, 43,200 rows (288 intervals × 5 regions × 30 days).
  A second run inserted 0 rows.
- 19 tests passing; `aemo.py` at 97% coverage.

**Slipped:** Nothing. Week 1 finished on 7 Dec, the day it was scheduled to start.

**Learned:**
- AEMO `SETTLEMENTDATE` marks the **end** of each 5-minute interval, in market time
  (AEST, UTC+10, no daylight saving). An archive "day" runs 00:05 to 00:00 the next day.
  Proven from the data, not assumed.
- Negative prices are normal: VIC1 averaged −$3.91/MWh on Sunday 29 Nov 2026. Quality
  checks must allow prices down to the −$1,000/MWh market floor, not just `>= 0`.
- Idempotency is what makes pipelines safe to re-run. Here it comes from two places:
  downloads skip existing files, and loads skip existing primary keys.
- Git discipline: run `git commit` on its own and confirm it succeeded before pushing.
  Pre-commit hooks that fix files stop the commit, so the fixed file must be re-added.
  Twice I edited on `main` after `git switch -c` failed because the branch already existed.

**Decisions:**
- Use the NEMWeb **Archive** (one zip per day, 13 months kept) rather than Current
  (288 files per day, 2 days kept). Trade-off: the archive lags 1–2 days.
- Raw layer is append-only: `ON CONFLICT DO NOTHING`, never update. Corrections happen in dbt.
- Store `settlementdate` exactly as published; convert to UTC in dbt staging (ADR 0002 to write).
- dbt Core 1.x over dbt 2.0 because the Fusion DuckDB adapter is still beta (ADR 0003 to write).

**Next week:** Open-Meteo weather ingestion; dbt staging and marts; write ADRs 0001–0003.
