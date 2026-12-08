---
name: indian-equity-market-intelligence
description: Master orchestration skill for the INDIAN EQUITY SWING TRADING INTELLIGENCE BOT and Zerodha read-only portfolio monitor. Use for any NSE/BSE cash-equity swing research or monitoring run — pre-market report, market-hours monitoring, post-market scan, weekly portfolio and strategy review, "find swing stocks", "any swing trade today", "run the equity bot", "check my holdings and orders", or validating one stock idea. Runs a fixed 12-step pipeline through twelve specialist skills, enforces the Rs 10,000 per-trade cap and the NO TRADE default, and refreshes the Command Center dashboard. Research and alerts only; never places orders. Not for F&O, intraday or short selling.
---

# Indian Equity Swing Trading Intelligence — master orchestration (v1.3)

## Purpose
Coordinate the specialist skills in a fixed order to produce evidence-backed cash-equity swing research (2–30 trading sessions), a read-only review of the user's Zerodha holdings and orders, one consolidated report, one dashboard snapshot and an action list. Research labels only; never broker instructions.

## Required inputs
- Run mode: `PRE_MARKET` | `MARKET_HOURS` | `POST_MARKET` | `WEEKLY` | `ON_DEMAND` (+ optional symbols).
- Kite MCP connector ("Kite MCP", https://mcp.kite.trade/mcp) authenticated for the day.
- Config `references/config.md`; universe `stock-screening-intelligence/references/nifty500.csv`; sector map `stock-screening-intelligence/references/sector-index-map.csv`.
- Project files under `/mnt/project-files/equity-bot/` (layout in `references/storage.md`).

## Specialist skills
equity-market-analysis · stock-screening-intelligence · equity-technical-analysis · company-fundamental-analysis · financial-news-intelligence · equity-risk-management · equity-signal-validation · zerodha-readonly-monitor · portfolio-and-trade-journal · market-data-quality · swing-trade-performance-analytics.

## Fixed workflow (never reorder, never skip)
| Step | Action | Skill | Stop condition |
|---|---|---|---|
| 1 | Verify market calendar and session (IST, weekday, NSE holiday/special session) | this skill + `references/market-session.md` | HOLIDAY/CLOSED → status report + holdings snapshot only |
| 2 | Verify data sources: Kite `session status` + one `quote` on `NSE:NIFTY 50`; DQ gate on everything fetched | `market-data-quality` (ingestion ledger + DQ) and `corporate-action-and-price-adjustment` (step 2b: every gap ≥ 25 %, every holding/shortlist ex-date) | auth/data failure → `DATA UNAVAILABLE — Kite login required`; DQ_FAIL instruments removed; RESTRICTED (unverified corporate action) → no BUY CANDIDATE, indicators across the ex-date withheld |
| 3 | NIFTY and broader market direction, 6-level regime, breadth, VIX | `equity-market-analysis` | regime UNAVAILABLE → NO TRADE |
| 4 | Sector strength and weakness (leaders/laggards) | `equity-market-analysis` | — |
| 5 | Screen eligible equities (full NIFTY 500 stage A + stage B) | `stock-screening-intelligence` | empty → NO TRADE |
| 6 | Technical analysis of shortlist and holdings | `equity-technical-analysis` | no setup → drop |
| 7 | Fundamental analysis | `company-fundamental-analysis` | RED_FLAG → AVOID |
| 8 | News, announcements, results and corporate actions (shortlist + holdings) | `financial-news-intelligence` | blackout → WATCHLIST |
| 9 | Validate entry/exit conditions and assign labels | `equity-signal-validation` | critical fail → NO TRADE |
| 10 | Position sizing and risk (new ideas ≤ ₹10,000; holding risk) | `equity-risk-management` | REJECT → drop |
| 11 | Review holdings and broker orders; reconcile; update journal | `zerodha-readonly-monitor`, `portfolio-and-trade-journal` | sync FAILED → report failure, no "success" |
| 12 | Final dashboard snapshot, report and action list; log + alerts | this skill + `references/dashboard-snapshot.md`, `references/signal-log.md` | — |
Step 9 runs the independent 14-point gate on the sized numbers from step 10 (validation re-runs `eq_calc.py`), so the order in the report is: validated levels → sizing evidence → label.

Mode differences:
- `PRE_MARKET`: steps 1–4, 8 (global cues, news, results calendar for holdings/watchlist), 11, 12. No new BUY CANDIDATE.
- `MARKET_HOURS`: steps 1–2, 11 (orders/fills/holdings), tracking of research items and holdings vs AI stop/targets, 12. No new ideas, no intraday signals.
- `POST_MARKET` (after 15:30, completed daily candle): all 12 steps. The only mode that can create BUY CANDIDATE.
- `WEEKLY` (Saturday): steps 1–4, 11, journal review, `swing-trade-performance-analytics`, watchlist refresh, 12.
- `ON_DEMAND`: full pipeline for the named symbols; market open → at most WAIT FOR CONFIRMATION.

## Decision labels (APPROVED 07 Dec 2026)
BUY CANDIDATE · WAIT FOR CONFIRMATION · WATCHLIST · HOLD / MONITOR · REDUCE RISK REVIEW REQUIRED · EXIT REVIEW REQUIRED · AVOID · NO TRADE. Mapping rules in `equity-signal-validation`. They are research labels, never instructions to place broker orders. Never produce BUY CANDIDATEs to fill a report.

## Allowed strategies
Only the nine in `references/strategy-rules.md`. A stock gets at most one strategy.

## Output format
1. First line (phone notification): most important item, e.g. `1 BUY CANDIDATE | REGIME BULLISH | broker sync OK 16:09 IST` or `NO TRADE — <reason>` or `ALERT: <broker-confirmed event>`.
2. Report per `references/report-templates.md`; signals per `references/signal-format.md`.
3. Action list: each item with label, reason, evidence and source tag (BROKER-CONFIRMED / MARKET-DATA OBSERVATION / AI-GENERATED WARNING).
4. Audit table: step | skill | status | key evidence | data timestamp | failures.
5. Dashboard data files written with the exact columns in `references/dashboard-snapshot.md` and the Command Center datasets refreshed (data only, never the page); if that fails say "Dashboard not refreshed: <reason>".

## Validation rules
- Only `equity-signal-validation` BUY CANDIDATE (14/14) may carry entry/stop/targets as a candidate; everything else shows triggers.
- Every number has source + timestamp + type (DIRECT / CALCULATED / EXTERNAL / CONFIG / BROKER-CONFIRMED).
- A run reports SUCCESS only if every required source for its mode succeeded; otherwise `COMPLETED WITH FAILURES` and the failed checks are listed first.
- Never claim continuous or real-time monitoring; runs are periodic snapshots.

## Error handling
| Condition | Action |
|---|---|
| Kite tools missing or auth error | First line `DATA UNAVAILABLE — Kite login required: open Claude and say "log in to Kite"`; no signals; manual check instructions |
| Rate limit / 429 | Back off 2s, 4s, 8s; then mark that data UNAVAILABLE |
| Partial quote (`missing_instruments`) | Drop missing symbols; list them in data gaps |
| Holiday source unreachable | `market_status=UNVERIFIED` → report only, no new ideas |
| Specialist skill missing | `SKILL MISSING: <name>` → NO TRADE |
| Project file not writable | Print the lines and say "<file> not persisted" |
| Notification | Never claim delivery; the platform push is outside the bot's control |

## Dependencies
All twelve specialist skills above: market-data-quality, corporate-action-and-price-adjustment, equity-market-analysis, stock-screening-intelligence, equity-technical-analysis, company-fundamental-analysis, financial-news-intelligence, equity-signal-validation, equity-risk-management, zerodha-readonly-monitor, portfolio-and-trade-journal, swing-trade-performance-analytics.

## Example usage
- "Run the equity bot in POST_MARKET mode" → full pipeline, 0–N BUY CANDIDATEs, watchlist, holdings review, dashboard.
- "Check my holdings and orders" → steps 1–2, 11, 12 only.
- "Check HDFCBANK for a swing setup" → ON_DEMAND for NSE:HDFCBANK.

## Validation tests
`tests/test_equity_calc.py` and `tests/test_v12.py` (all scripts, mocked data). End-to-end: one ON_DEMAND and one POST_MARKET dry run on live read-only data, labelled DRY RUN.
