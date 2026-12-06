# Your project's name

## The Plan

**Who will use it.** New investors who hold stocks,ETFs or crypto but don't read spreadsheets, such as a friend or family member who invests.

**What they choose and what they see.** 
They pick a portfolio from a dropdown. They see its current holdings (shares, latest price, value, gain or
loss), and a short plain-English explanation of the portfolio. The answer changes with the portfolio they choose.

**Which table holds real data.** `closing_prices` holds real daily closing prices from Yahoo Finance, loaded by my Python script `db/load_prices.py`
using the `yfinance` library (https://pypi.org/project/yfinance/). I will open the data and check that every ticker returns prices before I build on it
(crypto uses tickers like `BTC-USD`). Members, portfolios and trades stay as the data I generated.

**Which tables the answer comes from.** `trades`, `assets` and `closing_prices`. Trades link to assets by `asset_id` and to portfolios by `portfolio_id`, and closing prices link to assets by `asset_id`. One query
joins them to compute each holding's shares and latest value.

**What the AI step does.** It reads the holdings result for the chosen portfolio and explains it in 3-4 plain sentences: the biggest holding, the
sector mix, and whether it is up or down. A fixed template can't describe a different mix of holdings each time. It uses the OpenRouter key from the
instructor, never my Babson key.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
