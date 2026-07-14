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
4. Fill in `.env` at the repo root: `ahrefs_api_key`, `ahrefs_target_domains`,
   `ahrefs_gcs_path`, `gcs_service_account_json` (see `.env.example`).

This project tracks two domains — `eximagent.ai` and `eximgpt.com` (confirmed
2026-07-14, see `dev/questions-for-lead.md`) — so the script pulls Site Audit data for
each one separately and tags every row with its `domain`.

## What's implemented vs. what's a TODO

The script handles the parts that are the same for any Ahrefs endpoint: config from env,
Bearer auth, rate-limit backoff (Ahrefs' documented limit is 60 req/min, HTTP 429 on
overage), Parquet writing, and date-partitioned GCS upload.

**The exact request** (base URL, endpoint path, query params) is left as a `TODO` in
`fetch_site_audit.py` — Ahrefs' technical API reference sits behind a JS-rendered explorer
that wasn't fully extractable while scaffolding this, so the placeholder should not be
trusted as correct. Confirm against the live reference before running this for real:
https://docs.ahrefs.com/docs/api/reference/introduction (Site Audit section).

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
