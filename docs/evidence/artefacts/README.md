# Real data artefacts (brief section 11.4)

Copied unchanged from MinIO on the demo laptop by `scripts/export_artefacts.py`
(read-only on MinIO):

```
docker compose run --rm spark python -m scripts.export_artefacts
```

| File | What it proves | Source in MinIO |
|---|---|---|
| `historical_manifest.json` | Full CSV load: source URL, timestamp, size, SHA-256, record count | `raw/cfpb/full_load/ingest_date=.../run_id=full_.../manifest.json` |
| `api_run_metadata.json` | Incremental run: window, overlap, pages, retries, status, raw object paths, high-water mark | `raw/cfpb/api/ingest_date=.../run_id=api_.../run_metadata.json` |
| `quality_report.json` | Spark thresholds, checks per dimension, gate status, run-level reconciliation | `quality/run_id=spark_.../quality_report.json` |
| `mongodb_reconciliation.json` | MongoDB load: inserted / updated / unchanged, curated = MongoDB, balanced | `reports/reconciliation/run_id=load_.../reconciliation.json` |
| `curated_sample.csv` | 20 curated complaint records (option 15) as written by Spark | `curated/complaints/option=15/year=.../month=.../*.parquet` |

The full dataset is never committed (brief 6.5); these files are small and contain only published
CFPB fields and run metadata (no secrets).
