import pandas as pd
import plotly.graph_objects as go
from i18n import t

_STATUS_COLOR = {
    "Within Reference Range": "#17734F",
    "Above Reference Range": "#A4490F",
    "Below Reference Range": "#1D5A9E",
    "Unable to Determine": "#5A6564",
}


def build_trend_chart(series: list[dict], test_name: str, lang: str) -> go.Figure:
    df = pd.DataFrame(series)
    unit = next((u for u in df["unit"] if u), "")
    fig = go.Figure()

    # Reference band from the most recent report that has one (one-sided ranges use the axis edge).
    ref = df.dropna(subset=["ref_min", "ref_max"], how="all").tail(1)
    if not ref.empty:
        lo, hi = ref.iloc[0]["ref_min"], ref.iloc[0]["ref_max"]
        lo = df["value"].min() * 0.8 if pd.isna(lo) else lo
        hi = df["value"].max() * 1.2 if pd.isna(hi) else hi
        fig.add_hrect(
            y0=lo, y1=hi, fillcolor="#17734F", opacity=0.10, line_width=0,
            annotation_text=t(lang, "trend_ref"), annotation_position="top left",
            annotation_font=dict(size=11, color="#17734F"),
        )  # fmt: skip

    fig.add_trace(
        go.Scatter(
            x=df["date"], y=df["value"], mode="lines+markers",
            line=dict(color="#0F5E5A", width=3, shape="spline", smoothing=0.5),
            marker=dict(size=12, color=[_STATUS_COLOR[s] for s in df["status"]],
                        line=dict(color="#FFFDF8", width=2)),
            name=t(lang, "trend_value"),
            hovertemplate="%{x|%d %b %Y}<br><b>%{y:g}</b> " + unit + "<extra></extra>",
        )
    )  # fmt: skip
    fig.update_layout(
        title=dict(text=f"{test_name}" + (f" ({unit})" if unit else ""), x=0,
                   font=dict(family="Fraunces, serif", size=20, color="#18302F")),
        height=380, margin=dict(l=10, r=10, t=60, b=10), showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#18302F"),
        xaxis=dict(showgrid=False, type="date"),
        yaxis=dict(gridcolor="#E4DDCB", zeroline=False),
    )  # fmt: skip
    return fig
