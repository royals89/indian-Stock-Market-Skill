# indian-equity-swing-intel v1.2.0

Claude plugin: **Indian Equity Swing Trading Intelligence Bot** + **Zerodha read-only portfolio monitor**.
Research-only NSE/BSE cash-equity swing analysis (2–30 sessions), max ₹10,000 per BUY candidate, whole shares, long only. No F&O, no intraday, no short selling, never places orders.

## Components
- Agent: `agents/indian-equity-swing-trading-intelligence-bot.md` → master skill `indian-equity-market-intelligence`
- 12 skills under `skills/` (see the top-level README for the list)
- Scripts: `eq_calc.py` (sizing/charges), `indicators.py` (EMA/RSI/MACD/ADX/ATR/pivots/RS), `regime.py` (6-level regime), `screen_universe.py` (NIFTY 500 EOD panel + score), `labels.py` (8 research labels), `dq_check.py` (data quality), `reconcile.py` (broker reconciliation), `journal.py` (FIFO journal), `perf.py` (performance analytics)
- Universe: `skills/stock-screening-intelligence/references/nifty500.csv` (niftyindices.com, 2026-12-07)
- Config (all values user-approved 07 Dec 2026): `skills/indian-equity-market-intelligence/references/config.md`

## Tests (mocked / simulated data, no network)
```bash
python3 tests/test_equity_calc.py   # 38 checks
python3 tests/test_v12.py           # 84 checks
```

## Build the .plugin package
```bash
cd equity-bot/plugin && zip -r ../indian-equity-swing-intel-v1.2.0.plugin . -x '*/__pycache__/*' '*.pyc' '.pytest_cache/*'
```
