---
name: equity-risk-management
description: Capital and risk calculations for Indian cash-equity swing research under the Rs 10,000 maximum allocation per trade — whole-share quantity after a charges buffer, total investment, Zerodha delivery charges, stop-loss and target maths, maximum planned loss, net profit and risk/reward per target, remaining allocation, portfolio and sector concentration, liquidity, slippage, overnight gap, earnings and corporate-event risk. Use when the equity bot sizes a trade, or the user asks "how many shares for 10,000", "max loss on this swing", "risk reward for X". Rejects anything breaching limits; never changes limits.
---

# Equity risk management

## Purpose
Size every BUY idea within the approved Rs 10,000 allocation, compute all money values, and reject ideas that breach configured limits.

## Required inputs
Exchange, entry (top of entry range is used for sizing — conservative), stop-loss and T1–T3 from `equity-technical-analysis`; config thresholds; open research positions from the signal log (for concentration); event flags from `financial-news-intelligence`; quote (spread, circuit limits).

## Data sources
Config (`indian-equity-market-intelligence/references/config.md`), Kite quote, signal log. Charges schedule: zerodha.com/charges (retrieved 2026-12-07; re-verify monthly).

## Methodology
Run `python3 -I scripts/eq_calc.py` with JSON `{entry, stop_loss, targets:[t1,t2,t3], exchange, allocation:10000, min_rr_t1, min_rr_t2, max_sl_pct}`.
- charges_buffer = round-trip delivery charges on Rs 10,000.
- Quantity = FLOOR((10,000 − charges_buffer) / entry); reduce until qty×entry + buy charges ≤ 10,000.
- Investment = entry × qty. Planned price risk = (entry − SL) × qty. Maximum planned loss = price risk + round-trip charges at SL.
- Per target: gross, charges, net profit, net R:R = net profit / maximum planned loss.
- Remaining allocation = 10,000 − investment − buy charges.
Additional checks (here, not in the script):
- Concentration: open research positions < `max_open_research_positions`; same sector < `max_per_sector`.
- Liquidity/slippage: qty ≤ 1% of 20D average daily volume; spread ≤ `max_spread_pct`; note expected slippage = half spread.
- Overnight gap risk: report ATR14% and the largest gap-down in the last 60 sessions; state that loss can exceed the plan on a gap.
- Earnings/corporate event inside holding horizon → REJECT (blackout) or WATCHLIST.
- Circuit: entry or stop beyond today's circuit limits → REJECT.

## Output format
```
RISK — <SYMBOL> (CALCULATED, charges model Zerodha delivery 2026-12-07)
Entry <x> | SL <y> (<z>% ) | Qty <n> | Investment ₹ | Buy charges ₹ | Outlay ₹ | Remaining ₹
Risk/share ₹ | Planned price risk ₹ | Charges at SL ₹ | Maximum planned loss ₹
T1/T2/T3: price | net profit ₹ | net R:R
Concentration | Liquidity/slippage | Gap risk | Event risk
VERDICT: ACCEPT | REJECT (reasons)
```

## Validation rules
Never exceed Rs 10,000. Whole shares only. Never widen/tighten a stop or move targets to pass. Never apply a risk-% rule the user has not configured. Never change any limit.

## Error handling
Missing entry/SL/targets → REJECT "inputs missing". Script error → REJECT and report the error. Entry ≥ ~Rs 9,960 (one share + charges > allocation) → REJECT "unaffordable within ₹10,000".

## Example usage
"How many shares of a ₹412.50 stock with SL 389?" → 24 shares, ₹9,900 invested, max planned loss ≈ ₹600.79 (SIMULATED example from tests).

## Dependencies
Upstream `equity-technical-analysis`, `financial-news-intelligence`; downstream `equity-signal-validation`.
