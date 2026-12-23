# Volatility Risk Premium: VIX-Based Synthetic Delta-Hedged Straddles

Options markets price in more volatility than the S&P 500 goes on to deliver. This project asks whether a trader who sells that volatility, and hedges the stock exposure daily, actually keeps the difference. It uses free data (S&P 500 and VIX, 1990–2026), with an out-of-sample period and checks for trading costs.

**Short answer:** the implied-versus-realized volatility gap is positive in this sample, and a **synthetically priced** delta-hedged straddle has positive modeled P&L. Rare large crash losses matter. VIX is not an observed ATM option quote, and no actual historical option fills or bid–ask data enter this study; the P&L is not evidence that the reported returns were attainable.

| | In-sample 1990–2009 | Out-of-sample 2010–2026 |
|---|---|---|
| Implied minus realised volatility (vol points) | 4.4, t = 10.1 | 3.6, t = 6.5 |
| Monthly hedged P&L, % of spot | 1.06, t = 11.5 | 0.88, t = 10.3 |
| Annualised Sharpe ratio | 3.0 | 2.7 |
| Skew of monthly P&L | −1.8 | −1.4 |
| Worst month | −8.5% (Sep 2008) | −5.0% (Feb 2020) |

Full tables are in [`reports/RESULTS.md`](reports/RESULTS.md). Machine-readable outputs are in [`results/`](results/).

**Treat the synthetic P&L Sharpe ratio with caution.** It is high because the strategy loses rarely and by moderate amounts, then loses a lot in crashes. The skew (about −1.5) is the number to look at. Section 4 below shows how much of the result is left after costs.

---

## 1. Question and hypotheses

- **H1 (premium exists):** the VIX, a 30-day implied volatility, exceeds the volatility the S&P 500 actually realises over the following month.
- **H2 (the premium is earned by hedging):** a short at-the-money straddle, sold at the VIX and delta-hedged daily, has positive mean P&L after the hedging error.
- **H3 (it survives costs):** the mean stays positive after realistic transaction costs.

The in-sample/out-of-sample split (end of 2009) was fixed before the analysis. Nothing was tuned on the out-of-sample period.

## 2. Data

| Series | Source | Coverage |
|---|---|---|
| S&P 500 price index (^GSPC) | Yahoo Finance chart API | 1927-12-30 to 2026-12-18 |
| VIX (^VIX) | Yahoo Finance chart API | 1990-01-02 to 2026-12-18 (331 gaps, skipped) |

The analysis uses 442 non-overlapping 21-trading-day months from 1990 onward. The S&P 500 series starts in 1927, but the VIX does not start until 1990, so earlier months have no implied volatility.

**Limitations of the data:**
- Yahoo's chart API is an unofficial feed. It is not point-in-time and could change without notice. The downloaded files are hashed in [`data/MANIFEST.json`](data/MANIFEST.json), and tests fail if they change.
- The S&P 500 is a **price** index, so dividends are ignored. This slightly understates the long stock hedge, which earns dividends.
- The interest rate is set to zero. Over a month this affects results by a small amount.
- The VIX is a model-free index built from many options, not the price of one at-the-money straddle. The strategy assumes the straddle trades at VIX.

## 3. Method

**Monthly blocks.** Each block starts on day *i* and runs 21 trading days.
- Implied volatility = VIX on day *i*.
- Realised volatility = the annualised volatility of daily log returns over the following 21 days.
- Variance risk premium = implied minus realised (vol points).

Only information available on day *i* is used to set the position. The realised volatility is computed strictly after that date. A test checks that changing prices before a block leaves its realised volatility unchanged.

**The hedged short straddle.** On day *i*, sell one at-the-money straddle (call + put, strike = spot) priced at the VIX, with 21 days to expiry. Each day at the close, rebalance the stock position to the straddle's delta, re-priced with that day's VIX. At expiry, sell the stock and pay the straddle's intrinsic value. P&L is in percent of spot.

**Statistics.** Newey–West standard errors (3 lags) on the monthly series. The blocks don't overlap, so autocorrelation should be small.

**Validation.** Two checks:
1. The simulated hedge P&L should match the textbook gamma-theta approximation, ½·Γ·S²·(σᵢ² − σᵣ²)·T. Correlation: 0.62. Means: 0.98% simulated vs 0.56% approximated.
2. The simulator's sign and size tests: if realised volatility equals implied, mean P&L is zero; if realised is lower, P&L is positive; if higher, negative. These are unit tests with simulated paths.

## 4. Results

### H1: the premium exists

![Implied vs realised](reports/figures/fig1_implied_vs_realised.png)

Implied volatility averages 19.4% and realised volatility 15.3%, a gap of 4.0 vol points (t = 11.6). Implied exceeds realised in 86% of months. The gap holds in both samples.

### H2: the hedged position earns it

![Premium and hedged P&L](reports/figures/fig2_premium_and_hedged_pnl.png)

The hedged short straddle earns 0.98% of spot per month on average (t = 15.3). Results are similar in both samples: 1.06% in-sample, 0.88% out-of-sample.

The P&L distribution is negatively skewed.

![P&L distribution](reports/figures/fig3_pnl_distribution.png)

The worst months are concentrated in crashes and volatility spikes:

| Month | S&P 500 return over the month | Hedged P&L |
|---|---|---|
| Sep 2008 | −16.3% | −8.5% |
| Feb 2020 | −31.7% | −5.0% |
| Mar 2025 | −3.3% | −3.7% |

The February 2020 fall (−31.7%) was the largest one-month decline in the analysed period since 1990. The delta hedge absorbed most of the directional loss, and the remaining loss is the gamma cost of realised volatility (87%) exceeding implied (16%).

### H3: costs

| Stock hedge cost | Option bid-ask (% of premium) | Mean monthly P&L | t | Sharpe (ann.) |
|---|---|---|---|---|
| none | none | 0.98% | 15.3 | 2.9 |
| 5 bps | none | 0.86% | 13.3 | 2.5 |
| 5 bps | 2% | 0.77% | 12.0 | 2.3 |
| 10 bps | 5% | 0.51% | 8.0 | 1.5 |
| 10 bps | 10% | 0.29% | 4.5 | 0.9 |

The strategy breaks even at an option bid-ask of about 22% of the premium. Real at-the-money index options trade much tighter than that, so the premium is still there after realistic costs. Costs of 10 bps on stock and 10% on options roughly cut the result by two-thirds, which shows the edge is sensitive to execution.

A further sensitivity: keeping the hedge at the entry VIX for the whole month instead of re-pricing daily gives 0.94%, so the result doesn't depend on that choice.

## 5. What this does not show

- **Not a tradable strategy as written.** There is no capital model, margin, or fee schedule. A real program would also face capacity limits and margin calls in crashes.
- **Index options, not VIX.** VIX is a model-free index. A real straddle carries skew, and the bid-ask on at-the-money index options is wider in stressed markets, exactly when the losses happen.
- **Price index, zero rates.** Both bias results by small amounts; dividends would slightly raise the stock-hedge return.
- **Crash risk is under-sampled.** Two severe crashes (2008, 2020) dominate the left tail. The Sharpe ratio depends heavily on them.
- **Out-of-sample is not truly blind.** The variance risk premium is well known in the literature, so 2010–2026 results are partly known in advance.

## Reproduce

```bash
git clone https://github.com/luke-ledva/volatility-risk-premium.git
cd volatility-risk-premium
make setup     # virtualenv + pinned dependencies
make test      # tests; price-data tests skip if data/raw is absent
make results   # downloads prices (first run), writes results/ and reports/
```

## Layout

```
src/vrp/
  data.py        Price download (Yahoo chart API), SHA-256 manifest, loaders
  pricing.py     Black-Scholes prices, Greeks, straddle
  hedging.py     Self-financing delta-hedged short straddle simulator
  analysis.py    Non-overlapping monthly panel and validation columns
  stats.py       Newey–West mean test
scripts/run_all.py  Every table and figure -> results/, reports/
tests/              Unit tests: pricing identities, hedging sign tests, data checks
```

**What the tests check:**
- Black-Scholes matches a textbook value; put–call parity; Delta and gamma match finite differences.
- The hedge breaks even when realised volatility equals implied, and makes money or loses money in the right direction otherwise.
- Option spread costs are charged exactly.
- Monthly blocks use only information available at their start.
- The downloaded data matches the recorded hashes.

## References

- Carr, P. & Wu, L. (2009). Variance risk premiums. *Review of Financial Studies*.
- Bakshi, G. & Kapadia, N. (2003). Delta-hedged gains and the negative market volatility risk premium. *Review of Financial Studies*.
- Black, F. & Scholes, M. (1973). The pricing of options and corporate liabilities. *Journal of Political Economy*.
- Newey, W. & West, K. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*.

Code: MIT License.
