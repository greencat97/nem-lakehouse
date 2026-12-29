# Status

Updated 26 December 2026, from the git history, devlog and files.

## Now
- Price and weather ingestion are built, with staging models, `dim_region` and `dim_date` (latest commit is #27).
- No fact table yet.

## Next
1. Fact models that join prices to weather, using the spike threshold in `market_price_settings`.
2. ADR 0001, planned in the devlog but not written.
3. README, which is still the unfilled template.
4. Dagster, mentioned in ADR 0003 for week 3.

## Loose ends
- `CHANGELOG.md` has an uncommitted line, and one dbt entry is listed twice.
- The devlog stops at week 1.
