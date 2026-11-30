# Operating guide

How to install, run, schedule, test, recover and troubleshoot the CFPB complaints platform
(option 15, access to deposited and transferred funds). Brief V2 section 11.2.
Maintained by Ali Srour (visualisation and delivery lead). Every command was used on the team's
Windows laptops with Docker Desktop; run them from the repository root.

Contents: 1 Prerequisites · 2 First setup · 3 Start, stop, reset · 4 Full run order ·
5 Schedule · 6 Tests · 7 Recovery · 8 Troubleshooting · 9 Where to look.

---

## 1. Prerequisites

| Need | Why | Check |
|---|---|---|
| Docker Desktop with Compose v2 | Runs MinIO, MongoDB, Spark, collectors and the dashboard | `docker compose version` |
| About 6 GB of RAM for Docker | Spark driver uses `SPARK_DRIVER_MEMORY` (4g by default) | Docker Desktop → Settings → Resources |
| About 15 GB of free disk | Images (Spark image with Java and PySpark), the raw CSV ZIP and the extracted CSV in MinIO, curated Parquet, MongoDB | Windows: Settings → System → Storage |
| Git | Clone and update the repository | `git --version` |
| A GitHub token with read access to Actions (only for step 4.2) | Download the scheduled API runs | GitHub → Settings → Developer settings → Tokens |
| Python 3.11 (optional) | Run the unit tests outside Docker | `python --version` |

On Windows use **PowerShell** (the prompt starts with `PS`), not `cmd`: `$env:` and `$HOME` only
work in PowerShell.

## 2. First setup

```powershell
git clone https://github.com/usj-cfpb-platform/cfpb-complaints-platform.git
cd cfpb-complaints-platform
Copy-Item .env.example .env          # then edit .env: real passwords, never commit it
docker compose up -d --build         # FIRST TIME ONLY: builds the images (see the warning below)
docker compose ps                    # minio, mongodb, dashboard running; storage-init exited (0)
docker compose logs spark            # expect "Smoke test PASSED"
```

`.env` holds every secret (MinIO and MongoDB users, `MONGO_URI`) and is git-ignored. The values in
`MONGO_URI` must match `MONGO_INITDB_ROOT_USERNAME` / `PASSWORD`. On an 8 GB laptop set
`SPARK_DRIVER_MEMORY=2g`.

> **Build once.** The first build downloads Java, PySpark and the S3A jars and can take more than
> an hour on a slow connection. After it, start the stack with `docker compose up -d` (no
> `--build`). Rebuild only when a `Dockerfile` or a `requirements*.txt` file changes.

The on-demand `ingestion` service reuses the Python image. If Compose tries to build it, tag the
image that already exists instead of rebuilding:

```powershell
docker tag cfpb-storage-init cfpb-ingestion
```

| Service | Address | Use |
|---|---|---|
| MinIO console | http://localhost:9001 | Raw, curated and quality zones (log in with the `.env` user) |
| Dashboard | http://localhost:8501 | Streamlit, seven views |
| MongoDB | `mongodb://localhost:27017` | Serving layer (MongoDB Compass, `.env` user) |
| Spark UI | http://localhost:4040 | Only while a Spark job runs |

## 3. Start, stop, reset

| Action | Command | Data |
|---|---|---|
| Start | `docker compose up -d` | kept |
| Status | `docker compose ps` | – |
| Logs of one service | `docker compose logs -f dashboard` | – |
| Restart the dashboard (after editing `.streamlit/config.toml`) | `docker compose restart dashboard` | kept |
| Stop | `docker compose down` | kept (volumes stay) |
| Reset the serving layer only | see 7.3 | MongoDB emptied, MinIO kept |
| Full reset | `docker compose down -v` | **everything deleted**: MinIO raw, curated and quality zones and MongoDB |

Never run `docker compose down -v` unless you mean to download and rebuild all the data again.

## 4. Full run order

Each step reads only what the previous step completed. Every step can be run again safely:
the historical load skips an unchanged file, Spark rebuilds the curated output from all complete
batches, and the MongoDB load upserts by `complaint_id` (a replay inserts and updates nothing).

```powershell
# 4.1 Historical load: CSV ZIP + extracted CSV + manifest.json into the MinIO raw zone
docker compose run --rm ingestion python -m ingestion.historical --inspect   # size and header only
docker compose run --rm ingestion python -m ingestion.historical

# 4.2 Bring the scheduled API runs (GitHub Actions artifacts) into MinIO
$env:GITHUB_TOKEN = "<token>"           # only in this PowerShell window; never in a file
docker compose run --rm -e GITHUB_TOKEN ingestion python -m ingestion.sync_artifacts

# 4.3 Check what is complete (Spark only reads complete batches)
docker compose run --rm ingestion python -m ingestion.discovery

# 4.4 Spark: clean, filter option 15, deduplicate, quality gate, curated Parquet + aggregates
docker compose run --rm spark python -m processing.job

# 4.5 MongoDB: load complaints + aggregates, write the reconciliation (pipeline_runs)
docker compose run --rm spark python -m database.load

# 4.6 Analysis: reproducible Turn 5 results from MongoDB (docs/analysis/)
docker compose run --rm spark python -m analytics.run_analysis

# 4.7 Copy the real artefacts of the latest runs into docs/evidence/artefacts/
docker compose run --rm spark python -m scripts.export_artefacts

# 4.8 Dashboard
docker compose up -d dashboard           # http://localhost:8501
```

What to check after each step:

| Step | Success looks like | Where |
|---|---|---|
| 4.1 | `manifest.json` written; a rerun says the file is unchanged | MinIO `raw/` |
| 4.2 | each new run uploaded once; 0 rejected | command output |
| 4.3 | the new runs listed as complete | command output |
| 4.4 | gate PASS or WARN; reconciliation equation closes | MinIO `quality/run_id=spark_…/quality_report.json` |
| 4.5 | `BALANCED: True`; all loader checks OK | output; dashboard → Pipeline health |
| 4.6 | `docs/analysis/turn5_analysis_results.*` updated | repository |
| 4.8 | Overview shows the same total as 4.5 | dashboard |

The Spark gate stops the run when a FAIL threshold is crossed: nothing is written to `curated/`,
and `database.load` refuses a failed report. A WARN (for example freshness when no API run was
synced for a few days) is reported and the run continues.

## 5. Schedule

* **Where:** GitHub Actions workflow `.github/workflows/incremental-collection.yml`.
* **When:** every 12 hours, cron `17 3,15 * * *` (03:17 and 15:17 UTC, off the top of the hour).
  The same value is kept in `config/settings.yaml` → `incremental.schedule_cron_utc`.
* **Manual run:** GitHub → Actions → *Incremental collection* → *Run workflow*; optional inputs
  `lookback_days` and `max_pages`.
* **What it does:** collects the last `lookback_days` (45) of complaints for the option 15 products
  with retries and back-off, and stores the raw pages and `run_metadata.json` as a workflow
  artifact. The runner is stateless, so a skipped run loses nothing: the next window overlaps it,
  and Spark removes the duplicates.
* **How runs reach MinIO:** the runner has no MinIO. `python -m ingestion.sync_artifacts`
  (step 4.2) downloads the artifacts from the last 14 days and uploads them unchanged, with the
  same key layout. Every machine that runs Spark must sync, because each laptop has its own MinIO.
* **After a sync:** run steps 4.3 to 4.5 so the dashboard shows the new data. The Pipeline health
  view and the Overview "Latest data" card show how fresh the serving layer is.

## 6. Tests

| Tests | Command | Where they run |
|---|---|---|
| Unit tests (collectors, contracts, queries, analysis, dashboard helpers, whole-app AppTest) | `python -m pip install -r requirements-dev.txt` then `python -m pytest -q` | laptop with Python 3.11, CI |
| Spark tests (need Java 17) | `docker compose run --rm spark sh -c "pip install -q pytest==8.3.4 && python -m pytest -q tests/unit/test_processing_rules.py tests/unit/test_processing_spark.py"` | Spark container, CI |
| MongoDB integration and end to end (sample data) | `python -m pytest tests/integration tests/e2e` with `MONGO_URI` pointing to a MongoDB | CI `mongodb-e2e` job |
| Lint and format | `ruff check .` and `ruff format --check .` | laptop, CI |
| Quality-gate demonstration | `docker compose run --rm spark python -m processing.job --inject-defect 100` (gate must FAIL, nothing written) | Spark container |

CI (`.github/workflows/ci.yml`) runs on every pull request and on `main`: job `lint-and-test`
(ruff, pytest with Java 17, Compose file validation) and job `mongodb-e2e` (a real MongoDB 7
service). A pull request is merged only when both are green and a teammate has reviewed it.

## 7. Recovery

### 7.1 Failed or partial API run

* **Symptom:** the workflow run is red, or `run_metadata.json` has status `partial` / `failed`
  (for example `max_pages` reached or the API timed out after the retries).
* **Effect:** `ingestion.discovery` lists the run as incomplete and Spark ignores it. Nothing
  downstream is affected.
* **Fix:** start the workflow again manually (section 5). The 45-day window covers the missed
  period. Then sync (4.2) and run 4.3 to 4.5. If the API is down for days, the freshness check
  will warn; the dashboard keeps serving the last good load.

### 7.2 Quality gate failed

* **Symptom:** `processing.job` ends with gate FAIL and lists the failed checks; `database.load`
  refuses to load ("quality gate failed").
* **Effect:** nothing new is written to `curated/`; MongoDB and the dashboard keep the previous
  load.
* **Fix:** open the quality report (MinIO `quality/run_id=…/quality_report.json`): the failed
  check, its value, its threshold and examples of invalid records are listed. Fix the cause
  (usually a source change: new label, broken file), log it in `docs/defect_log.md`, run 4.4 and
  4.5 again. Do not change a threshold in `config/quality_rules.yaml` to make a run pass.

### 7.3 MongoDB reset and reload

When MongoDB is corrupted, or to prove the load is reproducible:

```powershell
docker compose exec mongodb mongosh -u <user> -p <password> --eval "db.getSiblingDB('cfpb').dropDatabase()"
docker compose run --rm spark python -m database.load
docker compose restart dashboard
```

The curated Parquet in MinIO is the source, so nothing is lost. Expect the same document count as
before and `BALANCED: True`.

### 7.4 MinIO data lost

When the `minio-data` volume was deleted (for example by `docker compose down -v`):

```powershell
docker compose up -d                                  # storage-init recreates the bucket
docker compose run --rm ingestion python -m ingestion.historical --inspect
docker compose run --rm ingestion python -m ingestion.historical
$env:GITHUB_TOKEN = "<token>"
docker compose run --rm -e GITHUB_TOKEN ingestion python -m ingestion.sync_artifacts
docker compose run --rm spark python -m processing.job
docker compose run --rm spark python -m database.load
```

The historical file is downloaded again (check its size with `--inspect` first on a metered
connection). API runs whose GitHub artifacts have expired cannot be synced again; the complaints
they contained are still in the next full CSV, so only their exact revision history is lost.

## 8. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `failed to connect to the docker API … dockerDesktopLinuxEngine` | Docker Desktop is not running | Start Docker Desktop, wait for "Engine running", run the command again |
| A command builds images for an hour | `--build` was used, or a service image is missing | Never use `--build` after the first setup; for `ingestion` run `docker tag cfpb-storage-init cfpb-ingestion` |
| `image … already exists` during a build | two services building the same image name (DEF-02) | fixed in Compose; if seen again, build one service at a time: `docker compose build spark` |
| Image pulls stop with timeouts (MinIO or MongoDB image) | parallel layer downloads on a weak connection | Docker Desktop → Settings → Docker Engine, add `"max-concurrent-downloads": 1`, *Apply & restart*, pull again |
| Dashboard does not show a change in `.streamlit/config.toml` | Streamlit reads its config at start | `docker compose restart dashboard` |
| Dashboard shows old code after a `git pull` (Windows) | Docker Desktop does not forward file events | already handled by `fileWatcherType = "poll"`; refresh with Ctrl+F5, or restart the dashboard |
| Dashboard: "The database is not reachable" | MongoDB stopped or not healthy yet | `docker compose ps`; `docker compose up -d`; reload the page |
| Dashboard: "No Spark quality report found" in Pipeline health | MinIO empty or not reachable | run 4.4; check MinIO is running |
| `processing.job` runs out of memory | `SPARK_DRIVER_MEMORY` too high or too low for the laptop | set `2g` on 8 GB machines in `.env` |
| Spark tests fail locally with a Java error | Spark 3.5 needs Java 17 | run them in the Spark container (section 6) |
| `$env:` or `$HOME` not recognised | the shell is `cmd`, not PowerShell | type `powershell`, or open Windows PowerShell |
| `sync_artifacts` says 401 / 403 | token missing, expired or without Actions read access | create a new token; set it with `$env:GITHUB_TOKEN` in the same window |
| Low disk space during the historical load | ZIP + extracted CSV + MinIO copy | free space; `docker builder prune` and `docker image prune` remove build cache and unused images (never "Clean / purge data", which deletes the volumes) |

## 9. Where to look

| Question | File |
|---|---|
| Architecture and decisions | `docs/architecture.md` |
| Data contracts and MongoDB rules | `docs/data_contracts.md`, `docs/mongodb.md` |
| Fields and meanings | `docs/data_dictionary.md` |
| Quality thresholds | `config/quality_rules.yaml` |
| Defects found and fixed | `docs/defect_log.md` |
| Real run evidence | `docs/evidence/` |
| Turn reports | `docs/*_TURN*_REPORT.md` |
| Dashboard design and tests | `docs/ALI_TURN6_REPORT.md` |
