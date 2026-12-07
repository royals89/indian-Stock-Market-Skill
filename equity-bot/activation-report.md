# Indian Equity Swing Trading Intelligence Bot — activation readiness report
7 Dec 2026, ~12:35 IST. Status: **BUILT, NOT ACTIVATED.** Updated 07 Dec 14:20 IST: limits approved, plugin v1.1.0. Nothing here is a trade recommendation.

## 1. Old F&O configuration
| Item | State | Done by |
|---|---|---|
| F&O scheduled tasks: pre-market, hourly intraday, post-market, connection test | **Switched off** 12:21 IST (kept, not deleted) | Claude |
| Plugin `indian-fo-intel` (agent + 8 F&O skills; v0.1 copy may also exist) | **Still installed — you must uninstall it** (Settings → Plugins). While installed its F&O agent/skills can still be picked | You |
| Project instructions | Replaced with equity version | You |
| Files in `fo-bot/` (old plugin, report, F&O signal log, tests) | Kept. Delete only if you say so | — |
| Kite MCP connector | Reused, scope now cash equity | — |

## 2–4. New skills and master bot (plugin `indian-equity-swing-intel` v1.0.0)
Package: `equity-bot/indian-equity-swing-intel.plugin`. Agent `indian-equity-swing-trading-intelligence-bot` → primary skill `indian-equity-market-intelligence` → 7 specialists in a fixed 12-step order.
| Skill | Validator | Sections (purpose…dependencies) |
|---|---|---|
| indian-equity-market-intelligence (master) | valid | all |
| equity-market-analysis | valid | all |
| stock-screening-intelligence (+ NIFTY 500 universe CSV, 500 rows, sha-verified) | valid | all |
| equity-technical-analysis (+ indicators.py) | valid | all |
| company-fundamental-analysis | valid | all |
| financial-news-intelligence | valid | all |
| equity-risk-management (+ eq_calc.py, Zerodha delivery charges) | valid | all |
| equity-signal-validation (14 checks) | valid | all |

Offline tests (SIMULATED data): **38/38 pass** — ₹10,000 sizing formula, whole shares, outlay ≤ ₹10,000, charges in max loss, unaffordable-share reject, stop >10% reject (never widened), poor R:R reject, SL-above-entry reject, allocation >10,000 reject, EMA/RSI known values, corrupted OHLC reject, EMA200/52W reported UNAVAILABLE when history is short, stale-quote and incomplete-candle rejection.

## 5. Master bot configuration
Modes: PRE_MARKET (no new BUYs), MARKET_HOURS (tracking only), POST_MARKET (only mode that creates BUY signals, from the completed daily candle), WEEKLY, ON_DEMAND. Strategies: the 9 you listed. Long only; bearish = watchlist/exit note.
**Limits APPROVED by you on 07 Dec 2026 (plugin v1.1.0)** (config.md): min price ₹50; median 20-day traded value ≥ ₹20 cr; spread ≤ 0.15%; max stop distance 10%; stop buffer 0.5×ATR; min net R:R T1 1.2 / T2 2.0; no BUY within 5 sessions of results; max 5 open research positions, 2 per sector; entry valid 3 sessions; NIFTY BEARISH → no new BUYs; VIX >20 caution, >25 watchlist only; 8 stocks deep-analysed per run.

## 6. Zerodha MCP
| Option | Pros | Cons | Cost |
|---|---|---|---|
| **A. Zerodha hosted Kite MCP (current)** | Official, already connected, OAuth via Zerodha, covers every read item you asked for | Server also exposes orders/GTT/alerts → keep them "Never allow"; daily login | Free |
| B. Self-host `zerodha/kite-mcp-server` with write tools excluded | Write tools removed at server level | Kite Connect app ₹500/mo + cloud host + secret store; your approval needed | ₹500/mo + hosting |
| C. Custom Python MCP on Kite Connect | Full control | Most work; same cost as B | as B |
**Pick: A.** No new server was built or deployed. Move to B only if you want write tools removed at the server.

## 7. Live read-only connectivity (Kite MCP, 7 Dec 12:21 IST, market open)
| Test | Result |
|---|---|
| Session status | PASS — authenticated, Kite token expires 8 Dec 06:00 IST |
| NSE quote (RELIANCE) | PASS — LTP 1331.6, ts 12:21:22, 5-level depth, circuits |
| BSE quote (RELIANCE) | PASS — LTP 1331.7, ts 12:21:21 |
| Index quotes (NIFTY 50, NIFTY 500, BANK, IT, INDIA VIX) | PASS |
| Instrument metadata (get_by_id) | PASS — EQ, ISIN, tick size, circuits, token |
| Daily candles (1 year) | PASS |
| 60-minute candles | PASS — but last hour not returned → 4-hour view marked low reliability |
| OHLC batch | PASS — no timestamp (by design); REIT symbol returned as missing and handled |
| Unknown symbol | PASS — clean error with missing list |
| Indicators on live candles | PASS — candle close = quote (0.000% diff); EMA200 correctly UNAVAILABLE on short history |
| Full pipeline end-to-end | **NOT RUN** — needs the new plugin installed first |
| Real connector disconnect | NOT SIMULATED (can't disconnect from here); error paths covered by tests |

## 8. Cloud schedule (created, all OFF)
| Task | IST | Frequency |
|---|---|---|
| Pre-market report | 08:41 Mon–Fri | daily |
| Market-hours tracking (no new signals) | 10:17, 12:17, 14:17 Mon–Fri | 3×/day |
| Post-market scan + signals + report | 16:07 Mon–Fri | daily |
| Weekly market & sector report | 10:23 Sat | weekly |
Alert latency: up to ~2 hours in market hours, end-of-day for new signals. Periodic polling only; no streaming. Holidays: each run checks the NSE calendar and posts a one-line status.

## 9. Mobile notifications
Claude mobile push when a run finishes with something noteworthy (enabled on all four tasks). No SMS/WhatsApp.

## 10. Dependencies and limitations
1. You: uninstall `indian-fo-intel`, install `indian-equity-swing-intel.plugin`.
2. You: Kite login each morning before 08:41 (Zerodha 2FA; never automated).
3. Done 07 Dec: config limits and strategy-1 stop rule (breakout level − 0.5×ATR) approved; plugin v1.1.0 must be re-uploaded.
4. Candles reach the indicator script by copying tool output into a file; the script cross-checks against the quote and rejects mismatches.
5. Deep analysis limited to 8 stocks per run (context size); screening stage A covers all 500 via one OHLC call.
6. Fundamentals, news, holidays, FII/DII, ASM/GSM come from websites; when unreachable they show UNAVAILABLE and block BUYs where critical.
7. GitHub push still refused (403) — reconnect GitHub at claude.ai to publish the source to the repo.
8. Activation = you switch the four tasks on at claude.ai after the first ON_DEMAND/POST_MARKET dry run passes.
