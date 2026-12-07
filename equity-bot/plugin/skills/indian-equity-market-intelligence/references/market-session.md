# Market session verification (run first)

1. Record current time in Asia/Kolkata (`TZ=Asia/Kolkata date`).
2. Saturday/Sunday → CLOSED unless an NSE circular announces a special live session today (e.g. Muhurat trading, Budget-day session). Mock/DR sessions are not trading sessions.
3. Holiday check, stop at the first source that answers:
   a. NSE "Trading Holidays" page for the **Equity / Capital Market** segment of the current year (nseindia.com). Normal page fetch only; no bot-protection bypass.
   b. Web search for the NSE/BSE holiday circular for the year, or a special-session circular for today.
   c. Kite evidence: `market` quote on `NSE:NIFTY 50`; if after 09:20 IST on a weekday the quote `timestamp` is from a previous date → "probable holiday — calendar not verified".
   None answer → `market_status=UNVERIFIED` → report only, no signals.
4. Normal session: pre-open 09:00–09:08, continuous 09:15–15:30, closing session 15:40–16:00. Daily candle is complete after 15:30; use runs after ~15:45 for EOD analysis.
5. Output `market_status` = PRE_OPEN / OPEN / CLOSED / HOLIDAY(<name>) / SPECIAL(<name, hours>) / UNVERIFIED with `source` and `checked_at`.
6. BSE follows the same holiday list for equities in nearly all cases; if a BSE-listed-only stock is analysed and BSE status differs, say so.
