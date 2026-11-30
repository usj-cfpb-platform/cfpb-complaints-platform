"""Look and feel of the dashboard ("Midnight" theme).

Colours live here and in ``.streamlit/config.toml`` only, so the whole dashboard can be restyled
in one place. The segment colours are fixed: deposit accounts are always gold and transfers are
always steel blue, on every chart, so a reader never has to re-learn the legend.
"""

from __future__ import annotations

NAVY = "#0E1A2B"
PANEL = "#16263D"
RULE = "#2A3B55"
IVORY = "#ECE6D6"
MUTED = "#A9A391"
GOLD = "#C9A54C"
STEEL = "#7FA7D1"
ALERT = "#D9826A"
GOOD = "#8DBF8B"
TILE_LOW = "#22344F"  # lightest share on the map, still distinct from the page
TILE_EMPTY = "#4A5568"  # grey: no complaints or fewer than 10
SERIF = "Georgia, 'Times New Roman', serif"

SEGMENT_COLORS = {"deposit_accounts": GOLD, "transfers_payments": STEEL}

CSS = f"""
<style>
h1, h2, h3, h4 {{ font-family: Georgia, 'Times New Roman', serif; letter-spacing: .01em; }}
h1 {{ color: {IVORY}; font-weight: 600; font-size: 2.1rem; border-bottom: 1px solid {GOLD};
      padding-bottom: .35rem; margin-bottom: .2rem; }}
h2, h3 {{ color: {GOLD}; font-weight: 500; }}
[data-testid="stSidebar"] {{ border-right: 1px solid {RULE}; }}
[data-testid="stSidebar"] h2 {{ font-size: 1.05rem; text-transform: uppercase;
      letter-spacing: .12em; color: {MUTED}; }}
[data-testid="stMetric"] {{ background: {PANEL}; border: 1px solid {RULE};
      border-top: 2px solid {GOLD}; border-radius: 2px; padding: .8rem 1rem;
      min-height: 6.6rem; }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; text-transform: uppercase;
      font-size: .74rem; letter-spacing: .06em; white-space: normal; }}
[data-testid="stMetricLabel"] div {{ overflow: visible; white-space: normal; }}
[data-testid="stMetricValue"] {{ font-family: Georgia, serif; color: {IVORY}; }}
[data-testid="stMetricValue"] > div {{ font-size: clamp(1.35rem, 1.9vw, 1.75rem);
      white-space: normal; overflow: visible; text-overflow: clip; word-break: break-word; }}
/* Narrow screens or projectors (< 1000 px): cards wrap two per row instead of truncating. */
@media (max-width: 1000px) {{
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {{ flex-wrap: wrap; }}
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"] {{
      min-width: calc(50% - 1rem); flex: 1 1 calc(50% - 1rem); }}
}}
[data-testid="stHeaderActionElements"] {{ display: none; }}
.cfpb-note {{ color: {MUTED}; font-size: .86rem; border-left: 2px solid {GOLD};
      padding: .2rem .7rem; margin: .4rem 0 1rem 0; }}
.cfpb-questions {{ background: {PANEL}; border: 1px solid {RULE}; border-left: 3px solid {GOLD};
      padding: .7rem 1rem .4rem 1rem; margin: .2rem 0 1rem 0; }}
.cfpb-questions .cfpb-q-title {{ color: {MUTED}; text-transform: uppercase; font-size: .74rem;
      letter-spacing: .08em; margin-bottom: .3rem; }}
.cfpb-questions ol {{ margin: 0 0 .3rem 1.1rem; padding: 0; }}
.cfpb-questions li {{ margin-bottom: .35rem; color: {IVORY}; }}
.cfpb-questions span {{ color: {MUTED}; font-size: .88rem; }}
.cfpb-scope {{ color: {MUTED}; font-size: .9rem; margin-top: -.2rem; }}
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
    """Midnight styling for an Altair chart: transparent background, quiet axes, serif text."""
    return (
        chart.properties(height=height, background=background)
        .configure_view(strokeOpacity=0)
        .configure_axis(
            labelColor=MUTED,
            titleColor=MUTED,
            gridColor=RULE,
            domainColor=RULE,
            tickColor=RULE,
            labelFont=SERIF,
            titleFont=SERIF,
            titleFontWeight="normal",
        )
        .configure_legend(
            labelColor=IVORY,
            titleColor=MUTED,
            labelFont=SERIF,
            titleFont=SERIF,
            orient="top",
            title=None,
        )
    )


def apply(st) -> None:
    """Inject the small stylesheet (serif headings, framed metrics, caption notes)."""
    st.markdown(CSS, unsafe_allow_html=True)


def note(st, text: str) -> None:
    """A quiet, gold-ruled caption under a chart: what is counted and how to read it."""
    st.markdown(f'<div class="cfpb-note">{text}</div>', unsafe_allow_html=True)
