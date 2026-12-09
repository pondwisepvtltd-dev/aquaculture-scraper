#!/usr/bin/env python3
"""Local/terminal entry point: fetch every source in sources.json and save
the raw response (untouched) under data/raw/.

Usage:
    python cli.py                   # scrape every source
    python cli.py --only my-site    # scrape one source by name
    python cli.py --history         # also pull each source's full archived
                                     # history (every Wayback Machine snapshot
                                     # ever taken of it) -- bulk historical
                                     # raw data, e.g. for training a model
    python cli.py --render          # use a real browser to load each source
                                     # first -- needed for a JavaScript-heavy
                                     # site (an "app" page) where a plain
                                     # fetch only captures an empty loading
                                     # shell. One-time setup first: see README.
"""

import argparse
import json
import pathlib
import sys

from scraper.core import fetch_raw, dump_record, record_filename, slugify
from scraper.wayback import list_snapshots_page, fetch_snapshot_raw

ROOT = pathlib.Path(__file__).parent
SOURCES_FILE = ROOT / "sources.json"
OUTPUT_DIR = ROOT / "data" / "raw"
HISTORY_DIR = OUTPUT_DIR / "history"
HISTORY_PAGE_SIZE = 200


def load_sources() -> list[dict]:
    with open(SOURCES_FILE, encoding="utf-8") as f:
        return json.load(f)


def fetch_history(name: str, url: str) -> None:
    """Save every archived Wayback Machine snapshot of url under
    data/raw/history/<slug>/, one file per snapshot. Resumable: a snapshot
    already saved from a previous run is skipped, so this can be stopped
    and re-run on a huge site without losing progress. Pages through the
    archive's listing (rather than loading it all at once) so this starts
    saving immediately and keeps memory flat regardless of how long the
    site's history is."""
    out_dir = HISTORY_DIR / slugify(name)
    out_dir.mkdir(parents=True, exist_ok=True)

    offset = 0
    seen = 0
    saved = 0
    while True:
        try:
            page = list_snapshots_page(url, offset=offset, limit=HISTORY_PAGE_SIZE)
        except Exception as exc:
            print(f"[FAIL] {name} history list @ offset {offset}: {exc}", file=sys.stderr)
            break

        if not page:
            break

        for snap in page:
            seen += 1
            out_path = out_dir / f"{snap['timestamp']}.json"
            if out_path.exists():
                continue
            try:
                record = fetch_snapshot_raw(snap["timestamp"], snap["original"])
            except Exception as exc:
                print(f"[FAIL] {name} @ {snap['timestamp']}: {exc}", file=sys.stderr)
                continue
            out_path.write_text(dump_record(record), encoding="utf-8")
            saved += 1

        offset += len(page)
        if len(page) < HISTORY_PAGE_SIZE:
            break

    print(f"[OK] {name}: {saved} new snapshot(s) saved ({seen} archived total) to {out_dir.relative_to(ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Only scrape the source with this name")
    parser.add_argument(
        "--history",
        action="store_true",
        help="Also fetch every archived Wayback Machine snapshot of each source",
    )
    parser.add_argument(
        "--render",
        action="store_true",
        help=(
            "Load each source in a real (headless) browser before saving it, "
            "for a JavaScript-heavy site where a plain fetch only captures an "
            "empty loading shell. One-time setup: pip install playwright && "
            "playwright install chromium"
        ),
    )
    args = parser.parse_args()

    sources = load_sources()
    if args.only:
        sources = [s for s in sources if s["name"] == args.only]
        if not sources:
            print(f"No source named '{args.only}' in sources.json", file=sys.stderr)
            return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    exit_code = 0
    for source in sources:
        name, url = source["name"], source["url"]
        try:
            if args.render:
                from scraper.render import fetch_rendered

                record = fetch_rendered(name, url)
            else:
                record = fetch_raw(name, url)
        except Exception as exc:  # network/timeout errors shouldn't stop the rest
            print(f"[FAIL] {name} ({url}): {exc}", file=sys.stderr)
            exit_code = 1
            continue

        out_path = OUTPUT_DIR / record_filename(record)
        out_path.write_text(dump_record(record), encoding="utf-8")
        print(f"[OK] {name} -> {out_path.relative_to(ROOT)} ({record['status_code']})")

        if args.history:
            fetch_history(name, url)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
