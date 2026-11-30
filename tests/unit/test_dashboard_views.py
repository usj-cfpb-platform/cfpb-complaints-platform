"""Unit tests for the pure helpers behind dashboard/views.py."""

from __future__ import annotations

from datetime import date

from dashboard import views


def test_headline_rate_is_pooled_from_counts_not_averaged():
    rows = [
        {"segment": "deposit_accounts", "complaints": 100, "timely_yes": 90, "timely_no": 10},
        {"segment": "transfers_payments", "complaints": 900, "timely_yes": 450, "timely_no": 450},
    ]
    head = views.headline(rows)
    assert head["total"] == 1000
    assert head["segments"] == {"deposit_accounts": 100, "transfers_payments": 900}
    # (90 + 450) / (100 + 900) = 54.0, not the mean of 90 % and 50 % (70 %).
    assert head["timely_pct"] == 54.0


def test_headline_handles_empty_and_missing_segment():
    assert views.headline([])["timely_pct"] is None
    head = views.headline([{"segment": "transfers_payments", "complaints": 3}])
    assert head["segments"]["deposit_accounts"] == 0
    assert head["timely_pct"] is None


def test_trend_rows_flag_partial_edges_and_blank_small_cells():
    rows = [
        {"segment": "deposit_accounts", "year_month": "2026-09", "complaints": 4000},
        {"segment": "deposit_accounts", "year_month": "2026-10", "complaints": 5},
        {"segment": "transfers_payments", "year_month": "2026-11", "complaints": 900},
    ]
    out = views.trend_rows(rows, date(2026, 9, 15), date(2026, 11, 23))
    assert [r["partial"] for r in out] == [True, False, True]
    assert out[0]["segment"] == "Deposit accounts"
    assert out[1]["complaints"] is None and out[1]["shown"] == "<10"
    assert out[2]["complaints"] == 900 and out[2]["month"] == date(2026, 11, 1)


def test_trend_rows_whole_months_are_not_partial():
    rows = [{"segment": "deposit_accounts", "year_month": "2024-02", "complaints": 50}]
    assert views.trend_rows(rows, date(2024, 2, 1), date(2024, 2, 29))[0]["partial"] is False
    assert views.trend_rows(rows, None, None)[0]["partial"] is False


def test_peak_months_ignores_partial_and_blank_months():
    rows = [
        {"segment": "S", "month": date(2024, 1, 1), "complaints": 100, "partial": False},
        {"segment": "S", "month": date(2024, 2, 1), "complaints": 1000, "partial": False},
        {"segment": "S", "month": date(2024, 3, 1), "complaints": 120, "partial": False},
        {"segment": "S", "month": date(2024, 4, 1), "complaints": 5000, "partial": True},
        {"segment": "S", "month": date(2024, 5, 1), "complaints": None, "partial": False},
    ]
    rows += [
        {"segment": "S", "month": date(2023, m, 1), "complaints": 120, "partial": False}
        for m in (1, 2, 3)
    ]
    peak = views.peak_months(rows)["S"]
    assert peak["month"] == date(2024, 2, 1)
    assert peak["times_median"] == 8.3  # 1000 / median 120 over six whole months


def test_peak_months_skips_typical_ratio_for_short_periods():
    rows = [{"segment": "S", "month": date(2025, 1, 1), "complaints": 49743, "partial": False}]
    peak = views.peak_months(rows)["S"]
    assert peak["complaints"] == 49743 and peak["times_median"] is None


def test_issue_summary_top_rest_and_fund_access():
    rows = [
        {"segment": "transfers_payments", "issue": "Fraud or scam", "complaints": 600},
        {
            "segment": "transfers_payments",
            "issue": "Money was not available when promised",
            "complaints": 300,
        },
        {
            "segment": "transfers_payments",
            "issue": "Rare issue",
            "complaints": 4,
            "below_min_cell": True,
        },
        {"segment": "deposit_accounts", "issue": "Managing an account", "complaints": 50},
    ]
    out = views.issue_summary(rows, top=2)
    transfers = out["transfers_payments"]
    assert transfers["total"] == 904 and transfers["rest"] == 4
    assert transfers["fund_access_pct"] == round(100 * 300 / 904, 2)
    assert [r["fund_access"] for r in transfers["top"]] == [False, True]
    deposits = out["deposit_accounts"]
    assert deposits["fund_access_labels_present"] is False and deposits["fund_access_pct"] == 0


def test_state_tiles_cover_states_and_keep_missing_visible():
    rows = [
        {"segment": "deposit_accounts", "state": "CA", "complaints": 500, "share_pct": 50.0},
        {
            "segment": "deposit_accounts",
            "state": "WY",
            "complaints": 3,
            "share_pct": 0.3,
            "below_min_cell": True,
        },
        {"segment": "deposit_accounts", "state": "Missing", "complaints": 400, "share_pct": 40.0},
        {"segment": "deposit_accounts", "state": "GU", "complaints": 97, "share_pct": 9.7},
        {"segment": "transfers_payments", "state": "TX", "complaints": 80, "share_pct": 100.0},
    ]
    geo = views.state_tiles(rows, "deposit_accounts")
    tiles = {t["state"]: t for t in geo["tiles"]}
    assert len(tiles) == len(views.STATE_TILES) == 52
    assert len({(t["row"], t["col"]) for t in geo["tiles"]}) == 52  # no two states overlap
    assert tiles["CA"]["share_pct"] == 50.0
    assert tiles["WY"]["share_pct"] is None and tiles["WY"]["shown"] == "<10"
    assert tiles["TX"]["share_pct"] is None  # other segment does not leak in
    assert geo["missing"] == 400 and geo["other"] == 97
    assert [r["state"] for r in geo["top"]] == ["CA"]


def test_lag_rows_need_enough_valid_lags():
    rows = [
        {
            "segment": "deposit_accounts",
            "lag_valid": 500,
            "lag_median_days": 1,
            "lag_mean_days": 2.4,
            "lag_p90_days": 6,
        },
        {
            "segment": "transfers_payments",
            "lag_valid": 4,
            "lag_median_days": 0,
            "lag_mean_days": 0.5,
            "lag_p90_days": 1,
        },
    ]
    out = views.lag_rows(rows)
    assert {r["segment"] for r in out} == {"Deposit accounts"}
    assert [r["statistic"] for r in out] == ["Median", "Mean", "90th percentile"]


RUN = {
    "load_run_id": "load_x",
    "quality_run_id": "spark_x",
    "quality_gate": "WARN",
    "balanced": True,
    "raw": {
        "raw_rows": 1000,
        "rejected_identity": 5,
        "filtered_out_of_scope": 700,
        "rejected_date": 2,
        "duplicates_removed": 40,
        "filtered_out_after_dedup": 3,
    },
    "curated": {"reported_by_spark": 250, "read_by_loader": 250},
    "mongodb": {"documents_after_load": 250},
    "checks": {"mongo_equals_curated": True},
    "quality_dimensions": {"validity": ["PASS"], "freshness": ["PASS", "WARN"]},
}


def test_funnel_closes_the_reconciliation_equation():
    flow = views.funnel(RUN)
    assert flow["unbalanced_rows"] == 0
    assert flow["steps"][0]["rows"] == 1000 and flow["steps"][1]["rows"] == -5
    assert flow["steps"][-1]["rows"] == 250
    broken = {**RUN, "curated": {"reported_by_spark": 240}}
    assert views.funnel(broken)["unbalanced_rows"] == 10
    assert views.funnel({})["unbalanced_rows"] is None


def test_worst_status_per_dimension():
    assert views._worst(["PASS", "WARN"]) == "WARN"
    assert views._worst(["pass", "fail", "warn"]) == "FAIL"
    assert views._worst([]) == "PASS"


REPORT = {
    "run_id": "spark_x",
    "completeness_by_field": {
        "complaint_id": {"missing": 0, "missing_rate": 0.0, "applicability": "required"},
        "issue": {"missing": 5, "missing_rate": 0.000007, "applicability": "required"},
        "state": {"missing": 20700, "missing_rate": 0.029293, "applicability": "optional"},
        "sub_issue": {
            "missing": 291415,
            "missing_rate": 0.412392,
            "applicability": "not_always_applicable",
        },
        "consumer_disputed": {"missing": 10, "missing_rate": 1.0, "applicability": "not_in_source"},
        "segment": {"missing": 0, "missing_rate": 0.0, "applicability": "optional"},
    },
}


def test_field_coverage_marks_not_applicable_fields_instead_of_missing():
    rows = {r["field"]: r for r in views.field_coverage(REPORT)}
    assert "segment" not in rows  # derived columns are not listed
    assert rows["state"]["missing"] == "20,700" and rows["state"]["missing_pct"] == 2.93
    assert rows["state"]["counted_as_missing"] is True
    sub = rows["sub_issue"]
    assert sub["missing"] == "not applicable" and sub["missing_pct"] is None
    assert sub["rule"] == "Not applicable to every complaint"
    assert sub["filled_pct"] == 58.76
    assert rows["consumer_disputed"]["rule"] == "No longer published by the CFPB"
    assert rows["consumer_disputed"]["counted_as_missing"] is False


def test_field_coverage_without_report_is_empty():
    assert views.field_coverage(None) == []
    assert views.field_coverage({"run_id": "x"}) == []


def _months(segment, first, last, per_month):
    year, month = first
    out = []
    while (year, month) <= last:
        out.append(
            {"segment": segment, "year_month": f"{year}-{month:02d}", "complaints": per_month}
        )
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def test_yearly_change_skips_first_and_partial_years():
    rows = _months("deposit_accounts", (2012, 3), (2015, 11), 100)
    rows += [r | {"complaints": 150} for r in _months("deposit_accounts", (2014, 1), (2014, 12), 0)]
    rows = [r for r in rows if not (r["year_month"].startswith("2014") and r["complaints"] == 100)]
    out = {r["year"]: r for r in views.yearly_rows(rows, date(2012, 3, 1), date(2015, 11, 23))}
    assert out[2012]["partial"] and out[2012]["change_pct"] is None  # first year, starts in March
    assert out[2013]["change_pct"] is None  # previous year 2012 is partial
    assert out[2014]["complaints"] == 1800 and out[2014]["change_pct"] == 50.0  # vs 1200
    assert out[2015]["partial"] and out[2015]["change_pct"] is None  # period ends in November


def test_yearly_change_needs_enough_complaints_and_a_previous_year():
    rows = _months("transfers_payments", (2020, 1), (2021, 12), 0)
    rows[0]["complaints"] = 5  # 2020 total = 5 (< 10)
    rows[12]["complaints"] = 40
    out = {r["year"]: r for r in views.yearly_rows(rows, None, None)}
    assert out[2020]["shown"] == "<10" and out[2020]["change_pct"] is None
    assert out[2021]["change_pct"] is None


def test_yearly_table_labels_partial_years_and_empty_selection():
    rows = _months("deposit_accounts", (2025, 1), (2026, 11), 100)
    table = views._yearly_table(views.yearly_rows(rows, None, date(2026, 11, 23)))
    assert [t["Year"] for t in table] == ["2025", "2026 (partial)"]
    assert table[1]["Deposit accounts · change"] == "–"
    assert table[0]["Transfers and payments"] == "0"
    assert views.yearly_rows([], None, None) == []


def test_fund_access_rows_pending_small_and_normal():
    rows = [
        {
            "segment": "transfers_payments",
            "complaints": 1000,
            "fund_access": 109,
            "share_pct": 10.9,
        },
        {"segment": "deposit_accounts", "complaints": 2000, "fund_access": 4, "share_pct": 0.2},
    ]
    only_transfers = {"transfers_payments": {"issue": ["x"]}}
    out = {r["segment"]: r for r in views.fund_access_rows(rows, only_transfers)}
    assert out["Deposit accounts"]["shown"] == "definition pending"
    assert out["Deposit accounts"]["share_pct"] is None
    assert out["Transfers and payments"]["share_pct"] == 10.9
    both = {**only_transfers, "deposit_accounts": {"sub_issue": ["y"]}}
    out = {r["segment"]: r for r in views.fund_access_rows(rows, both)}
    assert (
        out["Deposit accounts"]["shown"] == "<10" and out["Deposit accounts"]["share_pct"] is None
    )
    assert views.fund_access_rows([], both)[0]["shown"] == "–"  # empty selection
