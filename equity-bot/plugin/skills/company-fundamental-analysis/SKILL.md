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
For each metric record value, period, source URL, retrieval date:
- Growth: revenue and net profit YoY (latest quarter and TTM), 3-year CAGR when available.
- Profitability: operating (EBITDA) margin trend, EPS (TTM), ROE, ROCE.
- Balance sheet: debt-to-equity, interest coverage, cash & equivalents; for banks/NBFCs use GNPA/NNPA, CAR, NIM instead of D/E/ROCE.
- Cash flow: operating cash flow vs net profit (3 years when available).
- Valuation: P/E (TTM), P/B vs industry median from the same source; state the peer set.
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
