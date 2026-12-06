---
name: options-strategy-research
description: Evaluates only the 12 predefined Indian F&O strategies (BUY NIFTY/BANKNIFTY/stock CE or PE, bull call spread, bear put spread, defined-risk bear call and bull put spreads, iron condor, NO TRADE) against their fixed entry, confirmation and risk rules. Use when the F&O bot must pick a strategy from technical, options-chain and news evidence, or the user asks "which strategy fits now", "should I buy CE or PE". Never invents strategies or changes rules without approval.
---

# Options Strategy Research

Load `references/strategy-rules.md`. Evaluate every strategy's conditions in the listed order. Select the first whose conditions all PASS; if none, select **NO TRADE**.

## Inputs
technical-analysis verdict and levels, options-chain-intelligence output, news event_risk and bias, config, current time, open-signal count.

## Procedure
1. Global gates (any FAIL → NO TRADE): market OPEN; time between config `no_new_signals_before_ist` and `no_new_buy_signals_after_ist`; event_risk ≠ HIGH within the next 60 minutes; open research signals < config max; daily pause rules not triggered.
2. For each strategy in order, evaluate each rule → PASS/FAIL/UNAVAILABLE with the value. UNAVAILABLE counts as FAIL.
3. Strike selection for BUY: the strike with |Δ| in 0.40–0.60 (nearest to 0.50), passing liquidity, whose 1-lot cost ≤ ₹10,000 incl. charges. If ATM is too expensive for one lot within budget, try the next strike OTM only if |Δ| ≥ 0.35; otherwise reject (do not go deep OTM to fit the budget).
4. Output the chosen strategy, legs (strike, type, expiry, side), the rules table, and every rejected strategy with its first failing rule.

Do not alter thresholds. Rule changes require the user's approval in chat; record approval date in strategy-rules.md.
