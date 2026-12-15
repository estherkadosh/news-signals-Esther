"""No network: the statistics, the join, and the saved numbers."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import backtest  # noqa: E402
import core  # noqa: E402
from build_signals import build  # noqa: E402
from pack_articles import pack  # noqa: E402


# 1- A planted effect is found, and only in the window where it was planted
def test_planted_overnight_effect():
    rng = np.random.default_rng(7)
    days = pd.bdate_range("2026-01-01", periods=60)
    names = [f"T{i}" for i in range(40)]
    polarity = pd.DataFrame(rng.normal(size=(60, 40)), days, names)
    close = pd.DataFrame(100.0, days, names)
    open_ = close.copy()
    for i in range(59):
        open_.iloc[i + 1] = close.iloc[i] * (1 + 0.01 * polarity.iloc[i] + rng.normal(0, 0.002, 40))
        close.iloc[i + 1] = open_.iloc[i + 1] * (1 + rng.normal(0, 0.002, 40))
    sig = polarity.stack().reset_index()
    sig.columns = ["date", "ticker", "polarity"]
    sig["confidence"] = 1.0
    rets = core.returns(open_, close)
    result = {k: core.stats(core.daily_spreads(core.attach(sig, rets[k]))) for k in core.TIMINGS}
    assert result["overnight"]["t"] > 20
    assert result["close_to_close"]["t"] > 20
    assert abs(result["next_day_open"]["t"]) < 3


# 2- Statistics
def test_stats_and_costs():
    s = pd.Series([0.01, 0.02, 0.03, -0.01])
    assert core.stats(s)["days"] == 4
    assert core.stats(s)["hit"] == 75.0
    assert core.stats(s)["mean_bp"] == 125.0
    assert core.after_costs(s, 5).mean() == pytest.approx(s.mean() - 0.002)
    assert core.stats(pd.Series([0.01]))["t"] == 0.0


# 3- Rows with the same key are not multiplied
def frames():
    base = pd.DataFrame({"ticker": ["A", "A"], "date": ["2026-01-02"] * 2, "source": ["edgar"] * 2, "title": ["", ""]})
    return (base.assign(polarity=[0.5, -0.5], n_sents=1), base.assign(events=[["product"], ["earnings"]]),
            base.assign(link=["x", "y"]))


def test_pack_keeps_one_row_per_article():
    table = pack(*frames())
    assert len(table) == 2
    assert int(build(table)["n_articles"].iloc[0]) == 2


def test_pack_rejects_misaligned_files():
    sentiment, events, links = frames()
    with pytest.raises(ValueError):
        pack(sentiment, events.assign(source=["yahoo", "edgar"]), links)


# 4- The saved numbers are recomputed from the saved daily spreads
def test_saved_stats_match_saved_spreads():
    saved = json.loads((ROOT / "raw_data/stats.json").read_text(encoding="utf-8"))
    spreads = pd.read_csv(ROOT / "raw_data/daily_spreads.csv", parse_dates=["date"], index_col="date")
    again = backtest.report(spreads, spreads["raw_mean"].dropna(), {})
    assert all(saved[k] == v for k, v in again.items())


def test_article_count():
    saved = json.loads((ROOT / "raw_data/stats.json").read_text(encoding="utf-8"))
    signals = pd.read_csv(ROOT / "raw_data/signals.csv")
    assert int(signals["n_articles"].sum()) == saved["total_articles"] == 131148
