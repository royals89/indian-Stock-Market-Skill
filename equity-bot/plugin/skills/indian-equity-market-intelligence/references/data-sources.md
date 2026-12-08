# Data sources and provenance

## Kite MCP (official Zerodha hosted server https://mcp.kite.trade/mcp) — verified 2026-12-07 for cash equity
Allowed (APPROVED 07 Dec 2026; v1.3 adds connector status below): `market` modes `quote`, `ltp`, `ohlc`, `historical`, `search`; `session` mode=status; `help`; `portfolio` modes `holdings`, `positions` (`margins` only if asked); `orders` READ modes `list`, `history`, `trades`, `all_trades` only; `gtt` mode `list` only if the user's connector permission allows it.
Forbidden always (also in tests): `orders` place/modify/cancel/approval_status/permissions; `gtt` place/modify/delete; `alerts` (all); `market` option_chain (F&O); `session` logout; `mutual_funds`; `open_kite_view`. `orders` exposes write modes on the same tool, so read-only is enforced by the allow-list above, the user's connector permissions and Zerodha's own order-approval page — not by the server.

Connector status (user screenshot, 07 Dec 2026): `orders`, `gtt`, `alerts` **Blocked**; `market`, `portfolio`, `session`, `mutual_funds` **Needs approval**. Consequences: order book, trade book and broker-side protective orders are UNAVAILABLE; unattended scheduled runs depend on whether "Needs approval" tools can run without a person present (unverified until the next scheduled run). Never claim absolute read-only isolation: `orders` combines read and write modes and is safe only while blocked or while Zerodha's own approval flow applies.

Verified 2026-12-07 (live session, 12:21 IST):
- `quote` NSE:RELIANCE and BSE:RELIANCE: `timestamp`, `last_price`, `last_trade_time`, `average_price` (day VWAP), `volume`, `buy_quantity`, `sell_quantity`, `ohlc` (close = previous close), `lower/upper_circuit_limit`, 5-level `depth`. Up to 500 instruments per call.
- Index quotes (NSE:NIFTY 50, NIFTY 500, NIFTY BANK, NIFTY IT, INDIA VIX): `last_price`, `ohlc`, `net_change`, `timestamp`; volume/depth = 0.
- `ohlc`: last_price + ohlc only, **no timestamp** (meta says so). Use `quote` for freshness.
- `search` get_by_id: `instrument_type` EQ, `series`, `isin`, `tick_size`, `lot_size` 1, circuit limits, `instrument_token`.
- `historical`: `day` and `60minute` candles verified (OHLCV, timestamps IST). Needs `instrument_token`. No weekly/monthly interval → resample from daily (CALCULATED). 60-minute bars observed 09:15…14:15 only (last partial hour not returned on 2026-12-04) → 4-hour view is LOW reliability and optional, never a gate.
- Unknown symbol → error with `missing_instruments`.
- Session: Kite token expires 06:00 IST daily; user logs in each morning via Zerodha. Never automate.
Rate limits (Kite Connect docs): quote ~1 req/s; historical ~3 req/s. On 429: back off 2/4/8 s, then UNAVAILABLE.

## NOT provided by Kite → EXTERNAL or CALCULATED
| Data | Source (official first) | Type |
|---|---|---|
| Index constituents | `stock-screening-intelligence/references/nifty500.csv` (niftyindices.com, 2026-12-07) | EXTERNAL |
| Holidays, special sessions, ASM/GSM lists, circulars | nseindia.com, bseindia.com | EXTERNAL |
| Market breadth (advance/decline) | CALCULATED from NIFTY 500 `ohlc` (last_price vs ohlc.close) | CALCULATED |
| FII/DII flows | NSE "FII/DII trading activity" page; else UNAVAILABLE | EXTERNAL |
| Fundamentals | Company filings on NSE/BSE (results, annual reports), company IR site; secondary: screener.in / Tijori / Trendlyne public pages (state source) | EXTERNAL |
| Results dates, dividends, splits, buybacks | NSE/BSE corporate announcements & board meetings | EXTERNAL |
| News | NSE/BSE announcements, RBI, PIB, SEBI; then Reuters, Business Standard, Economic Times, Mint, Moneycontrol, CNBC-TV18 | EXTERNAL |
| Global cues | Exchange/agency pages, Reuters; GIFT Nifty only from a verifiable page | EXTERNAL |
| EMA, RSI, MACD, ADX, ATR, pivots, RS, weekly/monthly bars | `equity-technical-analysis/scripts/indicators.py` on Kite candles | CALCULATED |
| Charges, quantity, loss, R:R | `equity-risk-management/scripts/eq_calc.py` | CALCULATED |

## Provenance tag on every value
`source` · `retrieved_at` (IST) · `market_timestamp` · `age` · `type` = DIRECT | CALCULATED | EXTERNAL | CONFIG.

## Getting candles into the scripts
Kite results arrive as tool output. Copy the candle rows **verbatim** into a JSON file (`[[date,o,h,l,c,v],...]`), never retyped from memory, then run the script. The script rejects inconsistent OHLC and non-ascending dates, and reports the last close vs the quote price; a mismatch > 0.5% → treat the transcription as failed and mark technicals UNAVAILABLE.
