"""Market-data quality gate for Indian cash-equity research (stdlib only).

Checks data BEFORE any analysis. Never repairs, fills or interpolates data.
Input JSON on stdin:
{
  "now_ist": "2026-12-07T16:10:00+05:30",
  "mode": "MARKET_HOURS" | "POST_MARKET" | "PRE_MARKET" | "WEEKLY" | "ON_DEMAND",
  "expected_sessions": ["2026-11-03", ...]   # optional: trading dates from a reference series (e.g. NIFTY 50 day candles)
  "instruments": [
    {"id": "NSE:XYZ", "source": "kite_mcp",
     "instrument": {"instrument_type": "EQ", "exchange": "NSE", "segment": "NSE", "tradingsymbol": "XYZ"},   # optional, from search get_by_id
     "quote": {"last_price": 100.0, "timestamp": "2026-12-07T15:29:59+05:30", "last_trade_time": "...",
               "ohlc": {"close": 99.0}, "lower_circuit_limit": 80, "upper_circuit_limit": 120},           # optional
     "candles": [[date, o, h, l, c, v], ...],                                                               # optional, oldest first
     "corporate_actions": [{"ex_date": "2026-10-10", "type": "SPLIT", "ratio": "1:5"}]                      # optional, from exchange filings
    }
  ],
  "config": {"max_quote_age_s": 120, "jump_pct": 25, "post_close_hhmm": "15:30"}
}
Output: per instrument status DQ_PASS | DQ_WARN | DQ_FAIL with issues, and a data_label
LIVE | DELAYED | HISTORICAL | UNAVAILABLE. Overall status = worst instrument status.
"""
import json, sys
from datetime import datetime, date

ALLOWED_TYPES = {"EQ"}
ALLOWED_EXCH = {"NSE", "BSE"}

def _dt(s):
    return datetime.fromisoformat(str(s)) if s else None

def label_quote(q, now, mode, max_age):
    ts = _dt(q.get("timestamp"))
    if ts is None:
        return "UNAVAILABLE", ["quote has no timestamp (ohlc/ltp responses carry none): cannot be called LIVE"]
    age = (now - ts).total_seconds()
    if ts.date() != now.date():
        return "HISTORICAL", [f"quote timestamp {ts.isoformat()} is from a previous date"]
    close_min = 15 * 60 + 30
    now_min = now.hour * 60 + now.minute
    if mode == "MARKET_HOURS" or (9 * 60 + 15 <= now_min < close_min):
        if 0 <= age <= max_age:
            return "LIVE", []
        return "DELAYED", [f"quote age {age:.0f}s > {max_age}s"]
    return "HISTORICAL", ["market closed: last quote of today's session (not live)"]

INDEX_PREFIX = ("NSE:NIFTY", "NSE:INDIA VIX", "BSE:SENSEX", "BSE:BSE")

def check_candles(rows, expected, jump_pct, cas, is_index=False):
    issues, fails = [], []
    seen = set(); prev = None
    norm = []
    for i, r in enumerate(rows):
        if len(r) < 6:
            fails.append(f"row {i}: fewer than 6 fields"); continue
        d = str(r[0])[:10]
        try:
            o, h, l, c, v = (float(x) for x in r[1:6])
        except (TypeError, ValueError):
            fails.append(f"row {i} {d}: non-numeric OHLCV"); continue
        if d in seen:
            fails.append(f"duplicate candle {d}")
        seen.add(d)
        if prev and d < prev:
            fails.append(f"dates not ascending at {d}")
        prev = d
        if min(o, h, l, c) <= 0:
            fails.append(f"{d}: non-positive price")
        if h + 1e-9 < max(o, c, l) or l - 1e-9 > min(o, c, h):
            fails.append(f"{d}: inconsistent OHLC (o={o} h={h} l={l} c={c})")
        if v < 0:
            fails.append(f"{d}: negative volume")
        norm.append((d, o, h, l, c, v))
    if expected and norm:
        first, last = norm[0][0], norm[-1][0]
        exp = [d for d in expected if first <= d <= last]
        missing = [d for d in exp if d not in seen]
        if missing:
            (fails if len(missing) > 2 else issues).append(
                f"{len(missing)} missing session(s) vs reference: {missing[:5]}{'…' if len(missing) > 5 else ''}")
    ca_dates = {c.get("ex_date") for c in (cas or [])}
    for (d0, *_, c0, _v0), (d1, o1, *_rest) in zip(norm, norm[1:]):
        if c0 > 0:
            gap = (o1 / c0 - 1) * 100
            if abs(gap) >= jump_pct:
                if d1 in ca_dates:
                    issues.append(f"{d1}: {gap:+.1f}% open gap matches a recorded corporate action: confirm candles are adjusted")
                else:
                    fails.append(f"{d1}: {gap:+.1f}% open gap vs prior close with no recorded corporate action: possible unadjusted split/bonus or bad data")
    zero_vol = sum(1 for x in norm[-20:] if x[5] == 0)
    if zero_vol and not is_index:
        issues.append(f"{zero_vol} zero-volume session(s) in last 20: illiquid or suspended")
    return norm, issues, fails

def check(inp):
    now = _dt(inp["now_ist"]); mode = inp.get("mode", "ON_DEMAND")
    cfg = {"max_quote_age_s": 120, "jump_pct": 25}; cfg.update(inp.get("config") or {})
    expected = sorted(set(inp.get("expected_sessions") or []))
    results = []
    for ins in inp.get("instruments", []):
        iid = ins.get("id", ""); warn, fail = [], []
        if not ins.get("source"):
            fail.append("source identity missing")
        ex, _, sym = iid.partition(":")
        if ex not in ALLOWED_EXCH or not sym:
            fail.append(f"id '{iid}' is not EXCHANGE:SYMBOL on NSE/BSE")
        meta = ins.get("instrument")
        if meta:
            if meta.get("instrument_type") not in ALLOWED_TYPES:
                fail.append(f"instrument_type {meta.get('instrument_type')} is not cash equity")
            if meta.get("tradingsymbol") and meta["tradingsymbol"] != sym:
                fail.append(f"symbol mismatch: id {sym} vs instrument {meta['tradingsymbol']}")
            if meta.get("exchange") and meta["exchange"] != ex:
                fail.append(f"exchange mismatch: id {ex} vs instrument {meta['exchange']}")
        label = "UNAVAILABLE"
        q = ins.get("quote")
        if q:
            if q.get("last_price") in (None, 0):
                fail.append("quote last_price missing or zero")
            label, notes = label_quote(q, now, mode, cfg["max_quote_age_s"])
            if mode == "MARKET_HOURS" and label != "LIVE":
                fail.extend(notes or [f"quote is {label}"])
            else:
                warn.extend(notes)
            lp = q.get("last_price") or 0
            lo, hi = q.get("lower_circuit_limit"), q.get("upper_circuit_limit")
            if lo and hi and lp and (lp <= lo or lp >= hi):
                warn.append(f"price at circuit limit ({lo}–{hi})")
        rows = ins.get("candles")
        candle_last = None
        if rows is not None:
            if not rows:
                fail.append("candles requested but none returned")
            else:
                norm, w, f = check_candles(rows, expected, cfg["jump_pct"], ins.get("corporate_actions"),
                                             is_index=iid.startswith(INDEX_PREFIX))
                warn += w; fail += f
                if norm:
                    candle_last = norm[-1][0]
                    if mode == "POST_MARKET" and candle_last != now.date().isoformat():
                        fail.append(f"latest daily candle {candle_last} is not today's session")
                    if q and q.get("last_price") and mode == "POST_MARKET":
                        diff = abs(norm[-1][4] / float(q["last_price"]) - 1) * 100
                        if diff > 0.5:
                            fail.append(f"last candle close vs quote differs {diff:.2f}% (>0.5%): transcription or data error")
                    if label == "UNAVAILABLE":
                        label = "HISTORICAL"
        status = "DQ_FAIL" if fail else ("DQ_WARN" if warn else "DQ_PASS")
        results.append({"id": iid, "status": status, "data_label": label, "last_candle": candle_last,
                        "failures": fail, "warnings": warn})
    order = {"DQ_PASS": 0, "DQ_WARN": 1, "DQ_FAIL": 2}
    overall = max((r["status"] for r in results), key=order.get, default="DQ_FAIL")
    return {"type": "CALCULATED", "checked_at": inp["now_ist"], "mode": mode, "overall": overall,
            "instruments": results,
            "rule": "DQ_FAIL instruments must not be analysed; DQ_WARN must be disclosed in the report"}

if __name__ == "__main__":
    print(json.dumps(check(json.loads(sys.stdin.read())), indent=1))
