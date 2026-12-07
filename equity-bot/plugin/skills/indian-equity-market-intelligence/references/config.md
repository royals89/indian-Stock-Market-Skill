# Configuration (v1.1, 2026-12-07)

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
| `regime_gate` | NIFTY 50 regime BEARISH → no new BUY (WATCHLIST only) |
| `vix_caution` | India VIX > 20 → caution flag in report; > 25 → WATCHLIST only |
| `deep_analysis_limit` | Up to 8 shortlisted stocks get full multi-timeframe analysis per run |
| `screen_top_n` | Top 25 from screening stage A go to stage B |

## Data freshness (APPROVED 07 Dec 2026)
- Market hours: quote `timestamp` age ≤ 120 s, `last_trade_time` today.
- Post-market signals: latest daily candle dated today (IST) and run after 15:30; candle close within 0.5% of quote `last_price` (closing price may differ slightly from LTP until the close is published).
- Fundamentals: latest reported quarter; > 120 days since quarter end without new results → flag STALE.
- News: published within 7 days for "current" items; older items are context only.
