#!/usr/bin/env python
"""Download prices (if needed), run the analysis, write results/ and reports/.

Usage: python scripts/run_all.py [--refresh]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from vrp import data  # noqa: E402
from vrp.analysis import IN_SAMPLE_END, monthly_panel, summary  # noqa: E402
from vrp.stats import nw_mean_test  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW, RES, FIG = ROOT / "data" / "raw", ROOT / "results", ROOT / "reports" / "figures"
BLUE, ORANGE, GRAY, INK = "#2a78d6", "#eb6834", "#8a8984", "#0b0b0b"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e5e0", "axes.titlelocation": "left", "axes.titleweight": "bold"})


def sample_stats(panel, label):
    v = panel["vrp_vol_pts"]
    m, t, p = nw_mean_test(v.values, lags=3)
    hm, ht, hp = nw_mean_test(panel["hedged_pnl_pct"].values * 100, lags=3)
    return {"sample": label, "n_months": int(len(panel)), "mean_implied": float(panel["implied"].mean() * 100),
            "mean_realized": float(panel["realized"].mean() * 100), "vrp_mean_volpts": m, "vrp_t": t, "vrp_p": p,
            "hedged_mean_pct": hm, "hedged_t": ht, "hedged_p": hp,
            "share_months_vrp_positive": float((v > 0).mean())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args(argv)
    t0 = time.time()
    RES.mkdir(exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    if args.refresh or not (RAW / "spx.csv").exists():
        for name in ("spx", "vix"):
            data.fetch(name, RAW)
    spx, vix = data.load_both(RAW)
    panel = monthly_panel(spx, vix)
    panel.to_csv(RES / "monthly_panel.csv")

    ins = panel[panel.index <= IN_SAMPLE_END]
    oos = panel[panel.index > IN_SAMPLE_END]
    rows = [sample_stats(panel, "full"), sample_stats(ins, "in_sample_1990_2009"),
            sample_stats(oos, "out_of_sample_2010_2026")]
    pd.DataFrame(rows).to_csv(RES / "samples.csv", index=False)
    pnl = summary(panel)
    pnl_oos = summary(oos)
    pnl_ins = summary(ins)
    worst = panel.nsmallest(6, "hedged_pnl_pct")[["spot", "implied", "realized", "hedged_pnl_pct", "realized_ret_pct"]]
    worst.to_csv(RES / "worst_months.csv")

    # ---- validation: simulated hedge P&L vs the gamma-theta approximation ----
    corr = float(np.corrcoef(panel["hedged_pnl_pct"], panel["gamma_theta_pct"])[0, 1])
    approx_check = {"corr_hedged_vs_gamma_theta": corr,
                    "mean_hedged_pct": float(panel["hedged_pnl_pct"].mean() * 100),
                    "mean_gamma_theta_pct": float(panel["gamma_theta_pct"].mean()),
                    "mean_premium_pct": float(panel["straddle_premium_pct"].mean()),
                    "breakeven_option_spread_pct_of_premium": float(
                        panel["hedged_pnl_pct"].mean() * 100 / panel["straddle_premium_pct"].mean() * 100)}

    # ---- hedge-vol sensitivity: fixed entry VIX vs daily re-pricing ----
    fixed = monthly_panel(spx, vix, hedge_vol="entry")
    fx_m, fx_t, _ = nw_mean_test(fixed["hedged_pnl_pct"].values * 100, lags=3)
    hedge_vol_check = {"fixed_entry_vol_mean_pct": fx_m, "fixed_entry_vol_t": fx_t,
                       "fixed_entry_vol_sharpe_ann": float(fixed["hedged_pnl_pct"].mean() / fixed["hedged_pnl_pct"].std(ddof=1) * np.sqrt(12))}

    # ---- transaction-cost sensitivity (full VIX sample) ----
    cost_rows = []
    for bps, spread in [(0, 0.0), (5, 0.0), (5, 0.02), (10, 0.05), (10, 0.10)]:
        pc = monthly_panel(spx, vix, stock_cost_bps=bps, option_spread=spread)
        m, t, pv = nw_mean_test(pc["hedged_pnl_pct"].values * 100, lags=3)
        cost_rows.append({"stock_cost_bps": bps, "option_spread_pct_of_premium": spread * 100, "mean_pct": m,
                          "t": t, "sharpe_ann": float(pc["hedged_pnl_pct"].mean() / pc["hedged_pnl_pct"].std(ddof=1) * np.sqrt(12))})
    pd.DataFrame(cost_rows).to_csv(RES / "cost_sensitivity.csv", index=False)

    # ---- figures ----
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(panel.index, panel["implied"] * 100, color=ORANGE, lw=1.2, label="Implied (VIX)")
    ax.plot(panel.index, panel["realized"] * 100, color=BLUE, lw=1.2, label="Realised over next month")
    ax.set_ylabel("Annualised vol, %")
    ax.set_title("VIX vs the volatility that followed, by month")
    ax.legend(loc="upper right")
    ax.axvline(IN_SAMPLE_END, color=GRAY, ls="--", lw=1)
    fig.savefig(FIG / "fig1_implied_vs_realised.png")
    plt.close(fig)

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, gridspec_kw={"height_ratios": [1, 1.4]})
    a1.bar(panel.index, panel["vrp_vol_pts"], width=25, color=np.where(panel["vrp_vol_pts"] > 0, BLUE, ORANGE))
    a1.axhline(0, color=INK, lw=0.8)
    a1.set_ylabel("Implied − realised, vol pts")
    a1.set_title("Variance risk premium by month (blue = implied above realised)")
    cum = panel["hedged_pnl_pct"].cumsum() * 100
    a2.plot(panel.index, cum, color=INK, lw=1.2)
    a2.axhline(0, color=GRAY, lw=0.8)
    a2.set_ylabel("Cumulative hedged P&L, % of spot")
    a2.set_title("Cumulative P&L of a delta-hedged short straddle (sum of monthly results)")
    a2.axvline(IN_SAMPLE_END, color=GRAY, ls="--", lw=1)
    fig.savefig(FIG / "fig2_premium_and_hedged_pnl.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.hist(panel["hedged_pnl_pct"] * 100, bins=60, color=BLUE, alpha=0.85)
    ax.axvline(0, color=INK, lw=0.8)
    ax.axvline(pnl["mean_pct"], color=ORANGE, lw=2, label=f"Mean {pnl['mean_pct']:.2f}%")
    ax.set_xlabel("Monthly hedged P&L, % of spot")
    ax.set_ylabel("Months")
    ax.set_title(f"Monthly P&L distribution (skew {pnl['skew']:.1f})")
    ax.legend()
    fig.savefig(FIG / "fig3_pnl_distribution.png")
    plt.close(fig)

    vix_ok = vix.dropna()
    out = {"data": {"spx_start": str(spx.index[0].date()), "spx_end": str(spx.index[-1].date()),
                    "vix_start": str(vix_ok.index[0].date()), "vix_end": str(vix_ok.index[-1].date()),
                    "vix_days_missing": int(vix.isna().sum()), "n_blocks": int(len(panel))},
           "samples": rows, "validation": approx_check, "hedge_vol_check": hedge_vol_check, "costs": cost_rows, "pnl_full": pnl, "pnl_in_sample": pnl_ins, "pnl_out_of_sample": pnl_oos,
           "runtime_seconds": round(time.time() - t0, 1)}
    (RES / "summary.json").write_text(json.dumps(out, indent=2, default=float) + "\n")

    def md(df, fmt):
        cols = list(df.columns)
        lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
        for _, r in df.iterrows():
            lines.append("| " + " | ".join(fmt(c, r[c]) for c in cols) + " |")
        return "\n".join(lines)

    def f(c, v):
        if isinstance(v, str):
            return v
        if c in ("n_months", "n"):
            return f"{int(v)}"
        if "p" == c[-1] or c.endswith("_p"):
            return "<0.001" if v < 0.001 else f"{v:.3f}"
        if c.endswith("share_months_vrp_positive") or c == "share_positive":
            return f"{v:.0%}"
        if c.endswith("_t") or c == "t" or c == "skew":
            return f"{v:.2f}"
        return f"{v:.2f}"

    text = [
        "# Results (auto-generated by `scripts/run_all.py`; do not edit by hand)", "",
        f"Data: S&P 500 price index {out['data']['spx_start']} to {out['data']['spx_end']} and VIX from Yahoo Finance, "
        f"available {out['data']['vix_start']} to {out['data']['vix_end']}. Months before the VIX start are excluded, so the "
        f"analysed sample is {out['data']['n_blocks']} non-overlapping 21-trading-day months. In-sample ends "
        f"{IN_SAMPLE_END.date()}; out-of-sample after.", "",
        "## 1. Is there a variance risk premium? (implied − realised, vol points)", "",
        md(pd.DataFrame(rows)[["sample", "n_months", "mean_implied", "mean_realized", "vrp_mean_volpts", "vrp_t", "vrp_p",
                               "share_months_vrp_positive"]], f), "",
        "## 2. Does a delta-hedged short straddle earn it? (monthly P&L, % of spot)", "",
        md(pd.DataFrame(rows)[["sample", "hedged_mean_pct", "hedged_t", "hedged_p"]], f), "",
        "Performance summary (monthly P&L, % of spot):", "",
        "| sample | mean | sd | Sharpe (ann.) | skew | worst month | best month | share of months positive |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for label, s in [("full", pnl), ("in-sample", pnl_ins), ("out-of-sample", pnl_oos)]:
        text.append(f"| {label} | {s['mean_pct']:.2f} | {s['sd_pct']:.2f} | {s['sharpe_ann']:.2f} | {s['skew']:.2f} | "
                    f"{s['min_pct']:.2f} | {s['max_pct']:.2f} | {s['share_positive']:.0%} |")
    text += ["", "## 3. Worst months for the hedged short straddle", "",
             "| month | spot | implied | realised | hedged P&L % | S&P return over the month % |", "|---|---|---|---|---|---|"]
    for d, r in worst.iterrows():
        text.append(f"| {d.date()} | {r['spot']:.0f} | {r['implied']:.1%} | {r['realized']:.1%} | "
                    f"{r['hedged_pnl_pct'] * 100:.2f} | {r['realized_ret_pct']:.2f} |")
    text += ["", "## 4. Validation: simulated hedge P&L vs the gamma-theta approximation", "",
             f"Correlation between the two monthly series: {corr:.2f}. Mean simulated {approx_check['mean_hedged_pct']:.2f}% vs "
             f"approximation {approx_check['mean_gamma_theta_pct']:.2f}% of spot per month. Mean straddle premium "
             f"{approx_check['mean_premium_pct']:.2f}% of spot, so the strategy breaks even at an option bid-ask of about "
             f"{approx_check['breakeven_option_spread_pct_of_premium']:.0f}% of premium.", "",
             f"Hedge re-priced daily with VIX (main case). If instead the hedge keeps the entry VIX all month, mean P&L is "
             f"{fx_m:.2f}% (t = {fx_t:.2f}), Sharpe {hedge_vol_check['fixed_entry_vol_sharpe_ann']:.2f}.", "",
             "## 5. Transaction-cost sensitivity (full VIX sample)", "",
             "| stock hedge cost (bps) | option spread (% of premium) | mean monthly P&L % | t | Sharpe (ann.) |", "|---|---|---|---|---|"]
    for r_ in cost_rows:
        text.append(f"| {r_['stock_cost_bps']} | {r_['option_spread_pct_of_premium']:.0f} | {r_['mean_pct']:.2f} | "
                    f"{r_['t']:.2f} | {r_['sharpe_ann']:.2f} |")
    text += ["", f"_Runtime: {out['runtime_seconds']} s._"]
    (ROOT / "reports" / "RESULTS.md").write_text("\n".join(text) + "\n")
    print("\n".join(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
