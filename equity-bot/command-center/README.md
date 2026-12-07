# Command Center page

`index.html` is the page of the private Claude Data-type artifact "Indian Equity Swing Trading Command Center" (sections A–H). It holds no data: scheduled runs upload JSON data files and point the artifact's datasets at them (columns: `plugin/skills/indian-equity-market-intelligence/references/dashboard-snapshot.md`). Runs never change this page.

- Display calcs (`opps_view`, `news_view`, `events_view`, `orders_view`) accept both the documented columns and the older run field names (label/close/reason/trigger, publisher/published/impact, detail/status, classification).
- Banner and headline are data-driven from the `market` dataset (last run time, data label).
- `noplan_count` counts in-scope holdings with no AI stop and no confirmed broker stop (NONE or UNKNOWN).

To reuse: create a Data-type artifact, put this file at `files/index.html`, and create datasets `market, indices, sectors, events, opps, orders, holdings, risk, news, trades, dq` as file sources.
