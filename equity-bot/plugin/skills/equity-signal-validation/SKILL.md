---
name: equity-signal-validation
description: Independent 14-point validation gate for every Indian cash-equity swing recommendation before release — correct NSE/BSE equity instrument, valid session, verified current price, data timestamp/freshness, liquidity, weekly trend, daily setup, technical evidence, fundamental and news checks, entry/stop consistency, targets and risk/reward, Rs 10,000 allocation, whole-share quantity, event and overnight risk. Use whenever the equity bot is about to publish a BUY CANDIDATE, WAIT FOR CONFIRMATION, WATCHLIST or EXIT REVIEW label, or the user asks "validate this swing trade", "is this setup valid". Any critical failure returns NO TRADE with reasons. Strategy statistics and backtests belong to swing-trade-performance-analytics.
---

# Equity signal validation

## Purpose
Re-check every candidate independently of the analysis that produced it. Re-derive numbers from raw data where possible; do not trust upstream summaries.

## Required inputs
Draft signal (all fields), raw Kite quote and candle metadata, outputs of all upstream skills, config, signal log.

## Data sources
Fresh Kite `quote` and `search` get_by_id for the symbol (re-fetched here), `eq_calc.py` re-run, upstream outputs.

## Methodology
Re-fetch quote and instrument data, re-run `eq_calc.py`, then evaluate the 14 checks below in order and record evidence for each.

### The 14 checks (all CRITICAL for BUY)
| # | Check | Pass rule |
|---|---|---|
| 1 | Instrument | `search` get_by_id returns instrument_type EQ, segment NSE/BSE, series EQ (or BSE equity), active; not F&O/ETF/REIT/SME |
| 2 | Session | market_status verified (not UNVERIFIED); BUY only from a completed daily candle (POST_MARKET or ON_DEMAND after close) |
| 3 | Current price | quote last_price present; matches the price in the signal within 0.5% |
| 4 | Timestamp/freshness | per config freshness rules; candle date = today's session (post-market) |
| 5 | Liquidity | median TV20 ≥ threshold, price ≥ min_price, spread rule (market hours), not at circuit |
| 6 | Weekly trend | UPTREND or UPTREND_WEAK (SIDEWAYS allowed only for strategy 5) |
| 7 | Daily setup | exact match of a predefined strategy 1–6 with listed passing conditions |
| 8 | Technical evidence | ≥ 3 independent confirmations (trend, momentum, volume, structure) — no single-indicator signals |
| 9 | Fundamentals & news | grade not RED_FLAG/UNAVAILABLE; no negative CONFIRMED news unaddressed |
| 10 | Entry/SL consistency | SL < entry range low; SL at a stated structure level; SL distance ≤ max_sl_pct; entry range ≤ 1×ATR wide |
| 11 | Targets & R:R | T1 < T2 < T3 above entry, each with basis; net R:R T1 ≥ min_rr_t1, T2 ≥ min_rr_t2 (re-run eq_calc) |
| 12 | Allocation | outlay (investment + buy charges) ≤ ₹10,000 |
| 13 | Whole shares | integer qty ≥ 1 equal to eq_calc output |
| 14 | Event/overnight risk | no results/ex-date within blackout; regime gate passed; VIX rule; gap risk stated; no duplicate open position |

Label mapping (8 research labels APPROVED 07 Dec 2026):
| Label | Rule |
|---|---|
| BUY CANDIDATE | 14/14 pass (replaces "BUY") |
| WAIT FOR CONFIRMATION | setup matched and data checks 1, 3, 4, 5 pass, but the confirming daily close/trigger is pending (check 2 or 7), or an exceptional setup in a BEARISH regime |
| WATCHLIST | data checks pass; one or more of 6–11 fail but the setup may form; trigger listed |
| AVOID | fundamentals RED_FLAG, confirmed negative news, breakdown (strategy 7), suspicious price/volume or illiquid |
| NO TRADE | default; any data check fails or nothing matches |
| HOLD / MONITOR, REDUCE RISK REVIEW REQUIRED, EXIT REVIEW REQUIRED | holdings only; need checks 1, 3, 4 (EXIT REVIEW replaces "EXIT note") |
Signal quality fields recorded for later analytics: strategy, regime, sector, checks passed, evidence grade (A = ≥ 4 independent confirmations, B = 3, C = fewer → cannot be BUY CANDIDATE).

## Output format
```
VALIDATION <signal_id>: BUY CANDIDATE 14/14 | <label> (failed: …) | evidence grade A/B/C
# | check | PASS/FAIL | evidence (value, source, timestamp)
```

## Validation rules
Any FAIL on a critical check → NO TRADE with the failed checks listed. Missing data counts as FAIL. The validator never edits levels to make a check pass.

## Error handling
Cannot re-fetch quote → checks 3/4 FAIL → NO TRADE. eq_calc error → checks 11–13 FAIL.

## Example usage
"Validate: BUY NSE:XYZ entry 412.5 SL 389 T 450/480/515" → 14-row table and verdict.

## Dependencies
Last gate before output; consumes all other specialist skills; reports to `indian-equity-market-intelligence`.

## Validation tests
`tests/test_equity_calc.py` (freshness, allocation, whole shares, R:R) and `tests/test_v12.py` (label mapping).
