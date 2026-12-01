"""Streamlit dashboard for option 15: access to deposited and transferred funds (Turn 6).

Run inside the stack with ``docker compose up -d dashboard`` and open http://localhost:8501.
Every number comes from MongoDB through ``dashboard.data`` -> ``database.queries``; this file
only lays out the sidebar and the views.
"""

from __future__ import annotations

import os
from datetime import date
from typing import Any

import streamlit as st

from dashboard import data, theme, views

DISCLAIMER = (
    "Complaint counts reflect complaints submitted to and published by the CFPB. They do not "
    "measure customers, market share, harm or service quality."
)

st.set_page_config(
    page_title="Access to Funds · CFPB Complaints",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)
theme.apply(st)


# --------------------------------------------------------------------------- cached reads


@st.cache_resource(show_spinner=False)
def get_db() -> Any:
    return data.connect(uri=os.environ.get("MONGO_URI"), name=os.environ.get("MONGO_DB"))


@st.cache_data(ttl=600, show_spinner=False)
def load_options(_db: Any) -> dict[str, list[str]]:
    return data.filter_options(_db)


@st.cache_data(ttl=600, show_spinner=False)
def run_query(_db: Any, name: str, filters: dict, **kwargs: Any) -> list[dict[str, Any]]:
    return data.fetch(_db, name, filters, **kwargs)


@st.cache_data(ttl=60, show_spinner=False)
def load_latest_run(_db: Any) -> dict[str, Any] | None:
    return data.latest_run(_db)


@st.cache_data(ttl=60, show_spinner=False)
def load_history(_db: Any) -> list[dict[str, Any]]:
    return data.recent_runs(_db)


@st.cache_data(ttl=600, show_spinner=False)
def load_quality_report(run_id: str | None) -> dict[str, Any]:
    return data.quality_report(run_id)


@st.cache_data(ttl=600, show_spinner=False)
def load_bounds(_db: Any) -> tuple[date | None, date | None]:
    return data.date_bounds(_db)


# --------------------------------------------------------------------------- sidebar


def filter_defaults(low: date | None, high: date | None) -> dict[str, Any]:
    """Starting value of every sidebar widget (all segments, full period, no restriction)."""
    defaults: dict[str, Any] = {f"f_seg_{seg}": True for seg in data.SEGMENTS}
    defaults["f_dates"] = (low, high) if low and high else ()
    defaults.update({f"f_{key}": [] for key in data.FILTER_FIELDS})
    return defaults


def reset_filters(low: date | None, high: date | None) -> None:
    """Button callback: runs before the rerun, so every widget redraws with its default."""
    st.session_state.update(filter_defaults(low, high))


def sidebar(options: dict[str, list[str]], bounds: tuple[date | None, date | None]) -> dict:
    """Collect the raw selection; validation happens in ``data.validate_filters``."""
    sb = st.sidebar
    sb.header("Filters")
    low, high = bounds
    # Defaults live in session state only (a widget given both a value and a key warns).
    for key, value in filter_defaults(low, high).items():
        st.session_state.setdefault(key, value)
    sb.button("Reset filters", use_container_width=True, on_click=reset_filters, args=(low, high))

    sb.subheader("Segment")
    segments = [
        seg for seg in data.SEGMENTS if sb.checkbox(data.segment_label(seg), key=f"f_seg_{seg}")
    ]

    sb.subheader("Period")
    picked = sb.date_input(
        "Date received (from – to)",
        min_value=low,
        max_value=high,
        format="DD/MM/YYYY",
        key="f_dates",
    )
    picked = tuple(picked) if isinstance(picked, list | tuple) else (picked,)
    date_from = picked[0] if len(picked) > 0 else None
    date_to = picked[1] if len(picked) > 1 else None

    sb.subheader("Refine")
    labels = {
        "product": "Product",
        "sub_product": "Sub-product (e.g. checking vs savings)",
        "issue": "Issue",
        "state": "State",
        "channel": "Submission channel",
        "company": f"Company (largest {data.COMPANY_OPTIONS_LIMIT})",
    }
    chosen = {
        key: sb.multiselect(label, options.get(key, []), key=f"f_{key}", placeholder="All")
        for key, label in labels.items()
    }
    sb.caption("Empty list = no restriction. Groups under 10 complaints are shown as “<10”.")
    return {"segment": segments, "date_from": date_from, "date_to": date_to, **chosen}


# --------------------------------------------------------------------------- header


def _fmt_day(value: Any) -> str:
    """dd/mm/yyyy for a date, a datetime or an ISO string; '–' when unknown."""
    if value is None:
        return "–"
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value[:10])
        except ValueError:
            return value[:10]
    return value.strftime("%d/%m/%Y") if hasattr(value, "strftime") else str(value)


def banner_chips(bounds: tuple[date | None, date | None], run: dict | None) -> list:
    """Small facts in the header: period covered, store, last load and reconciliation."""
    low, high = bounds
    chips = [("Period", f"{_fmt_day(low)} – {_fmt_day(high)}"), ("Store", "MongoDB")]
    if run:
        chips.append(("Last load", _fmt_day(run.get("finished_at"))))
        chips.append(("Reconciliation", "balanced" if run.get("balanced") else "check"))
    return chips


def header(chips: list) -> None:
    theme.banner(
        st,
        "Access to Deposited and Transferred Funds",
        "Checking and savings accounts compared with money transfers and digital payments",
        chips,
    )


# --------------------------------------------------------------------------- page


def main() -> None:
    try:
        db = get_db()
        options, bounds = load_options(db), load_bounds(db)
    except data.DataUnavailable as exc:
        get_db.clear()  # retry the connection on the next reload
        header([])
        st.error(str(exc))
        st.info(DISCLAIMER)
        st.stop()

    header(banner_chips(bounds, load_latest_run(db)))

    check = data.validate_filters(sidebar(options, bounds), bounds, options)
    for warning in check.warnings:
        st.warning(warning)
    if not check.ok:
        for error in check.errors:
            st.error(error)
        st.stop()

    theme.note(st, f"Showing: {data.describe_filters(check.filters)}")

    def q(name: str, **kwargs: Any) -> list[dict[str, Any]]:
        return run_query(db, name, check.filters, **kwargs)

    tabs = st.tabs(
        [
            "Overview",
            "Trend",
            "Issues",
            "Geography and channel",
            "Responses and companies",
            "Routing lag",
            "Pipeline health",
        ]
    )
    try:
        with tabs[0]:
            views.overview(st, q, load_latest_run(db))
        with tabs[1]:
            views.trend(st, q, check.filters, bounds)
        with tabs[2]:
            views.issues(st, q)
        with tabs[3]:
            views.geography(st, q)
        with tabs[4]:
            views.responses(st, q)
        with tabs[5]:
            views.routing_lag(st, q)
        with tabs[6]:
            views.pipeline_health(st, load_latest_run(db), load_history(db), load_quality_report)
    except data.DataUnavailable as exc:
        get_db.clear()
        st.error(str(exc))

    st.info(DISCLAIMER)


main()
