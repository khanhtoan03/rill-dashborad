Status: ready-for-agent

# Keyword universe & position tracking

## What to build

An end-to-end vertical slice from Ahrefs' organic-keywords data to a dashboard tile: `stg_ahrefs_keywords.sql` (normalizes keyword, ranking URL, position, crawl date), `fct_keyword.sql` at keyword × ranking URL × date grain with derived fields `position_bucket` (Top 3 / 4-10 / 11-20 / 21-50 / 51-100), `is_striking_distance` (position 11-20), and `position_delta` (day-over-day, forward-filled across Ahrefs crawl gaps per ADR-0001 — Ahrefs doesn't re-crawl daily, so every calendar day still gets a row carrying forward the latest known value). `metrics/keyword.yaml` exposing total keyword count, Top 3/Top 10 counts, improved/declined counts, and striking-distance count. `dashboards/keyword_explore.yaml` surfacing all of the above as tiles, each with value + delta vs. the prior comparison period + trend line (project hard rule #1 — a bare number is never shown alone), filterable by position bucket, country, page URL, and date/comparison window.

## Acceptance criteria

- [ ] `fct_keyword.sql` produces one row per keyword × ranking URL per calendar day, forward-filling the latest known Ahrefs value on days without a new crawl (ADR-0001)
- [ ] `position_bucket`, `is_striking_distance`, `position_delta` compute correctly against fixture data covering all bucket boundaries (3 / 10 / 20 / 50 / 100)
- [ ] `metrics/keyword.yaml` exposes total keyword count, Top 3/Top 10 counts, improved/declined counts, striking-distance count
- [ ] `keyword_explore.yaml` shows every metric with value + delta vs. prior comparison period + trend line; filterable by position bucket, country, page URL, date
- [ ] The ranking page URL for a given keyword is directly queryable/visible from this model's grain (no separate mapping step needed)
- [ ] No manual/human-entered fields anywhere in this pipeline (project hard rule #2)

## Blocked by

None - can start immediately
