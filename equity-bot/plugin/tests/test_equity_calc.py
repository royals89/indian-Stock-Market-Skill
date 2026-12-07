# SIMULATED DATA ONLY. Not market data, not a recommendation.
import sys, os, math, json, random
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "skills", "equity-risk-management", "scripts"))
sys.path.insert(0, os.path.join(H, "..", "skills", "equity-technical-analysis", "scripts"))
import eq_calc as e, indicators as ind
ok = fail = 0
def check(name, cond):
    global ok, fail
    print(("PASS " if cond else "FAIL ") + name); ok += bool(cond); fail += (not cond)

base = dict(entry=412.5, stop_loss=389.0, targets=[450.0, 480.0, 515.0], exchange="NSE",
            allocation=10000, min_rr_t1=1.2, min_rr_t2=2.0, max_sl_pct=0.10)
r = e.size_position(base)
buf = e.round_trip(10000, 10000, "NSE")
check("charges buffer = round trip on Rs10,000 (~Rs38)", 37 < buf < 40)
check("quantity = floor((10000-buffer)/entry)", r["quantity"] == math.floor((10000 - buf) / 412.5))
check("whole shares (int)", isinstance(r["quantity"], int))
check("investment + buy charges <= 10,000", r["total_outlay"] <= 10000)
check("investment = entry x qty", abs(r["total_investment"] - 412.5 * r["quantity"]) < 0.01)
check("planned price risk = (entry-SL) x qty", abs(r["planned_price_risk"] - 23.5 * r["quantity"]) < 0.01)
check("max planned loss includes charges", r["maximum_planned_loss"] > r["planned_price_risk"])
check("accept valid simulated setup", r["verdict"] == "ACCEPT")
check("remaining allocation >= 0", r["remaining_allocation"] >= 0)
check("DP charge only on sell leg", e.leg_charges(10000, "BUY")["dp"] == 0 and e.leg_charges(10000, "SELL")["dp"] == 15.34)
check("stamp only on buy leg", e.leg_charges(10000, "SELL")["stamp"] == 0 and e.leg_charges(10000, "BUY")["stamp"] == 1.5)
check("BSE txn charge differs from NSE", e.leg_charges(10000, "BUY", "BSE")["txn"] != e.leg_charges(10000, "BUY", "NSE")["txn"])
r2 = e.size_position(dict(base, entry=10500.0, stop_loss=10000.0, targets=[11000, 11500, 12000]))
check("reject: one share > Rs10,000", r2["verdict"] == "REJECT" and r2["quantity"] == 0)
r3 = e.size_position(dict(base, entry=9990.0, stop_loss=9500.0, targets=[10600, 11200, 11800]))
check("reject: 1 share + charges > Rs10,000 (9990)", r3["verdict"] == "REJECT")
r4 = e.size_position(dict(base, stop_loss=360.0))
check("reject: stop >10% away (not widened)", r4["verdict"] == "REJECT" and any("exceeds max" in x for x in r4["reasons"]))
r5 = e.size_position(dict(base, targets=[420.0, 425.0, 430.0]))
check("reject: poor net R:R", r5["verdict"] == "REJECT")
r6 = e.size_position(dict(base, stop_loss=415.0))
check("reject: SL above entry", r6["verdict"] == "REJECT")
r7 = e.size_position(dict(base, allocation=15000))
check("reject: allocation above approved 10,000", r7["verdict"] == "REJECT")
r8 = e.size_position(dict(base, targets=[480.0, 450.0, 515.0]))
check("reject: targets not ascending", r8["verdict"] == "REJECT")

# Indicators on SIMULATED candles
random.seed(7)
rows, p = [], 100.0
from datetime import date, timedelta
d = date(2025, 1, 1)
while len(rows) < 300:
    d += timedelta(days=1)
    if d.weekday() >= 5: continue
    o = p; p = p * (1 + random.gauss(0.0015, 0.012)); c = p
    rows.append([d.isoformat(), round(o, 2), round(max(o, c) * 1.005, 2), round(min(o, c) * 0.995, 2), round(c, 2), random.randint(1000000, 3000000)])
a = ind.analyse({"symbol": "SIM:TEST", "candles": rows, "quote_last_price": rows[-1][4]})
check("indicators status OK on 300 simulated bars", a["status"] == "OK")
check("EMA200 available with >=200 bars", a["daily"]["ema200"] is not None)
check("RSI in 0..100", 0 <= a["daily"]["rsi14"] <= 100)
check("ADX computed", a["daily"]["adx14"] is not None)
check("weekly resample ~ bars/5", 55 <= a["weekly"]["bars"] <= 65)
check("last close matches quote", a["stats"]["last_close_vs_quote_diff_pct"] == 0)
# RSI known value: monotonic rise -> 100
check("RSI = 100 on only-up series", ind.rsi([float(i) for i in range(1, 40)])[-1] == 100.0)
# EMA known value: constant series -> constant
check("EMA of constant = constant", abs(ind.ema([5.0] * 30, 20)[-1] - 5.0) < 1e-12)
bad = [r[:] for r in rows]; bad[100][2] = bad[100][3] - 1
check("reject corrupted OHLC", ind.analyse({"candles": bad})["status"] == "REJECT_DATA")
check("insufficient history flagged", ind.analyse({"candles": rows[:40]})["status"] == "INSUFFICIENT_HISTORY")
short = ind.analyse({"candles": rows[:150]})
check("EMA200 UNAVAILABLE (not invented) with 150 bars", short["daily"]["ema200"] is None and "ema200_note" in short["daily"])
check("52W high not reported from <245 bars", short["stats"]["high_52w"] is None)
check("52W high reported with 300 bars", a["stats"]["high_52w"] is not None)
f = e.check_freshness
check("stale: yesterday quote rejected", f("2026-12-04T15:29:59+05:30", "2026-12-07T10:00:00+05:30", "MARKET_HOURS")[0] == "STALE")
check("stale: 10-min-old quote rejected in market hours", f("2026-12-07T10:00:00+05:30", "2026-12-07T10:10:00+05:30", "MARKET_HOURS")[0] == "STALE")
check("fresh: 30s quote accepted", f("2026-12-07T10:00:00+05:30", "2026-12-07T10:00:30+05:30", "MARKET_HOURS")[0] == "FRESH")
check("stale: post-market run before 15:30", f("2026-12-07T15:00:00+05:30", "2026-12-07T15:10:00+05:30", "POST_MARKET", "2026-12-07")[0] == "STALE")
check("stale: post-market with old candle", f("2026-12-07T15:50:00+05:30", "2026-12-07T15:55:00+05:30", "POST_MARKET", "2026-12-04")[0] == "STALE")
check("fresh: post-market with today candle", f("2026-12-07T15:50:00+05:30", "2026-12-07T15:55:00+05:30", "POST_MARKET", "2026-12-07")[0] == "FRESH")
print(f"\nSUMMARY: {ok} PASS, {fail} FAIL (SIMULATED DATA)")
print("EXAMPLE SIZING (SIMULATED):", json.dumps({k: r[k] for k in ("quantity","total_investment","buy_side_charges","total_outlay","remaining_allocation","risk_per_share","maximum_planned_loss")}))
print("TARGETS (SIMULATED):", json.dumps(r["targets"]))
sys.exit(1 if fail else 0)
