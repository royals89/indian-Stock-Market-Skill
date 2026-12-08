"""Audited candle ingestion for Kite `market historical` output (stdlib only, no API calls).

Replaces ad-hoc candle copying. Per call:
  1. raw tool output saved VERBATIM and immutable: <root>/raw/<fetch date>/<SYM>_<interval>_<HHMMSS>.json (+ sha256)
  2. validated: schema, timestamps, instrument identity, OHLC, duplicates, incomplete candles, record count
  3. accepted rows appended to <root>/ohlc/<interval>/<EXCH>_<SYM>.csv (date,open,high,low,close,volume,batch_id)
  4. rejected rows written to <root>/ingestion/failed/<batch_id>.json
  5. every attempt appended to <root>/ingestion/ledger.jsonl: OK | PARTIAL | FAILED | FETCH_ERROR | DUPLICATE_BATCH
Nothing is repaired, filled, re-ordered or adjusted. An existing stored candle with different values is a CONFLICT,
never overwritten.

Ops (JSON on stdin, key "op"):
  ingest  {"op","root","raw_text":"<exact tool output>","fetched_at":"2026-12-07T16:26:06+05:30","now_ist":"...",
           "request":{"id":"NSE:XYZ","instrument_token":123,"interval":"day","from":"2026-01-01","to":"2026-12-07"},
           "instrument":{"id":"NSE:XYZ","instrument_token":123,"instrument_type":"EQ","exchange":"NSE"},  # from search get_by_id
           "reported_count": 245}   # number of candles Claude saw in the tool result (transcription check)
  fetch_error {"op","root","request":{...},"fetched_at":"...","error":"<tool error text>"}
"""
import hashlib, json, os, re, sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
FIELDS = ("date", "open", "high", "low", "close", "volume")
CLOSE_HHMM = (15, 30)

def _safe(s):
    return re.sub(r"[^A-Za-z0-9&_-]", "_", s)

def _ts(s):
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=IST)

def _ledger(root, rec):
    p = os.path.join(root, "ingestion", "ledger.jsonl"); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec

def fetch_error(inp):
    r = inp.get("request", {})
    return _ledger(inp["root"], {"status": "FETCH_ERROR", "id": r.get("id"), "request": r,
                                 "fetched_at": inp.get("fetched_at"), "error": str(inp.get("error"))[:500]})

def _store_path(root, interval, sid):
    ex, sym = sid.split(":", 1)
    return os.path.join(root, "ohlc", interval, f"{ex}_{_safe(sym)}.csv")

def _read_store(p):
    out = {}
    if os.path.exists(p):
        with open(p) as f:
            next(f, None)
            for line in f:
                d, o, h, l, c, v, _ = line.rstrip("\n").split(",")
                out[d] = (float(o), float(h), float(l), float(c), int(float(v)))
    return out

def ingest(inp):
    root, req, raw = inp["root"], inp.get("request", {}), inp.get("raw_text")
    fetched = _ts(inp["fetched_at"]); now = _ts(inp.get("now_ist", inp["fetched_at"]))
    sid, interval = req.get("id", ""), req.get("interval", "day")
    batch_id = f"{_safe(sid)}_{interval}_{fetched.strftime('%Y%m%dT%H%M%S')}"
    base = {"batch_id": batch_id, "id": sid, "request": req, "fetched_at": inp["fetched_at"]}
    if not isinstance(raw, str) or not raw:
        return _ledger(root, dict(base, status="FAILED", errors=["raw_text missing: raw output must be saved verbatim"]))
    digest = hashlib.sha256(raw.encode()).hexdigest()
    # 1. preserve raw (immutable)
    rdir = os.path.join(root, "raw", fetched.strftime("%Y-%m-%d")); os.makedirs(rdir, exist_ok=True)
    rpath = os.path.join(rdir, batch_id + ".json")
    led = os.path.join(root, "ingestion", "ledger.jsonl")
    if os.path.exists(led):
        with open(led) as f:
            prior = [json.loads(l) for l in f if l.strip()]
            if any(x.get("raw_sha256") == digest and x.get("id") == sid and x.get("status") in ("OK", "PARTIAL") for x in prior):
                return _ledger(root, dict(base, status="DUPLICATE_BATCH", raw_sha256=digest,
                                          errors=["identical raw payload already accepted (OK/PARTIAL)"]))
    if os.path.exists(rpath):
        return _ledger(root, dict(base, status="FAILED", errors=["raw file exists; refusing to overwrite"]))
    with open(rpath, "w") as f:
        f.write(raw)
    base.update(raw_path=os.path.relpath(rpath, root), raw_sha256=digest)
    errs = []
    # 2a. schema
    try:
        doc = json.loads(raw)
    except ValueError as e:
        return _ledger(root, dict(base, status="FAILED", errors=[f"schema: not JSON ({e})"]))
    rows = doc.get("data") if isinstance(doc, dict) else None
    if not isinstance(rows, list):
        return _ledger(root, dict(base, status="FAILED", errors=["schema: top-level 'data' list missing"]))
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or any(k not in r for k in FIELDS):
            errs.append(f"schema: row {i} missing one of {FIELDS}")
        elif not all(isinstance(r[k], (int, float)) and not isinstance(r[k], bool) for k in FIELDS[1:]):
            errs.append(f"schema: row {i} non-numeric price/volume")
    tz = (doc.get("meta") or {}).get("timezone")
    if tz not in (None, "Asia/Kolkata"):
        errs.append(f"schema: meta.timezone {tz} != Asia/Kolkata")
    # 2b. identity
    ins = inp.get("instrument") or {}
    if not ins:
        errs.append("identity: instrument metadata (search get_by_id) not supplied")
    else:
        if ins.get("id") != sid:
            errs.append(f"identity: request id {sid} != metadata id {ins.get('id')}")
        if req.get("instrument_token") != ins.get("instrument_token"):
            errs.append("identity: instrument_token mismatch between request and metadata")
        if ins.get("instrument_type") != "EQ":
            errs.append(f"identity: instrument_type {ins.get('instrument_type')} is not EQ")
        if ins.get("exchange") and not sid.startswith(ins["exchange"] + ":"):
            errs.append("identity: exchange mismatch")
    # 2c. count check (transcription guard)
    if inp.get("reported_count") is not None and inp["reported_count"] != len(rows):
        errs.append(f"count: tool result showed {inp['reported_count']} candles, saved raw has {len(rows)}")
    if errs:
        return _ledger(root, dict(base, status="FAILED", rows=len(rows), errors=errs))
    # 2d. timestamps (batch-level)
    dates = []
    for r in rows:
        try:
            dates.append(_ts(r["date"]).astimezone(IST))
        except ValueError:
            errs.append(f"timestamp: unparseable {r['date']!r}")
    if not errs and any(b < a for a, b in zip(dates, dates[1:])):
        errs.append("timestamp: candles not in ascending order")
    if not errs:
        f0, t0 = req.get("from"), req.get("to")
        for d in dates:
            if d > now:
                errs.append(f"timestamp: {d.isoformat()} is in the future")
            if f0 and d.strftime("%Y-%m-%d") < f0[:10] or t0 and d.strftime("%Y-%m-%d") > t0[:10]:
                errs.append(f"timestamp: {d.date()} outside requested window")
    if errs:
        return _ledger(root, dict(base, status="FAILED", rows=len(rows), errors=errs[:20]))
    # 3. row-level checks
    sp = _store_path(root, interval, sid); store = _read_store(sp)
    seen, accepted, rejected = set(), [], []
    close_dt = now.replace(hour=CLOSE_HHMM[0], minute=CLOSE_HHMM[1], second=0, microsecond=0)
    for r, d in zip(rows, dates):
        ds = d.strftime("%Y-%m-%d"); vals = (r["open"], r["high"], r["low"], r["close"], int(r["volume"]))
        why = None
        if ds in seen:
            why = "DUPLICATE_IN_BATCH"
        elif min(vals[:4]) <= 0 or vals[4] < 0:
            why = "OHLC_NON_POSITIVE"
        elif r["high"] < max(r["open"], r["close"], r["low"]) or r["low"] > min(r["open"], r["close"], r["high"]):
            why = "OHLC_INCONSISTENT"
        elif interval == "day" and d.date() == now.date() and now < close_dt:
            why = "INCOMPLETE_CANDLE"
        elif ds in store:
            why = "ALREADY_STORED" if tuple(store[ds]) == tuple(float(x) for x in vals[:4]) + (vals[4],) else "CONFLICT_WITH_STORED"
        seen.add(ds)
        (rejected if why else accepted).append(dict(r, reason=why) if why else (ds,) + vals)
    if accepted:
        os.makedirs(os.path.dirname(sp), exist_ok=True); new = not os.path.exists(sp)
        with open(sp, "a") as f:
            if new:
                f.write("date,open,high,low,close,volume,batch_id\n")
            for a in accepted:
                f.write(",".join(str(x) for x in a) + f",{batch_id}\n")
    real_rej = [x for x in rejected if x["reason"] != "ALREADY_STORED"]
    if rejected:
        fd = os.path.join(root, "ingestion", "failed"); os.makedirs(fd, exist_ok=True)
        with open(os.path.join(fd, batch_id + ".json"), "w") as f:
            json.dump(rejected, f, indent=1)
    status = "OK" if not real_rej else ("PARTIAL" if accepted else "FAILED")
    reasons = {}
    for x in rejected:
        reasons[x["reason"]] = reasons.get(x["reason"], 0) + 1
    return _ledger(root, dict(base, status=status, rows=len(rows), accepted=len(accepted),
                              rejected=len(rejected), reject_reasons=reasons,
                              first=dates[0].strftime("%Y-%m-%d") if dates else None,
                              last=dates[-1].strftime("%Y-%m-%d") if dates else None,
                              store=os.path.relpath(sp, root)))

OPS = {"ingest": ingest, "fetch_error": fetch_error}

if __name__ == "__main__":
    i = json.loads(sys.stdin.read())
    print(json.dumps(OPS[i["op"]](i), indent=1))
