import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium")


@app.cell
def _(mo):
    mo.md("""
    # Portfolio Explainer

    Choose an illustrative sample portfolio to see its holdings, current market
    values, and an AI-written explanation. Sample trades are generated for this
    project; only the closing prices come from Yahoo Finance. This is an
    educational example, not investment advice.
    """)
    return


@app.cell
def _():
    import json
    import os
    from decimal import Decimal
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import requests
    from dotenv import load_dotenv

    APP_DIR = Path(__file__).resolve().parent
    DATABASE = APP_DIR / "db" / "database.duckdb"
    load_dotenv(APP_DIR / ".env")

    def read_portfolios():
        with duckdb.connect(str(DATABASE), read_only=True) as connection:
            return connection.execute("""
                SELECT portfolio_id, portfolio_name
                FROM portfolios
                ORDER BY portfolio_id
            """).fetchall()

    def read_holdings(portfolio_id):
        query = """
            WITH signed_trades AS (
                SELECT
                    portfolio_id,
                    asset_id,
                    CASE
                        WHEN trade_type = 'Buy' THEN quantity
                        ELSE -quantity
                    END AS signed_quantity,
                    CASE
                        WHEN trade_type = 'Buy'
                            THEN quantity * price_per_unit + fee
                        ELSE -quantity * price_per_unit + fee
                    END AS signed_cash_invested
                FROM trades
            ),
            latest_prices AS (
                SELECT asset_id, price_date, closing_price
                FROM (
                    SELECT
                        asset_id,
                        price_date,
                        closing_price,
                        ROW_NUMBER() OVER (
                            PARTITION BY asset_id
                            ORDER BY price_date DESC
                        ) AS row_number
                    FROM closing_prices
                )
                WHERE row_number = 1
            ),
            positions AS (
                SELECT
                    p.portfolio_id,
                    p.portfolio_name,
                    a.asset_id,
                    a.asset_name,
                    a.asset_type,
                    a.sector,
                    SUM(t.signed_quantity) AS units_held,
                    SUM(t.signed_cash_invested) AS net_cash_invested,
                    lp.closing_price AS latest_price,
                    lp.price_date AS latest_price_date
                FROM signed_trades AS t
                JOIN portfolios AS p
                    ON t.portfolio_id = p.portfolio_id
                JOIN assets AS a
                    ON t.asset_id = a.asset_id
                JOIN latest_prices AS lp
                    ON a.asset_id = lp.asset_id
                WHERE p.portfolio_id = ?
                GROUP BY
                    p.portfolio_id,
                    p.portfolio_name,
                    a.asset_id,
                    a.asset_name,
                    a.asset_type,
                    a.sector,
                    lp.closing_price,
                    lp.price_date
            )
            SELECT
                asset_id,
                asset_name,
                asset_type,
                sector,
                units_held,
                latest_price,
                latest_price_date,
                units_held * latest_price AS market_value,
                net_cash_invested,
                units_held * latest_price - net_cash_invested AS gain_loss,
                100 * (units_held * latest_price - net_cash_invested)
                    / NULLIF(net_cash_invested, 0) AS gain_loss_percent
            FROM positions
            WHERE units_held > 0
            ORDER BY market_value DESC
        """

        with duckdb.connect(str(DATABASE), read_only=True) as connection:
            result = connection.execute(query, [portfolio_id])
            column_names = [column[0] for column in result.description]
            rows = []
            for result_row in result.fetchall():
                row = {}
                for index, column_name in enumerate(column_names):
                    row[column_name] = result_row[index]
                rows.append(row)
            return rows

    def count_closed_positions(portfolio_id):
        query = """
            WITH signed_trades AS (
                SELECT
                    portfolio_id,
                    asset_id,
                    CASE
                        WHEN trade_type = 'Buy' THEN quantity
                        ELSE -quantity
                    END AS signed_quantity
                FROM trades
            ),
            positions AS (
                SELECT portfolio_id, asset_id, SUM(signed_quantity) AS units_held
                FROM signed_trades
                WHERE portfolio_id = ?
                GROUP BY portfolio_id, asset_id
            )
            SELECT COUNT(*)
            FROM positions
            WHERE units_held <= 0
        """

        with duckdb.connect(str(DATABASE), read_only=True) as connection:
            return connection.execute(query, [portfolio_id]).fetchone()[0]

    def read_join_counts():
        query = """
            WITH latest_prices AS (
                SELECT asset_id
                FROM closing_prices
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY asset_id
                    ORDER BY price_date DESC
                ) = 1
            ),
            portfolio_rows AS (
                SELECT t.trade_id, t.asset_id
                FROM trades AS t
                JOIN portfolios AS p
                    ON t.portfolio_id = p.portfolio_id
            ),
            asset_rows AS (
                SELECT pr.trade_id, a.asset_id
                FROM portfolio_rows AS pr
                JOIN assets AS a
                    ON pr.asset_id = a.asset_id
            ),
            priced_rows AS (
                SELECT ar.trade_id
                FROM asset_rows AS ar
                JOIN latest_prices AS lp
                    ON ar.asset_id = lp.asset_id
            )
            SELECT
                (SELECT COUNT(*) FROM trades),
                (SELECT COUNT(*) FROM portfolio_rows),
                (SELECT COUNT(*) FROM asset_rows),
                (SELECT COUNT(*) FROM priced_rows)
        """

        with duckdb.connect(str(DATABASE), read_only=True) as connection:
            counts = connection.execute(query).fetchone()
        return {
            "trades": counts[0],
            "portfolios": counts[1],
            "assets": counts[2],
            "prices": counts[3],
        }

    def build_ai_summary(holdings):
        total_market_value = Decimal("0")
        total_gain_loss = Decimal("0")
        sector_values = {}

        for holding in holdings:
            total_market_value += holding["market_value"]
            total_gain_loss += holding["gain_loss"]
            sector_name = holding["sector"] or holding["asset_type"]
            if sector_name not in sector_values:
                sector_values[sector_name] = Decimal("0")
            sector_values[sector_name] += holding["market_value"]

        dominant_sector = ""
        dominant_sector_value = Decimal("0")
        for sector_name, sector_value in sector_values.items():
            if sector_value > dominant_sector_value:
                dominant_sector = sector_name
                dominant_sector_value = sector_value

        dominant_share = dominant_sector_value / total_market_value
        if dominant_share >= Decimal("0.90"):
            concentration = "overwhelmingly concentrated"
        elif dominant_share >= Decimal("0.75"):
            concentration = "heavily concentrated"
        elif dominant_share >= Decimal("0.50"):
            concentration = "mostly concentrated"
        else:
            concentration = "spread across groups"

        if total_gain_loss > 0:
            performance = "up"
        elif total_gain_loss < 0:
            performance = "down"
        else:
            performance = "about even"

        return {
            "largest_holding": holdings[0]["asset_name"],
            "dominant_group": dominant_sector,
            "concentration": concentration,
            "performance": performance,
        }

    def request_ai_explanation(portfolio_name, summary):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            return None

        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "X-Title": "Portfolio Explainer",
            },
            json={
                "model": "deepseek/deepseek-v4.1-flash-1017",
                "reasoning": {"effort": "none"},
                "temperature": 0.2,
                "max_tokens": 220,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Write exactly 3 short sentences for a new investor. "
                            "Use plain text, not Markdown. Use only the supplied "
                            "facts. The first sentence must say these are "
                            "illustrative sample trades, not investment advice. "
                            "The second must name the largest holding and "
                            "describe the dominant group and its concentration. "
                            "The third must say whether the portfolio is up, "
                            "down, or about even versus sample trade costs. "
                            "Do not include digits, dollar amounts, percentages, "
                            "predictions, or any other claims. Use normal spaces "
                            "and punctuation."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Portfolio: {portfolio_name}. Calculated facts: "
                            f"{json.dumps(summary)}"
                        ),
                    },
                ],
            },
            timeout=45,
        )
        response.raise_for_status()
        payload = response.json()
        choices = payload.get("choices")
        if not choices or not isinstance(choices[0], dict):
            raise ValueError("OpenRouter returned no completion choices.")

        message = choices[0].get("message") or {}
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            finish_reason = choices[0].get("finish_reason") or "unknown"
            raise ValueError(
                "OpenRouter returned no explanation text "
                f"(finish reason: {finish_reason})."
            )
        content = content.strip()
        for character in content:
            if character.isdigit() or character in "$%":
                raise ValueError(
                    "The explanation included a number or symbol that should "
                    "come from the holdings table instead."
                )
        return content

    def money(value):
        return f"${value:,.2f}"

    return (
        Decimal,
        alt,
        build_ai_summary,
        count_closed_positions,
        mo,
        money,
        read_holdings,
        read_join_counts,
        read_portfolios,
        request_ai_explanation,
        requests,
    )


@app.cell
def _(mo, read_portfolios):
    portfolio_rows = read_portfolios()
    portfolio_options = {}
    for _portfolio_id, _portfolio_name in portfolio_rows:
        portfolio_options[f"{_portfolio_name} (illustrative)"] = _portfolio_id

    if portfolio_rows:
        first_portfolio_label = f"{portfolio_rows[0][1]} (illustrative)"
        portfolio_picker = mo.ui.dropdown(
            options=portfolio_options,
            value=first_portfolio_label,
            label="Choose a sample portfolio",
            searchable=True,
        )
        portfolio_picker_view = portfolio_picker
    else:
        portfolio_picker = None
        portfolio_picker_view = mo.callout(
            "No portfolios are in the database. Run `uv run python db/build.py`.",
            kind="danger",
        )

    portfolio_picker_view
    return portfolio_picker, portfolio_rows


@app.cell
def _(count_closed_positions, mo, money, portfolio_picker, read_holdings):
    if portfolio_picker is None:
        holdings = []
        closed_position_count = 0
    else:
        holdings = read_holdings(portfolio_picker.value)
        closed_position_count = count_closed_positions(portfolio_picker.value)

    if not holdings:
        holdings_view = mo.callout(
            "This sample portfolio has no positive holdings to display.",
            kind="warn",
        )
    else:
        holdings_table_rows = []
        for _holding in holdings:
            holdings_table_rows.append({
                "Asset": _holding["asset_name"],
                "Type": _holding["asset_type"],
                "Sector": _holding["sector"] or _holding["asset_type"],
                "Units": f"{_holding['units_held']:,.4f}",
                "Latest close": money(_holding["latest_price"]),
                "Price date": str(_holding["latest_price_date"]),
                "Market value": money(_holding["market_value"]),
                "Gain / loss": money(_holding["gain_loss"]),
                "Gain / loss %": (
                    "N/A"
                    if _holding["gain_loss_percent"] is None
                    else f"{_holding['gain_loss_percent']:.1f}%"
                ),
            })
        holdings_view = mo.ui.table(holdings_table_rows, selection=None)

    closed_position_note = mo.md(
        f"Excluded from the holdings table: {closed_position_count} "
        "sample asset positions with zero or negative units."
    )
    mo.vstack([holdings_view, closed_position_note])
    return closed_position_count, holdings, holdings_view


@app.cell
def _(alt, holdings, mo):
    if holdings:
        chart_rows = []
        for _holding in holdings:
            chart_rows.append({
                "Asset": _holding["asset_name"],
                "Market value": float(_holding["market_value"]),
            })
        holdings_chart = (
            alt.Chart(alt.Data(values=chart_rows))
            .mark_bar()
            .encode(
                x=alt.X("Market value:Q", title="Market value ($)"),
                y=alt.Y("Asset:N", sort="-x", title=None),
                tooltip=["Asset:N", "Market value:Q"],
            )
            .properties(title="Current value by asset")
        )
        holdings_chart_view = mo.vstack([
            mo.md(
                f"Chart values converted from Decimal to numeric for "
                f"{len(chart_rows)} displayed holdings."
            ),
            holdings_chart,
        ])
    else:
        chart_rows = []
        holdings_chart_view = mo.md("No holdings to chart.")

    holdings_chart_view
    return chart_rows,


@app.cell
def _(Decimal, holdings, mo):
    if holdings:
        python_market_value = Decimal("0")
        sql_market_value = Decimal("0")
        for _holding in holdings:
            python_market_value += (
                _holding["units_held"] * _holding["latest_price"]
            )
            sql_market_value += _holding["market_value"]

        python_market_value = python_market_value.quantize(Decimal("0.01"))
        sql_market_value = sql_market_value.quantize(Decimal("0.01"))
        verification_agrees = python_market_value == sql_market_value
        verification_view = mo.callout(
            f"Python loop total: ${python_market_value:,.2f}; "
            f"SQL total: ${sql_market_value:,.2f}. "
            f"{'They agree.' if verification_agrees else 'They do not agree.'}",
            kind="success" if verification_agrees else "danger",
        )
    else:
        verification_agrees = False
        verification_view = mo.md("No holdings are available to verify.")

    mo.vstack([
        mo.md("### Check the market-value calculation"),
        verification_view,
    ])
    return verification_agrees,


@app.cell
def _(mo, read_join_counts):
    join_counts = read_join_counts()
    join_audit_view = mo.md(
        "### SQL join row counts\n"
        f"- Trades + portfolios: {join_counts['trades']} -> "
        f"{join_counts['portfolios']} rows\n"
        f"- Add assets: {join_counts['portfolios']} -> "
        f"{join_counts['assets']} rows\n"
        f"- Add latest prices: {join_counts['assets']} -> "
        f"{join_counts['prices']} rows"
    )
    join_audit_view
    return join_counts,


@app.cell
def _(
    build_ai_summary,
    holdings,
    mo,
    portfolio_picker,
    portfolio_rows,
    request_ai_explanation,
    requests,
):
    if not holdings or portfolio_picker is None:
        ai_view = mo.md("No positive holdings are available for an explanation.")
    else:
        selected_portfolio_name = ""
        for _portfolio_id, _portfolio_name in portfolio_rows:
            if _portfolio_id == portfolio_picker.value:
                selected_portfolio_name = _portfolio_name
                break

        try:
            explanation = request_ai_explanation(
                selected_portfolio_name,
                build_ai_summary(holdings),
            )
            if explanation is None:
                ai_view = mo.callout(
                    "AI explanation is not available yet. Set "
                    "`OPENROUTER_API_KEY` in `.env` locally or in Render's "
                    "environment settings.",
                    kind="warn",
                )
            else:
                ai_view = mo.md(f"### AI explanation\n\n{explanation}")
        except requests.RequestException as error:
            if error.response is None:
                status = "network error"
            else:
                status = f"HTTP {error.response.status_code}"
            ai_view = mo.callout(
                f"OpenRouter could not generate the explanation ({status}). "
                "Check the service logs and try again.",
                kind="danger",
            )
        except ValueError as error:
            ai_view = mo.callout(
                f"OpenRouter's response could not be used: {error}",
                kind="danger",
            )

    ai_view
    return


if __name__ == "__main__":
    app.run()
