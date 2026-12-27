"""The blue fit and the standard fit of a matchup, side by side
(``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits prompt 2).

A **standard fit** is PAB v2.1: 136 bands over 400–699 nm. A **blue fit** is
the same fit with the spectrum cut at 600 nm (the 76 bands at 400–588 nm, all
from the blue detector of OCI), stamped ``2.1-blue``. Both replay the same
Rrs.

For each matchup this module gives

* bbp(700), B_nw and β of both fits with their 16–84 % intervals, and
  R = PACE bbp(700) / Argo bbp(700);
* χ² of each fit over the bands it used (reduced, as in the ``fits`` table),
  and χ² per band of both fits over the blue and the red bands;
* whether β sits within :data:`BETA_EDGE` of 0 or 2;
* the **red prediction**: the forward model at the 60 bands at 613–699 nm for
  :data:`N_DRAWS` draws of the blue fit's posterior (median and 16–84 %
  interval), and the **red difference**, observed minus predicted, on the red
  continuum (618–672 nm), in sr⁻¹, as a ratio, and in units of the combined
  1σ of the observation and the prediction (``red_z``; the 12 bands of the
  observed continuum are taken as independent);
* the **fluorescence check**: the model Rrs at the blue fit's posterior median
  with the chlorophyll-fluorescence term on and off; the largest difference
  below 600 nm in sr⁻¹ and in units of the Rrs uncertainty.

Both fits are evaluated with models built on the full 136-band grid, at the
normalized geometry, exactly as the v2.1 fit was. :func:`grid_check` verifies
that the blue-fit model on that grid equals the model on the 76-band grid the
blue fit was made on.

The standard chains are read from ``$PAB_DATA_DIR/v2/fit_chains`` and the blue
ones from ``$PAB_DATA_DIR/scrutinize/blue_fits/fit_chains``. Nothing is
written under ``v2/``.

Usage:
    python blue_table.py pilot     # table, report and figure of the 16 pilot cycles
    python blue_table.py full      # table and quality report of the Matchup Sample
    python blue_table.py quality   # the quality report again, from the cached table

The ``full`` step (Blue fits prompt 6) reports the quality of the fits only: no
comparison with Argo, whose test (prompt 7) is fixed in advance.
"""

from __future__ import annotations

import multiprocessing as mp
import os
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import fig_offset as fo
import fig_red_scan as frs
from pab.fit import FitConfig, run
from pab.fit.models import build_models

# ── constants ─────────────────────────────────────────────────────────────────

DATA = Path(os.environ["PAB_DATA_DIR"])
#: The separate store of the blue fits (Q&A/Prep B6).
STORE = DATA / "scrutinize" / "blue_fits"
#: Chain files of the standard fits (read-only).
STD_CHAINS = DATA / "v2" / "fit_chains"
BLUE_CHAINS = STORE / "fit_chains"
#: Version stamps.
STD_VERSION = "2.1"
BLUE_VERSION = "2.1-blue"
#: The cut (nm): bands at or below it are "blue", beyond it "red".
CUT = 600.0
#: Percentiles of every reported interval.
PERC = (16.0, 84.0)
#: β within this of 0 or 2 counts as sitting at a prior bound.
BETA_EDGE = 0.05
BETA_MAX = 2.0
#: Posterior draws of the red prediction, and the seed that picks them.
N_DRAWS = 400
SEED = 20261225
#: The eight ``l2gen`` pairs (wmo, near, far) of the pilot.
PILOT_PAIRS = ((3902641, 33, 32), (3902641, 41, 40), (3902641, 16, 15),
               (3902641, 44, 43), (1902605, 309, 221), (5905505, 206, 236),
               (2902882, 96, 95), (2902882, 113, 112))
PILOT_CACHE = STORE / "blue_table_pilot.csv"
PILOT_SPECTRA = STORE / "blue_table_pilot_spectra.npz"
PILOT_REPORT = STORE / "blue_pilot_report.txt"
#: The Matchup Sample: table, spectra (with the red predictions), report.
FULL_CACHE = STORE / "blue_table.csv"
FULL_SPECTRA = STORE / "blue_table_spectra.npz"
QUALITY_REPORT = STORE / "blue_quality_report.txt"
N_WORKERS = 12
#: B_nw within this (dex) of its prior bounds, 1e-6 and 0.1 m⁻¹, sits at one.
BNW_EDGE = 0.05
BNW_BOUNDS = (-6.0, -1.0)
#: The rule of the test (fixed in Blue fits prompt 6): a matchup is left out of
#: both fits if the blue fit's χ² per band exceeds this.
CHI2PB_MAX = 2.0
#: The groups of the test: far is ``back`` > 50°, oligotrophic is this range of
#: Argo bbp(700) (m⁻¹).
TEST_FAR_MIN = 50.0
OLIGO = (3e-4, 8e-4)
FIG_DIR = Path(__file__).resolve().parents[2] / "figs"


# ── chains and models ─────────────────────────────────────────────────────────

def chain_path(fit_id_std: str, version: str) -> Path:
    """Chain file of the ``version`` fit of the pixel of ``fit_id_std``."""
    stem = fit_id_std.rsplit("_v", 1)[0]
    root = STD_CHAINS if version == STD_VERSION else BLUE_CHAINS
    return root / f"{stem}_v{version}.npz"


def load_chain(path: Path) -> dict:
    """The contents of a chain file, with the post-burn samples flattened.

    ``flat`` has shape (samples, parameters), in the fit's own parameter
    space (log10 amplitudes; a trailing linear ``Bp``).
    """
    with np.load(path, allow_pickle=False) as z:
        out = {k: z[k] for k in z.files}
    chains = np.asarray(out["chains"], dtype=float)
    burn = FitConfig().analysis_burn
    if chains.shape[0] <= burn:
        burn = chains.shape[0] // 2
    out["flat"] = chains[burn:].reshape(-1, chains.shape[-1])
    out["names"] = [str(n) for n in out["param_names"]]
    return out


def make_models(wave: np.ndarray, rrs: np.ndarray, chl: float, *,
                chl_fl: bool = True):
    """BING models on ``wave`` at the normalized geometry, as the fits build
    them (``fit_spectrum``), with the fluorescence term on or off.

    Returns ``(models, rt_dict, geom)``.
    """
    from bing.models import utils as model_utils

    config = FitConfig(include_Chl_fl=chl_fl)
    geom = run.fit_geometry(config, None, None, None)
    _, rt_dict, models = build_models(config, wave, geom=geom)
    chl_arr = np.array([chl], dtype=float) if np.isfinite(chl) else None
    model_utils.init_other_bits(models, Chl=chl_arr, Y=None, Rrs=rrs)
    run.set_inelastic_Ed(models, geom, rt_dict)
    return models, rt_dict, geom


def model_rrs(models, rt_dict, geom, flat: np.ndarray) -> np.ndarray:
    """Model Rrs for parameter rows ``flat`` (samples, parameters)."""
    flat = np.atleast_2d(flat)
    a, bb, bp = run._split_flat(flat, models[0].nparam, rt_dict)
    return np.asarray(run.reconstruct_rrs(models, a, bb, rt_dict, geom=geom, Bp=bp))


def iop_samples(ch: dict) -> dict[str, np.ndarray]:
    """Posterior samples of bbp(700), B_nw (m⁻¹) and β from a chain."""
    names, flat = ch["names"], ch["flat"]
    bnw = 10.0 ** flat[:, names.index("Bnw")]
    beta = flat[:, names.index("beta")]
    # the Pow model: b_bnw(λ) = B_nw (600/λ)^β
    return {"bbp700": bnw * (600.0 / 700.0) ** beta, "Bnw": bnw, "beta": beta}


def _interval(x: np.ndarray) -> tuple[float, float, float]:
    """Median and the 16–84 % interval."""
    lo, hi = np.percentile(x, PERC)
    return float(np.median(x)), float(lo), float(hi)


def chain_quality(ch: dict) -> dict[str, float]:
    """Convergence and pile-up of one chain, from the post-burn samples.

    ``rhat``: Gelman–Rubin statistic of log10 bbp(700) over the walkers, each
    split in half. ``spread``: largest over smallest walker median of bbp(700).
    ``f_beta0``, ``f_beta2``: fraction of the samples with β within
    :data:`BETA_EDGE` of 0 or 2. ``f_bnw``: the same for B_nw and
    :data:`BNW_EDGE`.
    """
    s = iop_samples(ch)
    lb = np.log10(s["bbp700"]).reshape(-1, ch["chains"].shape[1])
    n = len(lb) // 2
    halves = np.hstack([lb[:n], lb[n:2 * n]])
    within = halves.var(axis=0, ddof=1).mean()
    between = halves.mean(axis=0).var(ddof=1)
    med = np.median(lb, axis=0)
    lbn = np.log10(s["Bnw"])
    return {"rhat": float(np.sqrt((n - 1) / n + between / within)),
            "spread": float(10 ** (med.max() - med.min())),
            "f_beta0": float((s["beta"] < BETA_EDGE).mean()),
            "f_beta2": float((s["beta"] > BETA_MAX - BETA_EDGE).mean()),
            "f_bnw": float(((lbn < BNW_BOUNDS[0] + BNW_EDGE)
                            | (lbn > BNW_BOUNDS[1] - BNW_EDGE)).mean())}


# ── one matchup ───────────────────────────────────────────────────────────────

def red_continuum_idx(wave: np.ndarray) -> list[int]:
    """Indices of the 12 gas-free red-continuum bands (618–672 nm)."""
    return [int(np.argmin(np.abs(wave - lam))) for lam in fo.RED_CONT_BANDS]


def matchup_table(row: pd.Series, db_chisq: dict | None = None) -> tuple[dict, dict]:
    """The standard and the blue fit of one matchup.

    Args:
        row: A row of :func:`fig_offset.load_table` (needs ``fit_id``,
            ``bbp_argo``, ``back``, ``iy``, ``wmo``, ``cycle``).
        db_chisq: ``{fit_id: reduced χ²}`` from the ``fits`` table, if read.

    Returns:
        ``(scalars, spectra)``: one table row, and the arrays for the figure
        (``wave, obs, sig, std_med, blue_med, blue_lo, blue_hi``).
    """
    std = load_chain(chain_path(row.fit_id, STD_VERSION))
    blue = load_chain(chain_path(row.fit_id, BLUE_VERSION))
    wave = np.asarray(std["wave"], float)
    obs = np.asarray(std["Rrs"], float)
    sig = np.sqrt(np.asarray(std["varRrs"], float))
    is_blue = wave <= CUT
    # the blue fit saw exactly the blue part of the standard fit's spectrum
    if not (np.array_equal(blue["wave"], wave[is_blue])
            and np.array_equal(blue["Rrs"], obs[is_blue])):
        raise RuntimeError(f"{row.fit_id}: the blue fit's spectrum is not the "
                           "standard spectrum cut at 600 nm")
    out = {"wmo": int(row.wmo), "cycle": int(row.cycle), "matchup_id": row.matchup_id,
           "back": float(row.back), "iy": int(row.iy), "bbp_argo": float(row.bbp_argo),
           "n_blue": int(blue["wave"].size), "blue_wave_max": float(blue["wave"].max()),
           "n_std": int(wave.size)}

    # --- the IOPs of both fits -------------------------------------------------
    for tag, ch in (("std", std), ("blue", blue)):
        s = iop_samples(ch)
        for q in ("bbp700", "Bnw", "beta"):
            med, lo, hi = _interval(s[q])
            out[f"{q}_{tag}"], out[f"{q}_{tag}_lo"], out[f"{q}_{tag}_hi"] = med, lo, hi
            # width: dex for the amplitudes, linear for β
            out[f"w_{q}_{tag}"] = (np.log10(hi / lo) if q != "beta" else hi - lo)
        out[f"R_{tag}"] = out[f"bbp700_{tag}"] / row.bbp_argo
        out[f"R_{tag}_lo"] = out[f"bbp700_{tag}_lo"] / row.bbp_argo
        out[f"R_{tag}_hi"] = out[f"bbp700_{tag}_hi"] / row.bbp_argo
        out |= {f"{k}_{tag}": v for k, v in chain_quality(ch).items()}
        lbn = np.log10(out[f"Bnw_{tag}"])
        out[f"Bnw_edge_{tag}"] = bool(lbn < BNW_BOUNDS[0] + BNW_EDGE
                                      or lbn > BNW_BOUNDS[1] - BNW_EDGE)
        b = out[f"beta_{tag}"]
        out[f"beta_edge_{tag}"] = ("0" if b < BETA_EDGE else
                                   "2" if b > BETA_MAX - BETA_EDGE else "")

    # --- both fits on the full grid, at the posterior median -------------------
    chl = float(std["Chl"])
    models, rt_dict, geom = make_models(wave, obs, chl)
    med_std = np.median(std["flat"], axis=0)
    med_blue = np.median(blue["flat"], axis=0)
    rrs_std = np.squeeze(model_rrs(models, rt_dict, geom, med_std))
    rrs_blue = np.squeeze(model_rrs(models, rt_dict, geom, med_blue))
    k = med_std.size
    for tag, pred, used in (("std", rrs_std, np.ones_like(is_blue)),
                            ("blue", rrs_blue, is_blue)):
        z2 = ((pred - obs) / sig) ** 2
        # reduced χ² over the bands the fit used (as fits.chisq)
        out[f"chisq_{tag}"] = float(z2[used].sum() / max(used.sum() - k, 1))
        # χ² per band over each part of the spectrum, for a like-for-like look
        out[f"chi2pb_blue_{tag}"] = float(z2[is_blue].mean())
        out[f"chi2pb_red_{tag}"] = float(z2[~is_blue].mean())
    if db_chisq is not None:
        out["chisq_std_db"] = db_chisq.get(row.fit_id)
        out["chisq_blue_db"] = db_chisq.get(chain_path(row.fit_id, BLUE_VERSION).stem)

    # --- the red prediction of the blue fit ------------------------------------
    rng = np.random.default_rng(SEED)
    draws = blue["flat"][rng.choice(len(blue["flat"]), N_DRAWS, replace=False)]
    pred = model_rrs(models, rt_dict, geom, draws)          # (draws, bands)
    lo, hi = np.percentile(pred, PERC, axis=0)
    medp = np.median(pred, axis=0)
    idx = red_continuum_idx(wave)
    cont_obs = float(obs[idx].mean())
    cont_pred = pred[:, idx].mean(axis=1)
    cmed, clo, chi = _interval(cont_pred)
    # uncertainty of the observed continuum, bands taken as independent
    cont_sig = float(np.sqrt((sig[idx] ** 2).sum()) / len(idx))
    out.update({
        "cont_obs": cont_obs, "cont_sig": cont_sig,
        "cont_pred": cmed, "cont_pred_lo": clo, "cont_pred_hi": chi,
        "red_diff": cont_obs - cmed, "red_ratio": cont_obs / cmed,
        "red_diff_lo": cont_obs - chi, "red_diff_hi": cont_obs - clo,
        # in units of the combined 1σ of the observation and the prediction
        "red_z": (cont_obs - cmed) / float(np.hypot(cont_sig, 0.5 * (chi - clo))),
        # the standard fit's own residual on the red continuum, for comparison
        "red_resid_std": float(obs[idx].mean() - rrs_std[idx].mean()),
    })

    # --- fluorescence on/off at the blue median (B7) ---------------------------
    m_off, rt_off, g_off = make_models(wave, obs, chl, chl_fl=False)
    rrs_off = np.squeeze(model_rrs(m_off, rt_off, g_off, med_blue))
    d = np.abs(rrs_blue - rrs_off)
    out["fl_max_blue"] = float(d[is_blue].max())
    out["fl_max_blue_sig"] = float((d / sig)[is_blue].max())
    out["fl_max_red"] = float(d[~is_blue].max())
    out["fl_max_red_wave"] = float(wave[~is_blue][np.argmax(d[~is_blue])])

    # --- the full grid against the blue fit's own 76-band grid -----------------
    m76, rt76, g76 = make_models(wave[is_blue], obs[is_blue], chl)
    rrs76 = np.squeeze(model_rrs(m76, rt76, g76, med_blue))
    out["grid_check"] = float(np.abs(rrs76 - rrs_blue[is_blue]).max())

    spectra = {"wave": wave, "obs": obs, "sig": sig, "std_med": rrs_std,
               "blue_med": medp, "blue_lo": lo, "blue_hi": hi}
    return out, spectra


# ── the pilot ─────────────────────────────────────────────────────────────────

def fits_info(fit_ids: list[str]) -> pd.DataFrame:
    """``fits`` rows of ``fit_ids`` from the blue store (read-only)."""
    con = sqlite3.connect(f"file:{STORE / 'pab.db'}?mode=ro", uri=True)
    try:
        marks = ", ".join("?" for _ in fit_ids)
        return pd.read_sql(
            "SELECT fit_id, pab_version, chisq, wave_min, wave_max, nsteps, "
            f"created, rrs_source FROM fits WHERE fit_id IN ({marks})",
            con, params=fit_ids).set_index("fit_id")
    finally:
        con.close()


def pilot_rows(df: pd.DataFrame) -> pd.DataFrame:
    """The 16 pilot matchups in pair order, with ``pair`` and ``role``."""
    rows = []
    for k, (wmo, near, far) in enumerate(PILOT_PAIRS):
        for role, cyc in (("near", near), ("far", far)):
            d = df[(df.wmo == wmo) & (df.cycle == cyc)]
            if len(d) != 1:
                raise RuntimeError(f"{wmo}/{cyc}: {len(d)} rows in the matchup table")
            rows.append(d.iloc[0].to_dict() | {"pair": k, "role": role})
    return pd.DataFrame(rows)


def build_pilot() -> tuple[pd.DataFrame, dict]:
    """Table and spectra of the 16 pilot cycles (cached)."""
    df, _ = fo.load_table()
    pil = pilot_rows(df)
    ids = list(pil.fit_id) + [chain_path(f, BLUE_VERSION).stem for f in pil.fit_id]
    info = fits_info(ids)
    chisq = info["chisq"].to_dict()
    rows, spectra = [], {}
    for _, r in pil.iterrows():
        out, sp = matchup_table(r, chisq)
        out |= {"pair": r["pair"], "role": r["role"]}
        blue_id = chain_path(r.fit_id, BLUE_VERSION).stem
        out["db_wave_max_blue"] = float(info.loc[blue_id, "wave_max"])
        out["same_spectrum"] = (info.loc[blue_id, "rrs_source"]
                                == info.loc[r.fit_id, "rrs_source"])
        rows.append(out)
        for k, v in sp.items():
            spectra[f"{out['wmo']}_{out['cycle']}_{k}"] = v
        print(f"  {out['wmo']}/{out['cycle']} done", flush=True)
    tab = pd.DataFrame(rows)
    tab.to_csv(PILOT_CACHE, index=False)
    np.savez_compressed(PILOT_SPECTRA, **spectra)
    return tab, spectra


def pilot_report(t: pd.DataFrame) -> str:
    """Plain-text report of the pilot table."""
    L = []
    L.append("Blue fits, pilot: the 16 cycles of the eight l2gen pairs")
    L.append(f"bands used by the blue fits: {sorted(int(n) for n in t.n_blue.unique())}, "
             f"longest wavelength {t.blue_wave_max.max():.1f} nm; "
             f"fits.wave_max {sorted(float(w) for w in t.db_wave_max_blue.unique())}; "
             f"same replayed spectrum as v2.1: {bool(t.same_spectrum.all())}")
    L.append(f"model on the 136-band grid vs the 76-band grid at the blue median: "
             f"max |ΔRrs| = {t.grid_check.max():.2e} sr^-1")
    L.append(f"reduced χ² rebuilt here vs fits.chisq: std max |Δ| "
             f"{(t.chisq_std - t.chisq_std_db).abs().max():.3f}, blue max |Δ| "
             f"{(t.chisq_blue - t.chisq_blue_db).abs().max():.3f}")
    L.append("")
    L.append("cycle          role back   iy  bbp_argo |  R std [16,84]      R blue [16,84]     |"
             " β std  β blue | w(bbp700) dex std/blue | w(β) std/blue | red diff 1e-5 [16,84]"
             "  ratio     z")
    for _, r in t.iterrows():
        L.append(
            f"{r.wmo}/{r.cycle:<4d} {r.role:5s}{r.back:5.1f} {r.iy:5d} {r.bbp_argo*1e4:6.2f}e-4 |"
            f" {r.R_std:5.2f} [{r.R_std_lo:4.2f},{r.R_std_hi:5.2f}]"
            f"  {r.R_blue:5.2f} [{r.R_blue_lo:4.2f},{r.R_blue_hi:5.2f}] |"
            f" {r.beta_std:5.2f}{r.beta_edge_std or ' ':1s} {r.beta_blue:5.2f}{r.beta_edge_blue or ' ':1s} |"
            f"   {r.w_bbp700_std:5.3f} / {r.w_bbp700_blue:5.3f}      |"
            f" {r.w_beta_std:4.2f} / {r.w_beta_blue:4.2f}  |"
            f" {r.red_diff*1e5:+6.1f} [{r.red_diff_lo*1e5:+6.1f},{r.red_diff_hi*1e5:+6.1f}]"
            f" {r.red_ratio:5.2f} {r.red_z:+5.1f}")
    L.append("  (β flagged 0 or 2 when within 0.05 of that bound; z = red difference over the "
             "combined 1σ of observation and prediction)")
    L.append("")
    L.append("cycle          B_nw std [16,84] 1e-3         B_nw blue [16,84] 1e-3   | χ² std  χ² blue |"
             " χ²/band blue part: std, blue | red part: std, blue | cont obs ± σ, pred 1e-5 | std red resid")
    for _, r in t.iterrows():
        L.append(
            f"{r.wmo}/{r.cycle:<4d}   {r.Bnw_std*1e3:6.3f} [{r.Bnw_std_lo*1e3:6.3f},{r.Bnw_std_hi*1e3:6.3f}]"
            f"   {r.Bnw_blue*1e3:6.3f} [{r.Bnw_blue_lo*1e3:6.3f},{r.Bnw_blue_hi*1e3:6.3f}] |"
            f" {r.chisq_std:6.2f} {r.chisq_blue:7.2f} |"
            f"        {r.chi2pb_blue_std:6.2f} {r.chi2pb_blue_blue:6.2f}        |"
            f" {r.chi2pb_red_std:7.2f} {r.chi2pb_red_blue:8.2f} |"
            f" {r.cont_obs*1e5:6.1f} ± {r.cont_sig*1e5:4.1f}, {r.cont_pred*1e5:6.1f} |"
            f" {r.red_resid_std*1e5:+6.1f}")
    L.append("")
    L.append("pair                near/far ratio of R:  std   blue  |  R near std→blue   R far std→blue")
    for k, (wmo, near, far) in enumerate(PILOT_PAIRS):
        n = t[(t.pair == k) & (t.role == "near")].iloc[0]
        f = t[(t.pair == k) & (t.role == "far")].iloc[0]
        L.append(f"{wmo}/{near}-{far:<6d}                     {n.R_std / f.R_std:5.2f}  "
                 f"{n.R_blue / f.R_blue:5.2f}  |  {n.R_std:5.2f} → {n.R_blue:5.2f}     "
                 f"{f.R_std:5.2f} → {f.R_blue:5.2f}")
    L.append("")
    L.append("fluorescence on/off at the blue median (B7):")
    L.append(f"  below 600 nm: max |ΔRrs| over the 16 cycles = {t.fl_max_blue.max():.2e} sr^-1"
             f" = {t.fl_max_blue_sig.max():.4f} σ (median {t.fl_max_blue_sig.median():.4f} σ)")
    L.append(f"  beyond 600 nm: max |ΔRrs| = {t.fl_max_red.max():.2e} sr^-1, at "
             f"{t.loc[t.fl_max_red.idxmax(), 'fl_max_red_wave']:.0f} nm")
    L.append("")
    L.append("summary over the 16 cycles (not the test of B8):")
    L.append(f"  R blue / R std: median {np.median(t.R_blue / t.R_std):.2f}, "
             f"range {np.min(t.R_blue / t.R_std):.2f}–{np.max(t.R_blue / t.R_std):.2f}; "
             f"lower in {int((t.R_blue < t.R_std).sum())} of 16")
    L.append(f"  width of log10 bbp(700): median std {t.w_bbp700_std.median():.3f} dex, "
             f"blue {t.w_bbp700_blue.median():.3f} dex, ratio "
             f"{np.median(t.w_bbp700_blue / t.w_bbp700_std):.1f}")
    L.append(f"  width of log10 B_nw: median std {t.w_Bnw_std.median():.3f} dex, "
             f"blue {t.w_Bnw_blue.median():.3f} dex")
    L.append(f"  β: median std {t.beta_std.median():.2f}, blue {t.beta_blue.median():.2f}; "
             f"at a bound: std {int((t.beta_edge_std != '').sum())}, "
             f"blue {int((t.beta_edge_blue != '').sum())} of 16")
    L.append(f"  red difference: median {t.red_diff.median()*1e5:+.1f}e-5 sr^-1, positive in "
             f"{int((t.red_diff > 0).sum())} of 16; |z| < 2 in {int((t.red_z.abs() < 2).sum())}, "
             f"z > 3 in {int((t.red_z > 3).sum())}, z < -3 in {int((t.red_z < -3).sum())} of 16")
    return "\n".join(L)


def fig_blue_pilot(t: pd.DataFrame, spectra: dict, out: Path | None = None) -> Path:
    """One panel per pilot cycle: observed Rrs, the standard fit, the blue
    fit and its red prediction with the 16–84 % interval.

    Rows are pairs (near cycle left of its far cycle, two pairs per row).
    """
    out = out or FIG_DIR / "fig_blue_pilot.png"
    with plt.rc_context(fo.RC):
        fig, axes = plt.subplots(4, 4, figsize=(19.0, 13.5), constrained_layout=True)
        for ax, (_, r) in zip(axes.ravel(), t.iterrows()):
            g = lambda k: spectra[f"{r.wmo}_{r.cycle}_{k}"]  # noqa: E731
            wave, obs, sig = g("wave"), g("obs"), g("sig")
            blue, red = wave <= CUT, wave > CUT
            ax.errorbar(wave, obs * 1e3, yerr=sig * 1e3, fmt=".", ms=3, color="0.35",
                        ecolor="0.75", elinewidth=0.6, label="observed", zorder=1)
            ax.plot(wave, g("std_med") * 1e3, color="C0", lw=1.4,
                    label="standard fit (400–700)", zorder=2)
            # the blue fit where it was fitted (solid), its prediction beyond (dashed)
            for m, ls, lab in ((blue, "-", "blue fit (400–588)"),
                               (red, "--", "its red prediction")):
                ax.plot(wave[m], g("blue_med")[m] * 1e3, color="C3", lw=1.4, ls=ls,
                        label=lab, zorder=3)
                ax.fill_between(wave[m], g("blue_lo")[m] * 1e3, g("blue_hi")[m] * 1e3,
                                color="C3", alpha=0.25, lw=0, zorder=2)
            ax.axvline(CUT, color="0.6", lw=0.8, ls=":")
            ax.set_yscale("log")
            # keep the red end readable: the floor follows the prediction
            floor = max(min(np.nanmin(g("blue_lo")[red]), np.nanmin(obs[obs > 0])), 1e-6)
            ax.set_ylim(floor * 1e3 * 0.6, np.nanmax(obs) * 1e3 * 1.4)
            ax.set_title(
                f"{r.wmo}/{r.cycle} ({r.role}, back {r.back:.0f}°)\n"
                f"R {r.R_std:.2f} → {r.R_blue:.2f},  β {r.beta_std:.2f} → {r.beta_blue:.2f}",
                fontsize=13)
            # the red difference, inside the panel so the titles stay short
            ax.text(0.97, 0.95, f"red obs − pred\n{r.red_diff * 1e5:+.0f} ({r.red_z:+.1f}σ)",
                    transform=ax.transAxes, ha="right", va="top", fontsize=12)
            ax.tick_params(labelsize=12)
        for ax in axes[-1]:
            ax.set_xlabel("Wavelength (nm)", fontsize=14)
        for ax in axes[:, 0]:
            ax.set_ylabel(r"$R_{rs}$ ($10^{-3}$ sr$^{-1}$)", fontsize=14)
        axes[0, 0].legend(fontsize=11, loc="lower left")
        fig.suptitle("Pilot: standard fit and blue fit of the 16 cycles of the l2gen pairs "
                     r"(red obs − pred in $10^{-5}$ sr$^{-1}$ on the 618–672 nm continuum)",
                     fontsize=16)
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=130)
        plt.close(fig)
    return out


# ── the Matchup Sample ────────────────────────────────────────────────────────

def _one(args: tuple) -> tuple[dict, dict]:
    """:func:`matchup_table` for a worker process."""
    return matchup_table(*args)


def build_full() -> pd.DataFrame:
    """Table and spectra of the whole Matchup Sample (cached).

    The table is joined to :func:`fig_offset.load_table`; its columns that
    :func:`matchup_table` repeats are kept once.
    """
    df, _ = fo.load_table()
    blue_id = [chain_path(f, BLUE_VERSION).stem for f in df.fit_id]
    con = sqlite3.connect(f"file:{STORE / 'pab.db'}?mode=ro", uri=True)
    info = pd.read_sql("SELECT fit_id, chisq, success, accept_frac FROM fits WHERE "
                       "pab_version IN (?, ?)", con,
                       params=(STD_VERSION, BLUE_VERSION)).set_index("fit_id")
    con.close()
    chisq = info["chisq"].to_dict()
    jobs = [(r, {k: chisq[k] for k in (r.fit_id, b)})
            for (_, r), b in zip(df.iterrows(), blue_id)]
    # spawn: JAX does not survive a fork
    with ProcessPoolExecutor(N_WORKERS, mp_context=mp.get_context("spawn")) as ex:
        res = list(ex.map(_one, jobs, chunksize=20))
    rows = pd.DataFrame([o for o, _ in res])
    for tag, ids in (("std", df.fit_id), ("blue", blue_id)):
        rows[f"lm_ok_{tag}"] = info.loc[ids, "success"].to_numpy() == 1
        rows[f"accept_{tag}"] = info.loc[ids, "accept_frac"].to_numpy()
    tab = df.merge(rows.drop(columns=["wmo", "cycle", "back", "iy", "bbp_argo"]),
                   on="matchup_id", validate="one_to_one")
    tab["zone"] = frs.zone_of(tab.iy)
    wave = res[0][1]["wave"]
    if not all(np.array_equal(sp["wave"], wave) for _, sp in res):
        raise RuntimeError("the standard fits are not all on one wavelength grid")
    tab.to_csv(FULL_CACHE, index=False)
    np.savez_compressed(FULL_SPECTRA, wave=wave, matchup_id=rows.matchup_id.to_numpy(str),
                        **{k: np.array([sp[k] for _, sp in res], np.float32)
                           for k in res[0][1] if k != "wave"})
    return tab


def load_full() -> pd.DataFrame:
    """The cached table of :func:`build_full`."""
    return pd.read_csv(FULL_CACHE, keep_default_na=True).fillna(
        {"zone": "", "group": "", "beta_edge_std": "", "beta_edge_blue": ""})


def keep_in_test(t: pd.DataFrame) -> pd.Series:
    """The matchups that enter the test of prompt 7, for both fits.

    Out: a blue fit that failed, or whose χ² per band over its 76 bands is above
    :data:`CHI2PB_MAX` (the model does not describe the spectrum). **Chains that
    did not converge stay in**: they are nearly all fits with the lowest
    bbp(700), so leaving them out would raise the medians, the far one most.
    """
    return t["chi2pb_blue_blue"] <= CHI2PB_MAX      # False for a missing fit


def quality_groups(t: pd.DataFrame) -> dict[str, pd.Series]:
    """The groups of the quality report: all, scan zones, near, and the test's far."""
    return ({"all": pd.Series(True, t.index)} | {z: t.zone == z for z in frs.ZONES}
            | {"near": t.group == "near", "far (>50)": t.back > TEST_FAR_MIN})


def quality_report(t: pd.DataFrame) -> str:
    """Quality of the blue fits against the standard fits, by zone and group.

    Percentages are of the group. Nothing here uses the Argo backscatter.
    """
    groups = quality_groups(t)
    lines = [("matchups", lambda d, s: f"{len(d)}")]

    def frac(label, f):
        lines.append((label, lambda d, s: f"{int(f(d, s).sum())} ({100 * f(d, s).mean():.1f}%)"))

    def quant(label, col, fmt="{:.2f}", q=(16, 50, 84)):
        lines.append((label, lambda d, s: " ".join(
            fmt.format(v) for v in np.percentile(d[f"{col}_{s}"], q))))

    frac("least-squares step failed", lambda d, s: ~d[f"lm_ok_{s}"].astype(bool))
    frac("median beta < 0.05", lambda d, s: d[f"beta_{s}"] < BETA_EDGE)
    frac("median beta < 0.1", lambda d, s: d[f"beta_{s}"] < 0.1)
    frac("median beta > 1.95", lambda d, s: d[f"beta_{s}"] > BETA_MAX - BETA_EDGE)
    quant("median beta, 16 50 84 %", "beta")
    quant("beta width, 16 50 84 %", "w_beta")
    quant("share of samples at beta < 0.05", "f_beta0")
    quant("share of samples at beta > 1.95", "f_beta2")
    frac("median B_nw at a bound", lambda d, s: d[f"Bnw_edge_{s}"].astype(bool))
    frac("> 1 % of samples of B_nw at a bound", lambda d, s: d[f"f_bnw_{s}"] > 0.01)
    quant("bbp700 width (dex), 16 50 84 %", "w_bbp700", "{:.3f}")
    frac("bbp700 width > 0.3 dex", lambda d, s: d[f"w_bbp700_{s}"] > 0.3)
    frac("R-hat > 1.1", lambda d, s: d[f"rhat_{s}"] > 1.1)
    frac("walkers differ by > 2x", lambda d, s: d[f"spread_{s}"] > 2)
    quant("chi2 per band, 76 bands, 16 50 84 %", "chi2pb_blue")
    quant("  the same, 95 99 100 %", "chi2pb_blue", q=(95, 99, 100))
    frac("chi2 per band > 2", lambda d, s: d[f"chi2pb_blue_{s}"] > 2)

    out = [f"Quality of the {len(t)} blue fits (std = standard fit, same matchups)", ""]
    out.append(f"{'':38s}{'fit':5s}" + "".join(f"{g:>21s}" for g in groups))
    for label, f in lines:
        for s in ("std", "blue") if label != "matchups" else ("",):
            out.append(f"{label if s != 'blue' else '':38s}{s:5s}"
                       + "".join(f"{f(t[m], s):>21s}" for m in groups.values()))
    keep = keep_in_test(t)
    olig = t.bbp_argo.between(*OLIGO, inclusive="left")
    out += ["", f"rule: left out of both fits if chi2 per band of the blue fit > {CHI2PB_MAX:g}"]
    for label, sub in (("matchups", True), ("oligotrophic matchups", olig)):
        for what, m in ((label, sub), ("  left out", sub & ~keep),
                        ("  kept, blue walkers differ by > 2x", sub & keep & (t.spread_blue > 2))):
            out.append(f"{what:43s}" + "".join(f"{int((m & g).sum()):21d}"
                                               for g in groups.values()))
    out.append("")
    out.append(f"checks: blue bands {sorted(int(n) for n in t.n_blue.unique())}; 136- against 76-band grid "
               f"max |dRrs| {t.grid_check.max():.1e}; fluorescence below 600 nm max "
               f"{t.fl_max_blue_sig.max():.4f} sigma")
    for s in ("std", "blue"):
        d = (t[f"chisq_{s}"] / t[f"chisq_{s}_db"] - 1).abs()
        out.append(f"reduced chi2 here against fits.chisq, {s}: median {d.median():.1e}, "
                   f"99 % {d.quantile(0.99):.1e}, max {d.max():.1e}")
    return "\n".join(out)


def main(step: str = "pilot") -> None:
    """``pilot``, ``full`` or ``quality``; see the module docstring."""
    if step in ("full", "quality"):
        rep = quality_report(build_full() if step == "full" else load_full())
        QUALITY_REPORT.write_text(rep + "\n")
        print(rep)
        return
    if step != "pilot":
        sys.exit(__doc__)
    tab, spectra = build_pilot()
    rep = pilot_report(tab)
    PILOT_REPORT.write_text(rep + "\n")
    print(rep)
    print("figure:", fig_blue_pilot(tab, spectra))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pilot")
