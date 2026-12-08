# Indian Equity Swing Trading Intelligence Bot

**Current version: plugin `indian-equity-swing-intel` v1.3.0** (13 skills). Status and capabilities: [`equity-bot/activation-report.md`](equity-bot/activation-report.md) · Changes: [`equity-bot/CHANGELOG.md`](equity-bot/CHANGELOG.md)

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

## What's new in v1.3.0
- New skill **corporate-action-and-price-adjustment**: splits, bonus, rights, dividends, mergers/demergers, symbol and ISIN changes, checked against NSE/BSE filings. Adjustment factors come only from filed terms; anything unverifiable is marked RESTRICTED (no BUY CANDIDATE, no indicators across the ex-date).
- **Audited candle ingestion**: raw Kite output kept verbatim with sha256; schema, timestamp, instrument identity, OHLC, duplicate and incomplete-candle checks; every attempt logged; nothing silently repaired.
- **Market breadth**: % of NIFTY 500 above EMA20/50/200, 52-week highs/lows (each with a coverage label), sector RS persistence, FII/DII freshness, regime history.
- **Performance analytics**: MAE/MFE, slippage, gap-through-stop, NIFTY 500 TRI benchmark, bootstrap confidence intervals, sample-size warnings, results by holding horizon and entry type.
- **Universe verifier** for all 500 NIFTY 500 rows, **Kite security review**, one authoritative activation report, 254 mocked tests.
- No change to trading limits, strategies, labels or regime rules.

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
   └─ swing-trade-performance-analytics (weekly stats, MAE/MFE, TRI benchmark)
            │
            ▼
  Private project files (reports, signal log, journal, panel)  →  Command Center dashboard (private artifact)
```

### The 13 skills
| # | Skill | Role |
|---|---|---|
| 0 | indian-equity-market-intelligence | Master: 12-step pipeline, labels, report, dashboard |
| 1 | market-data-quality | Ingestion ledger; freshness and data-quality gate |
| 2 | corporate-action-and-price-adjustment | Filings, adjustment factors, audit trail, RESTRICTED data (new in 1.3) |
| 3 | equity-market-analysis | Regime, sectors, breadth, VIX, FII/DII |
| 4 | stock-screening-intelligence | NIFTY 500 screen and universe verification |
| 5 | equity-technical-analysis | Multi-timeframe trend, setups, levels |
| 6 | company-fundamental-analysis | Financials, valuation, governance |
| 7 | financial-news-intelligence | Verified news and event risk |
| 8 | equity-risk-management | ₹10,000 sizing, charges, stop/targets, R:R |
| 9 | equity-signal-validation | 14-point gate, 8 labels |
| 10 | zerodha-readonly-monitor | Holdings/positions (orders when allowed) |
| 11 | portfolio-and-trade-journal | Thesis, revisions, FIFO P&L |
| 12 | swing-trade-performance-analytics | Strategy statistics and backtest discipline |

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
1. **Install the plugin.** Build the package (see [`equity-bot/plugin/README.md`](equity-bot/plugin/README.md)) and upload `indian-equity-swing-intel-v1.3.0.plugin` at claude.ai → Settings → Plugins. The uploader rejects a `plugin.json` description longer than **500 characters**; the current one is 387, and `tests/test_manifest.py` fails if it grows past 500.
2. **Add the Kite connector.** claude.ai → Settings → Connectors → add custom connector `https://mcp.kite.trade/mcp` (Zerodha's official hosted Kite MCP).
3. **Set Kite permissions** (Settings → Connectors → Kite MCP → tool permissions):

   | Tool | Setting | Why |
   |---|---|---|
   | `market`, `portfolio`, `session` | **Allow** | Read data for unattended scheduled runs |
   | `orders` | **Blocked** | One tool with read *and* write modes (place/modify/cancel); blocking it removes order-write risk. Order book, trade book and fills are then reported UNAVAILABLE |
   | `gtt`, `alerts` | **Blocked** | Write tools with no server-side approval |
   | `mutual_funds` | Blocked | Not used |

   The bot is never described as "absolutely read-only" while `orders` is allowed. If you ever allow it, ask "show my Kite future order permission" and revoke it if enabled.
   Details: [`equity-bot/docs/security-and-capabilities.md`](equity-bot/docs/security-and-capabilities.md).
4. **Log in to Kite daily.** The Kite session expires every day at 06:00 IST. Log in through the connector before 08:41, or runs report `DATA UNAVAILABLE`.
5. **Create the 4 scheduled tasks** at claude.ai with the prompts in `docs/task-prompts.md`.
6. **(Optional) Dashboard.** Create a private Data-type artifact and put its slug in the post-market prompt.
7. **Backfill the NIFTY 500 panel once** (daily candles via Kite historical) so the first scan has full coverage; otherwise 40 symbols are backfilled per post-market run.

## Known data limits
- **Provisional candles.** Kite day candles fetched shortly after 15:30 IST can still change: the 07 Dec 2026 NIFTY 50 candle read at ~16:00–17:00 IST closed at 25,842.95, the final candle read next morning at 25,921.20. Treat a post-market run's last candle as provisional and re-check it against the next morning's final candle. (Operating rule; not yet automated in the scripts.)
- Kite `ohlc`/`ltp` carry no timestamp, and day candles carry only a date.
- NIFTY 500 coverage on 07 Dec 2026: 494 of 495 EQ-series stocks complete (3 REITs and 2 BE-series rows flagged). Coverage is reported as counts, never assumed to be 100 %.
- The legacy panel is close-only (about 61–78 sessions), so EMA200 breadth and 52-week highs/lows show UNAVAILABLE until history is long enough.
- NSE/BSE archive pages often block cloud fetches; official filings are read through a browser when available, otherwise data stays UNVERIFIED.
- Scheduled runs are snapshots at fixed times, not real-time monitoring.

## Repository layout
```
equity-bot/
  plugin/                 Claude plugin source (agent, 13 skills = 1 master + 12 specialists, scripts, tests)
  docs/                   Task prompts, security posture and capability matrix
  command-center/         Dashboard page (no data; runs upload data files)
  activation-report.md    AUTHORITATIVE version, capability and readiness report
  docs/v1.3-change-report.md  Skill-by-skill v1.3 changes
  CHANGELOG.md            Release history
  signals/README.md       Signal-log location (log files are private, git-ignored)
tools/check_no_account_data.py  Public-repo guard: blocks broker/account data before a push
archive/                  Retired F&O bot (indian-fo-intel v0.2.0), reference only
```

## Tests
```bash
cd equity-bot/plugin
python3 tests/run_all.py            # all scripts: 38 + 84 + 102 + 30 = 254 checks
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
