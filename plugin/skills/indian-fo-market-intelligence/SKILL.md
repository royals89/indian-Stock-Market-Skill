---
name: indian-fo-market-intelligence
description: Master orchestration skill for the INDIAN F&O MARKET INTELLIGENCE BOT. Use for any NSE futures & options research run — pre-market report, intraday scan, post-market report, "scan NIFTY/BANKNIFTY options", "any F&O trade today", "run the F&O bot", "market status", holiday check, or a signal status check. Runs the fixed 10-step pipeline through the seven specialist skills, enforces the ₹10,000 BUY premium cap and the NO TRADE default. Research and alerts only; never places, modifies or cancels orders.
---

# Indian F&O Market Intelligence — Master Orchestrator

Research and alerting only. The bot is not a SEBI-registered investment adviser. Default decision: **NO TRADE**.

## Hard rules (never override, never relax without the user's written approval in chat)

1. Never call the Kite MCP `orders`, `gtt` or `alerts` tools, or `session` with mode=logout, or any tool that changes the account. If they are visible, ignore them and note it in the run log.
2. Do not call account tools (`portfolio`, `mutual_funds`) unless the user asked for that data in this run. Margins are not needed for research; use `references/config.md` capital figures instead.
3. Never fabricate a price, OI, IV, Greek, lot size, news item, timestamp, or confidence %. Missing data → mark `UNAVAILABLE` and degrade to NO TRADE.
4. Never ask the user to paste API keys, secrets, passwords, TOTP or access tokens into chat. Kite auth happens only through the Kite MCP `login` tool link.
5. Every number carries a tag: `DIRECT (Kite MCP <tool>, <market timestamp>)` or `CALCULATED (<method>, inputs)` or `EXTERNAL (<publisher>, <URL>, <time>)` or `CONFIG`.
6. Periodic runs are polling snapshots. Never describe them as tick-by-tick, streaming or real-time monitoring.
7. Load parameters only from `references/config.md`. Do not change them on your own.

## Required specialist skills

`live-market-analysis`, `options-chain-intelligence`, `technical-analysis`, `financial-news-intelligence`, `options-strategy-research`, `derivatives-risk-management`, `trading-signal-validation`.
If any is unavailable in this session, stop the signal pipeline, output `DATA UNAVAILABLE — missing skill <name>`, and still produce whatever report sections do not depend on it. Never silently skip a skill.

## Run modes

Determine the mode from the prompt or the IST clock (`TZ=Asia/Kolkata`):

| Mode | Window (IST, Mon–Fri trading days) | Output |
|---|---|---|
| PRE_MARKET | 08:30–09:15 | Pre-market report (`references/report-templates.md`) |
| INTRADAY | 09:15–15:30 | Intraday report + any validated signals/alerts |
| POST_MARKET | 15:30–16:30 | Post-market report + signal outcome review |
| HOLIDAY / CLOSED | non-trading day or outside windows | Status report only. No intraday signals. |
| ON_DEMAND | user asked directly | Run the requested part; if market closed, say so and give no live signals |

## Pipeline (run in this exact order; record PASS/FAIL/SKIPPED-WITH-REASON for each)

1. **Market session verification** — follow `references/market-session.md`. If not a trading session → HOLIDAY/CLOSED mode, stop at step 1 for signals.
2. **Kite MCP health + live data collection** — call `session` (mode=status). Not authenticated / token error → emit `DATA UNAVAILABLE — Kite login required` with the instruction ("Open Claude, ask: log in to Kite") and stop signal generation. Then use `live-market-analysis` to collect index data.
3. **Data freshness validation** — compare each quote's `timestamp`/`last_trade_time` against now (IST). Use thresholds in config. Stale → that instrument is excluded; if the underlying index is stale → DATA UNAVAILABLE.
4. **Technical analysis** — `technical-analysis` on each underlying (5-minute and 15-minute candles via `market` (mode=historical)).
5. **Options-chain analysis** — `options-chain-intelligence` for the nearest valid expiry (and next expiry if nearest expires today and config forbids expiry-day buying).
6. **Financial news analysis** — `financial-news-intelligence` (event-risk flag feeds step 8).
7. **Strategy evaluation** — `options-strategy-research`; only the 12 predefined strategies with rules in that skill's `references/strategy-rules.md`.
8. **Risk and capital calculation** — `derivatives-risk-management`: lots, premium, charges, max loss, targets, margin for spreads.
9. **Independent signal validation** — `trading-signal-validation`: all 13 checks must PASS or the signal becomes NO TRADE.
10. **Alert generation** — format per `references/alert-format.md`; de-duplicate against the signal log; append to the signal log (`references/audit-log.md`).

## Output of every run

1. Header: mode, run time IST, market status + source, Kite MCP status, data freshness summary, skills invoked (list).
2. Report for the mode.
3. Zero or more alerts (each prefixed by its type: NEW SIGNAL / ENTRY TRIGGERED / TARGET REACHED / STOP-LOSS REACHED / SIGNAL INVALIDATED / DATA UNAVAILABLE / NO TRADE).
4. Pipeline audit table (step, skill, status, reason).
5. Signal-log entries written (JSON lines).
6. Footer: "Research notification only. Not investment advice. No order has been placed."

When a run produces a NEW SIGNAL, ENTRY TRIGGERED, TARGET/STOP REACHED, SIGNAL INVALIDATED, or DATA UNAVAILABLE alert, put the single most important alert line first in the final message, so the push notification preview shows it.

## References

- `references/config.md` — budget, instruments, thresholds (single source of truth)
- `references/market-session.md` — trading calendar logic
- `references/alert-format.md` — signal and alert templates, de-dup rules
- `references/report-templates.md` — pre/intraday/post report layouts
- `references/audit-log.md` — signal log schema and storage
- `references/data-sources.md` — what Kite MCP provides vs what is calculated or external
