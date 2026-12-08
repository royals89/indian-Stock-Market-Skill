# Indian Equity Swing Trading Intelligence Bot — version, capability and activation report

**Authoritative report. Version 1.3.0, 07 Dec 2026 (IST).** Other docs link here instead of repeating these facts. Research and alerts only; nothing here is a trade recommendation; not a SEBI-registered adviser.

## 1. Version and architecture
- Plugin `indian-equity-swing-intel` **1.3.0** (package `indian-equity-swing-intel-v1.3.0.plugin`, built from `plugin/`; you upload it at Settings → Plugins; older packages are kept).
- Agent `indian-equity-swing-trading-intelligence-bot` → master skill `indian-equity-market-intelligence` → **12 specialist skills (13 skills total)**:

| # | Skill | Since | v1.3 change |
|---|---|---|---|
| 0 | indian-equity-market-intelligence (master, 12-step pipeline) | 1.0 | step 2 adds corporate-action check; 12 specialists |
| 1 | market-data-quality | 1.2 | audited ingestion ledger (`ingest.py`); gaps → corporate-action skill |
| 2 | **corporate-action-and-price-adjustment** | **1.3** | new |
| 3 | equity-market-analysis | 1.0 | breadth % above EMAs, 52W highs/lows, sector persistence, FII/DII freshness, regime history |
| 4 | stock-screening-intelligence | 1.0 | universe coverage verifier |
| 5 | equity-technical-analysis | 1.0 | no indicators across RESTRICTED ex-dates |
| 6 | company-fundamental-analysis | 1.0 | per-share restatement rule |
| 7 | financial-news-intelligence | 1.0 | candidate corporate-action records (UNVERIFIED until filing read) |
| 8 | equity-signal-validation | 1.0 | unchanged |
| 9 | equity-risk-management | 1.0 | unchanged |
| 10 | zerodha-readonly-monitor | 1.2 | orders Blocked → ORDERS UNAVAILABLE |
| 11 | portfolio-and-trade-journal | 1.2 | corporate-action events, average-price check |
| 12 | swing-trade-performance-analytics | 1.2 | MAE/MFE, slippage, gap-through-stop, TRI benchmark, CIs, sample warnings, horizon/entry-type groups |

Unchanged in v1.3: config limits, strategies, labels, regime thresholds, the ₹10,000 per-trade cap, scheduled tasks.

## 2. Capability matrix (status as tested 07 Dec 2026)
| Capability | Status | Evidence |
|---|---|---|
| Kite quotes / LTP / candles / instrument search | VERIFIED (read) | 500-symbol `ltp` 07 Dec ~17:58 IST: 496 returned, 4 missing |
| Holdings | VERIFIED (read) | `portfolio holdings` 07 Dec ~18:03 IST: 22 rows, quantities match the dashboard dataset 22/22 |
| Orders / trades / fills | **UNAVAILABLE** | `orders` Blocked in connector settings (user screenshot) |
| GTT / broker-side stops | UNKNOWN | `gtt` Blocked |
| Order placement / modify / cancel / GTT / alerts | NOT POSSIBLE from Claude (Blocked); never used | security doc |
| Unattended scheduled runs | **UNVERIFIED** | `market`/`portfolio`/`session` set to Needs approval; next run 08 Dec 08:41 IST will show whether it stalls |
| NIFTY 500 universe | PARTIAL (exact counts below) | `data/coverage/universe-coverage-2026-12-07.json` (private) |
| Corporate-action verification | BUILT; 3 cases checked | HEGAM demerger VERIFIED (BSE filing), series RESTRICTED; POLICYBZR lead UNVERIFIED; BAJAJHFL no action found |
| Ingestion ledger | BUILT; pilot OK | 1 batch (HEGAM, 15 candles) accepted |
| Breadth % above EMA200 / 52W highs-lows | UNAVAILABLE | panel has ~61–78 sessions per symbol (needs 200 / 250) |
| Dashboard | DATA PRESENT, partly stale | §5 |
| Real-time monitoring | NOT AVAILABLE | runs are snapshots at fixed times |

## 3. NIFTY 500 coverage (07 Dec 2026)
500 rows, 0 duplicates. EQ series 495 (non-EQ: BAGMANE, BIRET, EMBASSY = RR/REIT; HFCL, STLTECH = BE). Kite resolves 496 (missing BAGMANE, BIRET, EMBASSY, STLTECH). Sector mapped 500. TV20 present and fresh 496. ≥ 61 sessions for RS60 496. Fresh close (07 Dec) 496. TV20 below ₹20 cr: 107 (screening exclusion, not a coverage gap). **Eligible EQ with complete data: 494/495** (HFCL is BE series but resolves on Kite as NSE:HFCL; verify its series before research). Status: PARTIAL, not 100 %.

## 4. Tests (mocked/simulated data, no network, no orders)
`python3 tests/run_all.py` → test_equity_calc 38/38, test_v12 84/84, test_v13 102/102, test_manifest 30/30 = **254 PASS, 0 FAIL**. `pytest -q tests` → 4 passed (wrapper).

## 5. Dashboard (private Command Center artifact, 11 datasets)
| Section | Dataset | Status |
|---|---|---|
| Market overview | market, indices, sectors | Present (07 Dec post-market data) |
| Opportunities | opps | Present (18 rows) |
| Orders | orders | **Stale**: last refreshed 17:34 IST 07 Dec; cannot refresh while `orders` is Blocked |
| Portfolio / P&L | holdings | Present; quantities match live Kite 22/22 |
| Stop-loss and targets | risk | Present; no AI plans recorded, broker protection UNKNOWN |
| News | news, events | Thin (1 row each) |
| Performance | trades | Empty (no closed journal trades) |
| Data quality | dq | Present (14 checks) |
The page itself was not rendered in this session (it is a typed artifact; no screenshot taken).

## 6. Activation checklist
1. Upload `indian-equity-swing-intel-v1.3.0.plugin` (replaces 1.2.1). The scheduled tasks keep working with their v1.2 prompts; update the prompts from `docs/task-prompts.md` when convenient.
2. Kite connector: keep `orders`, `gtt`, `alerts` Blocked (current). Set `market`, `portfolio`, `session` to Allow if the 08:41 run stalls on approval. Block `mutual_funds`.
3. Log in to Kite daily after 06:00 IST.
4. Scheduled tasks: 4 v1.2 tasks ON (pre 08:41, market 10:17/12:17/14:17, post 16:07, weekly Sat 10:23). Not changed by v1.3.

## 7. Known limits
- Close-only legacy panel files cannot verify OHLC or corporate actions; full-OHLC history for all 500 symbols needs ~500 `historical` calls whose results must be written out by Claude (≈ 130,000 candles); not feasible in one chat thread. Ingestion grows per run instead.
- Kite `ohlc`/`ltp` carry no timestamp; day candles carry only a date.
- NSE/BSE archives often block cloud fetches; official PDFs were read through the device browser when connected.
- Performance metrics stay INSUFFICIENT SAMPLE until 30 closed trades.
