# Adjustment rules (factor multiplies pre-ex-date prices; volume is divided by it)

| Type | Price factor | Volume factor | Source of inputs |
|---|---|---|---|
| Split (FV old → new) | new_fv / old_fv | old_fv / new_fv | Filed face values |
| Bonus a:b (a new for every b held) | b / (a + b) | (a + b) / b | Filed ratio |
| Rights a:b at issue price P | TERP / cum, TERP = (cum·b + P·a)/(a + b); cum = close before ex-date | 1 / factor | Filed ratio + price; cum from candles |
| Rights with P ≥ cum | 1 (no dilution) | 1 | — |
| Demerger (price continuity) | discovered_price / cum_price | 1 / factor | Exchange special pre-open session on the ex-date (NSE/BSE circular or market data with official source) |
| Demerger (cost basis) | not a price factor: retained_cost_pct → journal cost basis only | — | Company's cost-of-acquisition apportionment filing (tax guidance) |
| Dividend | 1 for signals; TRI only | 1 | Filed amount |
| Merger (acquirer side), symbol change, ISIN change | 1; identity chain | 1 | Filing / scheme |

Series check (`verify_series`): r = ex-date open / prior close. |ln r| ≤ 0.10 and closer to 1 than to the factor → ADJUSTED; |ln r − ln f| ≤ 0.10 and closer to the factor → UNADJUSTED; otherwise INCONSISTENT (RESTRICTED). Factors with |ln f| < 0.02 → NOT_APPLICABLE.

Kite historical candles: whether a given series is already adjusted is checked per action with `verify_series`; never assumed.
