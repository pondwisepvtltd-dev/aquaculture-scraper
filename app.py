"""Single entry point: serves the simple web form and the scrape endpoints.

Non-technical workflow: open the page, paste a link (or a bare domain),
click Scrape, a file downloads with the raw, unprocessed page content.
"""

import json
import pathlib

from flask import Flask, Response, jsonify, request

from scraper.core import dump_record, fetch_raw
from scraper.resolve import UnresolvableSource, resolve_source

app = Flask(__name__)

ROOT = pathlib.Path(__file__).parent
SOURCES_FILE = ROOT / "sources.json"

INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aquaculture Raw Data Scraper</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 640px; margin: 60px auto; padding: 0 20px; color: #1a1a1a; }
  h1 { font-size: 22px; }
  p.hint { color: #555; }
  input { width: 100%; padding: 12px; font-size: 16px; box-sizing: border-box; margin-bottom: 12px; border: 1px solid #ccc; border-radius: 6px; }
  button { padding: 12px 24px; font-size: 16px; cursor: pointer; border: none; border-radius: 6px; background: #1a7f37; color: white; }
  button:disabled { background: #999; cursor: default; }
  #status { margin-top: 18px; white-space: pre-wrap; font-family: ui-monospace, monospace; font-size: 13px; color: #333; }
</style>
</head>
<body>
<h1>Aquaculture Raw Data Scraper</h1>
<p class="hint">Paste a website link (or just the domain, like <code>example.com</code>) below and click Scrape. A file with the raw page data downloads automatically &mdash; nothing to install, nothing technical.</p>
<input id="q" placeholder="https://example.com/some-page" autocomplete="off">
<button id="btn" onclick="run()">Scrape</button>
<div id="status"></div>
<script>
async function run() {
  const q = document.getElementById('q').value.trim();
  const status = document.getElementById('status');
  const btn = document.getElementById('btn');
  if (!q) { status.textContent = 'Please paste a link first.'; return; }
  btn.disabled = true;
  status.textContent = 'Fetching...';
  try {
    const res = await fetch('/api/scrape-one?q=' + encodeURIComponent(q));
    const data = await res.json();
    if (!res.ok) {
      status.textContent = 'Could not fetch that: ' + (data.error || res.status);
      return;
    }
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    const safeName = q.replace(/[^a-z0-9]+/gi, '-').toLowerCase().replace(/^-+|-+$/g, '').slice(0, 50) || 'source';
    a.download = safeName + '.json';
    document.body.appendChild(a);
    a.click();
    a.remove();
    status.textContent = 'Done. Downloaded ' + a.download + ' (status ' + data.status_code + ')';
  } catch (e) {
    status.textContent = 'Error: ' + e.message;
  } finally {
    btn.disabled = false;
  }
}
document.getElementById('q').addEventListener('keydown', function(e) {
  if (e.key === 'Enter') run();
});
</script>
</body>
</html>
"""


@app.get("/")
def index():
    return Response(INDEX_HTML, mimetype="text/html")


@app.get("/api/scrape-one")
def scrape_one():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "Paste a link first."}), 400

    try:
        url = resolve_source(query)
    except UnresolvableSource as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        record = fetch_raw(query, url)
    except Exception as exc:
        return jsonify({"error": f"Could not reach {url}: {exc}"}), 502

    record["resolved_url"] = record.pop("url")
    record["query"] = query
    return jsonify(record)


@app.get("/api/scrape")
def scrape_bulk():
    with open(SOURCES_FILE, encoding="utf-8") as f:
        sources = json.load(f)

    results = []
    for source in sources:
        name, url = source["name"], source["url"]
        try:
            record = fetch_raw(name, url)
            results.append({"source": name, "status_code": record["status_code"]})
        except Exception as exc:
            results.append({"source": name, "error": str(exc)})

    return jsonify({"results": results})
