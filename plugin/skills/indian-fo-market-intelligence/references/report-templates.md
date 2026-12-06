# Report templates

All reports start with: Date · Run time IST · Market status (+source) · Kite MCP status · Data freshness · Skills invoked.
All reports end with: Data gaps · Sources (with URLs and retrieval times) · Disclaimer.
Never present a hypothetical/research signal as an executed trade.

## Pre-market (08:30–09:15 IST)
1. Global overview: US close (S&P 500, Nasdaq, Dow), Asia open (Nikkei, Hang Seng, KOSPI), GIFT Nifty if a licensed/public source is available (else "UNAVAILABLE"), crude (Brent), USD/INR, US 10Y — each EXTERNAL with source + time.
2. Previous session: NIFTY / BANKNIFTY / FINNIFTY OHLC, change, India VIX (Kite `NSE:INDIA VIX` if available) — DIRECT.
3. Outlook per index: bias + reasons (no price predictions stated as facts).
4. News & events today (financial-news-intelligence output).
5. Key levels: previous high/low/close, pivot (CALCULATED, classic floor pivots), weekly high/low.
6. Expected volatility: India VIX-implied daily move = spot × VIX/100/√252 (CALCULATED).
7. Scenarios: if-then scenarios mapped to predefined strategies; no signals before 09:30.

## Intraday (hourly)
1. Trend per index (technical-analysis summary).
2. Options-chain changes since last run: PCR, top OI build-up/unwinding strikes, IV change.
3. Validated opportunities (signal blocks) or `NO TRADE` with reasons.
4. Status of open research signals (entry/target/SL observed via candles).
5. Risk warnings (event risk, expiry, VIX spike, stale data).

## Post-market (after 15:30 IST)
1. Market summary (close, change, range, VIX).
2. Signals generated today (table).
3. Signals that reached entry; targets/SL observed (with candle evidence times).
4. Invalidated signals and why.
5. Strategy performance from observed data — labelled HYPOTHETICAL / PAPER; no profitability claims without a verified track record.
6. Data gaps and monitoring failures (missed runs, auth expiry, stale data).
7. Next-session watchlist and known events.
