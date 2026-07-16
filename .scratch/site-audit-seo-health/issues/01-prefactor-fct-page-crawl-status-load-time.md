Status: ready-for-agent

# Prefactor — `crawl_status` redefinition + load-time columns on `fct_page`

## What to build

Shared foundation for both Site Audit (Issue 02) and SEO Health (Issues 03/04), done first so those vertical slices build on stable ground — same role Issue 01 played for Keyword.

1. **Redefine `crawl_status`** on `stg_ahrefs_audit`/`fct_page`: `blocked` (robots/noindex-excluded) is checked first and takes priority over the page's HTTP-code bucket (`2xx`/`3xx`/`4xx`/`5xx`), regardless of what HTTP code it returned. A `200`-status noindexed page must bucket as `blocked`, not `2xx`. This changes Week 1's existing `crawl_status` definition (pure `http_code // 100`), not just adds a new field — see `CONTEXT.md` "Crawl status".
2. **Add `loading_time` and `time_to_first_byte`** to `stg_ahrefs_audit`'s `SELECT`, sourced from Ahrefs' page-explorer response (confirmed live and populated across real content pages this session — not guessed).
3. Carry both changes through `fct_page.sql`.

## Acceptance criteria

- [ ] `stg_ahrefs_audit`'s `crawl_status` bucketing checks `blocked` (robots/noindex) first, before falling back to the `http_code // 100` bucket
- [ ] `stg_ahrefs_audit` gains `loading_time`, `time_to_first_byte` columns
- [ ] `fct_page` carries the redefined `crawl_status` and the two new columns through unchanged
- [ ] Existing `fct_page`/`fct_keyword` tests that reference `crawl_status` still pass under the new definition
- [ ] New test: a fixture row with `http_code = 200` and `page_is_noindex = true` (or equivalent `compliant = false`) buckets as `crawl_status = 'blocked'`, not `'2xx'`
- [ ] Queryable locally against fixture data, no live BigQuery/GCS/Ahrefs credentials required

## Blocked by

None - can start immediately
