import csv
from datetime import date, timedelta
from pathlib import Path

import yfinance as yf


DB_DIR = Path(__file__).parent
TICKER_FILE = DB_DIR / "data" / "asset_tickers.csv"
PRICE_FILE = DB_DIR / "data" / "closing_prices.csv"


def load_prices():
    with open(TICKER_FILE, newline="") as file:
        tickers = list(csv.DictReader(file))

    start_date = min(
        date.fromisoformat(row["effective_start_date"]) for row in tickers
    )
    download_date = date.today()
    end_date = download_date + timedelta(days=1)
    prices = []
    skipped_rows = 0

    for ticker_row in tickers:
        ticker = ticker_row["ticker"]
        history = yf.Ticker(ticker).history(
            start=start_date.isoformat(),
            end=end_date.isoformat(),
            auto_adjust=False,
            actions=False,
        )

        if history.empty:
            raise RuntimeError(f"Yahoo Finance returned no prices for {ticker}.")

        ticker_prices = 0
        for price_date, price_row in history.iterrows():
            closing_price = price_row["Close"]
            if closing_price != closing_price:
                skipped_rows += 1
                continue

            closing_price = round(float(closing_price), 4)
            if closing_price <= 0:
                raise ValueError(
                    f"Yahoo Finance returned an invalid price for {ticker} "
                    f"on {price_date.date()}."
                )

            prices.append({
                "asset_id": ticker_row["asset_id"],
                "price_date": price_date.date().isoformat(),
                "closing_price": f"{closing_price:.4f}",
            })
            ticker_prices += 1

        if ticker_prices == 0:
            raise RuntimeError(f"Yahoo Finance returned no valid prices for {ticker}.")

    prices.sort(key=lambda row: (int(row["asset_id"]), row["price_date"]))
    first_price_date = prices[0]["price_date"]
    last_price_date = prices[0]["price_date"]
    for price in prices:
        if price["price_date"] < first_price_date:
            first_price_date = price["price_date"]
        if price["price_date"] > last_price_date:
            last_price_date = price["price_date"]

    with open(PRICE_FILE, "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["asset_id", "price_date", "closing_price"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(prices)

    print(f"Downloaded {len(prices)} closing-price rows from Yahoo Finance.")
    print(f"Download date: {download_date.isoformat()}")
    print(f"Price dates across all tickers: {first_price_date} through {last_price_date}")
    print(f"Rows skipped because Yahoo Finance returned a missing close: {skipped_rows}")
    print(f"Saved real prices to {PRICE_FILE}")


if __name__ == "__main__":
    load_prices()
