"""Pulls Site Audit data from the Ahrefs API and lands it as Parquet in GCS, once
per tracked domain (this project tracks eximagent.ai and eximgpt.com).

Run manually (`python fetch_site_audit.py`) or on a schedule (see README.md).
Requires ahrefs_api_key, ahrefs_project_ids, ahrefs_gcs_path, and
gcs_service_account_json in the environment (see .env.example at the repo root).

Verified against a real page-explorer response for project_id=10086381 (Eximgpt,
2026-07-16), not just docs: the envelope key is confirmed "pages". There is no
per-page issue-count field anywhere in the response (confirmed fields include
canonical, compliant, depth, h1, hreflang_issues, http_code, incoming_all_links,
page_is_noindex, page_rating, title, traffic, url -- no "issue_count" or similar).
Ahrefs' only issue-count data is /site-audit/issues, which returns one row per
issue *category* project-wide (with a `crawled` affected-URL count), not a
per-page breakdown -- getting a real per-page count would need a separate
page-explorer call per issue_id (via the `issue_id` filter param) to build the
correlation, which this script doesn't do. See normalize_row() below.
"""
import io
import json
import os
import sys
import time
from datetime import date, datetime, timezone

import pandas as pd
import requests
from google.cloud import storage
from google.oauth2 import service_account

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
        page_rows = payload.get("pages", [])
        rows.extend(page_rows)
        if len(page_rows) < PAGE_SIZE:
            break
        offset += PAGE_SIZE

        time.sleep(60 / RATE_LIMIT_PER_MINUTE)

    return rows


def normalize_row(raw: dict, domain: str) -> dict:
    """Maps a page-explorer row onto the columns stg_ahrefs_audit.yaml expects.
    Confirmed against a real response (see module docstring): http_code, depth,
    compliant, page_is_noindex, incoming_all_links.
    `issue_count` is left NULL -- confirmed there's no per-page issue-count field
    on this endpoint (see module docstring); fabricating a 0 would silently read
    as "no issues" for every page, which is worse than an honest NULL.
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
        "issue_count": None,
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

    # storage.Client() alone falls back to Application Default Credentials, which
    # isn't set up outside GCP -- this script's own credential is
    # gcs_service_account_json (see .env.example), so it must be passed explicitly.
    credentials_info = json.loads(os.environ["gcs_service_account_json"])
    credentials = service_account.Credentials.from_service_account_info(credentials_info)
    client = storage.Client(project=credentials_info["project_id"], credentials=credentials)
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
