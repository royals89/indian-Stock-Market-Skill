# Report templates

All reports: first line = most important item. Header: `Mode | Date | Run time IST | Market status (source) | Kite session status | Broker sync status | Data as-of | DRY RUN or LIVE RUN`. Every alert carries one tag: BROKER-CONFIRMED / MARKET-DATA OBSERVATION / AI-GENERATED WARNING. Footer: data gaps, missed runs, disclaimer "Research only. Not investment advice. No orders placed."

## Pre-market (08:30–09:15)
1. Global overview: US close, Asia now, crude, USD/INR, US 10Y (EXTERNAL, with timestamps).
2. Indian outlook: NIFTY 50 / NIFTY 500 previous close & trend (daily/weekly), India VIX, FII/DII previous day.
3. Important news & today's events (results, RBI, data releases) with URLs.
4. Swing watchlist: tracked setups with entry triggers for today; open research positions with SL/targets.
4a. Holdings: overnight changes, results/ex-dates within 5 sessions, holdings below AI stop at previous close.
5. No new BUY signals before the open.

## Market-hours check (tracking only)
Broker: new orders, partial/complete fills, rejections, cancellations since the last snapshot (BROKER-CONFIRMED). Holdings near AI stop or at targets (MARKET-DATA OBSERVATION / AI-GENERATED WARNING).
Per tracked item: last price (quote timestamp), entry trigger hit? SL hit? T1/T2/T3 hit? invalidation? material change (gap > 3%, volume spike > 3×, circuit)? Status changes only; if nothing changed: one line "No material change in N tracked items (as of HH:MM IST)". Never new signals.

## Post-market (after 15:45)
1. Market summary: indices, breadth (CALCULATED), sectors ranked, VIX, regime.
2. Validated BUY signals (full format).
3. Watchlist (near-setups with exact triggers) and breakdown watchlist.
4. Tracked research positions update (PAPER OBSERVATION: entry/SL/target events with candle evidence).
5. Rejected candidates with the failed check.
6. Announcements reviewed; results calendar next 5 sessions for watchlist names and holdings.
7. Lists: Top 10 research candidates, Top 5 technical setups, Top 5 fundamentally strong, AVOID/WATCHLIST, existing holding alerts.
8. Broker: orders and fills today (in scope), holdings P&L, holding risk table (AI stop vs broker-side stop), out-of-scope count.
9. Data quality: coverage line, DQ failures, stale data, failed calls.

## Weekly (Saturday)
Weekly index & sector performance and trend, sector rotation table, breadth trend, regime history, portfolio review (holdings P&L, sector exposure, journal revisions, missing plans), performance analytics (ACTUAL and HYPOTHETICAL separately, with sample-size status), underperforming setups, watchlist refresh, next week's events.

## Sector strength
Sector index table: 1D, 1W, 1M % change, position vs EMA20/50 (daily), RS vs NIFTY 500 (20D), rank. Sector indices via Kite: NIFTY BANK, NIFTY IT, NIFTY AUTO, NIFTY PHARMA, NIFTY FMCG, NIFTY METAL, NIFTY REALTY, NIFTY ENERGY, NIFTY MEDIA, NIFTY PSU BANK, NIFTY FIN SERVICE, NIFTY INFRA, NIFTY CONSUMPTION — confirm each symbol with `search` on first use; missing → UNAVAILABLE.
