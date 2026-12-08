# Indian Equity Swing Trading Intelligence Bot

A Claude plugin that researches **Indian cash-equity swing trades (NSE/BSE)** and monitors a **Zerodha** account **read-only**, using Zerodha's official hosted Kite MCP server, scheduled Claude tasks and a private dashboard.

> **Research and alerts only.** It never places, modifies or cancels orders, creates GTTs/alerts, transfers money or changes account settings. It is **not** a SEBI-registered investment adviser and nothing here is investment advice. Returns are never guaranteed.

## What it does
- Assesses the market (NIFTY 50/500 trend, sectors, breadth, India VIX) into a 6-level regime.
- Screens the full **NIFTY 500** from an end-of-day panel, then runs multi-timeframe technicals, fundamentals and verified news on the top names.
- Sizes every idea to **≤ ₹10,000 including charges**, whole shares, with stop, 3 targets and net risk/reward.
- Passes every idea through a **14-point independent validation gate**. Anything that fails becomes WATCHLIST or NO TRADE.
- Reads holdings and positions from Zerodha (orders and trades too, only while the connector allows the `orders` tool), reconciles fills, flags rejected/partial orders and holdings near their stop.
- Verifies corporate actions (splits, bonus, rights, dividends, demergers, symbol/ISIN changes) against official filings before any indicator, level or backtest crosses an ex-date.
- Ingests candles through an audited ledger (raw output preserved, validated, never silently repaired).
- Keeps a trade journal (FIFO P&L) and weekly strategy statistics.
- Refreshes a private Command Center dashboard after each run.

## Scope and limits
| Rule | Value |
|---|---|
| Instruments | NSE/BSE cash equity (EQ series). No F&O, ETFs, REIT/InvIT, SGB, SME |
| Style | Swing, delivery, long only. Horizons 2–5 / 5–15 / 15–30 sessions |
| Allocation | Max ₹10,000 per trade incl. buy charges; whole shares |
| Liquidity | Median 20-day traded value ≥ ₹20 cr; price ≥ ₹50 |
| Stop | Structure level − 0.5 × ATR14; reject if > 10% below entry |
| Reward | Net R:R ≥ 1.2 (T1) and ≥ 2.0 (T2) after Zerodha delivery charges |
| Events | No BUY within 5 sessions of a results board meeting |
| Regime gate | BEARISH/STRONG_BEARISH → no BUY; HIGH_VOLATILITY_UNCERTAIN → WATCHLIST only |
| Concentration | Max 5 open research positions, 2 per sector |

Full configuration: [`config.md`](equity-bot/plugin/skills/indian-equity-market-intelligence/references/config.md).

## Architecture
```
 claude.ai scheduled tasks (IST)            Zerodha Kite MCP (hosted, read modes only)
 08:41 / 10:17,12:17,14:17 / 16:07 / Sat     market · portfolio · session (orders: blocked)
            │                                            │
            ▼                                            ▼
  Agent: indian-equity-swing-trading-intelligence-bot ───┘
            │
            ▼
  Master skill: indian-equity-market-intelligence (12-step pipeline)
   ├─ market-data-quality          (ingestion ledger, gate every dataset)
   ├─ corporate-action-and-price-adjustment (filings, factors, audit)
   ├─ equity-market-analysis       (regime, sectors, breadth)
   ├─ stock-screening-intelligence (NIFTY 500 panel → shortlist)
   ├─ equity-technical-analysis    (M/W/D trend, setup, levels)
   ├─ company-fundamental-analysis (filings first)
   ├─ financial-news-intelligence  (verified events, blackout)
   ├─ equity-risk-management       (₹10k sizing, charges, R:R)
   ├─ equity-signal-validation     (14-point gate, 8 labels)
   ├─ zerodha-readonly-monitor     (orders/holdings reconcile)
   ├─ portfolio-and-trade-journal  (thesis, FIFO P&L)
   └─ swing-trade-performance-analytics (weekly stats)
            │
            ▼
  Private project files (reports, signal log, journal, panel)  →  Command Center dashboard (private artifact)
```

### Master workflow (each run)
1. Check Kite session and skills; stop with `DATA UNAVAILABLE` / `SKILL MISSING` if absent.
2. Data-quality gate on every quote and candle set; corporate-action check on every large gap and ex-date.
3. Market regime, sector strength, breadth.
4. Screen NIFTY 500 (liquidity, RS20/RS60, sector, range position) → top 25 → top 8 deep dive.
5. Technical analysis and setup match (breakout, retest, pullback, MA continuation, support reversal, RS leader).
6. Fundamentals and governance.
7. News and event risk.
8. Sizing, charges, stop/targets, net R:R.
9. Independent 14-point validation → label.
10. Broker sync and holdings review (read only).
11. Signal log + journal update (de-duplicated).
12. Report and dashboard refresh.

**Labels:** BUY CANDIDATE · WAIT FOR CONFIRMATION · WATCHLIST · HOLD / MONITOR · REDUCE RISK REVIEW REQUIRED · EXIT REVIEW REQUIRED · AVOID · NO TRADE (run-level status lines: DATA UNAVAILABLE, SKILL MISSING).

## Schedule (Asia/Kolkata)
| Task | When | Does |
|---|---|---|
| Pre-market | Mon–Fri 08:41 | Global cues, events, watchlist triggers, holdings risk view |
| Market hours | Mon–Fri 10:17, 12:17, 14:17 | Broker sync, fills/rejections, watchlist and holdings checks |
| Post-market | Mon–Fri 16:07 | Full NIFTY 500 scan on completed candles, signals, report |
| Weekly | Sat 10:23 | Performance by strategy/regime/sector, watchlist and holdings review |

These are **snapshots at fixed times**, not real-time monitoring. NSE/BSE holidays are skipped. Task prompts: [`equity-bot/docs/task-prompts.md`](equity-bot/docs/task-prompts.md).

## Setup
1. **Install the plugin.** Build the package (see [`equity-bot/plugin/README.md`](equity-bot/plugin/README.md)) and upload `indian-equity-swing-intel-v1.3.0.plugin` at claude.ai → Settings → Plugins.
2. **Add the Kite connector.** claude.ai → Settings → Connectors → add custom connector `https://mcp.kite.trade/mcp` (Zerodha's official hosted Kite MCP).
3. **Lock down Kite permissions** (Settings → Connectors → Kite MCP → tool permissions):
   - `gtt`, `alerts` → **Blocked**; `mutual_funds` → Blocked (not used).
   - `orders` → **Blocked** is the safest setting. It combines read and write modes in one tool, so allowing it for the order book also exposes place/modify/cancel (then protected only by Zerodha's own approval flow). Blocked = order book, trade book and broker-side stops are reported UNAVAILABLE.
   - `market`, `portfolio`, `session` → Allow for unattended scheduled runs ("Needs approval" may stall a run nobody is watching).
   - If `orders` is ever allowed: ask "show my Kite future order permission" and revoke it if enabled.
   Details: [`equity-bot/docs/security-and-capabilities.md`](equity-bot/docs/security-and-capabilities.md).
4. **Log in to Kite daily.** The Kite session expires every day at 06:00 IST. Log in through the connector before 08:41, or runs report `DATA UNAVAILABLE`.
5. **Create the 4 scheduled tasks** at claude.ai with the prompts in `docs/task-prompts.md`.
6. **(Optional) Dashboard.** Create a private Data-type artifact and put its slug in the post-market prompt.
7. **Backfill the NIFTY 500 panel once** (daily candles via Kite historical) so the first scan has full coverage; otherwise 40 symbols are backfilled per post-market run.

## Repository layout
```
equity-bot/
  plugin/                 Claude plugin source (agent, 13 skills = 1 master + 12 specialists, scripts, tests)
  docs/                   Task prompts, security posture and capability matrix
  command-center/         Dashboard page (no data; runs upload data files)
  activation-report.md    AUTHORITATIVE version, capability and readiness report
  CHANGELOG.md            Release history
  signals/README.md       Signal-log location (log files are private, git-ignored)
archive/                  Retired F&O bot (indian-fo-intel v0.2.0), reference only
```

## Tests
```bash
cd equity-bot/plugin
python3 tests/run_all.py            # all scripts: 38 + 84 + 102 + 30 checks
python3 -m pytest -q tests          # same scripts through pytest
python3 ../../tools/check_no_account_data.py   # run before every push (public repo guard)
```
All test data is mocked or simulated; tests make no network calls.

## Data and privacy
- Data sources: Zerodha Kite MCP (quotes, candles, account reads), niftyindices.com (universe), zerodha.com/charges, official NSE/BSE and company disclosures for news. Every output states source, timestamp and freshness; missing data is reported, never invented.
- **This repo is public.** Broker snapshots, holdings, orders, P&L, signal logs, journals, reports, dashboard data and any credentials stay in private storage and are blocked by `.gitignore`.
- No API keys, secrets or access tokens are requested, stored or committed.

## Disclaimer
For research and education only. Not investment advice; not a SEBI-registered adviser. Markets carry risk, including overnight gaps and total loss of the amount invested. Verify everything yourself before acting.
