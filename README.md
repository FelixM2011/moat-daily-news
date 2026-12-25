# Moat Daily News

Fresh stock-market research articles for your Telegram channel — summarized, deduplicated,
and ready to send. Built on the free [Moat Daily](https://www.moatdaily.com) front-page API
(SEC EDGAR-based research on ~5,500 US companies; no key, no paywall).

## Features

- **3 articles per run**, each summarized into ~450 characters of whole readable sentences
- **72-hour deduplication**: anything already sent is skipped automatically (state log prunes itself)
- **English summaries by default**; optional German via `--lang de` (free MyMemory API, graceful fallback)
- Telegram-ready Markdown output with tickers and a "not investment advice" disclaimer
- Zero configuration — one Python file, one dependency (`requests`)

## Quick start

```bash
pip install requests
python3 scripts/moat_daily_news.py            # English report, 3 articles
python3 scripts/moat_daily_news.py --dry-run  # preview without touching the dedup log
```

See `SKILL.md` for all options (`--lang`, `--count`, `--state`, `--dry-run`), data-structure
pitfalls, and a cron scheduling example.

## Author

**Felix Morocutti** — [github.com/FelixM2011](https://github.com/FelixM2011)

## License

MIT — see [LICENSE](LICENSE).
