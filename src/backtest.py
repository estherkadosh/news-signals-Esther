# backtest.py
"""
backtest.py
every headline number in the README, from one command.
1- the original test, 2- where in the day the return sits, 3- trading costs, 4- stability.
writes raw_data/stats.json and raw_data/daily_spreads.csv.
"""

import json

import pandas as pd

from core import (
    SPREADS,
    TIMINGS,
    after_costs,
    attach,
    daily_spreads,
    fetch_prices,
    load_articles,
    load_signals,
    returns,
    stats,
)

STATS = "raw_data/stats.json"
COSTS_BP = (2, 5, 10)


# 1- plain mean per ticker-day, before any weighting
def raw_signal(articles):
    g = articles[articles["n_sents"] > 0].groupby(["ticker", "date"]).agg(
        polarity=("polarity", "mean"), n_articles=("polarity", "size")).reset_index()
    g = g[g["n_articles"] >= 2]
    g["date"] = pd.to_datetime(g["date"])
    return g


# 2- everything the README reports
def report(spreads, raw, extra):
    base = spreads["close_to_close"].dropna()
    half = len(base) // 2
    return {
        "timing": {k: stats(spreads[k].dropna()) for k in TIMINGS},
        "raw_mean": stats(raw),
        "costs_bp": {str(bp): stats(after_costs(base, bp)) for bp in COSTS_BP},
        "first_half": stats(base.iloc[:half]),
        "second_half": stats(base.iloc[half:]),
        "first_day": str(base.index.min().date()), "last_day": str(base.index.max().date()),
        **extra,
    }


# final- run
def main():
    sig, articles = load_signals(), load_articles()
    open_, close = fetch_prices(sig)
    rets = returns(open_, close)
    spreads = pd.DataFrame({k: daily_spreads(attach(sig, rets[k])) for k in TIMINGS})
    spreads["raw_mean"] = daily_spreads(attach(raw_signal(articles), rets["close_to_close"]), weighted=False)
    spreads.round(8).to_csv(SPREADS, index_label="date")

    base = attach(sig, rets["close_to_close"])
    cut = base["n_sources"].median()
    top = base[base["polarity"] >= base["polarity"].quantile(0.8)]["fwd_ret"]
    extra = {
        "high_coverage": stats(daily_spreads(base[base["n_sources"] > cut])),
        "low_coverage": stats(daily_spreads(base[base["n_sources"] <= cut])),
        "total_articles": len(articles), "nonzero_articles": int((articles["polarity"] != 0).sum()),
        "ticker_days": len(sig), "tickers": int(sig["ticker"].nunique()),
        "tickers_without_prices": sorted(set(sig["ticker"]) - set(close.columns[close.notna().any()])),
        "up_rate": round(float((top > 0).mean() * 100), 1), "avg_move": round(float(top.abs().mean() * 100), 2),
    }
    result = report(spreads, spreads["raw_mean"].dropna(), extra)
    with open(STATS, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, indent=1)
    for name, label in TIMINGS.items():
        print(f"{label:26s}", result["timing"][name])
    print(json.dumps({k: v for k, v in result.items() if k != "timing"}, indent=1))


if __name__ == "__main__":
    main()
