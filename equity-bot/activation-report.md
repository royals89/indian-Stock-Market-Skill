# Indian Equity Swing Trading Intelligence Bot: activation report (v1.2.0)
07 Dec 2026. Status: **LIVE (4 scheduled tasks on).** Research and alerts only; nothing here is a trade recommendation. Replaces the v1.1 report of 14:20 IST.

## 1. Plugin
- Package: `equity-bot/indian-equity-swing-intel-v1.2.0.plugin` (v1.1.0 file kept). **You re-upload it** (Settings → Plugins) to replace v1.1.0.
- Agent `indian-equity-swing-trading-intelligence-bot` → master skill `indian-equity-market-intelligence` → 11 specialists:
  equity-market-analysis, stock-screening-intelligence, equity-technical-analysis, company-fundamental-analysis, financial-news-intelligence, equity-risk-management, equity-signal-validation, zerodha-readonly-monitor (new), portfolio-and-trade-journal (new), market-data-quality (new), swing-trade-performance-analytics (new).
- Approved in v1.2: 8 labels (BUY CANDIDATE … NO TRADE), 6-level regime, full NIFTY 500 screening via end-of-day panel (40 symbols backfilled per post-market run; coverage PARTIAL until 95% have 60-session RS), Kite Option A.
- Limits unchanged from 07 Dec 14:18 approval (config.md).

## 2. Tests (mocked / simulated data)
- `plugin/tests/test_v12.py`: 84/84 pass. `plugin/tests/test_equity_calc.py`: 38/38 pass. Duplicate `equity-bot/tests/` copy removed.

## 3. Live read-only verification (07 Dec)
Kite session, holdings, positions, orders, trades and GTT list read successfully and reconciled; F&O/intraday activity and non-equity holdings (InvIT, SGB) correctly classed out of scope. No order, GTT or alert was created, changed or cancelled. Account details are kept in private project files, not in this repo.

## 4. Scheduled tasks
All four v1.2 tasks are ON (Asia/Kolkata). The v1.1 and F&O tasks were deleted.
| Task | Schedule (IST) |
|---|---|
| Pre-market research | Mon–Fri 08:41 |
| Market-hours tracking | Mon–Fri 10:17, 12:17, 14:17 |
| Post-market scan & report | Mon–Fri 16:07 |
| Weekly review | Sat 10:23 |
Runs are snapshots at those times, not real-time monitoring. Prompts: `docs/task-prompts.md`.

## 4a. NIFTY 500 panel
One-time read-only backfill (07 Dec): 496 of 500 stocks have ≥ 61 sessions of daily closes (FULL coverage). BAGMANE, BIRET, EMBASSY, STLTECH have no Kite history. Panel data lives in private project files.

## 5. Dashboard
Command Center: a private Claude artifact (Data type). Filled with the 07 Dec dry run. Post-market and market-hours runs refresh its data files (approved); the page itself is never changed by a run.

## 6. Operating checklist
1. Plugin v1.2.0 installed (re-upload after any update).
2. Kite connector: `gtt` and `alerts` → Never allow; revoke future-orders permission (steps: `docs/security-and-capabilities.md` §3).
3. Kite login is needed each day after 06:00 IST, or runs report DATA UNAVAILABLE.
4. Tasks are switched on or off at claude.ai → Scheduled tasks.
