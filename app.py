import marimo

__generated_with = "0.25.1"
app = marimo.App(width="full")


@app.cell
def _(mo):
    mo.Html("""
    <style>
    body.light {
        background: #f3f6fb !important;
    }

    #root {
        background: #f3f6fb;
        color: #172b4d;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    #root .marimo-cell {
        box-sizing: border-box;
        max-width: 1160px;
        width: calc(100% - 48px);
        margin: 0 auto;
        background: transparent !important;
    }

    #root .marimo-cell:not(.empty) .output-area {
        box-sizing: border-box;
        margin: 14px 0;
        padding: 24px;
        overflow: visible;
        background: #ffffff;
        border: 1px solid #dce5ef;
        border-radius: 18px;
        box-shadow: 0 8px 24px rgba(16, 42, 67, 0.06);
    }

    #root .marimo-cell:has(.portfolio-hero) .output-area {
        margin-top: 24px;
        padding: 0;
        overflow: hidden;
        background: transparent;
        border: 0;
        border-radius: 22px;
        box-shadow: 0 16px 36px rgba(16, 42, 67, 0.14);
    }

    #root .marimo-cell:has(.portfolio-hero) .output {
        margin: 0;
    }

    .portfolio-hero {
        padding: 38px 42px;
        color: #ffffff;
        background: linear-gradient(120deg, #102a43 0%, #174e67 66%, #137c78 100%);
    }

    .portfolio-hero__eyebrow {
        margin-bottom: 12px;
        color: #8de2d1;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
    }

    .portfolio-hero h1 {
        margin: 0;
        color: #ffffff;
        font-size: clamp(2rem, 4vw, 2.8rem);
        letter-spacing: -0.04em;
    }

    #root .portfolio-hero p {
        max-width: 720px;
        margin: 12px 0 0;
        color: #eaf3f8;
        font-size: 1rem;
        line-height: 1.65;
    }

    .portfolio-hero__note {
        display: inline-block;
        margin-top: 20px;
        padding: 7px 12px;
        color: #d7fff4;
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 999px;
        font-size: 0.82rem;
    }

    #root h2,
    #root h3 {
        margin: 0 0 16px;
        color: #17324d;
        font-family: inherit;
        font-size: 1.25rem;
        font-weight: 700;
        letter-spacing: -0.02em;
    }

    #root p {
        color: #5d6e81;
        line-height: 1.6;
    }

    .portfolio-metrics {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 22px;
    }

    .portfolio-metric {
        min-width: 0;
        padding: 18px 20px;
        background: #f7fafc;
        border: 1px solid #e3ebf2;
        border-radius: 14px;
    }

    .portfolio-metric__label {
        display: block;
        color: #64788b;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.09em;
        text-transform: uppercase;
    }

    .portfolio-metric__value {
        display: block;
        margin-top: 8px;
        color: #17324d;
        font-size: clamp(1.25rem, 2.5vw, 1.8rem);
        font-weight: 700;
        letter-spacing: -0.04em;
        overflow-wrap: anywhere;
    }

    .portfolio-metric__value--positive {
        color: #087f6e;
    }

    .portfolio-metric__value--negative {
        color: #b54747;
    }

    .portfolio-metric__hint {
        display: block;
        margin-top: 4px;
        color: #718196;
        font-size: 0.8rem;
    }

    #root .portfolio-caption {
        margin: 8px 0;
        color: #718196;
        font-size: 0.8rem;
        line-height: 1.5;
    }

    #root .marimo-cell table {
        border-color: #e3ebf2;
        font-size: 0.92rem;
    }

    #root .marimo-cell th {
        color: #40576d;
        background: #f5f8fb;
        font-weight: 700;
    }

    #root button {
        border-radius: 10px;
    }

    #root input:focus-visible,
    #root button:focus-visible {
        outline: 3px solid #72d6c5;
        outline-offset: 2px;
    }

    @media (max-width: 700px) {
        #root .marimo-cell {
            width: calc(100% - 24px);
        }

        #root .marimo-cell:not(.empty) .output-area {
            margin: 9px 0;
            padding: 17px;
            border-radius: 15px;
        }

        #root .marimo-cell:has(.portfolio-hero) .output-area {
            padding: 0;
        }

        .portfolio-hero {
            padding: 28px 24px;
        }

        .portfolio-metrics {
            grid-template-columns: 1fr;
            gap: 9px;
        }
    }
    </style>
    <section class="portfolio-hero">
        <div class="portfolio-hero__eyebrow">Investment dashboard</div>
        <h1>Portfolio Explainer</h1>
        <p>Explore sample holdings with real market closing prices. Choose a portfolio to see its current value, performance, and a plain-English summary.</p>
        <div class="portfolio-hero__note">Illustrative trades only - not investment advice</div>
    </section>
    """)
    return


@app.cell
def _():
    import json
    import os
    import re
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
        top_holdings = []
        strongest_gain_name = ""
        strongest_gain_value = Decimal("0")
        largest_loss_name = ""
        largest_loss_value = Decimal("0")

        for holding_index in range(len(holdings)):
            holding = holdings[holding_index]
            total_market_value += holding["market_value"]
            total_gain_loss += holding["gain_loss"]

            if holding_index < 3:
                top_holdings.append(holding["asset_name"])

            if holding["gain_loss"] > strongest_gain_value:
                strongest_gain_name = holding["asset_name"]
                strongest_gain_value = holding["gain_loss"]
            if holding["gain_loss"] < largest_loss_value:
                largest_loss_name = holding["asset_name"]
                largest_loss_value = holding["gain_loss"]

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

        group_mix = []
        for sector_name, sector_value in sector_values.items():
            sector_share = sector_value / total_market_value
            if sector_share >= Decimal("0.50"):
                share_description = "dominant share"
            elif sector_share >= Decimal("0.25"):
                share_description = "substantial share"
            elif sector_share >= Decimal("0.10"):
                share_description = "meaningful share"
            else:
                share_description = "smaller share"
            group_mix.append({
                "group": sector_name,
                "weight": share_description,
            })

        if total_gain_loss > 0:
            performance = "up"
        elif total_gain_loss < 0:
            performance = "down"
        else:
            performance = "about even"

        return {
            "top_holdings_by_market_value": top_holdings,
            "asset_group_mix": group_mix,
            "concentration": concentration,
            "strongest_gain_contributor": (
                strongest_gain_name or "none among open holdings"
            ),
            "largest_loss_contributor": (
                largest_loss_name or "none among open holdings"
            ),
            "overall_performance": performance,
        }

    def build_safe_ai_explanation(summary):
        top_names = []
        for holding_name in summary["top_holdings_by_market_value"]:
            top_names.append(holding_name)
        if top_names:
            top_names_text = ", ".join(top_names)
        else:
            top_names_text = "no open holdings"

        group_descriptions = []
        for group in summary["asset_group_mix"]:
            group_descriptions.append(
                f"{group['group']} ({group['weight']})"
            )
        if group_descriptions:
            group_mix_text = "; ".join(group_descriptions)
        else:
            group_mix_text = "no asset groups available"

        return " ".join([
            "These are illustrative sample trades, not investment advice.",
            f"The largest holdings by market value are {top_names_text}.",
            f"The asset mix is {group_mix_text} and is "
            f"{summary['concentration']}.",
            f"The strongest gain contributor is "
            f"{summary['strongest_gain_contributor']}, while the largest "
            f"loss contributor is {summary['largest_loss_contributor']}.",
            f"Overall, the open holdings are "
            f"{summary['overall_performance']} compared with sample trade costs.",
        ])

    def request_ai_explanation(summary):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            return None

        system_prompt = (
            "Write exactly five short, useful sentences for a new investor. "
            "Use plain text, not Markdown. Use only the supplied facts. The "
            "first sentence must say these are illustrative sample trades, "
            "not investment advice. The second must name the three largest "
            "holdings in order, starting with the largest, without rank labels. "
            "The third must describe the asset-group mix and concentration. "
            "The fourth must name the strongest gain contributor and largest "
            "loss contributor among open holdings; if either does not exist, "
            "say so. The fifth must say whether the open portfolio is up, down, "
            "or about even compared with sample trade costs. Do not include "
            "digits, dollar amounts, percentages, predictions, or any other "
            "claims. Do not use bullets or numbered lists. Use normal spaces "
            "and punctuation, and keep the explanation specific to the facts."
        )
        user_prompt = (
            "Calculated portfolio facts: "
            f"{json.dumps(summary)}"
        )

        for attempt in range(2):
            retry_note = ""
            if attempt == 1:
                retry_note = (
                    " Your previous draft included a digit or numeric symbol. "
                    "Rewrite it without any digits, numbers, currency symbols, "
                    "percent signs, bullets, or rank labels."
                )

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
                    "max_tokens": 320,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt + retry_note,
                        },
                        {"role": "user", "content": user_prompt},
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
            content = re.sub(
                r"(?m)^\s*\d+[.)]\s*",
                "",
                content,
            ).strip()

            has_numeric_content = False
            for character in content:
                if character.isdigit() or character in "$%":
                    has_numeric_content = True
                    break

            if has_numeric_content:
                if attempt == 0:
                    continue
                return {
                    "text": build_safe_ai_explanation(summary),
                    "used_fallback": True,
                }

            return {"text": content, "used_fallback": False}

    def money(value):
        if value < 0:
            return f"-${-value:,.2f}"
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
def _(count_closed_positions, Decimal, mo, money, portfolio_picker, read_holdings):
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
        portfolio_metrics_view = mo.md("No portfolio summary is available.")
    else:
        portfolio_total_value = Decimal("0")
        portfolio_total_gain_loss = Decimal("0")
        holdings_table_rows = []
        for _holding in holdings:
            portfolio_total_value += _holding["market_value"]
            portfolio_total_gain_loss += _holding["gain_loss"]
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
        holdings_view = mo.ui.table(
            holdings_table_rows,
            selection=None,
            show_data_types=False,
            page_size=10,
        )

        if portfolio_total_gain_loss < 0:
            portfolio_gain_loss_class = "portfolio-metric__value--negative"
            portfolio_gain_loss_display = (
                f"-{money(-portfolio_total_gain_loss)}"
            )
        else:
            portfolio_gain_loss_class = "portfolio-metric__value--positive"
            portfolio_gain_loss_display = money(portfolio_total_gain_loss)

        portfolio_metrics_view = mo.Html(f"""
        <div class="portfolio-metrics">
            <div class="portfolio-metric">
                <span class="portfolio-metric__label">Current value</span>
                <strong class="portfolio-metric__value">{money(portfolio_total_value)}</strong>
                <span class="portfolio-metric__hint">Using latest available closes</span>
            </div>
            <div class="portfolio-metric">
                <span class="portfolio-metric__label">Illustrative gain / loss</span>
                <strong class="portfolio-metric__value {portfolio_gain_loss_class}">{portfolio_gain_loss_display}</strong>
                <span class="portfolio-metric__hint">Compared with sample trade costs</span>
            </div>
            <div class="portfolio-metric">
                <span class="portfolio-metric__label">Open holdings</span>
                <strong class="portfolio-metric__value">{len(holdings)}</strong>
                <span class="portfolio-metric__hint">Positive positions in this sample</span>
            </div>
        </div>
        """)

    closed_position_note = mo.Html(
        f'<p class="portfolio-caption">Excluded from the holdings table: '
        f'{closed_position_count} sample asset positions with zero or '
        "negative units.</p>"
    )
    mo.vstack(
        [
            portfolio_metrics_view,
            mo.md("### Holdings"),
            holdings_view,
            closed_position_note,
        ],
        gap=0.8,
    )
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
            .mark_bar(color="#168b83")
            .encode(
                x=alt.X(
                    "Market value:Q",
                    title="Market value",
                    axis=alt.Axis(format="$,.0f"),
                ),
                y=alt.Y("Asset:N", sort="-x", title=None),
                tooltip=[
                    "Asset:N",
                    alt.Tooltip("Market value:Q", format="$,.2f"),
                ],
            )
            .properties(title="Current value by asset")
            .configure_view(stroke=None)
            .configure_axis(
                labelColor="#52677b",
                titleColor="#40576d",
                gridColor="#e7edf3",
                domainColor="#cbd6e1",
            )
            .configure_title(
                color="#17324d",
                anchor="start",
                fontSize=16,
            )
        )
        holdings_chart_view = mo.vstack([
            mo.Html(
                '<p class="portfolio-caption">'
                f"Chart values converted from Decimal to numeric for "
                f'{len(chart_rows)} displayed holdings.</p>'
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
    request_ai_explanation,
    requests,
):
    if not holdings or portfolio_picker is None:
        ai_view = mo.md("No positive holdings are available for an explanation.")
    else:
        try:
            explanation = request_ai_explanation(
                build_ai_summary(holdings),
            )
            if explanation is None:
                ai_view = mo.callout(
                    "AI explanation is not available yet. Set "
                    "`OPENROUTER_API_KEY` in `.env` locally or in Render's "
                    "environment settings.",
                    kind="warn",
                )
            elif explanation["used_fallback"]:
                ai_view = mo.vstack([
                    mo.callout(
                        "The model kept adding numeric text after a retry, so "
                        "this explanation uses the calculated portfolio facts "
                        "instead.",
                        kind="warn",
                    ),
                    mo.md(
                        "### Portfolio explanation\n\n"
                        f"{explanation['text']}"
                    ),
                ])
            else:
                ai_view = mo.md(
                    f"### AI explanation\n\n{explanation['text']}"
                )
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
