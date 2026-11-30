"""Whole-app tests for the Streamlit dashboard (Streamlit's AppTest, no browser, no MongoDB).

The data layer is replaced by canned rows, so these tests check the page itself: it renders
every tab, refuses invalid selections with a message, and survives a database outage.
Skipped when Streamlit is not installed.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path
from unittest import mock

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from dashboard import data  # noqa: E402

APP = str(Path(__file__).resolve().parents[2] / "dashboard" / "app.py")
BOUNDS = (date(2012, 3, 1), date(2026, 11, 23))
OPTIONS = {key: ["A", "B"] for key in data.FILTER_FIELDS}
TABS = [
    "Overview",
    "Trend",
    "Issues",
    "Geography and channel",
    "Responses and companies",
    "Routing lag",
    "Pipeline health",
]
RUN = {
    "load_run_id": "load_test",
    "quality_run_id": "spark_test",
    "quality_gate": "WARN",
    "balanced": True,
    "finished_at": datetime(2026, 11, 29, tzinfo=UTC),
    "raw": {"raw_rows": 120, "filtered_out_of_scope": 20},
    "curated": {"reported_by_spark": 100, "read_by_loader": 100},
    "mongodb": {"documents_after_load": 100},
    "checks": {"mongo_equals_curated": True},
    "freshness": {"latest_date_received": datetime(2026, 11, 23, tzinfo=UTC)},
}


QUALITY_REPORT = {
    "run_id": "spark_test",
    "completeness_by_field": {
        "state": {"missing": 3, "missing_rate": 0.03, "applicability": "optional"},
        "sub_issue": {"missing": 40, "missing_rate": 0.4, "applicability": "not_always_applicable"},
    },
}


def _rows(name: str, _filters: dict, **_kwargs) -> list[dict]:
    segs = data.SEGMENTS
    if name == "timely_rate":
        return [
            {"segment": s, "complaints": 50, "timely_yes": 45, "timely_no": 5, "timely_pct": 90.0}
            for s in segs
        ]
    if name == "monthly_trend":
        return [
            {"segment": s, "year_month": f"2026-{m:02d}", "complaints": 10 + m}
            for s in segs
            for m in range(1, 12)
        ]
    if name == "timely_by_year":
        return [
            {"segment": s, "year": y, "timely_pct": 97.0 + y % 3, "answered": 40}
            for s in segs
            for y in (2024, 2025, 2026)
        ]
    if name == "fund_access_compare":
        return [
            {"segment": s, "complaints": 50, "fund_access": 12, "share_pct": 24.0} for s in segs
        ]
    if name == "routing_lag_summary":
        return [
            {
                "segment": s,
                "complaints": 50,
                "lag_valid": 50,
                "lag_negative": 0,
                "lag_missing_or_invalid": 0,
                "lag_mean_days": 1.5,
                "lag_median_days": 1,
                "lag_p90_days": 4,
            }
            for s in segs
        ]
    field = {
        "sub_issue_mix": "sub_issue",
        "issue_mix": "issue",
        "state_distribution": "state",
        "channel_mix": "channel",
        "company_response_mix": "company_response",
        "top_companies": "company",
    }[name]
    values = {"state": ["CA", "TX"]}.get(field, ["Label one", "Label two"])
    return [
        {"segment": s, field: v, "complaints": 25, "share_pct": 50.0, "rank": i + 1}
        for s in segs
        for i, v in enumerate(values)
    ]


@pytest.fixture()
def app():
    import streamlit as st

    st.cache_data.clear()
    st.cache_resource.clear()
    with (
        mock.patch.object(data, "connect", return_value=object()),
        mock.patch.object(data, "filter_options", return_value=OPTIONS),
        mock.patch.object(data, "date_bounds", return_value=BOUNDS),
        mock.patch.object(data, "fetch", side_effect=lambda _db, n, f, **k: _rows(n, f, **k)),
        mock.patch.object(data, "latest_run", return_value=RUN),
        mock.patch.object(data, "recent_runs", return_value=[RUN]),
        mock.patch.object(data, "quality_report", return_value=QUALITY_REPORT),
    ):
        yield AppTest.from_file(APP, default_timeout=60)


def test_every_tab_renders_without_error(app):
    at = app.run()
    assert not at.exception
    assert [t.label for t in at.tabs] == TABS
    assert not at.error
    labels = [m.label for m in at.metric]
    assert len(labels) == len(set(labels)), "two cards share a label"
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Complaints"] == "100"
    assert metrics["Fund access · Transfers and payments"] == "24.0 %"
    assert metrics["Reconciliation"] == "Balanced"
    assert any("do not measure customers" in i.value for i in at.info)  # disclaimer shown
    coverage = next(df.value for df in at.dataframe if "rule" in df.value.columns)
    assert list(coverage["field"]) == ["sub_issue", "state"]
    assert coverage.set_index("field").loc["sub_issue", "missing"] == "not applicable"
    assert coverage.set_index("field").loc["sub_issue", "missing_pct"] == "–"
    assert coverage.set_index("field").loc["state", "missing_pct"] == "3.00"


def test_empty_segment_selection_is_refused(app):
    at = app.run()
    for box in at.sidebar.checkbox:
        box.uncheck()
    at.run()
    assert not at.exception
    assert [e.value for e in at.error] == ["Select at least one segment."]
    assert not at.tabs  # no chart is drawn from an empty selection


def test_reset_restores_defaults(app):
    at = app.run()
    at.sidebar.checkbox[0].uncheck()
    at.sidebar.multiselect[0].select("A")
    at.run()
    at.sidebar.button[0].click().run()
    assert at.sidebar.checkbox[0].value is True
    assert at.sidebar.multiselect[0].value == []
    assert at.sidebar.date_input[0].value == BOUNDS
    assert not at.exception


def test_database_down_shows_message_not_traceback():
    import streamlit as st

    st.cache_data.clear()
    st.cache_resource.clear()
    with mock.patch.dict("os.environ", {"MONGO_URI": "mongodb://127.0.0.1:1/"}):
        at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any("not reachable" in e.value for e in at.error)


def test_query_failure_mid_page_is_reported(app):
    with mock.patch.object(data, "fetch", side_effect=data.DataUnavailable("db went away")):
        at = app.run()
    assert not at.exception
    assert any("db went away" in e.value for e in at.error)
