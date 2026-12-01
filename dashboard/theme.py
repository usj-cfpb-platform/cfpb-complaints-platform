"""Look and feel of the dashboard ("Midnight" theme, sans-serif since the demo polish).

Colours live here and in ``.streamlit/config.toml`` only, so the whole dashboard can be restyled
in one place. The segment colours are fixed: deposit accounts are always gold and transfers are
always steel blue, on every chart, so a reader never has to re-learn the legend.
"""

from __future__ import annotations

NAVY = "#0E1A2B"
PANEL = "#16263D"
PANEL_HOVER = "#1C3050"
RULE = "#2A3B55"
IVORY = "#ECE6D6"
MUTED = "#A9A391"
GOLD = "#C9A54C"
STEEL = "#7FA7D1"
ALERT = "#D9826A"
GOOD = "#8DBF8B"
TILE_LOW = "#22344F"  # lightest share on the map, still distinct from the page
TILE_EMPTY = "#4A5568"  # grey: no complaints or fewer than 10
# One sans-serif family everywhere (Streamlit ships Source Sans Pro, so it works offline).
FONT = "'Source Sans Pro', 'Segoe UI', Arial, sans-serif"
SERIF = FONT  # kept for older call sites in views.py; the dashboard no longer uses a serif

SEGMENT_COLORS = {"deposit_accounts": GOLD, "transfers_payments": STEEL}

# Every element the user can click: the mouse becomes a hand on hover.
_CLICKABLE = """
[data-baseweb="select"], [data-baseweb="select"] *,
[data-baseweb="popover"] li, [role="option"], [role="listbox"] li,
[data-baseweb="tag"] [role="presentation"],
[data-testid="stDateInput"] input, [data-baseweb="calendar"] [role="gridcell"],
[data-baseweb="calendar"] button,
[data-testid="stCheckbox"] label, [data-baseweb="checkbox"],
[data-baseweb="radio"], [data-testid="stRadio"] label,
[data-baseweb="tab"], [data-testid="stExpander"] summary,
[role="slider"], .stButton button, .stDownloadButton button
"""

CSS = f"""
<style>
html, body, [class*="css"], .stMarkdown, p, li, label, input, button {{ font-family: {FONT}; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1500px; }}
#MainMenu, footer, [data-testid="stDecoration"] {{ visibility: hidden; height: 0; }}

/* ---------- header banner ---------- */
.cfpb-banner {{ background: linear-gradient(135deg, {PANEL} 0%, {NAVY} 100%);
      border: 1px solid {RULE}; border-left: 4px solid {GOLD}; border-radius: 6px;
      padding: 1.1rem 1.4rem 1rem; margin-bottom: 1rem; }}
.cfpb-eyebrow {{ color: {GOLD}; text-transform: uppercase; letter-spacing: .14em;
      font-size: .72rem; font-weight: 700; }}
.cfpb-banner h1 {{ color: {IVORY}; font-size: 1.9rem; font-weight: 700; margin: .25rem 0 .2rem;
      padding: 0; border: 0; letter-spacing: -.01em; font-family: {FONT}; }}
.cfpb-banner .cfpb-sub {{ color: {MUTED}; font-size: .95rem; margin: 0; }}
.cfpb-chips {{ margin-top: .7rem; display: flex; flex-wrap: wrap; gap: .4rem; }}
.cfpb-chip {{ background: rgba(201,165,76,.10); border: 1px solid rgba(201,165,76,.35);
      color: {IVORY}; border-radius: 999px; padding: .12rem .65rem; font-size: .78rem; }}
.cfpb-chip b {{ color: {GOLD}; font-weight: 700; }}

/* ---------- headings ---------- */
h1, h2, h3, h4 {{ font-family: {FONT}; letter-spacing: -.005em; }}
h2, h3 {{ color: {IVORY}; font-weight: 700; }}
h3 {{ font-size: 1.35rem; padding-bottom: .35rem; border-bottom: 1px solid {RULE};
      margin-bottom: .6rem; }}
[data-testid="stHeaderActionElements"] {{ display: none; }}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {{ background: {PANEL}; border-right: 1px solid {RULE}; }}
[data-testid="stSidebar"] h2 {{ font-size: .95rem; text-transform: uppercase;
      letter-spacing: .14em; color: {GOLD}; font-weight: 700; }}
[data-testid="stSidebar"] h3 {{ font-size: .78rem; text-transform: uppercase; letter-spacing: .1em;
      color: {MUTED}; border: 0; margin: .9rem 0 .2rem; padding: 0; font-weight: 700; }}

/* ---------- tabs ---------- */
[data-baseweb="tab-list"] {{ gap: .3rem; border-bottom: 1px solid {RULE}; }}
[data-baseweb="tab"] {{ padding: .5rem .9rem; border-radius: 4px 4px 0 0; color: {MUTED};
      transition: background .15s, color .15s; }}
[data-baseweb="tab"] p {{ font-size: .92rem; font-weight: 600; }}
[data-baseweb="tab"]:hover {{ background: {PANEL}; color: {IVORY}; }}
[data-baseweb="tab"][aria-selected="true"] {{ color: {GOLD}; background: {PANEL}; }}
[data-baseweb="tab-highlight"] {{ background-color: {GOLD}; height: 3px; }}

/* ---------- KPI cards ---------- */
[data-testid="stMetric"] {{ background: {PANEL}; border: 1px solid {RULE};
      border-top: 3px solid {GOLD}; border-radius: 6px; padding: .85rem 1rem;
      min-height: 6.6rem; box-shadow: 0 2px 8px rgba(0,0,0,.25);
      transition: transform .15s, box-shadow .15s, background .15s; }}
[data-testid="stMetric"]:hover {{ transform: translateY(-2px); background: {PANEL_HOVER};
      box-shadow: 0 6px 16px rgba(0,0,0,.35); }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; text-transform: uppercase;
      font-size: .72rem; letter-spacing: .08em; font-weight: 700; white-space: normal; }}
[data-testid="stMetricLabel"] div {{ overflow: visible; white-space: normal; }}
[data-testid="stMetricValue"] {{ font-family: {FONT}; color: {IVORY}; font-weight: 700; }}
[data-testid="stMetricValue"] > div {{ font-size: clamp(1.35rem, 1.9vw, 1.8rem);
      white-space: normal; overflow: visible; text-overflow: clip; word-break: break-word; }}
/* Narrow screens or projectors (< 1000 px): cards wrap two per row instead of truncating. */
@media (max-width: 1000px) {{
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {{ flex-wrap: wrap; }}
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"] {{
      min-width: calc(50% - 1rem); flex: 1 1 calc(50% - 1rem); }}
}}

/* ---------- inputs, menus and buttons ---------- */
{_CLICKABLE} {{ cursor: pointer !important; }}
[data-baseweb="select"] > div, [data-testid="stDateInput"] [data-baseweb="input"] {{
      border-radius: 6px; transition: border-color .15s; }}
[data-baseweb="select"] > div:hover, [data-testid="stDateInput"] [data-baseweb="input"]:hover {{
      border-color: {GOLD} !important; }}
[data-baseweb="popover"] li:hover, [role="option"]:hover {{ background: {PANEL_HOVER} !important; }}
[data-baseweb="tag"] {{ background: rgba(201,165,76,.18) !important; color: {IVORY} !important;
      border: 1px solid rgba(201,165,76,.45); border-radius: 4px !important; }}
.stButton button {{ border: 1px solid {GOLD}; color: {GOLD}; background: transparent;
      border-radius: 6px; font-weight: 600; transition: background .15s, color .15s; }}
.stButton button:hover {{ background: {GOLD}; color: {NAVY}; border-color: {GOLD}; }}
[data-testid="stExpander"] {{ border: 1px solid {RULE}; border-radius: 6px; background: {PANEL}; }}
[data-testid="stExpander"] summary:hover {{ color: {GOLD}; }}

/* ---------- charts, tables and notes ---------- */
[data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {{ background: {PANEL};
      border: 1px solid {RULE}; border-radius: 6px; padding: .6rem .6rem .2rem; }}
[data-testid="stDataFrame"] {{ border: 1px solid {RULE}; border-radius: 6px; }}
.cfpb-note {{ color: {MUTED}; font-size: .86rem; border-left: 3px solid {GOLD};
      background: rgba(201,165,76,.06); border-radius: 0 4px 4px 0;
      padding: .35rem .8rem; margin: .4rem 0 1rem 0; }}
.cfpb-questions {{ background: {PANEL}; border: 1px solid {RULE}; border-left: 3px solid {GOLD};
      border-radius: 6px; padding: .8rem 1.1rem .5rem 1.1rem; margin: .2rem 0 1rem 0; }}
.cfpb-questions .cfpb-q-title {{ color: {GOLD}; text-transform: uppercase; font-size: .72rem;
      letter-spacing: .1em; font-weight: 700; margin-bottom: .35rem; }}
.cfpb-questions ol {{ margin: 0 0 .3rem 1.1rem; padding: 0; }}
.cfpb-questions li {{ margin-bottom: .35rem; color: {IVORY}; }}
.cfpb-questions span {{ color: {MUTED}; font-size: .88rem; }}
.cfpb-scope {{ color: {MUTED}; font-size: .9rem; margin-top: -.2rem; }}
[data-testid="stAlert"] {{ border-radius: 6px; }}
</style>
"""


def segment_scale(alt):
    """Altair colour scale that pins each segment label to its colour on every chart."""
    from dashboard.data import SEGMENT_LABELS

    return alt.Scale(
        domain=[SEGMENT_LABELS[s] for s in SEGMENT_COLORS],
        range=list(SEGMENT_COLORS.values()),
    )


def style_chart(chart, height: int = 340, background: str = "transparent"):
    """Midnight styling for an Altair chart: transparent background, quiet axes, sans-serif text."""
    return (
        chart.properties(height=height, background=background)
        .configure_view(strokeOpacity=0)
        .configure_axis(
            labelColor=MUTED,
            titleColor=MUTED,
            gridColor=RULE,
            domainColor=RULE,
            tickColor=RULE,
            labelFont=FONT,
            titleFont=FONT,
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight=600,
        )
        .configure_legend(
            labelColor=IVORY,
            titleColor=MUTED,
            labelFont=FONT,
            titleFont=FONT,
            labelFontSize=12,
            orient="top",
            title=None,
        )
    )


def apply(st) -> None:
    """Inject the stylesheet (banner, tabs, framed metrics, hand cursor on every control)."""
    st.markdown(CSS, unsafe_allow_html=True)


def note(st, text: str) -> None:
    """A quiet, gold-ruled caption under a chart: what is counted and how to read it."""
    st.markdown(f'<div class="cfpb-note">{text}</div>', unsafe_allow_html=True)


def banner(st, title: str, subtitle: str, chips: list[tuple[str, str]]) -> None:
    """Header card: eyebrow, title, one-line scope and small facts as chips (label, value)."""
    chip_html = "".join(f'<span class="cfpb-chip">{k} <b>{v}</b></span>' for k, v in chips)
    st.markdown(
        f'<div class="cfpb-banner"><div class="cfpb-eyebrow">CFPB consumer complaints '
        f'&middot; option 15</div><h1>{title}</h1><p class="cfpb-sub">{subtitle}</p>'
        f'<div class="cfpb-chips">{chip_html}</div></div>',
        unsafe_allow_html=True,
    )
