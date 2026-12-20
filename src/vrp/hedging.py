"""Delta-hedged short straddle, simulated on a given price path.

Position: sell one at-the-money straddle at inception (strike = spot), at the
implied volatility given by VIX. Hedge: rebalance the stock to the straddle's
delta at every daily close using the same implied volatility. Cash is
self-financing. At expiry the stock is sold and the straddle is settled at its
intrinsic payoff. P&L is returned as a fraction of the initial spot, with r = 0.
"""
from __future__ import annotations

import numpy as np

from .pricing import straddle_delta, straddle_price


def hedged_short_straddle(path, sigma: float, r: float = 0.0, stock_cost_bps: float = 0.0,
                          option_spread: float = 0.0, sigma_path=None) -> float:
    """stock_cost_bps: cost per unit of stock traded, in basis points of notional.
    option_spread: fraction of the premium lost to the bid-ask when the straddle is sold.
    sigma_path: optional daily implied vols (length n+1). If given, the hedge delta on
    day j uses sigma_path[j] (re-pricing with the current VIX); the premium always uses sigma."""
    path = np.asarray(path, float)
    n = len(path) - 1                      # trading days to expiry
    T = n / 252.0
    S0, K = path[0], path[0]
    premium = straddle_price(S0, K, T, r, sigma)
    sig = (lambda j: sigma) if sigma_path is None else (lambda j: float(sigma_path[j]))
    d = straddle_delta(S0, K, T, r, sig(0))
    k = stock_cost_bps / 1e4
    cash = premium * (1 - option_spread) - d * S0 * (1 + k)  # receive premium, buy d shares
    for j in range(1, n):
        tau = (n - j) / 252.0
        d_new = straddle_delta(path[j], K, tau, r, sig(j))
        cash -= (d_new - d) * path[j] * (1 + k * np.sign(d_new - d))  # rebalance at the day-j close
        d = d_new
    payoff = abs(path[-1] - K)             # short straddle pays |S_T - K|
    pnl = cash + d * path[-1] - payoff
    return float(pnl / S0)
