---
name: swing-trade-performance-analytics
description: Performance analytics and backtest discipline for Indian cash-equity swing strategies — per-strategy win rate, average win and loss, expectancy (₹ and R), profit factor, maximum drawdown, holding period, and results by market regime, sector and strategy, with walk-forward / out-of-sample checks, minimum-sample rules and overfitting warnings. Keeps actual (broker) and hypothetical (paper/backtest) results separate. Use for the weekly review, or when the user asks "how is my breakout strategy doing", "win rate", "expectancy", "backtest X", "which setups underperform".
---

# Swing-trade performance analytics

## Purpose
Measure whether each predefined strategy has an edge, without overstating small or biased samples.

## Required inputs
ACTUAL closed trades from `portfolio-and-trade-journal` (broker fills); HYPOTHETICAL outcomes from the signal log (paper tracking) or backtests; each trade with strategy, regime, sector, entry/exit dates, sessions held, net P&L, planned max loss.

## Data sources
Project files only (journal, signal log, backtest outputs). Candles for backtests come from Kite `historical` via the normal data-quality gate.

## Methodology
1. Build the trade list; run `python3 -I scripts/perf.py` (min_sample 30, OOS fraction 30%).
2. Report ACTUAL and HYPOTHETICAL separately; never combine.
3. Groups: strategy, regime (6 levels), sector, holding horizon (SHORT 2–5 / NORMAL 6–15 / EXTENDED 16–30 sessions) and entry type. Every group shows n and a sample-size warning (n < 10 VERY SMALL; n < min_sample INSUFFICIENT).
3a. Execution quality (v1.3, per trade when fills and candles exist): MAE and MFE (₹, per share and R) from daily high/low during the hold; entry and exit slippage (actual vs planned, ₹ and %); gap-through-stop (first session after entry that opened below the stop, extra loss vs the stop).
3b. Uncertainty: percentile bootstrap 95 % confidence intervals for expectancy and win rate (seeded, reproducible). A CI that includes 0 means no demonstrated edge.
3c. Benchmark: each trade's return vs **NIFTY 500 TRI** over the same entry–exit window (TRI series from niftyindices.com, ingested with source and date). If only the price index is available the result is labelled `PROXY: price return (not TRI)`; if neither, UNAVAILABLE. Underperforming = expectancy < 0 with n ≥ min_sample.
4. Walk-forward: earliest 70% in-sample vs latest 30% out-of-sample; flag failure or > 50% degradation.
5. Backtest protocol (when the user asks for one): next-session entry at trigger (or open if it gaps through), stop/target on daily high/low with the worst-case assumption when both hit in one candle, gap-through stops filled at the open, Zerodha delivery charges via `eq_calc.py`, slippage = half spread (≥ 0.05%), ₹10,000 sizing, liquidity filter, corporate-action-checked candles (symbols/windows RESTRICTED by `corporate-action-and-price-adjustment` are excluded and listed). Mandatory disclosures: universe is today's NIFTY 500 (survivorship bias — delisted and removed stocks missing; point-in-time constituents unavailable), look-ahead controls used, data range.
6. Research registration: record each hypothesis/parameter set in `/mnt/project-files/equity-bot/research/registry.jsonl` before testing; never edit a registered entry (append a new version with a reason).

## Output format
```
PERFORMANCE (<source>, <period>) — n | win % | avg win | avg loss | expectancy ₹ / R | PF | max DD ₹ | avg sessions | status
By strategy / regime / sector tables
Walk-forward: IS vs OOS expectancy, flag
Underperforming setups
Caveats: sample size, survivorship, costs model
```

## Evidence requirements
Every statistic shows n and the data range. "Profitable" may only be said when n ≥ min_sample, OOS expectancy > 0 and costs are included.

## Validation rules
n < min_sample → "INSUFFICIENT SAMPLE: descriptive only". Never alter registered experiments. Never tune parameters on the out-of-sample segment.

## Failure handling
Trades missing source → rejected and listed. No closed trades → "NO DATA". Backtest data fails DQ → that symbol excluded and listed.

## Examples
- 6 ACTUAL trades → stats shown with "INSUFFICIENT SAMPLE (n=6 < 30)".
- In-sample expectancy ₹+300, OOS ₹−50 → "OUT-OF-SAMPLE FAILURE".

## Validation tests
`tests/test_v13.py`: MAE/MFE, slippage, gap-through-stop, TRI and PROXY benchmark, CI, sample warnings, horizon/entry-type groups. `tests/test_v12.py`: win rate, expectancy, profit factor, drawdown, no-loss PF, insufficient sample, source separation, OOS failure flag, unknown source rejection.

## Dependencies
Upstream `portfolio-and-trade-journal`, signal log, `equity-signal-validation` (signal quality inputs). Feeds the WEEKLY report and dashboard section G.
