# Candle ingestion workflow (v1.3)

Root: `/mnt/project-files/equity-bot/data/` (private project files).

1. Call Kite `market search get_by_id` once per symbol per run → instrument metadata (id, instrument_token, instrument_type, exchange).
2. Call Kite `market historical` (interval `day`) with an explicit from/to window. Note the candle count shown in the result and the IST time of the call (`date`, never estimated).
3. Write the tool result text exactly as returned into the `raw_text` field; never reformat, round, sort or drop rows. Run `scripts/ingest.py` op `ingest` with `request`, `instrument`, `fetched_at`, `now_ist`, `reported_count`.
4. Tool error / timeout / 429 → op `fetch_error` with the error text. No retry loop beyond the master skill's back-off.
5. Read the ledger result: OK → use; PARTIAL → use accepted rows, list rejected reasons under Data quality; FAILED / DUPLICATE_BATCH → do not use this batch.

| Layout | Content | Mode |
|---|---|---|
| `raw/YYYY-MM-DD/<batch_id>.json` | exact tool output | write once, never edited |
| `ohlc/day/<EXCH>_<SYMBOL>.csv` | accepted candles + batch_id | append only; conflicts rejected |
| `ingestion/ledger.jsonl` | one line per attempt | append only |
| `ingestion/failed/<batch_id>.json` | rejected rows with reason | write once |

Limits (stated in every report that uses ingested data): the raw text is written by Claude from the tool result (no tool pipes MCP output straight to disk); the count check and sha256 detect truncation and later edits but cannot prove a transcription is character-perfect. Kite day candles carry a date with no exchange timestamp; freshness is the fetch time. Whether history is corporate-action adjusted is never assumed (see `corporate-action-and-price-adjustment`).
