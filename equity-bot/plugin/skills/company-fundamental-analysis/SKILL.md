---
name: company-fundamental-analysis
description: Fundamental quality and risk check for an Indian listed company before a swing idea — revenue/profit growth, operating margin, EPS, ROE, ROCE, debt-to-equity, cash flow, balance sheet, valuation (P/E, P/B) vs industry, latest quarterly results, annual-report items, promoter pledging and governance concerns — from official filings first. Use when the equity bot checks a shortlisted stock, or the user asks "fundamentals of X", "is X financially sound", "X valuation vs peers". Never treats a low share price as cheapness; never invents figures.
---

# Company fundamental analysis

## Purpose
Screen out fundamentally risky companies and give valuation/quality context. For swing trades this is a risk filter, not a valuation-based entry signal.

## Required inputs
Company name, NSE/BSE symbol, ISIN (from Kite `search`), sector/industry (universe CSV).

## Data sources (in order)
1. Company filings on NSE/BSE: quarterly results, shareholding pattern (promoter pledge), annual report, investor presentations, credit-rating announcements.
2. Company investor-relations site.
3. Secondary aggregators (screener.in, Trendlyne, Tijori, Moneycontrol) — name the source; prefer when they cite filings.
Kite MCP has no fundamentals.

## Methodology
0. Per-share figures (EPS, book value per share, DPS) across a split, bonus, rights issue or demerger are compared only on the restated basis stated in the filing, or restated with a VERIFIED factor from `corporate-action-and-price-adjustment`; otherwise mark the comparison UNAVAILABLE. A demerger changes the business itself: pre-demerger financials are not compared with post-demerger ones as like-for-like.
For each metric record value, period, source URL, retrieval date:
- Growth: revenue and net profit YoY (latest quarter and TTM), 3-year CAGR when available.
- Profitability: operating (EBITDA) margin trend, EPS (TTM), ROE, ROCE.
- Reporting period: state the quarter/year end and standalone vs consolidated for every figure; peers compared only on the same period basis, else state the limitation.
- Balance sheet: debt-to-equity, interest coverage, cash & equivalents; for banks/NBFCs use GNPA/NNPA, CAR, NIM instead of D/E/ROCE.
- Cash flow: operating cash flow vs net profit and free cash flow (OCF − capex) (3 years when available).
- Margins: operating and net margin trend (4 quarters).
- Valuation: P/E (TTM), P/B vs industry median from the same source; state the peer set.
- Shareholding: promoter holding % and change over 4 quarters (shareholding pattern filing).
- Governance: promoter pledge %, promoter holding change, auditor resignation/qualification, SEBI orders, rating downgrades, related-party issues — verified only.
Quality grade (APPROVED 07 Dec 2026): STRONG / ADEQUATE / WEAK / RED_FLAG.
RED_FLAG if any: loss-making TTM with negative OCF; D/E > 2 (non-financials); promoter pledge > 25%; auditor resignation/qualified opinion in last 12 months; active SEBI/ED action reported by official source; default/rating downgrade to below investment grade in last 12 months.

## Output format
```
<COMPANY> (<SYMBOL>) FUNDAMENTALS — latest quarter <Qn FYyy>, retrieved <date>
Metric | Value | Period | Source
Quality grade: STRONG/ADEQUATE/WEAK/RED_FLAG — reasons
Valuation context: <P/E vs industry, P/B> (not a buy reason)
Financial risks: ...
Data gaps: ...
```

## Validation rules
No figure without source + period. Low share price is never "undervalued". Data older than `fundamentals freshness` → flag STALE. Missing core data (growth, debt, latest results) → grade UNAVAILABLE → validation check 9 fails.

## Error handling
Sources blocked → try next source; all fail → UNAVAILABLE (no estimates). Conflicting figures → show both with sources, use the filing.

## Example usage
"Fundamentals of NSE:POLYCAB" → metric table, grade, valuation context, risks.

## Dependencies
Called by the master (step 7) after `equity-technical-analysis`; output used by `equity-signal-validation` (check 9) and `financial-news-intelligence` (results dates).

## Facts vs interpretation
Tag each line REPORTED (from a filing, with period), DERIVED (calculated from reported figures, formula shown) or OPINION (interpretation). Fundamentals are a quality filter, not a return forecast. The "Top 5 fundamentally strong" list uses grade STRONG first, then ADEQUATE, ranked by ROCE then OCF/PAT.

## Validation tests
Manual checklist per run (no live fundamentals in tests): every row has value + period + source URL; RED_FLAG rules applied; banks use GNPA/NNPA/CAR; mismatched periods disclosed.
