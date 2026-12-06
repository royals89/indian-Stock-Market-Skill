---
name: options-chain-intelligence
description: Builds and analyses NSE option chains from Kite MCP instrument and quote data — CE/PE OI and change in OI, volume, liquidity, PCR, ATM/ITM/OTM strikes, IV and Greeks (calculated by Black-Scholes, labelled), max pain from verified OI, bid/ask spread, execution feasibility and expiry analysis. Use when the F&O bot analyses derivatives positioning or the user asks "NIFTY option chain", "PCR now", "where is OI build-up", "IV of BANKNIFTY ATM". Never invents OI, IV or Greeks.
---

# Options-Chain Intelligence

Kite has no option-chain endpoint. Assemble it, label it CALCULATED (assembly) with DIRECT fields inside.

## Build the chain
1. `market` (mode=search) for the underlying in NFO, instrument_type CE/PE. Collect expiries; pick nearest valid expiry (and next if config excludes expiry-day buying).
2. Spot S from live-market-analysis. ATM = strike nearest S (strike step from the instrument list, not assumed).
3. Select ATM ± 10 strikes for each of CE and PE.
4. One batched `market` (mode=quote) call per expiry (≤ 500 instruments). Keep: last_price, depth best bid/ask + qty, volume, oi, oi_day_high/low, timestamp, lot_size (from instrument data).
5. Persist a compact snapshot (strike, CE/PE oi, volume, ltp) in the run output so the next run can compute ΔOI. ΔOI vs previous day: oi − (oi at previous close from daily historical candle with OI, if available) else UNAVAILABLE.

## Analysis
- PCR_OI = ΣPE oi / ΣCE oi over the selected strikes (state the strike range). PCR_vol similarly.
- OI build-up classification per strike: price↑ OI↑ long build-up; price↓ OI↑ short build-up; price↑ OI↓ short covering; price↓ OI↓ long unwinding (use option LTP change and ΔOI).
- Highest CE OI strike = resistance marker; highest PE OI = support marker (as positioning evidence, not certainty).
- Max pain: only if every strike in range has a DIRECT oi value; compute Σ writer payout at each candidate expiry price; else "UNAVAILABLE".
- IV: solve Black-Scholes (European; NSE index options are European) for mid = (bid+ask)/2, T = (expiry 15:30 IST − now)/365 days, r from config, q = 0. Bisection 0.01–3.00, tolerance 0.0001. No bid or ask → IV UNAVAILABLE.
- Greeks from that IV: Δ, Γ, Θ (per day), Vega (per 1 vol point). Label CALCULATED (BS, r=<x>, T=<y>).
- IV skew: ATM IV vs 25-delta CE/PE IV.
- Liquidity score per contract: spread% = (ask − bid)/mid; depth at best; volume; OI — compare against config thresholds → PASS/FAIL with reason.
- Expiry analysis: days to expiry, theta burden per hour for ATM, expiry-day flag.

## Output
Chain table (strike, CE/PE: ltp, bid, ask, spread%, oi, ΔOI, volume, IV, Δ), plus `pcr_oi, pcr_vol, max_pain|UNAVAILABLE, oi_support, oi_resistance, iv_atm, skew, buildup_summary, liquid_candidates[], data_quality{}`.
