# Signal log (audit trail)

## Storage (in order of preference; use the first that is available in this session)
1. `signals/YYYY-MM.jsonl` in the bot's private audit repository, if one is attached to the session (commit with message `signal-log: <run mode> <date> <time>`).
2. `/mnt/project-files/fo-bot/signals/YYYY-MM.jsonl` if that folder exists.
3. Neither available → print the JSON lines in a fenced block in the run output and add "Signal log not persisted" to Data gaps.

Never rewrite or delete earlier lines. Status changes are new lines referencing the same `signal_id`.

## Record classes (field `record_class`, mandatory)
- `RESEARCH_SIGNAL` — produced by the bot (hypothetical).
- `PAPER_OBSERVATION` — observed price movement after a signal.
- `EXECUTED_TRADE` — only if the user explicitly reports an actual trade; never inferred.

## JSON line schema
```json
{"ts_ist":"","record_class":"RESEARCH_SIGNAL","signal_id":"","event":"NEW_SIGNAL|ENTRY_TRIGGERED|TARGET_1|TARGET_2|TARGET_3|STOP_LOSS|INVALIDATED|NO_TRADE|DATA_UNAVAILABLE","run_mode":"","underlying":"","tradingsymbol":"","strategy":"","expiry":"","strike":0,"option_type":"","lot_size":0,"lots":0,"entry":0,"stop_loss":0,"targets":[0,0,0],"total_premium":0,"est_charges":0,"max_loss":0,"validation":{"passed":0,"failed":[]},"snapshot":{"spot":0,"ltp":0,"bid":0,"ask":0,"oi":0,"volume":0,"iv_calc":null,"quote_ts":"","age_sec":0},"alert_delivered":"push|in-run-only|failed","observed_move":{"high_since":0,"low_since":0,"window":""},"data_gaps":[]}
```
