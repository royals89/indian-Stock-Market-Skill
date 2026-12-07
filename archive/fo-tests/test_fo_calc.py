# SIMULATED DATA ONLY — not market data.
import sys, math
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin", "skills", "derivatives-risk-management", "scripts"))
import fo_calc as f
ok = 0
def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name); ok += cond
# 1 IV round trip
p = f.bs_price(100, 100, 7/365, 0.06, 0.15, "CE")
iv = f.implied_vol(p, 100, 100, 7/365, 0.06, "CE")
check("IV round-trip recovers 0.15", abs(iv - 0.15) < 1e-3)
# 2 put-call parity
c = f.bs_price(100, 105, 0.1, 0.06, 0.2, "CE"); pp = f.bs_price(100, 105, 0.1, 0.06, 0.2, "PE")
check("put-call parity", abs((c - pp) - (100 - 105*math.exp(-0.006))) < 1e-9)
# 3 IV None below intrinsic
check("IV UNAVAILABLE below intrinsic", f.implied_vol(1, 110, 100, 0.05, 0.06, "CE") is None)
base = dict(entry=120.0, bid=119.5, ask=120.5, lot_size=65, tick=0.05, delta=0.5, gamma=0.002,
            trig_u=100.0, inval_u=60.0, targets_u=[160.0, 200.0, 240.0], charges_entry=40, charges_rt=80,
            budget=10000, max_sl_pct=0.35, min_rr_t1=1.5, min_rr_t2=2.0)
r = f.size_buy(base)
check("lots fit budget (1 lot of 65 @120)", r["lots"] == 1 and r["total_premium"] + 40 <= 10000)
check("accept valid setup", r["verdict"] == "ACCEPT")
check("max loss = (entry-SL)*qty+charges", abs(r["max_loss"] - ((120 - r["stop_loss"]) * 65 + 80)) < 0.01)
r2 = f.size_buy(dict(base, entry=160.0, bid=159.5, ask=160.5))
check("reject when one lot > budget (160*65=10400)", r2["verdict"] == "REJECT")
r3 = f.size_buy(dict(base, inval_u=0.0))
check("reject SL looser than cap", r3["verdict"] == "REJECT" and any("cap" in x for x in r3["reasons"]))
r4 = f.size_buy(dict(base, targets_u=[105.0, 110.0, 115.0]))
check("reject poor RR", r4["verdict"] == "REJECT")
r5 = f.size_buy(dict(base, entry=125.0))
check("reject entry outside bid/ask", r5["verdict"] == "REJECT")
print(f"{ok}/10 passed")
