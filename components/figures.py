"""Plotly figure builders shared by the pages."""

from __future__ import annotations

import math
import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import qualitative, sample_colorscale

from components.data import (
    CATEGORY_ORDER,
    ORDINAL_AZ,
    columns_for,
    fmt,
    is_numeric,
    label,
    sbp_level_name,
    sort_categories,
)

ACCENT = "#1f4e79"
NA_GREY = "#b0b7c3"
PALETTE = qualitative.Safe + qualitative.Plotly
MIN_PX, MAX_PX = 9, 38

# Domain/impact/topic display order (must match the Excel column names)
IMPACT_COLS = [
    "sri_impact_energy_efficiency_pct",
    "sri_impact_energy_flexibility_pct",
    "sri_impact_comfort_pct",
    "sri_impact_convenience_pct",
    "sri_impact_health_wellbeing_pct",
    "sri_impact_maintenance_pct",
    "sri_impact_information_pct",
]
DOMAIN_COLS = [
    "sri_domain_heating_pct",
    "sri_domain_dhw_pct",
    "sri_domain_cooling_pct",
    "sri_domain_ventilation_pct",
    "sri_domain_lighting_pct",
    "sri_domain_envelope_pct",
    "sri_domain_electricity_pct",
    "sri_domain_ev_charging_pct",
    "sri_domain_monitoring_control_pct",
]
KF_COLS = ["sri_kf1_building_pct", "sri_kf2_user_pct", "sri_kf3_grid_pct"]
SBP_TOPIC_COLS = [
    "sbp_enabling_technology_level",
    "sbp_indoor_environment_level",
    "sbp_energy_resources_level",
    "sbp_safety_reliability_level",
    "sbp_adaptability_level",
]


def short_label(col: str) -> str:
    """Label without the 'SRI impact – ' style prefix, for chart axes."""
    lab = label(col, with_unit=False)
    return lab.split(" – ", 1)[-1]


def empty_figure(message: str, height: int = 400) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message, showarrow=False, font=dict(size=15, color="#555"), xref="paper", yref="paper", x=0.5, y=0.5
    )
    fig.update_layout(
        height=height,
        xaxis_visible=False,
        yaxis_visible=False,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=10, t=10, b=10),
    )
    return fig


HOVER_LINE_CHARS = 70  # wrap long values (e.g. references) so the pop-up stays narrow
HOVER_MAX_CHARS = 240  # longer values are shortened with "…"


def _hover_line(text: str) -> str:
    """One pop-up line, wrapped on several lines (Plotly does not wrap hover text by itself)."""
    if len(text) > HOVER_MAX_CHARS:
        text = text[: HOVER_MAX_CHARS - 1].rstrip() + "…"
    return "<br>&nbsp;&nbsp;&nbsp;".join(textwrap.wrap(text, HOVER_LINE_CHARS)) or text


def hover_text(df: pd.DataFrame, extra_cols: list[str | None]) -> list[str]:
    cols = []
    for c in columns_for("hover") + [c for c in extra_cols if c]:
        if c not in cols and c not in ("building_name",):
            cols.append(c)
    texts = []
    for _, r in df.iterrows():
        lines = [f"<b>{r['building_name']}</b>"]
        for c in cols:
            v = r.get(c)
            txt = fmt(c, v)
            if c == "sbp_level" and txt != "n/a":
                txt = f"{txt} ({sbp_level_name(v)})"
            lines.append(_hover_line(f"{label(c, with_unit=False)}: {txt}"))
        texts.append("<br>".join(lines))
    return texts


def _scaled_sizes(values: pd.Series) -> np.ndarray:
    v = values.astype(float)
    vmin, vmax = np.nanmin(v), np.nanmax(v)
    if not np.isfinite(vmin) or vmax == vmin:
        return np.where(v.notna(), (MIN_PX + MAX_PX) / 2, MIN_PX - 2)
    s = MIN_PX + (MAX_PX - MIN_PX) * (v - vmin) / (vmax - vmin)  # works for negative values too
    return np.where(v.notna(), s, MIN_PX - 3)


def _auto_view(df: pd.DataFrame) -> tuple[dict, float]:
    lat, lon = df["latitude"].astype(float), df["longitude"].astype(float)
    center = {"lat": float((lat.min() + lat.max()) / 2), "lon": float((lon.min() + lon.max()) / 2)}
    extent = max(float(lon.max() - lon.min()), float(lat.max() - lat.min()) * 2.2, 0.02)
    zoom = max(1.0, min(12.0, math.log2(360 / extent) - 0.6))
    return center, zoom


def map_figure(
    df: pd.DataFrame,
    size_col: str | None,
    color_col: str | None,
    basemap: str = "carto-positron",
    colorscale: str = "Viridis",
    height: int = 620,
) -> go.Figure:
    df = df.dropna(subset=["latitude", "longitude"])
    if df.empty:
        return empty_figure("No buildings match the current filters.", height)
    sizes = _scaled_sizes(df[size_col]) if size_col else np.full(len(df), 16.0)
    texts = np.array(hover_text(df, [size_col, color_col]), dtype=object)
    fig = go.Figure()

    def add(mask, marker, name, showlegend=True):
        fig.add_trace(
            go.Scattermap(
                lat=df["latitude"].to_numpy()[mask],
                lon=df["longitude"].to_numpy()[mask],
                customdata=df["building_id"].to_numpy()[mask],
                hovertext=texts[mask],
                hovertemplate="%{hovertext}<extra></extra>",
                mode="markers",
                marker=marker,
                name=name,
                showlegend=showlegend,
            )
        )

    if color_col and is_numeric(color_col):
        vals = df[color_col].astype(float).to_numpy()
        has = ~np.isnan(vals)
        if has.any():
            add(
                has,
                dict(
                    size=sizes[has],
                    color=vals[has],
                    colorscale=colorscale,
                    opacity=0.85,
                    colorbar=dict(
                        title=dict(text=f"<b>{label(color_col)}</b>", side="right"),
                        tickfont=dict(weight="bold"),
                        thickness=14,
                    ),
                ),
                label(color_col, with_unit=False),
                showlegend=False,
            )
        if (~has).any():
            add(~has, dict(size=sizes[~has], color=NA_GREY, opacity=0.8), "n/a")
    else:
        groups = (
            df[color_col].fillna("n/a").astype(str) if color_col else pd.Series(["Buildings"] * len(df), index=df.index)
        ).to_numpy()
        for i, g in enumerate(sort_categories(color_col, set(groups))):
            m = groups == g
            add(m, dict(size=sizes[m], color=NA_GREY if g == "n/a" else PALETTE[i % len(PALETTE)], opacity=0.85), g)
    center, zoom = _auto_view(df)
    fig.update_layout(
        map=dict(style=basemap, center=center, zoom=zoom),
        height=height,
        margin=dict(l=0, r=0, t=0, b=0),
        legend=dict(
            title=dict(text=label(color_col, with_unit=False) if color_col else ""),
            bgcolor="rgba(255,255,255,0.85)",
            x=0.01,
            y=0.99,
            xanchor="left",
            yanchor="top",
        ),
        uirevision=f"{size_col}-{color_col}",  # keep zoom when only filters change
    )
    return fig


def scatter_figure(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str | None,
    trendline: bool = True,
    show_labels: bool = True,
    height: int = 560,
) -> tuple[go.Figure, str]:
    d = df.dropna(subset=[x, y])
    if d.empty:
        return empty_figure("No buildings have values for both selected parameters."), ""
    texts = hover_text(d, [x, y, color])
    fig = go.Figure()
    mode = "markers+text" if show_labels else "markers"
    marker_base = dict(size=13, line=dict(width=1, color="white"))
    if color and is_numeric(color):
        vals = d[color]
        fig.add_trace(
            go.Scatter(
                x=d[x],
                y=d[y],
                mode=mode,
                text=d["short_name"],
                textposition="top center",
                customdata=d["building_id"],
                hovertext=texts,
                hovertemplate="%{hovertext}<extra></extra>",
                marker=dict(
                    **marker_base,
                    color=vals,
                    colorscale="Viridis",
                    colorbar=dict(title=dict(text=label(color), side="right"), thickness=14),
                ),
                showlegend=False,
            )
        )
    else:
        groups = d[color].fillna("n/a").astype(str) if color else pd.Series(["Buildings"] * len(d), index=d.index)
        for i, g in enumerate(sort_categories(color, groups.unique())):
            m = (groups == g).to_numpy()
            fig.add_trace(
                go.Scatter(
                    x=d[x][m],
                    y=d[y][m],
                    mode=mode,
                    text=d["short_name"][m],
                    textposition="top center",
                    customdata=d["building_id"][m],
                    hovertext=np.array(texts)[m],
                    hovertemplate="%{hovertext}<extra></extra>",
                    name=g,
                    marker=dict(**marker_base, color=PALETTE[i % len(PALETTE)]),
                )
            )

    stats = f"n = {len(d)}"
    if len(d) >= 3 and d[x].nunique() > 1 and d[y].nunique() > 1:
        xv, yv = d[x].astype(float).to_numpy(), d[y].astype(float).to_numpy()
        r = float(np.corrcoef(xv, yv)[0, 1])
        slope, intercept = np.polyfit(xv, yv, 1)
        sign = "−" if intercept < 0 else "+"
        stats += f"  ·  Pearson r = {r:.2f}  ·  R² = {r * r:.2f}  ·  fit: y = {slope:.3g}·x {sign} {abs(intercept):.3g}"
        if trendline:
            xs = np.linspace(xv.min(), xv.max(), 50)
            fig.add_trace(
                go.Scatter(
                    x=xs,
                    y=slope * xs + intercept,
                    mode="lines",
                    name=f"Linear fit (R² = {r * r:.2f})",
                    line=dict(color="#444", dash="dash", width=1.5),
                    hoverinfo="skip",
                )
            )
    fig.update_layout(
        height=height,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=60, r=20, t=20, b=60),
        xaxis=dict(title=dict(text=label(x)), gridcolor="#e5e8ee", zerolinecolor="#c8ccd4"),
        yaxis=dict(title=dict(text=label(y)), gridcolor="#e5e8ee", zerolinecolor="#c8ccd4"),
        legend=dict(title=dict(text=label(color, with_unit=False) if color else ""), orientation="h", y=-0.18),
    )
    return fig, stats


# ----------------------------------------------------------------- single-building / comparison charts
# ----------------------------------------------------------------- distribution of one parameter
DIST_BINS = 10  # numeric parameters with more distinct values are grouped in this many equal-width classes
DIST_MAX_CATEGORIES = 15  # further categories are grouped as "Other"
NA_LABEL = "n/a"


def _round_edge(x: float, step: float) -> str:
    """Bin edge as short text, with just enough decimals for the bin width."""
    decimals = max(0, 1 - math.floor(math.log10(step))) if step > 0 else 0
    if abs(x) < 10000:  # no thousands separator for years and small numbers
        return f"{x:.{decimals}f}"
    return f"{x:,.{decimals}f}".replace(",", " ")


def _short(text: str, n: int = 40) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def distribution_counts(df: pd.DataFrame, col: str) -> pd.Series:
    """Number of buildings per category (categorical) or per class (numeric), in display order; 'n/a' = no value.

    Numeric parameters with at most DIST_BINS distinct values keep their values; otherwise they are grouped in
    DIST_BINS equal-width classes between the minimum and the maximum. Categories without a natural order are
    sorted by decreasing count, and the smallest ones beyond DIST_MAX_CATEGORIES are grouped as 'Other'.
    """
    values = df[col]
    n_missing = int(values.isna().sum())
    v = values.dropna()
    if is_numeric(col):
        v = pd.to_numeric(v, errors="coerce").dropna().astype(float)
        uniq = np.sort(v.unique())
        if len(uniq) <= DIST_BINS:
            counts = v.value_counts().reindex(uniq)
            counts.index = [fmt(col, x) for x in uniq]
        else:
            lo, hi = float(uniq[0]), float(uniq[-1])
            edges = np.linspace(lo, hi, DIST_BINS + 1)
            step = (hi - lo) / DIST_BINS
            idx = np.minimum(((v - lo) / step).astype(int), DIST_BINS - 1)
            counts = idx.value_counts().reindex(range(DIST_BINS), fill_value=0)
            counts.index = [
                f"{_round_edge(edges[i], step)} – {_round_edge(edges[i + 1], step)}" for i in range(DIST_BINS)
            ]
    else:
        counts = v.astype(str).value_counts()
        if col in CATEGORY_ORDER or col in ORDINAL_AZ:
            counts = counts.reindex(sort_categories(col, counts.index))
        if len(counts) > DIST_MAX_CATEGORIES:
            keep = counts.sort_values(ascending=False).index[: DIST_MAX_CATEGORIES - 1]
            other = counts[~counts.index.isin(keep)]
            counts = counts[counts.index.isin(keep)]
            counts[f"Other ({len(other)} categories)"] = int(other.sum())
    counts = counts.astype(int)
    if n_missing:
        counts[NA_LABEL] = n_missing
    return counts


def distribution_figures(
    df: pd.DataFrame, col: str | None, colorscale: str = "Viridis", height: int = 400
) -> tuple[go.Figure, go.Figure]:
    """Bar chart (number of buildings) and donut chart (share in %) of one parameter, with the same colours."""
    if not col or col not in df.columns or df.empty:
        msg = "Choose a parameter" if not col else "No buildings match the current filters."
        return empty_figure(msg, height), empty_figure(msg, height)
    counts = distribution_counts(df, col)
    graded = [c for c in counts.index if c != NA_LABEL]
    colors = sample_colorscale(colorscale, list(np.linspace(0, 1, len(graded)))) if len(graded) > 1 else [ACCENT]
    color_of = dict(zip(graded, colors))
    color_of[NA_LABEL] = NA_GREY
    full = list(counts.index)
    labels = [_short(str(c)) for c in full]  # long categories (e.g. references) shortened on axes and legend
    if len(set(labels)) < len(labels):  # two categories shortened to the same text: keep them apart
        labels = [f"{lab} ({i + 1})" for i, lab in enumerate(labels)]
    marker_colors = [color_of[c] for c in full]
    name = label(col)

    bars = go.Figure(
        go.Bar(
            x=labels,
            y=counts.values,
            customdata=full,
            marker_color=marker_colors,
            text=counts.values,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{customdata}<br>%{y} building(s)<extra></extra>",
        )
    )
    bars.update_layout(
        height=height,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=60, r=20, t=30, b=90),
        xaxis=dict(title=dict(text=name), type="category", tickangle=-30 if len(labels) > 6 else 0),
        yaxis=dict(title=dict(text="Number of buildings (n)"), gridcolor="#e5e8ee", rangemode="tozero"),
        showlegend=False,
    )

    pie = go.Figure(
        go.Pie(
            labels=labels,
            values=counts.values,
            customdata=full,
            hole=0.55,
            sort=False,
            direction="clockwise",
            marker=dict(colors=marker_colors, line=dict(color="white", width=1)),
            textinfo="percent",
            textposition="inside",
            insidetextorientation="horizontal",
            hovertemplate="%{customdata}<br>%{value} building(s) · %{percent}<extra></extra>",
        )
    )
    pie.update_layout(
        height=height,
        paper_bgcolor="white",
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(title=dict(text=f"<b>{name}</b>"), orientation="v", x=1.02, y=0.5, yanchor="middle"),
        annotations=[dict(text=f"n = {int(counts.sum())}", showarrow=False, font=dict(size=15), x=0.5, y=0.5)],
        uniformtext=dict(minsize=9, mode="hide"),
    )
    return bars, pie


def bar_scores(row: pd.Series, cols: list[str], title: str, unit_range=(-50, 100), height=340) -> go.Figure:
    cols = [c for c in cols if c in row.index]
    vals = [row[c] for c in cols]
    if all(pd.isna(v) for v in vals):
        return empty_figure("Not available for this building", height)
    names = [short_label(c) for c in cols]
    colors = [NA_GREY if pd.isna(v) else ("#c0504d" if v < 0 else ACCENT) for v in vals]
    text = ["not assessed" if pd.isna(v) else f"{v:.1f}" for v in vals]
    fig = go.Figure(
        go.Bar(
            x=[0 if pd.isna(v) else v for v in vals],
            y=names,
            orientation="h",
            marker_color=colors,
            text=text,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{text}<extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)),
        height=height,
        xaxis=dict(range=list(unit_range), gridcolor="#e5e8ee", zerolinecolor="#888"),
        yaxis=dict(autorange="reversed"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=40, t=40, b=30),
    )
    return fig


def heatmap_detailed(detail: pd.DataFrame, height=420) -> go.Figure:
    if detail.empty:
        return empty_figure("No detailed domain × impact matrix available for this building", height)
    piv = detail.pivot_table(index="domain", columns="impact", values="score_pct", aggfunc="first", sort=False)
    fig = go.Figure(
        go.Heatmap(
            z=piv.values,
            x=piv.columns,
            y=piv.index,
            colorscale="RdYlGn",
            zmin=-50,
            zmax=100,
            text=np.vectorize(lambda v: "" if pd.isna(v) else f"{v:.0f}")(piv.values),
            texttemplate="%{text}",
            hovertemplate="%{y} × %{x}: %{z:.1f} %<extra></extra>",
            colorbar=dict(title=dict(text="%"), thickness=12),
        )
    )
    fig.update_layout(
        title=dict(text="Detailed SRI scores: technical domain × impact criterion [%]", x=0, font=dict(size=15)),
        height=height,
        yaxis=dict(autorange="reversed"),
        xaxis=dict(tickangle=-25),
        margin=dict(l=10, r=10, t=40, b=80),
        paper_bgcolor="white",
    )
    return fig


def radar(df: pd.DataFrame, cols: list[str], title: str, rng=(0, 100), height=430) -> go.Figure:
    cols = [c for c in cols if c in df.columns]
    if df.empty or not cols:
        return empty_figure("Select buildings to compare", height)
    theta = [short_label(c) for c in cols]
    fig = go.Figure()
    for i, (_, r) in enumerate(df.iterrows()):
        vals = [r[c] for c in cols]
        if all(pd.isna(v) for v in vals):
            continue
        vals = [None if pd.isna(v) else v for v in vals]
        fig.add_trace(
            go.Scatterpolar(
                r=vals + vals[:1],
                theta=theta + theta[:1],
                name=r["short_name"],
                fill="toself",
                opacity=0.55,
                line=dict(color=PALETTE[i % len(PALETTE)]),
                connectgaps=True,
            )
        )
    if not fig.data:
        return empty_figure("No data for the selected buildings", height)
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)),
        height=height,
        polar=dict(radialaxis=dict(range=list(rng), gridcolor="#dde"), angularaxis=dict(gridcolor="#dde")),
        legend=dict(orientation="h", y=-0.12),
        margin=dict(l=40, r=40, t=50, b=40),
        paper_bgcolor="white",
    )
    return fig


def grouped_bars(df: pd.DataFrame, cols: list[str], title: str, rng=None, height=420) -> go.Figure:
    cols = [c for c in cols if c in df.columns]
    if df.empty:
        return empty_figure("Select buildings to compare", height)
    names = [short_label(c) for c in cols]
    fig = go.Figure()
    for i, (_, r) in enumerate(df.iterrows()):
        fig.add_trace(
            go.Bar(x=names, y=[r[c] for c in cols], name=r["short_name"], marker_color=PALETTE[i % len(PALETTE)])
        )
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)),
        barmode="group",
        height=height,
        plot_bgcolor="white",
        paper_bgcolor="white",
        yaxis=dict(gridcolor="#e5e8ee", range=rng),
        xaxis=dict(tickangle=-25),
        legend=dict(orientation="h", y=1.12),
        margin=dict(l=50, r=10, t=70, b=90),
    )
    return fig


def location_map(row: pd.Series, height=None) -> go.Figure:
    """Single-building map. height=None lets the map fill its container (see .map-fill in style.css)."""
    if pd.isna(row.get("latitude")) or pd.isna(row.get("longitude")):
        return empty_figure("No coordinates", height)
    fig = go.Figure(
        go.Scattermap(
            lat=[row["latitude"]],
            lon=[row["longitude"]],
            mode="markers",
            marker=dict(size=16, color=ACCENT),
            hovertext=[row["building_name"]],
            hovertemplate="%{hovertext}<extra></extra>",
        )
    )
    fig.update_layout(
        map=dict(style="carto-positron", center={"lat": row["latitude"], "lon": row["longitude"]}, zoom=11),
        height=height,
        margin=dict(l=0, r=0, t=0, b=0),
    )
    return fig
