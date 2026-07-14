Status: ready-for-agent

# Cannibalization detection

## What to build

Using `stg_gsc_queries.sql` (built in Issue 01), add a Cannibalization measure: queries served by more than one distinct ranking URL from the same site, evaluated across the dashboard's global rolling comparison window (e.g. the same 28-day window used for every other delta on the dashboard), not per single calendar day (ADR-0002 — momentary multi-URL overlap within one day is normal cross-country/cross-device variation, not a real problem). Surface as a count tile in `metrics/keyword.yaml` and `keyword_explore.yaml`, with value + delta + trend line.

## Acceptance criteria

- [ ] Cannibalization is computed as `COUNT(DISTINCT ranking_url) > 1` per query, evaluated across the dashboard's comparison window, not per single day (ADR-0002)
- [ ] Verified against fixture data that a query appearing under 2+ URLs only within a single day (e.g. cross-country variation) is NOT flagged, but a query whose ranking URL changes across the window IS flagged
- [ ] `metrics/keyword.yaml` and `keyword_explore.yaml` surface the Cannibalization count with value + delta + trend line

## Blocked by

- Issue 01 (needs `stg_gsc_queries`)
- Issue 02 (dashboard scaffold)
