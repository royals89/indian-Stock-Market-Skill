---
name: live-market-analysis
description: Collects and analyses current NSE index conditions (NIFTY, BANKNIFTY, FINNIFTY) from the Kite MCP — price movement, trend, momentum, intraday support/resistance, VWAP, EMA 9/20/50, RSI, MACD, opening range breakout, volume, intraday volatility, breakout/reversal detection. Use when the F&O bot needs a market snapshot, or the user asks "how is NIFTY/BANKNIFTY moving", "market trend now", "is NIFTY breaking out". Read-only; verified data with timestamps only.
---

# Live Market Analysis

Polling snapshot analysis. Say "as of <market timestamp> IST", never "real-time".

## Inputs
Underlyings from config; current IST time; market_status from the session check.

## Data collection (Kite MCP, read-only)
1. `market` (mode=quote) for `NSE:NIFTY 50`, `NSE:NIFTY BANK`, `NSE:NIFTY FIN SERVICE`, `NSE:INDIA VIX` (one batched call). Resolve exact symbols with `market` (mode=search) on first use if a call errors.
2. Current-month index futures for each underlying (`market` (mode=search), segment NFO-FUT, nearest expiry) → `market` (mode=quote) for volume, `average_price` (VWAP), OI. Index spot has no volume; use futures for volume/VWAP and say so.
3. `market` (mode=historical): today 5-minute and 15-minute candles for spot and futures; last 60 trading days of daily candles (for EMA 50 daily context and previous-day levels). Request enough intraday history (previous 3 sessions) to warm up EMA 50 and MACD.
4. Record `timestamp` / `last_trade_time` and compute `age_sec` for every quote.

## Calculations (all CALCULATED, show formula inputs on request)
- EMA(n): α = 2/(n+1), seeded with SMA(n). On 5-minute closes: EMA 9, 20, 50.
- RSI(14) Wilder smoothing on 5-minute closes.
- MACD(12,26,9) on 5-minute closes; report line, signal, histogram and last crossover time.
- VWAP: futures `average_price` (DIRECT) — cross-check with Σ(typical price × volume)/Σvolume of today's futures 5-minute candles (CALCULATED).
- Opening range: high/low of 09:15–09:30. ORB up = 5-min close above OR-high with volume ≥ 1.2 × average 5-min futures volume so far; ORB down mirror.
- Intraday S/R: previous day high/low/close, classic pivots (P, R1, R2, S1, S2), OR-high/low, today's swing highs/lows (5-min fractal, 2 bars each side), round numbers (multiples of 100 NIFTY / 500 BANKNIFTY / 100 FINNIFTY) — label each level's origin.
- Intraday volatility: ATR(14) on 5-min; realised range today vs 10-day average daily range; VIX change.
- Trend: UP if price > VWAP and EMA9 > EMA20 > EMA50 and higher highs/lows; DOWN if mirror; else RANGE.
- Reversal flag: RSI divergence on last two swings + MACD cross against trend + VWAP reclaim/loss.

## Output (per underlying)
`spot, change%, day OHLC, VWAP, EMA9/20/50, RSI, MACD, ORB state, trend, S/R list, ATR, VIX, flags[], data_quality{age_sec, missing[]}`
If any required series is missing → set `trend = UNAVAILABLE` and list the gap; do not estimate.
