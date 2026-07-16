Status: ready-for-agent

# Live ingestion for site-issues + load-time confirmation

## What to build

The live-data wiring for Issues 01-04, deferred until the fixture-based builds exist — same split as Keyword's Issue 05. Most of the underlying credentials/IAM work is already done (GCS write access, BigQuery Storage Read API, GSC/GA4 export links — see `.scratch/keyword-section/issues/05-live-credentials-ingestion-setup.md`), so this issue is narrower than that one:

1. **New ingestion script**: `ingestion/ahrefs/fetch_site_issues.py`, mirroring `fetch_site_audit.py`'s shape (Bearer auth, rate-limit backoff, per-project loop over both Ahrefs projects, domain-partitioned Parquet output to GCS) but calling `/site-audit/issues` instead of `/site-audit/page-explorer`. Note this endpoint returns one row per issue category per project (no pagination needed — confirmed live this session, a much smaller payload than page-explorer).
2. **`stg_ahrefs_issues.yaml`'s live branch**: default/prod reads domain-partitioned Parquet from GCS (same `dev:`-override-keeps-fixture pattern as `stg_ahrefs_audit.yaml`), dev keeps the CSV fixture Issue 04 built against.
3. **Confirm `loading_time`/`time_to_first_byte`** (Issue 01) are already flowing correctly through `stg_ahrefs_audit`'s existing live branch — this data was confirmed live during this session's grilling work, but wasn't yet exercised through an actual `rill start --environment prod` run since Issue 01 hadn't been built yet at that point.
4. **End-to-end live validation**: `fct_page` (Site Audit + SEO Health page-grain metrics) and `fct_site_issues` (SEO Health project-grain metrics) both build successfully against 100% real data, zero reconcile errors — same validation bar Keyword's Issue 05 set (exact row counts checked, not just "no error").

## Acceptance criteria

- [ ] `fetch_site_issues.py` runs successfully against both real Ahrefs projects, landing domain-partitioned Parquet in GCS
- [ ] `stg_ahrefs_issues.yaml` gets a live/`dev:` split matching `stg_ahrefs_audit.yaml`'s pattern
- [ ] `stg_ahrefs_audit`'s `loading_time`/`time_to_first_byte` confirmed flowing through a live `rill start --environment prod` run (not just the ad-hoc API check from the grilling session)
- [ ] `fct_site_issues` builds successfully against real data with the correct row count for `(domain, issue_category, crawl_date)` grain, zero reconcile errors
- [ ] `fct_page` (extended in Issue 01) still builds successfully against real data with the redefined `crawl_status` and new load-time columns populated
- [ ] `metrics/site_audit.yaml`, `metrics/seo_health_pages.yaml`, `metrics/seo_health_issues.yaml` all reconcile against real data with zero errors

## Blocked by

- Issues 01, 02, 03, 04 (needs the fixture-based models/metrics views to exist before wiring live branches)
