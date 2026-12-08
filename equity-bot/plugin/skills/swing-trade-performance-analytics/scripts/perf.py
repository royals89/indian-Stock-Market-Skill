"""Swing-trade performance analytics (stdlib only). Never calls any API.

Input JSON on stdin:
{"trades": [{"id": "...", "source": "ACTUAL" | "HYPOTHETICAL", "strategy": "1 Breakout BUY",
             "regime": "BULLISH", "sector": "IT", "entry_ts": "2026-10-01", "exit_ts": "2026-10-09",
             "sessions_held": 6, "net_pnl": 412.3, "planned_max_loss": 450.0}],
 "group_by": ["strategy", "regime", "sector"],      # optional
 "min_sample": 30,                                   # below this: INSUFFICIENT SAMPLE
 "oos_fraction": 0.3}                                # last 30% of trades by exit date = out-of-sample
ACTUAL and HYPOTHETICAL trades are never mixed in one statistic.

v1.3 additions (all optional per trade, backward compatible):
  "qty", "planned_entry", "actual_entry", "planned_exit", "actual_exit", "stop_loss", "entry_type",
  "candles": [[d,o,h,l,c,v], ...]   daily candles from entry date to exit date (corporate-action checked)
  -> per-trade MAE/MFE, entry/exit slippage, gap-through-stop.
Top-level optional:
  "benchmark": {"name": "NIFTY 500 TRI", "kind": "TRI" | "PRICE", "series": {"YYYY-MM-DD": value}}
  -> trade return vs benchmark over the same holding window; kind PRICE is labelled PROXY, never TRI.
  "bootstrap": {"n": 2000, "seed": 7}   -> 95% CI for expectancy and win rate.
Groups also include "horizon" (SHORT 2-5 / NORMAL 6-15 / EXTENDED 16-30 / OUTSIDE) and "entry_type".
"""
import json, random, sys, statistics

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

def horizon(t):
    h = t.get("sessions_held")
    if h is None:
        return "UNKNOWN"
    h = int(h)
    return "SHORT_2_5" if 2 <= h <= 5 else "NORMAL_6_15" if 6 <= h <= 15 else "EXTENDED_16_30" if 16 <= h <= 30 else "OUTSIDE_2_30"

def sample_warning(n, ms):
    if n == 0:
        return "NO DATA"
    if n < 10:
        return f"VERY SMALL SAMPLE (n={n}): statistics are anecdotal"
    if n < ms:
        return f"INSUFFICIENT SAMPLE (n={n} < {ms})"
    return None

def bootstrap_ci(pnl, n_iter=2000, seed=7):
    """Percentile bootstrap 95% CI for mean P&L and win rate. Needs n >= 2."""
    if len(pnl) < 2:
        return None
    rng = random.Random(seed); means, wins = [], []
    for _ in range(n_iter):
        s = [pnl[rng.randrange(len(pnl))] for _ in pnl]
        means.append(statistics.mean(s)); wins.append(100 * sum(1 for x in s if x > 0) / len(s))
    means.sort(); wins.sort()
    lo, hi = int(0.025 * n_iter), int(0.975 * n_iter) - 1
    return {"expectancy_rs_95ci": [round(means[lo], 2), round(means[hi], 2)],
            "win_rate_pct_95ci": [round(wins[lo], 1), round(wins[hi], 1)],
            "method": f"percentile bootstrap, {n_iter} resamples, seed {seed}"}

def path_metrics(t):
    """MAE/MFE, slippage and gap-through-stop for one trade (long only)."""
    out = {}
    q = t.get("qty"); e = t.get("actual_entry")
    c = [x for x in (t.get("candles") or []) if t.get("entry_ts", "") <= x[0] <= t.get("exit_ts", "9999")]
    if e is not None and c:
        lo, hi = min(x[3] for x in c), max(x[2] for x in c)
        out["mae_per_share"] = round(lo - e, 2); out["mfe_per_share"] = round(hi - e, 2)
        if q:
            out["mae_rs"] = round((lo - e) * q, 2); out["mfe_rs"] = round((hi - e) * q, 2)
        sl = t.get("stop_loss")
        if sl and e > sl:
            out["mae_r"] = round((lo - e) / (e - sl), 3); out["mfe_r"] = round((hi - e) / (e - sl), 3)
    if e is not None and t.get("planned_entry"):
        pe = float(t["planned_entry"]); d = e - pe        # BUY: positive = paid more than planned (adverse)
        out["entry_slippage_per_share"] = round(d, 2); out["entry_slippage_pct"] = round(100 * d / pe, 3)
        if q:
            out["entry_slippage_rs"] = round(d * q, 2)
    if t.get("actual_exit") is not None and t.get("planned_exit"):
        px = float(t["planned_exit"]); d = px - float(t["actual_exit"])   # SELL: positive = received less (adverse)
        out["exit_slippage_per_share"] = round(d, 2); out["exit_slippage_pct"] = round(100 * d / px, 3)
        if q:
            out["exit_slippage_rs"] = round(d * q, 2)
    sl = t.get("stop_loss")
    if sl and c:
        gaps = [x for x in c[1:] if x[1] < sl]       # opened below the stop after the entry session
        if gaps:
            g = gaps[0]; fill = t.get("actual_exit", g[1])
            out["gap_through_stop"] = {"date": g[0], "open": g[1], "stop": sl,
                                       "gap_below_stop_per_share": round(sl - g[1], 2),
                                       "extra_loss_vs_stop_rs": round((sl - fill) * q, 2) if q else None}
        else:
            out["gap_through_stop"] = None
    return out

def bench_return(series, d0, d1):
    s = sorted(series.items()); a = [v for d, v in s if d <= d0]; b = [v for d, v in s if d <= d1]
    if not a or not b:
        return None
    return round(100 * (b[-1] / a[-1] - 1), 3)

def benchmark_block(ts, bm):
    if not bm or not bm.get("series"):
        return {"status": "UNAVAILABLE: no benchmark series supplied"}
    label = bm.get("name", "benchmark") if bm.get("kind") == "TRI" else f"PROXY: {bm.get('name', 'index')} price return (not TRI)"
    rows, excess = [], []
    for t in ts:
        inv = t.get("investment") or ((t.get("actual_entry") or 0) * (t.get("qty") or 0))
        if not inv:
            continue
        br = bench_return(bm["series"], t["entry_ts"], t["exit_ts"])
        if br is None:
            continue
        tr = round(100 * float(t["net_pnl"]) / inv, 3); excess.append(tr - br)
        rows.append({"id": t.get("id"), "trade_return_pct": tr, "benchmark_return_pct": br, "excess_pct": round(tr - br, 3)})
    return {"benchmark": label, "n": len(rows), "avg_excess_pct": round(statistics.mean(excess), 3) if excess else None,
            "beat_benchmark_pct": round(100 * sum(1 for x in excess if x > 0) / len(excess), 1) if excess else None,
            "trades": rows}

def analyse(inp):
    trades = inp.get("trades", []); ms = int(inp.get("min_sample", 30))
    gb = inp.get("group_by", ["strategy", "regime", "sector", "horizon", "entry_type"]); oosf = float(inp.get("oos_fraction", 0.3))
    bs = inp.get("bootstrap", {}); bm = inp.get("benchmark")
    for t in trades:
        t.setdefault("horizon", horizon(t))
    out = {"type": "CALCULATED", "min_sample": ms, "by_source": {}}
    for src in ("ACTUAL", "HYPOTHETICAL"):
        ts = [t for t in trades if t.get("source") == src]
        if not ts:
            continue
        block = {"overall": stats(ts, ms), "groups": {}}
        pnl = [float(t["net_pnl"]) for t in ts]
        block["overall"]["sample_warning"] = sample_warning(len(ts), ms)
        block["overall"]["ci95"] = bootstrap_ci(pnl, int(bs.get("n", 2000)), int(bs.get("seed", 7)))
        paths = {t.get("id"): path_metrics(t) for t in ts if t.get("candles") or t.get("planned_entry")}
        if paths:
            block["per_trade"] = paths
            gts = [k for k, v in paths.items() if v.get("gap_through_stop")]
            es = [v["entry_slippage_pct"] for v in paths.values() if "entry_slippage_pct" in v]
            block["execution"] = {"gap_through_stop_count": len(gts), "gap_through_stop_ids": gts,
                                  "avg_entry_slippage_pct": round(statistics.mean(es), 3) if es else None,
                                  "avg_mae_r": round(statistics.mean([v["mae_r"] for v in paths.values() if "mae_r" in v]), 3)
                                  if any("mae_r" in v for v in paths.values()) else None,
                                  "avg_mfe_r": round(statistics.mean([v["mfe_r"] for v in paths.values() if "mfe_r" in v]), 3)
                                  if any("mfe_r" in v for v in paths.values()) else None}
        if bm:
            block["benchmark"] = benchmark_block(ts, bm)
        for g in gb:
            groups = {}
            for t in ts:
                groups.setdefault(str(t.get(g, "UNKNOWN")), []).append(t)
            block["groups"][g] = {k: dict(stats(v, ms), sample_warning=sample_warning(len(v), ms)) for k, v in sorted(groups.items())}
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
