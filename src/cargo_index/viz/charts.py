"""Figures for the writeup. Each chart is exported as PNG (matplotlib) and HTML (plotly).

Colour follows the entity: each lane gets a fixed slot from ``LANE_ORDER`` so a
lane keeps its colour across every chart, whatever subset is shown.
"""

from __future__ import annotations

import calendar
import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import polars as pl

from cargo_index.config import Config

log = logging.getLogger(__name__)

# Reference categorical palette (light mode), fixed order.
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
TEXT, TEXT_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

# Lanes shown on charts, in colour-slot order (treatment first, then controls / redeployment targets).
LANE_ORDER = ["CN_HK->US", "CN_HK->EUROPE", "CN_HK->ASIA_OTHER", "CN_HK->LATAM", "CN_HK->MIDEAST",
              "ANC->US", "EUROPE->US", "US->US"]
LANE_COLOR = dict(zip(LANE_ORDER, PALETTE))


def _style(ax, title: str, ylabel: str):
    ax.set_facecolor(SURFACE)
    ax.figure.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", color=TEXT, fontsize=12)
    ax.set_ylabel(ylabel, color=TEXT_2)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.tick_params(colors=TEXT_2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)


def _events(cfg: Config, ax=None, fig=None):
    for e in cfg["events"]:
        if ax is not None:
            ax.axvline(e["date"], color=TEXT_2, linewidth=1, linestyle="--")
            ax.annotate(e["label"], (e["date"], 1), xycoords=("data", "axes fraction"), rotation=90,
                        va="top", ha="right", fontsize=8, color=TEXT_2)
        if fig is not None:
            fig.add_vline(x=str(e["date"]), line_dash="dash", line_color=TEXT_2, line_width=1)
            fig.add_annotation(x=str(e["date"]), y=1, yref="paper", text=e["label"], showarrow=False,
                               textangle=-90, xanchor="right", yanchor="top", font={"size": 10, "color": TEXT_2})


def _save(fig_mpl, fig_ply, out: Path, name: str, hovermode: str = "x unified"):
    fig_mpl.savefig(out / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig_mpl)
    fig_ply.update_layout(template="simple_white", paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
                          font={"color": TEXT}, hovermode=hovermode)
    fig_ply.write_html(out / f"{name}.html", include_plotlyjs="cdn")


def weekly_departures(cfg: Config, out: Path) -> None:
    c = pl.read_parquet(cfg.path("processed") / "index" / "weekly_lane_counts.parquet")
    w = c.filter(pl.col("lane").is_in(LANE_ORDER)).group_by("week", "lane").agg(pl.col("n_departures").sum()).sort("week")
    fig, ax = plt.subplots(figsize=(10, 5))
    ply = go.Figure()
    for lane in LANE_ORDER:
        d = w.filter(pl.col("lane") == lane)
        if not d.height:
            continue
        ax.plot(d["week"], d["n_departures"], color=LANE_COLOR[lane], linewidth=2, label=lane)
        ply.add_trace(go.Scatter(x=d["week"], y=d["n_departures"], name=lane, mode="lines",
                                 line={"color": LANE_COLOR[lane], "width": 2}))
    _style(ax, "Weekly freighter departures by lane (observed in ADS-B)", "departures / week")
    ax.legend(frameon=False, fontsize=9, labelcolor=TEXT_2)
    _events(cfg, ax=ax, fig=ply)
    ply.update_layout(title="Weekly freighter departures by lane", yaxis_title="departures / week")
    _save(fig, ply, out, "02_weekly_departures_by_lane")


def weight_index(cfg: Config, out: Path) -> None:
    f = cfg.path("processed") / "index" / "weekly_lane_weight.parquet"
    if not f.exists():
        return
    w = pl.read_parquet(f).group_by("week", "lane").agg(
        pl.col("m_idx_median").median(), pl.col("m_idx_p25").median(), pl.col("m_idx_p75").median(), pl.col("n").sum()
    ).filter(pl.col("lane").is_in(LANE_ORDER)).sort("week")
    fig, ax = plt.subplots(figsize=(10, 5))
    ply = go.Figure()
    for lane in LANE_ORDER:
        d = w.filter(pl.col("lane") == lane)
        if not d.height:
            continue
        col = LANE_COLOR[lane]
        ax.fill_between(d["week"], d["m_idx_p25"], d["m_idx_p75"], color=col, alpha=0.15, linewidth=0)
        ax.plot(d["week"], d["m_idx_median"], color=col, linewidth=2, label=lane)
        ply.add_trace(go.Scatter(x=d["week"], y=d["m_idx_median"], name=lane, mode="lines",
                                 line={"color": col, "width": 2}, customdata=d["n"],
                                 hovertemplate="%{y:.2f} (n=%{customdata})"))
    _style(ax, "Takeoff-weight index by departure lane (median, IQR band)", "m_idx (within-type robust z)")
    ax.legend(frameon=False, fontsize=9, labelcolor=TEXT_2)
    _events(cfg, ax=ax, fig=ply)
    ply.update_layout(title="Takeoff-weight index by lane", yaxis_title="m_idx")
    _save(fig, ply, out, "04_weight_index_by_lane")


def type_distributions(cfg: Config, out: Path) -> None:
    f = cfg.path("processed") / "takeoffs_all.parquet"
    if not f.exists():
        return
    to = pl.read_parquet(f)
    types = to.group_by("typecode").len().filter(pl.col("len") >= 10).sort("len", descending=True)["typecode"].to_list()
    fig, ax = plt.subplots(figsize=(10, 5))
    ply = go.Figure()
    for i, t in enumerate(types[: len(PALETTE)]):
        v = to.filter(pl.col("typecode") == t)["tas_lof"].drop_nulls()
        ax.hist(v, bins=30, histtype="step", linewidth=2, color=PALETTE[i], label=f"{t} (n={len(v)})")
        ply.add_trace(go.Histogram(x=v, name=t, marker_color=PALETTE[i], opacity=0.6))
    _style(ax, "Liftoff true airspeed by type", "departures")
    ax.set_xlabel("TAS at liftoff (kt)", color=TEXT_2)
    ax.legend(frameon=False, fontsize=9, labelcolor=TEXT_2)
    ply.update_layout(barmode="overlay", title="Liftoff TAS by type", xaxis_title="kt")
    _save(fig, ply, out, "07_liftoff_tas_by_type")


# Coverage heatmap (Chart 1): binned usable takeoffs/day. Ordinal blue ramp (steps 250..700,
# validated: light end clears 2:1 on the surface); "none" is a neutral grey, not a ramp step.
COVERAGE_BINS = [0.0, 1.0, 5.0, 20.0, 50.0]  # lower edges of the ramp bins; 0 itself is "none"
COVERAGE_LABELS = ["none", "<1", "1–5", "5–20", "20–50", "≥50"]
COVERAGE_COLORS = ["#efefef", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
COVERAGE_GROUPS = [("treatment", "China / HK origins"), ("waypoint", "Anchorage"), ("us_dest", "US"),
                   ("control", "Europe (control)"), ("other_asia", "Other Asia")]


def _coverage_bin(v: float) -> int:
    return 0 if v <= 0 else 1 + sum(v >= b for b in COVERAGE_BINS[1:])


def coverage_monthly(cfg: Config) -> pl.DataFrame:
    """Usable takeoffs and ground-observed departures per sample day, per target airport and month.

    The denominator is the number of ingested sample days in the month, so an airport-month
    with no departures at all still counts as zero rather than disappearing.
    """
    proc = cfg.path("processed")
    days = (pl.read_parquet(proc / "flights_all.parquet").select(pl.col("date").cast(pl.Date)).unique()
            .with_columns(month=pl.col("date").dt.truncate("1mo")).group_by("month").agg(n_days=pl.len()))
    cov = (pl.read_parquet(proc / "qc" / "coverage_airport_day.parquet")
           .with_columns(month=pl.col("date").cast(pl.Date).dt.truncate("1mo"))
           .group_by("origin", "month").agg(pl.col("n_takeoffs").sum(), pl.col("n_dep_seen_on_ground").sum(),
                                            pl.col("n_departures").sum()))
    grid = pl.DataFrame({"origin": cfg.target_airports}).join(days, how="cross")
    out = (grid.join(cov, on=["origin", "month"], how="left").fill_null(0)
           .with_columns(takeoffs_per_day=pl.col("n_takeoffs") / pl.col("n_days"),
                         ground_deps_per_day=pl.col("n_dep_seen_on_ground") / pl.col("n_days"),
                         deps_per_day=pl.col("n_departures") / pl.col("n_days"))
           .sort("origin", "month"))
    out.write_csv(proc / "qc" / "coverage_airport_month.csv")
    return out


def coverage_by_month(cfg: Config, out: Path) -> None:
    import numpy as np
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.patches import Patch

    m = coverage_monthly(cfg)
    months = sorted(m["month"].unique().to_list())
    iata = dict(pl.read_parquet(cfg.path("ref") / "airports.parquet").select("icao", "iata").iter_rows())
    rows, group_spans = [], []
    for key, label in COVERAGE_GROUPS:
        aps = cfg["airports"][key]
        group_spans.append((label, len(rows), len(rows) + len(aps)))
        rows += aps
    ylab = [f"{iata.get(a) or a} · {a}" for a in rows]
    val = {(o, mo): v for o, mo, v in m.select("origin", "month", "takeoffs_per_day").iter_rows()}
    z = np.array([[val.get((a, mo), 0.0) for mo in months] for a in rows])
    zb = np.vectorize(_coverage_bin)(z)

    def xpos(d):  # month index + fraction of the month, so event lines sit on their day
        i = next(k for k, mo in enumerate(months) if (mo.year, mo.month) == (d.year, d.month))
        return i + (d.day - 1) / calendar.monthrange(d.year, d.month)[1]

    title = "Usable freighter takeoffs per day, by airport and month (adsb.lol, 1st & 15th sample days)"
    fig, ax = plt.subplots(figsize=(13, 9))
    cmap = ListedColormap(COVERAGE_COLORS)
    ax.pcolormesh(np.arange(len(months) + 1), np.arange(len(rows) + 1), zb, cmap=cmap,
                  norm=BoundaryNorm(np.arange(len(COVERAGE_COLORS) + 1) - 0.5, cmap.N),
                  edgecolors=SURFACE, linewidth=1.5)
    ax.invert_yaxis()
    _style(ax, title, "")
    ax.set_title(title, loc="left", color=TEXT, fontsize=12, pad=22)
    ax.grid(False)
    ax.set_yticks(np.arange(len(rows)) + 0.5, ylab, fontsize=8)
    jan = [i for i, mo in enumerate(months) if mo.month in (1, 7)]
    ax.set_xticks([i + 0.5 for i in jan], [months[i].strftime("%b %Y") for i in jan], fontsize=8)
    for label, a, b in group_spans:
        if a:
            ax.axhline(a, color=TEXT_2, linewidth=0.8)
        ax.annotate(label, (1.005, (a + b) / 2), xycoords=("axes fraction", "data"), va="center",
                    fontsize=8, color=TEXT_2)
    for k, e in enumerate(cfg["events"]):  # alternate sides so neighbouring event labels don't collide
        x = xpos(e["date"])
        ax.axvline(x, color=TEXT, linewidth=1, linestyle="--")
        ax.annotate(e["label"], (x, 1.005), xycoords=("data", "axes fraction"), ha="right" if k % 2 == 0 else "left",
                    va="bottom", fontsize=8, color=TEXT, xytext=(-3 if k % 2 == 0 else 3, 0), textcoords="offset points")
    ax.legend(handles=[Patch(facecolor=c, edgecolor=GRID, label=lab) for c, lab in zip(COVERAGE_COLORS, COVERAGE_LABELS)],
              title="takeoffs / day", ncols=len(COVERAGE_LABELS), frameon=False, fontsize=8, title_fontsize=8,
              loc="upper left", bbox_to_anchor=(0, -0.06), labelcolor=TEXT_2)
    for s in ax.spines.values():
        s.set_visible(False)

    n = len(COVERAGE_COLORS)
    scale = [[k / n, c] for i, c in enumerate(COVERAGE_COLORS) for k in (i, i + 1)]
    xs = [mo.isoformat() for mo in months]
    dep = {(o, mo): (g, d) for o, mo, g, d in m.select("origin", "month", "ground_deps_per_day", "deps_per_day").iter_rows()}
    cd = [[[f"{z[r, c]:.1f}", f"{dep[(a, mo)][0]:.1f}", f"{dep[(a, mo)][1]:.1f}"] for c, mo in enumerate(months)]
          for r, a in enumerate(rows)]
    ply = go.Figure(go.Heatmap(
        x=xs, y=ylab, z=zb, customdata=cd, colorscale=scale, zmin=-0.5, zmax=n - 0.5, xgap=2, ygap=2,
        colorbar={"title": "takeoffs/day", "tickvals": list(range(n)), "ticktext": COVERAGE_LABELS},
        hovertemplate="%{y}, %{x|%b %Y}<br>usable takeoffs/day: %{customdata[0]}"
                      "<br>departures seen on ground/day: %{customdata[1]}"
                      "<br>departures (any evidence)/day: %{customdata[2]}<extra></extra>"))
    for k, e in enumerate(cfg["events"]):
        d = e["date"]
        ply.add_vline(x=d.isoformat(), line_dash="dash", line_color=TEXT, line_width=1)
        ply.add_annotation(x=d.isoformat(), y=1.02, yref="paper", text=e["label"], showarrow=False,
                           xanchor="right" if k % 2 == 0 else "left", font={"size": 10, "color": TEXT})
    ply.update_yaxes(autorange="reversed")
    ply.update_layout(title=title, height=800)
    _save(fig, ply, out, "01_coverage_by_month", hovermode="closest")


def build_all(cfg: Config) -> None:
    out = cfg.path("figures")
    coverage_by_month(cfg, out)
    weekly_departures(cfg, out)
    weight_index(cfg, out)
    type_distributions(cfg, out)
    log.info("charts written to %s", out)
