"""Wayback Machine (web.archive.org) integration.

Lets a single source be pulled as bulk historical data -- every archived
snapshot going back as far as the archive has one -- for free and with no
API key, instead of just whatever the live page looks like today.
"""

import datetime

import requests

from scraper.core import USER_AGENT

CDX_API = "https://web.archive.org/cdx/search/cdx"


def list_snapshots_page(url: str, offset: int = 0, limit: int = 20, timeout: int = 15) -> list[dict]:
    """One page of url's archived snapshots, oldest first.

    Uses the CDX API's own offset/limit paging so the request stays small
    and fast no matter how long a site's history is -- fetching a site's
    *entire* snapshot list in one go is what causes a function to time out
    on a long-lived, often-archived site.

    collapse=digest drops consecutive captures with identical content, so
    a page that didn't change between crawls is only listed once.
    """
    params = {
        "url": url,
        "output": "json",
        "fl": "timestamp,original,statuscode,mimetype",
        "collapse": "digest",
        "filter": "statuscode:200",
        "offset": offset,
        "limit": limit,
    }
    response = requests.get(CDX_API, params=params, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    response.raise_for_status()
    rows = response.json()
    if not rows:
        return []
    header, *data = rows
    return [dict(zip(header, row)) for row in data]


def fetch_snapshot_raw(timestamp: str, original: str, timeout: int = 15) -> dict:
    """Fetch one archived snapshot's body exactly as captured.

    The 'id_' suffix asks Wayback for the unmodified capture rather than
    its rewritten-links replay HTML.
    """
    archive_url = f"https://web.archive.org/web/{timestamp}id_/{original}"
    response = requests.get(archive_url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    return {
        "source_url": original,
        "snapshot_timestamp": timestamp,
        "archive_url": archive_url,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status_code": response.status_code,
        "headers": dict(response.headers),
        "encoding": response.encoding,
        "raw_body": response.text,
    }
