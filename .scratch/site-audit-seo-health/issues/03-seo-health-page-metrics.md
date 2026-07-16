Status: ready-for-agent

# SEO Health — page-grain metrics

## What to build

The page-grain half of Section 2 (SEO Health) — the half that fits on `fct_page`'s existing grain, per ADR-0005's split. `metrics/seo_health_pages.yaml` (inline `explore:` block, `model: fct_page`) exposing `Pages by crawl depth` (bucketed `1`/`2`/`3`/`4+`), `Incoming internal links` (avg + distribution), and `Orphan pages` — scoped to `crawl_status = '2xx' AND is_indexed AND incoming_internal_links = 0`, deliberately excluding redirects and non-indexable pages that legitimately have zero incoming links (a `3xx`/blocked page with no incoming links is normal, not a problem — see the grilling notes preserved in `dev/questions-for-lead.md`'s history if the reasoning needs re-deriving). Every measure with value + delta + trend line, filterable by `page_section`, `crawl_depth_bucket`, and date.

## Acceptance criteria

- [ ] `metrics/seo_health_pages.yaml` exposes `Pages by crawl depth`, bucketed `1`/`2`/`3`/`4+`
- [ ] Exposes `Incoming internal links` (avg + distribution)
- [ ] Exposes `Orphan pages`, scoped to `crawl_status = '2xx' AND is_indexed AND incoming_internal_links = 0`
- [ ] Filterable by `page_section`, `crawl_depth_bucket`, `date`
- [ ] Every measure shows value + delta + trend line
- [ ] Test: a `3xx` or non-indexed page with `incoming_internal_links = 0` does NOT count as orphan
- [ ] Test: a `2xx`, indexed page with `incoming_internal_links = 0` DOES count as orphan
- [ ] No manual/human-entered fields anywhere in this pipeline

## Blocked by

- Issue 01 (needs redefined `crawl_status` for orphan-page scoping)
