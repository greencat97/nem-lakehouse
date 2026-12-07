# 0002. Normalise all timestamps to UTC

Status: Accepted, 7 Dec 2026

## Context
AEMO publishes market time (AEST, UTC+10 all year, no daylight saving), and
SETTLEMENTDATE marks the END of each 5-minute interval: a market day runs from
00:05 to the next day's 00:00. Open-Meteo returns whatever timezone is requested.
Melbourne observes daylight saving (UTC+11 in summer), so mixing AEST, local time
and UTC would silently shift price-weather joins by one or two hours.

## Decision
- Ingestion requests weather with timezone=UTC; raw keeps each source's own convention.
- Staging converts everything to UTC: interval_end_utc = settlementdate - 10 h and
  interval_start_utc = interval_end_utc - 5 min. The original AEST value is kept as
  interval_end_market_time for traceability.
- All joins and aggregations use UTC; only the dashboard converts to Australia/Melbourne.

## Consequences
- Joins stay correct across daylight saving changes.
- Hourly price buckets use interval_start_utc, so the 00:05 interval belongs to the 00:00 hour.
- Dashboards and reports must convert for display.
