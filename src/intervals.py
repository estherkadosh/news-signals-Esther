# intervals.py
"""
intervals.py
how sure are the four timing windows, and what trading cost would erase each one?
reads raw_data/daily_spreads.csv (no network), writes raw_data/intervals.json.
1- moving-block bootstrap of the mean, 2- break-even cost per trade, 3- run.
"""

import json

import numpy as np
import pandas as pd

from core import SPREADS, TIMINGS

OUT = "raw_data/intervals.json"
BLOCK = 5      # trading days per block, keeps a week of autocorrelation together
REPS = 10_000
SEED = 0
TRADES = 4     # both legs opened and closed every day, as in core.after_costs


# 1- moving-block bootstrap: resample runs of BLOCK days, keep the series length
def block_means(s, rng, block=BLOCK, reps=REPS):
    x = np.asarray(s, float)
    n = len(x)
    starts = rng.integers(0, n - block + 1, size=(reps, -(-n // block)))
    idx = (starts[:, :, None] + np.arange(block)).reshape(reps, -1)[:, :n]
    return x[idx].mean(axis=1)


# 2- break-even: the cost per trade at which the mean after costs is zero
def break_even_bp(mean):
    return mean * 1e4 / TRADES


def window(s, rng):
    means = block_means(s, rng)
    lo, hi = np.quantile(means, [0.025, 0.975])
    be = break_even_bp(means)
    return {"days": len(s), "mean_bp": round(float(s.mean() * 1e4), 1), "ci95_bp": [round(float(lo * 1e4), 1), round(float(hi * 1e4), 1)],
            "share_of_resamples_above_0": round(float((means > 0).mean()), 3),
            "break_even_bp_per_trade": round(float(break_even_bp(s.mean())), 2),
            "break_even_ci95": [round(float(np.quantile(be, 0.025)), 2), round(float(np.quantile(be, 0.975)), 2)]}


# 3- run
def main():
    spreads = pd.read_csv(SPREADS, index_col="date")
    rng = np.random.default_rng(SEED)
    out = {"source": SPREADS, "block_days": BLOCK, "reps": REPS, "seed": SEED, "trades_per_day": TRADES,
           "windows": {k: window(spreads[k].dropna(), rng) | {"label": TIMINGS[k]} for k in TIMINGS}}
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, indent=1)
    return out


if __name__ == "__main__":
    for k, v in main()["windows"].items():
        print(f"{k:16s} {v['mean_bp']:6.1f} bp  CI {v['ci95_bp']}  P>0 {v['share_of_resamples_above_0']}",
              f"break-even {v['break_even_bp_per_trade']} {v['break_even_ci95']}")
