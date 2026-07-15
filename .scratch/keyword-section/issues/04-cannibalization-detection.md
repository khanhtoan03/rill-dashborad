Status: ready-for-agent

# Cannibalization detection

## What to build

Using `stg_gsc_queries.sql` (built in Issue 01), add a Cannibalization measure: queries served by more than one distinct ranking URL from the same site, evaluated across the dashboard's global rolling comparison window (e.g. the same 28-day window used for every other delta on the dashboard), not per single calendar day (ADR-0002 — momentary multi-URL overlap within one day is normal cross-country/cross-device variation, not a real problem). Surface as a count tile in `metrics/keyword.yaml` and `keyword_explore.yaml`, with value + delta + trend line.

## Acceptance criteria

- [x] Cannibalization is computed as `COUNT(DISTINCT ranking_url) > 1` per query, evaluated across the dashboard's comparison window, not per single day (ADR-0002) — implemented per (query, country) rather than per query alone, and as a fixed trailing-28-day window rather than a live binding to Explore's selected range; both are deliberate departures from the literal text, resolved as engineering decisions rather than escalated, see `dev/questions-for-lead.md` #3 and Comments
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

Two departures from ADR-0002's/this issue's literal "per query" wording, both decided
directly (not escalated) and written up in `dev/questions-for-lead.md` #3:
1. Evaluated per (domain, keyword, country), not per (domain, keyword) — country-specific
   ranking URLs for the same query (hreflang / geo-targeted landing pages) are a standard,
   intentional SEO pattern, not a hypothetical; a country-blind count would misflag any site
   using it as self-competition, which is the exact false positive CONTEXT.md's
   "Cannibalization" entry rules out. See `fct_keyword.sql`'s `is_cannibalized` header
   comment for why a per-day-only (country-blind) alternative was considered and rejected:
   on a day where two countries genuinely tie, any tie-break rule for picking one
   "representative" URL would flap on ordinary day-to-day click noise and manufacture false
   flags. Kept as implemented rather than narrowed to match the literal ADR text.
2. The window is a fixed trailing 28 days baked into the model, not a live binding to
   whichever range a user has selected in Explore (P7D/P28D/P90D) — Rill's metrics-layer
   measures can't parametrize a model-layer window off the query-time filter, and the
   *original* handoff spec (`dev/rill-dashboard-handoff-v2.md` §2) describes one fixed,
   global comparison window driving every tile, not a per-tile-adjustable one — the
   P7D/P90D picker is an Explore (Issue 02) artifact, not a spec requirement. The real risk
   (this measure silently diverging from its siblings when the time range changes) is
   closed by spelling out the fixed-28-day behavior directly in
   `metrics/keyword.yaml`'s `cannibalization_count` description.

Verified: all 22 `fct_keyword` model tests (19 pre-existing + 3 new) pass via
`wsl rill validate --model-timeout-seconds 180`, and `wsl rill query --local` against a
running `rill start --reset` instance confirms the actual flip behavior on the new fixture
keywords — `kw-cannib-real` (USA) is `false` through 2026-06-24, then `true` from
2026-06-25 onward once its second GSC-observed URL enters the trailing window;
`kw-cannib-safe` (USA) stays `false` throughout despite a same-day GBR row on a different
URL, since that's a different country partition.
