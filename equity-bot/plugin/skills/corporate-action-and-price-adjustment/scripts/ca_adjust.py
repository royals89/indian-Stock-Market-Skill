"""Corporate-action ledger checks and price/volume adjustment audit (stdlib only, no API calls).

Never invents an adjustment factor: factors are DERIVED here from the terms filed with NSE/BSE or
the company (ratio, face values, rights price, demerger cost split). A record without a verified
official source makes the affected series RESTRICTED. Original candles are never modified; `adjust`
returns a separate, audited copy.

Candles: [date "YYYY-MM-DD", open, high, low, close, volume] ascending.
Ledger record (see references/ca-ledger-schema.md):
 {"id":"NSE:XYZ","isin":"INE...","type":"SPLIT|BONUS|RIGHTS|DIVIDEND|MERGER|DEMERGER|SYMBOL_CHANGE|ISIN_CHANGE",
  "ex_date":"2026-09-07","terms":{...},"source_url":"https://...","source_kind":"NSE|BSE|COMPANY",
  "retrieved_at":"...+05:30","verification":"VERIFIED|UNVERIFIED|CONFLICT","claimed_factor":optional}
Ops (JSON on stdin, key "op"): factor | verify_series | scan | adjust | impact | status
"""
import hashlib, json, math, sys

OFFICIAL = ("nseindia.com", "bseindia.com")
PRICE_TYPES = ("SPLIT", "BONUS", "RIGHTS", "DEMERGER")
IDENTITY_TYPES = ("SYMBOL_CHANGE", "ISIN_CHANGE", "MERGER")
GAP_THRESHOLD = 0.25          # same as market-data-quality
LOG_TOL = 0.10                # tolerance (log space) for classifying the ex-date gap
FACTOR_TOL = 0.005            # claimed vs derived factor


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def source_ok(rec):
    url = (rec.get("source_url") or "").lower()
    kind = rec.get("source_kind")
    if not url.startswith("https://"):
        return False, "source_url missing or not https"
    if kind in ("NSE", "BSE") and not any(d in url for d in OFFICIAL):
        return False, "source_kind NSE/BSE but URL is not nseindia.com/bseindia.com"
    if kind == "REGULATOR" and not any(d in url for d in ("sebi.gov.in", "rbi.org.in", "irdai.gov.in")):
        return False, "source_kind REGULATOR but URL is not sebi.gov.in/rbi.org.in/irdai.gov.in"
    if kind == "NEWS":
        return False, "news is a lead only, never a verified source"
    if kind not in ("NSE", "BSE", "COMPANY", "REGULATOR"):
        return False, "source_kind must be NSE, BSE, COMPANY or REGULATOR"
    if rec.get("verification") != "VERIFIED":
        return False, "record verification is %s" % rec.get("verification")
    return True, None


def prior_close(candles, ex_date):
    prev = [c for c in candles if c[0] < ex_date]
    return prev[-1][4] if prev else None


def derive_factor(rec, candles=None):
    """Returns {"price_factor", "volume_factor", "derivation"} or {"error"}. price_factor multiplies
    pre-ex prices to make them comparable with post-ex prices."""
    t, k = rec.get("type"), rec.get("terms") or {}
    try:
        if t == "SPLIT":
            old, new = float(k["old_face_value"]), float(k["new_face_value"])
            if old <= 0 or new <= 0 or new >= old:
                return {"error": "split needs old_face_value > new_face_value > 0"}
            f, d = new / old, "new_fv/old_fv = %g/%g" % (new, old)
        elif t == "BONUS":
            a, b = int(k["new_shares"]), int(k["held_shares"])   # a bonus for every b held
            if a <= 0 or b <= 0:
                return {"error": "bonus ratio must be positive integers"}
            f, d = b / (a + b), "held/(new+held) = %d/(%d+%d)" % (b, a, b)
        elif t == "RIGHTS":
            a, b, p = int(k["new_shares"]), int(k["held_shares"]), float(k["issue_price"])
            cum = k.get("cum_price") or (prior_close(candles, rec["ex_date"]) if candles else None)
            if not cum:
                return {"error": "rights factor needs cum_price or candles before ex-date"}
            cum = float(cum)
            if p >= cum:
                return {"price_factor": 1.0, "volume_factor": 1.0,
                        "derivation": "issue price >= cum price: no theoretical dilution"}
            terp = (cum * b + p * a) / (a + b)
            f, d = terp / cum, "TERP/cum = ((%g*%d + %g*%d)/%d)/%g" % (cum, b, p, a, a + b, cum)
        elif t == "DEMERGER":
            # Price continuity uses the exchange's special pre-open price discovery on the ex-date
            # (discovered_price / cum_price). The company's cost-of-acquisition split is a TAX apportionment
            # and is returned separately for the journal's cost basis; it is never used as a price factor.
            pct = k.get("retained_cost_pct")
            cost = {"cost_basis_retained_pct": float(pct)} if pct is not None else {}
            if pct is not None and not 0 < float(pct) < 100:
                return {"error": "retained_cost_pct must be between 0 and 100 (from the filing)"}
            if k.get("discovered_price") is None or k.get("cum_price") is None:
                return dict(cost, error="demerger price factor needs the exchange's discovered_price and cum_price "
                                        "(special pre-open session); the tax cost split is not a price factor")
            dp, cum = float(k["discovered_price"]), float(k["cum_price"])
            if not 0 < dp < cum:
                return dict(cost, error="discovered_price must be between 0 and cum_price")
            return dict(cost, price_factor=round(dp / cum, 8), volume_factor=round(cum / dp, 8),
                        derivation="discovered/cum = %g/%g" % (dp, cum))
        elif t in ("DIVIDEND", "NONE_CONFIRMED") + IDENTITY_TYPES:
            return {"price_factor": 1.0, "volume_factor": 1.0,
                    "derivation": "%s: no price adjustment for signals (dividends count only in TRI)" % t}
        else:
            return {"error": "unknown type %s" % t}
    except (KeyError, TypeError, ValueError) as e:
        return {"error": "missing/invalid terms: %s" % e}
    return {"price_factor": round(f, 8), "volume_factor": round(1 / f, 8), "derivation": d}


def factor(rec, candles=None):
    ok, why = source_ok(rec)
    out = derive_factor(rec, candles)
    out["source_ok"] = ok
    if not ok:
        out["status"] = "RESTRICTED"; out["reason"] = why
        return out
    if "error" in out:
        out["status"] = "RESTRICTED"; out["reason"] = out["error"]
        return out
    cl = rec.get("claimed_factor")
    if cl is not None and abs(float(cl) - out["price_factor"]) > FACTOR_TOL:
        out["status"] = "CONFLICT"
        out["reason"] = "claimed factor %s != factor derived from filed terms %s" % (cl, out["price_factor"])
        return out
    out["status"] = "VERIFIED"
    return out


def verify_series(candles, rec):
    """Classify the candle series around ex-date: ADJUSTED / UNADJUSTED / INCONSISTENT / NOT_APPLICABLE."""
    fx = factor(rec, candles)
    if fx["status"] != "VERIFIED":
        return {"price_status": "UNVERIFIABLE", "factor": fx}
    f = fx["price_factor"]
    ex = rec["ex_date"]
    post = [c for c in candles if c[0] >= ex]
    pc = prior_close(candles, ex)
    if not post or pc is None:
        return {"price_status": "NOT_IN_RANGE", "factor": fx}
    if abs(math.log(f)) < 0.02:
        return {"price_status": "NOT_APPLICABLE", "factor": fx, "ex_open_over_prev_close": round(post[0][1] / pc, 4)}
    r = post[0][1] / pc
    d_adj, d_unadj = abs(math.log(r)), abs(math.log(r) - math.log(f))
    if d_adj <= LOG_TOL and d_adj < d_unadj:
        ps = "ADJUSTED"
    elif d_unadj <= LOG_TOL and d_unadj < d_adj:
        ps = "UNADJUSTED"
    else:
        ps = "INCONSISTENT"
    # volume consistency: median volume 10 sessions before vs after, compared to 1 (adjusted) and 1/f (unadjusted)
    pre = sorted(c[5] for c in [c for c in candles if c[0] < ex][-10:])
    aft = sorted(c[5] for c in post[:10])
    vs = "INDETERMINATE"
    if len(pre) >= 5 and len(aft) >= 5 and pre[len(pre) // 2] > 0:
        vr = aft[len(aft) // 2] / pre[len(pre) // 2]
        da, du = abs(math.log(vr)), abs(math.log(vr) - math.log(1 / f))
        want = "ADJUSTED" if ps == "ADJUSTED" else "UNADJUSTED" if ps == "UNADJUSTED" else None
        got = "ADJUSTED" if da < du else "UNADJUSTED"
        vs = "CONSISTENT" if want == got else "INCONSISTENT" if want else "INDETERMINATE"
    return {"price_status": ps, "volume_status": vs, "ex_open_over_prev_close": round(r, 4), "factor": fx}


def scan(candles, ledger, symbol):
    """Every gap >= GAP_THRESHOLD must be explained by a VERIFIED ledger record whose series status is
    known; otherwise the symbol is RESTRICTED from that date."""
    recs = [r for r in ledger if r.get("id") == symbol]
    findings, restricted_from = [], None
    for i in range(1, len(candles)):
        prev, cur = candles[i - 1], candles[i]
        g = cur[1] / prev[4] - 1
        if abs(g) < GAP_THRESHOLD:
            continue
        match = [r for r in recs if r.get("ex_date") == cur[0]]
        if not match:
            findings.append({"date": cur[0], "gap_pct": round(100 * g, 2), "status": "MISSING_CA_RECORD"})
            restricted_from = restricted_from or cur[0]
            continue
        v = verify_series(candles, match[0])
        findings.append({"date": cur[0], "gap_pct": round(100 * g, 2), "type": match[0]["type"], **v})
        if v["price_status"] in ("UNVERIFIABLE", "INCONSISTENT"):
            restricted_from = restricted_from or cur[0]
    for r in recs:   # records whose ex-date shows no gap: still verify so wrong factors are caught
        if r.get("type") in PRICE_TYPES and not any(f["date"] == r["ex_date"] for f in findings):
            v = verify_series(candles, r)
            if v["price_status"] != "NOT_IN_RANGE":
                findings.append({"date": r["ex_date"], "type": r["type"], **v})
                if v["price_status"] in ("UNVERIFIABLE", "INCONSISTENT", "UNADJUSTED"):
                    restricted_from = restricted_from or r["ex_date"]
    unadj = [f for f in findings if f.get("price_status") == "UNADJUSTED"]
    status = "RESTRICTED" if restricted_from else ("NEEDS_ADJUSTMENT" if unadj else "CLEAN")
    return {"id": symbol, "status": status, "restricted_from": restricted_from, "findings": findings,
            "candles_sha256": sha(candles)}


def adjust(candles, rec):
    """Return an adjusted COPY of an UNADJUSTED series (verified record only) plus an audit entry."""
    v = verify_series(candles, rec)
    if v["price_status"] != "UNADJUSTED":
        return {"adjusted": None, "error": "adjust refused: series status %s" % v["price_status"], "verify": v}
    f, vf, ex = v["factor"]["price_factor"], v["factor"]["volume_factor"], rec["ex_date"]
    out, n = [], 0
    for c in candles:
        if c[0] < ex:
            out.append([c[0]] + [round(x * f, 4) for x in c[1:5]] + [int(round(c[5] * vf))]); n += 1
        else:
            out.append(list(c))
    audit = {"id": rec.get("id"), "type": rec["type"], "ex_date": ex, "price_factor": f, "volume_factor": vf,
             "derivation": v["factor"]["derivation"], "source_url": rec.get("source_url"),
             "rows_adjusted": n, "input_sha256": sha(candles), "output_sha256": sha(out)}
    return {"adjusted": out, "audit": audit}


def impact(inp):
    """Which levels, indicator windows and backtest windows straddle an unresolved ex-date."""
    out = []
    for e in inp.get("events", []):
        d, st = e["ex_date"], e.get("series_status", "UNKNOWN")
        f = e.get("price_factor")
        item = {"ex_date": d, "series_status": st}
        if inp.get("levels_set_on") and inp["levels_set_on"] < d <= inp.get("as_of", "9999"):
            lv = inp.get("levels", {})
            item["levels"] = ("RESCALE REQUIRED (review, not auto-applied): " +
                              json.dumps({k: round(v * f, 2) for k, v in lv.items()})) if f else "INVALID: factor unknown"
        win = inp.get("indicator_window_start")
        if win and win < d:
            item["indicators"] = "VALID" if st == "ADJUSTED" else "INVALID: window spans unadjusted/unverified ex-date"
        for bt in inp.get("backtest_windows", []):
            if bt[0] < d <= bt[1] and st != "ADJUSTED":
                item.setdefault("backtest_excluded", []).append(bt)
        if inp.get("holding_avg_price_set_on") and inp["holding_avg_price_set_on"] < d:
            item["holding_avg_price"] = "CHECK broker average price is post-action (compare with factor %s)" % f
        out.append(item)
    return {"impact": out}


def run(inp):
    op = inp.get("op")
    if op == "factor":
        return factor(inp["record"], inp.get("candles"))
    if op == "verify_series":
        return verify_series(inp["candles"], inp["record"])
    if op == "scan":
        return scan(inp["candles"], inp.get("ledger", []), inp["id"])
    if op == "adjust":
        return adjust(inp["candles"], inp["record"])
    if op == "impact":
        return impact(inp)
    return {"error": "unknown op"}


if __name__ == "__main__":
    print(json.dumps(run(json.loads(sys.stdin.read())), indent=1))
