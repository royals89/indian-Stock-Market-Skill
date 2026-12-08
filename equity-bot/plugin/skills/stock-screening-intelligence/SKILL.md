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

**Stage A — full NIFTY 500 (method APPROVED 07 Dec 2026), script `scripts/screen_universe.py`:**
1. One `ohlc` call for all universe symbols + `NSE:NIFTY 500` (POST_MARKET, after 15:30). Write the output verbatim to JSON.
2. `ingest_ohlc` appends today's closes to the EOD panel `/mnt/project-files/equity-bot/data/eod_closes.csv` (append-only; duplicates refused).
3. Backfill: `historical` day candles (≈ 90 sessions) for the first `backfill_per_run` (40) symbols of the previous run's `backfill_queue`, each passed to `ingest_candles` (fills closes + median 20-day traded value in `data/liquidity.csv`). Coverage reaches all 500 within ~13 runs and is then maintained by step 2; liquidity is refreshed on rotation (max age 10 days).
4. `screen` ranks every stock with: 0.4 × percentile(RS 20D vs NIFTY 500) + 0.4 × percentile(RS 60D) + 10 × close-in-day-range + 10 if sector in top third − 15 if liquidity unverified; exclusions: price < `min_price`, median TV20 < ₹20 cr. Keep top `screen_top_n` (25) + open tracked/held names.
5. Coverage line is mandatory. If fewer than 95% of eligible stocks have 60-session RS, label the screen PARTIAL (n/500) and do not claim full NIFTY 500 coverage.
Missing instruments are listed, never guessed.

**Stage B — `quote` for the 25 + `historical` day candles (≈ 300 sessions) for the best `deep_analysis_limit` (8) by stage-A score, plus the stock's sector-index candles (map: `references/sector-index-map.csv`):** run `market-data-quality` then `indicators.py` (with `benchmark` and `sector_benchmark`) and apply:
- Liquidity: median traded value 20D ≥ Rs 20 cr; at market hours spread ≤ 0.15%.
- Suspicious price/volume: volume ratio ≥ 5 with close in bottom 30% of range, or ≥ 3 consecutive circuit hits → AVOID (pump/dump risk).
- Exclusions: price at upper/lower circuit, ASM/GSM listed (if verifiable), corporate action pending (split/bonus within validity window), results within blackout.
- Tags: BREAKOUT_CANDIDATE (close > prior 20D high, volume ratio ≥ 1.5), PULLBACK (uptrend, near EMA20/50, RSI 40–55), RS_LEADER (RS 20D & 60D > 0, within 10% of 52W high), TREND_CONTINUATION (EMA stack, ADX ≥ 25), UNUSUAL_VOLUME (ratio ≥ 2), BREAKDOWN (close < prior 20D low with volume).
- Score = number of satisfied tags weighted (breakout/RS 2, others 1) + sector rank bonus (top third +1). State the formula in the output.

## Output format
```
SCREEN: universe <n> → stage A <n> → stage B <n> | data @ <ts>
COVERAGE: FULL | PARTIAL (<n>/500 with 60-session RS; <n> liquidity verified)
Rank | Symbol | Sector | Close | Chg% | Vol ratio | TV20 (cr) | RS20/RS60 vs NIFTY 500 | RS vs sector | Tags | Score | Reason
Lists for the report/dashboard: Top 10 research candidates · Top 5 technical setups (from stage B tags/strategy match) · Top 5 fundamentally strong (after company-fundamental-analysis) · AVOID/WATCHLIST (BREAKDOWN, RED_FLAG, illiquid, suspicious price/volume) · Existing holding alerts
Excluded: symbol – reason
Missing data: list
```
Label: "Research watchlist — not recommendations."

## Validation rules
Only symbols with returned Kite data appear. Every number from Kite or `indicators.py`. If stage B fails for a symbol, list it under Missing data.

## Error handling
`ohlc` call fails → retry with 2 batches of 250 → still fails → screening UNAVAILABLE → NO TRADE. Historical 429 → back off; skip symbol after 3 tries. Universe file missing → stop and report "universe file missing".

## Example usage
"Screen NIFTY 500 for swing breakouts" → coverage line, ranked list with tags and reasons, deep analysis of up to 8.

## Dependencies
Upstream `equity-market-analysis`; downstream `equity-technical-analysis` (shortlist). Uses `equity-technical-analysis/scripts/indicators.py`.

## Maintenance
Refresh `nifty500.csv` after each semi-annual index rebalance (niftyindices.com IndexConstituent CSVs). Current file: 500 rows, 50 N50, 50 Next 50, retrieved 2026-12-07.

## Universe verification (v1.3)
Run `python3 -I scripts/verify_universe.py` after each universe refresh and weekly: EQ series, NSE id format, Kite resolution (one 500-symbol `ltp` call → `missing_instruments`), sector mapping, fresh 20-day traded value, ≥ 61 sessions for 60-session RS, backfill complete, last close = last session. Save to `/mnt/project-files/equity-bot/data/coverage/universe-coverage-YYYY-MM-DD.json`. Report counts per check; say FULL only when every check passes for every row. Non-EQ rows (RR = REIT, BE = trade-for-trade) are listed and excluded from BUY research.

## Validation tests
`tests/test_v12.py` (mocked panel): panel ingestion and duplicate refusal, RS 20/60 calculation, liquidity exclusion, unverified-liquidity penalty, PARTIAL coverage label, backfill queue ordering.
