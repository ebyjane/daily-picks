# Daily India Picks

A small GitHub Actions agent that creates five India-focused product search suggestions each day.

## What it does

- Uses Google's public India trending-search RSS as a discovery signal.
- Maps relevant product trends to Amazon India and Flipkart search links.
- Falls back to clearly labelled evergreen categories if the trend feed is unavailable or has too few product-related items.
- Writes the edition to `docs/top5.txt` and a styled page to `docs/index.html`.
- In publish mode, posts the edition to the configured Telegram channel.

**Accuracy note:** This starter agent does not verify live prices, discounts, ratings, seller reputation, or stock. It labels results as search suggestions, not confirmed deals. Add approved affiliate IDs only after you have joined the relevant affiliate programmes and tested compliant links.

## Setup

In **Settings → Secrets and variables → Actions**, add these repository secrets:

- `TELEGRAM_BOT_TOKEN`: a newly regenerated Telegram bot token (never commit it).
- `TELEGRAM_PUBLIC_CHANNEL_ID`: `@dailyindiafinds`.
- `TELEGRAM_CHAT_ID`: optional; not currently required by this workflow.

Make the bot an administrator of the public channel with permission to post.

The workflow uses the Amazon Associates tag `globalclassif-21` by default. To override it, add an `AMAZON_TAG` repository variable under **Settings → Secrets and variables → Actions → Variables**. The tag is appended to Amazon search links when present.

## First run

1. Enable GitHub Pages in **Settings → Pages**, deploying from branch `main`, folder `/docs`.
2. Open **Actions → Anonymous Daily Picks Agent → Run workflow**.
3. Use `dry_run=true` only for a test generation. Scheduled runs use `dry_run=false` to publish the page and keep Telegram off.
4. Inspect the Actions log, `docs/top5.txt`, and `docs/index.html`.
5. Run manually with `dry_run=false` and `publish_telegram=false` to publish only the page.

Scheduled runs are configured for 09:00 India Standard Time and publish the fresh page to GitHub Pages automatically. Telegram posting stays off unless a manual workflow run sets `publish_telegram=true` after owner approval and bot setup.

## Local test

```bash
DRY_RUN=true python agent.py
```

No secrets are needed for a dry run.
