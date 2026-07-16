# Organic Signal — MKT Growth Dashboard

A daily-use marketing analytics dashboard built on [Rill](https://docs.rilldata.com), answering "is organic growth moving?" from auto-synced GA4, Google Search Console, Ahrefs, and product-backend data. No metric requires manual/recurring human input — every number is pulled on a schedule.

## Stack

- **Rill Developer** (DuckDB + SQL models + metrics views + Explore dashboards)
- Data sources: GA4, Google Search Console (BigQuery bulk export), Ahrefs API, product backend

## Running locally

```
rill start
```

This opens the Rill Developer UI at `http://localhost:9009`.

## Project structure

```
models/        SQL/YAML models (staging + fact tables)
metrics/       Metrics view definitions (dimensions + measures)
dashboards/    Explore dashboard definitions
connectors/    Data source connector configs (BigQuery, GCS)
data/fixtures/ Local CSV fixtures models read from during development
ingestion/     External ingestion scripts (e.g. Ahrefs API → GCS Parquet)
```

## Status

Organic Signal is built in sections, shipped one at a time. Currently:

| Section | Status |
|---|---|
| Keyword | ✅ Built (see `dev/project-overview.md` for details) |
| Site Audit | Not started |
| SEO Health | Not started |
| Backlink | Not started |
| AI Search Visibility | Not started |

Live GSC/GA4/Ahrefs credentials are wired up; some models still read from local fixtures pending final live-data validation.
