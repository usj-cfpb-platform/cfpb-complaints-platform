# Banking Complaints Data Platform

Course project for **020IABDM2 Big Data Frameworks** (USJ / ESIB, coordinator Dr. Yehia Taher).

A reproducible batch platform that collects public CFPB consumer-complaint data
(historical CSV + scheduled incremental API), preserves it in a raw zone, cleans and
validates it with Spark, serves it from MongoDB and presents it in a Streamlit dashboard.

> Complaint counts reflect complaints submitted to and published by the CFPB. They do not
> measure customers, market share, harm or service quality, and they are never a company ranking.

## Team and roles (brief section 9)

| Member | Primary role (brief) | Also | Turns |
|---|---|---|---|
| Mhamad Naser Dine (team lead) | **Database lead**: MongoDB model, loading, indexes, queries | Architecture, repository and CI, pipeline integration | 1, 4 |
| Maroun Mashaalany | **Data acquisition lead**: historical download, API collector, schedule, run metadata | Analytics lead (questions, measures, findings) | 2, 5 |
| Ali Srour | **Data engineering lead**: raw and curated layers, Spark, deduplication, data quality | Visualisation and delivery lead (dashboard, operating guide) | 3, 6 |

Everyone reviewed the others' pull requests and can explain the whole pipeline. Individual
evidence: `docs/contributions/<name>.md` and the turn reports in `docs/`.

**Option 15 - Access to deposited and transferred funds.** *How do reported delays and problems
accessing funds differ between deposit accounts and transfers?* Scope in `config/settings.yaml`
(never hard-coded): `deposit_accounts` = Checking or savings account, Bank account or service;
`transfers_payments` = Money transfer, virtual currency, or money service; Money transfers;
Virtual currency.

## Architecture

`CFPB CSV ZIP / CFPB API` → Python collector → **MinIO** raw zone → **Spark** (validate, clean,
deduplicate) → curated Parquet → **MongoDB** (curated + aggregates) → **Streamlit**.
Full diagram, design decisions (D-001 to D-023) and trade-offs: `docs/architecture.md`.

## Repository structure

```
ingestion/    historical and incremental collectors
processing/   Spark jobs and data-quality rules
database/     MongoDB load scripts, indexes and queries
analytics/    reproducible analysis notebooks or scripts
dashboard/    Streamlit application
common/       shared configuration and helpers
tests/        unit, integration and end-to-end tests
config/       non-secret configuration and examples
docs/         architecture, runbook, data dictionary, contribution logs
scripts/      operational helper scripts
docker-compose.yml   local service orchestration (MinIO, MongoDB, Spark, collectors, dashboard)
```

## Quick start

Prerequisites: Docker Desktop (Compose v2+), Git, about 6 GB free RAM for Docker.
**Operating guide** (setup, full run order, schedule, tests, recovery, troubleshooting):
[`docs/operating_guide.md`](docs/operating_guide.md).

```bash
cp .env.example .env              # Windows PowerShell: Copy-Item .env.example .env
docker compose up -d --build      # first build downloads Java, PySpark and S3A jars (several minutes)
docker compose ps                 # minio, mongodb, dashboard running; storage-init and spark exited (0)
docker compose logs spark         # expect: "Smoke test PASSED"
```

| Service | URL | Purpose |
|---|---|---|
| MinIO console | http://localhost:9001 | Raw, curated and quality zones (log in with `.env` credentials) |
| Streamlit | http://localhost:8501 | Dashboard |
| MongoDB | `mongodb://localhost:27017` | Serving layer (MongoDB Compass) |
| Spark UI | http://localhost:4040 | Only while a Spark job runs |

```bash
docker compose run --rm spark python -m processing.smoke_test   # rerun the Spark <-> MinIO check
docker compose down               # stop (data kept)
docker compose down -v            # reset: stop and DELETE all local data
python -m pip install -r requirements-dev.txt && python -m pytest   # unit tests
```

## Data acquisition (Turn 2)

Collectors run inside the Compose network and read credentials from `.env`. Start the stack first
(`docker compose up -d --build`). Local scratch space: about 1.3x the size of the CSV plus the ZIP.

```
# 0. Cheap look at the source: ZIP size, real CSV header and date formats (reads ~256 KB)
docker compose run --rm ingestion python -m ingestion.historical --inspect

# 1. Historical load: ZIP + extracted CSV + manifest.json into MinIO (safe to rerun; skips if unchanged)
docker compose run --rm ingestion python -m ingestion.historical
docker compose run --rm ingestion python -m ingestion.historical --dry-run   # plan only

# 2. Incremental collection (needs domain.products in config/settings.yaml, or --product "<label>")
docker compose run --rm ingestion python -m ingestion.incremental --dry-run --product "<label>"
docker compose run --rm ingestion python -m ingestion.incremental

# 3. Bring runs collected by the scheduled GitHub workflow into MinIO (needs GITHUB_TOKEN)
docker compose run --rm -e GITHUB_TOKEN ingestion python -m ingestion.sync_artifacts

# 4. List completed batches (what Spark may read)
docker compose run --rm ingestion python -m ingestion.discovery
```

Details, troubleshooting and the Spark hand-off contract: `docs/MAROUN_TURN2_REPORT.md`.

## Spark processing and data quality (Turn 3)

Option 15 (checking and savings accounts + money transfers and digital payments). The job reads
every complete raw batch, cleans and filters it, removes duplicate Complaint IDs, checks six quality
dimensions against `config/quality_rules.yaml` (tag `dq-thresholds-v1`) and writes curated Parquet
only if the quality gate does not fail.

```
# Product labels in the raw data (historical label timeline)
docker compose run --rm spark python -m processing.job --list-labels

# Measure everything, write nothing
docker compose run --rm spark python -m processing.job --dry-run

# Full run: curated/, aggregates, quarantine/ and quality/ in MinIO
docker compose run --rm spark python -m processing.job

# Quality-gate demonstration: inject N duplicate records; the gate must FAIL and write nothing
docker compose run --rm spark python -m processing.job --inject-defect 100

# Development without MinIO (committed sample, writes to data/processing_out/)
docker compose run --rm spark python -m processing.job --sample

# Spark tests (also run in CI)
docker compose run --rm spark sh -c "pip install -q pytest==8.3.4 && python -m pytest -q tests/unit/test_processing_rules.py tests/unit/test_processing_spark.py"
```

Results of the first real run, decisions and the hand-off to Turn 4: `docs/ALI_TURN3_REPORT.md`.

## MongoDB serving layer (Turn 4)

Curated complaints and the six Spark aggregates are loaded into MongoDB (database `cfpb`). The
loader refuses a failed quality gate, upserts by `complaint_id` (a replay changes nothing) and
writes a raw -> curated -> MongoDB reconciliation report. Design: `docs/mongodb.md`.

```
# Load (after processing.job): complaints + agg_* collections + reconciliation report
docker compose run --rm spark python -m database.load

# Replay the same data: expect inserted 0 / updated 0, same document count (demo step 5)
docker compose run --rm spark python -m database.load

# Index evidence: explain() and timings before/after (writes docs/evidence/index_benchmark.md)
docker compose run --rm spark python -m database.benchmark

# Print the query catalogue (Q1-Q8); add --show-pipeline to see the stages
docker compose run --rm spark python -m database.queries --segment deposit_accounts --date-from 2024-01-01

# Sample end to end without MinIO (also in CI with a real MongoDB)
docker compose run --rm spark python -m processing.job --sample
docker compose run --rm spark python -m database.load --sample
```

Reset only the serving layer: `docker compose exec mongodb mongosh -u <user> -p <password> --eval "db.getSiblingDB('cfpb').dropDatabase()"`, then load again.

## Dashboard (Turn 6)

Streamlit app at http://localhost:8501, served from MongoDB through the same `database.queries`
pipelines as the analysis (plus three dashboard-only queries in `dashboard/data.py`). The
fund-access definition is read from `config/settings.yaml` → `analysis.fund_access`, declared once
so the analysis and the dashboard count the same complaints.

```
docker compose up -d dashboard          # after the MongoDB load
docker compose restart dashboard        # only needed after changing .streamlit/config.toml
```

| Tab | Answers |
|---|---|
| Overview | Questions this dashboard answers, scope (option 15), period, headline counts, pooled timely %, latest data |
| Trend | Complaints per month and segment (partial months ringed, log scale, busiest month); yearly counts and % change |
| Issues | Fund-access problems deposits vs transfers (count and share), top issues per segment, sub-issues |
| Geography and channel | State tile map (share within segment, missing state counted), submission channels |
| Responses and companies | Timely % per segment and per year, company response mix, top companies (not a ranking) |
| Routing lag | Median, mean and p90 days from receipt to referral; invalid lags counted, not used |
| Pipeline health | Raw -> curated -> MongoDB funnel (gap 0), loader checks, quality gate, field coverage, freshness |

Filters: date range, segment, product, sub-product, issue, state, channel, company. Empty or reversed
selections are refused with a message; groups under 10 complaints show as "<10"; a MongoDB outage
shows a message instead of an error. Tests: `tests/unit/test_dashboard_*.py` (including whole-app
AppTest) and `tests/integration/test_dashboard_mongo.py` (real MongoDB, CI). Report:
`docs/ALI_TURN6_REPORT.md`.

## Status

| Layer | Owner | Status |
|---|---|---|
| Foundation | Mhamad | Done (Turn 1) |
| Acquisition + raw | Maroun | Done (Turn 2, PR #18) |
| Spark + data quality | Ali | Done (Turn 3, PR #19) |
| MongoDB + integration | Mhamad | Done (Turn 4) |
| Analysis | Maroun | Done: findings in `docs/analysis.md`, report `docs/MAROUN_TURN5_REPORT.md` |
| Dashboard | Ali | Done (Turn 6): seven views, report `docs/ALI_TURN6_REPORT.md` |

## Where to find the evidence

| Brief item | File |
|---|---|
| Architecture and decisions | `docs/architecture.md` |
| Data dictionary, filter and category mappings | `docs/data_dictionary.md`, `config/settings.yaml` |
| Raw layout, manifests, run metadata, MongoDB contract | `docs/data_contracts.md` |
| Real artefacts (manifest, API run log, quality report, MongoDB reconciliation, curated sample) | `docs/evidence/artefacts/` |
| Quality thresholds (tag `dq-thresholds-v1`) | `config/quality_rules.yaml` |
| Real runs, replay and reconciliation | `docs/evidence/turn4_real_run.md`, `docs/evidence/turn3_api_dedup_run.md`, `docs/evidence/turn4_api_reload.md` |
| Index before/after, CSV vs Parquet | `docs/evidence/index_benchmark.md`, `docs/evidence/csv_vs_parquet_benchmark.md` |
| MongoDB schema and queries | `docs/mongodb.md` |
| Analysis (5 questions, 2 for the demo) | `docs/analysis.md`, `docs/analysis/` |
| Defects found and corrected | `docs/defect_log.md` |
| Contribution logs | `docs/contributions/` |

## Data source

CFPB Consumer Complaint Database (public, CC0): full CSV ZIP for the historical load and the
public API for scheduled updates. Field meanings and limits: `docs/data_dictionary.md`.
