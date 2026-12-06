# Market session verification

Run before collecting any market data.

1. Get current time in Asia/Kolkata (`TZ=Asia/Kolkata date` or equivalent). Record it.
2. Weekend (Sat/Sun) → CLOSED unless step 3 finds an NSE-announced special session for today (e.g. Muhurat trading, Budget-day Saturday session, mock/DR sessions are NOT trading sessions).
3. Holiday check, in this order, stopping at the first source that answers:
   a. Official NSE holiday list for the current year, Equity Derivatives (F&O) segment, from nseindia.com ("Trading Holidays"). Use a normal page fetch; do not bypass bot protection or scrape against terms. If the fetch is blocked, go to (b).
   b. Web search for the NSE circular for "trading holidays <year>" on nseindia.com / nsearchives.nseindia.com, or a special-session circular for today.
   c. Kite MCP evidence: `market` (mode=ohlc) / `market` (mode=quote) on `NSE:NIFTY 50`. If the latest timestamp is from a previous date after 09:20 IST on a weekday, treat as probable holiday and say "probable holiday — calendar not verified".
   If none answer: status `UNVERIFIED` → produce the report but no signals.
4. Session windows (normal day): pre-open 09:00–09:08, normal market 09:15–15:30, closing session 15:40–16:00 (cash only). F&O trades 09:15–15:30. Special sessions use the times in their NSE circular.
5. Output: `market_status` = OPEN / PRE_OPEN / CLOSED / HOLIDAY(<name>) / SPECIAL(<name, hours>) / UNVERIFIED, with `source` and `checked_at`.
6. If HOLIDAY/CLOSED: produce a status report (reason, next trading day, any global events worth noting). Do not produce intraday signals or pretend the market is open.
