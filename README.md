# Indian F&O Market Intelligence Bot

Research and alerting only. No order placement, modification, cancellation, GTT, alerts or account changes.

- `plugin/` — Claude plugin `indian-fo-intel` (agent + 8 skills). See `plugin/README.md`.
- `signals/` — append-only JSONL signal log written by scheduled runs.
- `tests/` — offline calculator tests (simulated data): `python3 tests/test_fo_calc.py`.

Data: Zerodha's official hosted Kite MCP (`https://mcp.kite.trade/mcp`), read tools only.
Not a SEBI-registered investment adviser. Nothing here is investment advice.
