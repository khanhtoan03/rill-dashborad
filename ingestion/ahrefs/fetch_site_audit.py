"""Pulls Site Audit data from the Ahrefs API and lands it as Parquet in GCS, once
per tracked domain (this project tracks eximagent.ai and eximgpt.com).

Run manually (`python fetch_site_audit.py`) or on a schedule (see README.md).
Requires ahrefs_api_key, ahrefs_project_ids, ahrefs_gcs_path, and
gcs_service_account_json in the environment (see .env.example at the repo root).

Verified against https://docs.ahrefs.com/en/api/reference/site-audit/get-page-explorer
and https://docs.ahrefs.com/en/api/reference/management/get-projects (2026-07-14):
base URL, the page-explorer endpoint path, and the project_id requirement are
confirmed. The response-field mapping below (crawl_status/issue_count in particular)
is NOT fully confirmed -- the docs excerpt available didn't enumerate every response
field. Sanity-check a real response against models/stg_ahrefs_audit.yaml's expected
columns before trusting this in production.
"""
import io
import os
import sys
import time
from datetime import date, datetime, timezone

import pandas as pd
import requests
from google.cloud import storage

AHREFS_API_BASE_URL = "https://api.ahrefs.com/v3"
PAGE_EXPLORER_ENDPOINT = "/site-audit/page-explorer"

RATE_LIMIT_PER_MINUTE = 60  # per Ahrefs API v3 docs
PAGE_SIZE = 1000  # endpoint's own default `limit`


def fetch_site_audit_pages(api_key: str, project_id: str) -> list[dict]:
    """Fetches raw Site Audit page-explorer rows for one project (offset-paginated),
    handling the documented 60 req/min rate limit (HTTP 429 on overage)."""
    headers = {"Authorization": f"Bearer {api_key}"}
    url = f"{AHREFS_API_BASE_URL}{PAGE_EXPLORER_ENDPOINT}"

    rows: list[dict] = []
    offset = 0
    while True:
        params = {"project_id": project_id, "limit": PAGE_SIZE, "offset": offset}
        resp = requests.get(url, headers=headers, params=params, timeout=30)
        if resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", 60))
            time.sleep(retry_after)
            continue
        resp.raise_for_status()
        payload = resp.json()

        # TODO: confirm the actual top-level key wrapping the row list; "pages" is
        # an educated guess based on the endpoint name, not a confirmed field.
        page_rows = payload.get("pages", [])
        rows.extend(page_rows)
        if len(page_rows) < PAGE_SIZE:
            break
        offset += PAGE_SIZE

        time.sleep(60 / RATE_LIMIT_PER_MINUTE)

    return rows


def normalize_row(raw: dict, domain: str) -> dict:
    """Maps a page-explorer row onto the columns stg_ahrefs_audit.yaml expects.
    Confirmed fields (per get-page-explorer docs): http_code, depth, compliant,
    page_is_noindex, incoming_all_links.
    TODO: `issue_count` has no confirmed source field here -- page-explorer's issue
    data looked to be per-category arrays (e.g. hreflang_issues), not one count.
    May need a separate call to /site-audit/issues per page, or a field this
    partial doc excerpt didn't surface. Don't trust the 0 default below.
    """
    http_code = raw.get("http_code")
    return {
        "domain": domain,
        "page_url": raw.get("url"),
        # TODO: bucketing http_code into "2xx"/"4xx"/etc. is a reasonable guess at
        # what stg_ahrefs_audit.yaml's crawl_status should hold, but confirm this
        # matches what the model/dashboard actually wants to display.
        "crawl_status": f"{http_code // 100}xx" if http_code else None,
        "crawl_depth": raw.get("depth"),
        "incoming_internal_links": raw.get("incoming_all_links"),
        "is_indexed": bool(raw.get("compliant")) and not raw.get("page_is_noindex", False),
        "issue_count": raw.get("issue_count", 0),  # TODO: unconfirmed, see docstring
    }


def write_parquet_to_gcs(rows: list[dict], gcs_path: str, domain: str, crawl_date: date) -> str:
    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    buf.seek(0)

    bucket_name, _, prefix = gcs_path.replace("gs://", "").partition("/")
    blob_path = (
        f"{prefix}/site_audit/domain={domain}/"
        f"year={crawl_date:%Y}/month={crawl_date:%m}/day={crawl_date:%d}/data.parquet"
    )

    client = storage.Client()
    bucket = client.bucket(bucket_name)
    bucket.blob(blob_path).upload_from_file(buf, content_type="application/octet-stream")
    return f"gs://{bucket_name}/{blob_path}"


def parse_project_ids(raw: str) -> dict[str, str]:
    """Parses "eximagent.ai:12345,eximgpt.com:67890" into {domain: project_id}."""
    result = {}
    for pair in raw.split(","):
        domain, _, project_id = pair.strip().partition(":")
        if domain and project_id:
            result[domain] = project_id
    return result


def main() -> None:
    api_key = os.environ["ahrefs_api_key"]
    project_ids = parse_project_ids(os.environ["ahrefs_project_ids"])
    gcs_path = os.environ["ahrefs_gcs_path"]
    crawl_date = datetime.now(timezone.utc).date()

    for domain, project_id in project_ids.items():
        raw_rows = fetch_site_audit_pages(api_key, project_id)
        if not raw_rows:
            print(f"No Site Audit rows returned for {domain} (project {project_id}); skipping.", file=sys.stderr)
            continue
        rows = [normalize_row(r, domain) for r in raw_rows]
        written_to = write_parquet_to_gcs(rows, gcs_path, domain, crawl_date)
        print(f"Wrote {len(rows)} rows for {domain} to {written_to}")


if __name__ == "__main__":
    main()
