"""6-level market regime for swing research (APPROVED 07 Dec 2026). Stdlib only.

Input JSON: output of indicators.py for NSE:NIFTY 50 under "nifty50" (status OK required),
optional "vix" {"value": 14.2, "change_5d_pct": 8.0, "timestamp": "..."},
optional "breadth" {"advances": 310, "declines": 180, "used": 498},
optional "config" {"vix_caution": 20, "vix_high": 25}.
Regimes: STRONG_BULLISH, BULLISH, SIDEWAYS, BEARISH, STRONG_BEARISH, HIGH_VOLATILITY_UNCERTAIN.
High volatility overrides trend when VIX > vix_high, or VIX > vix_caution and rising > 15% in 5 days.
"""
import json, sys

def regime(inp):
    n = inp.get("nifty50") or {}
    if n.get("status") != "OK":
        return {"regime": "UNAVAILABLE", "new_buy_allowed": False, "reasons": ["NIFTY 50 indicators unavailable"]}
    d, w = n["daily"], n["weekly"]; st = n.get("stats", {})
    c, e20, e50, e200 = d["close"], d["ema20"], d["ema50"], d["ema200"]
    adx = d.get("adx14"); pdi, ndi = d.get("plus_di"), d.get("minus_di")
    cfg = {"vix_caution": 20, "vix_high": 25, "adx_strong": 25, "ad_strong": 1.5, "vix_spike_5d_pct": 15}; cfg.update(inp.get("config") or {})
    reasons, flags = [], []
    if None in (e20, e50, e200):
        return {"regime": "UNAVAILABLE", "new_buy_allowed": False, "reasons": ["EMA20/50/200 unavailable (need >= 200 daily bars)"]}
    bull_stack = c > e20 > e50 > e200; bear_stack = c < e20 < e50 < e200
    wk = w.get("trend")
    br = inp.get("breadth") or {}
    adr = (br["advances"] / max(br["declines"], 1)) if br.get("advances") is not None else None
    if bull_stack and wk == "UPTREND" and adx and adx >= cfg["adx_strong"] and pdi and ndi and pdi > ndi and (adr is None or adr >= cfg["ad_strong"]):
        rg = "STRONG_BULLISH"; reasons.append("close>EMA20>EMA50>EMA200, weekly UPTREND, ADX>=25 with +DI>-DI" + ("" if adr is None else f", A/D {adr:.2f}>=1.5"))
    elif c > e50 > e200 and wk != "DOWNTREND":
        rg = "BULLISH"; reasons.append(f"close {c} > EMA50 {e50} > EMA200 {e200}; weekly {wk}")
    elif bear_stack and wk == "DOWNTREND" and adx and adx >= cfg["adx_strong"] and ndi and pdi and ndi > pdi:
        rg = "STRONG_BEARISH"; reasons.append("close<EMA20<EMA50<EMA200, weekly DOWNTREND, ADX>=25 with -DI>+DI")
    elif c < e50 < e200 and wk in ("DOWNTREND", "DOWNTREND_WEAK"):
        rg = "BEARISH"; reasons.append(f"close {c} < EMA50 {e50} < EMA200 {e200}; weekly {wk}")
    else:
        rg = "SIDEWAYS"; reasons.append(f"mixed: close {c}, EMA20 {e20}, EMA50 {e50}, EMA200 {e200}, weekly {wk}")
    trend_regime = rg
    v = inp.get("vix") or {}
    if v.get("value") is not None:
        val, ch = float(v["value"]), v.get("change_5d_pct")
        if val > cfg["vix_high"] or (val > cfg["vix_caution"] and ch is not None and ch > cfg["vix_spike_5d_pct"]):
            rg = "HIGH_VOLATILITY_UNCERTAIN"; reasons.append(f"India VIX {val} (5d {ch}%) overrides trend regime {trend_regime}")
        elif val > cfg["vix_caution"]:
            flags.append(f"VIX CAUTION: {val} > {cfg['vix_caution']}")
    else:
        flags.append("India VIX UNAVAILABLE: volatility override not evaluated")
    allowed = rg in ("STRONG_BULLISH", "BULLISH", "SIDEWAYS")
    gate = {"STRONG_BULLISH": "BUY CANDIDATE allowed", "BULLISH": "BUY CANDIDATE allowed",
            "SIDEWAYS": "BUY CANDIDATE allowed after full validation (same gate as the former NEUTRAL regime)",
            "BEARISH": "No new BUY CANDIDATE (exceptional setup needs explicit evidence and is labelled WAIT FOR CONFIRMATION)",
            "STRONG_BEARISH": "No new BUY CANDIDATE; NO TRADE default; review holdings for EXIT REVIEW",
            "HIGH_VOLATILITY_UNCERTAIN": "WATCHLIST only; review holdings for REDUCE RISK"}[rg]
    return {"type": "CALCULATED", "regime": rg, "trend_regime": trend_regime, "new_buy_allowed": allowed,
            "gate": gate, "reasons": reasons, "flags": flags, "nifty_last_bar": d.get("last_bar"),
            "breadth_ad_ratio": round(adr, 2) if adr is not None else None,
            "note": "Research thresholds, not predictive rules."}

if __name__ == "__main__":
    print(json.dumps(regime(json.loads(sys.stdin.read())), indent=1))
