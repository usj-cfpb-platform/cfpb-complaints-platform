"""Unit tests for the pure helpers behind dashboard/views.py."""

from __future__ import annotations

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
