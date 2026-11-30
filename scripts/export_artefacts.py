"""Copy the real data artefacts of the latest runs from MinIO into the repo (brief section 11.4).

Read-only on MinIO. Writes small JSON/CSV files to ``docs/evidence/artefacts/``:

* ``historical_manifest.json``      newest full-load manifest (source URL, size, checksum, count)
* ``api_run_metadata.json``         newest API run log (window, pages, retries, status, raw paths)
* ``quality_report.json``           newest Spark quality report (thresholds, checks, reconciliation)
* ``mongodb_reconciliation.json``   newest MongoDB load reconciliation
* ``curated_sample.csv``            20 curated complaint records (option 15), as stored in Parquet

    docker compose run --rm spark python -m scripts.export_artefacts
"""

from __future__ import annotations

import io
import json
import sys

from common.config import REPO_ROOT
from ingestion.storage import MinioStore

OUT = REPO_ROOT / "docs" / "evidence" / "artefacts"
SAMPLE_ROWS = 20


def _newest(store: MinioStore, prefix: str, suffix: str, must_contain: str = "") -> str | None:
    keys = [
        o.key
        for o in store.list_objects(prefix)
        if o.key.endswith(suffix) and must_contain in o.key
    ]
    # Run ids start with the UTC timestamp, so the newest key sorts last within each source.
    return max(keys, key=lambda k: k.split("run_id=")[-1], default=None)


def _copy_json(store: MinioStore, key: str | None, name: str) -> None:
    if key is None:
        print(f"MISSING  {name}: no object found")
        return
    doc = json.loads(store.get_bytes(key))
    (OUT / name).write_text(json.dumps(doc, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"OK       {name}  <-  {key}")


def _curated_sample(store: MinioStore, option: int) -> None:
    import pyarrow.parquet as pq

    prefix = f"curated/complaints/option={option}/"
    parts = sorted(
        o.key for o in store.list_objects(prefix) if o.key.endswith(".parquet") and o.size > 0
    )
    if not parts:
        print("MISSING  curated_sample.csv: no curated Parquet file")
        return
    key = parts[-1]  # one partition is enough for a sample
    frame = pq.read_table(io.BytesIO(store.get_bytes(key))).slice(0, SAMPLE_ROWS).to_pandas()
    for column in frame.columns:  # list columns (tags, quality_flags) as "a|b"
        if frame[column].map(lambda v: hasattr(v, "__len__") and not isinstance(v, str)).any():
            frame[column] = frame[column].map(
                lambda v: "|".join(map(str, v)) if v is not None else ""
            )
    frame.to_csv(OUT / "curated_sample.csv", index=False)
    print(f"OK       curated_sample.csv ({len(frame)} rows)  <-  {key}")


def main() -> int:
    from common.config import load_settings

    option = int(load_settings()["domain"]["option"])
    OUT.mkdir(parents=True, exist_ok=True)
    store = MinioStore.from_env()
    _copy_json(
        store, _newest(store, "raw/cfpb/full_load/", "/manifest.json"), "historical_manifest.json"
    )
    _copy_json(
        store, _newest(store, "raw/cfpb/api/", "/run_metadata.json"), "api_run_metadata.json"
    )
    _copy_json(
        store, _newest(store, "quality/", "/quality_report.json", "spark_"), "quality_report.json"
    )
    _copy_json(
        store,
        _newest(store, "reports/reconciliation/", "/reconciliation.json", "load_"),
        "mongodb_reconciliation.json",
    )
    _curated_sample(store, option)
    print(f"\nWritten to {OUT.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
