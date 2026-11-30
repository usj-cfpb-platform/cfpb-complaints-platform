"""Dashboard against a real MongoDB (CI service container, or your local compose).

Loads a small known set of complaints into a throwaway database, then checks that every query
the dashboard uses runs on the real server and that the page renders the expected totals.
Skipped unless pymongo and streamlit are installed and MONGO_URI points to a reachable server.
"""

from __future__ import annotations

import os
import secrets
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

pymongo = pytest.importorskip("pymongo")
pytest.importorskip("streamlit")

from dashboard import data, views  # noqa: E402
from database import queries, schema  # noqa: E402
from database.documents import to_document  # noqa: E402
from database.load import upsert_documents  # noqa: E402

NOW = datetime(2026, 11, 23, tzinfo=UTC)
APP = str(Path(__file__).resolve().parents[2] / "dashboard" / "app.py")
DEPOSITS, TRANSFERS = 60, 40


def _doc(i: int, segment: str) -> dict:
    product = (
        "Checking or savings account"
        if segment == "deposit_accounts"
        else "Money transfer, virtual currency, or money service"
    )
    return to_document(
        {
            "complaint_id": f"{segment[:1]}{1000 + i}",
            "date_received": date(2024, 1 + i % 12, 1 + i % 27),
            "date_sent_to_company": date(2024, 1 + i % 12, 1 + i % 27),
            "product": product,
            "issue": f"Issue {i % 3}",
            "sub_issue": [f"Sub {i % 2}", None][i % 4 == 3],
            "state": ["CA", "NY", None][i % 3],
            "submitted_via": "Web",
            "company": f"Company {i % 2}",
            "company_response": "Closed with explanation",
            "timely": [True, True, False, None][i % 4],
            "routing_lag_days": i % 5,
            "routing_lag_status": "ok",
            "option": 15,
            "segment": segment,
            "year": 2024,
            "month": 1 + i % 12,
            "year_month": f"2024-{1 + i % 12:02d}",
            "record_hash": f"v1-{segment}-{i}",
            "source": "full_load",
            "source_run_id": "full_test",
            "ingested_at": datetime(2026, 11, 22),
        },
        "load_test",
        NOW,
    )


@pytest.fixture()
def loaded():
    uri = os.environ.get("MONGO_URI")
    if not uri:
        pytest.skip("MONGO_URI not set")
    client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=2000, tz_aware=True)
    try:
        client.admin.command("ping")
    except pymongo.errors.PyMongoError:
        pytest.skip("MongoDB not reachable")
    name = f"cfpb_dash_{secrets.token_hex(4)}"
    db = client[name]
    schema.ensure_complaints(db)
    docs = [_doc(i, "deposit_accounts") for i in range(DEPOSITS)]
    docs += [_doc(i, "transfers_payments") for i in range(TRANSFERS)]
    upsert_documents(db, iter(docs))
    db[schema.PIPELINE_RUNS].insert_one(
        {
            "load_run_id": "load_test",
            "quality_gate": "PASS",
            "balanced": True,
            "finished_at": NOW,
            "raw": {"raw_rows": DEPOSITS + TRANSFERS},
            "curated": {"reported_by_spark": DEPOSITS + TRANSFERS},
            "mongodb": {"documents_after_load": DEPOSITS + TRANSFERS},
            "checks": {"mongo_equals_curated": True},
            "freshness": {"latest_date_received": NOW},
        }
    )
    yield uri, name, db
    client.drop_database(name)


def test_every_dashboard_query_runs_on_mongodb(loaded):
    _uri, _name, db = loaded
    for name in queries.CATALOGUE:
        rows = data.fetch(db, name, {})
        assert rows, f"{name} returned nothing"
    subs = data.fetch(db, "sub_issue_mix", {}, issue="Issue 0")
    assert {r["segment"] for r in subs} == {"deposit_accounts", "transfers_payments"}
    for seg in ("deposit_accounts", "transfers_payments"):
        assert sum(r["share_pct"] for r in subs if r["segment"] == seg) == pytest.approx(100, 0.1)
    definition = {
        "deposit_accounts": {"sub_issue": ["Sub 0"]},
        "transfers_payments": {"issue": ["Issue 1"]},
    }
    fund = {
        r["segment"]: r for r in data.fetch(db, "fund_access_compare", {}, definition=definition)
    }
    deposits_hit = sum(1 for i in range(DEPOSITS) if i % 4 != 3 and i % 2 == 0)
    transfers_hit = sum(1 for i in range(TRANSFERS) if i % 3 == 1)
    assert fund["deposit_accounts"]["fund_access"] == deposits_hit
    assert fund["transfers_payments"]["fund_access"] == transfers_hit
    assert fund["transfers_payments"]["share_pct"] == round(100 * transfers_hit / TRANSFERS, 2)
    yearly = data.fetch(db, "timely_by_year", {})
    assert {(r["segment"], r["year"]) for r in yearly} == {
        ("deposit_accounts", 2024),
        ("transfers_payments", 2024),
    }
    head = views.headline(data.fetch(db, "timely_rate", {}))
    assert head["total"] == DEPOSITS + TRANSFERS
    assert head["segments"] == {"deposit_accounts": DEPOSITS, "transfers_payments": TRANSFERS}


def test_filters_and_helpers_against_real_data(loaded):
    _uri, _name, db = loaded
    low, high = data.date_bounds(db)
    assert low.year == 2024 and high.year == 2024
    options = data.filter_options(db)
    assert set(options["state"]) == {"CA", "NY"}  # missing state is not offered as a filter
    check = data.validate_filters({"segment": ["transfers_payments"]}, (low, high), options)
    rows = data.fetch(db, "timely_rate", check.filters)
    assert [r["segment"] for r in rows] == ["transfers_payments"]
    assert data.latest_run(db)["load_run_id"] == "load_test"


def test_page_renders_real_totals(loaded, monkeypatch):
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    uri, name, _db = loaded
    monkeypatch.setenv("MONGO_URI", uri)
    monkeypatch.setenv("MONGO_DB", name)
    st.cache_data.clear()
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert not at.error
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Complaints"] == f"{DEPOSITS + TRANSFERS:,}"
    assert metrics["Deposit accounts"] == f"{DEPOSITS:,}"
    assert metrics["Reconciliation"] == "Balanced"
