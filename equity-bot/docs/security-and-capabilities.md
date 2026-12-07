# v1.2 capability matrix, security posture, limitations, Kite permission steps
Date: 07 Dec 2026 (IST). Verified items were tested read-only; nothing was written to Zerodha.

## 1. Capability matrix

| Capability | Status | Evidence / note |
|---|---|---|
| Kite session check | VERIFIED | Authenticated; Kite token expires daily 06:00 IST |
| Quotes / LTP / OHLC | VERIFIED | ohlc + ltp have no as-of timestamp (fetch time used); quote has timestamp |
| Daily candles | VERIFIED | weekly/monthly built by resampling (no weekly interval) |
| 60-min candles | PARTIAL | Last bar is the 14:15 bar; 4H marked low reliability |
| Holdings | VERIFIED | Read-only; totals reconcile with broker P&L |
| Positions | VERIFIED | NFO/MIS positions are classed out of scope |
| Orders list / trades | VERIFIED | Reconciled; non-CNC orders classed out of scope |
| GTT list | Readable until step 3 below | After `gtt` = Never allow, broker protection reports UNKNOWN for GTT |
| NIFTY 500 screening | BUILT | EOD panel (daily closes + 20-day traded value); full coverage after a one-time backfill |
| Breadth | BUILT, NOT YET RUN | One 500-instrument ohlc call per post-market run |
| News / fundamentals | SKILL ONLY | Web sources; NSE/BSE archive curl is blocked in cloud (403 / classifier) |
| Dashboard | BUILT (dry-run data) | private Claude artifact; tasks refresh its data files |
| Order placement / modify / cancel | NOT USED, NOT ALLOWED | Never called, even for tests |
| Real-time monitoring | NOT AVAILABLE | Tasks are snapshots at fixed times |

## 2. Security posture (Option A, approved)

- Kite MCP permissions are per tool, not per mode. `orders` mixes read and write, so it stays allowed for reads; order placement still needs Zerodha's own approval page unless future-orders permission is on.
- `gtt` and `alerts` writes have no server-side approval, so both tools are set to Never allow. Cost: GTT list becomes unreadable.
- Future-orders permission should be OFF so every order mutation, from any client, needs a manual Zerodha approval.
- The agent allow-list (skill files + task prompts) names only read modes. This is a second layer, not a guarantee; the connector setting is the hard control.
- No credentials or tokens are requested, stored, printed or committed. Broker snapshots, holdings and the dashboard stay in private project files / a private artifact. The GitHub repo is public: no broker or personal data goes there.
- Dashboard files can be read by anyone who can open the dashboard. It is private to the owner today; sharing it shares holdings.

## 3. Kite permission steps (the account owner does these; Claude cannot)

1. claude.ai → Settings → Connectors → Kite MCP → tool permissions.
2. `gtt` → Never allow. `alerts` → Never allow.
3. `orders`, `portfolio`, `market`, `session` → keep allowed (or "Ask" if you prefer a prompt per call; scheduled tasks would then stall).
4. `mutual_funds` → Never allow (not used).
5. Check future-orders permission: in a Claude chat say "show my Kite future order permission". If it says enabled, open the Zerodha link it returns and revoke. Revoking does not cancel existing orders.
6. The next run confirms `gtt` is refused and reports GTT protection as UNKNOWN.

## 4. Known limitations

- A regime computed before 15:30 IST uses an incomplete daily bar and is provisional. Post-market runs at 16:07 use the completed candle.
- Kite ohlc/ltp carry no timestamp; freshness is inferred from fetch time and market hours.
- Sector map: NIFTY POWER, TELECOM, CONSTRUCTION, TEXTILES not on Kite → PROXY indices, disclosed.
- Realised P&L is not in the holdings feed; it comes only from the journal once fills are recorded.
- Performance metrics say INSUFFICIENT SAMPLE until 30 closed trades.
- NSE/BSE official archives cannot be fetched from the cloud; news relies on web search and official pages that load.
