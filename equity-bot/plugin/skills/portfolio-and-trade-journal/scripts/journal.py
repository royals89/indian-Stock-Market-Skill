"""Trade journal maths for cash-equity swing trades (stdlib only). Never calls any API.

Journal file: append-only JSONL, one event per line. Event types:
  PLAN            {symbol, exchange, strategy, thesis, invalidation, ai_stop, ai_targets[3], signal_id?, regime?, sector?}
  FILL            {symbol, exchange, side BUY|SELL, qty, price, trade_id, order_id, fill_ts}   (BROKER-CONFIRMED only)
  STOP_REVISION   {symbol, old, new, reason}       reason mandatory
  TARGET_REVISION {symbol, old[], new[], reason}   reason mandatory
  DECISION        {symbol, label, reason}          label = one of the 8 research labels
  REVIEW          {symbol, lessons}
Every event also has ts_ist and source.

Ops (JSON on stdin, key "op"):
  validate  {"op":"validate","existing":[events],"new":[events]} -> accepted / rejected (+reasons); de-dups FILL by trade_id
  pnl       {"op":"pnl","events":[...],"ltp":{"NSE:XYZ":123.4}} -> FIFO realised/unrealised P&L per symbol, est charges
  risk      {"op":"risk","events":[...],"ltp":{...},"atr":{"NSE:XYZ":5.1}} -> AI stop/targets vs price per open symbol
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "equity-risk-management", "scripts"))
from eq_calc import leg_charges  # noqa: E402

LABELS = {"BUY CANDIDATE", "WAIT FOR CONFIRMATION", "WATCHLIST", "HOLD / MONITOR",
          "REDUCE RISK REVIEW REQUIRED", "EXIT REVIEW REQUIRED", "AVOID", "NO TRADE"}
REQ = {"PLAN": ["symbol", "exchange", "strategy", "thesis", "invalidation", "ai_stop", "ai_targets"],
       "FILL": ["symbol", "exchange", "side", "qty", "price", "trade_id", "order_id", "fill_ts"],
       "STOP_REVISION": ["symbol", "old", "new", "reason"],
       "TARGET_REVISION": ["symbol", "old", "new", "reason"],
       "DECISION": ["symbol", "label", "reason"], "REVIEW": ["symbol", "lessons"]}

def key(e):
    return f"{e.get('exchange', 'NSE')}:{e['symbol']}"

def validate(existing, new):
    seen = {e.get("trade_id") for e in existing if e.get("type") == "FILL"}
    ok, bad = [], []
    for e in new:
        t = e.get("type"); why = []
        if t not in REQ:
            why.append(f"unknown type {t}")
        else:
            why += [f"missing {f}" for f in REQ[t] if e.get(f) in (None, "", [])]
            why += [f"missing {f}" for f in ("ts_ist", "source") if not e.get(f)]
        if t == "FILL":
            if e.get("source") != "BROKER-CONFIRMED":
                why.append("FILL must come from the broker trade book (source BROKER-CONFIRMED)")
            if e.get("trade_id") in seen:
                why.append(f"duplicate trade_id {e.get('trade_id')}")
            if e.get("side") not in ("BUY", "SELL"):
                why.append("side must be BUY or SELL")
            if e.get("exchange") not in ("NSE", "BSE"):
                why.append("only NSE/BSE cash equity is journaled")
        if t == "DECISION" and e.get("label") not in LABELS:
            why.append(f"label {e.get('label')} not one of the 8 research labels")
        if t == "PLAN":
            tg = e.get("ai_targets") or []
            if len(tg) != 3 or not (float(e.get("ai_stop", 0)) < tg[0] < tg[1] < tg[2]):
                why.append("ai_targets must be 3 ascending levels above ai_stop")
        if why:
            bad.append({"event": e, "reasons": why})
        else:
            ok.append(e)
            if t == "FILL":
                seen.add(e["trade_id"])
    return {"accepted": ok, "rejected": bad}

def pnl(events, ltp):
    lots, res = {}, {}
    fills = sorted((e for e in events if e.get("type") == "FILL"), key=lambda e: (e["fill_ts"], str(e["trade_id"])))
    for f in fills:
        k = key(f); r = res.setdefault(k, {"realised_gross": 0.0, "charges_est": 0.0, "closed_qty": 0,
                                            "round_trips": [], "warnings": []})
        q, px = int(f["qty"]), float(f["price"]); ex = f["exchange"]
        r["charges_est"] += leg_charges(q * px, f["side"], ex)["total"]
        if f["side"] == "BUY":
            lots.setdefault(k, []).append([q, px, f["fill_ts"]])
            continue
        remaining = q
        while remaining and lots.get(k):
            lot = lots[k][0]; take = min(lot[0], remaining)
            r["realised_gross"] += (px - lot[1]) * take; r["closed_qty"] += take
            r["round_trips"].append({"qty": take, "buy": lot[1], "sell": px, "entry_ts": lot[2], "exit_ts": f["fill_ts"]})
            lot[0] -= take; remaining -= take
            if lot[0] == 0:
                lots[k].pop(0)
        if remaining:
            r["warnings"].append(f"SELL {remaining} more than journaled BUY qty: pre-journal holding; realised P&L incomplete")
    out = {}
    for k in set(res) | set(lots):
        r = res.get(k, {"realised_gross": 0.0, "charges_est": 0.0, "closed_qty": 0, "round_trips": [], "warnings": []})
        open_lots = lots.get(k, []); oq = sum(l[0] for l in open_lots)
        avg = round(sum(l[0] * l[1] for l in open_lots) / oq, 4) if oq else None
        lp = ltp.get(k)
        unreal = round((float(lp) - avg) * oq, 2) if oq and lp is not None else None
        out[k] = {"open_qty": oq, "avg_entry_fifo": avg, "ltp": lp,
                  "realised_gross": round(r["realised_gross"], 2), "charges_est": round(r["charges_est"], 2),
                  "realised_net_est": round(r["realised_gross"] - r["charges_est"], 2),
                  "unrealised": unreal if unreal is not None else ("UNAVAILABLE (no LTP)" if oq else 0),
                  "round_trips": r["round_trips"], "warnings": r["warnings"]}
    return {"type": "CALCULATED from BROKER-CONFIRMED fills (charges ESTIMATED; contract note is authoritative)",
            "by_symbol": out}

def risk(events, ltp, atr):
    plans, positions = {}, pnl(events, ltp)["by_symbol"]
    for e in events:
        k = key(e) if e.get("symbol") else None
        if e.get("type") == "PLAN":
            plans[k] = {"ai_stop": e["ai_stop"], "ai_targets": list(e["ai_targets"]), "invalidation": e["invalidation"],
                        "strategy": e["strategy"], "revisions": []}
        elif e.get("type") == "STOP_REVISION" and k in plans:
            plans[k]["revisions"].append(f"stop {e['old']}→{e['new']} ({e['reason']}, {e['ts_ist']})"); plans[k]["ai_stop"] = e["new"]
        elif e.get("type") == "TARGET_REVISION" and k in plans:
            plans[k]["revisions"].append(f"targets {e['old']}→{e['new']} ({e['reason']}, {e['ts_ist']})"); plans[k]["ai_targets"] = list(e["new"])
    rows = []
    for k, p in positions.items():
        if not p["open_qty"]:
            continue
        lp = p["ltp"]; plan = plans.get(k)
        row = {"id": k, "qty": p["open_qty"], "broker_avg_entry_fifo": p["avg_entry_fifo"], "ltp": lp}
        if not plan:
            row["status"] = "NO PLAN: AI stop/targets not set; label HOLD / MONITOR pending review"; rows.append(row); continue
        row.update(ai_suggested_stop=plan["ai_stop"], ai_suggested_targets=plan["ai_targets"], strategy=plan["strategy"],
                   invalidation=plan["invalidation"], revisions=plan["revisions"],
                   note="AI-SUGGESTED levels: not broker orders")
        if lp is None:
            row["status"] = "STALE/UNAVAILABLE price: no fresh stop/target assessment"; rows.append(row); continue
        lp = float(lp); s = float(plan["ai_stop"]); a = atr.get(k)
        row["dist_to_stop_pct"] = round((lp / s - 1) * 100, 2)
        row["risk_at_stop_rs"] = round((lp - s) * p["open_qty"], 2)
        row["dist_to_targets_pct"] = [round((t / lp - 1) * 100, 2) for t in plan["ai_targets"]]
        row["reward_at_targets_rs"] = [round((t - lp) * p["open_qty"], 2) for t in plan["ai_targets"]]
        if lp <= s:
            label = "EXIT REVIEW REQUIRED"; why = "price at/below AI stop"
        elif (a and lp - s <= float(a)) or lp / s - 1 <= 0.02:
            label = "REDUCE RISK REVIEW REQUIRED"; why = "within 1×ATR or 2% of AI stop"
        elif lp >= plan["ai_targets"][0]:
            label = "HOLD / MONITOR"; why = f"T1 {plan['ai_targets'][0]} reached: review exit/trail per plan"
        else:
            label = "HOLD / MONITOR"; why = "between stop and T1"
        row.update(label=label, reason=why, tag="AI-GENERATED WARNING")
        rows.append(row)
    return {"type": "CALCULATED", "positions": rows}

if __name__ == "__main__":
    i = json.loads(sys.stdin.read()); op = i.get("op")
    if op == "validate":
        r = validate(i.get("existing", []), i.get("new", []))
    elif op == "pnl":
        r = pnl(i.get("events", []), i.get("ltp", {}))
    elif op == "risk":
        r = risk(i.get("events", []), i.get("ltp", {}), i.get("atr", {}))
    else:
        r = {"error": f"unknown op {op}"}
    print(json.dumps(r, indent=1))
