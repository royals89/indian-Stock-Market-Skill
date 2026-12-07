---
name: equity-technical-analysis
description: Multi-timeframe swing technical analysis for Indian cash equities from Kite daily candles — monthly, weekly and daily trend (4-hour optional, low reliability), EMA 20/50/200, RSI, MACD, ADX, volume, support/resistance, breakout/breakdown, pullback/retest, HH/HL vs LH/LL — producing trend, matched predefined setup, entry zone, stop-loss, targets and invalidation. Use when the equity bot analyses a shortlisted stock, or the user asks "technical view on X", "is X breaking out", "entry and stop for X swing". Never produces intraday signals.
---

# Equity technical analysis

## Purpose
Confirm or reject a predefined swing setup (master `references/strategy-rules.md`) with multi-timeframe evidence and produce structure-based levels.

## Required inputs
Symbol (`NSE:XYZ` or `BSE:XYZ`) and `instrument_token` (from `search` get_by_id); ≥ 250 daily candles (≈ 400 calendar days) from Kite `historical` interval `day`; benchmark NIFTY 500 day candles; current `quote` (last_price, timestamp).

## Data sources
Kite `historical` (day; optional 60minute), Kite `quote`. Everything else CALCULATED by `scripts/indicators.py`.

## Methodology
1. Write candles verbatim to JSON; run `python3 -I scripts/indicators.py < in.json`. Check `status`=OK and `last_close_vs_quote_diff_pct` within ±0.5% (post-market) — else technicals UNAVAILABLE.
2. Timeframes:
   - Monthly (resampled, ~12–14 bars): direction of last 6 monthly closes and HH/HL; EMAs usually UNAVAILABLE — say so.
   - Weekly (resampled): trend label, EMA20/50, RSI, MACD, structure. **Weekly confirms direction.**
   - Daily: trend, EMA20/50/200, RSI14, MACD(12,26,9), ADX14/±DI, ATR14, volume ratio, swing pivots. **Daily defines the setup.**
   - 4-hour: optional; aggregate 60-minute bars only if complete sessions are returned; label LOW reliability; never a gate.
3. Levels: support = recent swing lows, prior breakout levels, EMA50/EMA200; resistance = swing highs, prior 20D/52W highs. Cluster levels within 1×ATR.
4. Match strategies 1–7 in order using the exact conditions. Report which conditions passed/failed.
5. Levels for a BUY match:
   - Entry trigger / range: per strategy (e.g. above setup-candle high; range = trigger to trigger + 0.5×ATR).
   - Stop-loss: structure level − `sl_buffer_atr`×ATR. Never moved to fit budget or R:R.
   - Targets: chart levels first, R-multiples only if no overhead level (labelled).
   - Invalidation: e.g. daily close below the stop structure, or entry not triggered within validity.
6. No intraday signals; 60-minute data may be used only to judge whether a level was touched (tracking).

## Output format
```
<SYMBOL> TECHNICALS (CALCULATED from Kite day candles to <date>, <n> bars)
Monthly: <dir/structure> | Weekly: <trend> | Daily: <trend>
EMA20/50/200 | RSI | MACD/signal/hist | ADX +DI −DI | ATR | Vol ratio
Structure: HH/HL | Supports: ... | Resistances: ...
Setup: <strategy #/name> MATCH | NO MATCH (failed conditions)
Entry trigger/range | Stop (basis) | T1/T2/T3 (basis) | Invalidation
```

## Validation rules
Weekly DOWNTREND → no BUY. A single indicator never confirms a setup. Missing EMA200 → state UNAVAILABLE and the stock cannot use strategies 3–4 (they need EMA200).

## Error handling
Fewer than 60 bars → INSUFFICIENT_HISTORY (new listings) → no BUY. Script REJECT_DATA → re-fetch once; fails again → UNAVAILABLE. Quote/candle mismatch → UNAVAILABLE.

## Example usage
"Technical view on NSE:TATASTEEL for a swing" → three-timeframe table, setup match, levels.

## Dependencies
Upstream `stock-screening-intelligence`; downstream `equity-risk-management` (entry/SL/targets) and `equity-signal-validation`. Uses master `references/strategy-rules.md`.
