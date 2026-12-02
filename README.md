# Automated Bitcoin Price Tracker

A Python pipeline that fetches Bitcoin prices daily, computes KPIs, keeps a deduplicated history, draws a chart, and posts a daily summary to Discord. Scheduled with Windows Task Scheduler.

## What it does
1. Fetches 90 days of Bitcoin prices from the CoinGecko API
2. Cleans the data with pandas and computes daily % change and a 7-day moving average
3. Merges new data into `data/history.csv` without duplicating dates, so reruns are safe
4. Saves a price chart with the moving average and high/low labels
5. Sends a daily summary to Discord through a webhook
6. Logs every run and handles API errors without crashing silently

## Tech
Python, requests, pandas, matplotlib, CoinGecko API, Discord webhooks, Windows Task Scheduler

## Chart
![Price chart](plots/price_chart.png)

## Discord alert
![Discord alert](screenshots/discord_alert.png)

## Run it yourself
```
pip install -r requirements.txt
python tracker.py
```
Optional environment variables:
- `ALERT_WEBHOOK_URL`: your Discord webhook URL (alerts are skipped if not set)
- `COINGECKO_API_KEY`: optional free Demo API key

## Scheduling (Windows)
Create a Task Scheduler task that runs `python tracker.py` daily, with "Start in" set to the project folder.

## Design choices
- **Idempotent:** merging by date means running twice never duplicates rows
- **Secrets in environment variables**, never in code
- **Logging and error handling:** failures are recorded in `logs/tracker.log`

## Limitations
Runs only while the laptop is on. Next step: move scheduling to GitHub Actions.