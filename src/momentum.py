# momentum.py
"""
momentum.py
does news sentiment change a momentum strategy? three variants per lookback:
alone  - long top 20% by trailing return, short bottom 20%
filter - drop longs with negative news and shorts with positive news
blend  - rank by the average of momentum and sentiment z-scores
writes raw_data/momentum.json for the app. same close-to-close timing as backtest.py.
"""

import json

import pandas as pd
import yfinance as yf

from core import QUANTILE, load_signals, stats

# 1- config
OUT = "raw_data/momentum.json"
LOOKBACKS = (5, 21, 63)
MIN_NAMES, MIN_LEG = 15, 3


# 2- one variant
def spreads(df, column, use_filter=False):
    out = {}
    for day, g in df.groupby("date"):
        if len(g) < MIN_NAMES:
            continue
        hi = g[g[column] >= g[column].quantile(1 - QUANTILE)]
        lo = g[g[column] <= g[column].quantile(QUANTILE)]
        if use_filter:
            hi, lo = hi[hi["polarity"] >= 0], lo[lo["polarity"] <= 0]
        if len(hi) >= MIN_LEG and len(lo) >= MIN_LEG:
            out[day] = hi["fwd_ret"].mean() - lo["fwd_ret"].mean()
    return pd.Series(out, dtype=float)


def zscore(x):
    return (x - x.mean()) / (x.std() + 1e-9)


# final- run
def main():
    sig = load_signals()[["ticker", "date", "polarity"]]
    close = yf.download(sorted(sig["ticker"].unique()), start=sig["date"].min() - pd.Timedelta(days=120),
                        end=sig["date"].max() + pd.Timedelta(days=12), auto_adjust=True, progress=False)["Close"]
    forward = close.pct_change(fill_method=None).shift(-1)
    results = {}
    for lookback in LOOKBACKS:
        frames = {"momentum": close.pct_change(lookback, fill_method=None), "fwd_ret": forward}
        panel = pd.concat({k: v.stack() for k, v in frames.items()}, axis=1).dropna()
        panel = panel.rename_axis(["date", "ticker"]).reset_index()
        df = panel.merge(sig, on=["ticker", "date"])
        by_day = df.groupby("date")
        df["blend"] = (by_day["momentum"].transform(zscore) + by_day["polarity"].transform(zscore)) / 2
        results[str(lookback)] = {"alone": stats(spreads(df, "momentum"))["t"],
                                  "filter": stats(spreads(df, "momentum", use_filter=True))["t"],
                                  "blend": stats(spreads(df, "blend"))["t"]}
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(results, handle, indent=1)
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
