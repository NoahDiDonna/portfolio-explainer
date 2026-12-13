from build import build_database
from load_prices import load_prices


def refresh_prices():
    load_prices()
    build_database()


if __name__ == "__main__":
    refresh_prices()
