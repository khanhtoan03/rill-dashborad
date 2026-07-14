Status: ready-for-agent

# Prefactor — `fct_page` foundation + `stg_gsc_queries` staging

## What to build

Build the shared staging models and the `fct_page` fact table that later issues in this feature (and later weeks) depend on: `stg_gsc_pages.sql`, `stg_ga4_landing.sql`, `stg_backend_signups.sql`, `stg_ahrefs_audit.sql` (each normalizing one raw source), and `fct_page.sql` joining them at url × date grain — the SQL for this is already fully specified in `dev/rill-dashboard-handoff-v2.md` §5, adapt rather than redesign. Also build `stg_gsc_queries.sql`, a new query-grain staging model over the same GSC BigQuery export (query, page_url, country, clicks, impressions, position, date) — this is shared foundation for Issues 03 and 04, not used by this issue itself.

This issue delivers no dashboard-visible feature on its own — it's shared foundation, done first so the vertical slices in Issues 02-04 build on stable ground.

## Acceptance criteria

- [ ] `stg_gsc_pages`, `stg_ga4_landing`, `stg_backend_signups`, `stg_ahrefs_audit` staging models exist and produce the columns `fct_page.sql` needs
- [ ] `fct_page.sql` builds successfully at url × date grain, matching the SQL already specified in `dev/rill-dashboard-handoff-v2.md` §5
- [ ] `stg_gsc_queries.sql` exists at query × page_url × date grain, exposing clicks, impressions, position, country
- [ ] Both models are queryable locally against fixture data, with no live BigQuery/Ahrefs credentials required

## Blocked by

None - can start immediately
