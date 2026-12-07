# Configuration (v1.2, 2026-12-07)

Status key: **APPROVED** = set or approved by the user. All values below were APPROVED by the user on 07 Dec 2026. Changing any value needs the user's written approval.

## Scope (APPROVED)
- Instruments: listed Indian cash equities on NSE/BSE, series EQ (BSE groups A/B and liquid others). Exclude REIT/InvIT (NSE series RR/IV), ETFs, SME (SM/ST), bonds, F&O.
- Style: swing only. Horizons: short 2–5, normal 5–15, extended 15–30 trading sessions (research horizons, not guarantees).
- Long only. Bearish = WATCHLIST or EXIT/risk warning. No short selling.
- Timezone Asia/Kolkata.

## Capital (APPROVED)
- `max_allocation_per_trade`: Rs 10,000 total purchase value per trade, including buy-side charges.
- Quantity = FLOOR((10,000 − charges_buffer) / entry); whole shares; then verify qty×entry + buy charges ≤ 10,000.
- `charges_buffer` = estimated round-trip delivery charges on Rs 10,000 (≈ Rs 38; computed by `eq_calc.py`).
- No separate risk-per-trade % (not configured by the user). The Rs 10,000 is allocation, not acceptable loss.

## Charges model (EXTERNAL, zerodha.com/charges, retrieved 2026-12-07)
Delivery, retail: brokerage 0; STT 0.1% buy & sell; exchange txn NSE 0.00307%, BSE 0.00375%; SEBI Rs 10/crore; stamp 0.015% buy; GST 18% on (brokerage + SEBI + txn); DP Rs 15.34 per scrip on sell. Estimates only; contract note is authoritative.

## Risk and quality thresholds (APPROVED 07 Dec 2026)
| Key | Value |
|---|---|
| `min_price` | Rs 50 |
| `min_median_traded_value_20d` | Rs 20 crore/day (NSE) |
| `max_spread_pct` (market hours quote) | 0.15% of mid |
| `max_sl_pct` | 10% below entry (reject if structure stop is further; never widen) |
| `sl_buffer_atr` | 0.5 × ATR14(daily) below the structure level |
| `min_rr_t1_net` / `min_rr_t2_net` | 1.2 / 2.0 (net of charges, vs maximum planned loss) |
| `results_blackout_sessions` | No BUY if board meeting for results is within the next 5 trading sessions |
| `max_open_research_positions` | 5 |
| `max_per_sector` | 2 |
| `signal_entry_validity` | 3 trading sessions after signal date |
| `max_gap_up_pct_at_entry` | entry void if open > entry range top by more than 2% |
| `regime_gate` | regime BEARISH or STRONG_BEARISH → no new BUY CANDIDATE (exceptional setup → WAIT FOR CONFIRMATION only); HIGH_VOLATILITY_UNCERTAIN → WATCHLIST only |
| `vix_caution` / `vix_high` | India VIX > 20 → caution flag; > 25 → HIGH_VOLATILITY_UNCERTAIN regime (WATCHLIST only) |
| `deep_analysis_limit` | Up to 8 shortlisted stocks get full multi-timeframe analysis per run |
| `screen_top_n` | Top 25 from screening stage A go to stage B |
| `backfill_per_run` | 40 symbols of history backfilled per POST_MARKET run until the EOD panel covers all 500 |
| `liquidity_max_age_days` | 10 calendar days |

## Data freshness (APPROVED 07 Dec 2026)
- Market hours: quote `timestamp` age ≤ 120 s, `last_trade_time` today.
- Post-market signals: latest daily candle dated today (IST) and run after 15:30; candle close within 0.5% of quote `last_price` (closing price may differ slightly from LTP until the close is published).
- Fundamentals: latest reported quarter; > 120 days since quarter end without new results → flag STALE.
- News: published within 7 days for "current" items; older items are context only.

## Added in v1.2 (APPROVED 07 Dec 2026: 6-level regime, 8 labels, full-universe screen, read-only portfolio monitor)
| Key | Value | Note |
|---|---|---|
| `regime_levels` | STRONG_BULLISH, BULLISH, SIDEWAYS, BEARISH, STRONG_BEARISH, HIGH_VOLATILITY_UNCERTAIN | `equity-market-analysis/scripts/regime.py` |
| `adx_strong` | 25 | strong trend threshold (configurable research threshold) |
| `ad_strong` | 1.5 | NIFTY 500 advance/decline ratio for STRONG_BULLISH |
| `vix_spike_5d_pct` | 15 | VIX > 20 and up >15% in 5 sessions → HIGH_VOLATILITY_UNCERTAIN |
| `labels` | 8 research labels | mapping in `equity-signal-validation` |
| `screen_score` | 0.4·pct(RS20) + 0.4·pct(RS60) + 10·close-in-range + 10 sector top third − 15 liquidity unverified | `screen_universe.py` |
| `holding_near_stop` | within 1×ATR14 or 2% of AI stop → REDUCE RISK REVIEW REQUIRED | journal.py |
| `broker_sync_max_age_s` | 900 | reconcile.py |
| `perf_min_sample` | 30 trades | below → INSUFFICIENT SAMPLE |
| `perf_oos_fraction` | 0.30 | walk-forward split |
| `dq_jump_pct` | 25 | unexplained open gap → DQ_FAIL |
Thresholds marked "research threshold" are configurable filters awaiting validation, not market rules. The ₹50 price, ₹20 cr liquidity, 0.15% spread and 10% stop limits remain configurable filters awaiting validation by `swing-trade-performance-analytics`.
Results blackout decision (explicit): keep 5 trading sessions — no new BUY CANDIDATE if a results board meeting falls within the next 5 sessions; holdings with results inside 5 sessions get REDUCE RISK REVIEW REQUIRED (review, not an instruction).
