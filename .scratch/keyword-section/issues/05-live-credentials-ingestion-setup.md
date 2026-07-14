Status: ready-for-agent

# Live credentials & Ahrefs ingestion setup

## What to build

Wire up the live BigQuery/GCS/Ahrefs credentials the project's models will eventually
read from. This work was explicitly deferred by `PRD.md`'s "Out of Scope" section as
"being set up in parallel" and isn't a dependency of Issues 01-04 — it doesn't belong
to any of them, and wasn't tracked as its own ticket until now (created retroactively
after the work was already mostly done in a live session).

Covers: BigQuery connector credentials for the GSC/GA4 export tables, a GCS connector +
landing-zone bucket for Ahrefs data, and an external Ahrefs API-on-cron ingestion script
(Rill has no native Ahrefs connector, so Ahrefs data has to land in GCS as Parquet first
— see `ingestion/ahrefs/README.md`).

## Already done (commits b955015, d1e2318, 28fded8 on master)

- [x] `connectors/bigquery.yaml` and `connectors/gcs.yaml` reference real credentials via
      `.env` templating instead of dangling as comments-only TODOs
- [x] `.env.example` documents every required variable
- [x] `ingestion/ahrefs/fetch_site_audit.py` scaffolded: Bearer auth, rate-limit backoff,
      `project_id`-scoped Site Audit `page-explorer` calls (base URL, endpoint path, and
      `project_id` requirement verified against the live Ahrefs API v3 reference),
      domain-partitioned Parquet output to GCS
- [x] Two-domain scope (`eximagent.ai` + `eximgpt.com`, confirmed with the project lead)
      threaded through the ingestion script and `.env` schema
- [x] GCP service account (`rill-reader`) created with `BigQuery Data Viewer` +
      `BigQuery Job User`; granted `Storage Object Viewer` on the GCS landing bucket
- [x] `.env` populated with real credentials locally; `wsl rill validate` / `wsl rill
      start` confirm both `bigquery` and `gcs` connectors authenticate successfully
- [x] GSC bulk export set up for both domains without a dataset-name collision — Rill's
      Data Explorer shows both `searchconsole_eximagent` and `searchconsole_eximgpt`
      datasets under the `bigquery` connector

## Acceptance criteria (remaining)

- [ ] GSC bulk export tables confirmed **non-empty** (`searchdata_site_impression` /
      `searchdata_url_impression` inside each dataset) — datasets existing doesn't by
      itself confirm rows have landed; export can take up to 48h after setup
- [ ] GA4 → BigQuery link confirmed live for both domains
- [ ] Ahrefs project "Eximgpt" (`*.eximgpt.com/*`) has a completed crawl (was listed
      under "Without crawls" as of this setup session)
- [ ] `ingestion/ahrefs/fetch_site_audit.py`'s unconfirmed TODOs resolved against a real
      API response (the response envelope's top-level key, and where `issue_count`
      actually comes from — page-explorer's issue data looked to be per-category arrays,
      not one count) and the script run successfully at least once against both Ahrefs
      projects
- [ ] `models/stg_gsc_pages.yaml`, `stg_gsc_queries.yaml`, `stg_ga4_landing.yaml`,
      `stg_backend_signups.yaml` each get a `prod:` (or equivalent) branch reading from
      the live BigQuery tables instead of the local CSV fixture
- [ ] `models/stg_ahrefs_audit.yaml` gets a `prod:` branch reading domain-partitioned
      Parquet from GCS, and its `SELECT`/`QUALIFY` dedup updated to include `domain` in
      the partition key (page_url alone can collide across the two tracked domains)
- [ ] `fct_page` (and later `fct_keyword`) validated against real data end-to-end, not
      just the local fixtures

## Blocked by

None for the credential/scaffolding parts (done). The remaining live-data verification
items are blocked on external latency (GSC export ~48h, Ahrefs crawl completion) rather
than on any decision or further scaffolding.

## Comments

Domain scope (`eximagent.ai` + `eximgpt.com`) and the Ahrefs/GSC reconciliation approach
(GSC canonical for position-based metrics, Ahrefs supplements) were confirmed with the
project lead during this session — see `dev/questions-for-lead.md` for the original
open questions. The `branded`/`non-branded` brand-term question was routed to Marketing
per the lead's direction and is still open, but doesn't block this ticket.
