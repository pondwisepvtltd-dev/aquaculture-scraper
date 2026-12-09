"""Vercel serverless entry point (Python runtime).

Triggered manually (GET /api/scrape) or on a schedule via vercel.json cron.
Fetches every source in sources.json and stores the raw response, untouched,
in Vercel Blob (if BLOB_READ_WRITE_TOKEN is set) so results persist between
runs. Without that token it just returns the raw records in the response,
which is enough for testing a deployment before a Blob store is attached.
"""

import json
import os
import pathlib
from http.server import BaseHTTPRequestHandler

import requests

from scraper.core import fetch_raw, dump_record, record_filename

ROOT = pathlib.Path(__file__).parent.parent
SOURCES_FILE = ROOT / "sources.json"
BLOB_API = "https://blob.vercel-storage.com"


def load_sources() -> list[dict]:
    with open(SOURCES_FILE, encoding="utf-8") as f:
        return json.load(f)


def upload_to_blob(filename: str, body: str, token: str) -> dict:
    resp = requests.put(
        f"{BLOB_API}/{filename}",
        data=body.encode("utf-8"),
        headers={
            "authorization": f"Bearer {token}",
            "x-api-version": "7",
            "content-type": "application/json",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def run() -> dict:
    token = os.environ.get("BLOB_READ_WRITE_TOKEN")
    results = []
    for source in load_sources():
        name, url = source["name"], source["url"]
        try:
            record = fetch_raw(name, url)
        except Exception as exc:
            results.append({"source": name, "url": url, "error": str(exc)})
            continue

        filename = f"raw/{record_filename(record)}"
        body = dump_record(record)

        entry = {"source": name, "status_code": record["status_code"]}
        if token:
            try:
                blob = upload_to_blob(filename, body, token)
                entry["blob_url"] = blob.get("url")
            except Exception as exc:
                entry["blob_error"] = str(exc)
        else:
            entry["note"] = "BLOB_READ_WRITE_TOKEN not set; data not persisted"
            entry["raw_body_preview"] = record["raw_body"][:500]
        results.append(entry)

    return {"ran_at": results and results[0].get("fetched_at"), "results": results}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps(run(), ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)
