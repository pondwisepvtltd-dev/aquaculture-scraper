"""Fetches each source and keeps the response exactly as the source sent it.

No parsing, filtering or reshaping happens here on purpose: the job is to
capture raw data, not a refined view of it.
"""

import datetime
import json
import re
import requests

USER_AGENT = "aquaculture-raw-scraper/1.0 (+contact: set via CONTACT_EMAIL env var)"


def fetch_raw(name: str, url: str, timeout: int = 30) -> dict:
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    return {
        "source": name,
        "url": url,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status_code": response.status_code,
        "headers": dict(response.headers),
        "encoding": response.encoding,
        "raw_body": response.text,
    }


def slugify(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-").lower() or "source"


def record_filename(record: dict) -> str:
    ts = record["fetched_at"].replace(":", "-")
    return f"{slugify(record['source'])}__{ts}.json"


def dump_record(record: dict) -> str:
    return json.dumps(record, ensure_ascii=False, indent=2)
