---
name: moat-daily-news
description: >
  Fetch fresh Moat Daily research articles (SEC EDGAR-based, ~5,500 US companies),
  summarize each into readable sentences, skip anything sent within the last 72 hours,
  and print a Telegram-ready report. English summaries by default, German optional.
author: Felix Morocutti <https://github.com/FelixM2011>
version: 1.0.0
---

# Moat Daily News

Scheduled stock-market news reports for a Telegram channel (or any other delivery
target), built on the free [Moat Daily](https://www.moatdaily.com) front-page API —
no key, no paywall, read-only.

## What it does

- Fetches `https://www.moatdaily.com/api/frontpage`.
- Picks up to **3 articles per run** that were **not sent within the last 72 hours**.
  The dedup log (`moatdaily_sent.json`, article id → timestamp) prunes entries older
  than 72 h automatically, so it stays tiny.
- Summarizes each article to ~450 characters of whole, readable sentences — never a
  one-line truncation, never the full ~2,000-character text.
- **English summaries by default**; `--lang de` translates headline + summary via the
  free MyMemory API (falls back to English on failure).

## Usage

```bash
pip install requests          # only dependency

python3 scripts/moat_daily_news.py                 # English, 3 articles
python3 scripts/moat_daily_news.py --lang de       # German summaries
python3 scripts/moat_daily_news.py --count 5       # more articles per run
python3 scripts/moat_daily_news.py --dry-run       # preview; nothing marked sent
python3 scripts/moat_daily_news.py --state /tmp/test.json   # isolated test log
```

The script prints the finished report block to stdout — pipe it into your delivery
step (Telegram Bot API `sendMessage`, a cron job, an agent turn, …).

## Data-structure pitfalls

- The payload uses a **`tiles`** array. There are NO `articles`, `stories`, or `items`
  keys and no top-level edition fields — code that looks for those silently returns nothing.
- Each tile carries: `headline`, `tickers[]`, `body_markdown`, `canonical_url`,
  `edition_date`. Article ids live in `id` (fall back to `canonical_url`).
- Tiles are ordered by importance/topic relevance, not recency. The front page updates
  roughly once per day (~80 tiles), so without dedup the same top articles would repeat
  at every slot. Consuming ~3–9 articles/day stays far below the tile count.

## Scheduling example (cron)

```cron
# Three delivery slots per day, e.g. morning / midday / afternoon:
50 10 * * * python3 /path/to/scripts/moat_daily_news.py >> /path/to/channel.log
0  13 * * * python3 /path/to/scripts/moat_daily_news.py --lang de >> /path/to/channel.log
0  15 * * * python3 /path/to/scripts/moat_daily_news.py >> /path/to/channel.log
```

Adjust times, language and delivery target to your setup. The dedup log guarantees no
article is repeated within 72 hours across all slots.

## Testing without consuming the queue

- `--dry-run` previews the report and marks nothing as sent.
- `--state /tmp/test.json` keeps test runs away from your production dedup log.

## Disclaimer

Every report ends with "Not investment advice. For information purposes only." — keep it.

## Author

Felix Morocutti — <https://github.com/FelixM2011> · MIT License (see LICENSE)
