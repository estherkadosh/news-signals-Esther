# source_test.py
"""
source_test.py
diagnostic: the same long-short test on each news source alone, unweighted.
"""

import pandas as pd

from core import attach, daily_spreads, fetch_prices, load_articles, load_signals, returns, stats


# final- run
def main():
    articles = load_articles()
    rets = returns(*fetch_prices(load_signals()))
    for source, rows in articles.groupby("source"):
        daily = rows.groupby(["ticker", "date"])["polarity"].mean().reset_index()
        daily["date"] = pd.to_datetime(daily["date"])
        print(f"{source:15s}", *(f"{k}: t={stats(daily_spreads(attach(daily, rets[k]), weighted=False))['t']:+.2f}"
                                 for k in ("close_to_close", "next_day_open")))


if __name__ == "__main__":
    main()
