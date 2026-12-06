# Your project's name

## The Plan

**Who will use it.** New investors who hold stocks,ETFs or crypto but don't read spreadsheets, such as a friend or family member who invests.

**What they choose and what they see.** 
They pick a portfolio from a dropdown. They see its current holdings (shares, latest price, value, gain or
loss), and a short plain-English explanation of the portfolio. The answer changes with the portfolio they choose.

**Which table holds real data.** `closing_prices` will hold daily closing prices fetched from Yahoo Finance with the `yfinance` Python library by `db/load_prices.py`. The script will map each ticker to its `asset_id` and save rows to `db/data/closing_prices.csv`. Source: [Yahoo Finance](https://finance.yahoo.com/). I will record the download date here after the first successful fetch. Members, portfolios, assets, ticker mappings and trades will remain generated data. The current prices are still simulated until the loader is implemented and run.

**Which tables the answer comes from.** `trades`, `portfolios`, `assets` and `closing_prices`. The query matches trades to portfolios by `portfolio_id` and assets by `asset_id`, adds buy quantities and subtracts sell quantities for each holding, then uses that asset's latest closing price to calculate its value. Trades must use dates for which a closing-price row exists.

**What the AI step does.** It receives the selected portfolio's calculated holdings—not the full database or the price API response—and explains them in 3-4 plain sentences: the biggest holding, the
sector mix, and whether it is up or down. A fixed template can't describe a different mix of holdings each time. It uses the OpenRouter key from the
instructor, never my Babson key.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
