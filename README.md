# Aquaculture Raw Data Scraper

Fetches pages listed in `sources.json` and saves the response exactly as the
source sent it — no parsing, no cleanup, no reshaping. Runs locally, in a
terminal, or on Vercel (free tier). Zero paid services.

## 1. Add sources

Edit `sources.json`:

```json
[
  { "name": "my-source", "url": "https://example.com/some-aquaculture-page" }
]
```

## 2. Run locally / in a terminal

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python cli.py                  # scrapes every source in sources.json
python cli.py --only my-source # scrapes just one
```

Raw output lands in `data/raw/<source>__<timestamp>.json`, one file per
fetch, containing the full HTTP response (status, headers, body) untouched.

## 3. Deploy to Vercel (free Hobby plan)

```bash
npm i -g vercel      # one-time, needs Node (vercel CLI only, not used to run the scraper)
vercel login
vercel link
vercel deploy --prod
```

This exposes `GET /api/scrape`, which scrapes every source in
`sources.json` on each call, and runs automatically once a day via the cron
job in `vercel.json` (edit the schedule there if you need a different
interval — Vercel's free plan allows cron jobs on Hobby projects).

### Persisting results on Vercel

Serverless functions have no disk, so for the data to survive between runs:

1. In the Vercel dashboard: Project → Storage → create a **Blob** store
   (free tier: 1GB storage). This gives you a `BLOB_READ_WRITE_TOKEN`.
2. Add that token as an environment variable on the project (Vercel
   dashboard → Settings → Environment Variables), then redeploy.

Without the token, `/api/scrape` still runs and returns a preview of each
raw response in the JSON reply, it just won't be saved anywhere.

## Notes

- Only scrape sources you have the right to scrape (no bypassing logins,
  paywalls or CAPTCHAs).
- If a source renders its content with JavaScript (a single-page app), a
  plain HTTP fetch won't see the real content — flag that source and the
  scraper will need a headless-browser addition for it specifically.
