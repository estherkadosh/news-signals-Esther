"""No network: the block bootstrap and the break-even cost."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import intervals  # noqa: E402


def test_block_bootstrap_of_a_constant_is_the_constant():
    means = intervals.block_means(pd.Series([0.002] * 40), np.random.default_rng(0), reps=200)
    assert np.allclose(means, 0.002)


def test_break_even_matches_after_costs():
    import core
    s = pd.Series([0.0012, 0.0004, 0.0020])
    assert abs(core.after_costs(s, intervals.break_even_bp(s.mean())).mean()) < 1e-12


def test_saved_intervals_reproduce():
    os.chdir(ROOT)
    saved = json.loads((ROOT / intervals.OUT).read_text(encoding="utf-8"))
    out = intervals.main()
    assert out == saved
    w = out["windows"]
    assert w["close_to_close"]["ci95_bp"][0] <= w["close_to_close"]["mean_bp"] <= w["close_to_close"]["ci95_bp"][1]
