---
name: derivatives-risk-management
description: Capital-protection calculations for NSE options research signals — lot-size based position sizing under the ₹10,000 total BUY premium cap, charges, stop-loss, targets, risk/reward, max loss, spread margin and additional capital, liquidity/volatility/expiry/event/gap risk and consecutive-loss controls. Use when the F&O bot sizes a trade, or the user asks "how many lots fit ₹10,000", "max loss on this", "risk reward". Rejects anything breaching configured limits.
---

# Derivatives Risk Management

All arithmetic shown step by step. Run `scripts/fo_calc.py size '<json>'` (sizing/SL/targets/RR) and `scripts/fo_calc.py iv '<json>'` (IV + Greeks) when a shell is available, and quote its output; if no shell, compute by hand with the same formulas. Lot size is DIRECT from the instrument record of that exact contract.

## BUY (CE/PE) sizing
1. entry = recommended limit price (≤ best ask at signal time; never below best bid).
2. cost_per_lot = entry × lot_size.
3. charges_entry_est, charges_round_trip_est from config charges procedure (state rates + source + retrieval time).
4. lots = floor((10,000 − charges_entry_est) / cost_per_lot). lots = 0 → REJECT "one lot exceeds ₹10,000 budget (cost ₹x)".
5. total_premium = entry × lot_size × lots. Check total_premium + charges_entry_est ≤ 10,000 → else REJECT.
6. remaining_budget = 10,000 − (total_premium + charges_entry_est).
7. Stop-loss (premium) = entry − |Δ| × (entry_trigger_underlying − invalidation_underlying) (CALCULATED), floored at tick size, and not looser than entry × (1 − config buy_stop_loss_max_pct). If the Δ-mapped SL is looser than the cap → REJECT (setup too wide), don't silently tighten.
8. Targets T1–T3 (premium) = entry + |Δ|·ΔS + ½·Γ·ΔS² for each underlying target distance ΔS, rounded to tick. Label CALCULATED (Δ-Γ approximation; theta ignored — state it).
9. max_loss_at_SL = (entry − SL) × qty + charges_round_trip_est. gap_risk_max_loss = total_premium + charges (state separately).
10. profit_at_Tk = (Tk − entry) × qty − charges_round_trip_est.
11. RR_k = profit_at_Tk / max_loss_at_SL. Fails config min RR at T1 or T2 → REJECT.

## Spreads / condors
- net debit or credit from executable sides (buy at ask, sell at bid).
- max loss and max profit formulas per strategy-rules.md, net of charges.
- Margin: use an official Zerodha/NSE margin source available in-session; if none returns a value → `margin: UNAVAILABLE` → REJECT (NO TRADE). Never estimate SPAN by hand.
- Always print "ADDITIONAL CAPITAL REQUIRED: ₹<margin> (outside the ₹10,000 BUY budget)".

## Risk flags (each LOW/MEDIUM/HIGH with reason)
liquidity (spread%, depth vs qty) · volatility (VIX level/change, IV vs median) · expiry (DTE, expiry day, theta per hour) · event (news event_risk) · gap (overnight: research signals are intraday; flag if validity extends past 15:15) · concentration (same underlying as an open signal).
Any HIGH in liquidity or event → REJECT.

## Session controls (read signal log)
consecutive observed SL hits, daily observed loss, signals today, open signals → compare with config; breach → NO TRADE for the remainder of the session with reason.

## Output
`sizing{lot_size, lots, qty, entry, total_premium, charges, remaining_budget}, sl, targets[3], max_loss, gap_risk_max_loss, profits[3], rr[3], margin|null, additional_capital|null, flags{}, verdict: ACCEPT|REJECT, reasons[]`.
