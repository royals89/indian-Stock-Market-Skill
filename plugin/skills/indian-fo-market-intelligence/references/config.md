# Bot configuration (single source of truth)

Status legend: **USER** = set by Ranjith. **PROPOSED** = default chosen by Claude, pending Ranjith's approval. Do not change any value without approval in chat; log the approval date here.

## Capital

| Key | Value | Status |
|---|---|---|
| max_buy_premium_per_trade_inr | 10000 (total premium for all lots + estimated entry charges) | USER |
| sell_strategies_naked_allowed | false | USER |
| sell_strategies_require | defined risk (spread/condor); margin & max loss stated as ADDITIONAL capital beyond the ₹10,000 BUY budget | USER |
| max_concurrent_open_research_signals | 2 | PROPOSED |
| max_new_signals_per_day | 3 | PROPOSED |
| consecutive_stop_loss_pause | after 3 consecutive observed SL hits, emit NO TRADE for the rest of the day | PROPOSED |
| daily_observed_loss_pause_inr | 3000 (sum of hypothetical max losses of signals that hit SL today) | PROPOSED |

## Instruments

| Key | Value | Status |
|---|---|---|
| index_underlyings | NIFTY, BANKNIFTY, FINNIFTY (plus MIDCPNIFTY only if user enables) | USER |
| stock_options | eligible only: in NSE F&O list today, not in F&O ban period, passes liquidity filter | USER |
| stock_watchlist | empty until user supplies one; scan none by default | PROPOSED |
| lot_size_source | Kite instruments data (`market` (mode=search)) for the exact contract, on every run. Never hardcode. | USER |
| expiry_source | Kite instruments data; nearest expiry and next expiry | USER |

Note: NSE weekly expiries currently exist only for NIFTY (BANKNIFTY / FINNIFTY are monthly since Nov 2024). Always confirm from instrument data, not from this note.

## Data quality

| Key | Value | Status |
|---|---|---|
| index_quote_max_age_sec (intraday) | 120 | PROPOSED |
| option_quote_max_age_sec (intraday) | 180 | PROPOSED |
| max_bid_ask_spread_pct_of_mid | 3% (index options), 5% (stock options) | PROPOSED |
| min_option_volume_today | 50,000 units index / 5 × lot size × 100 stock | PROPOSED |
| min_open_interest_contracts | 1,000 lots (index), 200 lots (stock) | PROPOSED |
| min_depth_qty_at_best | ≥ 2 × recommended quantity on the ask side | PROPOSED |

## Signal rules

| Key | Value | Status |
|---|---|---|
| min_risk_reward_T1 | 1:1.5 | PROPOSED |
| min_risk_reward_T2 | 1:2 | PROPOSED |
| buy_stop_loss_max_pct_of_premium | 35% | PROPOSED |
| no_new_buy_signals_after_ist | 14:45 | PROPOSED |
| no_new_signals_before_ist | 09:30 (opening range needs 15 min) | PROPOSED |
| expiry_day_option_buying | not allowed on contracts expiring today after 13:00 IST | PROPOSED |
| min_independent_confirmations | 3 (technical, options-chain, no adverse news) | PROPOSED |
| signal_validity_minutes | 45 (ENTRY not reached within → SIGNAL INVALIDATED) | PROPOSED |

## Schedule (Asia/Kolkata, Mon–Fri, trading days only)

| Run | Time IST | Status |
|---|---|---|
| Kite login reminder | 08:15 | PROPOSED |
| Pre-market report | 08:37 | USER (08:30 window; jittered) |
| Intraday scans | hourly, 09:37 → 14:37 | PROPOSED (platform minimum interval is 1 hour) |
| Post-market report | 15:47 | USER (15:30–16:30 window) |

## Charges

Fetch current rates from the official Zerodha charges page (https://zerodha.com/charges) once per day and quote them with retrieval time. If unavailable, add a conservative buffer of ₹60 per order leg labelled `ESTIMATE (charges page unavailable)`.

## Risk-free rate (for IV/Greeks)

Use the latest RBI 91-day T-bill cut-off yield from rbi.org.in with its date. If unavailable, use the RBI policy repo rate from rbi.org.in. Label as EXTERNAL with date.
