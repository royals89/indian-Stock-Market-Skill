"""Cash-equity swing position sizing and charges (delivery / CNC).

Research calculator only. It never places orders.
Charges model: Zerodha equity delivery, retail individual, per
https://zerodha.com/charges (retrieved 2026-12-07). Re-verify if the page changes.
All results are ESTIMATES; the broker contract note is authoritative.
"""
import json, math, sys

CHARGES = {
    "brokerage": 0.0,                  # retail delivery: zero brokerage
    "stt_pct": 0.001,                  # 0.1% on buy and sell
    "txn_pct": {"NSE": 0.0000307, "BSE": 0.0000375},
    "sebi_per_rupee": 10 / 1e7,        # Rs 10 per crore
    "stamp_buy_pct": 0.00015,          # 0.015% buy side
    "gst_pct": 0.18,                   # on brokerage + SEBI + txn
    "dp_sell_per_scrip": 15.34,        # Rs 13 + 18% GST, once per scrip per sell day
}

def r2(x):
    return round(x + 1e-9, 2)

def leg_charges(value, side, exchange="NSE", c=CHARGES):
    """Charges for one leg (buy or sell) of a delivery trade of turnover `value`."""
    if exchange not in c["txn_pct"]:
        raise ValueError(f"unsupported exchange {exchange}")
    stt = value * c["stt_pct"]
    txn = value * c["txn_pct"][exchange]
    sebi = value * c["sebi_per_rupee"]
    gst = (c["brokerage"] + txn + sebi) * c["gst_pct"]
    stamp = value * c["stamp_buy_pct"] if side == "BUY" else 0.0
    dp = c["dp_sell_per_scrip"] if side == "SELL" and value > 0 else 0.0
    total = c["brokerage"] + stt + txn + sebi + gst + stamp + dp
    return {"stt": r2(stt), "txn": r2(txn), "sebi": r2(sebi), "gst": r2(gst),
            "stamp": r2(stamp), "dp": r2(dp), "total": r2(total)}

def round_trip(buy_value, sell_value, exchange="NSE"):
    b = leg_charges(buy_value, "BUY", exchange)["total"]
    s = leg_charges(sell_value, "SELL", exchange)["total"]
    return r2(b + s)

def size_position(p):
    """p: dict with entry, stop_loss, targets[3], exchange, allocation (default 10000),
    min_rr_t1, min_rr_t2, max_sl_pct (all from config). Returns verdict + full maths."""
    reasons = []
    entry = float(p["entry"]); sl = float(p["stop_loss"])
    tg = [float(t) for t in p["targets"]]
    ex = p.get("exchange", "NSE")
    alloc = float(p.get("allocation", 10000))
    out = {"inputs": {k: p[k] for k in p}, "type": "CALCULATED"}
    if alloc > 10000:
        reasons.append("allocation above approved Rs 10,000 limit")
    if entry <= 0 or sl <= 0:
        reasons.append("entry/stop-loss missing or non-positive")
        out.update(verdict="REJECT", reasons=reasons); return out
    if sl >= entry:
        reasons.append("stop-loss is not below entry (long only)")
    if len(tg) != 3 or not (entry < tg[0] < tg[1] < tg[2]):
        reasons.append("targets must be 3 levels strictly above entry and ascending")
    # Charges buffer = estimated round-trip charges on a full-allocation trade
    buffer = round_trip(alloc, alloc, ex)
    qty = math.floor((alloc - buffer) / entry) if entry < alloc else 0
    # Safety: investment + buy-side charges must not exceed allocation
    while qty > 0 and qty * entry + leg_charges(qty * entry, "BUY", ex)["total"] > alloc:
        qty -= 1
    if qty < 1:
        reasons.append(f"one share at {entry} plus charges exceeds Rs {alloc:,.0f}: unaffordable")
        out.update(verdict="REJECT", reasons=reasons, quantity=0, charges_buffer=buffer); return out
    inv = r2(qty * entry)
    buy_ch = leg_charges(inv, "BUY", ex)["total"]
    rps = r2(entry - sl)
    sl_pct = rps / entry
    max_sl = float(p.get("max_sl_pct", 0.10))
    if sl_pct > max_sl:
        reasons.append(f"stop distance {sl_pct:.2%} exceeds max {max_sl:.0%} (stop is never widened or tightened to fit)")
    charges_at_sl = round_trip(inv, qty * sl, ex)
    price_risk = r2(rps * qty)
    max_loss = r2(price_risk + charges_at_sl)
    tgt = []
    for i, t in enumerate(tg, 1):
        ch = round_trip(inv, qty * t, ex)
        gross = r2((t - entry) * qty)
        net = r2(gross - ch)
        rr = round(net / max_loss, 2) if max_loss > 0 else None
        tgt.append({"target": i, "price": t, "reward_per_share": r2(t - entry),
                    "gross_profit": gross, "charges": ch, "net_profit": net, "rr_net": rr})
    if tgt:
        if tgt[0]["rr_net"] is not None and tgt[0]["rr_net"] < float(p.get("min_rr_t1", 1.2)):
            reasons.append(f"T1 net R:R {tgt[0]['rr_net']} below minimum {p.get('min_rr_t1', 1.2)}")
        if len(tgt) > 1 and tgt[1]["rr_net"] is not None and tgt[1]["rr_net"] < float(p.get("min_rr_t2", 2.0)):
            reasons.append(f"T2 net R:R {tgt[1]['rr_net']} below minimum {p.get('min_rr_t2', 2.0)}")
    out.update(
        exchange=ex, allocation=alloc, charges_buffer=buffer, quantity=qty,
        total_investment=inv, buy_side_charges=buy_ch,
        total_outlay=r2(inv + buy_ch), remaining_allocation=r2(alloc - inv - buy_ch),
        risk_per_share=rps, stop_distance_pct=round(sl_pct * 100, 2),
        planned_price_risk=price_risk, charges_at_stop=charges_at_sl,
        maximum_planned_loss=max_loss, targets=tgt,
        verdict="REJECT" if reasons else "ACCEPT", reasons=reasons)
    return out

if __name__ == "__main__":
    print(json.dumps(size_position(json.loads(sys.stdin.read())), indent=2))

def check_freshness(quote_ts, now_ist, mode, candle_date=None, max_age_s=120):
    """quote_ts/now_ist: ISO strings with +05:30. mode: MARKET_HOURS | POST_MARKET.
    Returns (FRESH|STALE, reason). Used by equity-signal-validation check 4."""
    from datetime import datetime
    q = datetime.fromisoformat(quote_ts); n = datetime.fromisoformat(now_ist)
    if q.date() != n.date():
        return "STALE", f"quote dated {q.date()} not today {n.date()}"
    if mode == "MARKET_HOURS":
        age = (n - q).total_seconds()
        return ("FRESH", f"age {age:.0f}s") if 0 <= age <= max_age_s else ("STALE", f"age {age:.0f}s > {max_age_s}s")
    if mode == "POST_MARKET":
        if n.hour * 60 + n.minute < 15 * 60 + 30:
            return "STALE", "daily candle not complete before 15:30 IST"
        if candle_date != n.date().isoformat():
            return "STALE", f"latest daily candle {candle_date} is not today"
        return "FRESH", "completed daily candle"
    return "STALE", f"unknown mode {mode}"
