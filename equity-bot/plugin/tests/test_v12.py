# v1.2 tests — MOCKED / SIMULATED DATA ONLY. Not market data, not broker data, not a recommendation.
import sys, os, json, tempfile, math
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(H, "..", "skills")
for p in ["equity-risk-management", "equity-technical-analysis", "market-data-quality", "zerodha-readonly-monitor",
          "portfolio-and-trade-journal", "swing-trade-performance-analytics", "equity-market-analysis",
          "stock-screening-intelligence", "equity-signal-validation"]:
    sys.path.insert(0, os.path.join(S, p, "scripts"))
import dq_check, reconcile, journal, perf, regime, screen_universe as su, labels, indicators, eq_calc
ok = fail = 0
def check(name, cond):
    global ok, fail
    print(("PASS " if cond else "FAIL ") + name); ok += bool(cond); fail += (not cond)

# ---------- market-data-quality ----------
from datetime import date, timedelta
days = []; d = date(2026, 8, 3)
while len(days) < 80:
    if d.weekday() < 5: days.append(d.isoformat())
    d += timedelta(days=1)
def candles(n=80, start=100.0, drift=0.2):
    rows, c = [], start
    for i in range(n):
        o = c; c = round(c + drift + (0.5 if i % 3 else -0.4), 2)
        rows.append([days[i], o, max(o, c) + 1, min(o, c) - 1, c, 100000 + i])
    return rows
good = candles()
base = {"now_ist": days[-1] + "T16:10:00+05:30", "mode": "POST_MARKET", "expected_sessions": days}
def dq(ins, **kw):
    x = dict(base); x.update(kw); x["instruments"] = [ins]; return dq_check.check(x)["instruments"][0]
q_ok = {"last_price": good[-1][4], "timestamp": days[-1] + "T15:29:59+05:30"}
r = dq({"id": "NSE:ABC", "source": "kite_mcp", "candles": good, "quote": q_ok, "instrument": {"instrument_type": "EQ", "exchange": "NSE", "tradingsymbol": "ABC"}})
check("DQ clean data passes; post-close quote labelled HISTORICAL not LIVE", r["status"] in ("DQ_PASS", "DQ_WARN") and r["data_label"] == "HISTORICAL" and not r["failures"])
dup = good[:40] + [good[39]] + good[40:]
check("DQ duplicate candle fails", any("duplicate" in f for f in dq({"id": "NSE:ABC", "source": "k", "candles": dup})["failures"]))
bad = [list(x) for x in good]; bad[10][2] = bad[10][4] - 5
check("DQ inconsistent OHLC fails", any("inconsistent OHLC" in f for f in dq({"id": "NSE:ABC", "source": "k", "candles": bad})["failures"]))
miss = good[:30] + good[35:]
check("DQ >2 missing sessions fails", any("missing session" in f for f in dq({"id": "NSE:ABC", "source": "k", "candles": miss})["failures"]))
split = [list(x) for x in good]
for x in split[50:]:
    x[1:5] = [round(v / 5, 2) for v in x[1:5]]
check("DQ unexplained -80% gap fails (possible unadjusted split)", any("no recorded corporate action" in f for f in dq({"id": "NSE:ABC", "source": "k", "candles": split})["failures"]))
rr = dq({"id": "NSE:ABC", "source": "k", "candles": split, "corporate_actions": [{"ex_date": days[50], "type": "SPLIT"}]})
check("DQ gap with recorded corporate action is WARN not FAIL", not any("gap" in f for f in rr["failures"]) and any("corporate action" in w for w in rr["warnings"]))
mh = dq({"id": "NSE:ABC", "source": "k", "quote": {"last_price": 100, "timestamp": days[-1] + "T11:00:00+05:30"}},
        now_ist=days[-1] + "T11:05:00+05:30", mode="MARKET_HOURS")
check("DQ stale quote in MARKET_HOURS fails (DELAYED)", mh["status"] == "DQ_FAIL" and mh["data_label"] == "DELAYED")
lv = dq({"id": "NSE:ABC", "source": "k", "quote": {"last_price": 100, "timestamp": days[-1] + "T11:04:30+05:30"}},
        now_ist=days[-1] + "T11:05:00+05:30", mode="MARKET_HOURS")
check("DQ fresh quote in market hours is LIVE", lv["data_label"] == "LIVE" and lv["status"] == "DQ_PASS")
nt = dq({"id": "NSE:ABC", "source": "k", "quote": {"last_price": 100}}, now_ist=days[-1] + "T11:05:00+05:30", mode="MARKET_HOURS")
check("DQ quote without timestamp (ohlc/ltp) is never LIVE", nt["data_label"] == "UNAVAILABLE" and nt["status"] == "DQ_FAIL")
check("DQ non-EQ instrument fails", dq({"id": "NSE:ABC", "source": "k", "instrument": {"instrument_type": "CE", "exchange": "NSE", "tradingsymbol": "ABC"}})["status"] == "DQ_FAIL")
check("DQ symbol mismatch fails", any("symbol mismatch" in f for f in dq({"id": "NSE:ABC", "source": "k", "instrument": {"instrument_type": "EQ", "exchange": "NSE", "tradingsymbol": "XYZ"}})["failures"]))
check("DQ NFO id fails", dq({"id": "NFO:NIFTY26DECFUT", "source": "k"})["status"] == "DQ_FAIL")
check("DQ missing source fails", any("source identity" in f for f in dq({"id": "NSE:ABC", "candles": good})["failures"]))
old = dq({"id": "NSE:ABC", "source": "k", "candles": good[:-1]})
check("DQ POST_MARKET candle not today fails", any("not today's session" in f for f in old["failures"]))
mm = dq({"id": "NSE:ABC", "source": "k", "candles": good, "quote": {"last_price": good[-1][4] * 1.02, "timestamp": days[-1] + "T15:29:59+05:30"}})
check("DQ candle vs quote mismatch >0.5% fails", any("differs" in f for f in mm["failures"]))

# ---------- zerodha-readonly-monitor ----------
NOW = "2026-12-08T11:00:00+05:30"; FA = "2026-12-08T10:59:00+05:30"
def o(oid, sym, st, q, f, p, c=0, prod="CNC", ex="NSE", side="BUY", ot="LIMIT", avg=0, msg=""):
    return {"order_id": oid, "tradingsymbol": sym, "exchange": ex, "product": prod, "transaction_type": side, "order_type": ot,
            "quantity": q, "filled_quantity": f, "pending_quantity": p, "cancelled_quantity": c, "average_price": avg,
            "status": st, "status_message": msg, "order_timestamp": "2026-12-08 10:00:00"}
orders = [o("1", "ABC", "OPEN", 20, 12, 8, avg=100.0), o("2", "XYZ", "COMPLETE", 10, 10, 0, avg=50.5),
          o("3", "PQR", "REJECTED", 5, 0, 0, msg="Insufficient funds"), o("4", "LMN", "CANCELLED", 10, 4, 0, 6, avg=200.0),
          o("5", "NIFTY26DEC25800CE", "COMPLETE", 65, 65, 0, prod="MIS", ex="NFO", avg=100.85),
          o("6", "ABC", "TRIGGER PENDING", 12, 0, 12, side="SELL", ot="SL-M")]
trades = [{"order_id": "1", "quantity": 12, "average_price": 100.0}, {"order_id": "2", "quantity": 6, "average_price": 50.0},
          {"order_id": "2", "quantity": 4, "average_price": 51.25}, {"order_id": "4", "quantity": 4, "average_price": 200.0},
          {"order_id": "5", "quantity": 65, "average_price": 100.85}]
holdings = [{"tradingsymbol": "ABC", "exchange": "NSE", "isin": "INE000A01", "quantity": 0, "t1_quantity": 12, "average_price": 100.0, "last_price": 103.0, "pnl": 36.0},
            {"tradingsymbol": "OLD", "exchange": "BSE", "quantity": 22, "t1_quantity": 0, "average_price": 10.0, "last_price": 9.0, "pnl": -22.0}]
def src(**over):
    s = {k: {"ok": True, "fetched_at": FA, "data": v} for k, v in
         {"orders": orders, "trades": trades, "holdings": holdings, "positions": []}.items()}
    s.update(over); return s
R = reconcile.reconcile({"now_ist": NOW, "sources": src(gtt={"ok": False, "error": "tool not allowed"})})
cls = {x["order_id"]: x["classification"] for x in R["orders"]}
check("Monitor partial fill open detected", cls["1"] == "PARTIAL_FILL_OPEN")
check("Monitor completed fill detected", cls["2"] == "COMPLETED_FILL")
check("Monitor rejection detected with broker message", cls["3"] == "REJECTED" and any(a["type"] == "REJECTED" and "Insufficient" in a["message"] for a in R["alerts"]))
check("Monitor cancelled-after-partial detected", cls["4"] == "CANCELLED_AFTER_PARTIAL_FILL")
check("Monitor NFO/MIS order out of scope, not analysed", len(R["out_of_scope_orders"]) == 1 and "5" not in cls)
check("Monitor trade VWAP reconciles (no mismatch for multi-fill)", not [m for m in R["trade_mismatches"] if m["order_id"] == "2"])
check("Monitor sync PARTIAL when GTT unreadable but reads ok", R["sync_status"] == "PARTIAL")
h = {x["symbol"]: x for x in R["holdings"]}
check("Monitor T1 quantity counted in holding", h["ABC"]["quantity_incl_t1"] == 12 and h["ABC"]["unrealised_pnl"] == 36.0)
check("Monitor broker-side SL-M order shown as protection", any("STOP" in p for p in h["ABC"]["broker_side_protection"]))
check("Monitor no-protection holding shows UNKNOWN when GTT unreadable", h["OLD"]["broker_side_protection"][0].startswith("UNKNOWN"))
bad_tr = trades[:-1] + [{"order_id": "5", "quantity": 60, "average_price": 100.85}]
R2 = reconcile.reconcile({"now_ist": NOW, "sources": src(trades={"ok": True, "fetched_at": FA, "data": bad_tr})})
check("Monitor trade/order qty mismatch flagged", any(m["order_id"] == "5" for m in R2["trade_mismatches"]))
R3 = reconcile.reconcile({"now_ist": NOW, "sources": src(orders={"ok": False, "error": "TokenException"})})
check("Monitor failed source -> sync FAILED and first alert", R3["sync_status"] == "FAILED" and R3["alerts"][0]["type"] == "BROKER_SYNC_FAILED")
R4 = reconcile.reconcile({"now_ist": NOW, "sources": src(holdings={"ok": True, "fetched_at": "2026-12-08T09:00:00+05:30", "data": holdings})})
check("Monitor stale source (>15 min) -> FAILED", R4["sync_status"] == "FAILED")
R5 = reconcile.reconcile({"now_ist": NOW, "previous": R, "sources": src(
    gtt={"ok": True, "fetched_at": FA, "data": []},
    holdings={"ok": True, "fetched_at": FA, "data": [dict(holdings[0], t1_quantity=20)]})})
types = [a["type"] for a in R5["alerts"]]
check("Monitor holding qty change vs previous snapshot alerted", "HOLDING_QTY_CHANGE" in types and "HOLDING_REMOVED" in types)
check("Monitor unchanged orders not re-alerted", "NEW_ORDER" not in types)
check("Monitor GTT readable: protection reflects real orders only", R5["holdings"][0]["broker_side_protection"][0].startswith("STOP (SL"))
check("Monitor all broker rows tagged BROKER-CONFIRMED", all(x["tag"] == "BROKER-CONFIRMED" for x in R["orders"] + R["holdings"]))

R6 = reconcile.reconcile({"now_ist": NOW, "sources": src(holdings={"ok": True, "fetched_at": FA, "data": holdings + [
    {"tradingsymbol": "PGINVIT-IV", "exchange": "NSE", "quantity": 10, "average_price": 96, "last_price": 93},
    {"tradingsymbol": "SGBMAY29I-GB", "exchange": "NSE", "quantity": 2, "average_price": 4900, "last_price": 12000}]})})
oos = {h["symbol"] for h in R6["out_of_scope_holdings"]}
check("Monitor InvIT and SGB holdings out of scope (not cash equity)", oos == {"PGINVIT-IV", "SGBMAY29I-GB"} and R6["totals"]["out_of_scope_holdings_value"] == 24930.0)

# ---------- portfolio-and-trade-journal ----------
T0 = "2026-12-08T10:00:00+05:30"
ev = [{"type": "PLAN", "symbol": "ABC", "exchange": "NSE", "strategy": "1 Breakout BUY", "thesis": "t", "invalidation": "close < 95",
       "ai_stop": 95.0, "ai_targets": [110, 120, 130], "ts_ist": T0, "source": "AI-SUGGESTED"},
      {"type": "FILL", "symbol": "ABC", "exchange": "NSE", "side": "BUY", "qty": 20, "price": 100.0, "trade_id": "t1", "order_id": "1", "fill_ts": "2026-12-08T10:01:00+05:30", "ts_ist": T0, "source": "BROKER-CONFIRMED"},
      {"type": "FILL", "symbol": "ABC", "exchange": "NSE", "side": "BUY", "qty": 10, "price": 110.0, "trade_id": "t2", "order_id": "2", "fill_ts": "2026-12-09T10:01:00+05:30", "ts_ist": T0, "source": "BROKER-CONFIRMED"},
      {"type": "FILL", "symbol": "ABC", "exchange": "NSE", "side": "SELL", "qty": 25, "price": 120.0, "trade_id": "t3", "order_id": "3", "fill_ts": "2026-12-10T10:01:00+05:30", "ts_ist": T0, "source": "BROKER-CONFIRMED"}]
P = journal.pnl(ev, {"NSE:ABC": 112.0})["by_symbol"]["NSE:ABC"]
check("Journal FIFO realised gross = 20*20 + 5*10 = 450", P["realised_gross"] == 450.0)
check("Journal open lot 5 @ 110 FIFO and unrealised 10", P["open_qty"] == 5 and P["avg_entry_fifo"] == 110.0 and P["unrealised"] == 10.0)
exp_ch = sum(eq_calc.leg_charges(v, s, "NSE")["total"] for v, s in ((2000, "BUY"), (1100, "BUY"), (3000, "SELL")))
check("Journal charges estimated with eq_calc", abs(P["charges_est"] - exp_ch) < 0.02)
V = journal.validate(ev, [dict(ev[1]), dict(ev[1], trade_id="t9", source="AI"), {"type": "DECISION", "symbol": "ABC", "label": "BUY", "reason": "x", "ts_ist": T0, "source": "AI"},
                           {"type": "STOP_REVISION", "symbol": "ABC", "old": 95, "new": 97, "ts_ist": T0, "source": "AI"}])
check("Journal rejects duplicate trade_id, non-broker fill, invalid label, revision without reason", len(V["rejected"]) == 4 and not V["accepted"])
ev2 = ev[:3] + [{"type": "STOP_REVISION", "symbol": "ABC", "exchange": "NSE", "old": 95.0, "new": 104.0, "reason": "T1 structure", "ts_ist": T0, "source": "AI"}]
K = journal.risk(ev2, {"NSE:ABC": 105.0}, {"NSE:ABC": 2.0})["positions"][0]
check("Journal revision applied with audit trail", K["ai_suggested_stop"] == 104.0 and "T1 structure" in K["revisions"][0])
check("Journal near stop (within 1xATR) -> REDUCE RISK REVIEW REQUIRED", K["label"] == "REDUCE RISK REVIEW REQUIRED")
K2 = journal.risk(ev2, {"NSE:ABC": 103.0}, {})["positions"][0]
check("Journal price below AI stop -> EXIT REVIEW REQUIRED", K2["label"] == "EXIT REVIEW REQUIRED")
K3 = journal.risk(ev, {}, {})["positions"][0]
check("Journal no price -> no fresh assessment", "STALE" in K3["status"])
check("Journal AI levels labelled not broker orders", "not broker orders" in K["note"])

# ---------- performance ----------
tr = [{"id": str(i), "source": "ACTUAL", "strategy": "1" if i % 2 else "3", "regime": "BULLISH", "sector": "IT",
       "entry_ts": f"2026-01-{i+1:02d}", "exit_ts": f"2026-02-{i+1:02d}", "sessions_held": 5, "net_pnl": p, "planned_max_loss": 500}
      for i, p in enumerate([300, -200, 500, -100, 200, -300])]
Pf = perf.analyse({"trades": tr, "min_sample": 30})["by_source"]["ACTUAL"]["overall"]
check("Perf win rate 50%", Pf["win_rate_pct"] == 50.0)
check("Perf expectancy = 400/6", Pf["expectancy_rs"] == round(400 / 6, 2))
check("Perf profit factor 1000/600", Pf["profit_factor"] == round(1000 / 600, 2))
check("Perf max drawdown 300 (500 peak -> 200)", Pf["max_drawdown_rs"] == 300.0)
check("Perf small sample flagged INSUFFICIENT", Pf["status"].startswith("INSUFFICIENT SAMPLE"))
mix = tr + [dict(tr[0], id="h1", source="HYPOTHETICAL", net_pnl=10000)]
A = perf.analyse({"trades": mix, "min_sample": 30})
check("Perf ACTUAL and HYPOTHETICAL never mixed", A["by_source"]["ACTUAL"]["overall"]["net_total"] == 400.0 and A["by_source"]["HYPOTHETICAL"]["overall"]["n"] == 1)
check("Perf unknown source rejected", "rejected_trades" in perf.analyse({"trades": [dict(tr[0], source="X")]}))
wf = [dict(tr[0], id=str(i), exit_ts=f"2026-03-{i+1:02d}", net_pnl=(100 if i < 7 else -50)) for i in range(10)]
check("Perf out-of-sample failure flagged", "FAILURE" in (perf.analyse({"trades": wf, "min_sample": 3})["by_source"]["ACTUAL"]["walk_forward"]["flag"] or ""))
check("Perf no losses -> PF INF label", perf.stats([dict(tr[0])], 1)["profit_factor"].startswith("INF"))

# ---------- regime ----------
def ind(c, e20, e50, e200, wk, adx=30, pdi=30, ndi=10):
    return {"status": "OK", "daily": {"close": c, "ema20": e20, "ema50": e50, "ema200": e200, "adx14": adx, "plus_di": pdi, "minus_di": ndi, "last_bar": "2026-12-08"}, "weekly": {"trend": wk}}
G = lambda **k: regime.regime(k)["regime"]
check("Regime STRONG_BULLISH", G(nifty50=ind(110, 108, 105, 100, "UPTREND"), breadth={"advances": 300, "declines": 150}, vix={"value": 13}) == "STRONG_BULLISH")
check("Regime BULLISH (weak breadth)", G(nifty50=ind(110, 108, 105, 100, "UPTREND"), breadth={"advances": 200, "declines": 190}, vix={"value": 13}) == "BULLISH")
check("Regime SIDEWAYS", G(nifty50=ind(101, 103, 102, 100, "SIDEWAYS", adx=15), vix={"value": 13}) == "SIDEWAYS")
check("Regime BEARISH", G(nifty50=ind(95, 96, 98, 100, "DOWNTREND_WEAK", adx=18, pdi=10, ndi=20), vix={"value": 16}) == "BEARISH")
check("Regime STRONG_BEARISH", G(nifty50=ind(90, 92, 95, 100, "DOWNTREND", adx=30, pdi=10, ndi=30), vix={"value": 18}) == "STRONG_BEARISH")
check("Regime VIX > 25 -> HIGH_VOLATILITY_UNCERTAIN", G(nifty50=ind(110, 108, 105, 100, "UPTREND"), vix={"value": 26}) == "HIGH_VOLATILITY_UNCERTAIN")
check("Regime VIX 21 rising 20% -> HIGH_VOLATILITY_UNCERTAIN", G(nifty50=ind(110, 108, 105, 100, "UPTREND"), vix={"value": 21, "change_5d_pct": 20}) == "HIGH_VOLATILITY_UNCERTAIN")
rv = regime.regime({"nifty50": ind(110, 108, 105, 100, "UPTREND"), "vix": {"value": 21, "change_5d_pct": 5}})
check("Regime VIX 21 steady -> caution flag only", rv["regime"] != "HIGH_VOLATILITY_UNCERTAIN" and any("CAUTION" in f for f in rv["flags"]))
check("Regime missing EMA200 -> UNAVAILABLE, no BUY", regime.regime({"nifty50": ind(110, 108, 105, None, "UPTREND")})["new_buy_allowed"] is False)
check("Regime BEARISH blocks new BUY", regime.regime({"nifty50": ind(95, 96, 98, 100, "DOWNTREND_WEAK", adx=18, pdi=10, ndi=20)})["new_buy_allowed"] is False)

# ---------- screening (mock panel in a temp dir) ----------
tmp = tempfile.mkdtemp(); panel = os.path.join(tmp, "p.csv"); liq = os.path.join(tmp, "l.csv"); uni = os.path.join(tmp, "u.csv")
open(uni, "w").write("# mock\nsymbol,kite_id,industry,index_tier,nifty100,series\nAAA,NSE:AAA,IT,N50,Y,EQ\nBBB,NSE:BBB,IT,N50,Y,EQ\nCCC,NSE:CCC,Metals,N500,N,EQ\nDDD,NSE:DDD,Metals,N500,N,EQ\nEEE,NSE:EEE,Metals,N500,N,EQ\n")
def series(start, step, n=70):
    return [[days[i], 0, 0, 0, round(start * (1 + step) ** i, 4), 2_000_000] for i in range(n)]
su.ingest_candles({"panel": panel, "liquidity": liq, "id": "NSE:NIFTY 500", "candles": series(1000, 0.001)})
su.ingest_candles({"panel": panel, "liquidity": liq, "id": "NSE:AAA", "candles": series(100, 0.004)})   # strong RS, TV ~ 20-26 cr? 
su.ingest_candles({"panel": panel, "liquidity": liq, "id": "NSE:BBB", "candles": series(100, -0.002)})
su.ingest_candles({"panel": panel, "liquidity": liq, "id": "NSE:CCC", "candles": [[r[0], 0, 0, 0, r[4], 10_000] for r in series(100, 0.003)]})  # illiquid
su.ingest_candles({"panel": panel, "liquidity": liq, "id": "NSE:DDD", "candles": series(40, 0.003)})    # price < 50 at end? 40*1.003^69 ~ 49
n0 = sum(1 for _ in open(panel))
again = su.ingest_candles({"panel": panel, "liquidity": liq, "id": "NSE:AAA", "candles": series(100, 0.004)})
check("Screen panel refuses duplicate closes", again["appended"] == 0 and sum(1 for _ in open(panel)) == n0)
today = days[69]
oh = {k: {"last_price": v, "ohlc": {"open": v, "high": v * 1.01, "low": v * 0.99, "close": v}} for k, v in
      {"NSE:AAA": 100 * 1.004 ** 69, "NSE:BBB": 100 * 0.998 ** 69, "NSE:CCC": 100 * 1.003 ** 69, "NSE:DDD": 40 * 1.003 ** 69, "NSE:EEE": 300}.items()}
Sx = su.screen({"panel": panel, "liquidity": liq, "universe": uni, "date": today, "ohlc": oh, "config": {"min_median_traded_value_20d_cr": 2}})
ids = [r["id"] for r in Sx["top"]]
check("Screen ranks strongest RS first", ids[0] == "NSE:AAA" and "NSE:BBB" in ids)
aaa = Sx["top"][0]; exp_rs20 = round(((1.004 ** 20) / (1.001 ** 20) - 1) * 100, 2)
check("Screen RS20 vs NIFTY 500 computed from panel", abs(aaa["rs20_pct"] - exp_rs20) < 0.02)
check("Screen illiquid stock excluded with reason", any(e["id"] == "NSE:CCC" and "TV20" in e["reason"] for e in Sx["excluded"]))
check("Screen price < min excluded", any(e["id"] == "NSE:DDD" and "min" in e["reason"] for e in Sx["excluded"]))
check("Screen stock without history -> not scored, in backfill queue", "NSE:EEE" in Sx["backfill_queue"] and "NSE:EEE" not in ids)
check("Screen coverage PARTIAL when RS missing", Sx["coverage"]["status"].startswith("PARTIAL"))
io = su.ingest_ohlc({"panel": panel, "date": days[70] if len(days) > 70 else "2026-11-14", "ohlc": {"NSE:AAA": {"last_price": 131.0}}, "index_quote": {"NSE:NIFTY 500": 1072.0}})
io2 = su.ingest_ohlc({"panel": panel, "date": io["date"], "ohlc": {"NSE:AAA": {"last_price": 131.0}}})
check("Screen ingest_ohlc appends once per date", io["appended"] == 2 and io2["appended"] == 0)

# ---------- indicators: sector RS, gaps, ATR% ----------
rows = [[days[i], 100 + i * 0.5, 101 + i * 0.5, 99 + i * 0.5, 100.4 + i * 0.5, 1000] for i in range(80)]
secb = [[days[i], 0, 0, 0, 1000 * (1.001 ** i), 0] for i in range(80)]
out = indicators.analyse({"symbol": "NSE:MOCK", "candles": rows, "sector_benchmark": secb, "sector_benchmark_id": "NSE:NIFTY IT"})
st = out["stats"]
check("Indicators RS vs sector index computed", "rs_vs_sector_20d_pct" in st and st["sector_benchmark_id"] == "NSE:NIFTY IT")
check("Indicators largest gap-down and ATR% present", "largest_gap_down_60d" in st and st["atr14_pct"] > 0)
short = indicators.analyse({"symbol": "NSE:MOCK", "candles": rows, "sector_benchmark": secb[:30]})
check("Indicators sector RS UNAVAILABLE on short overlap", "rs_vs_sector_note" in short["stats"])

# ---------- labels ----------
L = lambda **k: labels.label(k)["label"]
allp = list(range(1, 15))
check("Label 14/14 grade A -> BUY CANDIDATE", L(kind="NEW_IDEA", passed=allp, failed=[], setup_matched=True, regime="BULLISH", evidence_confirmations=4) == "BUY CANDIDATE")
check("Label 14/14 in BEARISH -> not BUY CANDIDATE", L(kind="NEW_IDEA", passed=allp, failed=[], setup_matched=True, regime="BEARISH", evidence_confirmations=4) != "BUY CANDIDATE")
check("Label candle pending -> WAIT FOR CONFIRMATION", L(kind="NEW_IDEA", passed=[1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14], failed=[2, 7], setup_matched=True, trigger_pending=True, regime="BULLISH", evidence_confirmations=3) == "WAIT FOR CONFIRMATION")
check("Label R:R fail -> WATCHLIST", L(kind="NEW_IDEA", passed=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14], failed=[11], setup_matched=True, regime="BULLISH", evidence_confirmations=4) == "WATCHLIST")
check("Label stale data -> NO TRADE", L(kind="NEW_IDEA", passed=[1, 3, 5], failed=[4], setup_matched=True) == "NO TRADE")
check("Label red flag -> AVOID", L(kind="NEW_IDEA", passed=[1, 3, 4, 5], failed=[9], avoid_flags=["RED_FLAG"]) == "AVOID")
check("Label grade C cannot be BUY CANDIDATE", L(kind="NEW_IDEA", passed=allp, failed=[], setup_matched=True, regime="BULLISH", evidence_confirmations=2) != "BUY CANDIDATE")
check("Label holding stop breached -> EXIT REVIEW REQUIRED", L(kind="HOLDING", passed=[1, 3, 4], failed=[], holding_state="STOP_BREACHED") == "EXIT REVIEW REQUIRED")
check("Label holding in high-vol regime -> REDUCE RISK REVIEW REQUIRED", L(kind="HOLDING", passed=[1, 3, 4], failed=[], regime="HIGH_VOLATILITY_UNCERTAIN") == "REDUCE RISK REVIEW REQUIRED")
check("Label holding ok -> HOLD / MONITOR", L(kind="HOLDING", passed=[1, 3, 4], failed=[]) == "HOLD / MONITOR")

# ---------- allocation guard (regression) ----------
s = eq_calc.size_position({"entry": 9990, "stop_loss": 9500, "targets": [10500, 11000, 12000], "exchange": "NSE"})
check("Allocation: one share above Rs 10,000 incl charges rejected", s["verdict"] == "REJECT" and s["quantity"] == 0)
s2 = eq_calc.size_position({"entry": 333.3, "stop_loss": 320, "targets": [360, 380, 400], "exchange": "BSE"})
check("Allocation: outlay <= 10,000 and planned loss % of allocation derivable", s2["total_outlay"] <= 10000 and 0 < s2["maximum_planned_loss"] / 10000 < 0.1)

print(f"\nSUMMARY: {ok} PASS, {fail} FAIL (MOCKED/SIMULATED DATA)")
sys.exit(1 if fail else 0)
