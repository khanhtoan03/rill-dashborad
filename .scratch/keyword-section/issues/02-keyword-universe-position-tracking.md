Status: ready-for-agent

# Keyword universe & position tracking

## What to build

An end-to-end vertical slice from Ahrefs' organic-keywords data to a dashboard tile: `stg_ahrefs_keywords.sql` (normalizes keyword, ranking URL, position, crawl date), `fct_keyword.sql` at keyword × ranking URL × date grain with derived fields `position_bucket` (Top 3 / 4-10 / 11-20 / 21-50 / 51-100), `is_striking_distance` (position 11-20), and `position_delta` (day-over-day, forward-filled across Ahrefs crawl gaps per ADR-0001 — Ahrefs doesn't re-crawl daily, so every calendar day still gets a row carrying forward the latest known value). `metrics/keyword.yaml` exposing total keyword count, Top 3/Top 10 counts, improved/declined counts, and striking-distance count. `dashboards/keyword_explore.yaml` surfacing all of the above as tiles, each with value + delta vs. the prior comparison period + trend line (project hard rule #1 — a bare number is never shown alone), filterable by position bucket, country, page URL, and date/comparison window.

## Acceptance criteria

- [x] `fct_keyword.sql` produces one row per keyword × ranking URL per calendar day, forward-filling the latest known Ahrefs value on days without a new crawl (ADR-0001)
- [x] `position_bucket`, `is_striking_distance`, `position_delta` compute correctly against fixture data covering all bucket boundaries (3 / 10 / 20 / 50 / 100)
- [x] `metrics/keyword.yaml` exposes total keyword count, Top 3/Top 10 counts, improved/declined counts, striking-distance count
- [x] `keyword_explore.yaml` shows every metric with value + delta vs. prior comparison period + trend line; filterable by position bucket, country, page URL, date
- [x] The ranking page URL for a given keyword is directly queryable/visible from this model's grain (no separate mapping step needed)
- [x] No manual/human-entered fields anywhere in this pipeline (project hard rule #2)

## Blocked by

None - can start immediately

## Comments

Implemented: `models/stg_ahrefs_keywords.yaml` (new staging model, field-mapped against
the live Ahrefs Organic Keywords API v3 reference per CLAUDE.md's "verify real schema"
rule — `best_position_url`/`best_position`/`keyword_country` confirmed, no dollar-valued
traffic field confirmed so `est_traffic`/`traffic_value` are deferred to Issue 03 rather
than guessed), `models/fct_keyword.yaml` (grain: keyword × page_url × country × date —
`country` added beyond the issue's literal "keyword × ranking URL × date" wording, same
precedent as `fct_page` carrying `country` beyond its stated "url × date" grain, since
both Ahrefs and GSC are country-scoped), `metrics/keyword.yaml`,
`dashboards/keyword_explore.yaml`, and `data/fixtures/raw_ahrefs_keywords.csv` (covers
every position-bucket boundary, a forward-fill gap across two Ahrefs crawl dates, and
one keyword where GSC and Ahrefs disagree, to exercise ADR-0004's GSC-canonical rule).

14 model-level tests on `fct_keyword` cover bucket boundaries, forward-fill behavior,
and the GSC/Ahrefs reconciliation; `wsl rill validate` confirms all resources reconcile
with zero errors. Reviewed via `/code-review` (Standards + Spec axes, no hard
violations); a few judgement-call findings were fixed inline (an explicit `ON` clause
switched to `USING` to match `fct_page`'s join style, a test's hardcoded GSC arithmetic
replaced with a join against `stg_gsc_queries` to avoid duplicating the position
formula, and `improved_count`/`declined_count` descriptions reworded from "over the
comparison window" to "day-over-day... in the selected window" for accuracy). One
known, undecided tradeoff left as a code comment rather than fixed: `position_delta` is
computed over the already GSC/Ahrefs-blended `position`, so the day a keyword's source
switches can show a delta driven by source disagreement rather than a real rank
change — neither ADR-0001 nor ADR-0004 specifies a reconciliation rule for this.
