# Corporate-action ledger schema

File: `/mnt/project-files/equity-bot/corporate-actions/ledger.jsonl` (private project file, append-only).

| Field | Required | Notes |
|---|---|---|
| `record_id` | yes | `CA-<SYMBOL>-<ex_date>-<type>` |
| `id` | yes | `NSE:SYMBOL` or `BSE:SYMBOL` at the ex-date |
| `isin` | yes | ISIN at the ex-date |
| `type` | yes | SPLIT, BONUS, RIGHTS, DIVIDEND, MERGER, DEMERGER, SYMBOL_CHANGE, ISIN_CHANGE, NONE_CONFIRMED |
| `ex_date` | yes | YYYY-MM-DD, as filed |
| `record_date` | if filed | |
| `terms` | yes | exactly as filed. SPLIT `old_face_value,new_face_value`; BONUS `new_shares,held_shares`; RIGHTS `new_shares,held_shares,issue_price` (+`cum_price` optional); DIVIDEND `amount_per_share`; DEMERGER `discovered_price`,`cum_price` (price continuity, exchange special session) and/or `retained_cost_pct` (tax cost split, journal only) (+ resulting entity); SYMBOL_CHANGE `old_symbol,new_symbol`; ISIN_CHANGE `old_isin,new_isin` |
| `source_url` | yes | https; NSE/BSE page or company filing |
| `source_kind` | yes | NSE, BSE, COMPANY, REGULATOR (SEBI/RBI/IRDAI; for NONE_CONFIRMED) or NEWS (lead only: can never be VERIFIED) |
| `retrieved_at` | yes | IST timestamp of retrieval |
| `verification` | yes | VERIFIED (official source read and terms match), UNVERIFIED, CONFLICT |
| `claimed_factor` | no | only if a source states a factor; checked against the derived one |
| `supersedes` | no | record_id this record corrects (never edit old lines) |
| `notes` | no | |

`NONE_CONFIRMED`: a large gap confirmed as genuine price action (e.g. results) with an official source; it clears MISSING_CA_RECORD without any adjustment.
