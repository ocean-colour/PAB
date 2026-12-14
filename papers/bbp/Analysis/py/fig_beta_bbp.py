"""
PACE/Argo bbp offset against the fitted bbp spectral slope β
(``papers/bbp/prompts/beta_giop.md``, Prompts/beta_bbp 1-3).

The PACE side is the v2.1 BING fit with the ``ExpBPow`` model pair, whose
particulate backscattering is a power law,

    bbp(λ) = Bnw · (600 / λ)^β ,

so ``Bnw`` is bbp at the 600 nm pivot and β is the fitted spectral slope (both
stored as posterior medians in ``fit_results``). The Argo side is the
mixed-layer mean bbp(700) (``mld_summary.bbp700``).

Figures (in ``papers/bbp/figs/``):

    1  fig_beta_delta_bbp.png      PACE bbp(700) / Argo bbp(700) vs β
    2  fig_beta_delta_bbp600.png   PACE bbp(600) (= Bnw) / Argo bbp(700) vs β

Both are plain scatters, coloured by Argo bbp(700) on a clipped log scale
(Q&A/beta_bbp, Q1, Q4, Q8). The y axis is log10(PACE / Argo) =
log10(1 + delta_bbp), with ``delta_bbp = (PACE - Argo) / Argo``, limited to
[-1, 1] and labelled in delta_bbp (Q2, Q7). Points beyond the limits are drawn
as arrows at the edge. Sample: successful v2.1 fits with |Δt| ≤ 3 h and
Δx < 3 km, unflagged pixel (Q3); no further cuts (Q9, Q10).

Usage:
    python papers/bbp/Analysis/py/fig_beta_bbp.py        # figure 1
    python papers/bbp/Analysis/py/fig_beta_bbp.py 2      # figure 2
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from pab.config import DATA_DIR
from pab.viz import data as vdata

# ── defaults ──────────────────────────────────────────────────────────────────

#: The v2.1 release database (opened read-only).
DEFAULT_DB = Path(DATA_DIR) / "v2" / "pab.db"
PAB_VERSION = "2.1"

#: Output directory for figures: ``papers/bbp/figs/``.
DEFAULT_OUT_DIR = Path(__file__).resolve().parents[2] / "figs"

#: Sample cuts (Q3).
DTIME_MAX = 3.0      # hours, inclusive
DX_MAX = 3.0         # km, exclusive

#: y axis: log10(PACE/Argo) limits (Q7) and the delta_bbp values labelled.
YLIM = (-1.0, 1.0)
DELTA_TICKS = (-0.9, -0.5, 0.0, 1.0, 3.0, 9.0)

#: Colour scale for Argo bbp(700), m^-1: log, clipped (Q8).
CMAP = "viridis"
CLIM = (3e-4, 1e-2)

#: β axis: the prior range of the Pow slope.
XLIM = (0.0, 2.0)

#: PACE quantity per figure: (fit_results suffix, axis label).
PACE_QUANTITY = {
    700: ("bbp700", r"$b_{bp}^{\rm PACE}(700)$"),
    600: ("Bnw", r"$b_{bp}^{\rm PACE}(600)$"),
}

RC = {
    "font.size": 12, "axes.labelsize": 14, "axes.titlesize": 13,
    "xtick.labelsize": 12, "ytick.labelsize": 12, "legend.fontsize": 10,
    "figure.dpi": 150, "savefig.dpi": 300,
    "axes.spines.top": False, "axes.spines.right": False,
}

#: One row per successful v2.1 BING fit: Argo bbp(700), the matchup offsets,
#: the pixel flag and the three PACE quantities used here (bbp700, Bnw, beta).
SQL = """
SELECT p.wmo, p.cycle, m.matchup_id, m.distance_km, m.dtime_hours, x.flagged,
       s.bbp700 AS bbp_argo,
       MAX(CASE WHEN r.quantity = 'BING_ExpBPow_bbp700' THEN r.value END) AS bbp700,
       MAX(CASE WHEN r.quantity = 'BING_ExpBPow_Bnw'    THEN r.value END) AS Bnw,
       MAX(CASE WHEN r.quantity = 'BING_ExpBPow_beta'   THEN r.value END) AS beta
FROM fits f
JOIN fit_results r    ON r.fit_id = f.fit_id
JOIN matchups m       ON m.matchup_id = f.matchup_id
JOIN matchup_pixels x ON x.pixel_id = f.pixel_id
JOIN profiles p       ON p.profile_id = m.profile_id
JOIN mld_summary s    ON s.profile_id = m.profile_id
WHERE f.algorithm = 'BING' AND f.pab_version = ? AND f.success = 1
GROUP BY f.fit_id
"""


# ── data ──────────────────────────────────────────────────────────────────────

def load_sample(db=None, dtime_max: float = DTIME_MAX,
                dx_max: float = DX_MAX) -> pd.DataFrame:
    """The matchups of the figures.

    Args:
        db: Path to ``pab.db``; default :data:`DEFAULT_DB`.
        dtime_max: Keep ``|dtime_hours| <= dtime_max``.
        dx_max: Keep ``distance_km < dx_max``.

    Returns:
        One row per matchup with ``wmo, cycle, matchup_id, distance_km,
        dtime_hours, flagged, bbp_argo, bbp700, Bnw, beta``. Rows with a
        non-positive or missing bbp (PACE or Argo) or β are dropped, as are
        flagged pixels. ``attrs`` holds the count after each cut.
    """
    store = vdata.open_store(Path(db or DEFAULT_DB))
    try:
        df = store.query_df(SQL, (PAB_VERSION,))
    finally:
        store.close()

    # usable values: positive bbp on both sides and a finite slope
    ok = np.ones(len(df), bool)
    for col in ("bbp_argo", "bbp700", "Bnw"):
        v = df[col].to_numpy(float)
        ok &= np.isfinite(v) & (v > 0)
    ok &= np.isfinite(df["beta"].to_numpy(float))
    df = df[ok]
    n_all = len(df)

    df = df[df["dtime_hours"].abs() <= dtime_max]
    n_dtime = len(df)
    df = df[df["distance_km"] < dx_max]
    n_dx = len(df)
    df = df[df["flagged"] == 0].reset_index(drop=True)   # a safeguard: none are

    df.attrs.update(n_all=n_all, n_dtime=n_dtime, n_dx=n_dx, n_final=len(df),
                    n_floats=df["wmo"].nunique())
    return df


# ── figure ────────────────────────────────────────────────────────────────────

def _delta_axis(ax):
    """Label the log10(PACE/Argo) axis in delta_bbp = PACE/Argo - 1."""
    ticks = np.log10(1.0 + np.asarray(DELTA_TICKS))
    ax.set_yticks(ticks)
    ax.set_yticklabels([f"{d:+g}" if d != 0 else "0" for d in DELTA_TICKS])
    ax.set_ylim(*YLIM)


def fig_beta_delta(wave: int = 700, df: pd.DataFrame | None = None, out=None):
    """Scatter of the PACE/Argo bbp offset against β, coloured by Argo bbp(700).

    Args:
        wave: 700 → PACE bbp(700) (figure 1); 600 → PACE bbp(600) = ``Bnw``
            (figure 2). Argo is bbp(700) in both.
        df: The sample; default :func:`load_sample`.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        The matplotlib Figure.
    """
    if df is None:
        df = load_sample()
    col, pace_label = PACE_QUANTITY[wave]

    beta = df["beta"].to_numpy(float)
    argo = df["bbp_argo"].to_numpy(float)
    ratio = df[col].to_numpy(float) / argo
    y = np.log10(ratio)
    rho = spearmanr(beta, ratio)[0]

    # points beyond the y limits are drawn as edge arrows, not clipped silently
    lo, hi = y < YLIM[0], y > YLIM[1]
    inside = ~(lo | hi)
    norm = mpl.colors.LogNorm(*CLIM, clip=True)   # clip: beyond → end colours
    cmap = mpl.colormaps[CMAP]

    with mpl.rc_context(RC):
        fig, ax = plt.subplots(figsize=(7.5, 5.5), constrained_layout=True)

        ax.axhline(0.0, color="0.3", ls="--", lw=1, zorder=1)
        sc = ax.scatter(beta[inside], y[inside], c=argo[inside], cmap=cmap,
                        norm=norm, s=10, alpha=0.7, lw=0, zorder=2)
        pad = 0.03 * (YLIM[1] - YLIM[0])
        for mask, ylim, marker in ((lo, YLIM[0], "v"), (hi, YLIM[1], "^")):
            if mask.any():
                yy = np.full(mask.sum(), ylim + (pad if marker == "v" else -pad))
                ax.scatter(beta[mask], yy, c=argo[mask], cmap=cmap, norm=norm,
                           marker=marker, s=22, lw=0, alpha=0.9, zorder=3)

        cb = fig.colorbar(sc, ax=ax, extend="both", pad=0.02)
        cb.set_label(r"$b_{bp}^{\rm Argo}(700)$ [m$^{-1}$]")

        _delta_axis(ax)
        ax.set_xlim(*XLIM)
        ax.set_xlabel(r"$\beta$ (PACE $b_{bp}$ spectral slope)")
        ax.set_ylabel(r"$\Delta b_{bp}$ = " + pace_label
                      + r" / $b_{bp}^{\rm Argo}(700)$ $-$ 1")

        n_out = int(lo.sum() + hi.sum())
        ax.text(0.97, 0.97,
                rf"$\rho_s$ = {rho:+.2f}" + f"\nn = {len(df)}"
                + (f" ({n_out} beyond axis)" if n_out else ""),
                transform=ax.transAxes, ha="right", va="top", fontsize=11)
        ax.set_title(f"PAB v{PAB_VERSION}: |Δt| ≤ {DTIME_MAX:g} h, "
                     f"Δx < {DX_MAX:g} km")

        if out is not None:
            fig.savefig(out)
    return fig


# ── CLI ───────────────────────────────────────────────────────────────────────

#: Figures by number: ``python fig_beta_bbp.py <n>``.
FIGURES = {
    1: "PACE bbp(700) / Argo bbp(700) vs beta (fig_beta_delta_bbp.png)",
    2: "PACE bbp(600) / Argo bbp(700) vs beta (fig_beta_delta_bbp600.png)",
}


def main(flg: int):
    """Make figure ``flg`` (see :data:`FIGURES`) into :data:`DEFAULT_OUT_DIR`."""
    DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
    if flg == 1:
        wave, name = 700, "fig_beta_delta_bbp.png"
    elif flg == 2:
        wave, name = 600, "fig_beta_delta_bbp600.png"
    else:
        raise ValueError(f"Unknown figure {flg}; choose from {FIGURES}")

    df = load_sample()
    a = df.attrs
    print(f"{a['n_all']} usable -> {a['n_dtime']} (dt) -> {a['n_dx']} (dx) "
          f"-> {a['n_final']} unflagged, {a['n_floats']} floats")
    out = DEFAULT_OUT_DIR / name
    fig = fig_beta_delta(wave, df=df, out=out)
    plt.close(fig)
    print(f"✓ {out}")


if __name__ == "__main__":
    # python fig_beta_bbp.py <n>; no argument means figure 1
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
