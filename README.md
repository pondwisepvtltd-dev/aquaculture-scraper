# Aquaculture Raw Data Scraper

A one-page tool: paste a link, get a file with the raw, unparsed page data.
No installs, no terminal, no code — built for a non-technical teammate.

**Live tool:** https://aquaculture-scraper.vercel.app/

## How your teammate uses it

1. Open the link above.
2. Paste a website link (or a bare domain like `example.com`).
3. Click **Scrape** for today's raw page, or **Get full history** for
   every archived version of it ever captured by the Wayback Machine
   (bulk historical raw data — e.g. for training a model).
4. A file downloads automatically with the full raw response(s) (status
   code, headers, and the untouched page body) — no parsing, no cleanup,
   exactly as the source sent it. **Get full history** can take a while
   and may need to be left running for a large/old site, since it keeps
   fetching in the background until every archived snapshot is included
   in the one downloaded file.

## Project layout

- `app.py` — the whole app: serves the page and the endpoints
  (`/api/scrape-one?q=...` for one-off links, `/api/scrape-history?q=...`
  for a source's full archived history, `/api/scrape` for the bulk list
  in `sources.json`, used by the daily cron in `vercel.json`).
- `scraper/core.py` — the actual fetch/raw-save logic.
- `scraper/wayback.py` — lists and fetches every Wayback Machine snapshot
  of a URL, for bulk *historical* raw data (free, no API key).
- `scraper/resolve.py` — turns a pasted link or bare domain into a URL.
  Deliberately does **not** guess a website from a plain name (e.g. "FAO")
  by scraping a search engine — that runs into bot-detection walls and
  risks guessing the wrong site. If your teammate only has a name, they
  (or you) look up the actual link once and paste that instead.
- `scraper/render.py` — loads a source in a real (headless) browser
  instead of a plain fetch, for a JavaScript-heavy site ("app" page)
  where a plain fetch only captures an empty loading shell. Local only
  (`cli.py --render`); too heavy for the free Vercel deployment, so the
  live web tool doesn't offer it.
- `cli.py` + `sources.json` — optional local/terminal bulk scraper for a
  fixed list of sources (`python cli.py`; add `--history` to also pull
  each source's full archived history to `data/raw/history/<source>/`,
  one file per snapshot, resumable — safe to stop and re-run on a huge
  site since already-downloaded snapshots are skipped; add `--render` to
  load each source with a real browser first — see "JavaScript-heavy
  sites" below).

## Running it locally

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                  # http://localhost:5000
```

## Redeploying after a code change

```bash
npm i -g vercel   # one-time, Vercel CLI only
vercel login
vercel link       # link to the existing "aquaculture-scraper" project
vercel deploy --prod
```

## JavaScript-heavy sites ("app" pages)

Some sites (e.g. a site built as an Angular/React "app") send back an
almost-empty page and load the real content afterward with JavaScript.
The live web tool and a plain `cli.py` run only ever see that empty
shell — not a bug, just what a plain fetch can see.

For those, run the CLI locally with `--render` (one-time setup, then it
just works):

```bash
pip install playwright
playwright install chromium
python cli.py --only my-site --render
```

This opens the source in a real, headless Chromium, waits for it to
load, and saves the actual rendered content instead of the empty shell.
It's slower and needs that one-time browser download, so it's off by
default and only available locally — not on the live Vercel link.

## Notes

- Only scrape sources you have the right to scrape (no bypassing logins,
  paywalls or CAPTCHAs).
- `--render` loads the page as a real visitor would (so it sees what
  JavaScript adds) but still never logs in, solves a CAPTCHA, or gets
  past a paywall on your behalf.
