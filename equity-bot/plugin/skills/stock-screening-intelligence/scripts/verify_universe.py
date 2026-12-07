"""NIFTY 500 universe coverage verification (stdlib only, no API calls).

Input JSON on stdin:
 {"universe": ".../nifty500.csv", "sector_map": ".../sector-index-map.csv", "panel": ".../eod_closes.csv",
  "liquidity": ".../liquidity.csv", "last_session": "2026-12-07", "today": "2026-12-07",
  "resolved_ids": ["NSE:360ONE", ...] | null,   # ids Kite returned data for (ohlc/quote, minus missing_instruments)
  "min_tv20_cr": 20, "liquidity_max_age_days": 10, "rs_sessions": 61, "expected_size": 500}
Output: per-check pass counts, failing ids, and coverage status. "FULL (500/500)" only when every check passes
for every row; otherwise the exact counts are reported.
"""
import csv, json, sys
from datetime import date

def read_csv(path, skip_comment=True):
    with open(path) as f:
        lines = [l for l in f if not (skip_comment and l.startswith("#"))]
    return list(csv.DictReader(lines))

def verify(i):
    uni = read_csv(i["universe"]); smap = {r["industry"]: r for r in read_csv(i["sector_map"])}
    panel = {}
    for r in read_csv(i["panel"]):
        panel.setdefault(r["id"], set()).add(r["date"])
    liq = {r["id"]: r for r in read_csv(i["liquidity"])}
    resolved = set(i["resolved_ids"]) if i.get("resolved_ids") is not None else None
    last, today = i["last_session"], date.fromisoformat(i["today"])
    need, maxage, mintv = int(i.get("rs_sessions", 61)), int(i.get("liquidity_max_age_days", 10)), float(i.get("min_tv20_cr", 20))
    checks = {k: {"pass": 0, "fail": []} for k in
              ("eq_series", "id_format", "kite_resolves", "sector_mapped", "tv20_present_fresh",
               "rs60_history", "backfill_complete", "fresh_close")}
    seen, info = set(), {"tv20_below_min": []}
    def mark(k, ok, sid):
        if ok:
            checks[k]["pass"] += 1
        else:
            checks[k]["fail"].append(sid)
    for r in uni:
        sid = r["kite_id"]; seen.add(sid)
        mark("eq_series", r.get("series") == "EQ", sid)
        mark("id_format", sid == "NSE:" + r["symbol"], sid)
        if resolved is None:
            checks["kite_resolves"]["fail"].append(sid + " (NOT CHECKED)")
        else:
            mark("kite_resolves", sid in resolved, sid)
        mark("sector_mapped", r.get("industry") in smap, sid)
        L = liq.get(sid); fresh = False
        if L and L.get("asof"):
            fresh = (today - date.fromisoformat(L["asof"])).days <= maxage
        mark("tv20_present_fresh", bool(L) and fresh, sid)
        if L and float(L.get("median_tv20_cr") or 0) < mintv:
            info["tv20_below_min"].append(sid)
        n = len(panel.get(sid, ()))
        mark("rs60_history", n >= need, sid)
        mark("backfill_complete", n >= need and bool(L), sid)
        mark("fresh_close", last in panel.get(sid, ()), sid)
    size = len(uni); exp = int(i.get("expected_size", 500))
    all_ok = [k for k, v in checks.items() if not v["fail"]]
    status = (f"FULL ({size}/{exp})" if size == exp and len(all_ok) == len(checks)
              else f"PARTIAL: {len(all_ok)}/{len(checks)} checks pass for all {size} rows (expected {exp})")
    return {"type": "CALCULATED", "universe_rows": size, "expected": exp, "duplicates": size - len(seen),
            "status": status,
            "checks": {k: {"pass": v["pass"], "fail_count": len(v["fail"]), "fail_ids": v["fail"][:40]} for k, v in checks.items()},
            "info": {"tv20_below_min_count": len(info["tv20_below_min"]),
                     "note": "TV20 below the liquidity floor is a screening exclusion, not a coverage failure"}}

if __name__ == "__main__":
    print(json.dumps(verify(json.loads(sys.stdin.read())), indent=1))
