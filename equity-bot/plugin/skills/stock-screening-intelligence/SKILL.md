---
name: stock-screening-intelligence
description: Screens liquid NSE/BSE cash-equity stocks (NIFTY 50, Next 50, 100, 500 and named liquid stocks) for swing candidates — breakouts, pullbacks in uptrends, relative-strength leaders, trend continuation, unusual volume and sector strength — and excludes illiquid or unsuitable stocks. Use when the equity bot needs a shortlist, or the user asks "find swing stocks", "breakout stocks today", "strong stocks in IT", "screen NIFTY 500". Output is a ranked research watchlist with evidence. Never invents screening results.
---

# Stock screening intelligence

## Purpose
Turn the universe into a small, ranked, evidence-backed shortlist for deep analysis.

## Required inputs
`references/nifty500.csv` (symbol, industry, tier N50/NN50/N500, series); market regime + sector ranks from `equity-market-analysis`; config thresholds; optional user symbol list (must be NSE/BSE EQ).

## Data sources
Kite `market` ohlc/quote (stage A), `historical` day (stage B), `search` get_by_id (series/ISIN/circuits). NSE ASM/GSM lists (EXTERNAL) when reachable.

## Methodology
**Universe filter (static):** series EQ only (drop RR/IV/BE/SM unless user asks; BE = trade-for-trade → excluded by default), symbols in the CSV or user list.

**Stage A — one `ohlc` call (≤ 500 symbols, POST_MARKET):** compute for each: day % change vs ohlc.close, close position in day range, price ≥ `min_price`. Keep the top `screen_top_n` (25) by a stated composite: day change rank + close-in-range rank + sector rank (from market analysis). Also keep any open tracked/watchlist names.
Missing instruments are listed, never guessed.

**Stage B — `quote` for the 25 + `historical` day candles (≈ 300 sessions) for the best `deep_analysis_limit` (8) by stage-A score:** run `indicators.py` and apply:
- Liquidity: median traded value 20D ≥ Rs 20 cr; at market hours spread ≤ 0.15%.
- Exclusions: price at upper/lower circuit, ASM/GSM listed (if verifiable), corporate action pending (split/bonus within validity window), results within blackout.
- Tags: BREAKOUT_CANDIDATE (close > prior 20D high, volume ratio ≥ 1.5), PULLBACK (uptrend, near EMA20/50, RSI 40–55), RS_LEADER (RS 20D & 60D > 0, within 10% of 52W high), TREND_CONTINUATION (EMA stack, ADX ≥ 25), UNUSUAL_VOLUME (ratio ≥ 2), BREAKDOWN (close < prior 20D low with volume).
- Score = number of satisfied tags weighted (breakout/RS 2, others 1) + sector rank bonus (top third +1). State the formula in the output.

## Output format
```
SCREEN: universe <n> → stage A <n> → stage B <n> | data @ <ts>
Rank | Symbol | Sector | Close | Chg% | Vol ratio | TV20 (cr) | RS20/RS60 | Tags | Score | Reason
Excluded: symbol – reason
Missing data: list
```
Label: "Research watchlist — not recommendations."

## Validation rules
Only symbols with returned Kite data appear. Every number from Kite or `indicators.py`. If stage B fails for a symbol, list it under Missing data.

## Error handling
`ohlc` call fails → retry with 2 batches of 250 → still fails → screening UNAVAILABLE → NO TRADE. Historical 429 → back off; skip symbol after 3 tries. Universe file missing → stop and report "universe file missing".

## Example usage
"Screen NIFTY 500 for swing breakouts" → ranked list of up to 8 with tags and reasons.

## Dependencies
Upstream `equity-market-analysis`; downstream `equity-technical-analysis` (shortlist). Uses `equity-technical-analysis/scripts/indicators.py`.

## Maintenance
Refresh `nifty500.csv` after each semi-annual index rebalance (niftyindices.com IndexConstituent CSVs). Current file: 500 rows, 50 N50, 50 Next 50, retrieved 2026-12-07.
