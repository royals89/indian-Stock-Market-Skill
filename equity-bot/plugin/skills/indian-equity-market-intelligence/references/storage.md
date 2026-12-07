# Persistent storage (project files; there is no database)

Root: `/mnt/project-files/equity-bot/` (shared, survives sessions; last write wins → append-only files, dated snapshots).
| Path | Content | Writer | Mode |
|---|---|---|---|
| `signals/YYYY-MM.jsonl` | research signals, watchlist, labels, tracking events | master | append |
| `broker-snapshots/YYYY-MM-DD_HHMM.json` | reconcile.py output (orders, fills, holdings, positions) | zerodha-readonly-monitor | new file per run |
| `journal/events.jsonl` | PLAN / FILL / revisions / decisions / reviews | portfolio-and-trade-journal | append |
| `journal/exports/YYYY-MM.csv` | spreadsheet export | journal | rewrite monthly file |
| `data/eod_closes.csv` | EOD close panel for RS (Kite ohlc/historical) | screening | append |
| `data/liquidity.csv` | median 20D traded value per symbol | screening | rewrite (small) |
| `dq-incidents/YYYY-MM.jsonl` | data-quality failures | market-data-quality | append |
| `dashboard/snapshots/YYYY-MM-DD_HHMM.json` | full run snapshot (dataset columns in dashboard-snapshot.md) | master | new file per run |
| `dashboard/latest.json` | copy of the newest snapshot | master | rewrite |
| `performance/YYYY-Www.json` | perf.py output | performance analytics | new file per week |
| `research/registry.jsonl` | registered hypotheses / parameter sets | performance analytics | append; never edit |
| `reports/YYYY-MM-DD_<mode>.md` | run report | master | new file per run |
Re-read a shared file just before appending. If a write fails, print the content and say it was not persisted. Version history = dated files + optional commits to the GitHub repo (with user approval).
