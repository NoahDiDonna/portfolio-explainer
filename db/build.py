from pathlib import Path

import duckdb


DB_DIR = Path(__file__).parent
DATA_DIR = DB_DIR / "data"
DATABASE = DB_DIR / "database.duckdb"
TABLES = [
    "members",
    "portfolios",
    "assets",
    "asset_tickers",
    "closing_prices",
    "trades",
]


def build_database():
    for table in TABLES:
        csv_path = DATA_DIR / f"{table}.csv"
        if not csv_path.is_file():
            raise FileNotFoundError(f"Required data file not found: {csv_path}")

    DATABASE.unlink(missing_ok=True)

    with duckdb.connect(str(DATABASE)) as connection:
        connection.execute("""
            CREATE TABLE members (
                member_id INTEGER PRIMARY KEY,
                first_name VARCHAR NOT NULL,
                last_name VARCHAR NOT NULL,
                school_email VARCHAR NOT NULL UNIQUE,
                class_year INTEGER NOT NULL,
                join_date DATE NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE portfolios (
                portfolio_id INTEGER PRIMARY KEY,
                member_id INTEGER NOT NULL,
                portfolio_name VARCHAR NOT NULL,
                created_date DATE NOT NULL,
                strategy_label VARCHAR,
                FOREIGN KEY (member_id) REFERENCES members(member_id)
            )
        """)

        connection.execute("""
            CREATE TABLE assets (
                asset_id INTEGER PRIMARY KEY,
                asset_name VARCHAR NOT NULL,
                asset_type VARCHAR NOT NULL
                    CHECK (asset_type IN ('Stock', 'ETF', 'Crypto')),
                sector VARCHAR,
                CHECK (
                    (asset_type = 'Crypto' AND sector IS NULL)
                    OR
                    (asset_type IN ('Stock', 'ETF') AND sector IS NOT NULL)
                )
            )
        """)

        connection.execute("""
            CREATE TABLE asset_tickers (
                ticker_history_id INTEGER PRIMARY KEY,
                asset_id INTEGER NOT NULL,
                ticker VARCHAR NOT NULL,
                effective_start_date DATE NOT NULL,
                effective_end_date DATE,
                UNIQUE (asset_id, effective_start_date),
                UNIQUE (ticker, effective_start_date),
                CHECK (
                    effective_end_date IS NULL
                    OR effective_end_date >= effective_start_date
                ),
                FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
            )
        """)

        connection.execute("""
            CREATE TABLE closing_prices (
                asset_id INTEGER NOT NULL,
                price_date DATE NOT NULL,
                closing_price DECIMAL(12, 4) NOT NULL
                    CHECK (closing_price > 0),
                PRIMARY KEY (asset_id, price_date),
                FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
            )
        """)

        connection.execute("""
            CREATE TABLE trades (
                trade_id INTEGER PRIMARY KEY,
                portfolio_id INTEGER NOT NULL,
                asset_id INTEGER NOT NULL,
                trade_date DATE NOT NULL,
                trade_type VARCHAR NOT NULL
                    CHECK (trade_type IN ('Buy', 'Sell')),
                quantity DECIMAL(18, 6) NOT NULL
                    CHECK (quantity > 0),
                price_per_unit DECIMAL(12, 4) NOT NULL
                    CHECK (price_per_unit > 0),
                fee DECIMAL(12, 4) NOT NULL DEFAULT 0
                    CHECK (fee >= 0),
                UNIQUE (portfolio_id, asset_id, trade_date),
                FOREIGN KEY (portfolio_id) REFERENCES portfolios(portfolio_id),
                FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
            )
        """)

        for table in TABLES:
            csv_path = DATA_DIR / f"{table}.csv"
            connection.execute(
                f"INSERT INTO {table} SELECT * FROM read_csv(?, header=true)",
                [str(csv_path)],
            )

        for table in TABLES:
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table}: {count} rows")

        price_range = connection.execute("""
            SELECT MIN(price_date), MAX(price_date)
            FROM closing_prices
        """).fetchone()
        print(f"Closing-price dates: {price_range[0]} through {price_range[1]}")
        print(f"Built database: {DATABASE}")


if __name__ == "__main__":
    build_database()
