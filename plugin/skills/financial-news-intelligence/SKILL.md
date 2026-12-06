---
name: financial-news-intelligence
description: Monitors verified market-moving information for Indian F&O — RBI, NSE/BSE announcements and circulars, government/economic data, company filings and earnings, global and US markets, crude oil, USD/INR and macro factors. Use when the F&O bot checks event risk, or the user asks "any market news today", "RBI policy impact", "global cues", "is there an event today". Every item needs headline, publisher, time, URL, impact, affected instruments and confirmed/unverified status.
---

# Financial News Intelligence

## Sources (priority order; use only through normal web search/fetch within each site's terms; no paywall bypass, no bulk scraping)
1. Official: rbi.org.in (press releases, policy), nseindia.com / nsearchives.nseindia.com (circulars, F&O ban list, holidays), bseindia.com (announcements), pib.gov.in (government releases), mospi.gov.in (CPI, IIP, GDP), sebi.gov.in.
2. Company exchange filings (NSE/BSE corporate announcements) for stocks on the watchlist.
3. Reputable financial press: Reuters, Business Standard, Economic Times Markets, Mint, Moneycontrol, CNBC-TV18, Bloomberg (headline-level if paywalled).
4. Global: US market close and futures, US economic calendar (bls.gov, federalreserve.gov), Brent crude, USD/INR (RBI reference rate from rbi.org.in).

## Procedure
1. Search for items from the last 18 hours (pre-market) or since the previous run (intraday).
2. Keep an item only if publisher + publication time + URL are present. Drop items older than 24 h unless still market-moving (state why).
3. De-duplicate by event (same event from several publishers → one item, list publishers).
4. Status: CONFIRMED = official source or ≥ 2 independent reputable publishers; else UNVERIFIED. UNVERIFIED items can raise risk flags but never support a trade.
5. Impact: direction (positive/negative/mixed/unclear) + magnitude (high/medium/low) + affected instruments (index, sector, stock).
6. Event-risk flag for today: scheduled RBI policy, CPI/GDP release, US CPI/FOMC within the session, Union Budget, election results, major index-heavyweight results → `EVENT_RISK=HIGH` with time.

## Output
Table: headline · publisher · published (IST) · URL · impact · affected instruments · CONFIRMED/UNVERIFIED.
Plus `event_risk: HIGH|MEDIUM|LOW` with the events and times, and `news_bias` per underlying (only from CONFIRMED items).
If search fails → `news: UNAVAILABLE` (validation check 8 then fails).
