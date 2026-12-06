# Alerts and signal format

## Alert types (exactly one per alert, first line)

`NEW SIGNAL` · `ENTRY TRIGGERED` · `TARGET REACHED` · `STOP-LOSS REACHED` · `SIGNAL INVALIDATED` · `DATA UNAVAILABLE` · `NO TRADE`

Line 1 format (fits a phone preview): `<TYPE> | <underlying> <strike><CE/PE> <expiry DDMMM> | <one key number> | <HH:MM IST>`
Example shape only: `NEW SIGNAL | NIFTY <strike>CE <expiry> | entry ≤ ₹<x> SL ₹<y> | <time> IST`

Every alert ends with: "Research alert only. Not investment advice. No order placed."

## De-duplication

- Key = `signal_id + alert_type`. Never emit the same key twice.
- `NO TRADE` and `DATA UNAVAILABLE`: emit at most once per run mode per day unless the reason changes.
- Before emitting, read the signal log (see audit-log.md). If the log is unreadable, say so and emit only NEW SIGNAL / DATA UNAVAILABLE.
- Polling caveat: ENTRY/TARGET/SL status is determined from the run's snapshot and the 1-minute/5-minute candle high/low since the previous run (via `market` (mode=historical)). State "observed via candles between <t1> and <t2>", never "triggered at tick".

## Signal ID

`FO-YYYYMMDD-<UNDERLYING>-<STRIKE><CE|PE>-<HHMM>` (time of the run that created it, IST).

## Required signal block (every field; `UNAVAILABLE` if unknown → validation fails)

```
INDIAN F&O TRADE SIGNAL
* Signal ID:
* Date:
* Time (IST):
* Underlying:
* Instrument: (Kite tradingsymbol)
* Direction: BULLISH / BEARISH / NEUTRAL
* Strategy: (one of the 12 predefined)
* Option type: CE / PE
* Strike price:
* Expiry:
* Lot size: (DIRECT from instruments data)
* Number of lots:
* Current market price: (LTP, DIRECT)
* Bid: (best bid, DIRECT depth)
* Ask: (best ask, DIRECT depth)
* Recommended entry: (limit price; BUY entry ≤ ask at signal time)
* Stop-loss:
* Target 1:
* Target 2:
* Target 3:
* Total premium/debit: (entry × lot size × lots)
* Estimated charges: (round trip, source + retrieval time)
* Maximum loss: (BUY: (entry − SL) × qty + charges; gap risk to full premium stated separately)
* Potential profit at each target: (net of estimated charges)
* Risk/reward: (T1, T2, T3)
* Required capital: (BUY: premium + charges; spreads: margin from Kite/Zerodha calculator if available else UNAVAILABLE)
* Technical confirmation:
* Options-chain confirmation:
* News impact:
* Market trend:
* Trade validity: (until HH:MM IST or condition)
* Invalidation condition:
* Data source: (tool names + external URLs)
* Data timestamp: (market timestamp of quotes)
* Data freshness: (age in seconds at signal time)
* Confidence assessment: (evidence-based: HIGH/MEDIUM/LOW with the reasons; no invented percentages)
* Final validation status: PASSED 13/13 (else this block must not be published)
```
