# Banking Complaints Data Platform - Technical report

**Course:** 020IABDM2 Big Data Frameworks, USJ / ESIB. **Option 15:** Access to deposited and
transferred funds.
**Team:** Mhamad Naser Dine (database lead, team lead), Maroun Mashaalany (data acquisition lead,
analytics), Ali Srour (data engineering lead, visualisation and delivery).
**Repository:** https://github.com/usj-cfpb-platform/cfpb-complaints-platform (public).
**Data state for every number below:** MongoDB load `load_20261130T172240Z_3003aa`, 709,009 curated
complaints, latest complaint received 2026-11-30.

---

## 1. Executive summary

We built a reproducible data platform that collects the public CFPB Consumer Complaint Database,
keeps every published version unchanged in a raw zone, cleans and deduplicates it with Spark,
serves it from MongoDB and answers questions in a Streamlit dashboard. Everything runs locally with
Docker Compose; an incremental collector runs every 12 hours on GitHub Actions.

The pipeline processed **19,615,241 raw rows** (the full historical CSV plus 16 scheduled API runs),
kept the **709,009** complaints in option 15, removed **233,974** duplicate versions, and loaded
MongoDB with a reconciliation that balances at every stage. Running the same load again changed
nothing (0 inserted, 0 updated, 709,009 unchanged). More than 320 automated tests run in CI on
every change.

What we found, for complaints received since 1 January 2024:

* **Access to funds.** Measured on one declared theme with each product's own labels, between
  **15.5 % and 36.1 %** of deposit-account complaints concern access to funds, depending on how
  broadly the theme is defined, against **11.0 %** of transfer and payment complaints, a lower
  bound. The direction holds under both definitions.
* **Timeliness.** Companies report a timely response for 99.33 % of deposit complaints and 98.41 %
  of transfer complaints: a clear but small gap (0.92 points) that changed sign in 2016-2017.
* **Outcomes.** Deposit complaints end with monetary relief 2.7 times as often (12.4 % vs 4.67 %).
* **Volume.** Transfer complaints rose about five-fold from 2024 to 2025; we report this with a
  caveat because its cause cannot be determined from the data.

The most useful engineering finding was a defect our own loader exposed: 14,201 "updated" complaints
in one day were, in 14,018 cases, the same date written in two formats (DEF-08). After the fix, the
real changes dropped from 14,706 to 732 and "updated" now means a real change.

## 2. Problem and scope

**Intended user.** A policy analyst or operations manager at a consumer-finance regulator or
consumer organisation who needs to see, without reading code, where people report problems getting
their money, and how companies respond.

**Option and question.** Option 15 of the brief: *How do reported delays and problems accessing
funds differ between deposit accounts and transfers?*

**Why this option matters.** For the user, a person who cannot reach money that is theirs, a frozen
account, a deposit on hold or a transfer that never arrives, suffers direct and immediate harm.
Comparing traditional deposit accounts with transfers and digital payments shows whether newer
payment services generate this kind of harm differently from bank accounts.

**Scope (in `config/settings.yaml`, never hard-coded).** Five CFPB product labels, old and new,
grouped into two segments (decision D-012):

| Segment | Product labels | Curated complaints |
|---|---|---:|
| `deposit_accounts` | Checking or savings account; Bank account or service (before April 2017) | 503,207 |
| `transfers_payments` | Money transfer, virtual currency, or money service; Money transfers; Virtual currency (before April 2017) | 205,802 |

"Other financial service" (1,056 complaints, 2014-2017) was excluded because it mixes money orders
and check cashing with products outside the option.

**Reporting period.** All complaints received from 1 March 2012 (the first deposit complaint) to
30 November 2026. The demo questions use the period from 1 January 2024, which reflects the current
CFPB labels and recent behaviour. 2026 is a partial year.

**Filters.** Date range, segment, product, sub-product, issue, state, submission channel and company.

**Analytical questions** (two pre-declared for the demonstration):

| # | Question | Demo |
|---|---|---|
| Q1 | How did complaint volumes change for each segment? | |
| Q2 | Which issues dominate, and how large are fund-access problems in each segment? | yes |
| Q3 | Is the timely-response rate different between segments, and has it changed? | yes |
| Q4 | How do company responses differ, especially monetary relief? | |
| Q5 | Do the routing interval, channel or state mix differ? | |

## 3. Data source and limitations

**Source.** The CFPB Consumer Complaint Database, published under CC0. We use two access paths: the
full CSV archive (`complaints.csv.zip`, 370,848,637 bytes compressed, 5.9 GB extracted, 19,378,282
records on 23 November 2026) for the historical load, and the public search API for incremental
updates. The data dictionary (`docs/data_dictionary.md`) lists every field with its source name,
type and use.

**Fields used.** Complaint ID, date received, date sent to company, product, sub-product, issue,
sub-issue, company, state, ZIP code, tags, submission channel, company response, company public
response and timely response. The 2026 file has 15 columns; consumer consent and consumer disputed
are no longer published, and narratives are out of scope.

**Publication rules that limit interpretation.**

* A complaint appears only after the company responds or after 15 days, so the most recent weeks
  are always incomplete. We label partial months and years in every table and chart.
* Records can change after publication (for example, a company response moves from "In progress"
  to "Closed with explanation"). Our raw zone keeps every version; Spark keeps the newest.
* The database is not a statistical sample. Counts reflect who chooses to complain to the CFPB,
  not how often problems happen, and they depend on each company's customer base.
* ZIP codes are partly suppressed; we do not analyse below state level.
* "Timely response" is the company's own flag as published, not an independent measure of delay.

**Coverage by product label** (from the 19 November file, `docs/data_dictionary.md`):

| Product label (as published) | Segment | Complaints | First received | Last received |
|---|---|---:|---|---|
| Bank account or service | deposit_accounts | 86,198 | 2012-03-01 | 2017-04-22 |
| Checking or savings account | deposit_accounts | 415,023 | 2017-04-21 | ongoing |
| Money transfers | transfers_payments | 5,354 | 2013-04-04 | 2017-04-21 |
| Virtual currency | transfers_payments | 18 | 2014-08-15 | 2017-04-03 |
| Money transfer, virtual currency, or money service | transfers_payments | 199,386 | 2017-04-24 | ongoing |

The old and new labels meet in April 2017 without a gap, which is why one segment can combine them.
Virtual currency is tiny before 2017 (18 complaints) and is later part of the combined transfer
label, so it does not distort the segment.

**Category changes.** The CFPB renamed its products and issue lists in April 2017. We map old and
new product labels to the same segment, but the issue lists differ: for example "Deposits and
withdrawals" was an issue before 2017 and is a sub-issue after. The two segments also use different
issue lists from each other, which shapes how we answer Q2 (section 6).

**Responsible use.** We publish only aggregates in the dashboard (no complaint-level table), hide
groups under 10 complaints, never rank companies by complaint counts, and place a limitation next to
each result. The repository contains no secrets (credentials come from a local `.env`) and no full
dataset; the committed artefacts are small samples of published fields.

## 4. Architecture and implementation

The architecture and all design decisions (D-001 to D-023, each with its reason and evidence) are in
`docs/architecture.md`. The data flows as follows:

```
CFPB CSV ZIP  --historical loader-->  MinIO raw/cfpb/full_load/ (ZIP + extracted CSV + manifest)
CFPB API      --collector (GitHub Actions, 12 h)--> artifacts --sync--> MinIO raw/cfpb/api/
                                                     |
                     Spark (local mode, S3A): schema, filter, dedup, quality gate
                                                     |
               MinIO curated/ (Parquet) + quality/ report + quarantine
                                                     |
                  database.load (pymongo bulk upserts) --> MongoDB --> Streamlit dashboard
```

All services run with Docker Compose: MinIO (image pinned by digest, D-003), MongoDB 7.0, a Spark
3.5.3 image with the S3A connector, the Python collectors and the dashboard.

### 4.1 Collection and scheduling

**Historical load** (`ingestion/historical.py`). A resumable, streaming download of the archive,
with size and ZIP checks, then an upload of both the original archive and the extracted CSV to
MinIO. A manifest records the source URL, timestamps, sizes, SHA-256 checksums of both files, the
header and the record count; a batch counts as complete only when its manifest exists. A rerun of an
unchanged source is skipped (D-011), and stored objects are never overwritten. The load was run
independently on two laptops (19 and 23 November), which shows another member can reproduce it
from an empty environment.

**Incremental collector** (`ingestion/incremental.py`). Each run requests a bounded window
`[high-water mark - 45 days, today]` filtered server-side to the option's products (D-005),
paginates with `search_after` keys rather than offsets (D-004, `_meta.break_points`), uses page size
100 (D-008), timeouts and bounded retries, and saves every page as raw JSON before any
transformation. `run_metadata.json` records the window, pages, retries, HTTP status, record count,
raw object paths and outcome. A run whose unique records do not match the API total is marked
`partial` (D-009). An empty response and a failed request are recorded differently. The high-water
mark advances only after a successful run.

**Scheduling** (D-002, D-010). No team member has an always-on machine, so the collector runs every
12 hours on GitHub Actions, with a manual trigger. The runner is stateless and cannot reach MinIO;
its runs are stored as workflow artifacts and `ingestion.sync_artifacts` copies them into the raw
zone. By 30 November the schedule had produced 17 successful runs. The wide lookback means a missed
run loses no data: the next run covers the same dates.

**Overlap and reconciliation of older records.** Overlapping windows are intended, because
complaints are published late; duplicates are removed downstream by Complaint ID. Complaints
received long before the window and revised later are reconciled by a periodic full CSV reload,
which Spark combines with the API batches by keeping the newest version.

### 4.2 Raw storage

The raw zone follows the brief's layout:
`raw/cfpb/full_load/ingest_date=.../run_id=full_.../` and
`raw/cfpb/api/ingest_date=.../run_id=api_.../response_<page>.json`. Objects are write-once; a
completed batch is identified by its manifest or run metadata (`ingestion/discovery.py`), so readers
never see a half-written batch. The real artefacts of the latest runs are copied into
`docs/evidence/artefacts/` by `scripts/export_artefacts.py`.

### 4.3 Spark processing

`processing/job.py` runs Spark 3.5.3 in local mode on one laptop, reading MinIO through S3A.

1. **Explicit schema.** CSV columns are read by name with an all-string schema built from the
   manifest header (D-014); API JSON is mapped to the same columns. Typing happens in a second step,
   so invalid values are reported instead of silently becoming null.
2. **Lineage.** Every row carries its source (`full_load` or `api`), run id and ingestion time.
3. **Identity and dates.** Rows without a valid Complaint ID or receipt date go to quarantine with a
   reason.
4. **Scope filter.** Only the five product labels of option 15 are kept.
5. **Deduplication** (D-013). One row per Complaint ID: newest ingestion first, then API over CSV,
   then the highest record hash. A `record_hash` of the source fields tells whether a superseded
   version really differed; dates are hashed as parsed values (DEF-08).
6. **Derived fields.** Segment, year-month, routing lag (date sent minus date received) with a
   status (ok, missing, invalid, negative), validated state and quality flags. Records with a
   negative lag or invalid state are kept and flagged, not deleted (D-017).
7. **Quality gate.** The checks of section 5.1 run on every run; a FAIL stops the run before
   anything is written.
8. **Outputs.** Curated Snappy Parquet partitioned by option, year and month; six aggregates; the
   quality report and the quarantine.

Two design choices keep it on a 16 GB laptop: the 19.6 million raw rows are never cached (one
aggregate pass for raw counts, then only in-scope rows are cached, D-015), and Parquet replaces CSV
downstream. Measured on the curated data, Parquet is 5.2 times smaller than CSV (54.3 MB vs 281.8 MB)
and 2.7 to 5.2 times faster to query (`docs/evidence/csv_vs_parquet_benchmark.md`).

### 4.4 MongoDB serving layer

`database/` holds the schema, the loader, the query catalogue and the index benchmark
(`docs/mongodb.md`).

* **Model** (D-020). One flat, fully embedded document per complaint, because the dashboard filters
  and groups by segment, date and a few categories and never joins. Dates are BSON `Date`. A
  `$jsonSchema` validator rejects malformed documents.
* **Uniqueness.** A unique index on `complaint_id`; the loader also refuses duplicate ids in its input.
* **Loading** (D-019, D-022). Bulk upserts from Spark, classifying each record as inserted, updated
  or unchanged by its `record_hash`. The loader refuses a failed quality gate, removes ids no longer
  curated only after a complete, matching read, and writes a reconciliation report and a
  `pipeline_runs` document.
* **Aggregates** (D-023). Six aggregate collections are rebuilt in a temporary collection and swapped
  in with a rename, so the dashboard never reads a half-written aggregate.
* **Indexes** (D-021). Six compound indexes `segment + category + date_received` in
  Equality-Sort-Range order, mirroring the dashboard filters.
* **Queries.** Eight tested aggregation pipelines (`database/queries.py`): monthly trend, issue mix,
  state distribution, channel mix, company response mix, timely rate, routing-lag summary and top
  companies. The analysis and the dashboard both call them.

### 4.5 Analysis and dashboard

`analytics/run_analysis.py` produces the five answers from MongoDB only, through the query
catalogue, and writes them to `docs/analysis/` (Markdown and JSON). Measures follow the brief's
definitions: totals are distinct Complaint IDs; shares are within each segment; the timely rate is
Yes / (Yes + No) with missing values reported separately; yearly rates are recomputed from counts,
never averaged; 95 % confidence intervals accompany the timely-rate gap.

The fund-access theme is declared once in `config/settings.yaml` (`analysis.fund_access`) and read
by both the analysis and the dashboard, so both count exactly the same complaints.

The Streamlit dashboard (`dashboard/`) has seven views: Overview, Trend (monthly and yearly with %
change), Issues (with the fund-access comparison and a sub-issue drill-down), Geography and channel,
Responses and companies, Routing lag, and Pipeline health (the raw-to-MongoDB funnel, loader checks,
quality gate, field coverage and freshness). It offers a date filter and seven categorical filters,
shows a definition and the denominator under every chart, marks partial periods, hides groups under
10, and handles empty selections and an unavailable database with a message instead of an error.
Every view is an aggregation; no complaint-level table exists.

## 5. Testing and operations

### 5.1 Quality thresholds

The thresholds were committed in `config/quality_rules.yaml` and tagged `dq-thresholds-v1` before
the first real run (D-016), so results could not move the bar. Each check has a warn and a fail level:

| Dimension | Checks (fail level) |
|---|---|
| Uniqueness | curated duplicate ids (0), missing ids (0) |
| Completeness | required fields missing (1 %); ZIP, state, company response (warning only); not-applicable fields (sub-product, sub-issue, tags, public response) reported separately, never judged |
| Validity | invalid receipt date (5 %), invalid Complaint ID (1 %), malformed rows (0.1 %), invalid state (5 %), invalid timely flag (1 %), invalid sent date (1 %), negative routing lag (1 %) |
| Consistency | every curated product label maps to a configured segment (0) |
| Freshness | days since the latest record (120) and the latest ingestion (30) |
| Reconciliation | unbalanced rows (0), raw count vs manifest (0) |

The latest run passed every check except two warnings: 7 in a million curated records miss a
required field, and 0.068 % have a negative routing lag (flagged, kept). A deliberate defect test
injects 100 duplicate curated ids and the gate fails, writing nothing.

### 5.2 Reconciliation

Every row of the raw input is accounted for at each stage (`docs/evidence/refresh_20261130.md`):

| Stage | Rows |
|---|---:|
| Raw rows (19,378,282 CSV + 236,959 from 16 API runs) | 19,615,241 |
| Rejected: missing or invalid Complaint ID | 0 |
| Filtered: product outside option 15 | 18,672,258 |
| Rejected: invalid receipt date | 0 |
| Removed: duplicate versions (newest kept) | 233,974 |
| Curated (Spark) = read by the loader = documents in MongoDB | **709,009** |

The gap is zero at every step, and the dashboard's Pipeline health view shows the same funnel.

### 5.3 Rerun and replay evidence

* **Historical load.** A second run of an unchanged source is skipped; nothing is downloaded twice.
* **Sync.** Re-syncing on 30 November uploaded 12 new runs and skipped the 4 already stored.
* **Replayed API windows.** Consecutive scheduled runs often return the same window (for example two
  runs of 14,806 records). Spark removed 233,974 such duplicate versions; only 4,672 had different
  content.
* **MongoDB.** The load inserted the 2,364 new complaints and updated 456 changed ones; running it
  again gave **0 inserted, 0 updated, 709,009 unchanged**, with the same dashboard measures.

### 5.4 Index measurements

Measured on 706,024 documents, median of five runs, same queries with and without the dashboard
indexes (`docs/evidence/index_benchmark.md`):

| Query | Without (COLLSCAN) | With (IXSCAN) | Speed-up |
|---|---:|---:|---:|
| Monthly trend, transfers, 2023-2025 | 922 ms | 412 ms | 2.2x |
| Issue mix, deposits, California, 2024 | 909 ms | 34 ms | 27.0x |
| Company response, deposits, one product, 2025 | 931 ms | 330 ms | 2.8x |
| Timely %, transfers, Web, 2022-2025 | 1,064 ms | 500 ms | 2.1x |
| Routing lag, transfers, last 12 months | 847 ms | 184 ms | 4.6x |

The largest gain comes from selective filters, where documents examined fall from 706,024 to 7,973.

### 5.5 Automated tests

More than 320 tests run in GitHub Actions on every pull request (lint with ruff 0.8.4, unit tests, Spark tests
on Java 17, and a MongoDB service for integration and end-to-end tests). They cover the brief's list:
collector windows, pagination, timeouts, HTTP failures, empty responses and repeated requests
against a mock API; Spark handling of invalid dates, missing values, scope filters, historical labels
and duplicates; quality checks; MongoDB upserts, the unique index, aggregates and queries; the
dashboard's empty selections, invalid date ranges, missing categories and database outages; and an
end-to-end run from a sample through Spark and MongoDB with counts reconciled at each stage.

### 5.6 Deployment and recovery

**Deployment.** The whole platform starts with `docker compose up -d minio mongodb dashboard`; a
`storage-init` container creates the MinIO bucket, and Spark, the collectors and the loader run as
one-off containers (`docker compose run --rm spark python -m processing.job`). Source code is mounted
into the containers, so a `git pull` is enough after a change and images are rebuilt only when
dependencies change (a full rebuild took about 1.5 hours on our connection). Image versions are pinned
(MinIO by digest, MongoDB 7.0, Spark 3.5.3, Python packages in `requirements*.txt`). Credentials live
in a local `.env` created from `.env.example`. GitHub Actions workflows run the CI, the 12-hour collection and the API
reachability probe.

The operating guide (`docs/operating_guide.md`) covers prerequisites, setup, the run order, the
schedule, tests, recovery (failed or partial API run, failed quality gate, MongoDB reset and reload,
lost MinIO data) and troubleshooting. Every defect we met is recorded in `docs/defect_log.md`:

| ID | Defect | Correction |
|---|---|---|
| DEF-01 | Official MinIO images withdrawn | Pinned Chainguard image (D-003) |
| DEF-02 | Two Compose services built the same image name | Removed the shared name |
| DEF-03 | API cursors are lists, collector expected strings | Accept list cursors |
| DEF-04 | CI lint rule and missing dev dependency | Code and requirements fixed |
| DEF-05 | Spark tests failed on a newer Java | Java 17 pinned in CI |
| DEF-06 | Benchmark reported rejected index plans | Winning plan only |
| DEF-07 | A successful API run with no new complaints stores no page, and Spark stopped on an empty path list | Empty API runs are skipped and logged |
| DEF-08 | Raw date text in `record_hash` made every API version look changed | Hash parsed dates |

DEF-08 shows how the evidence caught a silent error. The first load with API data reported 14,201
updates in one day, although every check passed. A field-by-field diagnostic
(`scripts/diagnose_versions.py`) found that only 183 complaints had really changed; the rest differed
only in the date format (`2026-10-09` vs `2026-10-09T00:20:56.000Z`). After the fix and a one-time
re-hash, Spark's real conflicts dropped from 14,706 to 732.

## 6. Findings

All numbers are reproducible with `python -m analytics.run_analysis` (two runs: all dates and from
2024-01-01), saved in `docs/analysis/`, and discussed with their limitations in `docs/analysis.md`.
Counts are distinct Complaint IDs; shares are within each segment.

**Q1 - Volume.** Deposit complaints rose from 12,210 in 2012 to 84,195 in 2025; transfer complaints
started in 2013 and stayed below deposits until 2025, when they rose from 16,751 to 84,619 (about
five-fold, against 1.6-fold for deposits). January 2025 alone had 49,743 transfer complaints. We do
not know whether this reflects more problems, a change in CFPB categories or a few companies, so we
present it with that caveat. *Limitation:* products were renamed in April 2017, so 2016-2018 are not
like for like; 2026 is partial.

**Q2 - Issues and access to funds (demo question).** The two segments share no top issue label
("Managing an account" is 56.2 % of deposit complaints since 2024; "Other transaction problem" is
45.5 % of transfer complaints), so we compare one theme, *problems accessing funds*, with each
product's own labels: sub-issues for deposits ("Deposits and withdrawals", "Problem accessing
account", "Funds not received from closed account", "Funds not handled or disbursed as instructed",
plus the pre-2017 issue "Deposits and withdrawals") and issues for transfers ("Money was not
available when promised", "Trouble accessing funds in your mobile or digital wallet").

| Since 2024 | Complaints | Fund access | Share |
|---|---:|---:|---:|
| Deposit accounts (definition used) | 220,056 | 79,361 | **36.06 %** |
| Deposit accounts, narrow definition (without "Deposits and/or withdrawals") | | | 15.5 % |
| Transfers and payments | 137,168 | 15,018 | **10.95 %** |

*Chart definition:* share = fund-access complaints / all complaints of the segment, selected filters.
The direction is robust: under both definitions, a larger share of deposit complaints concerns access
to funds. The size depends on the definition, so we report a range. *Limitations:* the two products
use different label lists; transfer issues have no sub-issues, so cases inside broad issues such as
"Other transaction problem" cannot be separated and the transfer share is a lower bound; the narrow
deposit share was measured on the 24 November load.

**Q3 - Timeliness (demo question).** Timely % = Yes / (Yes + No); no value was missing.

| Period | Deposits | Transfers | Gap, 95 % CI |
|---|---:|---:|---|
| Since 2024 | 99.33 % | 98.41 % | 0.92 points (0.84-0.99) |
| All years | 98.78 % | 98.28 % | 0.51 points (0.44-0.57) |

The gap is statistically clear because the samples are large, but small in practice, and not stable:
it reversed in 2016 (-1.63) and 2017 (-1.16) and ranged from 0.19 to 1.84 points in other years.
*Limitation:* the flag is reported by the company and does not measure how long a customer waited
for their money.

**Q4 - Company responses.** Since 2024, 12.4 % of deposit complaints closed with monetary relief
against 4.67 % of transfer complaints; transfers more often closed with an explanation only (90.6 %
vs 79.7 %). *Limitation:* the outcome is chosen by the company and says nothing about whether the
complaint was justified.

**Q5 - Routing, channel and state.** Since 2024 the CFPB forwards complaints of both segments in
about one day (median 0, 90th percentile 1 day). Deposit complaints arrive through more channels
(Referral 5.9 % vs 0.7 %); transfers come almost only through the web (96.9 %). State shares differ by
under 3 points (California 13.8 % vs 11.0 %). *Limitations:* the interval is CFPB routing time, not
resolution time; state shares are not adjusted for population.

**Implications for the intended user.** Three practical conclusions follow, each within the limits
stated above.

1. *Deposit accounts deserve attention first.* A large and robust share of their complaints concern
   access to funds (deposits not credited, holds, blocked withdrawals, money not released from closed
   accounts), and they end with monetary relief 2.7 times as often as transfer complaints, which
   suggests that companies themselves acknowledge a financial loss in many cases. A supervisor could
   start a review with deposit holds and account-closure refunds.
2. *Transfer data hides part of the problem.* Almost half of transfer complaints since 2024 are
   labelled "Other transaction problem" with no sub-issue, and a fifth are fraud or scam. The
   10.95 % is therefore a floor. A user who needs the real size of transfer fund-access problems
   would need the complaint narratives or finer CFPB categories, which the public data does not offer.
3. *The timeliness flag does not measure delay to the customer.* Both segments are above 98 %
   timely, so this flag cannot separate good from bad performers. To study delays, a user should rely
   on the fund-access theme and the company responses, not on the timely rate.

The dashboard lets the user check each of these on their own filters: the Issues tab shows the
fund-access comparison and the sub-issues behind it, the Responses tab the outcomes and timely rate,
and the Trend tab the 2025 increase.

## 7. Reflection and next steps

**Team process.** We worked in six sequential turns (Mhamad, Maroun, Ali, Mhamad, Maroun, Ali) on a
public repository, with every change in a pull request and CI as the gate. Requiring an approval on
every pull request blocked a three-person sequence, so we replaced it with at least one real review
comment. Reviews found real defects (DEF-03, the date format behind DEF-08, the fund-access 0 %).
Hand-off notes at the end of each turn made the sequence work. Each member's work is in
`docs/contributions/` and the individual reflections.

**Design trade-offs.** A Python collector instead of NiFi traded a visual tool for testability.
GitHub Actions as a scheduler gave us a reliable 12-hour schedule without a server, at the cost of a
sync step. Spark in local mode is enough for 19.6 million rows but would need a cluster for many
options at once. Flat MongoDB documents make every dashboard query a single-collection aggregation,
at the cost of repeating labels in every document.

**Unresolved issues.** Transfer fund-access problems are undercounted because the CFPB gives
transfer issues no sub-issues. Pre-2017 deposit labels are only partly mapped to the fund-access
theme. The cause of the 2025 jump in transfer complaints is unknown. Quality warnings for missing
required fields and negative routing lags remain (both below 0.1 %).

**What we would do differently.** We chose our option late, after the second version of the brief,
so the domain filter arrived only in Turn 3 and some work waited. Our first fund-access measure used
transfer labels only and gave deposits 0 % by construction; a check of the real labels before writing
the question would have avoided it. For a while two laptops held different data states, so the
documents briefly disagreed (706,017 vs 706,645 complaints); one reference machine from the start
would have prevented it. We also learned that a passing check is not proof of a correct number:
DEF-08 passed every reconciliation check and was found only because 14,201 updates in one day did
not make sense.

**Next improvement.** We would prioritise a breakdown of the 2025 transfer increase by company,
product and month, published as a dashboard view, because it is the largest change in the data and
the one a policy user would ask about first. On the platform side, the next step would be exporting
the artefacts and refreshing the analysis automatically after every load.

## 8. References and appendices

**References.**
* CFPB, Consumer Complaint Database: https://www.consumerfinance.gov/data-research/consumer-complaints/
* CFPB complaint API documentation: https://cfpb.github.io/api/ccdb/api.html
* Course brief: 020IABDM2 Big Data Frameworks, Class Project V2, USJ / ESIB.

**Appendix A - Evidence map** (all paths relative to the repository root).

| Evidence | File |
|---|---|
| Architecture, decisions D-001 to D-023 | `docs/architecture.md` |
| Data dictionary, scope and label mappings | `docs/data_dictionary.md`, `config/settings.yaml` |
| Raw layout, manifest, run metadata, MongoDB contract | `docs/data_contracts.md` |
| Real manifest, API run log, quality report, MongoDB reconciliation, curated sample | `docs/evidence/artefacts/` |
| Quality thresholds (tag `dq-thresholds-v1`) | `config/quality_rules.yaml` |
| Real runs and replays | `docs/evidence/turn4_real_run.md`, `turn3_api_dedup_run.md`, `turn4_api_reload.md`, `refresh_20261130.md` |
| Index and CSV/Parquet benchmarks | `docs/evidence/index_benchmark.md`, `csv_vs_parquet_benchmark.md` |
| MongoDB schema, indexes and queries | `docs/mongodb.md`, `database/queries.py` |
| Analysis outputs and findings | `docs/analysis/`, `docs/analysis.md` |
| Defects | `docs/defect_log.md` |
| Operating guide | `docs/operating_guide.md` |
| Contribution logs and reflections | `docs/contributions/` |

**Appendix B - One meaningful aggregation (timely rate by segment, since 2024).**

```
db.complaints.aggregate([
  {$match: {segment: {$in: ["deposit_accounts", "transfers_payments"]},
            date_received: {$gte: ISODate("2024-01-01")}}},
  {$group: {_id: "$segment",
            yes: {$sum: {$cond: [{$eq: ["$timely", true]}, 1, 0]}},
            no:  {$sum: {$cond: [{$eq: ["$timely", false]}, 1, 0]}}}},
  {$project: {timely_pct: {$multiply: [100, {$divide: ["$yes", {$add: ["$yes", "$no"]}]}]}}}
])
```

It uses the index `ix_segment_date`. The same pipeline, with all filters, is `timely_rate` in
`database/queries.py`; `python -m database.queries --query timely_rate --show-pipeline` prints it.

**Appendix C - Commands to reproduce the figures.**

```
docker compose up -d minio mongodb
docker compose run --rm -e GITHUB_TOKEN ingestion python -m ingestion.sync_artifacts
docker compose run --rm ingestion python -m ingestion.discovery
docker compose run --rm spark python -m processing.job
docker compose run --rm spark python -m database.load        # twice: the second gives 0 / 0 / all
docker compose run --rm spark python -m analytics.run_analysis --name turn5_full_history
docker compose run --rm spark python -m analytics.run_analysis --date-from 2024-01-01
docker compose up -d dashboard                                # http://localhost:8501
```
