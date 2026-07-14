"""Pulls Site Audit data from the Ahrefs API and lands it as Parquet in GCS, once
per tracked domain (this project tracks eximagent.ai and eximgpt.com).

Run manually (`python fetch_site_audit.py`) or on a schedule (see README.md).
Requires ahrefs_api_key, ahrefs_target_domains, ahrefs_gcs_path, and
gcs_service_account_json in the environment (see .env.example at the repo root).
"""
import io
import os
import sys
import time
from datetime import date, datetime, timezone

import pandas as pd
import requests
from google.cloud import storage

# TODO: confirm against the live Ahrefs API v3 reference before relying on this —
# https://docs.ahrefs.com/docs/api/reference/introduction (Site Audit section).
# This base URL and path are a placeholder, not verified.
AHREFS_API_BASE_URL = "https://api.ahrefs.com/v3"
SITE_AUDIT_ENDPOINT = "/site-audit/pages"  # TODO: verify path and query params

RATE_LIMIT_PER_MINUTE = 60  # per Ahrefs API v3 docs


def fetch_site_audit_pages(api_key: str, target_domain: str) -> list[dict]:
    """Fetches raw Site Audit page rows for one domain, handling pagination and
    the documented 60 req/min rate limit (HTTP 429 on overage)."""
    headers = {"Authorization": f"Bearer {api_key}"}
    # TODO: confirm actual param names (target/domain, project id, pagination cursor)
    params = {"target": target_domain}

    rows: list[dict] = []
    url = f"{AHREFS_API_BASE_URL}{SITE_AUDIT_ENDPOINT}"
    while url:
        resp = requests.get(url, headers=headers, params=params, timeout=30)
        if resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", 60))
            time.sleep(retry_after)
            continue
        resp.raise_for_status()
        payload = resp.json()

        # TODO: confirm actual response shape (row key, pagination cursor key)
        rows.extend(payload.get("pages", []))
        url = payload.get("next_page_url")
        params = None  # cursor is already encoded in next_page_url

        time.sleep(60 / RATE_LIMIT_PER_MINUTE)

    for row in rows:
        row["domain"] = target_domain
    return rows


def write_parquet_to_gcs(
    rows: list[dict], gcs_path: str, target_domain: str, crawl_date: date
) -> str:
    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    buf.seek(0)

    bucket_name, _, prefix = gcs_path.replace("gs://", "").partition("/")
    blob_path = (
        f"{prefix}/site_audit/domain={target_domain}/"
        f"year={crawl_date:%Y}/month={crawl_date:%m}/day={crawl_date:%d}/data.parquet"
    )

    client = storage.Client()
    bucket = client.bucket(bucket_name)
    bucket.blob(blob_path).upload_from_file(buf, content_type="application/octet-stream")
    return f"gs://{bucket_name}/{blob_path}"


def main() -> None:
    api_key = os.environ["ahrefs_api_key"]
    target_domains = [d.strip() for d in os.environ["ahrefs_target_domains"].split(",") if d.strip()]
    gcs_path = os.environ["ahrefs_gcs_path"]
    crawl_date = datetime.now(timezone.utc).date()

    for target_domain in target_domains:
        rows = fetch_site_audit_pages(api_key, target_domain)
        if not rows:
            print(f"No Site Audit rows returned for {target_domain}; skipping.", file=sys.stderr)
            continue
        written_to = write_parquet_to_gcs(rows, gcs_path, target_domain, crawl_date)
        print(f"Wrote {len(rows)} rows for {target_domain} to {written_to}")


if __name__ == "__main__":
    main()
