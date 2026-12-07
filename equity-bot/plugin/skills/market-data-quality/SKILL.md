---
name: market-data-quality
description: Data-quality gate for Indian cash-equity research — validates source identity, exchange and symbol, quote and candle timestamps, stale prices, missing or duplicate candles, inconsistent OHLC, suspicious gaps that may be unadjusted splits/bonuses, and labels every dataset LIVE, DELAYED, HISTORICAL or UNAVAILABLE. Use before any market, screening, technical or holding analysis, or when the user asks "is this data fresh", "why is X data stale", "check data quality". Blocks analysis on invalid data; never repairs or invents data.
---

# Market data quality

## Purpose
Stop bad or stale data from reaching any analysis, and make data status visible in every report and the dashboard.

## Required inputs
Run mode and IST time; raw Kite outputs (quote, candles, instrument metadata) copied verbatim; reference session dates (NIFTY 50 day candles); recorded corporate actions from `financial-news-intelligence` when available.

## Data sources
Only the inputs above. This skill fetches nothing new except, when needed, `market search get_by_id` to confirm instrument identity.

## Methodology
0. Ingestion (v1.3): every Kite `historical` result goes through `python3 -I scripts/ingest.py` (op `ingest`, see `references/ingestion.md`): raw output saved verbatim and immutable with sha256, schema/timestamp/identity/OHLC/duplicate/incomplete-candle checks, reported candle count cross-checked, accepted rows to `data/ohlc/`, rejected rows to `data/ingestion/failed/`, every attempt (including fetch errors, op `fetch_error`) in `data/ingestion/ledger.jsonl`. Analysis reads only accepted rows. Legacy close-only backfill files are LEGACY_CLOSE_ONLY: usable for the RS/breadth close panel, never for OHLC checks or corporate-action verification.
1. Build the JSON input described in `scripts/dq_check.py` and run `python3 -I scripts/dq_check.py`.
2. Rules applied:
   - Identity: id is `NSE:` or `BSE:` + symbol; instrument_type EQ; symbol/exchange match metadata; source named.
   - Timestamps: `quote.timestamp` required for LIVE; `ohlc`/`ltp` have no timestamp → never LIVE. Market hours: age ≤ 120 s = LIVE, else DELAYED (fails in MARKET_HOURS mode). After close: HISTORICAL. Previous-date quote: HISTORICAL.
   - Candles: ascending, no duplicates, positive prices, high ≥ open/close/low, low ≤ open/close/high, volume ≥ 0; missing sessions vs reference (> 2 = FAIL); last candle = today for POST_MARKET; candle close within 0.5% of quote.
   - Corporate actions: open gap ≥ 25% vs prior close → hand the candles to `corporate-action-and-price-adjustment` op `scan`. MISSING_CA_RECORD / UNVERIFIABLE / INCONSISTENT = FAIL (RESTRICTED from that date); verified and ADJUSTED = PASS with disclosure; NEEDS_ADJUSTMENT = WARN until an audited adjusted copy exists. This skill never derives or applies factors itself.
   - Zero-volume sessions in last 20 = WARN.
3. DQ_FAIL instruments are removed from analysis and listed under "Data quality". DQ_WARN items are disclosed next to the value.
4. Append every DQ_FAIL to `/mnt/project-files/equity-bot/dq-incidents/YYYY-MM.jsonl` (ts, id, failures, run mode).

## Output format
```
DATA QUALITY: PASS | WARN | FAIL (checked <IST>, mode <m>)
id | label LIVE/DELAYED/HISTORICAL/UNAVAILABLE | last candle | status | issues
```

## Evidence requirements
Every failure names the field, the value and the rule. Labels appear beside every price in reports and the dashboard.

## Validation rules
Never interpolate, forward-fill or adjust data. A DQ_FAIL instrument cannot appear as BUY CANDIDATE. NIFTY 50 DQ_FAIL → regime UNAVAILABLE → NO TRADE.

## Failure handling
Script error → treat all inputs as DQ_FAIL and report the error. Reference sessions unavailable → skip the missing-session check and WARN.

## Examples
- Quote 15:29:59 checked at 16:10 → HISTORICAL (not live).
- Candle 2026-10-10 opens −80% vs prior close, no split recorded → DQ_FAIL.

## Validation tests
`tests/test_v13.py`: ingestion (raw preserved, schema, timestamps, identity, OHLC, duplicates, conflicts, incomplete candle, count mismatch, ledger). `tests/test_v12.py`: duplicate candle, inconsistent OHLC, missing sessions, unexplained gap, explained gap, stale quote in market hours, no-timestamp quote, identity mismatch, non-EQ instrument, post-market candle not today.

## Dependencies
Runs at master step 2 for every instrument; calls `corporate-action-and-price-adjustment`; used by all analysis skills and the dashboard section H.
