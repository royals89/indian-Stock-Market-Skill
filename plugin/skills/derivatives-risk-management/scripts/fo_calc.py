#!/usr/bin/env python3
"""Deterministic F&O research calculator (no network, no broker calls).
Usage: python3 fo_calc.py size '<json>' | iv '<json>' | validate '<json>'
All outputs are CALCULATED; inputs must come from DIRECT/CONFIG data."""
import json, math, sys

def _ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))
def _npdf(x): return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)

def bs_price(S, K, T, r, sigma, kind):
    if T <= 0 or sigma <= 0:
        return max(0.0, S - K) if kind == "CE" else max(0.0, K - S)
    d1 = (math.log(S / K) + (r + sigma * sigma / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if kind == "CE":
        return S * _ncdf(d1) - K * math.exp(-r * T) * _ncdf(d2)
    return K * math.exp(-r * T) * _ncdf(-d2) - S * _ncdf(-d1)

def greeks(S, K, T, r, sigma, kind):
    d1 = (math.log(S / K) + (r + sigma * sigma / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    delta = _ncdf(d1) if kind == "CE" else _ncdf(d1) - 1
    gamma = _npdf(d1) / (S * sigma * math.sqrt(T))
    vega = S * _npdf(d1) * math.sqrt(T) / 100
    if kind == "CE":
        theta = (-S * _npdf(d1) * sigma / (2 * math.sqrt(T)) - r * K * math.exp(-r * T) * _ncdf(d2)) / 365
    else:
        theta = (-S * _npdf(d1) * sigma / (2 * math.sqrt(T)) + r * K * math.exp(-r * T) * _ncdf(-d2)) / 365
    return dict(delta=delta, gamma=gamma, theta_per_day=theta, vega_per_volpt=vega)

def implied_vol(price, S, K, T, r, kind, lo=0.01, hi=3.0, tol=1e-4):
    intrinsic = max(0.0, S - K) if kind == "CE" else max(0.0, K - S)
    if T <= 0 or price <= intrinsic:
        return None
    if not (bs_price(S, K, T, r, lo, kind) <= price <= bs_price(S, K, T, r, hi, kind)):
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if bs_price(S, K, T, r, mid, kind) > price: hi = mid
        else: lo = mid
        if hi - lo < tol: break
    return (lo + hi) / 2

def tick(x, t): return round(round(x / t) * t, 2)

def size_buy(p):
    """p: entry, bid, ask, lot_size, tick, delta, gamma, trig_u, inval_u, targets_u[3],
    charges_entry, charges_rt, budget, max_sl_pct, min_rr_t1, min_rr_t2"""
    out, reasons = {}, []
    entry, lot = p["entry"], int(p["lot_size"])
    if not (p["bid"] <= entry <= p["ask"]): reasons.append("entry outside bid/ask")
    cpl = entry * lot
    lots = int((p["budget"] - p["charges_entry"]) // cpl) if cpl > 0 else 0
    if lots < 1:
        return dict(verdict="REJECT", reasons=[f"one lot costs {cpl:.2f} + charges > budget {p['budget']}"])
    qty = lots * lot
    total = entry * qty
    if total + p["charges_entry"] > p["budget"]: reasons.append("budget exceeded")
    d, g = abs(p["delta"]), p["gamma"]
    risk_u = abs(p["trig_u"] - p["inval_u"])
    sl_raw = entry - d * risk_u
    sl_cap = entry * (1 - p["max_sl_pct"])
    if sl_raw < sl_cap: reasons.append(f"delta-mapped SL {sl_raw:.2f} looser than cap {sl_cap:.2f}")
    sl = tick(max(sl_raw, p["tick"]), p["tick"])
    tg = [tick(entry + d * abs(tu - p["trig_u"]) + 0.5 * g * (tu - p["trig_u"]) ** 2, p["tick"]) for tu in p["targets_u"]]
    if not (sl < entry < tg[0] < tg[1] < tg[2]): reasons.append("SL/entry/targets not ordered")
    max_loss = (entry - sl) * qty + p["charges_rt"]
    profits = [(t - entry) * qty - p["charges_rt"] for t in tg]
    rr = [pr / max_loss if max_loss > 0 else None for pr in profits]
    if rr[0] is None or rr[0] < p["min_rr_t1"]: reasons.append(f"RR T1 {rr[0]:.2f} < {p['min_rr_t1']}")
    if rr[1] is None or rr[1] < p["min_rr_t2"]: reasons.append(f"RR T2 {rr[1]:.2f} < {p['min_rr_t2']}")
    out.update(lots=lots, qty=qty, total_premium=round(total, 2), remaining_budget=round(p["budget"] - total - p["charges_entry"], 2),
               stop_loss=sl, targets=tg, max_loss=round(max_loss, 2), gap_risk_max_loss=round(total + p["charges_rt"], 2),
               profits=[round(x, 2) for x in profits], rr=[round(x, 2) for x in rr],
               verdict="ACCEPT" if not reasons else "REJECT", reasons=reasons)
    return out

if __name__ == "__main__":
    cmd, arg = sys.argv[1], json.loads(sys.argv[2])
    if cmd == "size": print(json.dumps(size_buy(arg), indent=1))
    elif cmd == "iv":
        iv = implied_vol(arg["price"], arg["S"], arg["K"], arg["T"], arg["r"], arg["kind"])
        res = {"iv": iv}
        if iv: res.update(greeks(arg["S"], arg["K"], arg["T"], arg["r"], iv, arg["kind"]))
        print(json.dumps(res, indent=1))
