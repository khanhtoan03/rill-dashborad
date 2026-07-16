Status: ready-for-agent

# Organic Signal — Site Audit & SEO Health Sections (Week 2)

## Problem Statement

The marketing team currently checks Ahrefs' Site Audit crawl reports and GA4 manually to answer "is the site technically healthy, and is anything broken hurting our rankings?" — the same recurring, manual pattern this dashboard already eliminated for Keyword performance. Site Audit (Section 1) and SEO Health (Section 2) are the second slice in the build sequence (`dev/rill-dashboard-handoff-v2.md` §9, "Week 2 — Sections 1 + 2"), building directly on the `fct_page` foundation Week 1 (Issue 01) already laid down.

## Solution

Extend `fct_page` (already carrying most of what Section 1 needs since Week 1) with a Site Audit metrics view + Explore. Build SEO Health as two metrics views + Explores presented together as one dashboard area: one on `fct_page` for its page-grain metrics, one on a new `fct_site_issues` fact table (ADR-0005) for the project-grain metrics `fct_page` structurally can't carry. Follows the same "every tile shows change over time" and "100% auto-synced, zero manual MKT input" hard rules established for Keyword. Metrics with no available synced source, or blocked on an external dependency outside this project's control, are excluded from this slice and tracked in `dev/questions-for-lead.md` rather than guessed at.

## User Stories

1. As a marketer, I want to see how many of the domain's pages are crawlable, so that I can track overall technical health.
2. As a marketer, I want pages grouped by status (2xx / 3xx / 4xx-5xx / blocked), so that I can see how many pages are broken or excluded from ranking.
3. As a marketer, I want a count of broken pages (4xx/5xx), so that I know how many pages need fixing.
4. As a marketer, I want average page load time, so that I can see whether technical speed issues might be hurting rankings.
5. As a marketer, I want GSC clicks/impressions/CTR/avg position at the page level (not just keyword level), broken down by country, so that I can see search performance per page.
6. As a marketer, I want a Health score (0-100) trend, so that I can see whether overall site technical health is improving or declining.
7. As a marketer, I want Errors/Warnings/Notices counts with deltas, so that I know where to focus fixes.
8. As a marketer, I want issues broken down by category (crawlability, hreflang, canonical, markup/schema, internal-links, content), so that I can see what kind of problems are most common.
9. As a marketer, I want to see which issues are new vs recurring, so that I know what's freshly broken vs a persistent problem.
10. As a marketer, I want pages grouped by crawl depth (1 / 2 / 3 / 4+), so that I can see how deep important content is buried in the site structure.
11. As a marketer, I want to see incoming internal links per page, so that I can spot under-linked pages.
12. As a marketer, I want a count of orphan pages (live, indexable pages with zero incoming internal links), so that I can find pages invisible to both users and crawlers.
13. As a marketer, I want every metric to show its value, its delta vs the prior comparison period, and a trend line, so that a bare number is never presented without context (project hard rule #1).
14. As a marketer, I want to filter by page section (subfolder), country, device, and page status, so that I can drill into a specific part of the site or a specific problem type.
15. As a marketer, I want every number pulled automatically on a schedule with zero manual entry, so that the dashboard never depends on someone remembering to check Ahrefs manually (project hard rule #2).
16. As a developer, I want Site Audit's metrics to read from `fct_page` rather than duplicating logic, so that there's a single seam to test and reason about (same principle as Issue 01's `fct_page` prefactor).
17. As a developer, I want the new site-issues fact table to forward-fill across Ahrefs' periodic (non-daily) re-crawl gaps, so that day-over-day deltas never break due to missing rows (same pattern as ADR-0001).
18. As a developer, I want the site-issues fact table to be domain-scoped from day one, so that I don't repeat the single-domain-fixture gap Issue 05 found and fixed on `stg_ahrefs_audit`/`stg_ga4_landing`/`stg_backend_signups`.

## Implementation Decisions

- **New/modified modules**: `models/stg_ahrefs_audit.yaml` (extend — add `loading_time`/`time_to_first_byte` from Ahrefs' page-explorer response, confirmed live and populated; `domain` already added in Issue 05), `models/stg_ahrefs_issues.yaml` (new — normalizes the Ahrefs `/site-audit/issues` pull), `models/fct_site_issues.yaml` (new — grain `(domain, issue_category, crawl_date)`, ADR-0005), `metrics/site_audit.yaml` (new, Section 1, `model: fct_page`), `metrics/seo_health_pages.yaml` (new, Section 2's page-grain half, `model: fct_page`), `metrics/seo_health_issues.yaml` (new, Section 2's project-grain half, `model: fct_site_issues`) — each with an inline `explore:` block per the pattern Issue 05 established for `metrics/keyword.yaml`, not a separate `dashboards/*.yaml` file.
- **Fact-table split** (ADR-0005): Section 2 is backed by two metrics views, not one — `fct_page` can't carry project-grain issue data, and denormalizing it onto every page row was rejected. See the ADR for the full reasoning.
- **`page_section`**: a page's site subfolder, named to avoid colliding with "Section" as this dashboard's own term for its five tabs (see `CONTEXT.md`).
- **`crawl_status` redefinition**: `blocked` (robots/noindex-excluded) is checked first and takes priority over the page's HTTP-code bucket (`2xx`/`3xx`/`4xx`/`5xx`) — a blocked page returning `200` is still going nowhere in search, which is the more actionable fact (see `CONTEXT.md`). This changes Week 1's existing `crawl_status` definition, not just adds a new field.
- **Crawlable pages / Non-crawlable pages / Crawlable ratio**: relabeled from the spec's "Indexed pages"/"Non-indexed pages"/"Index ratio", sourced from Ahrefs' `is_indexed` rather than GSC — confirmed with the project lead (`dev/questions-for-lead.md` #5). GSC's bulk export carries no indexation field at all (confirmed against Google's own docs, not guessed), so the original GSC tagging in the spec was never buildable as written; "Crawlable" measures whether a page looks indexable to Ahrefs' crawler, not confirmed Google index status (see `CONTEXT.md`).
- **Avg load time**: sourced from Ahrefs' `loading_time` field (confirmed live and populated across real content pages), not GA4 — resolved without needing GA4 or any lead decision (`dev/questions-for-lead.md` #6).
- **Position tracking dropped**: redundant with GSC's `Avg position` (already page-grain on `fct_page`) and `fct_keyword`'s existing per-keyword position tracking (Section 4) — the latter is strictly richer than Ahrefs Rank Tracker's manually-curated-list version, and Rank Tracker's setup cost was already deliberately avoided for Keyword (Issue 02).
- **Orphan pages scoped**: `WHERE incoming_internal_links = 0 AND crawl_status = '2xx' AND is_indexed` — excludes redirects and non-indexable pages that legitimately have zero incoming links, so the metric flags real structural problems rather than normal noise.
- **New vs recurring issues**: trust Ahrefs' own `added`/`removed`/`new`/`change` fields from `/site-audit/issues` as-is; no independent first-seen tracking built on top.
- **Forward-fill** (ADR-0001's pattern, applied again): `fct_site_issues` forward-fills `health_score` and issue counts across Ahrefs' periodic re-crawl gaps, same reasoning as `fct_keyword`'s `position`/`est_traffic`.
- **Domain scoping**: `fct_site_issues` keys on `(domain, issue_category, crawl_date)` — non-negotiable, not a real decision to weigh, just carrying forward Issue 05's fix rather than repeating the mistake in a new table.
- **GA4 Web Vitals** (`LCP p75`/`INP p75`/`CLS p75`): `SKIPPED` — confirmed with the project lead 2026-07-16 (`dev/questions-for-lead.md` #6). Confirmed live that neither `eximagent.ai` nor `eximgpt.com`'s GA4 has any Web Vitals tracking configured (not a latency issue, and Ahrefs' CrUX fields are `null` too — no available substitute). Dropped rather than holding Site Audit's build on Web Vitals tracking being added to the live sites; revisit if/when that tracking exists.

## Testing Decisions

- **Seam**: the SQL transform layer (`models/fct_site_issues.yaml`, plus `fct_page`'s new/changed fields), tested with local fixture rows standing in for `stg_ahrefs_audit`/`stg_ahrefs_issues` output — no live BigQuery/GCS/Ahrefs API dependency required, same pattern as Keyword.
- **What a good test asserts**: the shape and values of `fct_page`'s Site-Audit-relevant derived fields (`crawl_status` bucketing including `blocked` priority, orphan-page scoping) and `fct_site_issues`' output (grain uniqueness, forward-fill behavior across a crawl gap, domain never blending across `eximagent.ai`/`eximgpt.com`) — not the internal SQL structure used to get there.
- **Modules under test**: `crawl_status`'s `blocked`-takes-priority precedence (a `200`-status noindexed page must bucket as `blocked`, not `2xx`), `Orphan pages`' `2xx` + `is_indexed` scoping (a `3xx`/non-indexed page with zero incoming links must NOT count), `fct_site_issues`' forward-fill across a gap (mirroring `fct_keyword`'s existing forward-fill tests), `fct_site_issues`' domain-scoped grain uniqueness (two domains sharing an issue category on the same date must produce two rows, never one blended row).
- **Prior art**: `fct_page.yaml`'s and `fct_keyword.yaml`'s existing `tests:` blocks (Issues 01-04) set the pattern this section follows — per-field boundary tests plus a `has_rows` sanity check.

## Out of Scope

- **`LCP p75` / `INP p75` / `CLS p75`** — `SKIPPED`, confirmed with the project lead 2026-07-16 (`dev/questions-for-lead.md` #6). Neither domain's GA4 property has Web Vitals tracking configured (no `web_vitals`/`LCP`/`CLS`/`INP` events exist), and Ahrefs' CrUX-sourced fields (`psi_crux_lcp_category` etc.) come back `null` for this site's real traffic volume — no available substitute. Revisit if/when Web Vitals tracking is added to the live sites.
- **Position tracking (Ahrefs Rank Tracker)** — dropped as redundant with GSC's `Avg position` and `fct_keyword`'s existing per-keyword tracking; not worth reintroducing Rank Tracker's manual-list setup for a duplicate view.
- **GSC-based "Indexed pages"/"Non-indexed pages"/"Index ratio" as originally specified** — GSC's bulk export has no indexation field at all (confirmed against Google's own docs); replaced with Ahrefs-based `Crawlable pages`/`Non-crawlable pages`/`Crawlable ratio` (`dev/questions-for-lead.md` #5).
- **Sections 3, 5** (Backlink, AI Search Visibility) and the "Yesterday" Canvas — later weeks per the build sequence (`dev/rill-dashboard-handoff-v2.md` §9).
- **`branded`/`non-branded` and `intent` filters** — Keyword-section-only concepts, not applicable here.

## Further Notes

- Domain vocabulary for this feature (`page_section`, `crawl_status`, `Crawlable pages`/`Non-crawlable pages`/`Crawlable ratio`) is defined in `CONTEXT.md`; use those terms rather than synonyms.
- See ADR-0005 (`docs/adr/0005-site-issues-in-a-separate-project-grain-fact-table.md`) for the fact-table-split rationale.
- See `dev/questions-for-lead.md` #4-6 for the three decisions surfaced while grilling this section — all three resolved: #4 (fact-table grain), #5 (Crawlable pages relabel), #6 (Web Vitals dropped/`SKIPPED`).
