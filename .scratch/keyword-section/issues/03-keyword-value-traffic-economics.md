Status: ready-for-agent

# Keyword value & traffic economics

## What to build

Extend `fct_keyword.sql` (from Issue 02) with Ahrefs' own `est_traffic` and `traffic_value` fields, and a new `keyword_value` field: the keyword's own GSC click count (from `stg_gsc_queries`, keyword grain — not the page's total clicks) multiplied by its ranking page's conversion rate (`signups / sessions`, joined in from `fct_page` via `page_url`). This is a real-data value estimate distinct from Ahrefs' own `traffic_value`, which is Ahrefs' independent estimate unconnected to actual signups/MRR (see `CONTEXT.md`, "Keyword value"). Extend `metrics/keyword.yaml` and `keyword_explore.yaml` with tiles for Estimated organic traffic, Traffic value ($), and Keyword value, each with value + delta + trend line.

## Acceptance criteria

- [ ] `fct_keyword.sql` exposes `est_traffic` and `traffic_value` directly from Ahrefs data
- [ ] `keyword_value` = GSC clicks (keyword grain) × `fct_page` conversion rate (signups/sessions, page grain), joined via `page_url` — verified against fixture data, and distinct in value from Ahrefs' own `traffic_value` for the same keyword
- [ ] `metrics/keyword.yaml` and `keyword_explore.yaml` surface all three with value + delta + trend line
- [ ] If `dev/research/ahrefs-ga4-metric-availability.md` (background research, may have landed by the time this issue is picked up) shows `est_traffic`/`traffic_value` are gated behind an Ahrefs plan tier the team doesn't have, mark them with a `# SKIPPED:` comment in `metrics/keyword.yaml` pointing at that file instead of building against unavailable data

## Blocked by

- Issue 01 (needs `fct_page` for conversion rate)
- Issue 02 (extends the `fct_keyword` / metrics / dashboard built there)
