Status: ready-for-agent

# SEO Health — site-issues fact table + project-grain metrics

## What to build

The project-grain half of Section 2 (SEO Health), backed by a new fact table rather than `fct_page` — see ADR-0005 for why. `models/stg_ahrefs_issues.yaml` (new staging, normalizes Ahrefs' `/site-audit/issues` pull: `issue_id`, `category`, `importance`, `crawled` affected-URL count, `added`/`removed`/`new`/`change` deltas — field-map against the live API response per CLAUDE.md's "verify real schema" rule, not the docs summary alone). `models/fct_site_issues.yaml` at `(domain, issue_category, crawl_date)` grain, forward-filling `health_score` and issue counts across Ahrefs' periodic (non-daily) re-crawl gaps — same pattern as `fct_keyword`'s forward-fill, ADR-0001. `metrics/seo_health_issues.yaml` (inline `explore:` block, `model: fct_site_issues`) exposing `Health score` trend, `Errors`/`Warnings`/`Notices` counts with deltas, `Issues by category`, and `New vs recurring issues` — trusting Ahrefs' own `new`/`change` fields as-is, no independent first-seen tracking built on top (`dev/questions-for-lead.md` #4).

Domain-scoping is non-negotiable on this table from day one: `(domain, issue_category, crawl_date)` must never blend `eximagent.ai` and `eximgpt.com` data on a shared issue category — this is a repeat of the exact gap Issue 05 found and fixed on `stg_ahrefs_audit`/`stg_ga4_landing`/`stg_backend_signups`, not a fresh design question.

## Acceptance criteria

- [ ] `stg_ahrefs_issues.yaml` normalizes Ahrefs' `/site-audit/issues` pull, field-mapped against a real live API response (not just docs)
- [ ] `fct_site_issues.yaml` at `(domain, issue_category, crawl_date)` grain
- [ ] `health_score` and issue counts forward-fill across a crawl gap (test: a date between two crawls carries the last known value)
- [ ] Two domains sharing an issue category on the same `crawl_date` produce two distinct rows, never one blended row (explicit test)
- [ ] `metrics/seo_health_issues.yaml` exposes `Health score` trend, `Errors`/`Warnings`/`Notices` with deltas, `Issues by category`, `New vs recurring issues`
- [ ] `New vs recurring issues` reads directly off Ahrefs' `new`/`change` fields, no independently-computed first-seen logic
- [ ] Every measure shows value + delta + trend line
- [ ] Queryable locally against fixture data, no live Ahrefs API dependency required

## Blocked by

None - can start immediately (independent of `fct_page`/Issue 01 entirely — new data source, new table)
