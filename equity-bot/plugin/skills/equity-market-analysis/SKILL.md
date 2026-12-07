---
name: equity-market-analysis
description: Overall Indian equity market assessment for swing research — NIFTY 50 / NIFTY 500 trend, sector index strength, market breadth (advance/decline), India VIX risk context, 6-level market regime and verified FII/DII activity, using Kite MCP quotes/candles plus official external sources. Use when the equity bot needs the market regime, or the user asks "how is the market", "which sectors are strong", "market breadth today", "is it safe to take swing trades". Read-only; never invents values.
---

# Equity market analysis

## Purpose
Decide the market regime (STRONG_BULLISH / BULLISH / SIDEWAYS / BEARISH / STRONG_BEARISH / HIGH_VOLATILITY_UNCERTAIN) and rank sectors, so the master skill can apply the regime gate and the screener can favour strong sectors.

## Required inputs
Run mode; Kite session; `nifty500.csv` (for breadth); config (`vix_caution`, `regime_gate`).

## Data sources
- Kite `market` quote: `NSE:NIFTY 50`, `NSE:NIFTY 500`, `NSE:NIFTY 100`, `NSE:INDIA VIX`, sector indices from `stock-screening-intelligence/references/sector-index-map.csv` (verified on Kite 07 Dec 2026; PROXY rows disclosed), `BSE:SENSEX` (confirm symbol via `search`).
- Kite `historical` day candles (≈ 300 sessions) for NIFTY 50 and NIFTY 500 → `indicators.py`.
- Breadth: Kite `ohlc` for the NIFTY 500 list (≤ 500 per call) → advances = last_price > ohlc.close, declines <, unchanged =.
- FII/DII: NSE FII/DII activity page (EXTERNAL); unavailable → say so.

## Methodology
1. NIFTY 50 and NIFTY 500 daily + weekly trend via `indicators.py` (EMA20/50/200, RSI, MACD, ADX, HH/HL).
2. Regime (6 levels APPROVED 07 Dec 2026; run `python3 -I scripts/regime.py` with the NIFTY 50 `indicators.py` output, VIX and breadth):
   - STRONG_BULLISH: close > EMA20 > EMA50 > EMA200, weekly UPTREND, ADX ≥ `adx_strong` (25) with +DI > −DI, A/D ≥ `ad_strong` (1.5) when breadth is available.
   - BULLISH: close > EMA50 > EMA200 and weekly not DOWNTREND (unchanged approved rule).
   - STRONG_BEARISH: close < EMA20 < EMA50 < EMA200, weekly DOWNTREND, ADX ≥ 25 with −DI > +DI.
   - BEARISH: close < EMA50 < EMA200 and weekly DOWNTREND/DOWNTREND_WEAK (unchanged approved rule).
   - SIDEWAYS: anything else (former NEUTRAL).
   - HIGH_VOLATILITY_UNCERTAIN overrides the trend regime when India VIX > `vix_high` (25), or VIX > `vix_caution` (20) and up > `vix_spike_5d_pct` (15%) in 5 sessions.
   Gate: STRONG_BULLISH / BULLISH / SIDEWAYS → BUY CANDIDATE possible after validation; BEARISH / STRONG_BEARISH → no new BUY CANDIDATE (an exceptional setup can only be WAIT FOR CONFIRMATION with explicit evidence); HIGH_VOLATILITY_UNCERTAIN → WATCHLIST only and holdings reviewed for REDUCE RISK.
3. Breadth (CALCULATED): A/D count and ratio for NIFTY 500; % of shortlisted stocks above EMA50 when available.
4. Sectors: 1D/1W/1M % change, position vs EMA20/50, RS vs NIFTY 500 (20D and 60D) from sector-index day candles; rank; leaders = top third, laggards = bottom third. Report regime change vs the previous run as an alert.
5. Risk context: India VIX level and 5-day change; flag per `vix_caution`. VIX quotes with no change/volume are flagged "verify" (seen 2026-12-07).
6. Institutional activity: only verified FII/DII figures with date and source.

## Output format
```
MARKET REGIME: STRONG_BULLISH|BULLISH|SIDEWAYS|BEARISH|STRONG_BEARISH|HIGH_VOLATILITY_UNCERTAIN  (NIFTY 50 <price> @ <ts>)
Trend table: index | daily trend | weekly trend | EMA20/50/200 | RSI | ADX
Breadth: A <n> / D <n> / U <n>  ratio <x>  (CALCULATED from <n> quotes @ <ts>)
Sector ranking table
India VIX: <value> (<change>) → risk flag
FII/DII: <values, date, source> | UNAVAILABLE
Market-risk assessment: LOW / MODERATE / HIGH with reasons
```

## Validation rules
- Every value carries source + timestamp. Breadth must state how many quotes it used.
- If NIFTY 50 data is unavailable → regime UNAVAILABLE → master returns NO TRADE.

## Error handling
Missing sector symbol → mark that sector UNAVAILABLE. Partial breadth (> 5% missing) → label PARTIAL with the count. FII/DII page blocked → UNAVAILABLE (never estimate).

## Example usage
"How is the market for swing trades?" → regime, breadth, sector ranks, VIX, risk level.

## Dependencies
Called by `indian-equity-market-intelligence` (step 4). Uses `equity-technical-analysis/scripts/indicators.py`. Feeds `stock-screening-intelligence` (sector ranks) and `equity-signal-validation` (regime).

## Validation tests
`tests/test_v12.py` (mocked indicator outputs): each of the 6 regimes, VIX override, VIX caution flag, missing EMA200 → UNAVAILABLE, BEARISH blocks new BUY.
