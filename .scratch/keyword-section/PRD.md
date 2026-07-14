Status: ready-for-agent

# Organic Signal — Keyword Section (Week 1)

## Problem Statement

The marketing team currently pulls keyword performance manually from Ahrefs and GSC every reporting cycle to answer "which keywords are moving, and is that good?" — a recurring, manual, comparison-free pull that this dashboard is meant to eliminate entirely. Of the five sections planned for Organic Signal, Keyword is called out in the build sequence as the highest-ROI section and the one that proves the project, so it ships first.

## Solution

Build the Keyword universe as a Rill fact table (`fct_keyword`) joining Ahrefs' organic-keyword data with GSC's query-level data, expose it through a `metrics/keyword.yaml` metrics view, and surface it as a Rill Explore dashboard (`keyword_explore.yaml`) — following the "every tile shows change over time" and "100% auto-synced, zero manual MKT input" rules from the project's hard requirements. Metrics that can't be computed from a synced source, or that depend on inputs not yet decided (competitor set, brand terms), are excluded from this slice and tracked separately rather than guessed at.

## User Stories

1. As a marketer, I want to see the total count of organic keywords the domain ranks for, so that I can track overall keyword footprint growth.
2. As a marketer, I want keywords grouped into position buckets (Top 3 / 4-10 / 11-20 / 21-50 / 51-100), so that I can see the shape of the ranking distribution, not just a single average.
3. As a marketer, I want to see how the position-bucket distribution has changed over the comparison window, so that I can tell whether rankings are trending up or down.
4. As a marketer, I want a count of keywords in the Top 3 and Top 10, so that I can track the highest-value ranking tier specifically.
5. As a marketer, I want a count of Improved keywords (position got better) and Declined keywords (position got worse) over the comparison window, so that I know where to focus attention.
6. As a marketer, I want a count of Striking-distance keywords (position 11-20), so that I can see near-term opportunities close to page 1.
7. As a marketer, I want Estimated organic traffic and Traffic value ($) for the keyword set, so that I have Ahrefs' own opportunity-sizing figures on the dashboard.
8. As a marketer, I want to see which page URL ranks for a given keyword, so that I can connect keyword performance back to a specific piece of content.
9. As a marketer, I want a Keyword value figure (real clicks × the ranking page's conversion rate), so that I can see which keywords are actually contributing to signups/MRR, not just traffic.
10. As a marketer, I want to see Cannibalization — queries served by more than one distinct URL across the comparison window — so that I can catch and fix pages competing against each other.
11. As a marketer, I want every keyword metric to show its value, its delta vs. the prior comparison period, and a trend line, so that a bare number is never presented without context (project hard rule #1).
12. As a marketer, I want to filter the Keyword view by position bucket, country, and page URL, so that I can drill into a specific ranking tier, market, or page.
13. As a marketer, I want to filter/select by date and comparison window, so that the deltas and trends reflect the period I care about.
14. As a marketer, I want every keyword number to be pulled automatically on a schedule with zero manual entry, so that the dashboard never depends on someone remembering to update a spreadsheet (project hard rule #2).
15. As a developer, I want `fct_keyword` to have a stable daily grain even though Ahrefs doesn't re-crawl daily, so that day-over-day comparisons never break due to missing rows (see ADR-0001, forward-fill).
16. As a developer, I want the Cannibalization check to be based on the dashboard's rolling comparison window rather than a single day, so that normal per-day country/device variation isn't misreported as cannibalization (see ADR-0002).
17. As a developer, I want the metrics view and Explore dashboard to read from `fct_keyword` alone, so that there's a single seam to test and reason about rather than duplicating logic in the dashboard layer.

## Implementation Decisions

- **New/modified modules**: `models/stg_gsc_queries.sql` (new — query-grain staging from the GSC BigQuery export, parallel to the existing `stg_gsc_pages` used by `fct_page`), `models/stg_ahrefs_keywords.sql` (new — normalizes the Ahrefs organic-keywords pull), `models/fct_keyword.sql` (new — grain: keyword × ranking URL × date), `metrics/keyword.yaml` (extends the example already sketched in `dev/rill-dashboard-handoff-v2.md` §6), `dashboards/keyword_explore.yaml` (new).
- **Keyword universe** (see `CONTEXT.md`) is sourced from Ahrefs' organic-keywords data, not Rank Tracker — Rank Tracker requires a pre-configured tracked-keyword list, which is a heavier, more manual setup than this slice needs.
- **Forward-fill across Ahrefs crawl gaps** (ADR-0001): `fct_keyword` writes one row per keyword per calendar day regardless of whether Ahrefs re-crawled that day, carrying forward the last known value, so `position_delta` (`position - LAG(position) OVER (PARTITION BY keyword ORDER BY date)`) is always well-defined.
- **Cannibalization window** (ADR-0002): `COUNT(DISTINCT ranking_url) > 1` per query is evaluated across the dashboard's global rolling comparison window, not per calendar day.
- **Keyword value** (see `CONTEXT.md`): computed as the keyword's own GSC click count (keyword grain, not page grain) multiplied by the ranking page's conversion rate, the latter joined in from `fct_page` (`signups / sessions`). This is distinct from Ahrefs' own "Traffic value ($)," which stays as Ahrefs' independent estimate.
- **Derived fields on `fct_keyword`**: `position_bucket` (CASE on position → Top 3 / 4-10 / 11-20 / 21-50 / 51-100), `is_striking_distance` (position BETWEEN 11 AND 20), `position_delta`, `keyword_value` — all as specified in `dev/rill-dashboard-handoff-v2.md` §5 and refined above.
- **Canonical `position` source when Ahrefs and GSC disagree**: resolved with the project lead — GSC is canonical for position-based metrics, Ahrefs supplements where GSC has no data (see ADR-0004). This reverses the Ahrefs-as-working-default assumption originally in this PRD; implementation should build `fct_keyword`'s position logic GSC-first.
- **Ahrefs/GA4 API field-level availability** (e.g. whether `est_traffic`/`traffic_value` are gated behind a plan tier) is being checked by a background research pass; findings land in `dev/research/ahrefs-ga4-metric-availability.md`. Any metric confirmed unavailable gets a one-line `# SKIPPED:` comment in `metrics/keyword.yaml` pointing at that file, per the agreed gap-tracking convention — implementation is not blocked on waiting for that file to land first.

## Testing Decisions

- **Seam**: the SQL transform layer (`models/fct_keyword.sql`), tested with local fixture rows standing in for `stg_gsc_queries` and `stg_ahrefs_keywords` output — no live BigQuery or Ahrefs API dependency required to test this slice. This is the single seam for this feature; the metrics view and Explore dashboard are thin views over `fct_keyword` and aren't separately tested.
- **What a good test asserts**: the shape and values of `fct_keyword`'s query output (columns, bucket assignment, delta values, cannibalization flags) for known fixture input — not the internal SQL structure (CTE names, join order) used to get there.
- **Modules under test**: `fct_keyword.sql`'s derived fields specifically — `position_bucket` boundaries (11/20/50/100 edges), `is_striking_distance`, `position_delta` forward-fill behavior across a gap in Ahrefs crawl dates (ADR-0001), `keyword_value` (GSC clicks × `fct_page` conversion rate), and the Cannibalization window logic (ADR-0002).
- **Prior art**: none yet in this repo — this is the first model built, so this feature's tests set the pattern for testing later Rill models (Site Audit, Backlink, AI Visibility) in subsequent weeks.

## Out of Scope

- **Share of Voice** and **Competitor keyword overlap** — both need a competitor domain set, which is an open MKT decision (`dev/rill-dashboard-handoff-v2.md` §10.4, currently deferred).
- **`branded`/`non-branded` and `intent` filters** — need a brand-name definition and confirmation that Ahrefs' API actually exposes an `intent` field; tracked in `dev/questions-for-lead.md` #2.
- **Live BigQuery/Ahrefs/GSC credentials and ingestion** — the GCP project, GSC/GA4 BigQuery export links, and Ahrefs API key are being set up in parallel but are not a dependency of this PRD; models are built against the documented/fixture schema.
- **Sections 1, 2, 3, 5** (Site Audit, SEO Health, Backlink, AI Search Visibility) and the "Yesterday" Canvas — later weeks per the build sequence (`dev/rill-dashboard-handoff-v2.md` §9).

## Further Notes

- (1) How Ahrefs and GSC reconcile for position-based metrics is now resolved — see ADR-0004. (2) The branded/intent filter inputs have an engineering-supplied placeholder (not yet confirmed by Marketing) — see `dev/questions-for-lead.md` #2. `intent` is still fully open (Ahrefs API field availability unconfirmed).
- `dev/research/ahrefs-ga4-metric-availability.md` (background agent, in progress) will list any Ahrefs/GA4 metric that turns out not to be API-accessible; fold its findings into `metrics/keyword.yaml` as `# SKIPPED:` comments once it lands, per the agreed convention — this does not block starting implementation now.
- Domain vocabulary for this feature (Keyword universe, Keyword value, Striking distance, Good direction, Data date, Cannibalization) is defined in `CONTEXT.md`; use those terms rather than synonyms.
