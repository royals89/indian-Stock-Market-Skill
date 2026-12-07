# Command Center data files (v1.2.1)

The Command Center is a private Data-type artifact. Its page (`files/index.html`) is fixed; runs only replace its **data files**. Never change the page from a scheduled run, never declare the `mcp` capability (it could reach Kite write modes).

## Per run
1. Write one JSON array per dataset to `/mnt/project-files/equity-bot/dashboard/data/<id>.json` (columns below). Also keep the full run snapshot in `dashboard/snapshots/YYYY-MM-DD_HHMM.json` and `dashboard/latest.json`.
2. If the claude-artifacts tools exist: `upload_asset` each file, then for each dataset `db_get datasets/<id>` and `db_write` op `update` with `ifVersion`, setting `source.url` to the new `/_blob/...` url and `updated: {at: <UTC now from a clock>, by: "Claude (<mode> run)"}`. Keep `description` one factual sentence for this run.
3. Failure → report "Dashboard not refreshed: <reason>" and continue.

## Rules
- Use exactly these column names. Numbers are JSON numbers; unknown or not computed = `null` (never a guess, never text in a number column).
- Times are ISO 8601 with `+05:30`. Dates `YYYY-MM-DD`.
- Empty array = nothing recorded this run (the page says so).

## Columns
| Dataset | Columns |
|---|---|
| `market` (1 row) | as_of, regime, nifty_trend, vix, vix_5d_chg_pct, advances, declines, unchanged, ad_ratio, breadth_status, pct_above_ema50, new_buy_allowed, regime_basis, data_label, screen_coverage, source |
| `indices` | index, last, prev_close, chg_pct, chg_1w_pct, trend, note |
| `sectors` | rank, sector, index, match, last, chg_1d_pct, chg_1w_pct, chg_1m_pct, rs_vs_n500, rs20, rs60, above_ema20, above_ema50 |
| `events` | date, event, scope, risk (High / Medium / Low or source status) |
| `opps` | signal_id, symbol, sector, decision (one of the 8 labels), setup (strategy name), ltp, price_ts, entry_lo, entry_hi, entry_trigger, stop, t1, t2, t3, qty, invest, charges, risk_inr, reward_t2, rr_t1, rr_t2, grade, score, rs20, rs60, tv20_cr, note, source |
| `orders` | order_id, symbol, exchange, product, txn, order_type, qty, filled, pending, avg_price, status, order_ts, scope (IN SCOPE / OUT OF SCOPE (…)), status_message |
| `holdings` | symbol, exchange, kind, sector, qty, t1_qty, avg, ltp, prev_close, day_chg_pct, invested, value, unrealised, unrealised_pct, realised, in_scope, source |
| `risk` | symbol, avg, ltp, ai_stop, broker_stop (price, NONE or UNKNOWN (reason)), t1, t2, t3, label, alert |
| `news` | ts, company, category, headline, source, url, sentiment, status (CONFIRMED / UNVERIFIED …), priced_in |
| `trades` | trade_id, symbol, strategy, entry_date, exit_date, qty, entry, exit, net_pnl, r_multiple, regime, sector, kind (ACTUAL / HYPOTHETICAL) |
| `dq` | check, status, severity (ok / warn / bad), value |

### `opps` plan columns
Fill entry_lo, entry_hi, entry_trigger, stop, t1–t3, qty, invest, charges, risk_inr, reward_t2, rr_t1, rr_t2 for **every row that has a computed plan** from `equity-risk-management` (`eq_calc.py`): all BUY CANDIDATE and WAIT FOR CONFIRMATION rows, and WATCHLIST rows whose plan was sized but failed a check (say which check in `note`). Rows with no plan keep them `null`. `risk_inr` = maximum planned loss incl. round-trip charges at the stop; `reward_t2` = net profit at T2; `rr_*` = net R:R. `invest` + buy charges ≤ ₹10,000. `note` = why + failed checks; `grade` = validation grade if any.
