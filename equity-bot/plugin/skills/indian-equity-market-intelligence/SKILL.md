---
name: indian-equity-market-intelligence
description: Master orchestration skill for the INDIAN EQUITY SWING TRADING INTELLIGENCE BOT. Use for any NSE/BSE cash-equity swing research run — pre-market report, market-hours tracking check, post-market scan, weekly or sector report, "find swing stocks", "any swing trade today", "run the equity bot", "check my tracked setups", or validating one stock idea. Runs a fixed 12-step pipeline through seven specialist skills, enforces the Rs 10,000 per-trade cap and the NO TRADE default. Research and alerts only; never places orders. Not for F&O, intraday or short selling.
---

# Indian Equity Swing Trading Intelligence — master orchestration

## Purpose
Coordinate the seven specialist skills in a fixed order to produce validated cash-equity swing research (holding horizon 2–30 trading sessions), consolidated reports and alerts. Enforce scope, capital and validation rules. The bot is research-only.

## Required inputs
- Run mode: `PRE_MARKET` | `MARKET_HOURS` | `POST_MARKET` | `WEEKLY` | `ON_DEMAND` (+ optional symbol list).
- Kite MCP connector ("Kite MCP", https://mcp.kite.trade/mcp) authenticated for the day.
- Config: `references/config.md` (all values APPROVED 07 Dec 2026).
- Universe: `stock-screening-intelligence/references/nifty500.csv`.
- Signal log: `/mnt/project-files/equity-bot/signals/YYYY-MM.jsonl` (read for de-duplication and tracking).

## Data sources
See `references/data-sources.md`. Kite MCP `market` (quote, ohlc, ltp, historical, search) is the only price source. Fundamentals, news, holidays, breadth, FII/DII and surveillance lists are EXTERNAL (official sites first).

## Fixed workflow (never reorder, never skip)
| Step | Action | Skill | Stop condition |
|---|---|---|---|
| 1 | Market status (IST time, weekday, NSE holiday/special session) | this skill, `references/market-session.md` | HOLIDAY/CLOSED → status report only |
| 2 | Kite session check: `session` mode=status, then one `market` quote on `NSE:NIFTY 50` | this skill | auth/data failure → `DATA UNAVAILABLE — Kite login required` |
| 3 | Data freshness check (rules in config) | this skill | stale → no signals |
| 4 | Market regime, sectors, breadth, India VIX | `equity-market-analysis` | regime gate per config |
| 5 | Screen universe → ranked shortlist | `stock-screening-intelligence` | empty → NO TRADE |
| 6 | Multi-timeframe technicals + setup + levels | `equity-technical-analysis` | no predefined setup → drop |
| 7 | Fundamentals quality/risk | `company-fundamental-analysis` | red-flag → drop |
| 8 | News, results dates, corporate events | `financial-news-intelligence` | event blackout → WATCHLIST |
| 9 | Sizing, charges, max loss, R:R, concentration | `equity-risk-management` | REJECT → drop |
| 10 | Independent 14-point validation | `equity-signal-validation` | any critical fail → NO TRADE |
| 11 | Build signals in `references/signal-format.md`; reports per `references/report-templates.md` | this skill | — |
| 12 | Log + alert (de-duplicated) per `references/signal-log.md` | this skill | — |

Mode differences:
- `PRE_MARKET` (08:30–09:15): steps 1–4 and 8 (global cues, news, results calendar) + review open tracked setups. No new BUY signals before the open.
- `MARKET_HOURS` (09:15–15:30): steps 1–3 and tracking of open research positions/setups only (entry trigger hit, stop-loss hit, targets hit, invalidation) using `quote` and today's candles. **No new signals, no intraday signals.**
- `POST_MARKET` (after 15:30, data from completed daily candle): full steps 1–12. This is the only mode that creates new BUY signals.
- `WEEKLY`: weekly market report, sector strength, tracked-position review, watchlist refresh. No new BUY signals unless the full pipeline is run on a completed daily candle.
- `ON_DEMAND`: full pipeline for the named symbol(s); if the market is open the daily candle is incomplete → result can be WATCHLIST with an entry trigger, not a BUY.

## Allowed strategies
Only the nine in `references/strategy-rules.md`. Evaluate in that order; a stock gets at most one strategy. If none matches exactly → not a candidate. Never invent or modify strategies.

## Output format
1. First line (phone notification): most important outcome, e.g. `2 VALIDATED SWING BUY | NIFTY UPTREND | data 15:52 IST` or `NO TRADE — <reason>`.
2. Report per `references/report-templates.md`.
3. Each signal block exactly per `references/signal-format.md`.
4. Audit table: step | skill | status | key evidence | data timestamp.

## Validation rules
- Only signals with `equity-signal-validation` = VALIDATED are released as BUY.
- Labels: RESEARCH SIGNAL / PAPER OBSERVATION. Never "executed", "bought", "profit booked".
- Every number has source + timestamp; CALCULATED values say so.

## Error handling
| Condition | Action |
|---|---|
| Kite tools missing or auth error | First line `DATA UNAVAILABLE — Kite login required: open Claude and say "log in to Kite"`; no signals |
| Rate limit / 429 | Back off 2s, 4s, 8s; then mark that data UNAVAILABLE |
| Partial quote (`missing_instruments`) | Drop missing symbols; list them in data gaps |
| Holiday source unreachable | `market_status=UNVERIFIED` → report only, no signals |
| Specialist skill missing | `SKILL MISSING: <name>` → NO TRADE |
| Signal log not writable | Print log lines and say "Signal log not persisted" |

## Dependencies
equity-market-analysis, stock-screening-intelligence, equity-technical-analysis, company-fundamental-analysis, financial-news-intelligence, equity-risk-management, equity-signal-validation.

## Example usage
- "Run the equity bot in POST_MARKET mode" → full pipeline, 0–N validated signals, watchlist, NO TRADE reasons.
- "Check HDFCBANK for a swing setup" → ON_DEMAND for NSE:HDFCBANK.
- "Status of tracked swing setups" → MARKET_HOURS-style tracking only.
