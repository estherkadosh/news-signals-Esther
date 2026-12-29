# core.py
"""
core.py
one implementation of the long-short test, shared by every script that reports a number.
"""

import numpy as np
import pandas as pd

# 1- config
SIGNALS = "raw_data/signals.csv"
ARTICLES = "raw_data/articles.csv.gz"
SPREADS = "raw_data/daily_spreads.csv"
MIN_ARTICLES = 2   # ignore thin ticker-days
MIN_NAMES = 10     # ignore days with too few names
QUANTILE = 0.2     # top and bottom 20%

# the four ways to time the trade. news has a date but no clock time.
TIMINGS = {
    "close_to_close": "close(t) to close(t+1)",      # the original test
    "overnight": "close(t) to open(t+1)",            # may contain news published after close(t)
    "next_day_open": "open(t+1) to close(t+1)",      # first trade that surely comes after the news
    "lag_one_day": "close(t+1) to close(t+2)",       # one day later
}


# 2- load
def load_signals(path=SIGNALS):
    df = pd.read_csv(path)
    df = df[df["n_articles"] >= MIN_ARTICLES].copy()
    df["date"] = pd.to_datetime(df["date"])
    return df


def load_articles(path=ARTICLES):
    """one row per article: ticker, date, source, title, link, polarity, n_sents, events."""
    df = pd.read_csv(path, dtype={"ticker": str, "title": str, "link": str, "events": str}, keep_default_na=False)
    df["polarity"] = df["polarity"].astype(float)
    df["n_sents"] = df["n_sents"].astype(int)
    return df


# 3- prices and returns
def fetch_prices(sig):
    import yfinance as yf

    px = yf.download(sorted(sig["ticker"].unique()), start=sig["date"].min(),
                     end=sig["date"].max() + pd.Timedelta(days=12), auto_adjust=True, progress=False)
    return px["Open"], px["Close"]


def returns(open_, close):
    return {
        "close_to_close": close.pct_change(fill_method=None).shift(-1),
        "overnight": open_.shift(-1) / close - 1,
        "next_day_open": (close / open_ - 1).shift(-1),
        "lag_one_day": close.pct_change(fill_method=None).shift(-2),
    }


def attach(sig, frame):
    long = frame.stack().reset_index()
    long.columns = ["date", "ticker", "fwd_ret"]
    long["date"] = pd.to_datetime(long["date"])
    return sig.merge(long, on=["ticker", "date"], how="inner").dropna(subset=["fwd_ret"])


# 4- daily long-short spread
def daily_spreads(df, weighted=True, min_names=MIN_NAMES):
    """each day: long the top 20% by polarity, short the bottom 20%."""
    out = {}
    for day, g in df.groupby("date"):
        if len(g) < min_names:
            continue
        hi = g[g["polarity"] >= g["polarity"].quantile(1 - QUANTILE)]
        lo = g[g["polarity"] <= g["polarity"].quantile(QUANTILE)]
        if weighted:
            out[day] = np.average(hi["fwd_ret"], weights=hi["confidence"]) - np.average(lo["fwd_ret"], weights=lo["confidence"])
        else:
            out[day] = hi["fwd_ret"].mean() - lo["fwd_ret"].mean()
    return pd.Series(out, dtype=float)


# 5- statistics
def stats(s):
    if len(s) < 2 or s.std() == 0:
        return {"t": 0.0, "sharpe": 0.0, "hit": 0.0, "mean_bp": 0.0, "days": len(s)}
    ratio = s.mean() / s.std()
    return {"t": round(float(ratio * np.sqrt(len(s))), 2), "sharpe": round(float(ratio * np.sqrt(252)), 2),
            "hit": round(float((s > 0).mean() * 100), 1), "mean_bp": round(float(s.mean() * 1e4), 1), "days": len(s)}


def after_costs(s, bp):
    """both legs are opened and closed every day: four trades."""
    return s - 4 * bp / 1e4
