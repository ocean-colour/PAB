"""
Global figures for the AWOC 2026 talk (``papers/bbp/prompts/talks/aw2026_global.md``).

Figures:
    fig_global_matchups.png -- where PACE and BGC-Argo match up (dx < 10 km,
                               dt < 3 h), coloured by the float's mixed-layer
                               Chl (raw CHLA, log scale).
    fig_global_bbp_delta.png -- the PACE vs Argo b_bp(700) relative difference
                               delta = 100 (PACE - Argo) / Argo at each matchup
                               (the metric of fig_bbp_differential_adg.png),
                               diverging colour scale (Q&A/Differential).
    fig_global_chl_delta.png -- the PACE (BING) / Argo (adjusted CHLA)
                               mixed-layer Chl ratio at each matchup, on a
                               log scale from 0.1 to 10 (Q&A/Chl).

Data come from the live v2.1 PAB database (``$PAB_DATA_DIR/v2/pab.db``).
Needs cartopy and cmocean (both in ocean14).

Usage:
    python papers/bbp/talks/AWOC2026/fig_global.py
    python papers/bbp/talks/AWOC2026/fig_global.py --db /path/to/pab.db --out-dir ~/Desktop/awoc/
    python papers/bbp/talks/AWOC2026/fig_global.py --dx-max 10 --dt-max 3
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import cmocean
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pab.config import DATA_DIR

# The b_bp matchup sample and the delta metric of the head-to-head slides
# (same directory as this script), so the map and fig_bbp_differential_adg.png
# use exactly the same matchups and definition.
import fig_bbp_h2h as h2h

# ── defaults ──────────────────────────────────────────────────────────────────

#: The v2.1 release database.
DEFAULT_DB = Path(DATA_DIR) / "v2" / "pab.db"

#: Output directory: next to this script.
DEFAULT_OUT_DIR = Path(__file__).resolve().parent

#: Matchup definition (doc "Context"): separation and time difference.
DX_MAX_KM = 10.0
DT_MAX_H = 3.0

#: Chl colour scale (Q2): log10, clipped, cmocean "algae".
CHL_LIM = (0.01, 3.0)       # mg m^-3
CMAP_CHL = cmocean.cm.algae

#: Pacific-centred map (Q6). -155 puts the seam at 25°E (Aegean / Libya /
#: South Africa), the longitude that cuts the fewest matchups (4 within 2°).
CENTRAL_LON = -155.0

#: delta colour scale (Q&A/Differential Q1, Q2): cmocean "balance", linear in
#: percent, clipped to -100 ... +200 with the neutral colour at 0
#: (TwoSlopeNorm), so the bounded negative side and the long positive tail
#: each get half the colour bar.
DELTA_LIM = (-100.0, 200.0)     # percent
CMAP_DELTA = cmocean.cm.balance

#: Dot edge of the delta map (Q&A/Differential Q9): the neutral middle of
#: "balance" is near-white, so the near-agreement dots (|delta| < ~15 %) need a
#: darker, thicker edge than the Chl map's (0.2 pt, #33333355) to stand out
#: from the pale ocean. This figure only; the shared map style is unchanged.
DELTA_EDGE = "#333333cc"
DELTA_EDGE_LW = 0.45

#: Chl ratio colour scale (Q&A/Chl Q2 b, Q7, Q10): PACE/Argo on a log scale
#: symmetric about 1 (+/-1 dex), cmocean "balance" (blue = PACE low).
CHL_RATIO_LIM = (0.1, 10.0)

#: The PACE Chl: the BING posterior median of the v2.1 fit (Q&A/Chl).
PAB_VERSION = "2.1"
BING_CHL_QUANTITY = "BING_ExpBPow_chl"

RC = {
    "font.size": 11, "axes.titlesize": 12, "figure.dpi": 150,
    "savefig.dpi": 200,
}


# ── data ──────────────────────────────────────────────────────────────────────

def load_matchups(db=None, dx_max: float = DX_MAX_KM,
                  dt_max: float = DT_MAX_H) -> pd.DataFrame:
    """Matchups within ``dx_max`` km and ``dt_max`` h, with float position and
    mixed-layer Chl.

    Args:
        db: Path to ``pab.db``; default :data:`DEFAULT_DB`.
        dx_max: Maximum float-to-pixel separation (km).
        dt_max: Maximum |float time - granule time| (h). ``dtime_hours`` is
            stored as an absolute value.

    Returns:
        One row per matchup: ``matchup_id``, ``profile_id``, ``wmo``,
        ``latitude``, ``longitude``, ``time``, ``distance_km``,
        ``dtime_hours``, ``chla`` (raw mixed-layer CHLA, mg m^-3; Q1) and
        ``chla_adjusted`` (kept for reference, not plotted).
    """
    con = sqlite3.connect(db or DEFAULT_DB)
    df = pd.read_sql(
        """SELECT m.matchup_id, m.profile_id, p.wmo, p.latitude, p.longitude,
                  p.time, m.distance_km, m.dtime_hours,
                  s.chla, s.chla_adjusted
           FROM matchups m
           JOIN profiles p USING (profile_id)
           LEFT JOIN mld_summary s USING (profile_id)
           WHERE m.distance_km < ? AND m.dtime_hours < ?""",
        con, params=(dx_max, dt_max),
    )
    con.close()
    return df


def load_bbp_delta(db=None, dx_max: float = DX_MAX_KM,
                   dt_max: float = DT_MAX_H) -> pd.DataFrame:
    """The b_bp(700) matchups of the head-to-head slides, with positions and delta.

    Uses :func:`fig_bbp_h2h.load_matchups` (successful v2.1 BING fit on the
    rank-1 pixel, b_bp > 0 on both sides, float 5907147 masked) and
    :func:`fig_bbp_h2h.delta`, then adds the float position from ``profiles``.

    Args:
        db: Path to ``pab.db``; default :data:`DEFAULT_DB`.
        dx_max, dt_max: The matchup definition (km, h).

    Returns:
        One row per matchup: the columns of ``fig_bbp_h2h.load_matchups``
        plus ``latitude``, ``longitude`` and ``delta_pct`` =
        100 (PACE - Argo) / Argo.
    """
    db = db or DEFAULT_DB
    df = h2h.load_matchups(db, dx_max=dx_max, dt_max=dt_max)
    con = sqlite3.connect(db)
    pos = pd.read_sql(
        """SELECT m.matchup_id, p.latitude, p.longitude
           FROM matchups m JOIN profiles p USING (profile_id)""", con)
    con.close()
    df = df.merge(pos, on="matchup_id", how="left", validate="one_to_one")
    df["delta_pct"] = 100.0 * h2h.delta(df)
    return df


def load_chl_ratio(db=None, dx_max: float = DX_MAX_KM,
                   dt_max: float = DT_MAX_H) -> pd.DataFrame:
    """Matchups with both a PACE (BING) Chl and a positive adjusted Argo Chl.

    Starts from :func:`load_matchups` (the sample of the matchup map) and
    adds the BING posterior-median Chl of the successful v2.1 fit (one fit
    per matchup, on the rank-1 pixel). Matchups with no adjusted CHLA,
    adjusted CHLA <= 0 or no BING fit are dropped, with no floor
    (Q&A/Chl Q1, Q3). Float 5907147 is kept (Q4), as are the very low BING
    Chl values (Q5).

    Args:
        db: Path to ``pab.db``; default :data:`DEFAULT_DB`.
        dx_max, dt_max: The matchup definition (km, h).

    Returns:
        One row per matchup: the columns of :func:`load_matchups` plus
        ``chl_pace`` (mg m^-3) and ``ratio`` = chl_pace / chla_adjusted.
    """
    db = db or DEFAULT_DB
    df = load_matchups(db, dx_max=dx_max, dt_max=dt_max)
    con = sqlite3.connect(db)
    bing = pd.read_sql(
        """SELECT f.matchup_id, r.value AS chl_pace
           FROM fits f
           JOIN fit_results r ON r.fit_id = f.fit_id AND r.quantity = ?
           WHERE f.algorithm = 'BING' AND f.pab_version = ? AND f.success = 1""",
        con, params=(BING_CHL_QUANTITY, PAB_VERSION))
    con.close()
    df = df.merge(bing, on="matchup_id", how="left", validate="one_to_one")
    df = df[(df["chla_adjusted"] > 0) & (df["chl_pace"] > 0)].copy()
    df["ratio"] = df["chl_pace"] / df["chla_adjusted"]
    return df.reset_index(drop=True)


# ── map helpers ───────────────────────────────────────────────────────────────

def _base_map(ax):
    """Land, ocean, coastline and a light graticule.

    A copy of ``papers/bbp/plot_global_maps._base_map`` (Q3), so the talk
    figure does not change if the paper's map style does.
    """
    ax.add_feature(cfeature.LAND, facecolor="#d9d9d9", zorder=0)
    ax.add_feature(cfeature.OCEAN, facecolor="#f0f4f8", zorder=0)
    ax.add_feature(cfeature.COASTLINE, linewidth=0.4, zorder=1)
    ax.gridlines(draw_labels=False, linewidth=0.3, color="#aaaaaa",
                 alpha=0.5, linestyle="--")
    ax.spines["geo"].set_linewidth(0.8)


# ── figures ───────────────────────────────────────────────────────────────────

def fig_global_matchups(df: pd.DataFrame, out=None, chl_lim=CHL_LIM,
                        dx_max: float = DX_MAX_KM, dt_max: float = DT_MAX_H,
                        central_lon: float = CENTRAL_LON):
    """Global map of the matchups, coloured by raw mixed-layer Chl.

    Chl is drawn on a log10 scale clipped to ``chl_lim``; values outside it
    (including Chl ≤ 0, i.e. dark-offset noise in oligotrophic water) take
    the end colours, and the colour bar's arrows say so. Profiles with no
    CHLA at all are drawn as small grey markers so every matchup appears.

    Args:
        df: Output of :func:`load_matchups`.
        out: Path to save the PNG; nothing is saved if ``None``.
        chl_lim: (min, max) of the colour scale (mg m^-3).
        dx_max, dt_max: The matchup definition, for the title.
        central_lon: Central longitude of the Mollweide map (deg E).

    Returns:
        The matplotlib Figure.
    """
    lo, hi = chl_lim
    has = df["chla"].notna()
    d = df[has].copy()
    d["chl_plot"] = d["chla"].clip(lo, hi)    # ≤ 0 and tiny values -> lo
    d = d.sort_values("chl_plot")             # high Chl drawn on top
    n, nf = len(df), df["wmo"].nunique()

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(12, 6))
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.Mollweide(central_longitude=central_lon))
        _base_map(ax)
        ax.set_global()

        # matchups with no CHLA: grey, underneath
        if (~has).any():
            ax.scatter(df.loc[~has, "longitude"], df.loc[~has, "latitude"],
                       s=6, c="#8a8a8a", linewidths=0, alpha=0.8,
                       transform=ccrs.PlateCarree(), zorder=2,
                       label=f"no CHLA (N = {(~has).sum():,})")

        sc = ax.scatter(d["longitude"], d["latitude"], c=d["chl_plot"],
                        cmap=CMAP_CHL, norm=mpl.colors.LogNorm(lo, hi),
                        s=10, linewidths=0.2, edgecolors="#33333355",
                        transform=ccrs.PlateCarree(), zorder=3,
                        rasterized=True)

        cbar = fig.colorbar(sc, ax=ax, orientation="vertical", extend="both",
                            fraction=0.03, pad=0.03, shrink=0.85)
        cbar.set_label(r"Argo mixed-layer Chl (mg m$^{-3}$)", rotation=270,
                       labelpad=16)
        cbar.ax.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%g"))

        if (~has).any():
            ax.legend(loc="lower left", frameon=False, fontsize=9)
        ax.set_title(
            f"PACE–BGC-Argo matchups (dx < {dx_max:g} km, dt < {dt_max:g} h), "
            f"N = {n:,}, {nf} floats")

    if out is not None:
        fig.savefig(out, bbox_inches="tight")
    return fig


def fig_global_bbp_delta(df: pd.DataFrame, out=None, delta_lim=DELTA_LIM,
                         central_lon: float = CENTRAL_LON, seed: int = 1,
                         show_median: bool = True):
    """Global map of delta = 100 (PACE - Argo) / Argo for b_bp(700).

    Every matchup is drawn (Q4), with delta clipped to ``delta_lim``; the
    colour bar's arrow marks the clipping (delta >= -100 by construction, so
    only the upper end can be exceeded). The colour map is diverging and
    neutral at delta = 0 (Q1, Q2). The dots are drawn in a seeded random
    order (Q3), so neither sign systematically hides the other. No title:
    the slide carries it (Q5).

    Args:
        df: Output of :func:`load_bbp_delta`.
        out: Path to save the PNG; nothing is saved if ``None``.
        delta_lim: (min, max) of the colour scale (percent); 0 must lie inside.
        central_lon: Central longitude of the Mollweide map (deg E).
        seed: Seed of the drawing order.
        show_median: Write N and the median delta in the lower-left corner.

    Returns:
        The matplotlib Figure.
    """
    lo, hi = delta_lim
    d = df.sample(frac=1.0, random_state=seed)              # drawing order (Q3)
    norm = mpl.colors.TwoSlopeNorm(vcenter=0.0, vmin=lo, vmax=hi)
    extend = "both" if (df["delta_pct"] < lo).any() else "max"

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(12, 6))
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.Mollweide(central_longitude=central_lon))
        _base_map(ax)
        ax.set_global()

        sc = ax.scatter(d["longitude"], d["latitude"],
                        c=d["delta_pct"].clip(lo, hi), cmap=CMAP_DELTA,
                        norm=norm, s=10, linewidths=DELTA_EDGE_LW,
                        edgecolors=DELTA_EDGE, transform=ccrs.PlateCarree(),
                        zorder=3, rasterized=True)

        cbar = fig.colorbar(sc, ax=ax, orientation="vertical", extend=extend,
                            fraction=0.03, pad=0.03, shrink=0.85)
        cbar.set_label(r"$\delta$ = 100 (PACE $-$ Argo) / Argo", rotation=270,
                       labelpad=18)
        cbar.set_ticks([-100, -50, 0, 50, 100, 150, 200])

        if show_median:
            ax.text(0.01, 0.02,
                    f"N = {len(df):,}\n" + rf"median $\delta$ = {df['delta_pct'].median():+.0f}%",
                    transform=ax.transAxes, ha="left", va="bottom", fontsize=10)

    if out is not None:
        fig.savefig(out, bbox_inches="tight")
    return fig


def fig_global_chl_delta(df: pd.DataFrame, out=None,
                         ratio_lim=CHL_RATIO_LIM,
                         central_lon: float = CENTRAL_LON, seed: int = 1,
                         show_median: bool = True):
    """Global map of the PACE / Argo (adjusted) mixed-layer Chl ratio.

    The ratio is drawn on a log scale symmetric about 1 (Q&A/Chl Q2 b), so
    "PACE 3x high" and "PACE 3x low" get equally strong colours, and the
    neutral colour stays at a ratio of 1, not at the median (Q7). Ratios
    outside ``ratio_lim`` take the end colours; the colour bar's arrows say
    so. Otherwise the style follows :func:`fig_global_bbp_delta` (Q6):
    seeded random drawing order, darker dot edges, no title.

    Args:
        df: Output of :func:`load_chl_ratio`.
        out: Path to save the PNG; nothing is saved if ``None``.
        ratio_lim: (min, max) of the colour scale; keep it symmetric in log.
        central_lon: Central longitude of the Mollweide map (deg E).
        seed: Seed of the drawing order.
        show_median: Write N and the median ratio in the lower-left corner.

    Returns:
        The matplotlib Figure.
    """
    lo, hi = ratio_lim
    d = df.sample(frac=1.0, random_state=seed)              # drawing order

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(12, 6))
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.Mollweide(central_longitude=central_lon))
        _base_map(ax)
        ax.set_global()

        sc = ax.scatter(d["longitude"], d["latitude"],
                        c=d["ratio"].clip(lo, hi), cmap=CMAP_DELTA,
                        norm=mpl.colors.LogNorm(lo, hi), s=10,
                        linewidths=DELTA_EDGE_LW, edgecolors=DELTA_EDGE,
                        transform=ccrs.PlateCarree(), zorder=3,
                        rasterized=True)

        cbar = fig.colorbar(sc, ax=ax, orientation="vertical", extend="both",
                            fraction=0.03, pad=0.03, shrink=0.85)
        cbar.set_label("PACE / Argo Chl (adjusted)", rotation=270,
                       labelpad=18)
        cbar.set_ticks([t for t in (0.1, 0.3, 1, 3, 10) if lo <= t <= hi])
        cbar.ax.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%g"))
        cbar.ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())

        if show_median:
            ax.text(0.01, 0.02,
                    f"N = {len(df):,}\nmedian PACE/Argo = {df['ratio'].median():.1f}",
                    transform=ax.transAxes, ha="left", va="bottom", fontsize=10)

    if out is not None:
        fig.savefig(out, bbox_inches="tight")
    return fig


# ── CLI ───────────────────────────────────────────────────────────────────────

def main(argv=None):
    """Load the matchups and write every figure."""
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--db", type=Path, default=DEFAULT_DB)
    p.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--dx-max", type=float, default=DX_MAX_KM, help="km")
    p.add_argument("--dt-max", type=float, default=DT_MAX_H, help="hours")
    args = p.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    df = load_matchups(args.db, dx_max=args.dx_max, dt_max=args.dt_max)

    out = args.out_dir / "fig_global_matchups.png"
    fig = fig_global_matchups(df, out=out, dx_max=args.dx_max, dt_max=args.dt_max)
    plt.close(fig)
    print(f"✓ {out}  (N = {len(df):,}, {df['wmo'].nunique()} floats, "
          f"{df['chla'].isna().sum()} without CHLA, {(df['chla'] <= 0).sum()} with CHLA ≤ 0)")

    # b_bp(700) delta map (Q&A/Differential)
    dd = load_bbp_delta(args.db, dx_max=args.dx_max, dt_max=args.dt_max)
    out = args.out_dir / "fig_global_bbp_delta.png"
    fig = fig_global_bbp_delta(dd, out=out)
    plt.close(fig)
    print(f"✓ {out}  (N = {len(dd):,}, {dd['wmo'].nunique()} floats, "
          f"median delta = {dd['delta_pct'].median():+.1f}%, "
          f"{(dd['delta_pct'] > DELTA_LIM[1]).sum()} above {DELTA_LIM[1]:g}%)")

    # Chl ratio map, PACE (BING) / Argo (adjusted CHLA) (Q&A/Chl)
    dc = load_chl_ratio(args.db, dx_max=args.dx_max, dt_max=args.dt_max)
    out = args.out_dir / "fig_global_chl_delta.png"
    fig = fig_global_chl_delta(dc, out=out)
    plt.close(fig)
    lo, hi = CHL_RATIO_LIM
    print(f"✓ {out}  (N = {len(dc):,}, {dc['wmo'].nunique()} floats, "
          f"median PACE/Argo = {dc['ratio'].median():.2f}, "
          f"{(dc['ratio'] < lo).sum()} below {lo:g}, {(dc['ratio'] > hi).sum()} above {hi:g})")


if __name__ == "__main__":
    main()
