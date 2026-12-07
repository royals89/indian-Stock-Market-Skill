"""Technical indicators for swing research on DAILY Kite candles (cash equity).

Input JSON on stdin:
  {"symbol": "NSE:XYZ", "candles": [[date, o, h, l, c, v], ...]   # Kite historical day rows, oldest first
   "benchmark": [[date, o, h, l, c, v], ...] (optional, e.g. NSE:NIFTY 500 day candles)
   "sector_benchmark": [[...]] (optional, the stock's sector index day candles, e.g. NSE:NIFTY IT)
   "sector_benchmark_id": "NSE:NIFTY IT" (optional label)
   "quote_last_price": float (optional, to cross-check the last candle)}
Every output value is CALCULATED from the supplied candles. Nothing is fetched here.
"""
import json, sys, statistics
from datetime import date

def ema(xs, n):
    if len(xs) < n: return [None] * len(xs)
    out = [None] * (n - 1); e = sum(xs[:n]) / n; out.append(e); k = 2 / (n + 1)
    for x in xs[n:]:
        e = x * k + e * (1 - k); out.append(e)
    return out

def wilder(xs, n):
    if len(xs) < n: return [None] * len(xs)
    out = [None] * (n - 1); s = sum(xs[:n]) / n; out.append(s)
    for x in xs[n:]:
        s = (s * (n - 1) + x) / n; out.append(s)
    return out

def rsi(c, n=14):
    if len(c) <= n: return [None] * len(c)
    g = [max(c[i] - c[i-1], 0) for i in range(1, len(c))]
    l = [max(c[i-1] - c[i], 0) for i in range(1, len(c))]
    ag, al = wilder(g, n), wilder(l, n)
    out = [None]
    for a, b in zip(ag, al):
        out.append(None if a is None else (100.0 if b == 0 else 100 - 100 / (1 + a / b)))
    return out

def macd(c, f=12, s=26, sig=9):
    ef, es = ema(c, f), ema(c, s)
    line = [None if a is None or b is None else a - b for a, b in zip(ef, es)]
    valid = [x for x in line if x is not None]
    sg = ema(valid, sig); sg = [None] * (len(line) - len(valid)) + sg
    hist = [None if a is None or b is None else a - b for a, b in zip(line, sg)]
    return line, sg, hist

def atr_adx(h, l, c, n=14):
    tr, pdm, ndm = [], [], []
    for i in range(1, len(c)):
        tr.append(max(h[i] - l[i], abs(h[i] - c[i-1]), abs(l[i] - c[i-1])))
        up, dn = h[i] - h[i-1], l[i-1] - l[i]
        pdm.append(up if up > dn and up > 0 else 0); ndm.append(dn if dn > up and dn > 0 else 0)
    atr = wilder(tr, n); sp = wilder(pdm, n); sn = wilder(ndm, n)
    pdi, ndi, dx = [], [], []
    for a, p, m in zip(atr, sp, sn):
        if a is None or a == 0: pdi.append(None); ndi.append(None); dx.append(None); continue
        P, M = 100 * p / a, 100 * m / a; pdi.append(P); ndi.append(M)
        dx.append(0 if P + M == 0 else 100 * abs(P - M) / (P + M))
    dv = [x for x in dx if x is not None]; adx = wilder(dv, n)
    adx = [None] * (len(dx) - len(dv)) + adx
    pad = lambda xs: [None] + xs
    return pad(atr), pad(adx), pad(pdi), pad(ndi)

def pivots(h, l, k=3):
    hi, lo = [], []
    for i in range(k, len(h) - k):
        if h[i] == max(h[i-k:i+k+1]): hi.append(i)
        if l[i] == min(l[i-k:i+k+1]): lo.append(i)
    return hi, lo

def resample(rows, key):
    out = {}
    for d, o, h, l, c, v in rows:
        k = key(d)
        if k not in out: out[k] = [d, o, h, l, c, v]
        else:
            r = out[k]; r[0] = d; r[2] = max(r[2], h); r[3] = min(r[3], l); r[4] = c; r[5] += v
    return list(out.values())

def trend_label(c, e20, e50, e200, hh_hl):
    if None in (e20, e50): return "UNAVAILABLE"
    if e200 is not None and c > e20 > e50 > e200 and hh_hl == "HH/HL": return "UPTREND"
    if c > e50 and e20 > e50 and hh_hl in ("HH/HL", "MIXED"): return "UPTREND_WEAK"
    if e200 is not None and c < e20 < e50 < e200 and hh_hl == "LH/LL": return "DOWNTREND"
    if c < e50 and e20 < e50: return "DOWNTREND_WEAK"
    return "SIDEWAYS"

def structure(h, l, k):
    hi, lo = pivots(h, l, k)
    if len(hi) < 2 or len(lo) < 2: return "INSUFFICIENT", hi, lo
    hh = h[hi[-1]] > h[hi[-2]]; hl = l[lo[-1]] > l[lo[-2]]
    if hh and hl: return "HH/HL", hi, lo
    if not hh and not hl: return "LH/LL", hi, lo
    return "MIXED", hi, lo

def frame(rows, k, label):
    d = [r[0] for r in rows]; o = [r[1] for r in rows]; h = [r[2] for r in rows]
    l = [r[3] for r in rows]; c = [r[4] for r in rows]; v = [r[5] for r in rows]
    e20, e50, e200 = ema(c, 20), ema(c, 50), ema(c, 200)
    rs = rsi(c); ml, ms, mh = macd(c); atr, adx, pdi, ndi = atr_adx(h, l, c)
    st, hi, lo = structure(h, l, k)
    rd = lambda x: None if x is None else round(x, 2)
    res = {"timeframe": label, "bars": len(rows), "last_bar": d[-1], "close": c[-1],
           "ema20": rd(e20[-1]), "ema50": rd(e50[-1]), "ema200": rd(e200[-1]),
           "rsi14": rd(rs[-1]), "macd": rd(ml[-1]), "macd_signal": rd(ms[-1]), "macd_hist": rd(mh[-1]),
           "macd_hist_prev": rd(mh[-2]) if len(mh) > 1 else None,
           "adx14": rd(adx[-1]), "plus_di": rd(pdi[-1]), "minus_di": rd(ndi[-1]), "atr14": rd(atr[-1]),
           "structure": st,
           "swing_highs": [[d[i], h[i]] for i in hi[-4:]], "swing_lows": [[d[i], l[i]] for i in lo[-4:]]}
    res["trend"] = trend_label(c[-1], e20[-1], e50[-1], e200[-1], st)
    if e200[-1] is None: res["ema200_note"] = f"UNAVAILABLE: needs >=200 {label} bars, have {len(rows)}"
    return res, (d, o, h, l, c, v)

def validate(rows):
    errs = []
    for i, r in enumerate(rows):
        if len(r) < 6: errs.append(f"row {i} has <6 fields"); continue
        _, o, h, l, c, v = r[:6]
        if h < max(o, c) - 1e-9 or l > min(o, c) + 1e-9: errs.append(f"row {i} {r[0]} OHLC inconsistent")
        if v < 0: errs.append(f"row {i} negative volume")
        if i and str(rows[i][0]) <= str(rows[i-1][0]): errs.append(f"row {i} dates not ascending")
    return errs

def analyse(inp):
    rows = [[str(r[0])[:10], float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])] for r in inp["candles"]]
    errs = validate(rows)
    out = {"symbol": inp.get("symbol"), "type": "CALCULATED", "source_bars": len(rows), "data_errors": errs}
    if errs or len(rows) < 60:
        out["status"] = "REJECT_DATA" if errs else "INSUFFICIENT_HISTORY"; return out
    daily, (d, o, h, l, c, v) = frame(rows, 3, "daily")
    iso = lambda s: date.fromisoformat(s).isocalendar()[:2]
    weekly, _ = frame(resample(rows, iso), 2, "weekly")
    monthly, _ = frame(resample(rows, lambda s: s[:7]), 1, "monthly")
    tv = [ci * vi for ci, vi in zip(c, v)]
    vol20 = statistics.mean(v[-21:-1]) if len(v) > 21 else None
    extra = {
        "volume_last": v[-1], "volume_avg20_prior": round(vol20) if vol20 else None,
        "volume_ratio": round(v[-1] / vol20, 2) if vol20 else None,
        "median_traded_value_20d_cr": round(statistics.median(tv[-20:]) / 1e7, 2),
        "high_52w": max(h[-250:]) if len(h) >= 245 else None,
        "low_52w": min(l[-250:]) if len(l) >= 245 else None,
        "pct_from_52w_high": round((c[-1] / max(h[-250:]) - 1) * 100, 2) if len(h) >= 245 else None,
        "range_note": None if len(h) >= 245 else f"52W values UNAVAILABLE: only {len(h)} daily bars supplied",
        "return_20d_pct": round((c[-1] / c[-21] - 1) * 100, 2) if len(c) > 21 else None,
        "return_60d_pct": round((c[-1] / c[-61] - 1) * 100, 2) if len(c) > 61 else None,
        "prior_20d_high": max(h[-21:-1]), "prior_20d_low": min(l[-21:-1]),
    }
    for bkey, label in (("benchmark", "benchmark"), ("sector_benchmark", "sector")):
        if not inp.get(bkey):
            continue
        b = {str(r[0])[:10]: float(r[4]) for r in inp[bkey]}
        common = [i for i, dd in enumerate(d) if dd in b]
        if len(common) > 61:
            def rel(n, b=b, common=common):
                i0, i1 = common[-n-1], common[-1]
                return round(((c[i1] / c[i0]) / (b[d[i1]] / b[d[i0]]) - 1) * 100, 2)
            extra[f"rs_vs_{label}_20d_pct"] = rel(20); extra[f"rs_vs_{label}_60d_pct"] = rel(60)
        else:
            extra[f"rs_vs_{label}_note"] = f"UNAVAILABLE: only {len(common)} common sessions (need > 61)"
    if inp.get("sector_benchmark_id"):
        extra["sector_benchmark_id"] = inp["sector_benchmark_id"]
    gaps = [(d[i], round((o[i] / c[i-1] - 1) * 100, 2)) for i in range(max(1, len(c) - 60), len(c))]
    if gaps:
        worst = min(gaps, key=lambda g: g[1])
        extra["largest_gap_down_60d"] = {"date": worst[0], "pct": worst[1]}
    if daily.get("atr14"):
        extra["atr14_pct"] = round(daily["atr14"] / c[-1] * 100, 2)
    q = inp.get("quote_last_price")
    if q is not None:
        extra["last_close_vs_quote_diff_pct"] = round((c[-1] / float(q) - 1) * 100, 3)
    out.update(status="OK", daily=daily, weekly=weekly, monthly=monthly, stats=extra,
               note="weekly/monthly resampled from daily (CALCULATED); monthly EMA/ADX need years of data and are often UNAVAILABLE")
    return out

if __name__ == "__main__":
    print(json.dumps(analyse(json.loads(sys.stdin.read())), indent=1))
