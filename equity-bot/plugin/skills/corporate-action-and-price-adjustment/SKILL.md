---
name: corporate-action-and-price-adjustment
description: Corporate-action verification and price/volume adjustment audit for Indian cash equities — stock splits, bonus issues, rights issues, dividends, mergers and demergers, ISIN and symbol changes — from official NSE/BSE filings and company disclosures; derives adjustment factors from filed terms, checks whether Kite OHLC and volume history is adjusted, keeps an adjustment audit trail, and flags the impact on indicators, stop-loss, targets, holding average price and backtests. Use when a data-quality gap may be a corporate action, before indicators or backtests span an ex-date, or when the user asks "was there a split in X", "is X history adjusted", "bonus impact on my stop". Never invents factors; unverifiable data is RESTRICTED.
---

# Corporate action and price adjustment

## Purpose
Make sure no indicator, level, P&L or backtest is computed across a corporate action that has not been verified and correctly reflected in the price and volume history.

## Required inputs
- Candles `[date, open, high, low, close, volume]` (raw, as ingested by `market-data-quality/scripts/ingest.py`; never the close-only legacy files).
- Ledger `/mnt/project-files/equity-bot/corporate-actions/ledger.jsonl` (schema: `references/ca-ledger-schema.md`).
- Gap findings from `market-data-quality`; candidate actions from `financial-news-intelligence`.

## Data sources (priority order)
1. NSE corporate actions / announcements (nseindia.com) and BSE corporate actions / announcements (bseindia.com) — record date, ex-date, ratio, face value, rights price, scheme terms.
2. The company's own disclosure (stock-exchange filing PDF, investor relations page) — e.g. demerger cost-of-acquisition apportionment (tax cost basis for the journal; never a price factor).
3. Kite `market search` (get_by_isin / get_by_id) only for ISIN ↔ symbol identity, never for terms.
News articles, aggregators and social media can create an UNVERIFIED lead only. NSE/BSE archive pages often block cloud fetches; use the device's built-in browser when available. If no official source loads, the record stays UNVERIFIED.

## Methodology
1. Build or update ledger records with the terms exactly as filed, `source_url`, `source_kind`, `retrieved_at` (IST) and `verification`. Append only; a correction is a new record with `supersedes`.
2. `python3 -I scripts/ca_adjust.py` ops (JSON on stdin):
   - `factor`: derives the factor from filed terms (rules in `references/adjustment-rules.md`). A `claimed_factor` that differs from the derived one → CONFLICT.
   - `verify_series`: compares ex-date open / prior close with 1 (already adjusted) and with the factor (unadjusted) → ADJUSTED / UNADJUSTED / INCONSISTENT / NOT_APPLICABLE; checks median volume before/after for consistency.
   - `scan`: every gap ≥ 25 % needs a VERIFIED record; missing record → MISSING_CA_RECORD → symbol RESTRICTED from that date.
   - `adjust`: only for a VERIFIED record on an UNADJUSTED series; returns a separate adjusted copy and an audit entry (factor, derivation, source, rows, input/output sha256). Raw files are never changed. Append the audit entry to `/mnt/project-files/equity-bot/corporate-actions/adjustments.jsonl`.
   - `impact`: lists stops/targets/entry set before the ex-date (rescale for review only), indicator windows that span it, backtest windows to exclude, and holding average prices to check against the broker.
3. Symbol status per run: CLEAN, ADJUSTED_VERIFIED, NEEDS_ADJUSTMENT, RESTRICTED (with `restricted_from` and reason), UNAVAILABLE.

## Output format
```
CORPORATE ACTIONS (<IST>): <n> symbols checked | CLEAN <n> | ADJUSTED_VERIFIED <n> | RESTRICTED <n>
id | type | ex-date | factor (derivation) | series status | volume | source | status | impact
```

## Validation rules
- No factor without a VERIFIED official record; never estimate a factor from the price gap itself.
- RESTRICTED symbol → no BUY CANDIDATE; indicators spanning the ex-date are not reported; backtests exclude the window; holdings show "levels need review".
- Dividends never change signal prices; they count only in total-return benchmarks (NIFTY 500 TRI).
- Symbol/ISIN changes keep an identity chain (old id → new id) so history is joined, never orphaned or duplicated.
- AI-rescaled stops/targets are suggestions for review, never presented as broker orders.

## Failure handling
Official source unreachable → record UNVERIFIED, symbol RESTRICTED, say which page failed. Script error → treat the symbol as RESTRICTED and report the error.

## Examples (mock)
- 1:1 bonus filed on NSE, ex-date open ≈ 0.5 × prior close → UNADJUSTED; `adjust` returns a copy with pre-ex prices × 0.5 and volume × 2, audit logged.
- +35 % opening gap with no ledger record → MISSING_CA_RECORD → RESTRICTED until a filing is found or the move is confirmed as genuine price action (record type `NONE_CONFIRMED` with source).

## Validation tests
`tests/test_v13.py`: split, bonus, rights (TERP), dividend, demerger, symbol change, ISIN change, wrong claimed factor, unofficial source, unadjusted backtest candles, missing CA record, adjust audit trail, impact on levels/indicators/backtests.

## Dependencies
Called by `market-data-quality` (gap ≥ 25 %), `equity-technical-analysis` (before indicators), `company-fundamental-analysis` (per-share restatement), `financial-news-intelligence` (candidate records), `swing-trade-performance-analytics` (backtest windows), `portfolio-and-trade-journal` (average price checks) and the master skill (step 2b).
