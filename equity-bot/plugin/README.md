# indian-equity-swing-intel v1.3.0

Claude plugin: **Indian Equity Swing Trading Intelligence Bot** + **Zerodha read-only portfolio monitor**.
Research-only NSE/BSE cash-equity swing analysis (2–30 sessions), max ₹10,000 per BUY candidate, whole shares, long only. No F&O, no intraday, no short selling, never places orders.

## Components
- Agent: `agents/indian-equity-swing-trading-intelligence-bot.md` → master skill `indian-equity-market-intelligence`
- 13 skills under `skills/`: master `indian-equity-market-intelligence` + 12 specialists (list: `../activation-report.md`)
- Scripts: `eq_calc.py` (sizing/charges), `indicators.py` (EMA/RSI/MACD/ADX/ATR/pivots/RS), `regime.py` (6-level regime), `screen_universe.py` (NIFTY 500 EOD panel + score), `labels.py` (8 research labels), `dq_check.py` (data quality), `reconcile.py` (broker reconciliation), `journal.py` (FIFO journal), `perf.py` (performance analytics, MAE/MFE, slippage, TRI, CIs), `ca_adjust.py` (corporate-action factors, series verification, audit), `ingest.py` (audited candle ingestion), `breadth.py` (breadth, sector persistence, FII/DII freshness, regime history), `verify_universe.py` (NIFTY 500 coverage)
- Universe: `skills/stock-screening-intelligence/references/nifty500.csv` (niftyindices.com, 2026-12-07)
- Config (all values user-approved 07 Dec 2026): `skills/indian-equity-market-intelligence/references/config.md`

## Tests (mocked / simulated data, no network)
```bash
python3 tests/run_all.py            # 38 + 84 + 102 + 30 checks
python3 -m pytest -q tests          # pytest wrapper over the same scripts
```

## Build the .plugin package
```bash
cd equity-bot/plugin && zip -r ../indian-equity-swing-intel-v1.3.0.plugin . -x '*/__pycache__/*' '*.pyc' '.pytest_cache/*'
```
