"""Market breadth, sector RS persistence, FII/DII freshness and regime history (stdlib only, no API calls).

Ops (JSON on stdin, key "op"):
  breadth   {"op","series":{"NSE:XYZ":[[date, close] or [date,o,h,l,c,v], ...]}, "universe_size":500,
             "ohlc":{"NSE:XYZ":{"last_price":..,"ohlc":{"close":..}}}  (optional, for live A/D)}
            -> advance/decline, % above EMA20/50/200, 52-week new highs/lows, with per-metric coverage.
  sector_persistence {"op","history":[{"week":"2026-W48","ranks":{"IT":1,...}}, ...], "lookback":8}
  fii_dii_freshness  {"op","fii_dii":{"date":"YYYY-MM-DD","source":"https://..."} | null, "last_session":"YYYY-MM-DD",
                      "previous_session":"YYYY-MM-DD"}
  regime_append      {"op","path":".../regime-history.jsonl","record":{"ts":..,"regime":..,"nifty50_close":..,"source":..}}
Metrics whose coverage is below 95 % of the universe are PARTIAL; below 50 % UNAVAILABLE. Never estimated.
"""
import json, os, sys

def ema_last(closes, n):
    if len(closes) < n:
        return None
    k = 2 / (n + 1); e = sum(closes[:n]) / n
    for c in closes[n:]:
        e = c * k + e * (1 - k)
    return e

def _close(row):
    return row[4] if len(row) >= 6 else row[1]

def _hl(row):
    return (row[2], row[3]) if len(row) >= 6 else (row[1], row[1])

def coverage_label(n, size):
    if size <= 0 or n / size < 0.5:
        return "UNAVAILABLE"
    return "FULL" if n / size >= 0.95 else "PARTIAL"

def breadth(inp):
    ser, size = inp.get("series", {}), int(inp.get("universe_size", 500))
    out = {"type": "CALCULATED", "universe_size": size}
    # Advance / decline
    adv = dec = unc = 0; used = 0
    if inp.get("ohlc"):
        for q in inp["ohlc"].values():
            lp, pc = q.get("last_price"), (q.get("ohlc") or {}).get("close")
            if lp is None or not pc:
                continue
            used += 1; adv += lp > pc; dec += lp < pc; unc += lp == pc
        src = "Kite ohlc last_price vs previous close"
    else:
        for rows in ser.values():
            if len(rows) < 2:
                continue
            a, b = _close(rows[-2]), _close(rows[-1]); used += 1
            adv += b > a; dec += b < a; unc += b == a
        src = "last two panel closes"
    out["advance_decline"] = {"advances": adv, "declines": dec, "unchanged": unc,
                              "ratio": round(adv / dec, 2) if dec else None, "n": used, "source": src,
                              "coverage": coverage_label(used, size)}
    for p in (20, 50, 200):
        n = above = 0
        for rows in ser.values():
            cl = [_close(r) for r in rows]
            e = ema_last(cl, p)
            if e is None:
                continue
            n += 1; above += cl[-1] > e
        cov = coverage_label(n, size)
        out[f"pct_above_ema{p}"] = {"value": round(100 * above / n, 1) if n and cov != "UNAVAILABLE" else None,
                                    "above": above, "n": n, "coverage": cov,
                                    "note": None if cov != "UNAVAILABLE" else f"fewer than 50% of symbols have >= {p} sessions"}
    n = hi = lo = 0; his, los = [], []
    for sid, rows in ser.items():
        if len(rows) < 250:
            continue
        n += 1; prev = rows[-250:-1]; h, l = _hl(rows[-1])
        if h >= max(_hl(r)[0] for r in prev):
            hi += 1; his.append(sid)
        if l <= min(_hl(r)[1] for r in prev):
            lo += 1; los.append(sid)
    cov = coverage_label(n, size)
    out["new_52w"] = {"highs": hi if cov != "UNAVAILABLE" else None, "lows": lo if cov != "UNAVAILABLE" else None,
                      "n": n, "coverage": cov, "high_ids": his[:50], "low_ids": los[:50],
                      "note": None if cov != "UNAVAILABLE" else "fewer than 50% of symbols have 250 sessions"}
    return out

def sector_persistence(inp):
    hist = sorted(inp.get("history", []), key=lambda h: h["week"])[-int(inp.get("lookback", 8)):]
    if not hist:
        return {"status": "UNAVAILABLE: no sector rank history"}
    res = {}
    for h in hist:
        n = len(h["ranks"]); top = max(1, n // 3)
        for s, r in h["ranks"].items():
            d = res.setdefault(s, {"weeks_top_third": 0, "weeks_bottom_third": 0, "weeks": 0, "streak_top": 0})
            d["weeks"] += 1
            if r <= top:
                d["weeks_top_third"] += 1; d["streak_top"] += 1
            else:
                d["streak_top"] = 0
            if r > n - top:
                d["weeks_bottom_third"] += 1
    for d in res.values():
        d["persistence"] = ("PERSISTENT LEADER" if d["weeks_top_third"] >= 0.6 * d["weeks"] else
                            "PERSISTENT LAGGARD" if d["weeks_bottom_third"] >= 0.6 * d["weeks"] else "ROTATING")
    return {"weeks_used": len(hist), "sectors": res,
            "warning": f"only {len(hist)} weeks of history" if len(hist) < 4 else None}

def fii_dii_freshness(inp):
    f = inp.get("fii_dii")
    if not f or not f.get("date") or not f.get("source"):
        return {"status": "UNAVAILABLE", "note": "no verified FII/DII figure with date and source"}
    if f["date"] == inp.get("last_session"):
        st = "FRESH"
    elif f["date"] == inp.get("previous_session"):
        st = "ONE SESSION OLD"
    else:
        st = "STALE"
    return {"status": st, "data_date": f["date"], "source": f["source"]}

def regime_append(inp):
    path, rec = inp["path"], inp["record"]
    for k in ("ts", "regime", "source"):
        if not rec.get(k):
            return {"written": False, "error": f"record missing {k}"}
    prev = None
    if os.path.exists(path):
        with open(path) as fh:
            lines = [l for l in fh if l.strip()]
        if lines:
            prev = json.loads(lines[-1])
            if prev.get("ts") == rec["ts"]:
                return {"written": False, "error": "duplicate ts"}
    rec = dict(rec, changed_from=prev.get("regime") if prev and prev.get("regime") != rec["regime"] else None)
    with open(path, "a") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
    return {"written": True, "regime_change": rec["changed_from"] is not None, "previous": prev.get("regime") if prev else None}

OPS = {"breadth": breadth, "sector_persistence": sector_persistence,
       "fii_dii_freshness": fii_dii_freshness, "regime_append": regime_append}

if __name__ == "__main__":
    i = json.loads(sys.stdin.read())
    print(json.dumps(OPS[i["op"]](i), indent=1))
