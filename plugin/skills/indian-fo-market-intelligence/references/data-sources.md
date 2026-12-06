# Data sources and field provenance

## Kite MCP (official Zerodha hosted server, https://mcp.kite.trade/mcp) — tool set verified 2026-12-06
Connector tools: `market` (modes: ltp, quote, ohlc, historical, search, option_chain), `session` (status, logout), `help`, `portfolio`, `mutual_funds`, `orders`, `gtt`, `alerts`.
Allowed: `market` (all modes), `session` mode=status only, `help`.
Account (`portfolio`, `mutual_funds`): only when the user asks in that run.
Forbidden: `orders`, `gtt`, `alerts`, `session` mode=logout.

Verified behaviour (2026-12-06 test): `market` ltp returns no timestamp → use quote `timestamp` for freshness. Index quotes have volume/oi/depth = 0 and `last_trade_time` null. `option_chain` returns expiries and strikes (NIFTY weekly, step 50); `search` get_by_id returns `lot_size`. Historical 5-minute and day candles work. Option depth/volume during live hours still to be verified.

Kite Connect quote fields (per Kite Connect v3 docs; confirm the MCP returns them during setup tests): `last_price`, `last_quantity`, `last_trade_time`, `timestamp`, `volume`, `average_price` (VWAP for the day), `buy_quantity`, `sell_quantity`, `oi`, `oi_day_high`, `oi_day_low`, `net_change`, `ohlc`, `lower/upper_circuit_limit`, `depth` (5 levels bid/ask).
Instrument fields: `tradingsymbol`, `name`, `expiry`, `strike`, `lot_size`, `tick_size`, `instrument_type` (CE/PE/FUT), `segment`, `exchange`.
Historical candles: OHLCV (+ OI when requested) for minute/3/5/10/15/30/60-minute/day intervals.

Rate limits (Kite Connect docs): quote ~1 req/s with up to 500 instruments per call; historical ~3 req/s. Batch option-chain quotes in one call per expiry where possible. On HTTP 429/limit errors: back off 2s, 4s, 8s then mark DATA UNAVAILABLE.

Session expiry: Kite sessions expire daily (around 06:00 IST next day per Kite docs). A run that gets an auth/token error must emit `DATA UNAVAILABLE — Kite login required` and must not try to automate login.

## NOT provided by Kite (must be CALCULATED or marked UNAVAILABLE)
- Option chain: built by the bot from `market` (mode=search) (strikes/expiry) + `market` (mode=quote) (CALCULATED assembly).
- IV and Greeks: Black-Scholes on option mid price, spot (or futures) price, time to expiry (calendar days/365, expiry 15:30 IST), risk-free rate (config). Label CALCULATED. If bid/ask is missing or IV does not converge → UNAVAILABLE.
- PCR (OI and volume), max pain, OI change vs previous run, VWAP of index (index has no volume → use futures `average_price` or mark UNAVAILABLE), EMAs, RSI, MACD, pivots — all CALCULATED.
- India VIX: try `NSE:INDIA VIX` via Kite; else UNAVAILABLE.
- F&O ban list, holidays, circulars: EXTERNAL (nseindia.com).
- News, macro, global markets: EXTERNAL (see financial-news-intelligence).

## Provenance tag on every field
`source` · `retrieved_at` (IST) · `market_timestamp` · `age_sec` · `type` = DIRECT | CALCULATED | EXTERNAL | CONFIG.
