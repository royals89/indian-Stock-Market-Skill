# Security posture and Kite permission steps (v1.3)
Capability status lives in the authoritative report: [`../activation-report.md`](../activation-report.md). This file covers security only. Date: 07 Dec 2026 (IST). Nothing was written to Zerodha during any test.

## 1. Kite MCP tool surface (verified from the tool schemas, read-only inspection)
| Tool | Modes exposed by the server | Write capable | Bot use |
|---|---|---|---|
| `market` | quote, ltp, ohlc, historical, search, **option_chain** | No | quote/ltp/ohlc/historical/search only; option_chain forbidden (F&O) |
| `portfolio` | profile, margins, holdings, positions | No | holdings, positions (margins only if asked) |
| `orders` | list, history, trades, all_trades, **place, modify, cancel, approval_status, permissions** | **Yes** | read modes only, and only while the connector allows the tool |
| `session` | status, **logout** | logout invalidates the session | status only |
| `gtt`, `alerts` | create/modify/delete (+ list) | **Yes, no server approval guard** | none |
| `mutual_funds` | Coin data | — | none |

`orders` is one tool with read and write modes. Connector permissions are per tool, not per mode, so the connector cannot allow order-book reads without also exposing order placement. **The bot is therefore never described as "absolutely read-only" while `orders` is allowed.**

## 2. Current connector setting (user screenshot, 07 Dec 2026)
| Tool | Setting | Effect |
|---|---|---|
| `orders` | **Blocked** | No order placement/modification/cancellation possible from Claude. Order book, trade book and fills are **UNAVAILABLE** to the bot. |
| `gtt`, `alerts` | **Blocked** | No GTT/alert changes. Broker-side protective orders are UNKNOWN. |
| `market`, `portfolio`, `session` | Needs approval | Reads work when approved. Unattended scheduled runs may stall waiting for approval: confirm at the next scheduled run. |
| `mutual_funds` | Needs approval | Not used; Blocked is recommended. |
| Future-orders permission | Not visible in the screenshot | Irrelevant while `orders` is Blocked in Claude. If `orders` is ever allowed, check it ("show my Kite future order permission") and revoke it. |

## 3. Controls (layered)
1. Connector setting (hard control): `orders`, `gtt`, `alerts` Blocked.
2. Zerodha's own order approval page (applies only if `orders` is allowed and future-orders permission is off).
3. Agent/skill/task allow-lists naming read modes only (soft control; not a guarantee).
4. Manual broker approval boundary: the user places every order in Kite themselves. Unchanged in v1.3.
5. Not done in v1.3, by instruction: no write mode invoked, no order/GTT/alert test, no Kite setting changed.

## 4. Data handling
- No credentials or tokens are requested, stored, printed or committed.
- Broker snapshots, holdings, orders, P&L, journals, ingestion data and the dashboard live only in private project files and the private dashboard artifact.
- The GitHub repo is public: `.gitignore` blocks account/runtime paths and `tools/check_no_account_data.py` must pass before any push.
