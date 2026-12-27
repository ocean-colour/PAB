"""Is the red difference PACE's or the model's? Aqua MODIS as the referee
(``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits prompt 11).

On the MODIS matchups, in the MODIS bands: P is the PACE Rrs, M the MODIS Rrs
and F the prediction of the blue fit (400–588 nm). The number of the test is the
share of PACE's excess over the prediction that MODIS also sees, far from
backscatter at 667 nm,

    s = median(M − F) / median(P − F).

Limits fixed in the prompt: above :data:`S_HIGH` the difference is not PACE's
own, below :data:`S_LOW` it is; in between, or if the 95 % range crosses a
limit, it is not settled. Rrs are in 1e-5 sr⁻¹ in the report; ranges are 95 %,
resampling floats.

Usage: ``python blue_modis.py``
"""

from __future__ import annotations

import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import blue_red as br
import blue_table as bt
import fig_offset as fo
import modis_compare as mc
from pab.fit import FitConfig, run
from pab.fit.models import build_models

S_HIGH, S_LOW = 0.75, 0.25
MAIN = 667
BANDS = (488, 531, 547, 645, 667, 678)
UNIT = 1e5
N_BOOT = 5000
SEED = 20261227
#: Factors on the water (or total) absorption at which the model is evaluated.
FACTORS = np.array([1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4])
REPORT = bt.STORE / "blue_modis_report.txt"
FIG = bt.FIG_DIR / "fig_blue_modis_red.png"


def load() -> tuple[pd.DataFrame, dict]:
    """The MODIS matchups that pass the rule, with ``F_<band>``, and spectra."""
    b, sp = br.load()
    m = mc.load()
    pos = pd.Series(np.arange(len(b)), index=b.matchup_id)
    m = m[m.matchup_id.isin(pos.index)].reset_index(drop=True)
    row = pos[m.matchup_id].to_numpy()
    sp = {k: (v if k == "wave" else v[row]) for k, v in sp.items()}
    new, worst = {}, 0.0
    for band in BANDS:
        w, _ = mc.band_weights(sp["wave"], band)
        new[f"F_{band}"] = sp["blue_med"] @ w
        worst = max(worst, float(np.abs(sp["obs"] @ w - m[f"P_{band}"]).max()))
    if worst > 1e-9:
        raise RuntimeError(f"band averages of PACE differ from the stored ones by {worst:.1e}")
    cols = ["zone", "iy", "fit_id", "R_blue", "R_std"]
    t = pd.concat([m, pd.DataFrame(new), b.loc[row, cols].reset_index(drop=True)], axis=1)
    t.attrs["check"] = worst
    return t, sp


def draws(t: pd.DataFrame, n: int = N_BOOT) -> np.ndarray:
    """``n`` × matchups: how often each matchup is drawn when floats are."""
    rng = np.random.default_rng(SEED)
    code, fl = pd.factorize(t.wmo)
    return np.array([np.bincount(rng.integers(0, len(fl), len(fl)), minlength=len(fl))[code]
                     for _ in range(n)])


def boot(t: pd.DataFrame, stat, D: np.ndarray) -> tuple:
    """``stat(row indices)`` with its 95 % range over the draws ``D``."""
    i = np.arange(len(t))
    b = [stat(np.repeat(i, n)) for n in D]
    return (stat(i), *np.nanpercentile(b, [2.5, 97.5]))


def fmt(v, f="{:+.1f}") -> str:
    """``value (lo, hi)``."""
    return f"{f} ({f}, {f})".format(*v)


def share(t: pd.DataFrame, band: int, D=None, scale=None) -> dict:
    """P − F, M − F and their ratio s for the matchups ``t``.

    ``scale`` multiplies F (one factor per matchup).
    """
    D = draws(t) if D is None else D
    P, M, F = (t[f"{k}_{band}"].to_numpy() * UNIT for k in "PMF")
    F = F if scale is None else F * scale
    pf, mf = P - F, M - F
    med = np.median
    return {"n": len(t), "floats": t.wmo.nunique(), "F": med(F),
            "PF": boot(t, lambda i: med(pf[i]), D), "MF": boot(t, lambda i: med(mf[i]), D),
            "PM": boot(t, lambda i: med((P - M)[i]), D),
            "s": boot(t, lambda i: med(mf[i]) / med(pf[i]), D)}


def verdict(s: tuple) -> str:
    """The words of the test for ``s`` and its range."""
    if s[1] > S_HIGH:
        return "not PACE's own"
    if s[2] < S_LOW:
        return "PACE's own"
    return "not settled"


def line(name: str, r: dict) -> str:
    """One row of the table of shares."""
    return (f"  {name:26s}n {r['n']:3d}/{r['floats']:3d}  F {r['F']:5.1f}  P-F {fmt(r['PF'])}  "
            f"M-F {fmt(r['MF'])}  P-M {fmt(r['PM'])}  s {fmt(r['s'], '{:.2f}')}")


# ── what the model would need ─────────────────────────────────────────────────

def model_at(fit_id: str) -> dict:
    """The model of one blue fit at its median, on the full grid: as fitted,
    without Raman, without fluorescence, and with the water absorption scaled.

    The absorption is scaled at the red bands only, so the Raman excitation in
    the blue and green stays as it is.
    """
    ch = bt.load_chain(bt.chain_path(fit_id, bt.BLUE_VERSION))
    std = bt.load_chain(bt.chain_path(fit_id, bt.STD_VERSION))
    wave, med = np.asarray(std["wave"], float), np.median(ch["flat"], axis=0)
    red = wave > bt.CUT

    def rrs(factor=1.0, **switch):
        config = FitConfig(**switch)
        geom = run.fit_geometry(config, None, None, None)
        _, rt, models = build_models(config, wave, geom=geom)
        from bing.models import utils as model_utils
        model_utils.init_other_bits(models, Chl=np.array([float(std["Chl"])]), Y=None, Rrs=std["Rrs"])
        run.set_inelastic_Ed(models, geom, rt)
        models[0].a_w = np.where(red, factor, 1.0) * models[0].a_w
        out = np.squeeze(bt.model_rrs(models, rt, geom, med))[red]
        a, _, _ = run._split_flat(med[None], models[0].nparam, rt)
        return out, models[0].a_w[red], np.squeeze(models[0].eval_anw(a))[red]

    base, aw, anw = rrs()
    return {"base": base, "aw": aw, "anw": anw,
            "no_raman": rrs(include_Raman=False)[0], "no_fl": rrs(include_Chl_fl=False)[0],
            "scaled": np.array([rrs(f)[0] for f in FACTORS])}


def needs(t: pd.DataFrame, sp: dict) -> dict:
    """Medians over ``t`` of the gap and of what would close it, per red band.

    The factor on a_w is found per band from the medians over matchups of the
    scaled model and of the observation (Rrs falls steadily with a_w).
    """
    with ProcessPoolExecutor(bt.N_WORKERS, mp_context=mp.get_context("spawn")) as ex:
        res = list(ex.map(model_at, t.fit_id, chunksize=4))
    red = sp["wave"] > bt.CUT
    arr = {k: np.array([r[k] for r in res]) for k in res[0]}
    i = t.index.to_numpy()
    obs = sp["obs"][i][:, red]
    cached = np.median(np.abs(arr["base"] - sp["blue_med"][i][:, red]) / arr["base"])
    # the gap of each scaled model, and the factor at which its median is zero
    gap = np.median(obs[:, None, :] - arr["scaled"], axis=0) * UNIT
    factor = np.array([np.interp(0.0, g[::-1], FACTORS[::-1]) if g[0] > 0 > g[-1] else np.nan
                       for g in gap.T])        # reversed: np.interp needs a rising axis
    med = lambda x: np.median(x, axis=0)  # noqa: E731
    return {"wave": sp["wave"][red], "gap": gap[0], "factor": factor, "cached": cached,
            "raman": med(arr["base"] - arr["no_raman"]) * UNIT,
            "fl": med(arr["base"] - arr["no_fl"]) * UNIT, "base": med(arr["base"]) * UNIT,
            "aw": arr["aw"][0], "anw": med(arr["anw"])}


# ── report ────────────────────────────────────────────────────────────────────

def report(t: pd.DataFrame, need: dict) -> str:
    """All numbers of the prompt, as text."""
    far, near = t.back > bt.TEST_FAR_MIN, t.back < fo.NEAR_MAX
    pick = lambda m: t[m].reset_index(drop=True)  # noqa: E731
    f = pick(far)
    Df = draws(f)
    main = share(f, MAIN, Df)
    L = [f"MODIS as the referee: {len(t)} matchups, {far.sum()} far, {near.sum()} near "
         f"(band averages of PACE agree with the stored ones to {t.attrs['check']:.0e} sr^-1)",
         "", f"THE TEST, far, {MAIN} nm", line("far", main),
         f"  outcome: {verdict(main['s'])}", "", "beside it"]
    for b in (678, 645):
        L.append(line(f"far, {b} nm", share(f, b, Df)))
    o = t.bbp_argo.between(*bt.OLIGO, inclusive="left")
    for name, m in (("near", near), ("all", near | True), ("far, oligotrophic", far & o),
                    ("far, 2024", far & (t.year == 2024)), ("far, 2025", far & (t.year == 2025)),
                    ("far, MODIS back > 40", far & (t.m_back > mc.M_FAR_MIN))):
        L.append(line(f"{name}, {MAIN} nm", share(pick(m), MAIN)))

    L.append("\nthe prediction against MODIS where the fit saw data, far (P-F is the fit residual)")
    for b in (488, 531, 547):
        r = share(f, b, Df)
        L.append(f"  {b} nm: F {r['F']:6.1f}  P-F {fmt(r['PF'])}  M-F {fmt(r['MF'])}  P-M {fmt(r['PM'])}")
    q = (f.M_547 / f.P_547).to_numpy()
    L.append(f"  M / P at 547 nm: median {np.median(q):.3f}")
    L.append(line("F x M/P(547), each matchup", share(f, MAIN, Df, scale=q)))
    L.append(line("F x median M/P(547)", share(f, MAIN, Df, scale=np.median(q))))

    L.append(f"\nthe part that follows the scan, {MAIN} nm, by PACE's zone")
    for z in ("low edge", "mid-swath", "high edge"):
        L.append(line(z, share(pick(t.zone == z), MAIN)))
    D = draws(t)
    lo, mid, hi = ((t.zone == z).to_numpy() for z in ("low edge", "mid-swath", "high edge"))
    for lab, a in (("mid-swath - low edge", mid), ("high edge - low edge", hi)):
        for k, x in (("P-F", t.P_667 - t.F_667), ("M-F", t.M_667 - t.F_667), ("P-M", t.P_667 - t.M_667)):
            y = x.to_numpy() * UNIT
            L.append(f"  {lab:22s}{k}: " + fmt(boot(
                t, lambda i: np.median(y[i][a[i]]) - np.median(y[i][lo[i]]), D)))

    n = need
    use = np.isin(n["wave"], fo.RED_CONT_BANDS)
    L.append("\nwhat the model would need, far (model recomputed; median relative difference from "
             f"the cached prediction {n['cached']:.1e})")
    L.append("  nm: observed - predicted | predicted | factor on a_w | Raman | fluorescence | a_w, a_nw (1/m)")
    for lam in (613, 620, 640, 650, 660, 667, 672, 683, 699):
        i = int(np.argmin(np.abs(n["wave"] - lam)))
        L.append(f"  {n['wave'][i]:.0f}: {n['gap'][i]:5.1f} | {n['base'][i]:5.1f} | {n['factor'][i]:.2f} | "
                 f"{n['raman'][i]:5.1f} | {n['fl'][i]:5.1f} | {n['aw'][i]:.3f}, {n['anw'][i]:.4f}")
    L.append(f"  continuum (12 bands): gap {n['gap'][use].mean():.1f}, predicted {n['base'][use].mean():.1f}, "
             f"factor on a_w {np.nanmean(n['factor'][use]):.2f} "
             f"({np.nanmin(n['factor'][use]):.2f}-{np.nanmax(n['factor'][use]):.2f}), "
             f"Raman {n['raman'][use].mean():.1f}, fluorescence {n['fl'][use].mean():.1f}")
    return "\n".join(L)


def figure(t: pd.DataFrame, sp: dict) -> None:
    """M − F against P − F; medians by zone; the far spectra."""
    far = t.back > bt.TEST_FAR_MIN
    f = t[far]
    with plt.rc_context(fo.RC):
        fig, (a, b, c) = plt.subplots(1, 3, figsize=(20, 6.4), constrained_layout=True)
        x, y = (f.P_667 - f.F_667) * UNIT, (f.M_667 - f.F_667) * UNIT
        lim = (-25, 45)
        a.plot(x, y, "o", ms=5, alpha=0.45, color="C0", mew=0)
        a.plot(x.median(), y.median(), "D", ms=13, color="C1", mec="k", zorder=5,
               label=f"medians: {x.median():.1f} and {y.median():.1f}")
        a.plot(lim, lim, "k-", lw=1, label="MODIS sees all of it")
        a.axhline(0, color="k", ls="--", lw=1, label="MODIS sees none of it")
        n_out = int(((x < lim[0]) | (x > lim[1]) | (y < lim[0]) | (y > lim[1])).sum())
        a.set(xlim=lim, ylim=lim, xlabel=r"PACE − prediction ($10^{-5}$ sr$^{-1}$)",
              ylabel=r"MODIS − prediction ($10^{-5}$ sr$^{-1}$)",
              title=f"667 nm, far ({len(f)}, {n_out} outside)")
        a.legend(fontsize=11, loc="lower right")
        for k, (s, col, lab) in enumerate((("P", "C3", "PACE"), ("M", "C0", "MODIS"))):
            for j, z in enumerate(("low edge", "mid-swath", "high edge")):
                g = t[t.zone == z].reset_index(drop=True)
                v = ((g[f"{s}_667"] - g.F_667) * UNIT).to_numpy()
                m, lo, hi = boot(g, lambda i: np.median(v[i]), draws(g, 2000))
                b.errorbar(j + 0.16 * (k - 0.5), m, yerr=[[m - lo], [hi - m]], fmt="o", ms=9,
                           color=col, capsize=4, label=f"{lab} − prediction" if j == 0 else None)
        b.axhline(0, color="0.4", lw=0.9)
        b.set_xticks(range(3), ["low edge", "mid-swath", "high edge"])
        b.set(xlim=(-0.5, 2.5), xlabel="PACE scan zone", ylabel=r"median at 667 nm ($10^{-5}$ sr$^{-1}$)",
              title="medians, 95 % over floats")
        b.legend(fontsize=12)
        w, i = sp["wave"], np.flatnonzero(far)
        for m in (w <= bt.CUT, w > bt.CUT):
            c.plot(w[m], np.median(sp["obs"][i][:, m], axis=0) * 1e3, "-", color="C3", lw=1.8,
                   label="PACE" if m[0] else None)
            c.plot(w[m], np.median(sp["blue_med"][i][:, m], axis=0) * 1e3, "--", color="k", lw=1.6,
                   label="blue fit and its prediction" if m[0] else None)
        land = [645]
        for bands, mk, lab in (([412, 443, 488, 531, 547, 667, 678], "o", "MODIS"),
                               (land, "s", "MODIS, land band")):
            c.plot(bands, [f[f"M_{q}"].median() * 1e3 for q in bands], mk, ms=9, color="C0",
                   mfc="C0" if mk == "o" else "none", mew=1.6, zorder=5, label=lab)
        c.set(yscale="log", xlim=(480, 705), ylim=(0.1, 8), xlabel="Wavelength (nm)",
              ylabel=r"median $R_{rs}$ ($10^{-3}$ sr$^{-1}$)", title="far group")
        c.legend(fontsize=12)
        fig.savefig(FIG, dpi=140)
        plt.close(fig)


def main() -> None:
    """Print and store the report, and draw the figure."""
    t, sp = load()
    need = needs(t[t.back > bt.TEST_FAR_MIN], sp)
    rep = report(t, need)
    REPORT.write_text(rep + "\n")
    print(rep)
    figure(t, sp)


if __name__ == "__main__":
    main()
