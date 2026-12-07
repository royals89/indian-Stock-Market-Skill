"""Full-universe (NIFTY 500) swing screen — stage A (APPROVED 07 Dec 2026). Stdlib only, no API calls.

Kite has no bulk history call, so multi-week relative strength for all 500 stocks comes from a
persistent end-of-day close panel kept in project files and grown by every POST_MARKET run:
  panel CSV      date,id,close            (append-only; source = Kite ohlc/historical)
  liquidity CSV  id,median_tv20_cr,asof,source
Ops (JSON on stdin, key "op"):
  ingest_ohlc     {"op","panel","date":"2026-12-07","ohlc":{"NSE:XYZ":{"last_price":..,"ohlc":{...}}}, "index_quote":{"NSE:NIFTY 500": 23000.5}}
                  appends today's close for each symbol (POST_MARKET only, after 15:30) — refuses duplicates.
  ingest_candles  {"op","panel","liquidity","id":"NSE:XYZ","candles":[[d,o,h,l,c,v],...]}
                  backfills closes and recomputes median 20-day traded value (Rs crore).
  screen          {"op","panel","liquidity","universe","date","ohlc":{...},"sector_rank":{"IT":1,...},
                   "tracked":["NSE:ABC"],"config":{...}}
                  ranks every universe stock; returns coverage, top N, exclusions, and a backfill queue.
"""
import csv, json, os, statistics, sys

IDX = "NSE:NIFTY 500"
DEFAULTS = {"min_price": 50, "min_median_traded_value_20d_cr": 20, "screen_top_n": 25,
            "liquidity_max_age_days": 10, "backfill_per_run": 40}

def read_panel(path):
    p = {}
    if path and os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                p.setdefault(r["id"], {})[r["date"]] = float(r["close"])
    return p

def append_panel(path, rows):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "id", "close"])
        w.writerows(rows)

def read_liq(path):
    out = {}
    if path and os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                out[r["id"]] = r
    return out

def write_liq(path, liq):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "median_tv20_cr", "asof", "source"])
        w.writeheader()
        for k in sorted(liq):
            w.writerow(liq[k])

def ingest_ohlc(i):
    panel = read_panel(i["panel"]); d = i["date"]; rows, skipped = [], []
    items = dict(i.get("ohlc", {}))
    for k, v in (i.get("index_quote") or {}).items():
        items[k] = {"last_price": v}
    for k, v in items.items():
        lp = v.get("last_price")
        if not lp or lp <= 0:
            skipped.append(f"{k}: no last_price"); continue
        if d in panel.get(k, {}):
            skipped.append(f"{k}: {d} already in panel"); continue
        rows.append([d, k, lp])
    append_panel(i["panel"], rows)
    return {"appended": len(rows), "skipped": skipped, "date": d,
            "note": "closes from Kite ohlc last_price after 15:30 IST (ohlc carries no timestamp; run time is the evidence)"}

def ingest_candles(i):
    panel = read_panel(i["panel"]); k = i["id"]; have = panel.get(k, {})
    rows = [[str(c[0])[:10], k, float(c[4])] for c in i["candles"] if str(c[0])[:10] not in have]
    append_panel(i["panel"], rows)
    liq = read_liq(i.get("liquidity"))
    tv = [float(c[4]) * float(c[5]) for c in i["candles"][-20:]]
    res = {"id": k, "appended": len(rows)}
    if len(tv) == 20 and i.get("liquidity") and k != IDX:
        liq[k] = {"id": k, "median_tv20_cr": round(statistics.median(tv) / 1e7, 2),
                  "asof": str(i["candles"][-1][0])[:10], "source": "Kite historical day"}
        write_liq(i["liquidity"], liq); res["median_tv20_cr"] = liq[k]["median_tv20_cr"]
    return res

def ret(series, dates, n):
    if len(dates) <= n:
        return None
    return series[dates[-1]] / series[dates[-1 - n]] - 1

def days_between(a, b):
    from datetime import date
    return (date.fromisoformat(b) - date.fromisoformat(a)).days

def screen(i):
    cfg = dict(DEFAULTS); cfg.update(i.get("config") or {})
    panel = read_panel(i["panel"]); liq = read_liq(i.get("liquidity")); today = i["date"]
    with open(i["universe"]) as f:
        uni = [r for r in csv.DictReader(l for l in f if not l.startswith("#"))]
    idx = panel.get(IDX, {}); idx_dates = sorted(idx)
    ohlc = i.get("ohlc", {}); srank = i.get("sector_rank", {}); nsect = max(srank.values()) if srank else 0
    rows, excluded, missing, backfill = [], [], [], []
    for u in uni:
        k = u["kite_id"]; q = ohlc.get(k)
        s = panel.get(k, {}); sd = sorted(d for d in s if d in idx)
        rec = {"id": k, "sector": u["industry"], "tier": u["index_tier"]}
        if not q or not q.get("last_price"):
            missing.append(k); continue
        lp = float(q["last_price"]); o = q.get("ohlc") or {}
        rec["last_price"] = lp
        if o.get("close"):
            rec["chg_pct"] = round((lp / float(o["close"]) - 1) * 100, 2)
        if o.get("high") and o.get("low") and o["high"] > o["low"]:
            rec["close_in_range"] = round((lp - o["low"]) / (o["high"] - o["low"]), 2)
        if lp < cfg["min_price"]:
            excluded.append({"id": k, "reason": f"price {lp} < min {cfg['min_price']}"}); continue
        r20i, r60i = ret(idx, sd, 20), ret(idx, sd, 60)
        r20s, r60s = ret(s, sd, 20), ret(s, sd, 60)
        rec["rs20_pct"] = round(((1 + r20s) / (1 + r20i) - 1) * 100, 2) if r20s is not None and r20i is not None else None
        rec["rs60_pct"] = round(((1 + r60s) / (1 + r60i) - 1) * 100, 2) if r60s is not None and r60i is not None else None
        rec["panel_sessions"] = len(sd)
        L = liq.get(k)
        if L and days_between(L["asof"], today) <= cfg["liquidity_max_age_days"]:
            rec["median_tv20_cr"] = float(L["median_tv20_cr"]); rec["liq_asof"] = L["asof"]
            if rec["median_tv20_cr"] < cfg["min_median_traded_value_20d_cr"]:
                excluded.append({"id": k, "reason": f"median TV20 Rs {rec['median_tv20_cr']} cr < {cfg['min_median_traded_value_20d_cr']} cr (as of {L['asof']})"}); continue
            rec["liquidity"] = "PASS"
        else:
            rec["liquidity"] = "UNVERIFIED (stale or missing; stage B recomputes)"
        if rec["rs60_pct"] is None or rec["liquidity"] != "PASS":
            backfill.append((0 if rec["rs60_pct"] is None else 1, L["asof"] if L else "0000", k))
        rows.append(rec)
    def pct_rank(key):
        vals = sorted(r[key] for r in rows if r.get(key) is not None)
        for r in rows:
            v = r.get(key)
            r[key + "_pctile"] = None if v is None else round(100 * sum(1 for x in vals if x <= v) / len(vals))
    for k in ("rs20_pct", "rs60_pct"):
        pct_rank(k)
    for r in rows:
        parts = [r.get("rs20_pct_pctile"), r.get("rs60_pct_pctile")]
        if None in parts:
            r["score"] = None; r["score_note"] = "RS unavailable: panel needs >= 61 common sessions"; continue
        sc = 0.4 * parts[0] + 0.4 * parts[1] + 10 * (r.get("close_in_range") or 0)
        sr = srank.get(r["sector"])
        if sr and nsect and sr <= max(1, nsect // 3):
            sc += 10
        if r["liquidity"] != "PASS":
            sc -= 15
        r["score"] = round(sc, 1)
    ranked = sorted((r for r in rows if r["score"] is not None), key=lambda r: -r["score"])
    top = ranked[:cfg["screen_top_n"]]
    tracked = [r for r in rows if r["id"] in set(i.get("tracked", [])) and r not in top]
    scored = len(ranked)
    coverage = {"universe": len(uni), "quoted": len(rows) + len(excluded), "missing_quote": len(missing),
                "excluded": len(excluded), "rs_scored": scored, "liquidity_verified": sum(1 for r in rows if r["liquidity"] == "PASS"),
                "index_panel_sessions": len(idx_dates)}
    coverage["status"] = ("FULL" if scored >= 0.95 * len(uni) - len(excluded) else
                          f"PARTIAL ({scored}/{len(uni)} stocks have 60-session RS): do not claim full NIFTY 500 coverage")
    backfill.sort()
    return {"type": "CALCULATED", "date": today, "coverage": coverage,
            "formula": "score = 0.4*pctile(RS20 vs NIFTY 500) + 0.4*pctile(RS60) + 10*close_in_range + 10 if sector in top third - 15 if liquidity unverified",
            "top": top, "tracked_not_in_top": tracked, "excluded": excluded, "missing_quote": missing,
            "backfill_queue": [b[2] for b in backfill[:cfg["backfill_per_run"]]],
            "label": "Research watchlist — not recommendations."}

if __name__ == "__main__":
    i = json.loads(sys.stdin.read()); op = i.get("op")
    fn = {"ingest_ohlc": ingest_ohlc, "ingest_candles": ingest_candles, "screen": screen}.get(op)
    print(json.dumps(fn(i) if fn else {"error": f"unknown op {op}"}, indent=1))
