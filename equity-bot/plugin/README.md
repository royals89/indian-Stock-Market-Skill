# indian-equity-swing-intel v1.1.0 — INDIAN EQUITY SWING TRADING INTELLIGENCE BOT

Research-only swing analysis for Indian cash equities (NSE/BSE), holding horizon 2–30 sessions, max ₹10,000 per BUY. Replaces the retired `indian-fo-intel` (F&O) plugin. No F&O, no intraday, no short selling, never places orders.

## Components
- Agent: `indian-equity-swing-trading-intelligence-bot` (primary skill: `indian-equity-market-intelligence`)
- Skills: indian-equity-market-intelligence (master), equity-market-analysis, stock-screening-intelligence, equity-technical-analysis, company-fundamental-analysis, financial-news-intelligence, equity-risk-management, equity-signal-validation
- Scripts: `equity-risk-management/scripts/eq_calc.py` (sizing/charges), `equity-technical-analysis/scripts/indicators.py` (EMA/RSI/MACD/ADX/ATR/pivots/RS, weekly/monthly resample)
- Universe: `stock-screening-intelligence/references/nifty500.csv` (niftyindices.com, 2026-12-07)
- Tests: `tests/test_equity_calc.py` (SIMULATED data) → `python3 tests/test_equity_calc.py`

## Requires
"Kite MCP" connector (https://mcp.kite.trade/mcp), daily Zerodha login by the user. Tools `orders`, `gtt`, `alerts` must stay blocked/unused.

## Config
`skills/indian-equity-market-intelligence/references/config.md` — all values APPROVED by the user on 07 Dec 2026 (v1.1.0).
