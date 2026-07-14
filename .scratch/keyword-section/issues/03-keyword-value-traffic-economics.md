Status: ready-for-agent

# Keyword value & traffic economics

## What to build

Extend `fct_keyword.sql` (from Issue 02) with Ahrefs' own `est_traffic` and `traffic_value` fields, and a new `keyword_value` field: the keyword's own GSC click count (from `stg_gsc_queries`, keyword grain — not the page's total clicks) multiplied by its ranking page's conversion rate (`signups / sessions`, joined in from `fct_page` via `page_url`). This is a real-data value estimate distinct from Ahrefs' own `traffic_value`, which is Ahrefs' independent estimate unconnected to actual signups/MRR (see `CONTEXT.md`, "Keyword value"). Extend `metrics/keyword.yaml` and `keyword_explore.yaml` with tiles for Estimated organic traffic, Traffic value ($), and Keyword value, each with value + delta + trend line.

## Acceptance criteria

- [x] `fct_keyword.sql` exposes `est_traffic` and `traffic_value` directly from Ahrefs data — `est_traffic` exposed (real `sum_traffic` field); `traffic_value` has no per-keyword field at all in the real API, see Comments
- [x] `keyword_value` = GSC clicks (keyword grain) × `fct_page` conversion rate (signups/sessions, page grain), joined via `page_url` — verified against fixture data, and distinct in value from Ahrefs' own `traffic_value` for the same keyword
- [x] `metrics/keyword.yaml` and `keyword_explore.yaml` surface all three with value + delta + trend line — `traffic_value` surfaced as a `# SKIPPED:` comment instead, per the criteria's own escape hatch
- [x] If `dev/research/ahrefs-ga4-metric-availability.md` (background research, may have landed by the time this issue is picked up) shows `est_traffic`/`traffic_value` are gated behind an Ahrefs plan tier the team doesn't have, mark them with a `# SKIPPED:` comment in `metrics/keyword.yaml` pointing at that file instead of building against unavailable data — research file didn't exist yet, so written now as part of this issue (see Comments)

## Blocked by

- Issue 01 (needs `fct_page` for conversion rate)
- Issue 02 (extends the `fct_keyword` / metrics / dashboard built there)

## Comments

Implemented with one deviation from the literal acceptance criteria, driven by direct
verification against Ahrefs' real API schema (CLAUDE.md "verify real schema before building
fixtures"): `est_traffic` maps to the Organic Keywords endpoint's real `sum_traffic` field
(confirmed available), but `traffic_value` has **no per-keyword field at all** in that
endpoint's full response schema (checked directly against
`docs.ahrefs.com/en/api/reference/site-explorer`, not just the handoff doc's placeholder
name) — only a domain-level `org_cost` total exists elsewhere, wrong grain to join into
`fct_keyword` without inventing an allocation method Ahrefs doesn't itself expose. This is a
stronger case than "gated behind a plan tier" (the acceptance criteria's anticipated
scenario) but the same "don't guess" principle applies, so `traffic_value` is `# SKIPPED:`
in `metrics/keyword.yaml` pointing at the new
`dev/research/ahrefs-ga4-metric-availability.md`, which the PRD had earmarked for exactly
this kind of finding.

`est_traffic` is forward-filled the same way as `position` (ADR-0001, it's Ahrefs
crawl-based, not daily-observed) and exposed as a metrics-view measure using
`SUM(est_traffic) / COUNT(DISTINCT date)` rather than a plain `SUM`, so a wider selected
window doesn't inflate the figure by the number of forward-filled days it spans (same
inflation risk `keyword_count` already solves with `COUNT(DISTINCT keyword)`).

`keyword_value` required working around two latent issues in `fct_page` (Issue 01) that
hadn't surfaced yet because nothing previously joined `fct_page` at page grain:
`fct_page.page_url` is a full URL on GSC-sourced rows but a bare path on GA4/backend-only
rows, and GA4's device-grain rows fan out backend's device-less signups when FULL JOINed.
`page_conversion` (in `fct_keyword.sql`) strips the scheme+host from `fct_keyword.page_url`
to match `fct_page`'s bare-path rows, and collapses to `(date, page_url)` (MAX for signups,
SUM for sessions) before computing the ratio, so the device fan-out doesn't inflate it.

A third, more significant gap surfaced during `/code-review`: `page_conversion` joins on
bare `page_url` alone, no `domain` — which is exactly the pattern ADR-0003 says is wrong
("a per-page dedup keyed on `page_url` alone is wrong once two sites are in play, since
paths like `/pricing` can collide across them"). Checked whether joining on
`(domain, page_url)` instead would fix it: it would not — verified every `fct_page` row
with non-null signups/sessions has `domain = NULL` (domain is only ever populated from the
GSC CTE, and GSC rows never share a page_url with GA4/backend rows, per the first gap
above). So `eximgpt.com`'s "/pricing" keywords currently get a conversion rate blended with
`eximagent.ai`'s "/pricing" traffic — a real, currently-irreducible gap, not fixed here, since
it needs `stg_ga4_landing`/`stg_backend_signups` to carry real domain data first (an
existing `fct_page.yaml` TODO, out of scope for this issue). Documented explicitly, with the
concrete keyword examples, in both `fct_keyword.yaml`'s header and a forward-pointer added
to `fct_page.yaml`'s own TODO, rather than left as an implicit "same gap as before."

None of `fct_page`'s underlying causes were touched — all are pre-existing tradeoffs from
the original handoff-doc SQL / two-domain decision, confined here to a local, commented
workaround rather than a `fct_page` redesign.

Verified: all 19 `fct_keyword` model tests (11 pre-existing + 8 new: forward-fill and
recrawl-update for `est_traffic`, `keyword_value`'s formula against a known fixture row, and
a null-when-no-GSC-clicks case) pass against a standalone DuckDB replay of the real fixture
pipeline, `wsl rill validate` reconciles all resources with zero errors, and
`wsl rill query --local` against a running `rill start` instance confirms both
`est_traffic_total` and `keyword_value_total` compute correctly through the real metrics
view (spot-checked per-`position_bucket` breakdowns, not just the model layer).
