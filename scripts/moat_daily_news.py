#!/usr/bin/env python3
"""Moat Daily News — fresh research articles for your channel.

Fetches the Moat Daily front page (SEC EDGAR-based research on ~5,500 US
companies), summarizes each article into whole readable sentences (~450
characters), skips anything already sent within the last 72 hours, and prints
a Telegram-ready report. English summaries by default; German optional.

Author:  Felix Morocutti <https://github.com/FelixM2011>
License: MIT (see LICENSE)

Usage:
    python3 moat_daily_news.py                       # English, 3 articles
    python3 moat_daily_news.py --lang de             # German summaries
    python3 moat_daily_news.py --count 5             # more articles per run
    python3 moat_daily_news.py --dry-run             # preview; nothing marked sent
    python3 moat_daily_news.py --state /tmp/s.json   # custom dedup log
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime

try:
    import requests
except ImportError:
    sys.exit("Missing dependency — install with: pip install requests")

API_URL = "https://www.moatdaily.com/api/frontpage"
DEDUP_HOURS = 72
SUMMARY_CHARS = 450
DEFAULT_COUNT = 3
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

STRINGS = {
    "en": {
        "edition": "Edition of {}",
        "none": "ℹ️ No fresh Moat Daily articles available right now.",
        "disclaimer": "💡 Not investment advice. For information purposes only.",
        "api_error": "Moat Daily API error: {}",
    },
    "de": {
        "edition": "Ausgabe vom {}",
        "none": "ℹ️ Keine aktuellen Moat-Daily-Artikel verfügbar.",
        "disclaimer": "💡 Keine Anlageberatung. Nur Informationszwecke.",
        "api_error": "Moat-Daily-Fehler: {}",
    },
}


def load_state(path):
    """Load the dedup log (article id -> unix timestamp)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def save_state(path, state):
    """Save the dedup log and prune entries older than 72 hours."""
    cutoff = datetime.now().timestamp() - DEDUP_HOURS * 3600
    state = {k: v for k, v in state.items() if isinstance(v, (int, float)) and v > cutoff}
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f)
    except OSError as e:
        print(f"Could not write dedup log: {e}")


def summarize_article(body, max_chars=SUMMARY_CHARS):
    """Condense an article into whole, readable sentences (~450 chars)."""
    if not body:
        return ""
    text = re.sub(r"^#{1,6}\s.*$", "", body, flags=re.M)      # drop headings
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)       # links -> label only
    text = re.sub(r"[*_`]", "", text)                          # bold/italic/code marks
    text = " ".join(text.split())
    text = re.sub(r"^(Yes|No)\.\s+", "", text)                 # Q&A artifact at start
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if not s.startswith("Data as of")]
    summary = ""
    for sentence in sentences:
        if summary and len(summary) + 1 + len(sentence) > max_chars:
            break
        summary += (" " if summary else "") + sentence
    if len(summary) > max_chars:                               # first sentence too long
        summary = summary[:max_chars].rsplit(" ", 1)[0] + "…"
    return summary.strip()


def translate(text, lang):
    """Translate EN->DE via the free MyMemory API; falls back to English."""
    if lang == "en" or not text or len(text.strip()) < 10:
        return text
    try:
        import urllib.parse
        encoded = urllib.parse.quote(text[:500])               # <=500 chars per request
        url = f"https://api.mymemory.translated.net/get?q={encoded}&langpair=en|de"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            translated = resp.json().get("responseData", {}).get("translatedText", "")
            if translated and len(translated) > 10:
                return translated
    except Exception as e:
        print(f"Translation failed ({e}); keeping English text.")
    return text


def fetch_articles(count=DEFAULT_COUNT, state_path=None, dry_run=False):
    """Return (articles, error). Articles were not sent within the last 72h."""
    try:
        resp = requests.get(API_URL, timeout=15)
        if resp.status_code != 200:
            return None, f"HTTP {resp.status_code}"
        data = resp.json()
    except Exception as e:
        return None, str(e)

    state = load_state(state_path)
    now_ts = datetime.now().timestamp()
    articles = []
    # NOTE: the payload uses a 'tiles' array — there are no
    # 'articles'/'stories'/'items' keys and no top-level edition fields.
    for tile in data.get("tiles", []):
        if len(articles) >= count:
            break
        art_id = tile.get("id") or tile.get("canonical_url", "")
        if not art_id or art_id in state:
            continue                                           # sent within 72h -> skip
        articles.append({
            "id": art_id,
            "headline": tile.get("headline", ""),
            "tickers": ", ".join(tile.get("tickers", [])),
            "summary": summarize_article(tile.get("body_markdown", "")),
            "url": tile.get("canonical_url", ""),
            "edition_date": tile.get("edition_date", ""),
        })
        if not dry_run:
            state[art_id] = now_ts                             # mark as sent

    if not dry_run:
        save_state(state_path, state)
    return articles, None


def format_report(articles, lang="en"):
    """Build the Telegram-ready report block."""
    s = STRINGS[lang]
    lines = ["📰 Moat Daily News"]
    dates = [a["edition_date"] for a in articles if a.get("edition_date")]
    if dates:
        try:
            d = datetime.strptime(max(dates), "%Y-%m-%d")
            lines.append(s["edition"].format(d.strftime("%d.%m.%Y")))
        except ValueError:
            pass
    for i, art in enumerate(articles, 1):
        headline = translate(art["headline"], lang) if art["headline"] else ""
        summary = translate(art["summary"], lang) if art["summary"] else ""
        tickers = f" ({art['tickers']})" if art["tickers"] else ""
        lines.append(f"\n**{i}. {headline}**{tickers}")
        if summary:
            lines.append(summary)
    lines.append("\n---")
    lines.append(s["disclaimer"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Moat Daily News report generator")
    parser.add_argument("--lang", choices=["en", "de"], default="en",
                        help="summary language (default: en)")
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT,
                        help=f"articles per run (default: {DEFAULT_COUNT})")
    parser.add_argument("--state", default=os.path.join(SCRIPT_DIR, "moatdaily_sent.json"),
                        help="path of the 72h dedup log")
    parser.add_argument("--dry-run", action="store_true",
                        help="preview only; do not mark articles as sent")
    args = parser.parse_args()

    state_path = args.state or os.path.join(SCRIPT_DIR, "moatdaily_sent.json")
    articles, error = fetch_articles(args.count, state_path, args.dry_run)
    if error:
        print(STRINGS[args.lang]["api_error"].format(error))
        sys.exit(1)
    if not articles:
        print(STRINGS[args.lang]["none"])
        return
    print(format_report(articles, args.lang))


if __name__ == "__main__":
    main()
