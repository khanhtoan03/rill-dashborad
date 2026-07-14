# Ahrefs ingestion (API-on-cron → Parquet)

Rill has no native Ahrefs connector, so Ahrefs data reaches this project in two hops:

```
Ahrefs API v3  --[this script, on a schedule]-->  GCS (Parquet)  --[gcs connector]-->  Rill model
```

This directory holds the first hop. Rill only ever reads the Parquet files this script
produces — it never calls the Ahrefs API itself.

## Prerequisites (outside this repo)

1. **Ahrefs plan**: API v3 requires an eligible paid plan (Ahrefs' docs call this out
   specifically for Enterprise — confirm your workspace has it before going further:
   https://help.ahrefs.com/en/articles/6559232-about-api-v3-for-enterprise-plan).
2. **API key**: a workspace owner/admin generates one at
   https://app.ahrefs.com/account/api-keys.
3. **GCS bucket**: create one (or reuse an existing GCP project's) for Ahrefs landing data.
4. **Project IDs**: this project's Ahrefs account already has Projects set up per
   domain/subdomain (Eximagent, App.eximgpt, Eximgpt, Blog.eximagent, Hscode.eximagent).
   Site Audit's API is scoped by project, not domain name, so grab the numeric
   `project_id` for the two broad wildcard projects — **Eximagent** (`*.eximagent.ai/*`)
   and **Eximgpt** (`*.eximgpt.com/*`) — from each project's URL in the Ahrefs UI
   (`https://app.ahrefs.com/site-audit/<project_id>`). The narrower per-subdomain
   projects aren't needed; the wildcard projects already cover them.
5. Fill in `.env` at the repo root: `ahrefs_api_key`, `ahrefs_project_ids`,
   `ahrefs_gcs_path`, `gcs_service_account_json` (see `.env.example`).

## What's implemented vs. what's a TODO

The script handles the parts that are the same for any Ahrefs endpoint: config from env,
Bearer auth, rate-limit backoff (Ahrefs' documented limit is 60 req/min, HTTP 429 on
overage), Parquet writing, and date-partitioned GCS upload.

**Confirmed** against Ahrefs' live API reference (2026-07-14): base URL
(`https://api.ahrefs.com/v3`), the endpoint (`/site-audit/page-explorer`), that it's
scoped by `project_id` (not domain), and that pagination is offset/limit-based —
see https://docs.ahrefs.com/en/api/reference/site-audit/get-page-explorer.

**Still a TODO**: the exact response shape wasn't fully confirmed from the docs excerpt
available while building this — specifically the top-level key wrapping the row list,
and where `issue_count` actually comes from (page-explorer's issue data looked to be
per-category arrays like `hreflang_issues`, not one count — may need a separate call to
`/site-audit/issues` per page). See the TODOs directly in `fetch_site_audit.py` and
run it against a real project once credentials exist, before trusting its output.

This first script covers **Site Audit** only (what `models/stg_ahrefs_audit.yaml`
consumes). Organic Keywords (for Issue 02's `fct_keyword`), Backlinks, Rank Tracker, and
Brand Radar endpoints aren't built yet — follow the same shape in a new
`fetch_<endpoint>.py` when those become the current work, rather than speculatively
building them now.

## Output layout

Parquet lands hive-partitioned by domain and crawl date, matching the pattern Rill's
partition-based incremental models expect:

```
{ahrefs_gcs_path}/site_audit/domain={eximagent.ai|eximgpt.com}/year=YYYY/month=MM/day=DD/data.parquet
```

## Scheduling

This script itself has no scheduler — something outside Rill needs to run it periodically
(daily matches Ahrefs' own crawl cadence). Since the project is already on GCP for
BigQuery/GCS, a **Cloud Scheduler job triggering a Cloud Run job** is the most consistent
choice, but any cron runner (GitHub Actions scheduled workflow, a VM crontab, etc.) works
equally well. Not wired up here since it's an infra/deployment choice, not a project-code
one.

## Wiring the Rill side

Once real Parquet files exist in GCS, `models/stg_ahrefs_audit.yaml` needs a `prod:`
(or `{{ if dev }}`) branch pointing at
`gs://{ahrefs_gcs_path}/site_audit/domain=*/year=*/month=*/day=*/*.parquet`
instead of the local CSV fixture, and the model's `SELECT` needs to carry the `domain`
column through (the fixture data doesn't have one yet — single-domain fixtures were
built before the two-domain scope was confirmed) — left as a follow-up once there's real
data to point it at and validate against, rather than guessing at the dev/prod split now.
