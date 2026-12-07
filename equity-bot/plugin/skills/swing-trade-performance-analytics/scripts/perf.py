"""Swing-trade performance analytics (stdlib only). Never calls any API.

Input JSON on stdin:
{"trades": [{"id": "...", "source": "ACTUAL" | "HYPOTHETICAL", "strategy": "1 Breakout BUY",
             "regime": "BULLISH", "sector": "IT", "entry_ts": "2026-10-01", "exit_ts": "2026-10-09",
             "sessions_held": 6, "net_pnl": 412.3, "planned_max_loss": 450.0}],
 "group_by": ["strategy", "regime", "sector"],      # optional
 "min_sample": 30,                                   # below this: INSUFFICIENT SAMPLE
 "oos_fraction": 0.3}                                # last 30% of trades by exit date = out-of-sample
ACTUAL and HYPOTHETICAL trades are never mixed in one statistic.
"""
import json, sys, statistics

def stats(ts, min_sample):
    n = len(ts)
    if n == 0:
        return {"n": 0, "status": "NO DATA"}
    pnl = [float(t["net_pnl"]) for t in ts]
    wins = [p for p in pnl if p > 0]; losses = [p for p in pnl if p <= 0]
    gw, gl = sum(wins), -sum(losses)
    eq = peak = dd = 0.0
    for t in sorted(ts, key=lambda t: (t["exit_ts"], t.get("id", ""))):
        eq += float(t["net_pnl"]); peak = max(peak, eq); dd = max(dd, peak - eq)
    r = [float(t["net_pnl"]) / float(t["planned_max_loss"]) for t in ts if t.get("planned_max_loss")]
    held = [int(t["sessions_held"]) for t in ts if t.get("sessions_held") is not None]
    out = {"n": n, "win_rate_pct": round(100 * len(wins) / n, 1),
           "avg_win": round(statistics.mean(wins), 2) if wins else None,
           "avg_loss": round(statistics.mean(losses), 2) if losses else None,
           "expectancy_rs": round(statistics.mean(pnl), 2),
           "expectancy_r": round(statistics.mean(r), 3) if r else None,
           "profit_factor": round(gw / gl, 2) if gl > 0 else ("INF (no losses)" if gw > 0 else None),
           "net_total": round(sum(pnl), 2), "max_drawdown_rs": round(dd, 2),
           "avg_sessions_held": round(statistics.mean(held), 1) if held else None,
           "status": "OK" if n >= min_sample else f"INSUFFICIENT SAMPLE (n={n} < {min_sample}): descriptive only, no profitability claim"}
    return out

def analyse(inp):
    trades = inp.get("trades", []); ms = int(inp.get("min_sample", 30))
    gb = inp.get("group_by", ["strategy", "regime", "sector"]); oosf = float(inp.get("oos_fraction", 0.3))
    out = {"type": "CALCULATED", "min_sample": ms, "by_source": {}}
    for src in ("ACTUAL", "HYPOTHETICAL"):
        ts = [t for t in trades if t.get("source") == src]
        if not ts:
            continue
        block = {"overall": stats(ts, ms), "groups": {}}
        for g in gb:
            groups = {}
            for t in ts:
                groups.setdefault(str(t.get(g, "UNKNOWN")), []).append(t)
            block["groups"][g] = {k: stats(v, ms) for k, v in sorted(groups.items())}
        srt = sorted(ts, key=lambda t: t["exit_ts"]); cut = int(len(srt) * (1 - oosf))
        ins, oos = stats(srt[:cut], ms), stats(srt[cut:], ms)
        flag = None
        if ins.get("n") and oos.get("n") and ins.get("expectancy_rs") is not None and oos.get("expectancy_rs") is not None:
            if ins["expectancy_rs"] > 0 and oos["expectancy_rs"] <= 0:
                flag = "OUT-OF-SAMPLE FAILURE: in-sample edge did not persist (possible overfit)"
            elif ins["expectancy_rs"] > 0 and oos["expectancy_rs"] < 0.5 * ins["expectancy_rs"]:
                flag = "OUT-OF-SAMPLE DEGRADATION > 50%"
        block["walk_forward"] = {"in_sample": ins, "out_of_sample": oos, "flag": flag}
        under = [f"{g}={k}" for g, d in block["groups"].items() for k, s in d.items()
                 if s.get("n", 0) >= ms and s.get("expectancy_rs") is not None and s["expectancy_rs"] < 0]
        block["underperforming_setups"] = under
        out["by_source"][src] = block
    unknown = [t.get("id") for t in trades if t.get("source") not in ("ACTUAL", "HYPOTHETICAL")]
    if unknown:
        out["rejected_trades"] = {"reason": "source must be ACTUAL or HYPOTHETICAL", "ids": unknown}
    return out

if __name__ == "__main__":
    print(json.dumps(analyse(json.loads(sys.stdin.read())), indent=1))
