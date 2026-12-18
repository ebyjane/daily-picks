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
OUTPUT = ROOT / "docs" / "top5.txt"
RSS_URL = "https://trends.google.com/trending/rss?geo=IN"
AMAZON_SEARCH = "https://www.amazon.in/s?k={query}"
FLIPKART_SEARCH = "https://www.flipkart.com/search?q={query}"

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


def render(picks: list[tuple[str, str, str]]) -> str:
    date = datetime.now(timezone.utc).astimezone().strftime("%d %b %Y")
    lines = [
        f"DAILY INDIA PICKS — {date}",
        "",
        "Five product searches selected from India trend signals and evergreen categories.",
        "Prices, ratings, stock and discounts are NOT verified by this edition.",
        "Compare seller, warranty, delivery and recent reviews before buying.",
        "",
    ]
    for index, (title, query, source) in enumerate(picks, 1):
        encoded = urllib.parse.quote_plus(query)
        lines.extend([
            f"{index}. {title}",
            f"   Amazon India: {AMAZON_SEARCH.format(query=encoded)}",
            f"   Flipkart: {FLIPKART_SEARCH.format(query=encoded)}",
            f"   Discovery: {source}",
            "",
        ])
    lines.extend([
        "More picks: https://github.com/ebyjane/daily-picks",
        "",
        "Disclosure: These are search suggestions, not verified deals or endorsements.",
    ])
    return "\n".join(lines) + "\n"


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


def main() -> int:
    dry_run = os.environ.get("DRY_RUN", "true").lower() in {"1", "true", "yes"}
    picks = build_picks()
    content = render(picks)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(content, encoding="utf-8")
    print(content)
    if dry_run:
        print("DRY_RUN=true: Telegram publishing skipped.")
        return 0
    send_telegram(content)
    print("Telegram publish confirmed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
