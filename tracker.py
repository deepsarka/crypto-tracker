import os
import sys
import logging
import requests
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "data", "history.csv")
CHART_FILE = os.path.join(BASE_DIR, "plots", "price_chart.png")
LOG_FILE = os.path.join(BASE_DIR, "logs", "tracker.log")

for folder in ("data", "plots", "logs"):
    os.makedirs(os.path.join(BASE_DIR, folder), exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def fetch(days=90):
    url = "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart"
    params = {"vs_currency": "usd", "days": days, "interval": "daily"}
    headers = {}
    api_key = os.environ.get("COINGECKO_API_KEY")
    if api_key:
        headers["x-cg-demo-api-key"] = api_key
    resp = requests.get(url, params=params, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


def transform(data):
    df = pd.DataFrame(data["prices"], columns=["date", "price_usd"])
    df["date"] = pd.to_datetime(df["date"], unit="ms").dt.normalize()
    return df


def merge_history(new_df):
    if os.path.exists(HISTORY_FILE):
        old_df = pd.read_csv(HISTORY_FILE, parse_dates=["date"])
        combined = pd.concat([old_df[["date", "price_usd"]], new_df])
    else:
        combined = new_df
    return (
        combined.drop_duplicates(subset="date", keep="last")
        .sort_values("date")
        .reset_index(drop=True)
    )


def add_kpis(df):
    df["daily_change_pct"] = df["price_usd"].pct_change() * 100
    df["ma_7"] = df["price_usd"].rolling(7).mean()
    return df


def plot_chart(df):
    plt.figure(figsize=(10, 5))
    plt.plot(df["date"], df["price_usd"], label="Price")
    plt.plot(df["date"], df["ma_7"], label="7-day average")
    hi = df.loc[df["price_usd"].idxmax()]
    lo = df.loc[df["price_usd"].idxmin()]
    plt.annotate(f"High {hi['price_usd']:.0f}", (hi["date"], hi["price_usd"]))
    plt.annotate(f"Low {lo['price_usd']:.0f}", (lo["date"], lo["price_usd"]))
    plt.title("Bitcoin price (USD)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CHART_FILE)
    plt.close()


def send_alert(message):
    url = os.environ.get("ALERT_WEBHOOK_URL")
    if not url:
        logging.warning("ALERT_WEBHOOK_URL not set, alert skipped")
        return
    resp = requests.post(url, json={"content": message}, timeout=15)
    resp.raise_for_status()
    logging.info("Alert sent")


def check_alert(df):
    latest = df.iloc[-1]
    change = latest["daily_change_pct"]
    last30 = df.tail(30)
    direction = "up" if change > 0 else "down"
    send_alert(
        f"Bitcoin daily update: ${latest['price_usd']:,.0f} "
        f"({direction} {abs(change):.2f}% vs previous day)\n"
        f"7-day average: ${latest['ma_7']:,.0f} | "
        f"30-day high: ${last30['price_usd'].max():,.0f} | "
        f"30-day low: ${last30['price_usd'].min():,.0f}"
    )


def main():
    logging.info("Run started")
    data = fetch()
    logging.info("Fetched %d price points", len(data["prices"]))

    df = add_kpis(merge_history(transform(data)))
    df.to_csv(HISTORY_FILE, index=False)
    plot_chart(df)

    last30 = df.tail(30)
    logging.info(
        "Saved %d rows | 30d high %.2f | 30d low %.2f | volatility %.2f",
        len(df),
        last30["price_usd"].max(),
        last30["price_usd"].min(),
        last30["daily_change_pct"].std(),
    )

    try:
        check_alert(df)
    except Exception as e:
        logging.error("Alert failed: %s", e)

    print("Done. Rows in history:", len(df))


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.RequestException as e:
        logging.error("Network/API error: %s", e)
        print("API error, see logs/tracker.log")
        sys.exit(1)
    except Exception as e:
        logging.exception("Unexpected error: %s", e)
        print("Unexpected error, see logs/tracker.log")
        sys.exit(1)