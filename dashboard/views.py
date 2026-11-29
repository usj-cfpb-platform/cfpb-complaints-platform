"""The dashboard's views, one function per tab.

Each view receives ``q(name, **kwargs) -> rows`` (a cached call of one ``database.queries``
pipeline with the validated filters) so the views stay free of MongoDB details and can be
tested with canned rows.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date, datetime
from typing import Any

from dashboard import data, theme

Query = Callable[..., list[dict[str, Any]]]


def _day(value: Any) -> str:
    if isinstance(value, datetime | date):
        return f"{value:%d %b %Y}"
    return str(value)[:10] if value else "–"


def _short_day(value: Any) -> str:
    """Compact date for metric cards (fits a fifth-width column)."""
    if isinstance(value, datetime | date):
        return f"{value:%d/%m/%Y}"
    return str(value)[:10] if value else "–"


# --------------------------------------------------------------------------- overview


def headline(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Totals per segment and the overall timely rate, computed from counts (never averaged)."""
    per_segment = {r.get("segment"): r for r in rows}
    total = sum(r.get("complaints") or 0 for r in rows)
    yes = sum(r.get("timely_yes") or 0 for r in rows)
    answered = yes + sum(r.get("timely_no") or 0 for r in rows)
    return {
        "total": total,
        "segments": {s: (per_segment.get(s) or {}).get("complaints", 0) for s in data.SEGMENTS},
        "timely_pct": round(100 * yes / answered, 1) if answered else None,
        "timely_missing": sum(r.get("timely_missing_or_invalid") or 0 for r in rows),
    }


def overview(st: Any, q: Query, run: Mapping[str, Any] | None) -> None:
    st.subheader("Overview", anchor=False)
    head = headline(q("timely_rate"))
    if head["total"] == 0:
        st.warning("No complaints match this selection. Widen the period or remove a filter.")
        return

    cols = st.columns(5)
    cols[0].metric("Complaints", data.fmt_count(head["total"]))
    for col, seg in zip(cols[1:3], data.SEGMENTS, strict=True):
        col.metric(data.segment_label(seg), data.fmt_count(head["segments"][seg]))
    cols[3].metric("Timely response", data.fmt_pct(head["timely_pct"]))
    fresh = (run or {}).get("freshness") or {}
    cols[4].metric("Data up to", _short_day(fresh.get("latest_date_received")))

    theme.note(
        st,
        "Timely response = companies that answered on time ÷ (on time + late). "
        f"{head['timely_missing']:,} complaints without a usable answer "
        "are left out of the rate, not counted as late.",
    )
    if run:
        gate = str(run.get("quality_gate") or "–").upper()
        st.caption(
            f"Serving layer refreshed {_day(fresh.get('serving_refreshed_at'))} · "
            f"last ingestion {_day(fresh.get('latest_ingested_at'))} · "
            f"quality gate {gate} · load {run.get('load_run_id', '–')}"
        )
    else:
        st.caption("No pipeline run recorded yet: load MongoDB with `python -m database.load`.")
