# Turn 5 report - Analysis (option 15: access to deposited and transferred funds)

Author: Maroun Machaalany. Status: **done.** Every figure comes from the real-data run of 26 Nov 2026 (section 6).

## 1. Question

From `config/settings.yaml`: how do reported delays and problems accessing funds differ between
**deposit accounts** (`deposit_accounts`) and **transfers / payments** (`transfers_payments`)?

## 2. Source of the requirements

Brief V2 sections 7 and 9 as summarised in Mhamad's hand-off (`TURN5_HANDOFF_FOR_MAROUN.md`):
five analytical questions (two pre-declared for the demo), a reproducible script writing to
`docs/analysis/`, metric definitions, a findings write-up with limitations, tests, and a hand-off
to Ali. The brief file itself is not in the repository.

## 3. The five questions and their measures

| # | Question | Demo | Source (only `database.queries`) |
|---|---|---|---|
| Q1 | How did monthly complaint volumes change for deposit accounts vs transfers (labels changed in April 2017)? | | `monthly_trend` |
| Q2 | Which issues dominate each segment, and how large is the share of fund-access problems in each? | yes | `issue_mix` + fund-access theme (`analysis.fund_access`) |
| Q3 | Is the timely-response rate different between the segments, and has it changed over time? | yes | `timely_rate`, overall and per year |
| Q4 | How do company responses differ (e.g. share closed with monetary relief)? | | `company_response_mix` |
| Q5 | Do routing interval, channel or state mix differ? | | `routing_lag_summary`, `channel_mix`, `state_distribution` |

The fund-access labels are NOT hard-coded in the code: they are declared per segment in
`config/settings.yaml` (`analysis.fund_access`) after listing the real values with
`--list-sub-issues`, recorded in the output, and read by the dashboard too.

### Metric definitions

* Total = distinct curated Complaint IDs (one document per ID).
* Share = complaints in the category / complaints in the same segment (never across segments).
* Timely % = Yes / (Yes + No); missing or invalid reported separately; Wilson 95 % CI; yearly or
  monthly values are re-summed from counts, never averaged.
* Gap = segment A minus segment B in percentage points, with 95 % CI and z-test p-value.
* Interval = CFPB receipt to referral (routing), with missing/invalid/negative reported; not the
  company's resolution time.
* Cells under 10 complaints are marked unreliable. The newest month (Nov 2026) is partial.

## 4. How to read the results (limits to state in the defence)

* A complaint is not an incident: more complaints in one segment does not mean worse service
  (customer base and complaint habits differ). Shares inside a segment are therefore the main view.
* With hundreds of thousands of rows almost any gap is "significant". The effect size (gap in
  percentage points and its CI) is what matters, not the p-value alone.
* Timely % is the company's flag as published by CFPB, not an independent measurement.
* Routing lag is CFPB receipt to referral, not the time to resolve the customer's problem.
* Association only: no causal claim from this data.
* Product labels were renamed by CFPB in April 2017; the two segments group old and new labels
  (`config/settings.yaml`), so year-level comparisons around 2017 deserve caution.

## 5. How to reproduce

```
docker compose up -d
docker compose run --rm spark python -m analytics.run_analysis --name turn5_full_history
docker compose run --rm spark python -m analytics.run_analysis --date-from 2024-01-01
# list the real labels before changing the theme:
docker compose run --rm spark python -m analytics.run_analysis --list-sub-issues --issue "Managing an account"
```

Outputs `docs/analysis/turn5_analysis_results.{json,md}` (also printed). Pure-logic tests need no
database: `python -m pytest tests/unit/test_analytics.py`.

## 6. Results on real data (30 Nov 2026, demo data)

Numbers come from the demo load `load_20261130T172240Z_3003aa` (raw 19,615,241 rows: the full CSV
plus 16 scheduled API runs; 709,009 curated complaints, balanced; latest complaint 2026-11-30). The
first run of 26 Nov used an earlier load (706,017); the outputs were re-run on the demo laptop after
each data refresh (PR #31, 24 Nov load 706,645; 30 Nov refresh 709,009), so this report,
`docs/analysis.md` and the dashboard quote the same numbers.
Full tables, interpretation and the limitation next to each result are in `docs/analysis.md`;
raw outputs in `docs/analysis/turn5_full_history.{md,json}` (all dates) and
`docs/analysis/turn5_analysis_results.{md,json}` (from 2024-01-01).

| Measure | Result |
|---|---|
| Volume, all years | deposits 503,207; transfers 205,802 (sum 709,009 = MongoDB total) |
| Timely %, since 2024 | 99.33 % vs 98.41 %, gap 0.92 pp (95 % CI 0.84-0.99) |
| Timely %, all years | 98.78 % vs 98.28 %, gap 0.51 pp (0.44-0.57); gap reverses in 2016-2017 |
| Fund access, since 2024 | deposits 36.06 % (narrow definition 15.5 %) vs transfers 10.95 % |
| Monetary relief, since 2024 | 12.4 % vs 4.67 % |
| Routing lag since 2024 | mean 1.11 vs 1.16 days, median 0, P90 1 for both |
| Transfers volume 2024 to 2025 | 16,751 to 84,619 (about 5x) vs deposits 52,821 to 84,195 (about 1.6x); cause not determined |

Findings on the data itself: the two segments share no issue label, so issue shares cannot be
compared directly; fund access is therefore measured on one declared theme with each product's own
labels (deposits from sub-issues, transfers from issues), with a sensitivity table in
`docs/analysis.md` Q2. No defect was found, so no new
defect-log entry.

## 7. Hand-off to Ali (dashboard, Turn 6)

Views (all from `database.queries`, same filter dict): (1) monthly trend by segment (`monthly_trend`);
(2) issue mix within segment (`issue_mix`); (3) timely % by segment and year (`timely_rate`);
(4) company response mix (`company_response_mix`); (5) routing lag, channel and state mix.
Filters: date range plus segment, product, issue, state, channel, company. Demo questions: Q2 and Q3.
For the issue view show one list per segment side by side, not a gap chart: the two segments share no issue label (see `docs/analysis.md` Q2). Always show counts and shares within segment, grey out `below_min_cell`, show freshness from the
newest `pipeline_runs` document.

## 8. Files

`analytics/measures.py`, `analytics/run_analysis.py`, `tests/unit/test_analytics.py`, this report.
`docs/analysis.md` (findings) and `docs/analysis/` (raw outputs).
