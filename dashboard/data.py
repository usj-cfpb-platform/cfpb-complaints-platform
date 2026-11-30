"""Data access for the Streamlit dashboard (Turn 6).

Everything the dashboard shows comes from MongoDB through ``database.queries`` (the same pipelines
the analysis uses), so a figure on screen can be traced to one named query and one filter dict.
This module has no Streamlit import: it is plain Python and unit-tested without a browser.

Rules applied here (brief V2 sections 7-8, contract section 8):
* filters are validated before any query runs (empty selection, reversed date range, unknown value);
* any MongoDB failure becomes ``DataUnavailable`` so the page shows a message instead of a crash;
* groups with fewer than ``MIN_CELL`` complaints are shown as "<10", never as an exact count;
* segments always appear in the same order and with the same label.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from database import queries
from database.documents import latest_report_key
from database.schema import COMPLAINTS, PIPELINE_RUNS

MIN_CELL = queries.MIN_CELL

# Display order and labels of the two sides of option 15 (config/settings.yaml segments).
SEGMENTS: tuple[str, ...] = ("deposit_accounts", "transfers_payments")
SEGMENT_LABELS: dict[str, str] = {
    "deposit_accounts": "Deposit accounts",
    "transfers_payments": "Transfers and payments",
}

# Fund-access issue labels from the Turn 5 analysis (docs/analysis.md). They exist only for
# transfers; deposit accounts have no equivalent label, so 0 % there does not mean "no problem".
FUND_ACCESS_ISSUES: tuple[str, ...] = (
    "Money was not available when promised",
    "Trouble accessing funds in your mobile or digital wallet",
)

# Fields a fund-access definition may use (config/settings.yaml -> analysis.fund_access).
FUND_ACCESS_FIELDS = ("issue", "sub_issue", "sub_product")

# Categorical filters offered in the sidebar: filter key -> MongoDB field.
FILTER_FIELDS: dict[str, str] = {
    "product": "product",
    "sub_product": "sub_product",
    "issue": "issue",
    "state": "state",
    "channel": "submitted_via",
    "company": "company",
}
COMPANY_OPTIONS_LIMIT = 300  # companies offered in the filter list (largest first)


class DataUnavailable(RuntimeError):
    """MongoDB could not be reached or a query failed; the message is safe to show to users."""


@dataclass
class FilterCheck:
    """Result of validating the sidebar selection."""

    filters: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


# --------------------------------------------------------------------------- connection


def connect(uri: str | None = None, name: str | None = None, timeout_ms: int = 2000) -> Any:
    """Database handle, or ``DataUnavailable`` with a short user-facing reason."""
    try:
        from database.mongo import get_db

        return get_db(uri=uri, name=name, timeout_ms=timeout_ms)
    except Exception as exc:  # pymongo errors, missing MONGO_URI, DNS failures
        raise DataUnavailable(
            "The database is not reachable. Start the platform with `docker compose up -d` "
            f"and reload this page. ({type(exc).__name__})"
        ) from exc


def _guard(action: Callable[[], Any]) -> Any:
    try:
        return action()
    except DataUnavailable:
        raise
    except Exception as exc:
        raise DataUnavailable(
            f"The database stopped answering while loading this view. ({type(exc).__name__})"
        ) from exc


# --------------------------------------------------------------------------- filters


def validate_filters(
    raw: Mapping[str, Any],
    bounds: tuple[date | None, date | None] = (None, None),
    options: Mapping[str, Sequence[str]] | None = None,
) -> FilterCheck:
    """Clean the sidebar selection and explain anything that cannot be queried.

    * ``date_from`` after ``date_to`` is an error (no query runs);
    * dates outside the data range are clipped, with a warning;
    * an unchecked segment list means "no segment selected", which is an error, not "all";
    * a categorical value that does not exist in the data is dropped, with a warning.
    """
    check = FilterCheck()
    date_from, date_to = raw.get("date_from"), raw.get("date_to")
    if isinstance(date_from, datetime):
        date_from = date_from.date()
    if isinstance(date_to, datetime):
        date_to = date_to.date()
    if date_from and date_to and date_from > date_to:
        check.errors.append(
            f"The start date ({date_from:%d %b %Y}) is after the end date ({date_to:%d %b %Y})."
        )
    low, high = bounds
    if low and date_from and date_from < low:
        check.warnings.append(f"No data before {low:%d %b %Y}; the start date was moved there.")
        date_from = low
    if high and date_to and date_to > high:
        check.warnings.append(f"No data after {high:%d %b %Y}; the end date was moved there.")
        date_to = high
    if (low and date_to and date_to < low) or (high and date_from and date_from > high):
        check.errors.append("The selected period is outside the available data.")
    if date_from:
        check.filters["date_from"] = date_from
    if date_to:
        check.filters["date_to"] = date_to

    segments = raw.get("segment")
    if segments is not None:
        segments = [s for s in segments if s in SEGMENTS]
        if not segments:
            check.errors.append("Select at least one segment.")
        elif len(segments) < len(SEGMENTS):
            check.filters["segment"] = segments

    for key in FILTER_FIELDS:
        values = [v for v in (raw.get(key) or []) if v not in (None, "")]
        if not values:
            continue
        known = set(options.get(key, ())) if options and options.get(key) else None
        if known is not None:
            missing = [v for v in values if v not in known]
            values = [v for v in values if v in known]
            if missing:
                check.warnings.append(f"Not in the data, ignored ({key}): {', '.join(missing)}.")
            if not values:
                check.errors.append(f"None of the selected {key} values exist in the data.")
                continue
        check.filters[key] = values
    return check


def describe_filters(filters: Mapping[str, Any]) -> str:
    """One line for chart captions, so every figure states what it counts."""
    parts = []
    if filters.get("date_from") or filters.get("date_to"):
        start = f"{filters['date_from']:%d %b %Y}" if filters.get("date_from") else "start"
        end = f"{filters['date_to']:%d %b %Y}" if filters.get("date_to") else "latest"
        parts.append(f"{start} to {end}")
    if filters.get("segment"):
        parts.append(", ".join(SEGMENT_LABELS.get(s, s) for s in filters["segment"]))
    for key in FILTER_FIELDS:
        values = filters.get(key)
        if values:
            shown = ", ".join(values[:2]) + (f" +{len(values) - 2}" if len(values) > 2 else "")
            parts.append(f"{key}: {shown}")
    return " · ".join(parts) if parts else "All option 15 complaints"


# --------------------------------------------------------------------------- reads


def sub_issue_mix(
    filters: Mapping[str, Any] | None = None, issue: str = "", min_cell: int = MIN_CELL
) -> list:
    """Sub-issues inside one issue, per segment, with shares within that issue (brief section 8).

    Same conventions as ``database.queries``: shared ``build_match`` filters, a missing value is
    kept visible ("No sub-issue"), small groups are flagged ``below_min_cell``.
    """
    match = {**queries.build_match(filters), "issue": issue}
    return [
        {"$match": match},
        {
            "$group": {
                "_id": {
                    "segment": "$segment",
                    "sub_issue": {"$ifNull": ["$sub_issue", "No sub-issue"]},
                },
                "complaints": {"$sum": 1},
            }
        },
        {
            "$project": {
                "_id": 0,
                "segment": "$_id.segment",
                "sub_issue": "$_id.sub_issue",
                "complaints": 1,
            }
        },
        {
            "$setWindowFields": {
                "partitionBy": "$segment",
                "output": {"issue_total": {"$sum": "$complaints"}},
            }
        },
        {
            "$addFields": {
                "share_pct": {
                    "$round": [
                        {"$multiply": [100, {"$divide": ["$complaints", "$issue_total"]}]},
                        2,
                    ]
                },
                "below_min_cell": {"$lt": ["$complaints", min_cell]},
            }
        },
        {"$sort": {"segment": 1, "complaints": -1}},
    ]


def timely_by_year(filters: Mapping[str, Any] | None = None, min_cell: int = MIN_CELL) -> list:
    """Timely % per segment and year, pooled from counts (Turn 5 demo question Q3)."""
    answered = {"$add": ["$timely_yes", "$timely_no"]}
    return [
        {"$match": queries.build_match(filters)},
        {
            "$group": {
                "_id": {"segment": "$segment", "year": "$year"},
                "timely_yes": {"$sum": {"$cond": [{"$eq": ["$timely", True]}, 1, 0]}},
                "timely_no": {"$sum": {"$cond": [{"$eq": ["$timely", False]}, 1, 0]}},
            }
        },
        {
            "$project": {
                "_id": 0,
                "segment": "$_id.segment",
                "year": "$_id.year",
                "timely_yes": 1,
                "timely_no": 1,
                "answered": answered,
                "below_min_cell": {"$lt": [answered, min_cell]},
                "timely_pct": {
                    "$cond": [
                        {"$gt": [answered, 0]},
                        {
                            "$round": [
                                {"$multiply": [100, {"$divide": ["$timely_yes", answered]}]},
                                2,
                            ]
                        },
                        None,
                    ]
                },
            }
        },
        {"$sort": {"segment": 1, "year": 1}},
    ]


def fund_access_definition(
    settings: Mapping[str, Any] | None = None,
) -> tuple[dict[str, dict[str, list[str]]], bool]:
    """Fund-access theme per segment, read from ``analysis.fund_access`` in the settings.

    The same block drives ``docs/analysis.md`` and the dashboard, so both count the same
    complaints. Shape: ``{segment: {field: [exact CFPB labels]}}`` with field in
    ``FUND_ACCESS_FIELDS``. Returns ``(definition, declared)``; when nothing is declared, only the
    transfers issue labels from Turn 5 are used and ``declared`` is False.
    """
    if settings is None:
        from common.config import load_settings

        try:
            settings = load_settings()
        except Exception:
            settings = {}
    raw = ((settings.get("analysis") or {}).get("fund_access")) or {}
    definition: dict[str, dict[str, list[str]]] = {}
    for seg, fields in raw.items():
        if seg not in SEGMENTS or not isinstance(fields, Mapping):
            continue
        clean = {
            fld: [str(v) for v in values]
            for fld, values in fields.items()
            if fld in FUND_ACCESS_FIELDS and values
        }
        if clean:
            definition[seg] = clean
    if definition:
        return definition, True
    return {"transfers_payments": {"issue": list(FUND_ACCESS_ISSUES)}}, False


def fund_access_compare(
    filters: Mapping[str, Any] | None = None,
    definition: Mapping[str, Mapping[str, Sequence[str]]] | None = None,
    min_cell: int = MIN_CELL,
) -> list:
    """Per segment: all complaints, fund-access complaints (segment's own definition), share."""
    branches = [
        {
            "$and": [
                {"$eq": ["$segment", seg]},
                {"$or": [{"$in": [f"${fld}", list(vals)]} for fld, vals in fields.items()]},
            ]
        }
        for seg, fields in (definition or {}).items()
        if fields
    ]
    hit = {"$or": branches} if branches else False
    return [
        {"$match": queries.build_match(filters)},
        {
            "$group": {
                "_id": "$segment",
                "complaints": {"$sum": 1},
                "fund_access": {"$sum": {"$cond": [hit, 1, 0]}},
            }
        },
        {
            "$project": {
                "_id": 0,
                "segment": "$_id",
                "complaints": 1,
                "fund_access": 1,
                "share_pct": {
                    "$round": [
                        {"$multiply": [100, {"$divide": ["$fund_access", "$complaints"]}]},
                        2,
                    ]
                },
                "below_min_cell": {"$lt": ["$fund_access", min_cell]},
            }
        },
        {"$sort": {"segment": 1}},
    ]


# Queries the dashboard may run: the shared catalogue plus two dashboard-only queries.
DASHBOARD_QUERIES = {
    **queries.CATALOGUE,
    "sub_issue_mix": sub_issue_mix,
    "timely_by_year": timely_by_year,
    "fund_access_compare": fund_access_compare,
}


def fetch(db: Any, name: str, filters: Mapping[str, Any] | None = None, **kwargs: Any) -> list:
    """Run one named query (``DASHBOARD_QUERIES``) with the validated filters."""
    if name not in DASHBOARD_QUERIES:
        raise KeyError(f"Unknown query {name!r}")
    pipeline = DASHBOARD_QUERIES[name](dict(filters or {}), **kwargs)
    return _guard(lambda: queries.run(db, pipeline))


def latest_run(db: Any) -> dict[str, Any] | None:
    """Newest ``pipeline_runs`` document (freshness, quality gate, reconciliation)."""
    return _guard(lambda: db[PIPELINE_RUNS].find_one({}, sort=[("finished_at", -1)]))


def recent_runs(db: Any, limit: int = 5) -> list[dict[str, Any]]:
    """The last few ``pipeline_runs`` documents, newest first (history table)."""
    return _guard(lambda: list(db[PIPELINE_RUNS].find({}, sort=[("finished_at", -1)], limit=limit)))


def quality_report(run_id: str | None = None, store: Any = None) -> dict[str, Any]:
    """Spark quality report from MinIO: the run behind the current load, else the newest one.

    ``store`` is any object with ``list_objects(prefix)`` and ``get_bytes(key)`` (the MinIO store
    in the stack, a fake in tests).
    """
    import json

    def read() -> dict[str, Any]:
        backend = store
        if backend is None:
            from ingestion.storage import MinioStore

            backend = MinioStore.from_env()
        keys = [obj.key for obj in backend.list_objects("quality/")]
        wanted = f"quality/run_id={run_id}/quality_report.json" if run_id else None
        key = wanted if wanted in keys else latest_report_key(keys)
        if key is None:
            raise DataUnavailable("No Spark quality report found in MinIO (run processing.job).")
        return json.loads(backend.get_bytes(key))

    try:
        return read()
    except DataUnavailable:
        raise
    except Exception as exc:
        raise DataUnavailable(
            f"The quality report in MinIO could not be read. ({type(exc).__name__})"
        ) from exc


def date_bounds(db: Any) -> tuple[date | None, date | None]:
    """Earliest and latest ``date_received`` in the serving layer."""

    def read() -> tuple[date | None, date | None]:
        rows = list(
            db[COMPLAINTS].aggregate(
                [
                    {
                        "$group": {
                            "_id": None,
                            "low": {"$min": "$date_received"},
                            "high": {"$max": "$date_received"},
                        }
                    }
                ]
            )
        )
        if not rows:
            return None, None
        return _as_date(rows[0].get("low")), _as_date(rows[0].get("high"))

    return _guard(read)


def filter_options(db: Any) -> dict[str, list[str]]:
    """Values offered in each sidebar filter, most frequent first (companies capped)."""

    def read() -> dict[str, list[str]]:
        result: dict[str, list[str]] = {}
        for key, fld in FILTER_FIELDS.items():
            pipeline: list[dict[str, Any]] = [
                {"$match": {fld: {"$nin": [None, ""]}}},
                {"$group": {"_id": f"${fld}", "n": {"$sum": 1}}},
                {"$sort": {"n": -1, "_id": 1}},
            ]
            if key == "company":
                pipeline.append({"$limit": COMPANY_OPTIONS_LIMIT})
            result[key] = [row["_id"] for row in db[COMPLAINTS].aggregate(pipeline)]
        return result

    return _guard(read)


# --------------------------------------------------------------------------- formatting


def _as_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def fmt_count(value: int | None, below_min_cell: bool = False) -> str:
    """Thousands separator; small groups suppressed as "<10" (privacy and noise)."""
    if value is None:
        return "–"
    if value == 0:
        return "0"  # an empty group reveals nothing; only small non-zero counts are hidden
    if below_min_cell or value < MIN_CELL:
        return f"<{MIN_CELL}"
    return f"{value:,}"


def fmt_pct(value: float | None, digits: int = 1) -> str:
    return "–" if value is None else f"{value:.{digits}f} %"


def segment_label(segment: str | None) -> str:
    return SEGMENT_LABELS.get(segment or "", segment or "Unknown")


def by_segment(rows: Sequence[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Rows grouped by segment, in display order (missing segments map to an empty list)."""
    grouped: dict[str, list[dict[str, Any]]] = {s: [] for s in SEGMENTS}
    for row in rows:
        grouped.setdefault(row.get("segment"), []).append(dict(row))
    return grouped


def mask_small_cells(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Copy of rows where small groups lose their exact count and share (shown as "<10")."""
    masked = []
    for row in rows:
        item = dict(row)
        if item.get("below_min_cell") or (item.get("complaints") or 0) < MIN_CELL:
            item["complaints_display"] = f"<{MIN_CELL}"
            item["share_pct"] = None
        else:
            item["complaints_display"] = f"{item.get('complaints', 0):,}"
        masked.append(item)
    return masked
