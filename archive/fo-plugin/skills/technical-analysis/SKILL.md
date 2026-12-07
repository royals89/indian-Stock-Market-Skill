---
name: technical-analysis
description: Multi-factor technical confirmation for NSE F&O entries and exits — trend, support/resistance, breakouts/breakdowns, VWAP, EMA, RSI, MACD and volume confirmation, price-action patterns, entry and invalidation levels on the underlying. Use when the F&O bot needs directional evidence for a trade, or the user asks "is this a valid breakout", "technical view on NIFTY", "entry and stop for BANKNIFTY". Never recommends a trade on a single indicator.
---

# Technical Analysis

Consumes live-market-analysis output. Produces a directional verdict with a scored checklist.

## Directional checklist (each item PASS/FAIL/UNAVAILABLE with value)
Bullish (mirror for bearish):
1. Trend: 15-min structure higher highs/higher lows; price > EMA20 (15-min).
2. VWAP: 5-min close above futures VWAP, and VWAP not crossed against in the last 3 bars.
3. EMA stack: EMA9 > EMA20 > EMA50 on 5-min.
4. RSI(14) 5-min between 55 and 75 (momentum without exhaustion).
5. MACD line > signal and histogram rising for ≥ 2 bars.
6. Volume: breakout bar futures volume ≥ 1.5 × 20-bar average.
7. Structure: 5-min close beyond a labelled level (OR-high, previous-day high, pivot R1, swing high) by ≥ 0.1% — breakout; or retest-and-hold of that level.
8. Price action: no bearish engulfing / long upper wick (> 60% of range) on the trigger bar.

## Verdict
- BULLISH_CONFIRMED: items 1, 2, 7 PASS and at least 3 of {3, 4, 5, 6, 8} PASS, none UNAVAILABLE among 1, 2, 7.
- BEARISH_CONFIRMED: mirror.
- otherwise NEUTRAL (→ no directional BUY; range strategies only per strategy rules).
A single indicator never produces a CONFIRMED verdict.

## Levels for the risk skill (underlying prices)
- Entry trigger: the trigger-bar high (bull) / low (bear) + 1 tick.
- Invalidation: the more conservative of (last swing low/high, VWAP ∓ 0.5 × ATR(14, 5-min)).
- Underlying targets: next labelled S/R levels 1, 2, 3 in the direction of trade.
Output these as underlying levels; the risk skill converts to option premium using Δ (and Γ for T2/T3), labelled CALCULATED.

## Output
`direction, verdict, checklist[], entry_trigger, invalidation, targets_underlying[3], notes`.
