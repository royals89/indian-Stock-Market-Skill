---
name: trading-signal-validation
description: Independent 13-point validation gate for every proposed Indian F&O research signal before release — session, eligibility, data freshness, contract/expiry validity, bid/ask liquidity, technical and options-chain evidence, news/event risk, SL/target maths, max loss, ₹10,000 BUY cap, risk/reward and missing data. Use whenever the F&O bot is about to publish a BUY or SELL idea, or the user asks "validate this signal", "is this trade setup valid". Any failure returns NO TRADE with reasons.
---

# Trading Signal Validation

Act as an independent checker. Re-derive; do not trust upstream conclusions. Re-fetch the option quote (`market` (mode=quote)) immediately before validating.

| # | Check | PASS condition |
|---|---|---|
| 1 | Market session | market_status OPEN (or SPECIAL with F&O trading) from a verified source; time within signal window |
| 2 | Instrument eligibility | underlying in configured list; stock options: in current NSE F&O list and not in F&O ban (EXTERNAL source + date) |
| 3 | Data current | underlying and option quote ages ≤ config limits; timestamps present |
| 4 | Contract valid | tradingsymbol exists in instruments today; expiry ≥ today; expiry-day rule respected; lot_size from instrument record |
| 5 | Liquidity | spread% ≤ limit; ask depth ≥ 2 × qty; volume and OI ≥ thresholds |
| 6 | Technical evidence | technical verdict CONFIRMED in the trade direction (or NEUTRAL for condor) with ≥ 3 PASS items |
| 7 | Options-chain evidence | strategy rule's chain conditions PASS on re-fetched data |
| 8 | News/event risk | news check ran (not UNAVAILABLE); event_risk not HIGH within validity window; no CONFIRMED adverse item |
| 9 | Maths consistent | BUY: SL < entry < T1 < T2 < T3; all on tick size; entry between bid and ask; recompute qty × prices and match |
| 10 | Max loss | computed, includes charges, gap-risk line present |
| 11 | Budget | BUY: total_premium + entry charges ≤ ₹10,000; spreads: margin known and shown as additional capital |
| 12 | Risk/reward | meets config at T1 and T2 |
| 13 | No critical gaps | every field of the signal block is filled; no UNAVAILABLE in a required field |

## Result
- 13/13 PASS → `Final validation status: PASSED 13/13`, release.
- Otherwise → convert to `NO TRADE` alert: list each failed check with the observed value. Never publish a partial signal.
Record the full table in the signal log entry.
