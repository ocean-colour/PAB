"""
Red excess in the PACE spectra against the fitted bbp spectral slope β
(``papers/bbp/prompts/beta_bbp.md``, Prompts/Red excess? 1-3).

The red excess is the mean BING fit residual over the red,

    z_red = mean over 620 <= λ <= 680 nm of (Rrs_obs - Rrs_model) / σ ,

with ``Rrs_obs`` and σ from the fit's chain NPZ and ``Rrs_model`` the per-band
median over :data:`N_POSTERIOR` posterior samples of the stored v2.1 fit,
pushed through the forward model it was fitted with. The O₂-B band
(~686-695 nm) is left out (Q&A/Red excess? Q2).

Figure (``papers/bbp/figs/fig_red_excess_beta.png``): a plain scatter of β
(y) against ``z_red`` (x; axes swapped in prompt 4), coloured by delta_bbp =
PACE bbp(700) / Argo bbp(700) - 1 on a log10 scale with a diverging colour map
centred on zero (Q3, Q5). ``z_red`` is limited to [-1.5, 3]; points beyond are
drawn as triangles at the edge (Q6).

Sample: the doc's Matchup Sample (v2.1, |Δt| <= 3 h, Δx < 3 km, unflagged,
without float 5907147) less the collapsed fits, PACE bbp(700) < 1e-5 m^-1
(Q4).

``z_red`` costs a forward pass per fit (~80 s for the sample), so the
per-matchup table is cached under ``$PAB_DATA_DIR/scrutinize/`` and reused when
present (Q7). Delete the CSV, or pass ``recompute=True``, to rebuild it.

Usage:
    python papers/bbp/Analysis/py/fig_red_excess.py          # figure 1
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import bing.evaluate as ev
from bing.models import utils as model_utils

from pab.config import DATA_DIR
from pab.fit import artifacts, run
from pab.fit.models import build_models
from pab.plotting import fit_fig
from pab.viz import data as vdata

import fig_beta_bbp as fbb   # sibling module: the sample query and axis styling

# ── defaults ──────────────────────────────────────────────────────────────────

DEFAULT_DB = fbb.DEFAULT_DB
PAB_VERSION = fbb.PAB_VERSION
DEFAULT_OUT_DIR = fbb.DEFAULT_OUT_DIR

#: Matchup Sample cuts beyond those of ``fig_beta_bbp.load_sample``.
EXCLUDE_WMO = (5907147,)     # doc "Matchup Sample"
BBP_COLLAPSED = 1e-5         # m^-1; PACE bbp(700) below this is a collapsed fit

#: Red window (nm, inclusive), with the O₂-B band excluded (Q2).
RED_WINDOW = (620.0, 680.0)

#: Posterior samples per fit for the model Rrs, and the RNG seed for them.
N_POSTERIOR = 200
SEED = 1

#: Cache of the per-matchup table (Q7). The window and version are in the name
#: so that a change of either cannot silently reuse a stale table.
CACHE_DIR = Path(DATA_DIR) / "scrutinize"
CACHE_FILE = CACHE_DIR / (f"red_excess_v{PAB_VERSION}_"
                          f"{RED_WINDOW[0]:.0f}-{RED_WINDOW[1]:.0f}.csv")

#: Axes and colours (Q5, Q6). Prompt 4 swapped the axes: z_red is on x,
#: β on y.
BETA_LIM = fbb.XLIM      # β, 0 to 2
ZLIM = (-1.5, 3.0)       # z_red; points beyond are edge triangles
CMAP = "RdBu_r"
CLIM = fbb.YLIM          # log10(PACE/Argo) from -1 to +1 = delta_bbp -0.9 to +9

RC = fbb.RC


# ── data ──────────────────────────────────────────────────────────────────────

def load_sample(db=None) -> pd.DataFrame:
    """The Matchup Sample, less the collapsed fits.

    :func:`fig_beta_bbp.load_sample` (v2.1, |Δt| <= 3 h, Δx < 3 km,
    unflagged), then without :data:`EXCLUDE_WMO` and with PACE bbp(700) >=
    :data:`BBP_COLLAPSED`.
    """
    df = fbb.load_sample(db)
    df = df[~df["wmo"].isin(EXCLUDE_WMO)]
    df = df[df["bbp700"] >= BBP_COLLAPSED].reset_index(drop=True)
    return df


def _model_rrs(store, matchup_id: str, rng):
    """Observed and model ``Rrs`` of the v2.1 BING fit of ``matchup_id``.

    The model is rebuilt as :func:`pab.plotting.fit_fig.reconstruct_posterior`
    does: the stored configuration and geometry, the NPZ ``Chl`` as the a_ph
    shape seed, the inelastic ``Ed``, and up to :data:`N_POSTERIOR` samples of
    the thinned, burned posterior.

    Returns:
        ``(wave, obs, sigma, model)``; ``model`` is the per-band median over
        the samples.
    """
    row = store.query(
        "SELECT * FROM fits WHERE algorithm = 'BING' AND pab_version = ? "
        "AND success = 1 AND matchup_id = ? ORDER BY created DESC",
        (PAB_VERSION, matchup_id))[0]
    config = fit_fig._config_from_row(row)
    geom = fit_fig._geometry_from_row(store, row, config)

    npz = artifacts.load_chains(row["fit_id"])
    wave = np.asarray(npz["wave"], dtype=float)
    obs = np.asarray(npz["Rrs"], dtype=float)
    sigma = np.sqrt(np.asarray(npz["varRrs"], dtype=float))
    chl = float(npz["Chl"]) if np.isfinite(npz["Chl"]) else None

    chains = np.asarray(npz["chains"], dtype=float)
    burn = config.analysis_burn if chains.shape[0] > config.analysis_burn \
        else chains.shape[0] // 2
    flat = ev.thin_burn_chains(chains, burn=burn)
    flat = flat[rng.choice(len(flat), min(N_POSTERIOR, len(flat)), replace=False)]

    # forward model, built exactly as the fit was
    _, rt_dict, models = build_models(config, wave, geom=geom)
    model_utils.init_other_bits(
        models, Chl=None if chl is None else np.array([chl]), Y=None, Rrs=obs)
    run.set_inelastic_Ed(models, geom, rt_dict)
    a_flat, bb_flat, bp_flat = run._split_flat(flat, models[0].nparam, rt_dict)
    rrs = run.reconstruct_rrs(models, a_flat, bb_flat, rt_dict, geom=geom, Bp=bp_flat)
    return wave, obs, sigma, np.median(np.asarray(rrs, dtype=float), axis=0)


def red_excess(wave, obs, sigma, model, window=RED_WINDOW) -> float:
    """Mean of ``(obs - model) / sigma`` over the bands inside ``window``."""
    red = (wave >= window[0]) & (wave <= window[1])
    return float(np.mean((obs[red] - model[red]) / sigma[red]))


def build_table(db=None, recompute: bool = False) -> pd.DataFrame:
    """The per-matchup table of the figure, from the cache when present.

    Columns: ``wmo, cycle, matchup_id, beta, bbp700, bbp_argo, delta_bbp,
    z_red``.
    """
    if CACHE_FILE.exists() and not recompute:
        print(f"Reusing {CACHE_FILE}")
        return pd.read_csv(CACHE_FILE)

    df = load_sample(db)
    db = Path(db or DEFAULT_DB)
    vdata.set_data_dir(db.parent)            # v2.1 chains live in v2/fit_chains
    store = vdata.open_store(db)
    rng = np.random.default_rng(SEED)
    z = np.full(len(df), np.nan)
    print(f"Computing z_red for {len(df)} fits ...")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # robust's DomainWarning on most fits
            for i, mid in enumerate(df["matchup_id"]):
                z[i] = red_excess(*_model_rrs(store, mid, rng))
    finally:
        store.close()

    out = df[["wmo", "cycle", "matchup_id", "beta", "bbp700", "bbp_argo"]].copy()
    out["delta_bbp"] = out["bbp700"] / out["bbp_argo"] - 1.0
    out["z_red"] = z
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(CACHE_FILE, index=False)
    print(f"Wrote {CACHE_FILE}")
    return out


# ── figure ────────────────────────────────────────────────────────────────────

def fig_red_excess_beta(df: pd.DataFrame | None = None, out=None):
    """Scatter of β (y) against ``z_red`` (x), coloured by delta_bbp.

    Args:
        df: The table of :func:`build_table`; built (or read) if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        The matplotlib Figure.
    """
    if df is None:
        df = build_table()
    df = df[np.isfinite(df["z_red"])]
    beta = df["beta"].to_numpy(float)
    z = df["z_red"].to_numpy(float)
    lr = np.log10(1.0 + df["delta_bbp"].to_numpy(float))   # log10(PACE/Argo)
    rho = spearmanr(beta, z)[0]

    norm = mpl.colors.TwoSlopeNorm(vcenter=0.0, vmin=CLIM[0], vmax=CLIM[1])
    cmap = mpl.colormaps[CMAP]
    col = np.clip(lr, *CLIM)                 # beyond the limits → end colours
    lo, hi = z < ZLIM[0], z > ZLIM[1]
    inside = ~(lo | hi)

    with mpl.rc_context(RC):
        fig, ax = plt.subplots(figsize=(7.5, 5.5), constrained_layout=True)

        # x = z_red, y = beta (axes swapped in prompt 4)
        ax.axvline(0.0, color="0.3", ls="--", lw=1, zorder=1)
        sc = ax.scatter(z[inside], beta[inside], c=col[inside], cmap=cmap,
                        norm=norm, s=10, alpha=0.8, lw=0, zorder=2)
        # points beyond the z_red limits: triangles at the edge, same colours
        pad = 0.03 * (ZLIM[1] - ZLIM[0])
        for mask, x0, marker in ((lo, ZLIM[0] + pad, "<"), (hi, ZLIM[1] - pad, ">")):
            if mask.any():
                ax.scatter(np.full(mask.sum(), x0), beta[mask], c=col[mask],
                           cmap=cmap, norm=norm, marker=marker, s=22, lw=0,
                           alpha=0.9, zorder=3)

        # colour bar in log10(PACE/Argo), labelled in delta_bbp
        cb = fig.colorbar(sc, ax=ax, extend="both", pad=0.02)
        ticks = np.log10(1.0 + np.asarray(fbb.DELTA_TICKS))
        cb.set_ticks(ticks)
        cb.set_ticklabels([f"{d:+g}" if d != 0 else "0" for d in fbb.DELTA_TICKS])
        cb.set_label(r"$\Delta b_{bp}$ = $b_{bp}^{\rm PACE}(700)$ / "
                     r"$b_{bp}^{\rm Argo}(700)$ $-$ 1")

        ax.set_xlim(*ZLIM)
        ax.set_ylim(*BETA_LIM)
        ax.set_ylabel(r"$\beta$ (PACE $b_{bp}$ spectral slope)")
        ax.set_xlabel(r"$z_{\rm red}$ = $\langle (R_{rs}^{\rm obs} - "
                      r"R_{rs}^{\rm model}) / \sigma \rangle_{"
                      f"{RED_WINDOW[0]:.0f}-{RED_WINDOW[1]:.0f}" r"\,{\rm nm}}$")

        n_out = int(lo.sum() + hi.sum())
        ax.text(0.97, 0.97,
                rf"$\rho_s$ = {rho:+.2f}" + f"\nn = {len(df)}"
                + (f" ({n_out} beyond axis)" if n_out else ""),
                transform=ax.transAxes, ha="right", va="top", fontsize=11)
        ax.set_title(f"PAB v{PAB_VERSION}: |Δt| ≤ {fbb.DTIME_MAX:g} h, "
                     f"Δx < {fbb.DX_MAX:g} km")

        if out is not None:
            fig.savefig(out)
    return fig


# ── CLI ───────────────────────────────────────────────────────────────────────

#: Figures by number: ``python fig_red_excess.py <n>``.
FIGURES = {
    1: "red-excess z_red vs beta, coloured by delta_bbp (fig_red_excess_beta.png)",
}


def main(flg: int):
    """Make figure ``flg`` (see :data:`FIGURES`) into :data:`DEFAULT_OUT_DIR`."""
    if flg == 1:
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_red_excess_beta.png"
        fig = fig_red_excess_beta(build_table(), out=out)
        plt.close(fig)
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown figure {flg}; choose from {FIGURES}")


if __name__ == "__main__":
    # python fig_red_excess.py <n>; no argument means figure 1
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
