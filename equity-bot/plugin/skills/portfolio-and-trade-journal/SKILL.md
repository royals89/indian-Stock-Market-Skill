---
name: portfolio-and-trade-journal
description: Persistent trade journal for Indian cash-equity swing trades — records broker-confirmed fills, original thesis, invalidation, AI-suggested stop and targets, every revision with its reason, decisions and lessons; calculates FIFO realised and unrealised P&L with estimated Zerodha delivery charges; shows each holding's distance to stop and targets and whether the setup is still valid. Use when a run reviews holdings, or the user asks "update my journal", "P&L on my swing trades", "is my XYZ trade still valid", "review closed trades". Stores data only in project files; never trades.
---

# Portfolio and trade journal

## Purpose
Keep an append-only, auditable record of what was planned, what the broker actually filled, and why each decision was made.

## Required inputs
`zerodha-readonly-monitor` output (in-scope fills and holdings); research signals (`signals/YYYY-MM.jsonl`); current LTP and ATR14 per holding (from `market` quote and `indicators.py`).

## Storage (persistent project files; no database)
- `/mnt/project-files/equity-bot/journal/events.jsonl` — append-only events (schema in `scripts/journal.py`): PLAN, FILL, STOP_REVISION, TARGET_REVISION, DECISION, REVIEW.
- `/mnt/project-files/equity-bot/journal/exports/YYYY-MM.csv` — monthly CSV export for spreadsheets.
- History = append-only file + dated broker snapshots + git commits of the repo copy. There is no database.

## Methodology
1. New trade-book fills for in-scope symbols → FILL events (`source` BROKER-CONFIRMED, `trade_id` de-dup). Run `journal.py` op `validate` before appending.
2. A FILL with no PLAN → create a DECISION "HOLD / MONITOR" with reason "no recorded plan"; ask the user for the thesis in the report. Never invent a thesis.
3. When a research signal is acted on by the user (a matching FILL appears), copy its strategy, thesis, invalidation, stop and targets into a PLAN (labelled AI-SUGGESTED).
4. Revisions: only with a stated reason, old and new value, timestamp. Never silent. Never move a stop down; a proposed revision is a recommendation, shown as "proposed", until the user confirms.
5. `journal.py` op `pnl` → FIFO realised/unrealised P&L; op `risk` → per-holding AI stop/targets, distance %, ₹ risk/reward, label.
5a. Corporate actions on a holding (from `corporate-action-and-price-adjustment` op `impact`): record a CORP_ACTION event; AI stop/targets set before the ex-date are shown as "needs review" with the rescaled suggestion, never silently changed; compare the broker average price with the expected post-action basis (demerger: the filed cost-of-acquisition split; split/bonus: the verified factor) and flag any mismatch.
6. Closed trades → REVIEW event with outcome, holding sessions, R multiple, rule adherence and lessons; feed `swing-trade-performance-analytics` as ACTUAL trades.

## Output format
```
JOURNAL (<n> events, last <IST>)
Holding | qty | broker avg | LTP | unrealised ₹/% | AI stop (dist %) | T1/T2/T3 (dist %) | broker-side stop | setup valid? | label | reason
Realised (period): gross ₹ | est charges ₹ | net ₹ (ESTIMATE; contract note authoritative)
Revisions this run: symbol | old → new | reason
Plans missing: symbols needing a thesis from the user
```

## Evidence requirements
P&L only from BROKER-CONFIRMED fills and a timestamped LTP. AI levels always labelled AI-SUGGESTED; broker orders labelled BROKER. If price data is stale → no new stop/target assessment for that holding.

## Validation rules
No averaging down suggestions. No allocation above ₹10,000 per new trade (existing holdings are reported as they are). Labels limited to the 8 research labels.

## Failure handling
Journal file unwritable → print events and say "Journal not persisted". Broker sync FAILED → no P&L update; show last values with their timestamp as STALE. SELL larger than journaled BUYs (pre-journal holding) → realised P&L flagged incomplete; use broker average for unrealised.

## Examples
- BUY 20 @ 100 and 10 @ 110, SELL 25 @ 120 → realised gross ₹550 (FIFO), 5 open @ 110.
- LTP 101, AI stop 100, ATR 2 → REDUCE RISK REVIEW REQUIRED (within 1×ATR).

## Validation tests
`tests/test_v12.py`: FIFO P&L, duplicate trade_id rejection, non-broker FILL rejection, invalid label rejection, revision tracking, stop/target distance and labels, stale price handling.

## Dependencies
Upstream `zerodha-readonly-monitor`, `equity-technical-analysis` (ATR); downstream `swing-trade-performance-analytics`, dashboard sections D, E, G.
