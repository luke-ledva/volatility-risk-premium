"""Newey-West mean test (HAC standard error for a sample mean)."""
from __future__ import annotations

import numpy as np
from scipy import stats as sps


def nw_mean_test(x, lags: int = 3):
    """Return (mean, t_stat, p_value) for H0: E[x] = 0 with Bartlett-weighted HAC variance."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    n = len(x)
    u = x - x.mean()
    gamma0 = u @ u / n
    lrv = gamma0
    for k in range(1, lags + 1):
        gk = u[k:] @ u[:-k] / n
        lrv += 2 * (1 - k / (lags + 1)) * gk
    se = np.sqrt(lrv / n)
    t = x.mean() / se
    p = 2 * sps.t.sf(abs(t), df=n - 1)
    return float(x.mean()), float(t), float(p)
