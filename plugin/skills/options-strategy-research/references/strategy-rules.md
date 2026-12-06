# Predefined strategy rules

Status: **PROPOSED v0.1 — awaiting Ranjith's approval.** Until approved, every signal must carry "rules: PROPOSED v0.1".
Thresholds referenced by name live in the orchestrator's config.md.

| # | Strategy | Entry conditions (all must PASS) | Exit / risk |
|---|---|---|---|
| 1 | BUY NIFTY CE | technical BULLISH_CONFIRMED on NIFTY; PCR_OI ≥ 0.9 or rising since last run; PE OI build-up at/below ATM (short build-up absent in CE ATM±1); IV_ATM not > 1.3 × its 5-session median (if median UNAVAILABLE → state it, rule FAILS); liquidity PASS; event_risk ≠ HIGH | SL = premium at underlying invalidation (Δ-mapped) capped at config max SL %; T1/T2/T3 from underlying targets |
| 2 | BUY NIFTY PE | mirror of 1 (BEARISH_CONFIRMED; PCR_OI ≤ 1.1 or falling; CE OI build-up at/above ATM) | as 1 |
| 3 | BUY BANKNIFTY CE | as 1 on BANKNIFTY; plus NIFTY trend not DOWN | as 1 |
| 4 | BUY BANKNIFTY PE | as 2 on BANKNIFTY; plus NIFTY trend not UP | as 1 |
| 5 | BUY stock CE | stock in today's NSE F&O list and not in ban; technical BULLISH_CONFIRMED on the stock; sector index trend not DOWN; no results/board meeting today unless explicitly event-traded (not allowed in v0.1); liquidity PASS with stock thresholds | as 1 |
| 6 | BUY stock PE | mirror of 5 | as 1 |
| 7 | Bull Call Spread | technical BULLISH but IV_ATM > 1.3 × median (premium expensive) or days-to-expiry ≤ 2; buy ATM CE, sell CE at underlying T1 strike; net debit ≤ ₹10,000 incl. charges; both legs liquidity PASS | max loss = net debit + charges; max profit = width × qty − debit − charges |
| 8 | Bear Put Spread | mirror of 7 | as 7 |
| 9 | Bear Call Spread (defined risk) | technical NEUTRAL or BEARISH; price below strongest CE-OI strike; sell CE at/above strongest CE-OI strike, buy CE ≥ 1 strike-step higher; credit ≥ 1/3 of width; margin known | max loss = (width − credit) × qty + charges; margin = ADDITIONAL capital, must be stated; margin UNAVAILABLE → FAIL |
| 10 | Bull Put Spread (defined risk) | mirror of 9 with PE and strongest PE-OI strike | as 9 |
| 11 | Iron Condor | technical NEUTRAL (RANGE) on 15-min for ≥ 1 h; VIX not rising > 5% today; event_risk LOW; days-to-expiry ≥ 2; short strikes outside strongest CE/PE OI strikes; each wing defined; total credit ≥ 1/3 of wider wing; margin known | max loss = (wider wing − total credit) × qty + charges; ADDITIONAL capital stated |
| 12 | NO TRADE | default when no strategy passes or any validation fails | — |

Spreads 9–11 are never funded from the ₹10,000 BUY budget. They are only published when margin and max loss are established; otherwise NO TRADE.
