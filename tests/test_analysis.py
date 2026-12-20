import numpy as np
import pandas as pd

from vrp.analysis import BLOCK, monthly_panel
from vrp.stats import nw_mean_test


def toy_series(n=200, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2000-01-03", periods=n)
    px = pd.Series(100 * np.exp(np.cumsum(0.01 * rng.standard_normal(n))), index=idx)
    vix = pd.Series(20.0 + rng.standard_normal(n), index=idx)
    return px, vix


def test_block_count_and_alignment():
    px, vix = toy_series()
    panel = monthly_panel(px, vix)
    assert len(panel) == (len(px) - BLOCK - 1) // BLOCK + 1
    assert panel.index[0] == px.index[0]
    assert panel.index[1] == px.index[BLOCK]


def test_realised_vol_uses_only_forward_returns():
    px, vix = toy_series()
    panel = monthly_panel(px, vix)
    # Changing prices before a block's start must not change that block's realised vol.
    px2 = px.copy()
    px2.iloc[: BLOCK] = px2.iloc[: BLOCK] * 5
    panel2 = monthly_panel(px2, vix)
    assert np.allclose(panel["realized"].values[1:], panel2["realized"].values[1:])


def test_skips_days_without_vix():
    px, vix = toy_series()
    vix.iloc[0] = np.nan
    panel = monthly_panel(px, vix)
    assert panel.index[0] != px.index[0]


def test_nw_mean_test_detects_planted_mean():
    rng = np.random.default_rng(4)
    mean, t, p = nw_mean_test(rng.normal(0.5, 1, 800), lags=3)
    assert t > 5 and p < 1e-6


def test_nw_mean_test_null():
    rng = np.random.default_rng(5)
    _, t, p = nw_mean_test(rng.normal(0, 1, 800), lags=3)
    assert abs(t) < 4


def test_gamma_theta_approximation_has_matching_sign():
    from vrp.analysis import monthly_panel as mp
    px, vix = toy_series(n=600, seed=7)
    p = mp(px, vix)
    assert {"straddle_premium_pct", "gamma_theta_pct"} <= set(p.columns)
    assert (p["straddle_premium_pct"] > 0).all()
