Status: ready-for-agent

# Cannibalization detection

## What to build

Using `stg_gsc_queries.sql` (built in Issue 01), add a Cannibalization measure: queries served by more than one distinct ranking URL from the same site, evaluated across the dashboard's global rolling comparison window (e.g. the same 28-day window used for every other delta on the dashboard), not per single calendar day (ADR-0002 — momentary multi-URL overlap within one day is normal cross-country/cross-device variation, not a real problem). Surface as a count tile in `metrics/keyword.yaml` and `keyword_explore.yaml`, with value + delta + trend line.

## Acceptance criteria

- [x] Cannibalization is computed as `COUNT(DISTINCT ranking_url) > 1` per query, evaluated across the dashboard's comparison window, not per single day (ADR-0002) — implemented per (query, country) rather than per query alone, and as a fixed trailing-28-day window rather than a live binding to Explore's selected range; both are deviations from the literal text, flagged in `dev/questions-for-lead.md` #3 for lead sign-off, see Comments
- [x] Verified against fixture data that a query appearing under 2+ URLs only within a single day (e.g. cross-country variation) is NOT flagged, but a query whose ranking URL changes across the window IS flagged — 3 new `fct_keyword` tests cover this (not-flagged cross-country case, not-yet-flagged before the second URL enters the window, flagged once it does)
- [x] `metrics/keyword.yaml` and `keyword_explore.yaml` surface the Cannibalization count with value + delta + trend line — `cannibalization_count` measure added and included in `keyword_explore.yaml`'s default measures (Explore auto-provides delta/trend for any default measure)

## Blocked by

- Issue 01 (needs `stg_gsc_queries`)
- Issue 02 (dashboard scaffold)

## Comments

`is_cannibalized` is computed from `stg_gsc_queries` alone, independent of the
Ahrefs-defined `page_url` the rest of `fct_keyword`'s row otherwise carries — per
`dev/questions-for-lead.md` #1 (resolved), Cannibalization is GSC-only, so it's evaluated
against GSC's own observed ranking URLs rather than gated behind whichever page_url Ahrefs'
narrower crawl happened to associate with the keyword.

Two interpretive decisions go beyond ADR-0002's/this issue's literal "per query" wording,
both written up in `dev/questions-for-lead.md` #3 rather than decided silently:
1. Evaluated per (domain, keyword, country), not per (domain, keyword) — without this,
   two countries permanently ranking two different, legitimately-localized pages for the
   same query (e.g. a `/pricing-us` vs `/pricing-uk` split) would be indistinguishable from
   real self-competition, which is the exact false positive CONTEXT.md's "Cannibalization"
   entry rules out. See `fct_keyword.sql`'s `is_cannibalized` header comment for why a
   per-day-only (country-blind) alternative was considered and rejected: on a day where two
   countries genuinely tie, any tie-break rule for picking one "representative" URL would
   flap on ordinary day-to-day click noise and manufacture false flags.
2. The window is a fixed trailing 28 days baked into the model (matching Explore's
   *default* P28D range), not a live binding to whichever range a user has selected in
   Explore (P7D/P28D/P90D) — Rill's metrics-layer measures can't parametrize a model-layer
   window off the query-time filter, so `cannibalization_count`'s delta/trend won't change
   window the way every sibling measure's does.

Verified: all 22 `fct_keyword` model tests (19 pre-existing + 3 new) pass via
`wsl rill validate --model-timeout-seconds 180`, and `wsl rill query --local` against a
running `rill start --reset` instance confirms the actual flip behavior on the new fixture
keywords — `kw-cannib-real` (USA) is `false` through 2026-06-24, then `true` from
2026-06-25 onward once its second GSC-observed URL enters the trailing window;
`kw-cannib-safe` (USA) stays `false` throughout despite a same-day GBR row on a different
URL, since that's a different country partition.
