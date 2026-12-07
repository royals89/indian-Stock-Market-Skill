# Signal log (audit trail)

One JSON line per event in `signals/YYYY-MM.jsonl`, appended by the bot's scheduled runs. Schema: `plugin/skills/indian-fo-market-intelligence/references/audit-log.md`.

Every record has `record_class`: RESEARCH_SIGNAL (hypothetical), PAPER_OBSERVATION (observed price after a signal) or EXECUTED_TRADE (only when the owner reports a real trade). Lines are never edited or deleted.
