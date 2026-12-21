#!/usr/bin/env python3
"""Daily India Picks: lightweight, transparent trend-to-product discovery.

This agent uses Google's public India trending-search RSS as a discovery signal.
It does NOT claim to verify live prices, stock, ratings, or discounts. Product
links are search links so readers can compare current offers themselves.
"""
from __future__ import annotations

import html
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"
OUTPUT = DOCS_DIR / "top5.txt"
HTML_OUTPUT = DOCS_DIR / "index.html"
RSS_URL = "https://trends.google.com/trending/rss?geo=IN"
FLIPKART_SEARCH = "https://www.flipkart.com/search?q={query}"
TELEGRAM_CHANNEL_URL = "https://t.me/dailyindiafinds"

# Product-intent terms help exclude celebrity/news-only trends.
PRODUCT_TERMS = {
    "phone": ("smartphone", "mobile phone"),
    "laptop": ("laptop", "notebook computer"),
    "earbuds": ("wireless earbuds", "bluetooth earbuds"),
    "headphones": ("headphones", "wireless headphones"),
    "smartwatch": ("smartwatch", "fitness watch"),
    "tablet": ("tablet", "android tablet"),
    "tv": ("smart tv", "4k television"),
    "camera": ("digital camera", "mirrorless camera"),
    "speaker": ("bluetooth speaker", "wireless speaker"),
    "power bank": ("power bank", "fast charging power bank"),
    "charger": ("fast charger", "usb c charger"),
    "air fryer": ("air fryer", "kitchen air fryer"),
    "mixer": ("mixer grinder", "kitchen mixer grinder"),
    "shoe": ("running shoes", "sports shoes"),
    "shoes": ("running shoes", "sports shoes"),
    "watch": ("wrist watch", "smartwatch"),
    "ac": ("inverter split air conditioner", "air conditioner"),
    "refrigerator": ("double door refrigerator", "refrigerator"),
    "washing machine": ("front load washing machine", "washing machine"),
    "gaming": ("gaming accessories", "gaming headset"),
    "printer": ("wifi printer", "home printer"),
    "monitor": ("computer monitor", "gaming monitor"),
    "chair": ("ergonomic office chair", "study chair"),
    "backpack": ("laptop backpack", "travel backpack"),
    "cycle": ("bicycle", "mountain bicycle"),
}

FALLBACK = [
    ("Budget smartphones", "smartphone under 15000"),
    ("Wireless earbuds", "wireless earbuds"),
    ("Smartwatches", "smartwatch"),
    ("Home appliances", "energy efficient home appliances"),
    ("Laptop accessories", "laptop accessories"),
]


def fetch_trends() -> list[str]:
    request = urllib.request.Request(
        RSS_URL,
        headers={"User-Agent": "DailyPicksBot/1.0 (+https://github.com/ebyjane/daily-picks)"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = response.read()
    root = ET.fromstring(payload)
    titles = []
    for item in root.findall(".//item"):
        title = item.findtext("title", default="").strip()
        if title:
            titles.append(html.unescape(title))
    return titles


def product_query(trend: str) -> tuple[str, str] | None:
    normalized = re.sub(r"[^a-z0-9 ]", " ", trend.lower())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    for keyword, queries in PRODUCT_TERMS.items():
        if keyword in normalized:
            return (trend, queries[0])
    # Broad product intent can still be searched, but don't turn arbitrary news into picks.
    if any(word in normalized for word in ("launch", "sale", "deal", "review", "price")):
        return (trend, trend)
    return None


def build_picks() -> list[tuple[str, str, str]]:
    try:
        trends = fetch_trends()
    except Exception as exc:
        print(f"WARNING: Trends feed unavailable; using transparent fallback categories: {exc}", file=sys.stderr)
        trends = []

    picks: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for trend in trends:
        mapped = product_query(trend)
        if not mapped:
            continue
        title, query = mapped
        key = query.lower()
        if key in seen:
            continue
        seen.add(key)
        picks.append((title, query, "Google Trends India"))
        if len(picks) == 5:
            break

    if len(picks) < 5:
        for title, query in FALLBACK:
            key = query.lower()
            if key in seen:
                continue
            seen.add(key)
            picks.append((title, query, "Evergreen category fallback"))
            if len(picks) == 5:
                break
    return picks


def amazon_search_url(query: str) -> str:
    params = {"k": query}
    tag = os.environ.get("AMAZON_TAG", "").strip()
    if tag:
        params["tag"] = tag
    return "https://www.amazon.in/s?" + urllib.parse.urlencode(params)


def render(picks: list[tuple[str, str, str]]) -> str:
    date = datetime.now(timezone.utc).astimezone().strftime("%d %b %Y")
    affiliate_disclosure = (
        "Amazon links may earn commission from qualifying purchases."
        if os.environ.get("AMAZON_TAG", "").strip()
        else ""
    )
    lines = [
        f"DAILY INDIA PICKS — {date}",
        "",
        "Five product searches selected from India trend signals and evergreen categories.",
        "Prices, ratings, stock and discounts are NOT verified by this edition.",
        "Compare seller, warranty, delivery and recent reviews before buying.",
        "",
    ]
    for index, (title, query, source) in enumerate(picks, 1):
        lines.extend([
            f"{index}. {title}",
            f"   Amazon India: {amazon_search_url(query)}",
            f"   Flipkart: {FLIPKART_SEARCH.format(query=urllib.parse.quote_plus(query))}",
            f"   Discovery: {source}",
            "",
        ])
    lines.extend([
        f"More picks: {TELEGRAM_CHANNEL_URL}",
        "",
        "Disclosure: These are search suggestions, not verified deals or endorsements.",
    ])
    if affiliate_disclosure:
        lines.extend(["", affiliate_disclosure])
    return "\n".join(lines) + "\n"


def render_html(picks: list[tuple[str, str, str]]) -> str:
    date = datetime.now(timezone.utc).astimezone().strftime("%d %b %Y")
    cards = []
    for index, (title, query, source) in enumerate(picks, 1):
        safe_title = html.escape(title)
        safe_source = html.escape(source)
        amazon_url = html.escape(amazon_search_url(query), quote=True)
        flipkart_url = html.escape(
            FLIPKART_SEARCH.format(query=urllib.parse.quote_plus(query)),
            quote=True,
        )
        cards.append(
            f"""      <article class="pick">
        <p class="number">PICK {index:02d}</p>
        <h2>{safe_title}</h2>
        <p class="source">Discovered via {safe_source}</p>
        <div class="links">
          <a href="{amazon_url}" rel="sponsored noopener noreferrer">Shop Amazon India</a>
          <a href="{flipkart_url}" rel="noopener noreferrer">Search Flipkart</a>
        </div>
      </article>"""
        )

    affiliate_disclosure = ""
    if os.environ.get("AMAZON_TAG", "").strip():
        affiliate_disclosure = (
            '<p class="disclosure">Amazon links may earn commission from qualifying purchases.</p>'
        )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Five India-focused product searches, updated daily.">
  <title>Daily India Picks — {html.escape(date)}</title>
  <style>
    :root {{ color-scheme: light; --ink: #18212f; --muted: #657185; --accent: #c45027; --paper: #fffaf3; --card: #ffffff; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.55 system-ui, sans-serif; }}
    main {{ width: min(100% - 32px, 760px); margin: 0 auto; padding: 48px 0; }}
    header {{ margin-bottom: 28px; }}
    .eyebrow, .number {{ color: var(--accent); font-size: .78rem; font-weight: 750; letter-spacing: .12em; }}
    h1 {{ margin: 4px 0; font-size: clamp(2rem, 8vw, 3.2rem); line-height: 1.05; }}
    .date, .intro, .source {{ color: var(--muted); }}
    .intro {{ max-width: 62ch; }}
    .notice {{ border-left: 4px solid var(--accent); padding: 10px 14px; background: #f7ecdf; border-radius: 0 8px 8px 0; }}
    .picks {{ display: grid; gap: 14px; margin: 24px 0; }}
    .pick {{ padding: 20px; background: var(--card); border: 1px solid #eee3d7; border-radius: 14px; box-shadow: 0 4px 18px #3b29100a; }}
    .pick h2 {{ margin: 2px 0; font-size: 1.25rem; }}
    .number, .source {{ margin: 0; }}
    .links {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }}
    a {{ color: #8e3518; font-weight: 650; }}
    .links a {{ display: inline-block; padding: 9px 13px; border: 1px solid #ead3c2; border-radius: 8px; text-decoration: none; }}
    .links a:hover {{ background: #fff2e5; }}
    .disclosure, footer {{ color: var(--muted); font-size: .9rem; }}
    footer {{ margin-top: 32px; border-top: 1px solid #eadfd3; padding-top: 18px; }}
  </style>
</head>
<body>
  <main>
    <header>
      <p class="eyebrow">A DAILY INDIA EDITION</p>
      <h1>Daily India Picks</h1>
      <p class="date">{html.escape(date)}</p>
      <p class="intro">Five product searches selected from India trend signals and evergreen categories. Compare current listings before buying.</p>
      <p class="notice">Prices, ratings, stock and discounts are not verified. Check seller, warranty, delivery and recent reviews.</p>
    </header>
    <section class="picks" aria-label="Today's product searches">
{chr(10).join(cards)}
    </section>
    {affiliate_disclosure}
    <footer>
      <p>These are search suggestions, not verified deals or endorsements.</p>
      <p><a href="{TELEGRAM_CHANNEL_URL}">More picks on Telegram</a> · <a href="./top5.txt">Plain-text edition</a></p>
    </footer>
  </main>
</body>
</html>
"""


def send_telegram(message: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    channel = os.environ.get("TELEGRAM_PUBLIC_CHANNEL_ID", "").strip()
    if not token or not channel:
        raise RuntimeError("TELEGRAM_BOT_TOKEN and TELEGRAM_PUBLIC_CHANNEL_ID are required for publishing")
    data = urllib.parse.urlencode({"chat_id": channel, "text": message}).encode()
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        result = response.read().decode("utf-8")
    if '"ok":true' not in result:
        raise RuntimeError("Telegram API did not confirm message delivery")


def env_flag(name: str, default: str = "false") -> bool:
    return os.environ.get(name, default).lower() in {"1", "true", "yes"}


def main() -> int:
    dry_run = env_flag("DRY_RUN", "true")
    publish_telegram = env_flag("PUBLISH_TELEGRAM", "false")
    picks = build_picks()
    content = render(picks)
    html_content = render_html(picks)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(content, encoding="utf-8")
    HTML_OUTPUT.write_text(html_content, encoding="utf-8")
    print(content)
    if dry_run or not publish_telegram:
        print("Telegram publishing skipped; generated page is ready to publish.")
        return 0
    send_telegram(content)
    print("Telegram publish confirmed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
