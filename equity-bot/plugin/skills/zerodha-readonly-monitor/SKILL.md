---
name: zerodha-readonly-monitor
description: Read-only Zerodha broker monitor for the equity swing bot — retrieves order book, order history, per-order trades, trade book, positions, holdings and permitted quotes from the Kite MCP READ modes only, reconciles fills, detects partial, completed, rejected and cancelled orders, separates in-scope NSE/BSE delivery (CNC) equity from out-of-scope F&O/intraday activity, flags stale or failed syncs, and reports broker-side protective orders. Use when a run must review holdings or orders, or the user asks "check my Zerodha orders", "did my order fill", "show my holdings P&L", "any rejected orders". Never places, modifies or cancels anything.
---

# Zerodha read-only monitor

## Purpose
Give every run an accurate, timestamped, BROKER-CONFIRMED picture of orders, fills, positions and holdings, and turn changes since the last snapshot into alerts. It never acts on the account.

## Required inputs
Kite MCP session (authenticated); run time (IST); previous broker snapshot (`/mnt/project-files/equity-bot/broker-snapshots/` latest file, optional).

## Connector status (checked 07 Dec 2026 from the user's screenshot of the Kite connector permissions)
`orders`, `gtt`, `alerts` = **Blocked**; `market`, `portfolio`, `session`, `mutual_funds` = **Needs approval**. While `orders` is blocked: order book, order history, per-order trades and the trade book are **UNAVAILABLE**. Report `ORDERS: UNAVAILABLE (orders tool blocked in connector settings)`, reconcile holdings and positions only, never infer fills from holdings changes as broker-confirmed, and never work around the block. Broker-side protective orders are UNKNOWN. `orders` mixes read and write modes in one tool: unblocking it for reads also exposes place/modify/cancel to the connector, protected only by Zerodha's own approval flow.

## Data sources (READ modes only — exact allow-list)
| Tool | Allowed modes | Purpose |
|---|---|---|
| `session` | `status` | auth + expiry |
| `orders` | `list`, `history` (order_id), `trades` (order_id), `all_trades` | order book, status trail, fills |
| `portfolio` | `holdings` (type=full), `positions`, `margins` (only if asked) | holdings, positions |
| `gtt` | `list` only, **only if the user's connector permission allows it** | broker-side stop/target triggers |
| `market` | `quote`, `ltp` | prices for holdings |
FORBIDDEN in every run, including tests: `orders` place/modify/cancel/approval_status/permissions; `gtt` place/modify/delete; `alerts` (all modes); `market` option_chain; `session` logout; `mutual_funds`; `open_kite_view`. The `orders` tool carries write modes on the same tool: call it **only** with `mode` in the allow-list above, and never pass price/quantity/transaction fields.

## Methodology
1. `session status`. Not authenticated / expired → sync FAILED; report "DATA UNAVAILABLE — Kite login required" and the manual check below. Stop.
2. Fetch `portfolio holdings` (full) and `portfolio positions`; `orders list`, `orders all_trades` and `gtt list` only if the connector allows them (blocked → UNAVAILABLE, sync status PARTIAL, not FAILED). Page with `from`/`limit` until `has_more` is false. Record `fetched_at` (IST) per call.
3. For any order that is PARTIAL, REJECTED or changed since the last snapshot: `orders history` and `orders trades` for that order_id.
4. Copy tool output verbatim into JSON and run `python3 -I scripts/reconcile.py` (schema in the script header) with the previous snapshot.
5. Save the output to `broker-snapshots/YYYY-MM-DD_HHMM.json` (never overwrite) and pass in-scope holdings to `portfolio-and-trade-journal`.
6. Scope: in-scope = NSE/BSE and product CNC (orders/positions) or NSE/BSE holdings. Everything else (NFO, BFO, MCX, MIS, MTF, NRML) is listed as OUT OF SCOPE, counted, never analysed or advised on.

## Output format
```
BROKER SYNC: OK | PARTIAL | FAILED  (last successful sync <IST>)
Orders (in scope): id | symbol | exch | side | req | filled | pending | avg | status | class | order ts | verified ts
Alerts: NEW_ORDER / PARTIAL_FILL_OPEN / COMPLETED_FILL / REJECTED (+ broker message) / CANCELLED / HOLDING_QTY_CHANGE — tag BROKER-CONFIRMED
Holdings: symbol | qty (incl T1) | broker avg | LTP | value | unrealised ₹/% | broker-side protection (SL order / GTT / NONE / UNKNOWN)
Out of scope: <n> orders, <n> positions (not analysed)
Mismatches: trade book vs order book
```

## Evidence requirements
Every broker value is tagged BROKER-CONFIRMED with the call's `fetched_at`. A fill exists only if it is in the trade book. AI levels are never shown as broker orders; "broker-side protection" lists only real open SL/SL-M/LIMIT SELL orders or active GTTs.

## Validation rules
- `sync_status` FAILED if any required read failed or is older than 15 minutes → the run must not report success.
- Trade-book quantity must equal `filled_quantity`; VWAP must match `average_price` (±0.01) → else SYNC_MISMATCH.
- Never infer a fill, status or P&L that the broker did not return.

## Failure handling
| Condition | Action |
|---|---|
| Session expired (06:00 IST daily) | FAILED; manual check: open Kite web/app → Orders and Portfolio |
| 429 / timeout | back off 2/4/8 s, then mark that source failed |
| `gtt list` not permitted | protection = UNKNOWN (GTT not readable); continue |
| Pagination incomplete | PARTIAL; list what was not fetched |
| Unknown order status | UNKNOWN_STATUS alert; no interpretation |

## Examples
- 13 orders today, all NFO MIS → in-scope 0, out-of-scope 13, no equity alerts.
- CNC BUY 20 filled 12 pending 8 → PARTIAL_FILL_OPEN alert, BROKER-CONFIRMED.
- CNC order REJECTED "insufficient funds" → REJECTED alert with the broker message.

## Validation tests
`tests/test_v12.py` (mocked data): partial fill, completed fill, rejected, cancelled-after-partial, trade/order mismatch, out-of-scope filtering, failed source → FAILED, stale source → FAILED, GTT unreadable → UNKNOWN protection, holding quantity change vs previous snapshot.

## Dependencies
Called by `indian-equity-market-intelligence` step 11. Feeds `portfolio-and-trade-journal`, `equity-risk-management` (concentration) and the dashboard (sections C, D, H).
