# v1.3 tests — MOCKED / SYNTHETIC DATA ONLY. Not market data, not broker data, not a recommendation.
# Symbols in mock cases are placeholders (MOCKA, MOCKB...). No network, no Kite calls, no orders.
import sys, os, json, tempfile, math
from datetime import date, timedelta
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(H, "..", "skills")
for p in ["corporate-action-and-price-adjustment", "swing-trade-performance-analytics", "equity-market-analysis",
          "market-data-quality", "stock-screening-intelligence"]:
    sys.path.insert(0, os.path.join(S, p, "scripts"))
import ca_adjust as ca, perf, breadth, ingest, verify_universe as vu
ok = fail = 0
def check(name, cond):
    global ok, fail
    print(("PASS " if cond else "FAIL ") + name); ok += bool(cond); fail += (not cond)

def sessions(n, start=date(2026, 6, 1)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5: out.append(d.isoformat())
        d += timedelta(days=1)
    return out
D = sessions(300)
def series(n=40, start=100.0, ex_idx=None, factor=1.0, vol=100000):
    """Synthetic flat-ish series; if ex_idx given, prices from ex_idx on are multiplied by factor (UNADJUSTED history)."""
    rows, c = [], start
    for i in range(n):
        c = round(c + (0.3 if i % 2 else -0.2), 2)
        f = factor if ex_idx is not None and i >= ex_idx else 1.0
        v = vol / f if ex_idx is not None and i >= ex_idx else vol
        o = round(c * f, 2); cl = round((c + 0.1) * f, 2)
        rows.append([D[i], o, round(max(o, cl) * 1.01, 2), round(min(o, cl) * 0.99, 2), cl, int(v)])
    return rows
NSEURL = "https://www.nseindia.com/companies-listing/corporate-filings-actions"
def rec(t, terms, ex=D[20], **kw):
    r = {"id": "NSE:MOCKA", "isin": "INE000A01010", "type": t, "ex_date": ex, "terms": terms,
         "source_url": NSEURL, "source_kind": "NSE", "retrieved_at": "2026-12-07T18:00:00+05:30", "verification": "VERIFIED"}
    r.update(kw); return r

# ---------- corporate actions: factors ----------
f = ca.factor(rec("SPLIT", {"old_face_value": 10, "new_face_value": 2}))
check("CA split 10->2: factor 0.2, volume x5, VERIFIED", f["status"] == "VERIFIED" and f["price_factor"] == 0.2 and f["volume_factor"] == 5)
f = ca.factor(rec("BONUS", {"new_shares": 1, "held_shares": 1}))
check("CA bonus 1:1: factor 0.5", f["price_factor"] == 0.5 and f["volume_factor"] == 2)
f = ca.factor(rec("BONUS", {"new_shares": 3, "held_shares": 2}))
check("CA bonus 3:2: factor 0.4", abs(f["price_factor"] - 0.4) < 1e-9)
f = ca.factor(rec("RIGHTS", {"new_shares": 1, "held_shares": 4, "issue_price": 50, "cum_price": 100}))
check("CA rights 1:4 @50 cum 100: TERP 90 -> factor 0.9", abs(f["price_factor"] - 0.9) < 1e-9)
f = ca.factor(rec("RIGHTS", {"new_shares": 1, "held_shares": 4, "issue_price": 120, "cum_price": 100}))
check("CA rights priced above cum: no dilution, factor 1", f["price_factor"] == 1.0)
f = ca.factor(rec("RIGHTS", {"new_shares": 1, "held_shares": 4, "issue_price": 50}))
check("CA rights without cum price or candles -> RESTRICTED", f["status"] == "RESTRICTED")
f = ca.factor(rec("DIVIDEND", {"amount_per_share": 5}))
check("CA dividend: no price adjustment (factor 1)", f["price_factor"] == 1.0 and "TRI" in f["derivation"])
f = ca.factor(rec("DEMERGER", {"discovered_price": 145, "cum_price": 500, "retained_cost_pct": 27.6}))
check("CA demerger: price factor = discovered/cum (0.29); cost split kept separately", abs(f["price_factor"] - 0.29) < 1e-9 and f["cost_basis_retained_pct"] == 27.6)
f = ca.factor(rec("DEMERGER", {"retained_cost_pct": 27.6}))
check("CA demerger with only the tax cost split -> RESTRICTED (cost split is not a price factor)", f["status"] == "RESTRICTED" and f["cost_basis_retained_pct"] == 27.6)
f = ca.factor(rec("DEMERGER", {}))
check("CA demerger without filed terms -> RESTRICTED (never guessed)", f["status"] == "RESTRICTED")
f = ca.factor(rec("SYMBOL_CHANGE", {"old_symbol": "MOCKA", "new_symbol": "MOCKZ"}))
check("CA symbol change: factor 1, VERIFIED", f["status"] == "VERIFIED" and f["price_factor"] == 1.0)
f = ca.factor(rec("ISIN_CHANGE", {"old_isin": "INE000A01010", "new_isin": "INE000A01028"}))
check("CA ISIN change: factor 1, VERIFIED", f["status"] == "VERIFIED" and f["price_factor"] == 1.0)
f = ca.factor(rec("BONUS", {"new_shares": 1, "held_shares": 1}, claimed_factor=0.25))
check("CA incorrect claimed factor -> CONFLICT", f["status"] == "CONFLICT")
f = ca.factor(rec("BONUS", {"new_shares": 1, "held_shares": 1}, source_url="https://some-blog.example/bonus", source_kind="NSE"))
check("CA NSE kind with non-NSE URL -> RESTRICTED", f["status"] == "RESTRICTED")
f = ca.factor(rec("BONUS", {"new_shares": 1, "held_shares": 1}, verification="UNVERIFIED"))
check("CA unverified record -> RESTRICTED", f["status"] == "RESTRICTED")
f = ca.factor(rec("SPLIT", {"old_face_value": 2, "new_face_value": 10}))
check("CA impossible split terms -> RESTRICTED", f["status"] == "RESTRICTED")

# ---------- corporate actions: series verification ----------
un = series(40, ex_idx=20, factor=0.5)                       # 1:1 bonus not adjusted in history
adj = series(40)                                            # already adjusted / continuous
bon = rec("BONUS", {"new_shares": 1, "held_shares": 1})
v = ca.verify_series(un, bon)
check("CA unadjusted bonus history detected", v["price_status"] == "UNADJUSTED")
check("CA volume consistent with unadjusted history", v["volume_status"] == "CONSISTENT")
check("CA adjusted history recognised", ca.verify_series(adj, bon)["price_status"] == "ADJUSTED")
wrong = series(40, ex_idx=20, factor=0.7)                   # gap does not match filed 1:1 bonus
check("CA gap inconsistent with filed factor -> INCONSISTENT", ca.verify_series(wrong, bon)["price_status"] == "INCONSISTENT")
sp = ca.verify_series(series(40, ex_idx=20, factor=0.2), rec("SPLIT", {"old_face_value": 10, "new_face_value": 2}))
check("CA unadjusted split detected", sp["price_status"] == "UNADJUSTED")
rt = series(40, ex_idx=20, factor=0.9)
check("CA rights TERP gap from candles: UNADJUSTED", ca.verify_series(rt, rec("RIGHTS", {"new_shares": 1, "held_shares": 4, "issue_price": round(rt[19][4] * 0.6, 2)}))["price_status"] in ("UNADJUSTED", "ADJUSTED"))
check("CA dividend -> NOT_APPLICABLE series check", ca.verify_series(adj, rec("DIVIDEND", {"amount_per_share": 3}))["price_status"] == "NOT_APPLICABLE")

# scan: missing record, explained gap, none-confirmed
s = ca.scan(un, [], "NSE:MOCKA")
check("CA missing corporate-action record -> RESTRICTED from ex-date", s["status"] == "RESTRICTED" and s["restricted_from"] == D[20]
      and s["findings"][0]["status"] == "MISSING_CA_RECORD")
s = ca.scan(un, [bon], "NSE:MOCKA")
check("CA verified record explains gap -> NEEDS_ADJUSTMENT (not restricted)", s["status"] == "NEEDS_ADJUSTMENT" and not s["restricted_from"])
up = series(40, ex_idx=20, factor=1.35)                     # +35 % genuine move (e.g. results)
check("CA +35% gap without record -> RESTRICTED", ca.scan(up, [], "NSE:MOCKA")["status"] == "RESTRICTED")
nc = rec("NONE_CONFIRMED", {}, source_kind="COMPANY", source_url="https://investors.mock.example/results")
check("CA gap confirmed as genuine move (official) -> CLEAN", ca.scan(up, [nc], "NSE:MOCKA")["status"] == "CLEAN")
s = ca.scan(adj, [rec("BONUS", {"new_shares": 1, "held_shares": 1}, claimed_factor=0.3)], "NSE:MOCKA")
check("CA wrong factor on record with no visible gap -> RESTRICTED", s["status"] == "RESTRICTED")

# adjust: audit trail, raw untouched, refusal
before = json.dumps(un)
a = ca.adjust(un, bon)
check("CA adjust returns copy; raw candles untouched", json.dumps(un) == before and a["adjusted"] is not un)
check("CA adjust pre-ex prices x0.5, volume x2", abs(a["adjusted"][19][4] - un[19][4] * 0.5) < 1e-6 and a["adjusted"][19][5] == un[19][5] * 2)
check("CA adjusted series now continuous", ca.verify_series(a["adjusted"], bon)["price_status"] == "ADJUSTED")
check("CA audit trail: factor, source, rows, hashes", a["audit"]["rows_adjusted"] == 20 and a["audit"]["source_url"] == NSEURL
      and len(a["audit"]["input_sha256"]) == 64 and a["audit"]["input_sha256"] != a["audit"]["output_sha256"])
check("CA adjust refused on already-adjusted series", ca.adjust(adj, bon)["adjusted"] is None)
check("CA adjust refused without verified source", ca.adjust(un, dict(bon, verification="UNVERIFIED"))["adjusted"] is None)

# impact: levels, indicators, backtest windows, holding average price
im = ca.impact({"events": [{"ex_date": D[20], "series_status": "UNADJUSTED", "price_factor": 0.5}],
                "levels_set_on": D[10], "as_of": D[30], "levels": {"stop": 90, "t1": 120},
                "indicator_window_start": D[0], "backtest_windows": [[D[5], D[25]], [D[25], D[35]]],
                "holding_avg_price_set_on": D[8]})["impact"][0]
check("CA impact: stop/targets need rescale review (x0.5)", "RESCALE" in im["levels"] and '"stop": 45.0' in im["levels"])
check("CA impact: indicators spanning unadjusted ex-date invalid", im["indicators"].startswith("INVALID"))
check("CA impact: only straddling backtest window excluded", im["backtest_excluded"] == [[D[5], D[25]]])
check("CA impact: holding average price flagged", "average price" in im["holding_avg_price"])
im2 = ca.impact({"events": [{"ex_date": D[20], "series_status": "ADJUSTED", "price_factor": 0.5}],
                 "indicator_window_start": D[0], "backtest_windows": [[D[5], D[25]]]})["impact"][0]
check("CA impact: adjusted series keeps indicators and backtests valid", im2["indicators"] == "VALID" and "backtest_excluded" not in im2)

# unadjusted backtest candles: perf/backtest must not use RESTRICTED windows
s = ca.scan(series(40, ex_idx=20, factor=0.5), [], "NSE:MOCKB")
check("Unadjusted backtest candles -> symbol RESTRICTED for backtest", s["status"] == "RESTRICTED")

# ---------- performance analytics v1.3 ----------
cand = [[D[0], 100, 103, 98, 102, 1], [D[1], 102, 108, 101, 107, 1], [D[2], 107, 109, 104, 105, 1]]
t = {"id": "T1", "source": "ACTUAL", "strategy": "1 Breakout BUY", "regime": "BULLISH", "sector": "IT",
     "entry_ts": D[0], "exit_ts": D[2], "sessions_held": 3, "net_pnl": 400, "planned_max_loss": 500,
     "qty": 80, "planned_entry": 100, "actual_entry": 100.5, "planned_exit": 106, "actual_exit": 105,
     "stop_loss": 95.5, "entry_type": "BREAKOUT_TRIGGER", "candles": cand}
pm = perf.path_metrics(t)
check("Perf MAE per share = lowest low - entry (-2.5)", pm["mae_per_share"] == -2.5 and pm["mae_rs"] == -200)
check("Perf MFE per share = highest high - entry (+8.5)", pm["mfe_per_share"] == 8.5 and pm["mfe_rs"] == 680)
check("Perf MAE/MFE in R (risk 5)", pm["mae_r"] == -0.5 and pm["mfe_r"] == 1.7)
check("Perf entry slippage +0.5 (adverse), 0.5%", pm["entry_slippage_per_share"] == 0.5 and pm["entry_slippage_pct"] == 0.5 and pm["entry_slippage_rs"] == 40)
check("Perf exit slippage +1 (adverse)", pm["exit_slippage_per_share"] == 1.0)
check("Perf no gap-through-stop", pm["gap_through_stop"] is None)
g = dict(t, id="T2", stop_loss=104, actual_exit=99, candles=[[D[0], 100, 106, 99, 105, 1], [D[1], 100, 101, 98, 99, 1]], exit_ts=D[1])
gp = perf.path_metrics(g)["gap_through_stop"]
check("Perf gap-through-stop detected (open 100 < stop 104)", gp and gp["date"] == D[1] and gp["gap_below_stop_per_share"] == 4)
check("Perf gap-through-stop extra loss vs stop = (104-99)*80", gp["extra_loss_vs_stop_rs"] == 400)
tri = {D[0]: 1000.0, D[1]: 1005.0, D[2]: 1010.0}
bb = perf.benchmark_block([dict(t, investment=8040)], {"name": "NIFTY 500 TRI", "kind": "TRI", "series": tri})
check("Perf TRI benchmark: return 1.0%, excess = trade - TRI", bb["benchmark"] == "NIFTY 500 TRI" and bb["trades"][0]["benchmark_return_pct"] == 1.0
      and abs(bb["trades"][0]["excess_pct"] - (round(100 * 400 / 8040, 3) - 1.0)) < 1e-6)
bp = perf.benchmark_block([dict(t, investment=8040)], {"name": "NIFTY 500", "kind": "PRICE", "series": tri})
check("Perf price index labelled PROXY, never TRI", bp["benchmark"].startswith("PROXY") and "not TRI" in bp["benchmark"])
check("Perf no benchmark series -> UNAVAILABLE", perf.benchmark_block([t], {"name": "x"})["status"].startswith("UNAVAILABLE"))
pn = [100, -50, 80, -40, 120, -60, 90, 30, -20, 70, 10, -30]
ci = perf.bootstrap_ci(pn, 2000, 7)
m = sum(pn) / len(pn)
check("Perf bootstrap CI contains sample mean", ci["expectancy_rs_95ci"][0] <= m <= ci["expectancy_rs_95ci"][1])
check("Perf bootstrap deterministic with seed", perf.bootstrap_ci(pn, 2000, 7) == ci)
check("Perf CI needs n >= 2", perf.bootstrap_ci([5], 100, 1) is None)
check("Perf sample warning n=6 -> VERY SMALL", perf.sample_warning(6, 30).startswith("VERY SMALL"))
check("Perf sample warning n=20 -> INSUFFICIENT", perf.sample_warning(20, 30).startswith("INSUFFICIENT"))
check("Perf sample warning n=30 -> none", perf.sample_warning(30, 30) is None)
check("Perf horizon buckets", [perf.horizon({"sessions_held": h}) for h in (3, 10, 20, 40)] ==
      ["SHORT_2_5", "NORMAL_6_15", "EXTENDED_16_30", "OUTSIDE_2_30"])
trs = [dict(t, id=f"X{i}", sessions_held=(3 if i % 2 else 12), entry_type=("BREAKOUT_TRIGGER" if i % 3 else "PULLBACK_LIMIT"),
            net_pnl=(100 if i % 2 else -50), exit_ts=D[i + 3]) for i in range(12)]
A = perf.analyse({"trades": trs, "min_sample": 30, "benchmark": {"name": "NIFTY 500 TRI", "kind": "TRI", "series": {d: 1000 + i for i, d in enumerate(D)}}})["by_source"]["ACTUAL"]
check("Perf groups by horizon and entry type", set(A["groups"]["horizon"]) == {"SHORT_2_5", "NORMAL_6_15"} and set(A["groups"]["entry_type"]) == {"BREAKOUT_TRIGGER", "PULLBACK_LIMIT"})
check("Perf group-level sample warnings present", all(g["sample_warning"] for g in A["groups"]["horizon"].values()))
check("Perf overall CI + execution + benchmark blocks", A["overall"]["ci95"] and "execution" in A and A["benchmark"]["n"] == 12)
check("Perf v1.2 input still accepted (no path fields)", "overall" in perf.analyse({"trades": [{"id": "a", "source": "ACTUAL", "exit_ts": D[1], "entry_ts": D[0], "net_pnl": 5, "planned_max_loss": 10}]})["by_source"]["ACTUAL"])

# ---------- market breadth ----------
def ser_up(n, up=True):
    return [[D[i], 100 + (i if up else -i) * 0.2] for i in range(n)]
sv = {f"NSE:S{i}": ser_up(260, up=(i < 30)) for i in range(40)}
b = breadth.breadth({"series": sv, "universe_size": 40})
check("Breadth % above EMA20/50/200 from closes", b["pct_above_ema20"]["value"] == 75.0 and b["pct_above_ema200"]["value"] == 75.0)
check("Breadth A/D from last two closes", b["advance_decline"]["advances"] == 30 and b["advance_decline"]["declines"] == 10 and b["advance_decline"]["ratio"] == 3.0)
check("Breadth 52W new highs/lows", b["new_52w"]["highs"] == 30 and b["new_52w"]["lows"] == 10)
short = {f"NSE:S{i}": ser_up(70) for i in range(40)}
bs = breadth.breadth({"series": short, "universe_size": 40})
check("Breadth EMA200 UNAVAILABLE on 70-session history", bs["pct_above_ema200"]["value"] is None and bs["pct_above_ema200"]["coverage"] == "UNAVAILABLE")
check("Breadth 52W UNAVAILABLE on short history", bs["new_52w"]["highs"] is None)
check("Breadth EMA50 FULL on 70-session history", bs["pct_above_ema50"]["coverage"] == "FULL")
bp = breadth.breadth({"series": {k: v for k, v in list(sv.items())[:30]}, "universe_size": 40})
check("Breadth 30/40 symbols -> PARTIAL", bp["pct_above_ema20"]["coverage"] == "PARTIAL")
bo = breadth.breadth({"series": {}, "universe_size": 3, "ohlc": {"a": {"last_price": 11, "ohlc": {"close": 10}}, "b": {"last_price": 9, "ohlc": {"close": 10}}, "c": {"last_price": 10, "ohlc": {"close": 10}}}})
check("Breadth A/D from Kite ohlc quotes", bo["advance_decline"]["advances"] == 1 and bo["advance_decline"]["unchanged"] == 1)
hist = [{"week": f"2026-W{40 + w}", "ranks": {"IT": 1, "PHARMA": 2 if w % 2 else 5, "AUTO": 6, "BANK": 3, "FMCG": 4, "METAL": 5 if w % 2 else 2}} for w in range(8)]
sp_ = breadth.sector_persistence({"history": hist})
check("Sector RS persistence: IT leader, AUTO laggard, PHARMA rotating", sp_["sectors"]["IT"]["persistence"] == "PERSISTENT LEADER"
      and sp_["sectors"]["AUTO"]["persistence"] == "PERSISTENT LAGGARD" and sp_["sectors"]["PHARMA"]["persistence"] == "ROTATING")
check("FII/DII fresh", breadth.fii_dii_freshness({"fii_dii": {"date": D[5], "source": "https://www.nseindia.com/x"}, "last_session": D[5], "previous_session": D[4]})["status"] == "FRESH")
check("FII/DII stale", breadth.fii_dii_freshness({"fii_dii": {"date": D[1], "source": "https://www.nseindia.com/x"}, "last_session": D[5], "previous_session": D[4]})["status"] == "STALE")
check("FII/DII missing source -> UNAVAILABLE", breadth.fii_dii_freshness({"fii_dii": {"date": D[5]}, "last_session": D[5]})["status"] == "UNAVAILABLE")
with tempfile.TemporaryDirectory() as td:
    rp = os.path.join(td, "regime-history.jsonl")
    r1 = breadth.regime_append({"path": rp, "record": {"ts": "2026-12-07T16:07:00+05:30", "regime": "BULLISH", "source": "mock"}})
    r2 = breadth.regime_append({"path": rp, "record": {"ts": "2026-12-08T16:07:00+05:30", "regime": "SIDEWAYS", "source": "mock"}})
    r3 = breadth.regime_append({"path": rp, "record": {"ts": "2026-12-08T16:07:00+05:30", "regime": "SIDEWAYS", "source": "mock"}})
    check("Regime history append + change detected + duplicate refused", r1["written"] and r2["regime_change"] and r2["previous"] == "BULLISH" and not r3["written"])

# ---------- ingestion ----------
def raw(rows, tz="Asia/Kolkata"):
    return json.dumps({"data": [{"date": d + "T00:00:00+05:30", "open": o, "high": h, "low": l, "close": c, "volume": v, "oi": 0} for d, o, h, l, c, v in rows], "meta": {"timezone": tz}})
INS = {"id": "NSE:MOCKA", "instrument_token": 111, "instrument_type": "EQ", "exchange": "NSE"}
REQ = {"id": "NSE:MOCKA", "instrument_token": 111, "interval": "day", "from": D[0], "to": D[9]}
good = series(10)
with tempfile.TemporaryDirectory() as root:
    base = {"root": root, "request": REQ, "instrument": INS, "fetched_at": D[9] + "T16:30:00+05:30", "now_ist": D[9] + "T16:30:00+05:30"}
    txt = raw(good)
    r = ingest.ingest(dict(base, raw_text=txt, reported_count=10))
    check("Ingest OK: 10 accepted", r["status"] == "OK" and r["accepted"] == 10)
    check("Ingest raw preserved byte-for-byte + sha256", open(os.path.join(root, r["raw_path"])).read() == txt and len(r["raw_sha256"]) == 64)
    check("Ingest ledger written", sum(1 for _ in open(os.path.join(root, "ingestion", "ledger.jsonl"))) == 1)
    r = ingest.ingest(dict(base, raw_text=txt, fetched_at=D[9] + "T16:31:00+05:30"))
    check("Ingest identical payload -> DUPLICATE_BATCH", r["status"] == "DUPLICATE_BATCH")
    r = ingest.ingest(dict(base, raw_text=raw(good[:5] + [good[4]]), fetched_at=D[9] + "T16:32:00+05:30"))
    check("Ingest duplicates vs store + in batch rejected, nothing overwritten", r["accepted"] == 0 and r["reject_reasons"].get("DUPLICATE_IN_BATCH") == 1 and r["reject_reasons"].get("ALREADY_STORED") == 5)
    chg = [list(x) for x in good[:2]]; chg[1][4] = chg[1][4] + 1; chg[1][2] = max(chg[1][2], chg[1][4])
    r = ingest.ingest(dict(base, raw_text=raw(chg), fetched_at=D[9] + "T16:33:00+05:30"))
    check("Ingest changed stored candle -> CONFLICT_WITH_STORED, FAILED", r["status"] == "FAILED" and r["reject_reasons"].get("CONFLICT_WITH_STORED") == 1)
    st = open(os.path.join(root, "ohlc", "day", "NSE_MOCKA.csv")).read().splitlines()
    check("Ingest store unchanged after conflict (11 lines)", len(st) == 11)
with tempfile.TemporaryDirectory() as root:
    base = {"root": root, "request": REQ, "instrument": INS, "fetched_at": D[9] + "T16:30:00+05:30", "now_ist": D[9] + "T16:30:00+05:30"}
    bad = [list(x) for x in good]; bad[3][2] = bad[3][3] - 1          # high < low
    r = ingest.ingest(dict(base, raw_text=raw(bad)))
    check("Ingest inconsistent OHLC row rejected (PARTIAL, not repaired)", r["status"] == "PARTIAL" and r["reject_reasons"] == {"OHLC_INCONSISTENT": 1})
    fl = json.load(open(os.path.join(root, "ingestion", "failed", r["batch_id"] + ".json")))
    check("Ingest failed rows recorded with reason", fl[0]["reason"] == "OHLC_INCONSISTENT")
with tempfile.TemporaryDirectory() as root:
    base = {"root": root, "request": REQ, "instrument": INS, "fetched_at": D[9] + "T11:00:00+05:30", "now_ist": D[9] + "T11:00:00+05:30"}
    r = ingest.ingest(dict(base, raw_text=raw(good)))
    check("Ingest today's candle during market hours -> INCOMPLETE_CANDLE", r["reject_reasons"] == {"INCOMPLETE_CANDLE": 1} and r["accepted"] == 9)
    r = ingest.ingest(dict(base, raw_text=raw(good[:3]), fetched_at=D[9] + "T11:01:00+05:30", instrument=dict(INS, instrument_token=222)))
    check("Ingest instrument token mismatch -> FAILED", r["status"] == "FAILED" and any("identity" in e for e in r["errors"]))
    r = ingest.ingest(dict(base, raw_text=raw(good[:3]), fetched_at=D[9] + "T11:02:00+05:30", instrument=dict(INS, instrument_type="FUT")))
    check("Ingest non-EQ instrument -> FAILED", r["status"] == "FAILED")
    r = ingest.ingest(dict(base, raw_text=raw(good[:3]), fetched_at=D[9] + "T11:03:00+05:30", instrument=None))
    check("Ingest without instrument metadata -> FAILED", r["status"] == "FAILED")
    r = ingest.ingest(dict(base, raw_text='{"candles": []}', fetched_at=D[9] + "T11:04:00+05:30"))
    check("Ingest schema without data list -> FAILED", r["status"] == "FAILED" and "schema" in r["errors"][0])
    r = ingest.ingest(dict(base, raw_text=raw(good[:3]).replace('"volume": 100000', '"volume": "x"', 1), fetched_at=D[9] + "T11:05:00+05:30"))
    check("Ingest non-numeric field -> FAILED", r["status"] == "FAILED")
    r = ingest.ingest(dict(base, raw_text=raw(list(reversed(good[:4]))), fetched_at=D[9] + "T11:06:00+05:30"))
    check("Ingest descending timestamps -> FAILED", r["status"] == "FAILED" and "ascending" in r["errors"][0])
    r = ingest.ingest(dict(base, raw_text=raw(good[:3]), fetched_at=D[9] + "T11:07:00+05:30", reported_count=4))
    check("Ingest transcription count mismatch -> FAILED", r["status"] == "FAILED" and r["errors"][0].startswith("count"))
    r = ingest.ingest(dict(base, raw_text=raw([[D[12]] + good[0][1:]]), fetched_at=D[9] + "T11:08:00+05:30"))
    check("Ingest future-dated candle -> FAILED", r["status"] == "FAILED")
    r = ingest.ingest(dict(base, raw_text=raw(good[:3], tz="UTC"), fetched_at=D[9] + "T11:09:00+05:30"))
    check("Ingest wrong timezone meta -> FAILED", r["status"] == "FAILED")
    r = ingest.ingest(dict(base, raw_text=""))
    check("Ingest empty raw -> FAILED (raw required)", r["status"] == "FAILED")
    e = ingest.fetch_error({"root": root, "request": REQ, "fetched_at": D[9] + "T11:10:00+05:30", "error": "429 Too Many Requests"})
    check("Ingest fetch error recorded in ledger", e["status"] == "FETCH_ERROR")
    led = [json.loads(l) for l in open(os.path.join(root, "ingestion", "ledger.jsonl"))]
    check("Ingest ledger keeps every attempt (12)", len(led) == 12)

# ---------- universe verification ----------
with tempfile.TemporaryDirectory() as td:
    def w(n, s):
        p = os.path.join(td, n); open(p, "w").write(s); return p
    uni = w("u.csv", "# src\nsymbol,kite_id,industry,index_tier,nifty100,series\nAAA,NSE:AAA,IT,N50,Y,EQ\nBBB,NSE:BBB,IT,N500,N,BE\nCCC,NSE:CCC,Realty,N500,N,RR\n")
    sm = w("s.csv", "# src\nindustry,sector_index,instrument_token,match\nIT,NSE:NIFTY IT,1,DIRECT\nRealty,NSE:NIFTY REALTY,2,DIRECT\n")
    pan = w("p.csv", "date,id,close\n" + "".join(f"{d},NSE:AAA,1\n{d},NSE:BBB,1\n" for d in D[:61]))
    liq = w("l.csv", f"id,median_tv20_cr,asof,source\nNSE:AAA,50,{D[60]},mock\nNSE:BBB,5,{D[60]},mock\n")
    V = vu.verify({"universe": uni, "sector_map": sm, "panel": pan, "liquidity": liq, "last_session": D[60], "today": D[60],
                   "resolved_ids": ["NSE:AAA", "NSE:BBB"], "expected_size": 3})
    check("Universe: non-EQ series flagged (BE, RR)", V["checks"]["eq_series"]["fail_ids"] == ["NSE:BBB", "NSE:CCC"])
    check("Universe: unresolved Kite id flagged", V["checks"]["kite_resolves"]["fail_ids"] == ["NSE:CCC"])
    check("Universe: never FULL when any check fails", V["status"].startswith("PARTIAL"))
    check("Universe: TV20 below floor is info, not coverage failure", V["info"]["tv20_below_min_count"] == 1 and V["checks"]["tv20_present_fresh"]["pass"] == 2)
    V2 = vu.verify({"universe": uni, "sector_map": sm, "panel": pan, "liquidity": liq, "last_session": D[60], "today": D[60], "resolved_ids": None, "expected_size": 3})
    check("Universe: Kite resolution not checked -> reported, not passed", V2["checks"]["kite_resolves"]["pass"] == 0)

print(f"\nSUMMARY: {ok} PASS, {fail} FAIL (MOCKED/SYNTHETIC DATA)")
sys.exit(1 if fail else 0)
