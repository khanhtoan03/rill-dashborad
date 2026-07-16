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
      datasets under the `bigquery` connector; both confirmed "Active" in Search Console
      Settings (Singapore/asia-southeast1 location)
- [x] GSC fixture/staging models corrected against the real
      `searchdata_url_impression` export schema (verified via
      support.google.com/webmasters/answer/12917991, not guessed) — two real logic bugs
      fixed, not just column renames: `position` is actually `sum_position`, a per-day
      SUM across impressions and zero-based (rank 1 = 0), not a per-row average; and
      `site_url` comes back as `sc-domain:eximagent.ai`, not a bare domain. See commit
      cdc2d8f. `domain` now flows through `stg_gsc_raw` -> `stg_gsc_pages` /
      `stg_gsc_queries` -> `fct_page`.

## Acceptance criteria (remaining)

- [x] GSC bulk export tables confirmed **non-empty** — re-checked 2026-07-16 via `rill
      query --local --connector bigquery` against `INFORMATION_SCHEMA.TABLES` and a
      direct row count: `searchdata_url_impression` has 1417 rows (eximagent.ai) + 3 rows
      (eximgpt.com), both dated 2026-07-13. Real column types cross-checked against
      `INFORMATION_SCHEMA.COLUMNS` too -- `data_date` is native `DATE`, matching
      `stg_gsc_raw.yaml`'s assumptions with no further gaps found.
- [x] `stg_ga4_landing.yaml`, `stg_backend_signups.yaml`, and `stg_ahrefs_audit.yaml` now
      all carry `domain` (fixture CSVs + models updated); `fct_page`'s FULL JOINs and the
      audit join now key on `(date, domain, page_url)` / `(domain, page_url)`, and
      `fct_keyword`'s `page_conversion` join is domain-scoped too. Verified via
      `rill validate --reset` (dev, fixtures) with zero errors -- all existing tests,
      including the ones re-derived to match the new join, still pass.
- [x] GA4 → BigQuery link: checked 2026-07-16, initially **not live** for either domain --
      the `rill-dashboard` BigQuery project had no `analytics_*` dataset at all (confirmed
      via `region-asia-southeast1.INFORMATION_SCHEMA.SCHEMATA`, which only listed
      `searchconsole_eximagent` / `searchconsole_eximgpt`). This was a GA4 Admin UI step
      outside the repo, not a credentials or code gap. **Since resolved in the same
      session**: both properties' GA4 org structure was non-obvious (property names don't
      match domain names, and there are trashed/duplicate "BrickAI"/"EXIMGPT" accounts in
      the same org to avoid) -- eximagent.ai = property "EximAgent" (452144849, account
      Brick Holdings/322630270), eximgpt.com = property "EXIMGPT" (513682168, account
      BrickAI/375599096); both now recorded in `.env.example`. BigQuery links created for
      both (daily export, no streaming/user-data, region asia-southeast1) -- expect
      `analytics_452144849` / `analytics_513682168` datasets to appear once the first
      export completes (Google's own latency, same ~1-2 day pattern as GSC's ~2-3 days).
      Re-check non-empty before wiring `stg_ga4_landing.yaml`'s live branch, same
      "verify against real schema" discipline as everything else in this project (CLAUDE.md)
      -- don't assume the fixture-derived columns are correct without checking the real
      export schema first.
- [x] Ahrefs crawl completion checked 2026-07-16 via a live call to
      `GET /v3/site-audit/projects` (Project Health Scores endpoint, confirmed against
      https://docs.ahrefs.com/en/api/reference/site-audit/get-projects): **both projects
      now show `status: "Completed"`** -- Eximagent (project_id 10086531, health_score 99,
      finished 2026-07-13T11:35:21Z) and Eximgpt (project_id 10086381, health_score 100,
      finished 2026-07-14T07:52:39Z).
- [x] `ingestion/ahrefs/fetch_site_audit.py`'s TODOs resolved against a real live
      page-explorer response (not just docs) for project_id=10086381: the envelope key is
      confirmed `pages`. There is genuinely no per-page issue-count field anywhere in the
      response -- Ahrefs' only issue data is `/site-audit/issues`, which returns one row
      per issue *category* project-wide (a `crawled` affected-URL count), not a per-page
      breakdown. Fixed the script to set `issue_count` to `NULL` instead of a fabricated
      `0` (which silently read as "no issues" for every page). Also found and fixed an
      unrelated real bug while doing this: the script declared `gcs_service_account_json`
      as required but never actually passed it to `storage.Client()`, which fell back to
      Application Default Credentials (absent outside GCP) -- now builds credentials from
      that env var explicitly.
      **Script run succeeded against both real projects** (initially blocked on GCS write
      IAM -- `rill-reader` only had `Storage Object Viewer`, not `Storage Object Creator`;
      granted by the project lead 2026-07-16, then re-run): wrote 100 rows for
      `eximagent.ai` and 17 rows for `eximgpt.com` to
      `gs://exim-rill-dashboard-ahrefs-data/ahrefs/site_audit/domain=<domain>/year=2026/month=07/day=16/data.parquet`.
- [~] Partial -- GSC side done, GA4/backend still not live (see below). Original wording:
      `models/stg_gsc_pages.yaml`, `stg_gsc_queries.yaml`, `stg_ga4_landing.yaml`,
      `stg_backend_signups.yaml` each get a `prod:` (or equivalent) branch reading from
      the live BigQuery tables instead of the local CSV fixture.
- [x] `models/stg_gsc_raw.yaml` (which `stg_gsc_pages.yaml`/`stg_gsc_queries.yaml`
      derive from with no fixture reference of their own -- the ticket's original wording
      here predates that centralization) now defaults to reading real BigQuery
      (`searchconsole_eximagent`/`searchconsole_eximgpt`, UNION ALL), with a `dev:`
      override keeping the local CSV fixture for local iteration and the existing test
      suite. **Validated end-to-end**: `rill start --environment prod --reset` pulled
      exactly 1420 rows into `stg_gsc_raw`, matching the live BigQuery count exactly.
      Along the way, found and fixed a second real IAM gap: `rill-reader` lacks the
      BigQuery Storage Read API permission models need by default to bulk-load query
      results (`bigquery: query results cannot be read with the BigQuery Storage Read
      API`) -- fixed via the connector's own documented `allow_standard_api: true`
      fallback rather than requesting a broader IAM role, since this project's GSC volume
      is small enough that the slower standard API is a non-issue.
      `stg_ga4_landing.yaml`/`stg_backend_signups.yaml` still read the CSV fixture
      unconditionally (no `dev:` override needed) -- their live connector (GA4 BigQuery
      export link; Postgres vs. BigQuery for the backend) is still undecided/not live, per
      their own existing TODOs, so there's nothing live to point them at yet.
- [x] `models/stg_ahrefs_audit.yaml` now has a default/prod branch reading
      domain-partitioned Parquet from GCS (`domain=*/year=*/month=*/day=*/*.parquet`, latest
      crawl per `(domain, page_url)` picked via `filename=true` + `ORDER BY filename DESC`,
      since the script's rows carry no crawl-date field of their own -- only the GCS path
      does), with a `dev:` override keeping the CSV fixture. **Validated end-to-end** once
      the GCS IAM gap closed: `rill start --environment prod --reset` built 117 rows (100
      `eximagent.ai` + 17 `eximgpt.com`), the domain-scoped `QUALIFY` dedup working
      correctly on real cross-domain data.
- [x] `fct_page`/`fct_keyword` **fully validated against 100% real data** (GSC, GA4
      export excepted -- still fixture, see above): `fct_page` built 621 rows (616
      `eximagent.ai` + 5 `eximgpt.com`) with real `crawl_status`/`issue_count` flowing
      through from `stg_ahrefs_audit` -- spot-checked rows show `issue_count = NULL` as
      designed (not a fabricated `0`). `fct_keyword` built 945 rows on top. Both
      reconciled with zero errors under `rill start --environment prod --reset`.
- [x] Consolidated the duplicate "Keyword" Explore: `metrics/keyword.yaml` now has an
      inline `explore:` block (display_name, time_ranges, defaults -- ported over from the
      deleted file), and `dashboards/keyword_explore.yaml` is deleted. Note for future
      reference: the inline `explore:` block's schema does NOT accept top-level
      `dimensions: '*'` / `measures: '*'` selectors the way a standalone Explore YAML does
      (a real parse error caught this: `field dimensions not found in type struct {...}`)
      -- an inline explore always exposes every dimension/measure from its owning metrics
      view; only `defaults.dimensions`/`defaults.measures` narrow the default selection.
      Verified via `rill validate --reset` and a live `rill start`: exactly one `keyword`
      Explore resource now exists, reconciling cleanly with no errors.

## Blocked by

All three GCP IAM/setup gaps found this session (2026-07-16) are now resolved:
- ~~GCS write access~~ -- `rill-reader@rill-dashboard.iam.gserviceaccount.com` initially
  had `Storage Object Viewer` only on `exim-rill-dashboard-ahrefs-data`; the project lead
  granted `Storage Object Creator` the same day. `fetch_site_audit.py` re-run successfully
  against both projects, and `stg_ahrefs_audit`/`fct_page`/`fct_keyword` all validated
  end-to-end against the resulting real Parquet (see acceptance criteria above).
- ~~BigQuery Storage Read API~~ -- fixed via `allow_standard_api: true` on the `bigquery`
  connector, no IAM change needed.
- ~~GA4 → BigQuery export link~~ -- both properties linked 2026-07-16 (see acceptance
  criteria above and `.env.example` for the property IDs); waiting on Google's own export
  latency (~1-2 days) before `analytics_452144849`/`analytics_513682168` have rows to
  re-check and wire `stg_ga4_landing.yaml`'s live branch against -- the one remaining
  non-blocking follow-up, not tracked as a "Blocked by" item since it needs no further
  human action, just time.

## Comments

Domain scope (`eximagent.ai` + `eximgpt.com`) and the Ahrefs/GSC reconciliation approach
(GSC canonical for position-based metrics, Ahrefs supplements) were confirmed with the
project lead during this session — see `dev/questions-for-lead.md` for the original
open questions. The `branded`/`non-branded` brand-term question was routed to Marketing
per the lead's direction and is still open, but doesn't block this ticket.

**2026-07-16 session**: worked the remaining acceptance criteria with live credentials
already in place. Summary: GSC pipeline is now fully live end-to-end (confirmed with real
row counts, not just "no error"); the domain-scoping and duplicate-Explore gaps are fully
closed. See the acceptance-criteria checkboxes above for the detailed trail -- each one
records what was verified, what was fixed, and exactly where the remaining blockers sat.

**Same-day follow-up**: the project lead granted `rill-reader` GCS write access and linked
both GA4 properties to BigQuery. `fetch_site_audit.py` re-run successfully against both
real Ahrefs projects, landing real Parquet; `stg_ahrefs_audit`, `fct_page`, and
`fct_keyword` all validated end-to-end against 100% real data (GSC + Ahrefs) with zero
reconcile errors -- see the updated checkboxes above for exact row counts. The only open
item left is non-blocking: waiting for the GA4 BigQuery export's first run to populate
`analytics_452144849`/`analytics_513682168` (Google's own latency), then wiring
`stg_ga4_landing.yaml`'s live branch the same way `stg_gsc_raw.yaml` was done. Once that
lands, this ticket is fully closed.
