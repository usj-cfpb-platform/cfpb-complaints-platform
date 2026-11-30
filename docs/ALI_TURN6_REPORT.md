# Turn 6 report - Streamlit dashboard

Author: Ali Srour. Branch: `feat/turn6-dashboard` (PR #30). Builds on Turn 4 (MongoDB serving
layer) and Turn 5 (analysis, hand-off in `docs/MAROUN_TURN5_REPORT.md` section 7).
Option: **15 - Access to deposited and transferred funds**.

## 1. What this turn delivers

| Brief section 8 requirement | Where |
|---|---|
| Overview: option, period, latest update, headline measures | Overview tab: subtitle, "Showing" line, five cards, freshness line |
| Trends | Trend tab: monthly complaints per segment, partial months marked, log scale, busiest month |
| Issue composition: leading issues, sub-issues, counts and shares | Issues tab: top 10 per segment, "Inside one issue" sub-issue table, full CSV |
| Geographic or company comparison with denominators | Geography tab (share within segment, missing state counted); companies table labelled "not a quality ranking" |
| Company responses and % timely of valid records | Responses tab: timely per segment and per year (Yes / (Yes + No)), response mix |
| Date filter + three or more categorical filters | Sidebar: date range, segment, product, issue, state, channel, company |
| Two sides easy to distinguish | Fixed colours on every chart: deposit accounts gold, transfers steel blue |
| Titles, units, accessible colours | Serif titles, axis titles with units, ivory on navy (about 14:1 contrast) |
| Freshness or quality indicator | Overview freshness line; Pipeline health tab (funnel, checks, gate, freshness) |
| Visible limitations note | Disclaimer under every page; per-chart notes on what is and is not measured |
| Empty selections, missing values, database unavailable | `validate_filters`; "Missing" kept visible; `DataUnavailable` -> message |
| Aggregates, not individual complaints | Every view is a `$group` pipeline; no complaint-level table exists |

## 2. How to run

```
docker compose up -d dashboard            # open http://localhost:8501
python -m pytest -q tests/unit/test_dashboard_*.py   # with requirements-dev.txt installed
```

All dashboard tests run in CI: unit and whole-app tests in `lint-and-test`, the real-MongoDB test
in `mongodb-e2e`. Locally the MongoDB test is skipped unless `MONGO_URI` reaches a server.

## 3. Design

**Three files, one direction.** `dashboard/data.py` (connection, filter validation, queries,
formatting, no Streamlit import) -> `dashboard/views.py` (one function per tab, receives a query
function, so it is testable with canned rows) -> `dashboard/app.py` (sidebar, caching, tabs).
`dashboard/theme.py` and `.streamlit/config.toml` hold every colour.

**Same queries as the analysis.** Figures come from `database.queries.CATALOGUE` with the same
filter dictionary Maroun used, so a dashboard number and an analysis number for the same filters
are produced by the same pipeline. Two dashboard-only pipelines (`sub_issue_mix`,
`timely_by_year`) reuse `build_match` and the same conventions.

**Rules applied on screen.**
* Small groups: fewer than 10 complaints are shown as "<10" and drawn blank; 0 is shown as 0.
* Timely % is pooled from counts (Yes / (Yes + No)); missing answers are excluded and counted.
* Shares are always within a segment; the two segments are never ranked on fund access, because
  only transfers have fund-access issue labels (Turn 5 finding).
* Partial months (period edges, the current month) are ringed so a drop is not read as a decline.
* Routing lag is described as CFPB routing time, not company resolution time; negative and
  missing lags are counted and excluded, not set to zero (Turn 3 rule).

**Failure handling.** Filters are validated before any query (empty segment, reversed or
out-of-range dates, values not in the data). A connection or query failure becomes
`DataUnavailable` and a message; the connection is retried on the next reload.

**Caching.** Query results are cached for 10 minutes per filter combination, the latest pipeline
run for 1 minute. MongoDB itself is only read.

**No downloads in the browser.** The map is a tile grid drawn by Vega-Lite, so no map shapes are
fetched from the internet (the team works partly on mobile hotspots).

## 4. Results on the real data

Load `load_20261129T213603Z_332fb0` (Spark run `spark_20261129T212642Z_996f21`), checked on
30 Nov 2026 from the dashboard:

* 19,428,169 raw rows - 18,665,722 outside option 15 - 55,803 duplicate versions = **706,644**
  curated rows = 706,644 MongoDB documents (gap 0, four loader checks PASS). Quality gate WARN:
  `completeness.required_missing_rate`, `validity.negative_routing_lag_rate`,
  `freshness.days_since_latest_ingestion` (no API sync since 24 Nov).
* 501,692 deposit-account and 204,952 transfer complaints; timely response 98.6 % overall.
* **January 2025 is the busiest month in both segments:** 49,743 transfer complaints (86.7x a
  typical month) and 18,367 deposit complaints (9.7x). Filtering on January 2025 shows the
  deposit issue "Problem caused by your funds being low" at about 41 % of that month (about 6 % in
  March 2025). The dashboard shows *what* rose; it does not explain *why*.
* Routing lag: median 0 days in both segments; 90 % of complaints are referred within 4 days
  (deposits) and 1 day (transfers).

## 5. Demo questions (Turn 5 Q2 and Q3)

* **Q2 - Which issues dominate, how large are fund-access problems?** Issues tab, period from
  2024-01-01: the two lists side by side; the coral bars and the "Fund-access share" card give
  the transfers share; the note explains why deposits show "No label".
* **Q3 - Is the timely rate different, and has it changed?** Responses tab: the two cards for
  the level, "Timely response by year" for the change (the 2016-2017 reversal is visible).

## 6. Tests

| File | What it checks |
|---|---|
| `tests/unit/test_dashboard_data.py` | Filter validation (reversed dates, clipping, empty segment, unknown values), query wiring, failures -> `DataUnavailable`, formatting and small-cell masking |
| `tests/unit/test_dashboard_views.py` | Pooled timely %, partial months, peak month, issue summary, state tiles (52, no overlap), lag rows, reconciliation funnel |
| `tests/unit/test_dashboard_app.py` | Whole page with AppTest: seven tabs, disclaimer, empty selection refused, reset, database down, query failure |
| `tests/integration/test_dashboard_mongo.py` | Every dashboard query on a real MongoDB 7, filters, sub-issue shares, page totals (CI `mongodb` job) |

## 7. Problems met and fixed during the turn

| Problem | Fix |
|---|---|
| "Reset filters" cleared the query but not the widgets | Reset moved to a button callback (runs before the rerun) |
| Streamlit warning: widget given a default and a session-state value | Defaults kept in session state only |
| Code changes not picked up in Docker on Windows | `fileWatcherType = "poll"` in `.streamlit/config.toml` |
| One-month periods drew an empty trend chart | Months drawn as dots when the period has 12 months or fewer |
| "Other issue labels: 1 complaints" showed an exact small count | Masked as "<10" |
| States with no complaints vanished from the map | Grey base layer under the coloured tiles |

## 8. Limitations and next step

* Counts are complaints published by the CFPB, not customers or harm; the disclaimer says so.
* Sub-issues are shown but not compared between segments (different CFPB label lists).
* The January 2025 spike is shown, not explained; a sub-issue and company drill-down on that month
  would be the next analysis step.
* Improvement I would prioritise: a scheduled refresh (API sync -> Spark -> load) so the freshness
  warning disappears and the "Latest data" card stays within a few days.

## 9. Review fixes (Mhamad's review of PR #30, 30 Nov)

| Review item | Change |
|---|---|
| Field coverage (brief 7) | Pipeline health: % missing per source field from `completeness_by_field` of the Spark quality report (read from MinIO); `not_applicable_fields` shown as "not applicable", not as missing |
| Yearly counts and changes (brief 7) | Trend: complaints per year and segment with % change; empty for a segment's first year, partial years (current year, mid-year period edges, first year starting after January) and years under 10 complaints |
| Fund access deposits vs transfers (Q2) | Issues: count and share within segment per segment's own definition, read from `config/settings.yaml` → `analysis.fund_access` (shared with the analysis); note on the different CFPB issue lists |
| Definitions under every chart | Each view states what is counted and the denominator |
| Visible limitations | 2017 product rename, partial periods, groups under 10, routing lag is not resolution time, companies are not ranked |
| Sub-product filter | Sidebar; `sub_product` added to `database.queries.build_match` |
| Questions this dashboard answers | Overview box with Q2 and Q3 and the tab that answers each |
| Narrow screens | Metric cards wrap two per row under 1000 px instead of truncating (checked at 900 px) |
| Colour-blind check | Gold vs steel blue stays distinct for protanopia and deuteranopia (ΔE about 76); coral highlight next to gold is weaker (ΔE about 20), so highlighted bars also get an outline |
| Tests | Field coverage with not-applicable fields, quality report source, yearly change with partial years, fund-access definition and query, sub-product filter, empty selections |
| Operating guide | `docs/operating_guide.md`, linked from the README |
