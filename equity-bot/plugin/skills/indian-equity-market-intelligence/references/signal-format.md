# Signal format (APPROVED field list)

Signal ID format: `EQ-YYYYMMDD-<SYMBOL>-<n>` (n = run sequence). Missing value → write `UNAVAILABLE` and the signal cannot be BUY.

```
INDIAN EQUITY SWING TRADE SIGNAL — RESEARCH ONLY, NOT AN EXECUTED TRADE
* Signal ID:
* Date:
* Time (IST):
* Exchange:
* Company:
* Symbol:
* Sector:
* Current price:            <value> (DIRECT, Kite quote, <timestamp>)
* Market trend:             <NIFTY 50 regime + sector trend>
* Strategy:                 <one of the 9 predefined>
* Recommendation:           BUY CANDIDATE / WAIT FOR CONFIRMATION / WATCHLIST / HOLD / MONITOR / REDUCE RISK REVIEW REQUIRED / EXIT REVIEW REQUIRED / AVOID / NO TRADE (research label, not an order)
* Entry price:
* Entry range:              <low – high>
* Entry trigger:            <e.g. trade above 1,234.5 within 3 sessions>
* Stop-loss:                <price> (<basis>) 
* Target 1:                 <price> (<basis>)
* Target 2:
* Target 3:
* Expected holding period:  short 2–5 / normal 5–15 / extended 15–30 sessions (research horizon)
* Maximum allocation:       ₹10,000
* Recommended quantity:     <whole shares>
* Total investment:         ₹<qty × entry> (+ buy charges ₹x = outlay ₹y; remaining ₹z)
* Estimated charges:        buy ₹x; round trip at SL ₹a / T1 ₹b / T2 ₹c / T3 ₹d (CALCULATED, Zerodha delivery schedule)
* Maximum planned loss:     ₹<(entry−SL)×qty + charges> = <x>% of the ₹10,000 allocation (excludes gap-down beyond stop)
* Potential profit:         T1 ₹ / T2 ₹ / T3 ₹ (net of charges)
* Risk/reward:              T1 x / T2 y / T3 z (net)
* Technical evidence:       monthly / weekly / daily trend, EMA20/50/200, RSI, MACD, ADX, structure, levels
* Fundamental evidence:
* Volume evidence:
* Sector strength:
* News and event risks:     results date, corporate actions, news (with URLs)
* Invalidation condition:
* Exit condition:
* Data source:
* Data timestamp:
* Data freshness:           <age / candle date> — FRESH / STALE
* Evidence grade:           A / B / C
* Validation status:        BUY CANDIDATE 14/14 | <label> (<failed checks>)
* Stop/targets type:        AI-SUGGESTED (not broker orders)
```
