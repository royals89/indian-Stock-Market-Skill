# Changelog — indian-equity-swing-intel

## 1.3.0 — 07 Dec 2026
- New skill `corporate-action-and-price-adjustment` (splits, bonus, rights, dividends, mergers/demergers, symbol/ISIN changes; factors derived only from filed terms; series verification; audited adjusted copies; impact on indicators, levels, holdings and backtests). 13 skills = 1 master + 12 specialists.
- `market-data-quality`: audited ingestion (`ingest.py`): raw output preserved, schema/timestamp/identity/OHLC/duplicate/incomplete checks, ingestion ledger, failed-row records, no silent repair. Large gaps now go to the corporate-action skill.
- `equity-market-analysis`: `breadth.py` (A/D, % above EMA20/50/200, 52-week highs/lows with coverage labels, sector RS persistence, FII/DII freshness, regime history).
- `swing-trade-performance-analytics`: MAE/MFE, entry/exit slippage, gap-through-stop, NIFTY 500 TRI benchmark (PROXY label for price index), bootstrap 95 % CIs, sample-size warnings, horizon and entry-type groups.
- `stock-screening-intelligence`: `verify_universe.py` coverage report (EQ series, Kite resolution, sector map, TV20, RS60 history, freshness).
- Integration notes in technical, fundamental, news, journal, Zerodha monitor and master skills.
- Kite security: `orders` documented as a mixed read/write tool; `market option_chain` added to the forbidden list; Blocked `orders` handled as ORDERS UNAVAILABLE.
- Tests: `test_v13.py` (102 checks), `test_manifest.py` (30 checks: plugin description ≤ 500 characters, 13 skills, frontmatter), `run_all.py`, pytest wrapper.
- plugin.json description shortened to 387 characters (the uploader rejects > 500).
- `tools/check_no_account_data.py` public-repo guard.
- Docs: one authoritative report (`activation-report.md`); stale v1.0/v1.1/v1.2 references and skill counts fixed; README label list aligned with the approved 8 labels.
- No change to trading parameters, strategies, labels or regime thresholds.

## 1.2.1 — 07 Dec 2026
Dashboard dataset columns fixed (trade-plan columns filled for every sized row).

## 1.2.0 — 07 Dec 2026
Zerodha read-only monitor, trade journal, market-data quality, performance analytics; 8 labels; 6-level regime; full NIFTY 500 screen via EOD panel.

## 1.1.0 — 07 Dec 2026
Approved limits and rules (liquidity, stop, R:R, blackout, regime/VIX gates, concentration).

## 1.0.0 — 07 Dec 2026
First equity swing plugin (8 skills) replacing the retired F&O bot (archived).
