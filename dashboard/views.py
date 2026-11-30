"""The dashboard's views, one function per tab.

Each view receives ``q(name, **kwargs) -> rows`` (a cached call of one ``database.queries``
pipeline with the validated filters) so the views stay free of MongoDB details and can be
tested with canned rows.
"""

from __future__ import annotations

import calendar
from collections.abc import Callable, Mapping, Sequence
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


DEMO_QUESTIONS = (
    (
        "Which issues dominate, and how large are fund-access problems?",
        "Issues tab: top issues per segment and the fund-access comparison",
    ),
    (
        "Is the timely-response rate different between the two sides, and has it changed?",
        "Responses and companies tab: timely % per segment and per year",
    ),
)


def overview(st: Any, q: Query, run: Mapping[str, Any] | None) -> None:
    st.subheader("Overview", anchor=False)
    items = "".join(
        f"<li><b>{question}</b><br><span>→ {where}</span></li>"
        for question, where in DEMO_QUESTIONS
    )
    st.markdown(
        f'<div class="cfpb-questions"><div class="cfpb-q-title">Questions this dashboard '
        f"answers</div><ol>{items}</ol></div>",
        unsafe_allow_html=True,
    )
    head = headline(q("timely_rate"))
    if head["total"] == 0:
        st.warning("No complaints match this selection. Widen the period or remove a filter.")
        return

    cols = st.columns(5)
    cols[0].metric(
        "Complaints",
        data.fmt_count(head["total"]),
        help="Complaints received by the CFPB in the selected period (by date received).",
    )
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


def yearly_rows(
    rows: list[Mapping[str, Any]], period_start: date | None, period_end: date | None
) -> list[dict[str, Any]]:
    """Complaints per segment and year with the change versus the previous year.

    A year is *partial* when the selected period (or the data) does not cover all of it: the
    current year, a period that starts or ends mid-year, or a segment's first year when its data
    starts after January. The % change is shown only when both years are complete and both have
    at least ``MIN_CELL`` complaints; otherwise it is left empty, never estimated.
    """
    totals: dict[tuple[str, int], int] = {}
    first_month: dict[str, date] = {}
    for row in rows:
        month = _month_start(row["year_month"])
        seg = row.get("segment")
        totals[(seg, month.year)] = totals.get((seg, month.year), 0) + (row.get("complaints") or 0)
        if seg not in first_month or month < first_month[seg]:
            first_month[seg] = month

    def partial(seg: str, year: int) -> bool:
        if period_start and period_start > date(year, 1, 1):
            return True
        if period_end and period_end < date(year, 12, 31):
            return True
        start = first_month.get(seg)
        return bool(start and start.year == year and start.month > 1)

    out = []
    for (seg, year), count in sorted(totals.items(), key=lambda kv: (kv[0][0] or "", kv[0][1])):
        is_partial = partial(seg, year)
        prev = totals.get((seg, year - 1))
        comparable = (
            prev is not None
            and not is_partial
            and not partial(seg, year - 1)
            and prev >= data.MIN_CELL
            and count >= data.MIN_CELL
        )
        out.append(
            {
                "segment": seg,
                "year": year,
                "complaints": count,
                "shown": data.fmt_count(count),
                "partial": is_partial,
                "change_pct": round(100 * (count - prev) / prev, 1) if comparable else None,
            }
        )
    return out


def _yearly_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One line per year, segments side by side (display strings)."""
    years = sorted({r["year"] for r in rows})
    table = []
    for year in years:
        line: dict[str, Any] = {"Year": str(year)}
        partial = False
        for seg in data.SEGMENTS:
            item = next((r for r in rows if r["segment"] == seg and r["year"] == year), None)
            label = data.segment_label(seg)
            line[label] = item["shown"] if item else "0"
            change = item["change_pct"] if item else None
            line[f"{label} · change"] = "–" if change is None else f"{change:+.1f} %"
            partial = partial or bool(item and item["partial"])
        if partial:
            line["Year"] += " (partial)"
        table.append(line)
    return table


def trend(st: Any, q: Query, filters: Mapping[str, Any], bounds: tuple) -> None:
    import altair as alt
    import pandas as pd

    st.subheader("Monthly trend", anchor=False)
    starts = [d for d in (filters.get("date_from"), bounds[0]) if d]
    start = max(starts) if starts else None
    ends = [d for d in (filters.get("date_to"), bounds[1]) if d]
    end = min(ends) if ends else None
    raw_rows = q("monthly_trend")
    rows = trend_rows(raw_rows, start, end)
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
    notes = [
        "Complaints per month = complaints the CFPB received that month, per segment, selected "
        "filters. The CFPB renamed its products in April 2017; the old labels (Bank account or "
        "service, Money transfers, Virtual currency) are mapped to the same segments, but the "
        "issue lists changed at the same date."
    ]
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

    st.markdown("#### Complaints per year")
    yearly = yearly_rows(raw_rows, start, end)
    st.dataframe(pd.DataFrame(_yearly_table(yearly)), hide_index=True, use_container_width=True)
    theme.note(
        st,
        "Change = (complaints this year − previous year) ÷ previous year, within the segment and "
        "the selected filters. It is left empty (–) for a segment's first year, for partial "
        "years (the current year, a period cut mid-year, or a first year that starts after "
        f"January) and when either year has fewer than {data.MIN_CELL} complaints.",
    )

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


def issue_summary(
    rows: list[Mapping[str, Any]],
    top: int = TOP_ISSUES,
    highlight: Sequence[str] = data.FUND_ACCESS_ISSUES,
) -> dict[str, Any]:
    """Per segment: the top issues (small cells masked), the rest folded, fund-access share."""
    out: dict[str, Any] = {}
    for seg, items in data.by_segment(rows).items():
        if seg not in data.SEGMENTS:
            continue
        items = sorted(items, key=lambda r: r.get("complaints") or 0, reverse=True)
        total = sum(r.get("complaints") or 0 for r in items)
        fund = sum(r.get("complaints") or 0 for r in items if r.get("issue") in highlight)
        shown = data.mask_small_cells(items[:top])
        for row in shown:
            row["fund_access"] = row.get("issue") in highlight
        out[seg] = {
            "total": total,
            "issues": len(items),
            "top": shown,
            "rest": total - sum(r.get("complaints") or 0 for r in items[:top]),
            "fund_access_complaints": fund,
            "fund_access_pct": round(100 * fund / total, 2) if total else None,
            "fund_access_labels_present": any(r.get("issue") in highlight for r in items),
        }
    return out


def describe_definition(fields: Mapping[str, Any]) -> str:
    names = {"issue": "issue", "sub_issue": "sub-issue", "sub_product": "sub-product"}
    return "; ".join(
        f"{names.get(fld, fld)} in “" + "”, “".join(vals) + "”" for fld, vals in fields.items()
    )


def fund_access_rows(
    rows: list[Mapping[str, Any]], definition: Mapping[str, Any]
) -> list[dict[str, Any]]:
    """Display rows: count and share within segment, or why there is no figure."""
    by_seg = {r.get("segment"): r for r in rows}
    out = []
    for seg in data.SEGMENTS:
        row = by_seg.get(seg) or {}
        count = row.get("fund_access")
        if seg not in definition:
            shown, share = "definition pending", None
        elif not row:
            shown, share = "–", None
        else:
            small = 0 < (count or 0) < data.MIN_CELL
            shown = data.fmt_count(count, small)
            share = None if small else row.get("share_pct")
        out.append(
            {
                "segment": data.segment_label(seg),
                "complaints": row.get("complaints", 0),
                "shown": shown,
                "share_pct": share,
            }
        )
    return out


def fund_access_view(st: Any, q: Query) -> None:
    import altair as alt
    import pandas as pd

    definition, declared = data.fund_access_definition()
    rows = fund_access_rows(q("fund_access_compare", definition=definition), definition)
    st.markdown("#### Fund-access problems: deposits vs transfers")
    cols = st.columns(len(rows))
    for col, row in zip(cols, rows, strict=True):
        col.metric(
            f"Fund access · {row['segment']}",
            data.fmt_pct(row["share_pct"]) if row["share_pct"] is not None else row["shown"],
            help=f"{row['shown']} fund-access complaints out of {row['complaints']:,}.",
        )
    frame = pd.DataFrame([r for r in rows if r["share_pct"] is not None])
    if len(frame) > 1:
        bars = (
            alt.Chart(frame)
            .mark_bar(cornerRadiusEnd=2)
            .encode(
                y=alt.Y("segment:N", title=None),
                x=alt.X("share_pct:Q", title="Fund-access complaints, share of the segment (%)"),
                color=alt.Color("segment:N", scale=theme.segment_scale(alt), legend=None),
                tooltip=[
                    alt.Tooltip("segment:N", title="Segment"),
                    alt.Tooltip("shown:N", title="Fund-access complaints"),
                    alt.Tooltip("complaints:Q", title="All complaints", format=","),
                    alt.Tooltip("share_pct:Q", title="Share %", format=".2f"),
                ],
            )
        )
        labels = bars.mark_text(align="left", dx=4, font=theme.SERIF, color=theme.IVORY).encode(
            text=alt.Text("share_pct:Q", format=".1f"), color=alt.value(theme.IVORY)
        )
        st.altair_chart(
            theme.style_chart(bars + labels, height=120), use_container_width=True, theme=None
        )
    source = (
        "config/settings.yaml → analysis.fund_access, same as docs/analysis.md"
        if declared
        else "Turn 5 transfer labels; deposit definition pending"
    )
    definitions = " · ".join(
        f"<b>{data.segment_label(seg)}</b>: {describe_definition(fields)}"
        for seg, fields in definition.items()
    )
    theme.note(
        st,
        "Share = fund-access complaints ÷ all complaints of the segment, selected filters. "
        f"Definition ({source}): "
        f"{definitions}. The two products use <b>different CFPB issue lists</b>: transfers have "
        "explicit fund-access issues, deposits need sub-issues, so compare the shares as "
        "indications, not as an exact ranking.",
    )


def issues(st: Any, q: Query) -> None:
    import altair as alt
    import pandas as pd

    st.subheader("What people complain about", anchor=False)
    rows = q("issue_mix")
    definition, _declared = data.fund_access_definition()
    highlight = [v for fields in definition.values() for v in fields.get("issue", [])]
    summary = issue_summary(rows, highlight=highlight)
    if not any(s["total"] for s in summary.values()):
        st.warning("No complaints match this selection.")
        return

    fund_access_view(st, q)

    st.caption(
        "Bars: share of the segment's complaints per issue (selected filters). Coral = an issue "
        "label in the fund-access definition above (also outlined, for colour-blind readers)."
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
                # Outline as a second cue: coral next to gold is close for some colour-blind
                # viewers (deuteranopia), so the highlight must not rely on colour alone.
                stroke=alt.condition(
                    "datum.fund_access", alt.value(theme.IVORY), alt.value("transparent")
                ),
                strokeWidth=alt.condition("datum.fund_access", alt.value(2), alt.value(0)),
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

    issue_choices = [
        r["issue"]
        for seg in data.SEGMENTS
        for r in (summary.get(seg) or {}).get("top", [])
        if r.get("share_pct") is not None
    ]
    if issue_choices:
        st.markdown("#### Inside one issue")
        picked = st.selectbox(
            "Show the sub-issues of",
            list(dict.fromkeys(issue_choices)),
            key="issue_drill",
            help="Sub-issues are the CFPB's finer labels under an issue; not every issue has them.",
        )
        subs = data.mask_small_cells(q("sub_issue_mix", issue=picked))
        if subs:
            table = pd.DataFrame(subs)
            table["segment"] = table["segment"].map(data.segment_label)
            table = table[["segment", "sub_issue", "complaints_display", "share_pct"]].rename(
                columns={
                    "segment": "Segment",
                    "sub_issue": "Sub-issue",
                    "complaints_display": "Complaints",
                    "share_pct": "Share of the issue %",
                }
            )
            st.dataframe(table, hide_index=True, use_container_width=True)
            st.caption(
                "Share of the issue = sub-issue complaints ÷ all complaints with that issue."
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


# --------------------------------------------------------------------------- geography and channel

# Tile-grid map (one square per state, laid out roughly like the US): no map files to download.
STATE_TILES: dict[str, tuple[int, int]] = {
    "AK": (0, 0), "ME": (0, 11),
    "WI": (1, 6), "VT": (1, 10), "NH": (1, 11),
    "WA": (2, 1), "ID": (2, 2), "MT": (2, 3), "ND": (2, 4), "MN": (2, 5), "IL": (2, 6),
    "MI": (2, 7), "NY": (2, 9), "MA": (2, 10),
    "OR": (3, 1), "NV": (3, 2), "WY": (3, 3), "SD": (3, 4), "IA": (3, 5), "IN": (3, 6),
    "OH": (3, 7), "PA": (3, 8), "NJ": (3, 9), "CT": (3, 10), "RI": (3, 11),
    "CA": (4, 1), "UT": (4, 2), "CO": (4, 3), "NE": (4, 4), "MO": (4, 5), "KY": (4, 6),
    "WV": (4, 7), "VA": (4, 8), "MD": (4, 9), "DE": (4, 10),
    "AZ": (5, 2), "NM": (5, 3), "KS": (5, 4), "AR": (5, 5), "TN": (5, 6), "NC": (5, 7),
    "SC": (5, 8), "DC": (5, 9),
    "OK": (6, 4), "LA": (6, 5), "MS": (6, 6), "AL": (6, 7), "GA": (6, 8),
    "HI": (7, 0), "TX": (7, 4), "FL": (7, 9), "PR": (7, 11),
}  # fmt: skip


def state_tiles(rows: list[Mapping[str, Any]], segment: str) -> dict[str, Any]:
    """Tiles for one segment: share per state (small cells masked) plus what is off the map."""
    items = data.mask_small_cells([r for r in rows if r.get("segment") == segment])
    by_state = {r.get("state"): r for r in items}
    tiles = []
    for code, (row, col) in STATE_TILES.items():
        item = by_state.get(code) or {}
        tiles.append(
            {
                "state": code,
                "row": row,
                "col": col,
                "share_pct": item.get("share_pct"),
                "shown": item.get("complaints_display", "0"),
            }
        )
    off_map = [r for r in items if r.get("state") not in STATE_TILES]
    return {
        "tiles": tiles,
        "missing": sum(r.get("complaints") or 0 for r in off_map if r.get("state") == "Missing"),
        "other": sum(r.get("complaints") or 0 for r in off_map if r.get("state") != "Missing"),
        "total": sum(r.get("complaints") or 0 for r in items),
        "top": sorted(
            (r for r in items if r.get("share_pct") is not None and r.get("state") in STATE_TILES),
            key=lambda r: r["share_pct"],
            reverse=True,
        )[:5],
    }


def geography(st: Any, q: Query) -> None:
    import altair as alt
    import pandas as pd

    st.subheader("Where complaints come from", anchor=False)
    rows = q("state_distribution")
    present = [s for s in data.SEGMENTS if any(r.get("segment") == s for r in rows)]
    if not present:
        st.warning("No complaints match this selection.")
        return
    segment = st.radio(
        "Segment shown on the map",
        present,
        format_func=data.segment_label,
        horizontal=True,
        key="geo_segment",
    )
    geo = state_tiles(rows, segment)
    frame = pd.DataFrame(geo["tiles"])
    base = alt.Chart(frame).encode(
        x=alt.X("col:O", axis=None),
        y=alt.Y("row:O", axis=None),
    )
    # Grey layer under every tile: Vega-Lite drops marks whose colour value is empty, so states
    # with no complaints (or fewer than 10) would otherwise vanish from the map.
    empty = base.mark_rect(
        cornerRadius=3, stroke=theme.NAVY, strokeWidth=3, color=theme.TILE_EMPTY
    ).encode(
        tooltip=[alt.Tooltip("state:N", title="State"), alt.Tooltip("shown:N", title="Complaints")]
    )
    tiles = base.mark_rect(cornerRadius=3, stroke=theme.NAVY, strokeWidth=3).encode(
        color=alt.Color(
            "share_pct:Q",
            title="Share of segment (%)",
            scale=alt.Scale(
                range=[theme.TILE_LOW, theme.SEGMENT_COLORS[segment]],
                interpolate="rgb",  # straight navy -> segment colour, no purple/pink detour
            ),
            legend=alt.Legend(orient="bottom", gradientLength=260),
        ),
        tooltip=[
            alt.Tooltip("state:N", title="State"),
            alt.Tooltip("shown:N", title="Complaints"),
            alt.Tooltip("share_pct:Q", title="Share %", format=".2f"),
        ],
    )
    labels = base.mark_text(font=theme.SERIF, fontSize=12, color=theme.IVORY).encode(text="state:N")
    st.altair_chart(
        theme.style_chart(empty + tiles + labels, height=420), use_container_width=True, theme=None
    )
    if geo["top"]:
        leaders = ", ".join(f"{r['state']} {r['share_pct']:.1f} %" for r in geo["top"])
        theme.note(
            st,
            "Share = complaints from the state ÷ all complaints of the segment (selected filters, "
            f"complaints without a state included). Largest shares: {leaders}. Shares follow "
            "population and banking footprint, so a large state is expected to have many "
            f"complaints. Grey tiles: no complaints, or fewer than {data.MIN_CELL}.",
        )
    off_map = []
    if geo["missing"]:
        off_map.append(f"{data.fmt_count(geo['missing'])} complaints without a state")
    if geo["other"]:
        off_map.append(f"{data.fmt_count(geo['other'])} from territories or military addresses")
    if off_map:
        st.caption("Not on the map: " + ", ".join(off_map) + ".")

    st.markdown("#### How complaints reach the CFPB")
    channels = [
        r for r in data.mask_small_cells(q("channel_mix")) if r.get("share_pct") is not None
    ]
    if not channels:
        st.caption("No channel information for this selection.")
        return
    cframe = pd.DataFrame(channels)
    cframe["segment"] = cframe["segment"].map(data.segment_label)
    bars = (
        alt.Chart(cframe)
        .mark_bar(cornerRadiusEnd=2)
        .encode(
            y=alt.Y("channel:N", sort="-x", title=None),
            yOffset=alt.YOffset("segment:N"),
            x=alt.X("share_pct:Q", title="Share of the segment's complaints (%)"),
            color=alt.Color("segment:N", scale=theme.segment_scale(alt), title=None),
            tooltip=[
                alt.Tooltip("segment:N", title="Segment"),
                alt.Tooltip("channel:N", title="Channel"),
                alt.Tooltip("complaints_display:N", title="Complaints"),
                alt.Tooltip("share_pct:Q", title="Share %", format=".2f"),
            ],
        )
    )
    height = 34 * cframe["channel"].nunique() + 60
    st.altair_chart(theme.style_chart(bars, height=height), use_container_width=True, theme=None)
    theme.note(
        st,
        "Share = complaints submitted through the channel ÷ all complaints of the segment "
        "(selected filters). Channel is how the consumer submitted the complaint (web, phone, "
        "referral…). Channels under 10 complaints are left out of the chart.",
    )


# ----------------------------------------------------------------- responses and companies


def _grouped_share_bars(alt: Any, frame: Any, category: str, title: str) -> Any:
    """Horizontal bars, one row per category, the two segments side by side (same colours)."""
    return (
        alt.Chart(frame)
        .mark_bar(cornerRadiusEnd=2)
        .encode(
            y=alt.Y(f"{category}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320)),
            yOffset=alt.YOffset("segment:N"),
            x=alt.X("share_pct:Q", title="Share of the segment's complaints (%)"),
            color=alt.Color("segment:N", scale=theme.segment_scale(alt), title=None),
            tooltip=[
                alt.Tooltip("segment:N", title="Segment"),
                alt.Tooltip(f"{category}:N", title=title),
                alt.Tooltip("complaints_display:N", title="Complaints"),
                alt.Tooltip("share_pct:Q", title="Share %", format=".2f"),
            ],
        )
    )


def responses(st: Any, q: Query) -> None:
    import altair as alt
    import pandas as pd

    st.subheader("How companies respond", anchor=False)
    timely = {r.get("segment"): r for r in q("timely_rate")}
    if not timely:
        st.warning("No complaints match this selection.")
        return

    cols = st.columns(len(data.SEGMENTS))
    for col, seg in zip(cols, data.SEGMENTS, strict=True):
        row = timely.get(seg)
        if not row:
            col.metric(f"Timely response · {data.segment_label(seg)}", "–")
            continue
        answered = (row.get("timely_yes") or 0) + (row.get("timely_no") or 0)
        col.metric(
            f"Timely response · {data.segment_label(seg)}",
            data.fmt_pct(row.get("timely_pct")),
            help=f"{row.get('timely_yes', 0):,} on time out of {answered:,} answered.",
        )
    theme.note(
        st,
        "Timely % = complaints answered on time ÷ (on time + late), selected filters; "
        "complaints without a timely value are excluded. Timely means the company answered "
        "within the CFPB's deadline (about 15 days); it says nothing about whether the answer "
        "solved the problem.",
    )

    yearly = [
        {
            "segment": data.segment_label(r.get("segment")),
            "year": int(r["year"]),
            "timely_pct": r.get("timely_pct"),
            "answered": data.fmt_count(r.get("answered"), r.get("below_min_cell")),
        }
        for r in q("timely_by_year")
        if r.get("year") is not None and not r.get("below_min_cell") and r.get("timely_pct")
    ]
    if len({r["year"] for r in yearly}) > 1:
        st.markdown("#### Timely response by year")
        yframe = pd.DataFrame(yearly)
        base = alt.Chart(yframe).encode(
            x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("timely_pct:Q", title="Timely (%)", scale=alt.Scale(zero=False)),
            color=alt.Color("segment:N", scale=theme.segment_scale(alt), title=None),
            tooltip=[
                alt.Tooltip("segment:N", title="Segment"),
                alt.Tooltip("year:O", title="Year"),
                alt.Tooltip("timely_pct:Q", title="Timely %", format=".2f"),
                alt.Tooltip("answered:N", title="Answered"),
            ],
        )
        st.altair_chart(
            theme.style_chart(base.mark_line(strokeWidth=2) + base.mark_point(filled=True), 280),
            use_container_width=True,
            theme=None,
        )
        theme.note(
            st,
            "Each year is recomputed from its own counts (never an average of months). The "
            "vertical axis does not start at 0, so small gaps look larger than they are; years "
            f"with fewer than {data.MIN_CELL} answered complaints are left out.",
        )

    mix = [r for r in data.mask_small_cells(q("company_response_mix")) if r.get("share_pct")]
    if mix:
        st.markdown("#### Company response")
        frame = pd.DataFrame(mix)
        frame["segment"] = frame["segment"].map(data.segment_label)
        chart = _grouped_share_bars(alt, frame, "company_response", "Response")
        height = 34 * frame["company_response"].nunique() + 60
        st.altair_chart(
            theme.style_chart(chart, height=height), use_container_width=True, theme=None
        )
        theme.note(
            st,
            "Share = complaints with this response ÷ all complaints of the segment (selected "
            "filters). “Closed with explanation” is the usual outcome; monetary relief means the "
            "company paid or refunded the consumer. Responses are reported by the company, not "
            "verified by the CFPB; recent complaints may still be “In progress”.",
        )

    st.markdown("#### Companies with the most complaints")
    top = data.mask_small_cells(q("top_companies", limit=10))
    if not top:
        st.caption("No company has 10 or more complaints in this selection.")
        return
    cols = st.columns(len(data.SEGMENTS))
    for col, seg in zip(cols, data.SEGMENTS, strict=True):
        items = [r for r in top if r.get("segment") == seg]
        col.markdown(f"**{data.segment_label(seg)}**")
        if not items:
            col.caption("No company in this selection.")
            continue
        table = pd.DataFrame(
            {
                "#": [r.get("rank") for r in items],
                "Company": [r.get("company") for r in items],
                "Complaints": [r.get("complaints_display") for r in items],
                "Share %": [r.get("share_pct") for r in items],
            }
        )
        col.dataframe(
            table,
            hide_index=True,
            use_container_width=True,
            column_config={"Share %": st.column_config.NumberColumn(format="%.1f")},
        )
    theme.note(
        st,
        "Share = the company's complaints ÷ all complaints of the segment (selected filters). "
        "This is a share of complaints, <b>not a quality ranking</b>: large banks and payment "
        "apps have many more customers, so they receive more complaints.",
    )


# --------------------------------------------------------------------------- routing lag

LAG_STATS = (
    ("lag_median_days", "Median"),
    ("lag_mean_days", "Mean"),
    ("lag_p90_days", "90th percentile"),
)


def _days(value: float) -> str:
    return f"{value:g} day" + ("" if value == 1 else "s")


def lag_rows(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Long format for the chart: one row per segment and statistic (needs 10+ valid lags)."""
    out = []
    for row in rows:
        if (row.get("lag_valid") or 0) < data.MIN_CELL:
            continue
        for key, label in LAG_STATS:
            if row.get(key) is not None:
                out.append(
                    {
                        "segment": data.segment_label(row.get("segment")),
                        "statistic": label,
                        "days": float(row[key]),
                    }
                )
    return out


def routing_lag(st: Any, q: Query) -> None:
    import altair as alt
    import pandas as pd

    st.subheader("Routing lag", anchor=False)
    rows = {r.get("segment"): r for r in q("routing_lag_summary")}
    if not rows:
        st.warning("No complaints match this selection.")
        return
    theme.note(
        st,
        "Routing lag = days between the CFPB receiving a complaint and sending it to the company. "
        "It measures the CFPB's routing, <b>not</b> how long the company took to fix the problem.",
    )

    cols = st.columns(2 * len(data.SEGMENTS))
    for i, seg in enumerate(data.SEGMENTS):
        row = rows.get(seg) or {}
        enough = (row.get("lag_valid") or 0) >= data.MIN_CELL
        label = data.segment_label(seg)
        median, p90 = row.get("lag_median_days"), row.get("lag_p90_days")
        cols[2 * i].metric(
            f"Median · {label}", _days(median) if enough and median is not None else "–"
        )
        cols[2 * i + 1].metric(
            f"90 % within · {label}", _days(p90) if enough and p90 is not None else "–"
        )

    chart_rows = lag_rows(list(rows.values()))
    if chart_rows:
        frame = pd.DataFrame(chart_rows)
        order = [label for _, label in LAG_STATS]
        bars = (
            alt.Chart(frame)
            .mark_bar(cornerRadiusEnd=2)
            .encode(
                y=alt.Y("statistic:N", sort=order, title=None),
                yOffset=alt.YOffset("segment:N"),
                x=alt.X("days:Q", title="Days from receipt to referral"),
                color=alt.Color("segment:N", scale=theme.segment_scale(alt), title=None),
                tooltip=[
                    alt.Tooltip("segment:N", title="Segment"),
                    alt.Tooltip("statistic:N", title="Statistic"),
                    alt.Tooltip("days:Q", title="Days", format=".1f"),
                ],
            )
        )
        values = bars.mark_text(align="left", dx=4, font=theme.SERIF, color=theme.IVORY).encode(
            text=alt.Text("days:Q", format=".1f"), color=alt.value(theme.IVORY)
        )
        st.altair_chart(
            theme.style_chart(bars + values, height=230), use_container_width=True, theme=None
        )
        theme.note(
            st,
            "The mean sits above the median because a few complaints wait much longer; the 90th "
            "percentile shows how long the slowest tenth takes. Median and percentile use "
            "MongoDB's approximate percentile method.",
        )

    with st.expander("Data quality of the lag field"):
        table = pd.DataFrame(
            [
                {
                    "Segment": data.segment_label(seg),
                    "Complaints": data.fmt_count(row.get("complaints")),
                    "Valid lag": data.fmt_count(row.get("lag_valid")),
                    "Negative (sent before received)": data.fmt_count(row.get("lag_negative")),
                    "Missing or invalid": data.fmt_count(row.get("lag_missing_or_invalid")),
                }
                for seg, row in rows.items()
                if seg in data.SEGMENTS
            ]
        )
        st.dataframe(table, hide_index=True, use_container_width=True)
        st.caption(
            "Negative and missing lags are excluded from the statistics above, not set to zero "
            "(quality rule from Turn 3)."
        )


# --------------------------------------------------------------------------- pipeline health

FUNNEL_STEPS = (
    ("rejected_identity", "Rejected: missing or invalid Complaint ID"),
    ("filtered_out_of_scope", "Filtered: product outside option 15"),
    ("rejected_date", "Rejected: invalid date received"),
    ("duplicates_removed", "Removed: duplicate versions (newest kept)"),
    ("filtered_out_after_dedup", "Filtered: newest version left option 15"),
)


def funnel(run: Mapping[str, Any]) -> dict[str, Any]:
    """Raw -> curated -> MongoDB counts and whether the equation closes."""
    raw = run.get("raw") or {}
    curated = run.get("curated") or {}
    mongo = run.get("mongodb") or {}
    steps = [{"step": "Raw rows read (MinIO raw zone)", "rows": raw.get("raw_rows")}]
    steps += [{"step": label, "rows": -(raw.get(key) or 0)} for key, label in FUNNEL_STEPS]
    steps += [
        {"step": "Curated rows (Spark Parquet)", "rows": curated.get("reported_by_spark")},
        {"step": "Curated rows read by the loader", "rows": curated.get("read_by_loader")},
        {"step": "Documents in MongoDB after load", "rows": mongo.get("documents_after_load")},
    ]
    known = raw.get("raw_rows") is not None and curated.get("reported_by_spark") is not None
    gap = (
        raw["raw_rows"]
        - sum(raw.get(key) or 0 for key, _ in FUNNEL_STEPS)
        - curated["reported_by_spark"]
        if known
        else None
    )
    return {"steps": steps, "unbalanced_rows": gap}


def _worst(statuses: list[str]) -> str:
    upper = {str(x).upper() for x in statuses or []}
    return "FAIL" if "FAIL" in upper else "WARN" if "WARN" in upper else "PASS"


def _signed(rows: int | None) -> str:
    if rows is None:
        return "–"
    return f"{rows:+,}" if rows < 0 else f"{rows:,}"


# Source fields shown in the coverage table (derived/technical columns are always filled by Spark).
COVERAGE_FIELDS = (
    "complaint_id",
    "date_received",
    "date_sent_to_company",
    "product",
    "sub_product",
    "issue",
    "sub_issue",
    "company",
    "state",
    "zip_code",
    "submitted_via",
    "company_response",
    "company_public_response",
    "timely",
    "tags",
    "consumer_consent_provided",
    "consumer_disputed",
)
APPLICABILITY = {
    "required": "Required",
    "optional": "Optional",
    "not_always_applicable": "Not applicable to every complaint",
    "not_in_source": "No longer published by the CFPB",
}


def field_coverage(report: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """Rows for the coverage table from ``completeness_by_field`` of the Spark quality report.

    Fields that only exist for some products or issues (``not_applicable_fields`` in
    ``config/quality_rules.yaml``) are reported as "not applicable", never as missing data.
    """
    by_field = (report or {}).get("completeness_by_field") or {}
    rows = []
    for name in COVERAGE_FIELDS:
        info = by_field.get(name)
        if not info:
            continue
        kind = info.get("applicability", "optional")
        rate = float(info.get("missing_rate") or 0.0)
        counted = kind in ("required", "optional")
        rows.append(
            {
                "field": name,
                "rule": APPLICABILITY.get(kind, kind),
                "filled_pct": round(100 * (1 - rate), 2),
                "missing": f"{int(info.get('missing') or 0):,}" if counted else "not applicable",
                "missing_pct": round(100 * rate, 2) if counted else None,
                "counted_as_missing": counted,
            }
        )
    return rows


def _status_badge(value: Any) -> str:
    text = str(value or "–").upper()
    color = {"PASS": theme.GOOD, "WARN": theme.GOLD, "FAIL": theme.ALERT}.get(text, theme.MUTED)
    return f'<span style="color:{color};font-weight:600">{text}</span>'


def pipeline_health(
    st: Any,
    run: Mapping[str, Any] | None,
    history: list[dict],
    load_report: Callable[[str | None], dict[str, Any]] = lambda _run_id: {},
) -> None:
    import pandas as pd

    st.subheader("Pipeline health", anchor=False)
    st.caption(
        "Describes the latest load of the whole serving layer; sidebar filters do not apply."
    )
    if not run:
        st.warning("No pipeline run recorded yet: load MongoDB with `python -m database.load`.")
        return

    checks = run.get("checks") or {}
    mongo = run.get("mongodb") or {}
    cols = st.columns(4)
    cols[0].metric("Reconciliation", "Balanced" if run.get("balanced") else "NOT balanced")
    cols[1].metric("Quality gate", str(run.get("quality_gate") or "–").upper())
    cols[2].metric("Documents served", data.fmt_count(mongo.get("documents_after_load")))
    cols[3].metric("Load finished", _day(run.get("finished_at")))
    if not run.get("balanced"):
        failed = ", ".join(k for k, ok in checks.items() if not ok) or "unknown check"
        st.error(f"The last load did not reconcile ({failed}). Do not trust the figures above.")

    st.markdown("#### From raw files to the dashboard")
    flow = funnel(run)
    table = pd.DataFrame([{"Step": s["step"], "Rows": _signed(s["rows"])} for s in flow["steps"]])
    st.dataframe(table, hide_index=True, use_container_width=True)
    gap = flow["unbalanced_rows"]
    theme.note(
        st,
        "Every raw row is accounted for: raw = rejected + filtered + duplicates + curated "
        + f"(gap: <b>{'–' if gap is None else f'{gap:,}'}</b> rows)."
        + " The loader then checks that MongoDB holds exactly the curated rows.",
    )
    if checks:
        st.markdown(
            " · ".join(
                f"{name.replace('_', ' ')}: {_status_badge('PASS' if ok else 'FAIL')}"
                for name, ok in checks.items()
            ),
            unsafe_allow_html=True,
        )

    st.markdown("#### Data quality (Spark run " + str(run.get("quality_run_id") or "–") + ")")
    dims = run.get("quality_dimensions") or {}
    if dims:
        st.markdown(
            " · ".join(
                f"{dim}: {_status_badge(_worst(statuses))}" for dim, statuses in dims.items()
            ),
            unsafe_allow_html=True,
        )
    warned = run.get("quality_warned_checks") or []
    if warned:
        theme.note(
            st,
            "Warnings (the run continues, but they are reported): "
            + ", ".join(f"<code>{w}</code>" for w in warned)
            + ". Thresholds: <code>config/quality_rules.yaml</code>.",
        )

    st.markdown("#### Field coverage")
    try:
        report = load_report(run.get("quality_run_id"))
    except data.DataUnavailable as exc:
        report = None
        st.caption(str(exc))
    coverage = field_coverage(report)
    if coverage:
        st.dataframe(
            pd.DataFrame(coverage)[
                ["field", "rule", "filled_pct", "missing", "missing_pct"]
            ].assign(
                missing_pct=lambda f: f["missing_pct"].map(
                    lambda v: "–" if v is None or v != v else f"{v:.2f}"
                )
            ),
            hide_index=True,
            use_container_width=True,
            column_config={
                "field": "Field",
                "rule": "Rule",
                "filled_pct": st.column_config.ProgressColumn(
                    "Filled", format="%.1f %%", min_value=0, max_value=100
                ),
                "missing": "Missing (count)",
                "missing_pct": "Missing %",
            },
        )
        theme.note(
            st,
            "Missing % = curated complaints where the field is empty ÷ all curated complaints, "
            f"from Spark run <code>{(report or {}).get('run_id', '–')}</code>. Sub-product, "
            "sub-issue, tags and the company's public response exist only for some products or "
            "issues, so an empty value there is <b>not applicable</b>, not missing data. Consent "
            "and dispute fields are no longer published by the CFPB.",
        )

    fresh = run.get("freshness") or {}
    st.markdown("#### Freshness")
    st.markdown(
        f"Newest complaint received: **{_day(fresh.get('latest_date_received'))}** · "
        f"newest ingestion from the CFPB: **{_day(fresh.get('latest_ingested_at'))}** · "
        f"serving layer refreshed: **{_day(fresh.get('serving_refreshed_at'))}**"
    )

    if history:
        with st.expander("Recent loads"):
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Load": h.get("load_run_id"),
                            "Finished": _day(h.get("finished_at")),
                            "Quality gate": str(h.get("quality_gate") or "–").upper(),
                            "Balanced": "yes" if h.get("balanced") else "no",
                            "Documents": data.fmt_count(
                                (h.get("mongodb") or {}).get("documents_after_load")
                            ),
                        }
                        for h in history
                    ]
                ),
                hide_index=True,
                use_container_width=True,
            )
