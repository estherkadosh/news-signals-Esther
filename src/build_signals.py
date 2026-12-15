# build_signals.py
"""
build_signals.py
aggregates per-article sentiment and event tags into one row per ticker per day.
this table feeds the backtest and the app.
"""

import numpy as np
import pandas as pd

from core import SIGNALS, load_articles

# 1- source-quality weights
WEIGHTS = {"yahoo": 3.0, "stockanalysis": 3.0, "nasdaq": 2.0, "finviz": 1.0, "edgar": 1.0, "gdelt": 1.0}


# 2- one ticker-day
def aggregate(g):
    weights = g["source"].map(WEIGHTS).fillna(1.0) * (g["polarity"].abs() + 0.1)  # neutral articles count near zero
    n_sources = g["source"].nunique()
    events = sorted({e for tags in g["events"] for e in tags.split(",") if e})
    return pd.Series({
        "polarity": np.average(g["polarity"], weights=weights),
        "n_articles": len(g),
        "n_sources": n_sources,
        "confidence": round(n_sources * (0.5 + g["polarity"].abs().mean()), 3),
        "events": ",".join(events),
    })


def build(articles):
    df = articles[articles["n_sents"] > 0]
    return df.groupby(["ticker", "date"])[["source", "polarity", "events"]].apply(aggregate).reset_index()


# final- run
if __name__ == "__main__":
    daily = build(load_articles())
    daily.to_csv(SIGNALS, index=False)
    print(f"{len(daily)} ticker-days, {int(daily['n_articles'].sum())} articles -> {SIGNALS}")
