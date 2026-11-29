"""The dashboard's views, one function per tab.

Each view receives ``q(name, **kwargs) -> rows`` (a cached call of one ``database.queries``
pipeline with the validated filters) so the views stay free of MongoDB details and can be
tested with canned rows.
"""

from __future__ import annotations

import calendar
from collections.abc import Callable, Mapping
from datetime import date, datetime
from typing import Any

from dashboard import data, theme

Query = Callable[..., list[dict[str, Any]]]
LOG_TICKS = [10, 100, 1_000, 10_000, 100_000, 1_000_000]  # one grid line per power of ten
TOP_ISSUES = 10
SHORT_PERIOD_MONTHS = 12  # below this, months are drawn as dots (a single month has no line)
MIN_MONTHS_FOR_TYPICAL = 6  # "× a typical month" needs enough months to have a typical one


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
    cols[4].metric("Latest data", _short_day(fresh.get("latest_date_received")))

    theme.note(
        st,
        "Timely response = companies that answered on time ÷ (on time + late). "
        + (
            f"{head['timely_missing']:,} complaints without a usable answer are left out of "
            "the rate, not counted as late."
            if head["timely_missing"]
            else "Every complaint in this selection has a usable answer."
        ),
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


# --------------------------------------------------------------------------- monthly trend


def _month_start(value: str) -> date:
    return date.fromisoformat(f"{value}-01")


def trend_rows(
    rows: list[Mapping[str, Any]], period_start: date | None, period_end: date | None
) -> list[dict[str, Any]]:
    """Chart rows: one per segment and month, small cells blanked, partial months flagged.

    A month is partial when the selected period starts after its first day or ends before its
    last day (for example the current month, still being published). Partial months are drawn
    but marked, so a drop at the edge is not read as a real decline.
    """
    out = []
    for row in rows:
        month = _month_start(row["year_month"])
        last_day = month.replace(day=calendar.monthrange(month.year, month.month)[1])
        partial = bool(
            (period_start and period_start > month and period_start <= last_day)
            or (period_end and period_end < last_day and period_end >= month)
        )
        small = bool(row.get("below_min_cell")) or (row.get("complaints") or 0) < data.MIN_CELL
        out.append(
            {
                "month": month,
                "segment": data.segment_label(row.get("segment")),
                "complaints": None if small else row.get("complaints"),
                "shown": data.fmt_count(row.get("complaints"), small),
                "partial": partial,
            }
        )
    return out


def peak_months(rows: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Busiest month per segment label, with its ratio to that segment's median month."""
    by_seg: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        if row.get("complaints") is not None and not row.get("partial"):
            by_seg.setdefault(row["segment"], []).append(row)
    peaks = {}
    for seg, items in by_seg.items():
        counts = sorted(r["complaints"] for r in items)
        median = counts[len(counts) // 2]
        top = max(items, key=lambda r: r["complaints"])
        enough = len(counts) >= MIN_MONTHS_FOR_TYPICAL
        peaks[seg] = {
            "month": top["month"],
            "complaints": top["complaints"],
            "times_median": round(top["complaints"] / median, 1) if median and enough else None,
        }
    return peaks


def trend(st: Any, q: Query, filters: Mapping[str, Any], bounds: tuple) -> None:
    import altair as alt
    import pandas as pd

    st.subheader("Monthly trend", anchor=False)
    starts = [d for d in (filters.get("date_from"), bounds[0]) if d]
    start = max(starts) if starts else None
    ends = [d for d in (filters.get("date_to"), bounds[1]) if d]
    end = min(ends) if ends else None
    rows = trend_rows(q("monthly_trend"), start, end)
    if not rows:
        st.warning("No complaints match this selection.")
        return

    scale = st.radio(
        "Vertical scale",
        ["Linear", "Log"],
        horizontal=True,
        key="trend_scale",
        help="Log scale keeps ordinary months readable next to an exceptional spike.",
    )
    frame = pd.DataFrame(rows)
    frame["month"] = pd.to_datetime(frame["month"])  # Vega-Lite needs timestamps, not dates
    color = alt.Color("segment:N", scale=theme.segment_scale(alt), title=None)
    tooltip = [
        alt.Tooltip("segment:N", title="Segment"),
        alt.Tooltip("month:T", title="Month", format="%b %Y"),
        alt.Tooltip("shown:N", title="Complaints"),
        alt.Tooltip("partial:N", title="Partial month"),
    ]
    base = alt.Chart(frame).encode(
        x=alt.X("month:T", title=None, axis=alt.Axis(format="%Y", tickCount="year", grid=False)),
        y=alt.Y(
            "complaints:Q",
            title="Complaints per month" + (" (log scale)" if scale == "Log" else ""),
            scale=alt.Scale(type="log") if scale == "Log" else alt.Scale(zero=True),
            axis=alt.Axis(values=LOG_TICKS) if scale == "Log" else alt.Axis(),
        ),
        color=color,
    )
    lines = base.mark_line(strokeWidth=2).encode(tooltip=tooltip)
    few_months = frame["month"].nunique() <= SHORT_PERIOD_MONTHS
    hover = base.mark_point(
        size=60 if few_months else 40, opacity=1 if few_months else 0, filled=True
    ).encode(tooltip=tooltip)
    edges = (
        base.transform_filter("datum.partial")
        .mark_point(size=110, filled=False, strokeWidth=2)
        .encode(tooltip=tooltip)
    )
    st.altair_chart(theme.style_chart(lines + hover + edges), use_container_width=True, theme=None)

    partial = sorted({r["month"] for r in rows if r["partial"]})
    blanked = sum(1 for r in rows if r["complaints"] is None)
    notes = ["Counts by month the CFPB received the complaint."]
    if partial:
        months = ", ".join(f"{m:%b %Y}" for m in partial)
        notes.append(
            f"Ringed points are partial months ({months}): fewer days, not fewer problems."
        )
    if blanked:
        notes.append(
            f"{blanked} month(s) with fewer than {data.MIN_CELL} complaints are left blank."
        )
    theme.note(st, " ".join(notes))
    peaks = peak_months(rows)
    if peaks:
        lines_text = [
            f"<b>{seg}</b>: {p['month']:%B %Y}, {p['complaints']:,} complaints"
            + (f" ({p['times_median']}× a typical month)" if p["times_median"] else "")
            for seg, p in peaks.items()
        ]
        theme.note(st, "Busiest month in this selection · " + " · ".join(lines_text))

    with st.expander("Data behind this chart"):
        table = frame[["month", "segment", "shown", "partial"]].rename(
            columns={
                "month": "Month",
                "segment": "Segment",
                "shown": "Complaints",
                "partial": "Partial month",
            }
        )
        st.dataframe(
            table,
            hide_index=True,
            use_container_width=True,
            column_config={"Month": st.column_config.DateColumn(format="MMM YYYY")},
        )
        st.download_button(
            "Download CSV",
            table.to_csv(index=False).encode("utf-8"),
            file_name="monthly_trend.csv",
            mime="text/csv",
        )


# --------------------------------------------------------------------------- issues


def issue_summary(rows: list[Mapping[str, Any]], top: int = TOP_ISSUES) -> dict[str, Any]:
    """Per segment: the top issues (small cells masked), the rest folded, fund-access share."""
    out: dict[str, Any] = {}
    for seg, items in data.by_segment(rows).items():
        if seg not in data.SEGMENTS:
            continue
        items = sorted(items, key=lambda r: r.get("complaints") or 0, reverse=True)
        total = sum(r.get("complaints") or 0 for r in items)
        fund = sum(
            r.get("complaints") or 0 for r in items if r.get("issue") in data.FUND_ACCESS_ISSUES
        )
        shown = data.mask_small_cells(items[:top])
        for row in shown:
            row["fund_access"] = row.get("issue") in data.FUND_ACCESS_ISSUES
        out[seg] = {
            "total": total,
            "issues": len(items),
            "top": shown,
            "rest": total - sum(r.get("complaints") or 0 for r in items[:top]),
            "fund_access_complaints": fund,
            "fund_access_pct": round(100 * fund / total, 2) if total else None,
            "fund_access_labels_present": any(
                r.get("issue") in data.FUND_ACCESS_ISSUES for r in items
            ),
        }
    return out


def issues(st: Any, q: Query) -> None:
    import altair as alt
    import pandas as pd

    st.subheader("What people complain about", anchor=False)
    rows = q("issue_mix")
    summary = issue_summary(rows)
    if not any(s["total"] for s in summary.values()):
        st.warning("No complaints match this selection.")
        return

    cols = st.columns(len(data.SEGMENTS))
    for col, seg in zip(cols, data.SEGMENTS, strict=True):
        info = summary.get(seg) or {}
        if not info.get("total"):
            col.metric(f"Fund-access share · {data.segment_label(seg)}", "–")
        elif info["fund_access_labels_present"]:
            col.metric(
                f"Fund-access share · {data.segment_label(seg)}",
                data.fmt_pct(info["fund_access_pct"]),
                help="Complaints labelled “Money was not available when promised” or "
                "“Trouble accessing funds in your mobile or digital wallet”, "
                "as a share of the segment.",
            )
        else:
            col.metric(f"Fund-access share · {data.segment_label(seg)}", "No label")
    theme.note(
        st,
        "Fund-access problems are highlighted in coral. Only the transfers product has issue "
        "labels for them; on deposit accounts such problems sit inside broader labels such as "
        "“Managing an account” (sub-issues not analysed), so the two segments cannot be ranked "
        "on fund access. The two products also use different CFPB issue lists.",
    )

    top_share = max(
        (r.get("share_pct") or 0 for s in summary.values() for r in s.get("top", [])), default=0
    )
    for seg in data.SEGMENTS:
        info = summary.get(seg) or {}
        if not info.get("total"):
            continue
        st.markdown(
            f"#### {data.segment_label(seg)} · {info['total']:,} complaints, "
            f"{info['issues']} issue labels"
        )
        frame = pd.DataFrame([r for r in info["top"] if r.get("share_pct") is not None])
        if frame.empty:
            st.caption("Every issue here has fewer than 10 complaints.")
            continue
        bars = (
            alt.Chart(frame)
            .mark_bar(cornerRadiusEnd=2, height={"band": 0.7})
            .encode(
                y=alt.Y("issue:N", sort="-x", title=None, axis=alt.Axis(labelLimit=380)),
                x=alt.X(
                    "share_pct:Q",
                    title="Share of the segment's complaints (%)",
                    scale=alt.Scale(domain=[0, max(5, top_share * 1.05)]),
                ),
                color=alt.condition(
                    "datum.fund_access",
                    alt.value(theme.ALERT),
                    alt.value(theme.SEGMENT_COLORS[seg]),
                ),
                tooltip=[
                    alt.Tooltip("issue:N", title="Issue"),
                    alt.Tooltip("complaints_display:N", title="Complaints"),
                    alt.Tooltip("share_pct:Q", title="Share %", format=".2f"),
                ],
            )
        )
        st.altair_chart(
            theme.style_chart(bars, height=28 * len(frame) + 40),
            use_container_width=True,
            theme=None,
        )
        if info["rest"]:
            others = info["issues"] - len(info["top"])
            share = (
                f" ({100 * info['rest'] / info['total']:.1f} %)"
                if info["rest"] >= data.MIN_CELL
                else ""
            )
            st.caption(
                f"Other {others} issue label{'s' if others != 1 else ''}: "
                f"{data.fmt_count(info['rest'])} complaints{share}."
            )

    with st.expander("All issues (table)"):
        table = pd.DataFrame(data.mask_small_cells(rows))
        if not table.empty:
            table["segment"] = table["segment"].map(data.segment_label)
            table = table[["segment", "issue", "complaints_display", "share_pct"]].rename(
                columns={
                    "segment": "Segment",
                    "issue": "Issue",
                    "complaints_display": "Complaints",
                    "share_pct": "Share of segment %",
                }
            )
            st.dataframe(table, hide_index=True, use_container_width=True)
            st.download_button(
                "Download CSV",
                table.to_csv(index=False).encode("utf-8"),
                file_name="issue_mix.csv",
                mime="text/csv",
            )
