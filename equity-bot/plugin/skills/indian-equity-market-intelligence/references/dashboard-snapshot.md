# Dashboard snapshot (feeds the "INDIAN EQUITY SWING TRADING COMMAND CENTER" artifact)

Each run writes one JSON object; the artifact page renders only this object (it never calls Kite or any connector).
Every leaf value that comes from data is an object `{"v": <value>, "src": "KITE|BROKER|CALC|EXT|CONFIG|AI", "ts": "<IST ISO>", "status": "LIVE|DELAYED|HISTORICAL|UNAVAILABLE|UNVERIFIED"}`; missing values use `"v": null, "status": "UNAVAILABLE"` — never a guess.
```
{
 "meta": {"run_id", "mode", "generated_at", "market_status", "data_label": "DRY RUN|LIVE RUN|DEMO", "kite_session", "sync_status", "failures": []},
 "market": {"nifty50", "nifty500", "regime", "regime_reasons", "vix", "breadth": {"adv","dec","unch","used"},
            "sectors": [{"name","index","chg_1d","chg_1w","chg_1m","rs20","rank","match"}], "events": []},
 "opportunities": [{"symbol","setup","price","entry_range","stop","targets":[],"rr":[],"grade","label","freshness","qty","investment","max_loss"}],
 "orders": [reconcile.py orders rows + "last_verified"], "out_of_scope_orders_count",
 "portfolio": {"holdings": [...], "positions": [...], "totals": {...}, "sector_exposure": [{"sector","value","pct"}]},
 "risk": [journal.py risk rows],
 "news": [{"headline","company","publisher","published_ist","url","status","impact","priced_in"}],
 "performance": {perf.py output or {"status":"NO DATA"}},
 "data_quality": {"kite_status","last_broker_sync","last_quote_ts","last_candle_date","missing":[],"stale":[],"failed_calls":[],"unverified":[]},
 "alerts": [{"type","text","tag": "BROKER-CONFIRMED|MARKET-DATA OBSERVATION|AI-GENERATED WARNING","ts"}],
 "actions": [{"label","symbol","reason"}]
}
```
Publishing: republish the artifact with the new snapshot embedded (`<script id="snapshot" type="application/json">`), keep the dated file in `dashboard/snapshots/`. Do not declare the `mcp` capability on the page (it could reach Kite write modes with the viewer's credentials). The `db` capability needs separate user approval.
