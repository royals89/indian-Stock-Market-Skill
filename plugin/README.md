# indian-fo-intel — INDIAN F&O MARKET INTELLIGENCE BOT

Research and alerting only. No order placement, modification, cancellation, GTT, fund transfer or account change.

## Components
| Component | Purpose |
|---|---|
| Agent `indian-fo-market-intelligence-bot` | The bot; always runs the master skill |
| Skill `indian-fo-market-intelligence` | Master orchestrator, config, calendar, alert/report formats, audit log |
| Skill `live-market-analysis` | Index snapshot, VWAP, EMA 9/20/50, RSI, MACD, ORB, S/R |
| Skill `options-chain-intelligence` | Chain assembly, OI/ΔOI, PCR, IV & Greeks (calculated), liquidity |
| Skill `technical-analysis` | Multi-factor directional verdict, entry/invalidation levels |
| Skill `financial-news-intelligence` | Verified news & event risk with publisher/time/URL |
| Skill `options-strategy-research` | 12 predefined strategies (rules PROPOSED v0.1) |
| Skill `derivatives-risk-management` | ₹10,000 BUY cap sizing, charges, SL/targets, R:R, margin |
| Skill `trading-signal-validation` | 13-point independent gate → PASS or NO TRADE |

## Required connector (set up once, in Claude settings — not in this plugin)
Zerodha's official hosted Kite MCP: Settings → Connectors → Add custom connector → name `Kite MCP`, URL `https://mcp.kite.trade/mcp`.
Then set tool permissions for `orders`, `gtt`, `alerts` (and `session` if you want to block logout) to **Never allow**.
Daily: ask Claude "log in to Kite" and complete Zerodha login + TOTP in the Zerodha page. No API key or secret is entered into Claude.

## Config
`skills/indian-fo-market-intelligence/references/config.md`. Values marked PROPOSED await the owner's approval.
