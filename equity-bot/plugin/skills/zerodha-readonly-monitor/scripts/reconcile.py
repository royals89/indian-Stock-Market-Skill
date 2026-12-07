"""Read-only Zerodha broker-state reconciliation (stdlib only). Never calls any API.

Input JSON on stdin (all broker data copied verbatim from Kite MCP READ tool output):
{
  "now_ist": "2026-12-07T16:10:00+05:30",
  "sources": {                      # one entry per required read; ok=false when the call failed
    "orders":     {"ok": true, "fetched_at": "...", "data": [...]},   # orders mode=list
    "trades":     {"ok": true, "fetched_at": "...", "data": [...]},   # orders mode=all_trades
    "holdings":   {"ok": true, "fetched_at": "...", "data": [...]},   # portfolio mode=holdings type=full
    "positions":  {"ok": true, "fetched_at": "...", "data": [...]},   # portfolio mode=positions
    "gtt":        {"ok": false, "error": "tool not allowed"}          # optional, gtt mode=list
  },
  "previous": { ...previous output of this script... }                # optional
  "max_age_s": 900
}
Output: sync status, in-scope/out-of-scope split, order classification, partial fills,
trade reconciliation, holdings with broker-side protection, alerts tagged BROKER-CONFIRMED.
"""
import json, sys
from datetime import datetime

REQUIRED = ("orders", "trades", "holdings", "positions")
EQ_EXCH = {"NSE", "BSE"}
NON_EQ_SUFFIX = {"IV": "InvIT units", "RR": "REIT units", "GB": "Sovereign Gold Bond", "GS": "Govt security",
                 "SG": "State Govt bond", "TB": "Treasury bill"}

def instrument_class(sym):
    """Classify by NSE series suffix in the Kite tradingsymbol (e.g. PGINVIT-IV, SGBMAY29I-GB)."""
    if "-" not in (sym or ""):
        return "EQUITY", None
    suf = sym.rsplit("-", 1)[1]
    if suf in NON_EQ_SUFFIX:
        return "NON_EQUITY", NON_EQ_SUFFIX[suf]
    if suf[:1] in ("N", "Y", "Z") and len(suf) == 2:
        return "NON_EQUITY", f"debt/bond series {suf}"
    if suf in ("BE", "BZ"):
        return "EQUITY", f"trade-for-trade series {suf}"
    return "VERIFY", f"unrecognised series suffix {suf}: verify with market search get_by_id"
OPEN_STATES = {"OPEN", "TRIGGER PENDING", "OPEN PENDING", "VALIDATION PENDING", "PUT ORDER REQ RECEIVED",
               "MODIFY VALIDATION PENDING", "MODIFY PENDING", "AMO REQ RECEIVED", "CANCEL PENDING"}

def in_scope_order(o):
    return o.get("exchange") in EQ_EXCH and o.get("product") == "CNC" and instrument_class(o.get("tradingsymbol"))[0] != "NON_EQUITY"

def classify(o):
    st = (o.get("status") or "").upper()
    q = int(o.get("quantity") or 0); f = int(o.get("filled_quantity") or 0)
    p = int(o.get("pending_quantity") or 0); c = int(o.get("cancelled_quantity") or 0)
    if st == "COMPLETE":
        cls = "COMPLETED_FILL"
    elif st == "REJECTED":
        cls = "REJECTED"
    elif st == "CANCELLED":
        cls = "CANCELLED_AFTER_PARTIAL_FILL" if f > 0 else "CANCELLED"
    elif st in OPEN_STATES:
        cls = "PARTIAL_FILL_OPEN" if f > 0 else "OPEN_UNFILLED"
    else:
        cls = "UNKNOWN_STATUS"
    issues = []
    if st == "COMPLETE" and f != q:
        issues.append(f"COMPLETE but filled {f} != quantity {q}")
    if st in OPEN_STATES and f + p + c != q:
        issues.append(f"filled {f} + pending {p} + cancelled {c} != quantity {q}")
    return cls, issues

def parse(ts):
    try:
        return datetime.fromisoformat(str(ts))
    except (TypeError, ValueError):
        return None

def reconcile(inp):
    now = parse(inp["now_ist"]); src = inp.get("sources", {}); max_age = inp.get("max_age_s", 900)
    failures = []
    for k in REQUIRED:
        s = src.get(k)
        if not s or not s.get("ok"):
            failures.append(f"{k}: {'not fetched' if not s else s.get('error', 'failed')}")
            continue
        fa = parse(s.get("fetched_at"))
        if fa is None:
            failures.append(f"{k}: fetched_at missing")
        elif (now - fa).total_seconds() > max_age:
            failures.append(f"{k}: stale, fetched {(now - fa).total_seconds():.0f}s ago (> {max_age}s)")
    data = {k: (src.get(k) or {}).get("data") or [] for k in list(REQUIRED) + ["gtt"]}
    gtt_ok = bool((src.get("gtt") or {}).get("ok"))

    trades_by_order = {}
    for t in data["trades"]:
        trades_by_order.setdefault(str(t.get("order_id")), []).append(t)

    orders, oos_orders, alerts, mismatches = [], [], [], []
    prev_orders = {o["order_id"]: o for o in (inp.get("previous") or {}).get("orders", [])}
    for o in data["orders"]:
        oid = str(o.get("order_id"))
        cls, issues = classify(o)
        tr = trades_by_order.get(oid, [])
        tq = sum(int(t.get("quantity") or 0) for t in tr)
        f = int(o.get("filled_quantity") or 0)
        if tq != f:
            issues.append(f"trade book qty {tq} != order filled_quantity {f}")
        if tq:
            vwap = sum(float(t["average_price"]) * int(t["quantity"]) for t in tr) / tq
            if abs(vwap - float(o.get("average_price") or 0)) > 0.011:
                issues.append(f"trade VWAP {vwap:.2f} != order average_price {o.get('average_price')}")
        row = {"order_id": oid, "symbol": o.get("tradingsymbol"), "exchange": o.get("exchange"),
               "product": o.get("product"), "side": o.get("transaction_type"), "order_type": o.get("order_type"),
               "quantity": int(o.get("quantity") or 0), "filled": f,
               "pending": int(o.get("pending_quantity") or 0), "cancelled": int(o.get("cancelled_quantity") or 0),
               "average_price": o.get("average_price"), "status": o.get("status"),
               "status_message": o.get("status_message") or "", "classification": cls,
               "order_timestamp": o.get("order_timestamp"), "trades_found": len(tr), "issues": issues,
               "tag": "BROKER-CONFIRMED"}
        if issues:
            mismatches.append({"order_id": oid, "issues": issues})
        if not in_scope_order(o):
            row["scope"] = "OUT_OF_SCOPE (not NSE/BSE CNC equity: not analysed)"
            oos_orders.append(row); continue
        row["scope"] = "IN_SCOPE"
        orders.append(row)
        prev = prev_orders.get(oid)
        if prev is None:
            alerts.append({"type": "NEW_ORDER", "order_id": oid, "symbol": row["symbol"], "class": cls, "tag": "BROKER-CONFIRMED"})
        elif prev.get("classification") != cls or prev.get("filled") != f:
            alerts.append({"type": "ORDER_STATUS_CHANGE", "order_id": oid, "symbol": row["symbol"],
                           "from": prev.get("classification"), "to": cls, "filled": f, "tag": "BROKER-CONFIRMED"})
        if cls in ("PARTIAL_FILL_OPEN", "CANCELLED_AFTER_PARTIAL_FILL", "REJECTED", "CANCELLED", "COMPLETED_FILL") and \
                (prev is None or prev.get("classification") != cls):
            alerts.append({"type": cls, "order_id": oid, "symbol": row["symbol"], "filled": f,
                           "pending": row["pending"], "message": row["status_message"], "tag": "BROKER-CONFIRMED"})

    # broker-side protective orders per symbol
    protect = {}
    for o in orders:
        if o["side"] == "SELL" and o["classification"] in ("OPEN_UNFILLED", "PARTIAL_FILL_OPEN"):
            kind = "STOP (SL/SL-M order)" if o["order_type"] in ("SL", "SL-M") else "LIMIT SELL (target-type order)"
            protect.setdefault(o["symbol"], []).append(f"{kind} order {o['order_id']}")
    for g in data["gtt"]:
        cond = g.get("condition") or {}
        sym = cond.get("tradingsymbol"); st = g.get("status", "")
        if sym and str(st).lower() == "active":
            protect.setdefault(sym, []).append(f"GTT {g.get('id')} triggers {cond.get('trigger_values')}")

    holdings, oos_holdings = [], []
    prev_h = {h["symbol"]: h for h in (inp.get("previous") or {}).get("holdings", [])}
    for h in data["holdings"]:
        sym = h.get("tradingsymbol"); ex = h.get("exchange")
        qty = int(h.get("quantity") or 0) + int(h.get("t1_quantity") or 0)
        avg = h.get("average_price"); lp = h.get("last_price")
        row = {"symbol": sym, "exchange": ex, "isin": h.get("isin"), "quantity_incl_t1": qty,
               "t1_quantity": int(h.get("t1_quantity") or 0), "average_price": avg, "last_price": lp,
               "tag": "BROKER-CONFIRMED"}
        if avg is not None and lp is not None:
            inv = float(avg) * qty; cur = float(lp) * qty
            row.update(invested=round(inv, 2), current_value=round(cur, 2), unrealised_pnl=round(cur - inv, 2),
                       unrealised_pct=round((cur / inv - 1) * 100, 2) if inv else None,
                       broker_pnl=h.get("pnl"))
        else:
            row["note"] = "average_price/last_price missing: use holdings type=full"
        if gtt_ok or protect.get(sym):
            row["broker_side_protection"] = protect.get(sym) or ["NONE (no open SL/target order or active GTT)"]
        else:
            row["broker_side_protection"] = ["UNKNOWN: GTT list not readable; no open SL order found"]
        ic, note = instrument_class(sym)
        if note:
            row["instrument_note"] = note
        if ex not in EQ_EXCH or ic == "NON_EQUITY":
            row["scope"] = f"OUT_OF_SCOPE ({note or 'not NSE/BSE'}: shown in totals separately, not analysed)"
            oos_holdings.append(row); continue
        row["scope"] = "IN_SCOPE" if ic == "EQUITY" else "VERIFY"
        holdings.append(row)
        p = prev_h.get(sym)
        if p and p.get("quantity_incl_t1") != qty:
            alerts.append({"type": "HOLDING_QTY_CHANGE", "symbol": sym, "from": p.get("quantity_incl_t1"),
                           "to": qty, "tag": "BROKER-CONFIRMED"})
    for sym in set(prev_h) - {h["symbol"] for h in holdings}:
        alerts.append({"type": "HOLDING_REMOVED", "symbol": sym, "tag": "BROKER-CONFIRMED"})

    pos_in, pos_out = [], []
    for p in data["positions"]:
        if p.get("view") and p["view"] != "net":
            continue
        row = {"symbol": p.get("tradingsymbol"), "exchange": p.get("exchange"), "product": p.get("product"),
               "quantity": p.get("quantity"), "average_price": p.get("average_price"), "last_price": p.get("last_price"),
               "realised": p.get("realised"), "unrealised": p.get("unrealised"), "pnl": p.get("pnl"), "tag": "BROKER-CONFIRMED"}
        (pos_in if p.get("exchange") in EQ_EXCH and p.get("product") == "CNC" else pos_out).append(row)

    if mismatches:
        alerts.append({"type": "SYNC_MISMATCH", "count": len(mismatches), "tag": "DATA-QUALITY"})
    if failures:
        alerts.insert(0, {"type": "BROKER_SYNC_FAILED", "detail": failures, "tag": "DATA-QUALITY"})
    status = "FAILED" if failures else ("PARTIAL" if mismatches or not gtt_ok else "OK")
    return {"type": "BROKER-CONFIRMED data, CALCULATED reconciliation", "checked_at": inp["now_ist"],
            "sync_status": status, "source_failures": failures, "gtt_readable": gtt_ok,
            "orders": orders, "out_of_scope_orders": oos_orders, "trade_mismatches": mismatches,
            "holdings": holdings, "out_of_scope_holdings": oos_holdings,
            "positions": pos_in, "out_of_scope_positions": pos_out, "alerts": alerts,
            "totals": {"holdings_invested": round(sum(h.get("invested", 0) for h in holdings), 2),
                       "holdings_value": round(sum(h.get("current_value", 0) for h in holdings), 2),
                       "holdings_unrealised": round(sum(h.get("unrealised_pnl", 0) for h in holdings), 2),
                       "out_of_scope_holdings_value": round(sum(h.get("current_value", 0) for h in oos_holdings), 2)},
            "rule": "If sync_status is FAILED the run must not report success; never infer fills not in the trade book."}

if __name__ == "__main__":
    print(json.dumps(reconcile(json.loads(sys.stdin.read())), indent=1))
