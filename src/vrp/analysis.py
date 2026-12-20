"""Non-overlapping monthly panel (21 trading days per block).

For each block starting on day i:
* implied vol   = VIX_i / 100 (30-day, annualised; used for the 21-day option)
* realised vol  = sqrt(252/21 * sum of squared daily log returns over days i+1..i+21)
* variance risk premium (vol points) = implied - realised
* hedged short-straddle P&L = hedged_short_straddle over the same 21 days
Uses only information known at day i for the premium and the hedge; the
realised quantities are computed strictly after day i.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .hedging import hedged_short_straddle
from .pricing import gamma, straddle_price

BLOCK = 21
IN_SAMPLE_END = pd.Timestamp("2009-12-31")  # pre-specified split


def monthly_panel(spx: pd.Series, vix: pd.Series, block: int = BLOCK, stock_cost_bps: float = 0.0,
                  option_spread: float = 0.0, hedge_vol: str = "daily") -> pd.DataFrame:
    """hedge_vol: 'daily' re-prices the hedge each day with that day's VIX (main case);
    'entry' keeps the hedge at the entry VIX for the whole month (sensitivity)."""
    px = spx.values
    logret = np.diff(np.log(px), prepend=np.nan)
    rows = []
    for i in range(0, len(px) - block, block):
        date = spx.index[i]
        iv_index = vix.iloc[i]
        if np.isnan(iv_index):
            continue
        fwd = logret[i + 1 : i + block + 1]
        rv = np.sqrt(252.0 / block * np.sum(fwd ** 2))
        path = px[i : i + block + 1]
        vix_path = pd.Series(vix.values[i : i + block + 1] / 100.0).ffill().bfill().values
        sigma_path = vix_path if hedge_vol == "daily" else None
        rows.append({
            "date": date, "spot": px[i], "implied": iv_index / 100.0, "realized": rv,
            "vrp_vol_pts": (iv_index / 100.0 - rv) * 100.0,
            "hedged_pnl_pct": hedged_short_straddle(path, iv_index / 100.0, 0.0, stock_cost_bps, option_spread,
                                                    sigma_path=sigma_path),
            "straddle_premium_pct": straddle_price(px[i], px[i], block / 252.0, 0.0, iv_index / 100.0) / px[i] * 100.0,
            "gamma_theta_pct": 0.5 * gamma(px[i], px[i], block / 252.0, 0.0, iv_index / 100.0) * px[i] ** 2
            * (block / 252.0) * ((iv_index / 100.0) ** 2 - rv ** 2) / px[i] * 2 * 100.0,
            "realized_ret_pct": (px[i + block] / px[i] - 1) * 100.0,
        })
    return pd.DataFrame(rows).set_index("date")


def summary(panel: pd.DataFrame) -> dict:
    p = panel["hedged_pnl_pct"] * 100.0
    return {
        "n": int(len(p)), "mean_pct": float(p.mean()), "sd_pct": float(p.std(ddof=1)),
        "sharpe_ann": float(p.mean() / p.std(ddof=1) * np.sqrt(12)),
        "skew": float(p.skew()), "min_pct": float(p.min()), "max_pct": float(p.max()),
        "share_positive": float((p > 0).mean()),
    }
