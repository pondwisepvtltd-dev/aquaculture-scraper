#!/usr/bin/env python3
"""Local/terminal entry point: fetch every source in sources.json and save
the raw response (untouched) under data/raw/.

Usage:
    python cli.py                 # scrape every source
    python cli.py --only my-site  # scrape one source by name
"""

import argparse
import json
import pathlib
import sys

from scraper.core import fetch_raw, dump_record, record_filename

ROOT = pathlib.Path(__file__).parent
SOURCES_FILE = ROOT / "sources.json"
OUTPUT_DIR = ROOT / "data" / "raw"


def load_sources() -> list[dict]:
    with open(SOURCES_FILE, encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Only scrape the source with this name")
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
            record = fetch_raw(name, url)
        except Exception as exc:  # network/timeout errors shouldn't stop the rest
            print(f"[FAIL] {name} ({url}): {exc}", file=sys.stderr)
            exit_code = 1
            continue

        out_path = OUTPUT_DIR / record_filename(record)
        out_path.write_text(dump_record(record), encoding="utf-8")
        print(f"[OK] {name} -> {out_path.relative_to(ROOT)} ({record['status_code']})")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
