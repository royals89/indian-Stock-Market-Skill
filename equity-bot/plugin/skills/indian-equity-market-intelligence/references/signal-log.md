# Signal log

Path: `/mnt/project-files/equity-bot/signals/YYYY-MM.jsonl` (one JSON object per line, append only).
`record_class`: RESEARCH_SIGNAL | WATCHLIST | NO_TRADE | PAPER_OBSERVATION | EXIT_NOTE. Never EXECUTED. v1.2 adds `label` (one of the 8 research labels) and `regime`.

Fields: `ts_ist`, `signal_id`, `run_mode`, `record_class`, `event` (NEW, ENTRY_TRIGGERED, SL_HIT, T1_HIT, T2_HIT, T3_HIT, INVALIDATED, EXPIRED, EXIT_NOTE, NO_TRADE), `exchange`, `symbol`, `strategy`, `entry`, `entry_range`, `stop_loss`, `targets`, `quantity`, `total_investment`, `est_charges`, `max_planned_loss`, `validation` {status, passed, failed[]}, `snapshot` {price, quote_ts, candle_date}, `evidence_time` (candle used for an event), `alert_delivered`.

De-duplication: before alerting, read the current and previous month files. Do not re-alert the same `signal_id` + `event`. A new BUY for a symbol that has an open research position is not allowed.
Tracking: an open item stays open until SL_HIT, T3_HIT, INVALIDATED, EXPIRED (entry not triggered within validity) or EXIT_NOTE. Events are judged from daily/60-minute candles since the last run and labelled with the candle time; hourly snapshots can miss the exact order of events inside a candle — say so when both SL and target fall in the same candle.

Legacy lines: the two 07 Dec dry-run lines in the older shape were migrated to this schema on 07 Dec 2026 (user-approved); the original objects are kept under `migrated.legacy`. A reader that still meets a line without `ts_ist` treats it as legacy (map `time_ist`→`ts_ist`, `decision`→`label`, `run`→`run_mode`) and never as an open position.
