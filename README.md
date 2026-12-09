# Portfolio Explainer

## The Plan

**Who will use it.** A new investor who wants a plain-English view of a sample stock, ETF, and crypto portfolio, such as a friend or family member who invests.

**What they choose and what they see.** They choose an illustrative sample portfolio from a dropdown. They see its positive holdings, latest market prices, values, illustrative gain or loss, a chart, and an AI explanation. The answer changes with their selection.

**Which table holds real data.** `closing_prices` holds daily market closing prices fetched by my Python script, [`db/load_prices.py`](./db/load_prices.py), using the `yfinance` library. Source: [Yahoo Finance](https://finance.yahoo.com/); downloaded December 9, 2026, for November 1, 2025 through December 9, 2026. The download returned 3,578 rows for 12 tickers, with no missing-close rows skipped. The script rounds all 3,578 prices to four decimal places to match the database column, maps each Yahoo Finance ticker to its `asset_id`, and saves the real prices in `db/data/closing_prices.csv`. Members, portfolios, assets, ticker mappings, and trades are generated sample data, so the portfolio results are illustrative, not a person's real investment history.

**Which tables the answer comes from.** `trades`, `portfolios`, `assets`, and `closing_prices`. The SQL query joins trades to portfolios by `portfolio_id`, assets by `asset_id`, and each asset's latest real closing price. It adds buy quantities, subtracts sell quantities, and compares each holding's current value with the sample trades' net cash invested. Generated trade dates do not need to be market days because the query uses the latest available closing price, not a price from the trade date.

**What the AI step does.** It receives a small summary of the selected portfolio's calculated holdings—not the full database or the price API response—and explains the largest holding, sector mix, and gain or loss in 3-4 plain sentences. A fixed template cannot explain each different portfolio mix. The app reads `OPENROUTER_API_KEY` from the environment; the key belongs in `.env` locally or Render settings, never in the code.

## How to use it

1. Install the project dependencies with `uv sync`.
2. Rebuild the database from the committed CSV files with `uv run python db/build.py`.
3. Run the app locally with `uv run marimo run app.py`.
4. To refresh market prices, run `uv run python db/load_prices.py`, then rebuild the database.

For Render, use build command `uv sync --frozen && uv run python db/build.py` and start command:

`uv run marimo run app.py --host 0.0.0.0 --port $PORT --headless`

Set `OPENROUTER_API_KEY` in Render's environment settings. The app still shows portfolio results without the key, but its AI explanation requires the key.

## The person who tried it

Still to complete: after deployment, ask a real person outside the course to choose a sample portfolio. Record their role, what they did, and a question they asked. I have not invented a tester or their feedback.

## How I know these numbers are right

The **Check the market-value calculation** cell in [`app.py`](./app.py#L423) re-adds each holding's units multiplied by its latest closing price with a Python loop. It compares that total with the SQL result to the nearest cent and displays whether they agree.

## The SQL join and AI step

The full query is in [`read_holdings`](./app.py#L45), which feeds the Current holdings output. Its join structure is:

```sql
FROM signed_trades AS t
JOIN portfolios AS p
    ON t.portfolio_id = p.portfolio_id
JOIN assets AS a
    ON t.asset_id = a.asset_id
JOIN latest_prices AS lp
    ON a.asset_id = lp.asset_id
WHERE p.portfolio_id = ?
```

The query first treats buys as positive units and sells as negative units. `latest_prices` uses `ROW_NUMBER()` to keep one latest closing-price row per asset, so joining prices does not multiply each trade by the asset's full price history. The `?` is the chosen portfolio ID passed separately from the SQL text. After grouping, SQL calculates units held, net cash invested, current market value, and gain or loss. The app shows how many non-positive sample positions it leaves out. At the downloaded data version, the row counts were:

- Trades before joining portfolios: 302; after: 302.
- Rows before joining assets: 302; after: 302.
- Rows before joining latest prices: 302; after: 302.

The AI request is defined in [`request_ai_explanation`](./app.py#L233) and displayed in the [AI explanation cell](./app.py#L477). The app calculates the largest holding, market-value mix by sector, total market value, and gain or loss, then sends only that small summary to OpenRouter. The model turns those numbers into 3-4 plain-English sentences; its instructions say to use only the supplied facts, not give investment advice, and identify the trades as illustrative. The API key is read from the environment and sent only in the authorization header, never included in the prompt or source code.

## The verification question

Still to complete after running the AI step with a configured key: record one claim from the AI output and how it was checked against the displayed holdings and calculations. If the AI is correct on the first try, record that verification instead. No AI output has been claimed or fabricated here.

## Going further

The app also charts the selected portfolio's asset values and includes sale proceeds and fees when calculating illustrative gain or loss. The Python-versus-SQL market-value check runs in the app, and the join row-count audit makes changes in joined row counts visible.
