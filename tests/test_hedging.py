import numpy as np
import pytest

from vrp.hedging import hedged_short_straddle


def gbm_paths(n_paths, sigma, days=21, seed=0, s0=100.0):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n_paths, days))
    log_inc = -0.5 * sigma ** 2 / 252 + sigma / np.sqrt(252) * z  # zero drift in the price (r = 0)
    return s0 * np.exp(np.concatenate([np.zeros((n_paths, 1)), np.cumsum(log_inc, axis=1)], axis=1))


def test_no_move_no_hedge_loss():
    # Flat path: the straddle expires worthless, the premium is kept less hedge drag.
    path = np.full((1, 22), 100.0)
    pnl = hedged_short_straddle(path[0], 0.2)
    assert pnl > 0 and pnl < 0.05


def test_break_even_when_realised_equals_implied():
    paths = gbm_paths(6000, 0.20, seed=1)
    pnl = np.array([hedged_short_straddle(p, 0.20) for p in paths])
    se = pnl.std(ddof=1) / np.sqrt(len(pnl))
    assert abs(pnl.mean()) < 3 * se


def test_short_vol_earns_when_realised_below_implied():
    paths = gbm_paths(6000, 0.12, seed=2)
    pnl = np.array([hedged_short_straddle(p, 0.20) for p in paths])
    se = pnl.std(ddof=1) / np.sqrt(len(pnl))
    assert pnl.mean() > 4 * se


def test_short_vol_loses_when_realised_above_implied():
    paths = gbm_paths(6000, 0.30, seed=3)
    pnl = np.array([hedged_short_straddle(p, 0.20) for p in paths])
    se = pnl.std(ddof=1) / np.sqrt(len(pnl))
    assert pnl.mean() < -4 * se


def test_costs_reduce_pnl_and_option_spread_is_exact():
    path = gbm_paths(1, 0.2, seed=9)[0]
    base = hedged_short_straddle(path, 0.2)
    from vrp.pricing import straddle_price
    prem_pct = straddle_price(path[0], path[0], 21 / 252, 0.0, 0.2) / path[0]
    spread = hedged_short_straddle(path, 0.2, option_spread=0.05)
    assert base - spread == pytest.approx(0.05 * prem_pct, rel=1e-9)
    assert hedged_short_straddle(path, 0.2, stock_cost_bps=10) < base
