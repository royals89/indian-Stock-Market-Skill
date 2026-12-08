---
name: financial-news-intelligence
description: Verified market-moving news and events for Indian cash equities — NSE/BSE corporate announcements, earnings results and board-meeting dates, dividends, buybacks, splits/bonus, M&A, management changes, RBI and government policy, sector news, global markets and economic calendar. Every item has headline, company, publisher, timestamp, URL, confirmed/unverified status, impact and affected stocks/sectors. Use when the equity bot checks event risk, or the user asks "news on X", "any results this week", "RBI impact", "global cues today". De-duplicates and drops outdated items.
---

# Financial news intelligence

## Purpose
Supply verified news context and event risk (especially results dates and corporate actions inside the holding horizon).

## Required inputs
Run mode; list of shortlisted/tracked symbols with company names; date window (default: last 7 days for news, next 30 days for events).

## Data sources (priority)
1. Official: NSE and BSE corporate announcements, board meetings, corporate actions; RBI press releases; PIB/Ministry of Finance; SEBI; MOSPI data releases.
2. Company filings/press releases.
3. Established media: Reuters, Business Standard, The Economic Times, Mint, Moneycontrol, CNBC-TV18, Bloomberg (headline-level).
Social media, Telegram/WhatsApp tips, and unnamed blogs are never sources (may be mentioned only as UNVERIFIED rumours if material and reported by a listed outlet).

## Methodology
1. Web search/fetch per symbol: "<company> board meeting results date", "<company> announcement", plus NSE/BSE announcement pages.
2. Macro: RBI policy dates, CPI/IIP/GDP releases, US Fed, crude, USD/INR.
3. For each item: classify (EARNINGS, GUIDANCE, CONTRACT, CORP_ACTION, M&A, MGMT, REGULATORY, LITIGATION, POLICY, SECTOR, GLOBAL, MACRO), impact (POSITIVE/NEGATIVE/NEUTRAL/MIXED + one-line reason), affected stocks/sectors, and "possibly priced in?" (YES if the stock moved > 1×ATR in the news direction since publication, NO if not, UNKNOWN without candles — an observation, not a forecast).
4. Status: CONFIRMED (official source or ≥2 established outlets) / UNVERIFIED.
5. De-duplicate by event (same event from several outlets → one item with the best source; others listed as corroboration). Drop items older than the window unless they define an ongoing risk.
6. Corporate actions with ex-dates are written as candidate ledger records (verification UNVERIFIED unless the NSE/BSE filing or company disclosure was read) and passed to `corporate-action-and-price-adjustment`, which verifies terms and owns all factors. News-only explanations of large moves are leads, never VERIFIED. NSE pages may return 403 from cloud runs: use web search results that link to the exchange filing and say so.
7. Event-risk flags for each symbol (including every current holding): results within `results_blackout_sessions`, ex-date (dividend/split/bonus) within validity, pending M&A/open offer, regulatory action.

## Output format
```
NEWS & EVENTS — window <dates>, searched <time IST>
| Headline | Company | Publisher | Published (IST) | URL | Status | Impact (+/−/neutral) | Priced in? | Affected |
Event-risk per symbol: <symbol>: results <date/source> | ex-date | other → BLACKOUT / CLEAR / UNKNOWN
Market events today/this week: ...
```

## Validation rules
No item without publisher, timestamp and URL. Never paraphrase a rumour as fact. Results date unknown → `UNKNOWN` (validation treats as risk, not as clear).

## Error handling
Search fails → retry once with another query; still nothing → "No confirmed news found (searched <sources> at <time>)". Never fill gaps with assumptions.

## Example usage
"Any results this week for my watchlist?" → table of board-meeting dates with NSE/BSE links.

## Dependencies
Called by the master (steps 1/8); used by `equity-risk-management` (event risk) and `equity-signal-validation` (checks 9 & 14).

## Validation tests
Manual checklist per run: every item has publisher, IST timestamp, URL, status; rumours labelled UNVERIFIED; holdings checked for results/ex-dates in the next 5 sessions.
