Status: ready-for-agent

# Site Audit (Section 1) Explore

## What to build

An end-to-end vertical slice from `fct_page` to a dashboard tile: `metrics/site_audit.yaml` (inline `explore:` block, per Issue 05's established pattern — no separate `dashboards/*.yaml` file) exposing `page_section` (site subfolder, see `CONTEXT.md`), `Crawlable pages`/`Non-crawlable pages`/`Crawlable ratio` (Ahrefs `is_indexed`-based, relabeled from the spec's "Indexed pages" per `dev/questions-for-lead.md` #5 — never label these "Indexed", that claims real Google index status the data doesn't support), `Pages by status` (crawl_status: `2xx`/`3xx`/`4xx`/`5xx`/`blocked`) and `Broken pages` (4xx/5xx count), `Avg load time` (Ahrefs `loading_time`, `dev/questions-for-lead.md` #6), and page-grain GSC `Clicks`/`Impressions`/`CTR`/`Avg position`. Every measure with value + delta vs. the prior comparison period + trend line (project hard rule #1), filterable by `page_section`, `device`, `country`, `crawl_status`, and date.

`LCP p75`/`INP p75`/`CLS p75` are explicitly `SKIPPED` (confirmed with the project lead, `dev/questions-for-lead.md` #6 — GA4 has no Web Vitals tracking configured on either domain, and Ahrefs' CrUX fields are null for this site's traffic volume) — do not build placeholder tiles for them.

## Acceptance criteria

- [ ] `metrics/site_audit.yaml` exposes `Crawlable pages`, `Non-crawlable pages`, `Crawlable ratio` (Ahrefs `is_indexed`-based)
- [ ] Exposes `Pages by status` (`2xx`/`3xx`/`4xx`/`5xx`/`blocked`) and `Broken pages` count
- [ ] Exposes `Avg load time` (Ahrefs `loading_time`)
- [ ] Exposes GSC `Clicks`/`Impressions`/`CTR`/`Avg position` at page grain
- [ ] Filterable by `page_section`, `device`, `country`, `crawl_status`, `date`
- [ ] Every measure shows value + delta vs. prior comparison period + trend line (hard rule #1)
- [ ] `LCP p75`/`INP p75`/`CLS p75` are absent, not stubbed with null placeholders
- [ ] Single inline `explore:` block on `metrics/site_audit.yaml`, not a separate dashboard file
- [ ] No manual/human-entered fields anywhere in this pipeline (project hard rule #2)

## Blocked by

- Issue 01 (needs redefined `crawl_status` and `loading_time`)
