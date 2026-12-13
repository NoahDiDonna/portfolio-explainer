# Portfolio Explainer

## 1. The Plan

**Who will use it.** A new investor who wants a plain-English view of a sample stock, ETF, and crypto portfolio, such as a friend or family member who invests.

**What they choose and what they see.** They choose an illustrative sample portfolio from a dropdown. They see its positive holdings, latest market prices, values, illustrative gain or loss, a chart, and an AI explanation. They can also ask a question about the selected portfolio's calculated holdings.

**Which table holds real data.** `closing_prices` holds daily market closing prices fetched by my Python script, [`db/load_prices.py`](./db/load_prices.py), using the `yfinance` library. Source: [Yahoo Finance](https://finance.yahoo.com/); downloaded December 13, 2026, for November 1, 2025 through December 13, 2026. The download returned 3,606 rows for 12 tickers, with no missing-close rows skipped. The script rounds all 3,606 prices to four decimal places to match the database column, maps each Yahoo Finance ticker to its `asset_id`, and saves the real prices in `db/data/closing_prices.csv`. Members, portfolios, assets, ticker mappings, and trades are generated sample data, so the portfolio results are illustrative, not a person's real investment history.

**Which tables the answer comes from.** `trades`, `portfolios`, `assets`, and `closing_prices`. The SQL query joins trades to portfolios by `portfolio_id`, assets by `asset_id`, and each asset's latest real closing price. It adds buy quantities, subtracts sell quantities, and compares each holding's current value with the sample trades' net cash invested. Generated trade dates do not need to be market days because the query uses the latest available closing price, not a price from the trade date.

**What the AI step does.** The generated explanation receives a small summary of the selected portfolio's calculated open holdings—not the full database or price API response—and explains the top three holdings, the asset-group mix, the strongest gain and largest loss contributors, and whether the open holdings are up or down. The question area sends the user's question and only the selected portfolio's calculated open-holding facts, so it can answer questions about values and gains without receiving the full database. A fixed template could give one summary, but it could not respond naturally to the different questions a user might ask; the AI turns the selected portfolio's calculated facts into a focused answer. Both AI features are instructed to explain illustrative sample data rather than provide investment advice. The app reads `OPENROUTER_API_KEY` from the environment; the key belongs in `.env` locally or Render settings, never in the code.

## 2. How to use it

**Product:** [Open Portfolio Explainer on Render](https://portfolio-explainer.onrender.com). Choose a sample portfolio from the dropdown to see holdings, latest prices, illustrative gains or losses, a chart, and an AI explanation. Use the question area to ask about the selected portfolio. The trades are generated examples, not real investor accounts.

**Walkthrough video:** 

To run it locally, install dependencies with `uv sync`, rebuild the database with `uv run python db/build.py`, and start the app with `uv run marimo run app.py`. To download the latest available real prices and rebuild the database in one step, run `uv run python db/refresh_prices.py`.

For Render, use build command `uv sync --frozen && uv run python db/build.py` and start command:

`uv run marimo run app.py --host 0.0.0.0 --port $PORT --headless`

Set `OPENROUTER_API_KEY` in Render's environment settings. The app requests `deepseek/deepseek-v4.1-flash-1017` through OpenRouter, the model specified for the class key. The model's default high reasoning could use the app's output limit before writing an explanation, so the app disables reasoning and allows up to 320 output tokens for the longer summary. After pushing code changes, wait for Render to redeploy and confirm that the app displays an AI explanation.

## 3. The person who tried it

- **Who they are (role):** My Sister

- **What they tried:** They tried switching the portfolios to see what they were made up of, as well as interacting with the AI summary and asking the agent questions about the portfolio.

- **A question they asked:** The question they asked was whether they can uplaod their own holdings. I said not yet. The Portfolio Explainer currently works with built-in sample portfolios, so you can explore how it calculates value, gain/loss, and the AI explanation without sharing any real financial data. Uploading your own holdings isn't supported in this version.



## 4. How I know these numbers are right

The **Check the market-value calculation** cell in [`app.py`](./app.py#L831) re-adds each holding's units multiplied by its latest closing price with a Python loop. It compares that total with the SQL result to the nearest cent and displays whether they agree.

## 5. The SQL join and AI step

The full query is in [`read_holdings`](./app.py#L248), which feeds the Current holdings output. I wrote it to connect sample trades to their portfolio and asset, calculate units remaining after buys and sells, and add each asset's latest real closing price. Its join structure is:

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

The summary facts are calculated in [`build_ai_summary`](./app.py#L409), and the request is sent by [`request_ai_explanation`](./app.py#L523) and displayed in the [AI explanation cell](./app.py#L854). I calculate the top three holdings by market value, the asset-group mix and concentration, the strongest gain and largest loss contributors among open holdings, and the overall direction compared with sample trade costs. I send those qualitative facts to OpenRouter, not the full database or exact dollar amounts. The model is asked for five plain-text sentences with details on those facts, and is told not to include numbers, percentages, advice, or facts that are not in the summary. The app removes numbered-list labels and retries once if the model still includes digits or numeric symbols. If the retry is still unusable, it clearly labels and displays a short explanation composed from the calculated facts instead of failing the page. Exact numeric results stay in the holdings table and Python-versus-SQL check. The API key is read from the environment and sent only in the authorization header, never included in the prompt or source code. The app disables the model's default reasoning and allows up to 320 output tokens. I still need to verify the new behavior after redeployment.

## 6. The verification question

The first AI output I did not accept was unclear: the displayed text joined words and numbers together (for example, `Cryptoat 98.7527,533`). Portfolio 1 was later rejected by the number-safety check even after I removed the portfolio label from the prompt and added one retry. The screenshot showed that retrying alone still left the app with no explanation to display. I changed the app to remove numbered-list labels, keep the retry, and show a clearly marked explanation made from the calculated portfolio facts if the model still returns numeric text. This fallback does not invent amounts; the exact results remain in the table. After redeploying, I still need to check the actual AI explanation or fallback's top holdings, group mix, gain and loss contributors, and overall direction against the holdings table.

## 7. Going Further

Beyond the minimum, I added a bar chart of the selected portfolio's market values, a visible row-count audit for the SQL joins, a one-command price refresh (`uv run python db/refresh_prices.py`), and an AI question area. The price-refresh script downloads the latest available Yahoo Finance closing prices into the CSV source file and rebuilds the DuckDB database. I tested it on December 13, 2026; it loaded 3,606 price rows for 12 tickers and skipped 0 rows with missing closes, covering November 1, 2025 through December 13, 2026. The price refresh is manual, not scheduled. The question area sends the submitted question with only the selected sample portfolio's calculated open holdings to OpenRouter; questions are limited to 500 characters, and the AI is instructed to explain sample data rather than give investment advice.
