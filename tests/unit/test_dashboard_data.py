"""Unit tests for dashboard/data.py (no MongoDB, no Streamlit: a fake database stands in)."""

from __future__ import annotations

from datetime import date, datetime

import pytest

from dashboard import data


class FakeCollection:
    def __init__(self, rows=None, one=None, fail=False):
        self.rows, self.one, self.fail = rows or [], one, fail
        self.pipelines = []

    def aggregate(self, pipeline, **_kwargs):
        if self.fail:
            raise ConnectionError("server gone")
        self.pipelines.append(pipeline)
        return iter(self.rows)

    def find_one(self, *_args, **_kwargs):
        if self.fail:
            raise ConnectionError("server gone")
        return self.one


class FakeDB(dict):
    def __missing__(self, key):
        self[key] = FakeCollection()
        return self[key]


BOUNDS = (date(2011, 12, 1), date(2026, 11, 24))


# ------------------------------------------------------------------ validate_filters


def test_valid_selection_passes_through():
    check = data.validate_filters(
        {"date_from": date(2024, 1, 1), "date_to": date(2024, 6, 30), "state": ["CA"]},
        BOUNDS,
        {"state": ["CA", "NY"]},
    )
    assert check.ok
    assert check.filters == {
        "date_from": date(2024, 1, 1),
        "date_to": date(2024, 6, 30),
        "state": ["CA"],
    }


def test_reversed_date_range_is_an_error():
    check = data.validate_filters({"date_from": date(2025, 5, 1), "date_to": date(2024, 1, 1)})
    assert not check.ok
    assert "after the end date" in check.errors[0]


def test_dates_outside_data_are_clipped_with_warning():
    check = data.validate_filters(
        {"date_from": date(2000, 1, 1), "date_to": date(2030, 1, 1)}, BOUNDS
    )
    assert check.ok
    assert check.filters["date_from"] == BOUNDS[0]
    assert check.filters["date_to"] == BOUNDS[1]
    assert len(check.warnings) == 2


def test_period_entirely_outside_data_is_an_error():
    check = data.validate_filters(
        {"date_from": date(2001, 1, 1), "date_to": date(2002, 1, 1)}, BOUNDS
    )
    assert not check.ok


def test_datetime_inputs_are_normalised_to_dates():
    check = data.validate_filters({"date_from": datetime(2024, 3, 1, 12, 0)})
    assert check.filters["date_from"] == date(2024, 3, 1)


def test_empty_segment_selection_is_an_error_not_all():
    check = data.validate_filters({"segment": []})
    assert not check.ok
    assert "segment" in check.errors[0].lower()


def test_both_segments_means_no_segment_filter():
    check = data.validate_filters({"segment": list(data.SEGMENTS)})
    assert check.ok and "segment" not in check.filters


def test_one_segment_is_kept():
    check = data.validate_filters({"segment": ["deposit_accounts"]})
    assert check.filters["segment"] == ["deposit_accounts"]


def test_unknown_category_is_dropped_with_warning():
    check = data.validate_filters({"state": ["CA", "ZZ"]}, options={"state": ["CA", "NY"]})
    assert check.ok
    assert check.filters["state"] == ["CA"]
    assert "ZZ" in check.warnings[0]


def test_only_unknown_categories_is_an_error():
    check = data.validate_filters({"company": ["Nope Bank"]}, options={"company": ["A", "B"]})
    assert not check.ok
    assert "company" not in check.filters


def test_blank_values_are_ignored():
    check = data.validate_filters({"issue": ["", None]})
    assert check.ok and check.filters == {}


def test_describe_filters():
    assert data.describe_filters({}) == "All option 15 complaints"
    text = data.describe_filters(
        {
            "date_from": date(2024, 1, 1),
            "segment": ["deposit_accounts"],
            "state": ["CA", "NY", "TX"],
        }
    )
    assert "01 Jan 2024 to latest" in text
    assert "Deposit accounts" in text
    assert "state: CA, NY +1" in text


# ------------------------------------------------------------------ reads


def test_fetch_runs_catalogue_query_with_filters():
    db = FakeDB()
    db["complaints"] = FakeCollection(rows=[{"segment": "deposit_accounts", "complaints": 5}])
    rows = data.fetch(db, "timely_rate", {"state": ["CA"]})
    assert rows == [{"segment": "deposit_accounts", "complaints": 5}]
    first_stage = db["complaints"].pipelines[0][0]
    assert first_stage["$match"]["state"] == "CA"


def test_fetch_unknown_query_raises_key_error():
    with pytest.raises(KeyError):
        data.fetch(FakeDB(), "does_not_exist")


def test_database_failure_becomes_data_unavailable():
    db = FakeDB()
    db["complaints"] = FakeCollection(fail=True)
    with pytest.raises(data.DataUnavailable):
        data.fetch(db, "monthly_trend", {})
    with pytest.raises(data.DataUnavailable):
        data.filter_options(db)
    db["pipeline_runs"] = FakeCollection(fail=True)
    with pytest.raises(data.DataUnavailable):
        data.latest_run(db)


def test_connect_without_server_is_data_unavailable():
    with pytest.raises(data.DataUnavailable):
        data.connect(uri="mongodb://127.0.0.1:1/", timeout_ms=50)


def test_latest_run_and_date_bounds():
    db = FakeDB()
    db["pipeline_runs"] = FakeCollection(one={"run_id": "load_x", "balanced": True})
    assert data.latest_run(db)["run_id"] == "load_x"
    db["complaints"] = FakeCollection(
        rows=[{"_id": None, "low": datetime(2011, 12, 1), "high": "2026-11-24"}]
    )
    assert data.date_bounds(db) == BOUNDS
    db["complaints"] = FakeCollection(rows=[])
    assert data.date_bounds(db) == (None, None)


def test_filter_options_caps_companies():
    db = FakeDB()
    db["complaints"] = FakeCollection(rows=[{"_id": "A", "n": 3}, {"_id": "B", "n": 1}])
    options = data.filter_options(db)
    assert set(options) == set(data.FILTER_FIELDS)
    assert options["state"] == ["A", "B"]
    company_pipeline = db["complaints"].pipelines[list(data.FILTER_FIELDS).index("company")]
    assert {"$limit": data.COMPANY_OPTIONS_LIMIT} in company_pipeline


# ------------------------------------------------------------------ formatting


def test_fmt_count_suppresses_small_cells():
    assert data.fmt_count(706644) == "706,644"
    assert data.fmt_count(7) == "<10"
    assert data.fmt_count(500, below_min_cell=True) == "<10"
    assert data.fmt_count(None) == "–"
    assert data.fmt_count(0) == "0"


def test_fmt_pct_and_labels():
    assert data.fmt_pct(97.456) == "97.5 %"
    assert data.fmt_pct(None) == "–"
    assert data.segment_label("transfers_payments") == "Transfers and payments"
    assert data.segment_label(None) == "Unknown"


def test_by_segment_keeps_display_order():
    grouped = data.by_segment([{"segment": "transfers_payments", "complaints": 1}])
    assert list(grouped)[:2] == list(data.SEGMENTS)
    assert grouped["deposit_accounts"] == []


def test_mask_small_cells():
    rows = data.mask_small_cells(
        [
            {"label": "A", "complaints": 1200, "share_pct": 60.0, "below_min_cell": False},
            {"label": "B", "complaints": 4, "share_pct": 0.2, "below_min_cell": True},
        ]
    )
    assert rows[0]["complaints_display"] == "1,200" and rows[0]["share_pct"] == 60.0
    assert rows[1]["complaints_display"] == "<10" and rows[1]["share_pct"] is None


def test_sub_issue_query_is_scoped_to_one_issue_and_shared_filters():
    db = FakeDB()
    db["complaints"] = FakeCollection(rows=[{"segment": "transfers_payments", "sub_issue": "X"}])
    data.fetch(db, "sub_issue_mix", {"state": ["CA"]}, issue="Fraud or scam")
    match = db["complaints"].pipelines[0][0]["$match"]
    assert match == {"state": "CA", "issue": "Fraud or scam"}
    stages = [next(iter(stage)) for stage in db["complaints"].pipelines[0]]
    assert stages == ["$match", "$group", "$project", "$setWindowFields", "$addFields", "$sort"]


def test_timely_by_year_groups_segment_and_year():
    db = FakeDB()
    data.fetch(db, "timely_by_year", {"segment": ["deposit_accounts"]})
    pipeline = db["complaints"].pipelines[0]
    assert pipeline[0]["$match"] == {"segment": "deposit_accounts"}
    assert pipeline[1]["$group"]["_id"] == {"segment": "$segment", "year": "$year"}


class FakeStore:
    def __init__(self, reports):
        self.reports = reports

    def list_objects(self, prefix):
        from types import SimpleNamespace

        return [SimpleNamespace(key=k) for k in self.reports if k.startswith(prefix)]

    def get_bytes(self, key):
        import json

        return json.dumps(self.reports[key]).encode()


def test_quality_report_prefers_the_loaded_run_then_newest():
    store = FakeStore(
        {
            "quality/run_id=spark_20261124T000000Z_aaaaaa/quality_report.json": {"run_id": "old"},
            "quality/run_id=spark_20261129T000000Z_bbbbbb/quality_report.json": {"run_id": "new"},
        }
    )
    assert data.quality_report("spark_20261124T000000Z_aaaaaa", store)["run_id"] == "old"
    assert data.quality_report(None, store)["run_id"] == "new"
    assert data.quality_report("spark_unknown", store)["run_id"] == "new"


def test_quality_report_missing_or_unreachable_is_data_unavailable():
    with pytest.raises(data.DataUnavailable):
        data.quality_report(None, FakeStore({}))

    class Broken:
        def list_objects(self, prefix):
            raise ConnectionError("minio down")

    with pytest.raises(data.DataUnavailable):
        data.quality_report(None, Broken())


def test_fund_access_definition_from_settings_and_fallback():
    settings = {
        "analysis": {
            "fund_access": {
                "deposit_accounts": {"sub_issue": ["Funds not handled or disbursed as instructed"]},
                "transfers_payments": {"issue": ["Money was not available when promised"]},
                "unknown_segment": {"issue": ["x"]},
                "deposit_typo": None,
            }
        }
    }
    definition, declared = data.fund_access_definition(settings)
    assert declared is True
    assert set(definition) == {"deposit_accounts", "transfers_payments"}
    assert definition["deposit_accounts"] == {
        "sub_issue": ["Funds not handled or disbursed as instructed"]
    }
    fallback, declared = data.fund_access_definition({})
    assert declared is False
    assert fallback == {"transfers_payments": {"issue": list(data.FUND_ACCESS_ISSUES)}}


def test_fund_access_query_uses_each_segments_own_definition():
    db = FakeDB()
    definition = {
        "deposit_accounts": {"sub_issue": ["A"]},
        "transfers_payments": {"issue": ["B", "C"]},
    }
    data.fetch(db, "fund_access_compare", {"state": ["CA"]}, definition=definition)
    pipeline = db["complaints"].pipelines[0]
    assert pipeline[0]["$match"] == {"state": "CA"}
    hit = pipeline[1]["$group"]["fund_access"]["$sum"]["$cond"][0]["$or"]
    assert hit[0] == {
        "$and": [
            {"$eq": ["$segment", "deposit_accounts"]},
            {"$or": [{"$in": ["$sub_issue", ["A"]]}]},
        ]
    }
    assert hit[1]["$and"][1] == {"$or": [{"$in": ["$issue", ["B", "C"]]}]}


def test_sub_product_filter_reaches_the_query():
    check = data.validate_filters(
        {"sub_product": ["Checking account"]}, options={"sub_product": ["Checking account"]}
    )
    db = FakeDB()
    data.fetch(db, "issue_mix", check.filters)
    assert db["complaints"].pipelines[0][0]["$match"] == {"sub_product": "Checking account"}
