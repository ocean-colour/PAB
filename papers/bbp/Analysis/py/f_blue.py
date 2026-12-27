"""
Which budget term has the shape of the mean offset in the blue
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompt 7b).

The mean offset of the real pairs follows f Lr from 555 to 672 nm and flattens
below 442 nm (prompt 7). Here the offsets (:func:`f_follow.spectra`) are
compared with the terms of the l2gen budgets on disk, all in Rrs units and at
the near cycle.

Shapes (one free amplitude each):

* ``Lr``, ``Lt'``, ``La``: the budget terms; the amplitude is a percentage;
* ``Rrs``: the near cycle's Rrs (t_sen, brdf, or more light from the water);
* ``const L``: a constant radiance; ``white``: a constant TOA reflectance
  (glint, foam, cloud light), i.e. constant L / F0; ``const Rrs``;
* ``NO2``: Lt' k_no2 M, per 1e15 molecules cm^-2 of vertical column. l2gen
  corrects NO2 from a monthly climatology (gas_opt = 495 holds NO2_BIT);
* ``Lr1``: Rayleigh light scattered once, F0 P (1 - exp(-tau M)) / (4 pi) x
  mu0 / (mu0 + mu). An error of the phase function acts mostly on this part.

Fits are weighted by the bootstrap error of the mean offset per band, never by
independent-band chi2. Errors resample whole floats. Models are compared on
floats left out of the fit.

Usage:
    python papers/bbp/Analysis/py/f_blue.py            # report and figure
    python papers/bbp/Analysis/py/f_blue.py terms      # re-read the budgets
"""

from __future__ import annotations

import functools
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import f_follow as ff
import f_pairs as fp
import f_shortcut as fs
import fig_offset as fo
import fig_red_scan as frs
import l2gen_budget as lb

# ── constants ─────────────────────────────────────────────────────────────────

TERMS = fp.OUT_DIR / "f_blue_terms.npz"
REPORT = fp.OUT_DIR / "f_blue_report.txt"
FIG = ff.FIG_DIR / "fig_f_blue.png"
RANGE = (400.0, 672.5)
BLUE = ff.BLUE_RANGE
BANDS = ff.BANDS
SHAPES = ("Lr", "Lt'", "La", "Rrs", "const L", "white", "const Rrs", "NO2", "Lr1")
#: Unit of each amplitude: factor from the fit, and name.
UNITS = {"Lr": (100, "%"), "Lt'": (100, "%"), "La": (100, "%"), "Rrs": (100, "%"),
         "const L": (1, "W/m2/um/sr"), "white": (1e5, "1e-5 L/F0"),
         "const Rrs": (1e5, "1e-5/sr"), "NO2": (1, "1e15/cm2"), "Lr1": (100, "%")}
#: Every single shape and every pair of shapes, for the covariance test.
ALL_MODELS = [(s,) for s in SHAPES] + [(a, c) for i, a in enumerate(SHAPES) for c in SHAPES[i + 1:]]
#: Added after the first fits: an aerosol error that vanishes in the NIR, where the
#: retrieval is anchored (l2gen: 750 and 870 nm), and grows towards the blue. An
#: error dA of the Angstrom exponent gives La ln(870 / wave) dA, or from 750 nm;
#: ``bend`` is La ln(750 / wave) ln(870 / wave), zero at both anchors.
EXTRAP = {"dA(870)": lambda w: np.log(870.0 / w), "dA(750)": lambda w: np.log(750.0 / w),
          "bend": lambda w: np.log(750.0 / w) * np.log(870.0 / w)}
UNITS.update({k: (1, "") for k in EXTRAP})
ALL_MODELS += [(k,) for k in EXTRAP] + [("dA(870)", "bend"), ("Lr", "dA(750)"), ("Lr", "bend")]
#: Bands of that test: those of the report, and a set that reaches into the UV.
UV_BANDS = (351, 380, 413, 442, 490, 555, 620, 672)
MODELS = [(s,) for s in SHAPES] + [("Lr", s) for s in SHAPES if s != "Lr"]
N_BOOT = 2000
N_SPLIT = 1000
SEED = 11
N_PROC = 8


# ── input ─────────────────────────────────────────────────────────────────────

@functools.lru_cache(maxsize=1)
def k_no2() -> np.ndarray:
    """NO2 cross section (cm^2) of the 286 bands, from the l2gen sensor table."""
    txt = (fs.SHARE / "oci" / "msl12_sensor_info.dat").read_text()
    m = re.findall(r"^k_no2\((\d+)\)\s*=\s*([\d.eE+-]+)", txt, re.M)
    if not m:
        raise RuntimeError("no k_no2 in the sensor table")
    return pd.Series({int(i): float(v) for i, v in m}).sort_index().to_numpy()


def near_terms(job: tuple) -> dict:
    """Shapes of one near cycle in Rrs units, and the NO2 l2gen corrected for."""
    wmo, cycle, far, back = job
    b = lb.read_budget(wmo, cycle)
    rf = lb.read_budget(wmo, far)["Rrs"]
    r = lb.to_rrs_units(b)
    w, conv, T = b["wave"], r["conv"], r["terms"]
    k = fs.band_index(w)
    info = fs.sensor_info()
    mu0, mu = np.cos(np.radians(b["solz"])), np.cos(np.radians(b["senz"]))
    M = 1 / mu0 + 1 / mu
    f0 = b["Es"] / (mu0 * b["t_sol"] * b["tg_sol"])          # F0 fsol, product units
    kn = k_no2()[k]
    tau = info["Tau_r"].to_numpy()[k] * b["pressure"] / 1013.25
    phase = 0.75 * (1 + np.cos(np.radians(180.0 - back))**2)
    lr1 = f0 * phase / (4 * np.pi) * mu0 / (mu0 + mu) * (1 - np.exp(-tau * M))
    # vertical NO2 column in the correction: -ln(tg) / M = N k_no2 + O3 k_oz (+ const)
    ko = k_oz()[k]
    s = (w >= 400) & (w <= 500)
    y = -np.log(b["tg_sol"] * b["tg_sen"])[s] / M
    a = np.column_stack([kn[s] * 1e15, ko[s]])
    n = np.linalg.lstsq(a / a.max(0), y, rcond=None)[0] / a.max(0)
    return {"wave": w, "Lr": T["Lr"], "Lt'": T["Lt'"], "La": T["La"], "Rrs": b["Rrs"],
            "const L": conv, "white": conv * f0, "const Rrs": np.ones_like(w),
            "NO2": T["Lt'"] * kn * M * 1e15, "Lr1": lr1 * conv, "n_no2": n[0], "o3": n[1], "off": b["Rrs"] - rf}


@functools.lru_cache(maxsize=1)
def k_oz() -> np.ndarray:
    """Ozone absorption coefficient of the 286 bands."""
    txt = (fs.SHARE / "oci" / "msl12_sensor_info.dat").read_text()
    m = re.findall(r"^k_oz\((\d+)\)\s*=\s*([\d.eE+-]+)", txt, re.M)
    return pd.Series({int(i): float(v) for i, v in m}).sort_index().to_numpy()


def pair_offset(job: tuple) -> np.ndarray:
    """Offset of one pair on every l2gen band, and Lr of its first cycle."""
    wmo, a, c = job
    x = lb.read_budget(wmo, a)
    return np.array([x["Rrs"] - lb.read_budget(wmo, c)["Rrs"], lb.to_rrs_units(x)["terms"]["Lr"]])


def load(rebuild: bool = False) -> tuple[pd.DataFrame, dict, np.ndarray, dict]:
    """All pairs, their spectra, the mask of real pairs with a budget, and the shapes.

    The shapes are arrays (pairs of the mask) x (l2gen bands, from 346 nm);
    ``off`` is the offset of the l2gen runs on the same bands.
    """
    t = ff.load()
    s = ff.spectra(t)
    has = ((t["kind"] == "real") & t["f_442_l2gen"].notna()).to_numpy()
    d = t[has]
    key = d["matchup_id_near"].to_numpy(str)
    if TERMS.exists() and not rebuild:
        with np.load(TERMS) as z:
            x = dict(z)
        if np.array_equal(x["key"], key):
            return t, s, has, x
    jobs = list(zip(d["wmo"], d["cycle_near"], d["cycle_far"], d["back_near"]))
    with ProcessPoolExecutor(N_PROC) as ex:
        rows = list(ex.map(near_terms, jobs))
    if any(not np.array_equal(r["wave"], rows[0]["wave"]) for r in rows):
        raise RuntimeError("bands differ between budgets")
    x = {k: np.array([r[k] for r in rows]) for k in SHAPES + ("n_no2", "o3", "off")}
    x["wave"] = rows[0]["wave"]
    c = t[(t["kind"] == "control") & t["f_442_l2gen"].notna()]
    with ProcessPoolExecutor(N_PROC) as ex:
        cc = np.array(list(ex.map(pair_offset, zip(c["wmo"], c["cycle_near"], c["cycle_far"]))))
    x["ctl_off"], x["ctl_Lr"] = cc[:, 0], cc[:, 1]
    k = np.searchsorted(x["wave"], s["wave"])
    if not np.array_equal(x["wave"][k], s["wave"]):
        raise RuntimeError("a band of the offsets is not in the budgets")
    miss = np.abs(x["off"][:, k] - s["off"][has]).max()
    print(f"largest difference of l2gen and NASA L2 offsets: {1e5 * miss:.2f}e-5")
    x["key"] = key
    np.savez(TERMS, **x)
    return t, s, has, x


# ── is it in the data ─────────────────────────────────────────────────────────

class Bands:
    """Band bookkeeping: gas-free fit mask, blue mask, and index of a wavelength."""

    def __init__(self, t: pd.DataFrame, wave: np.ndarray):
        am = t[["airmass_near", "airmass_far"]].to_numpy().ravel()
        self.wave = wave
        free = fo.gas_free(pd.DataFrame({"airmass": am}), wave)
        self.fit = free & (wave >= RANGE[0]) & (wave <= RANGE[1])
        self.blue = free & (wave >= BLUE[0]) & (wave <= BLUE[1])
        self.lw = np.log(wave[self.blue])

    def at(self, lam: float) -> int:
        """Index of the band nearest ``lam``."""
        return int(np.argmin(np.abs(self.wave - lam)))

    def slope(self, y: np.ndarray) -> float:
        """Log-log slope of ``y`` over the blue (NaN if a band is not positive)."""
        v = y[self.blue]
        v = v if v.mean() > 0 else -v
        return np.polyfit(self.lw, np.log(v), 1)[0] if (v > 0).all() else np.nan


def flat_stats(off, lr, wmo, b: Bands, how: str = "mean", anchor: float = 442.0) -> dict:
    """How far the offset falls below f Lr in the blue, for one set of pairs."""
    if how == "float":
        off, lr = (pd.DataFrame(v).groupby(wmo).mean().to_numpy() for v in (off, lr))
    f = np.median if how == "median" else np.mean
    o, x = f(off, axis=0), f(lr, axis=0)
    if anchor > 0:
        a = o[b.at(anchor)] / x[b.at(anchor)]
    else:                                   # one percentage over 413-586 nm (f_fit)
        m = b.fit & (b.wave >= 413) & (b.wave <= 586)
        a = np.sum(o[m] * x[m]) / np.sum(x[m]**2)
    out = {"slope diff": b.slope(o) - b.slope(x)}
    for w in (400, 413):
        out[f"short {w} (%)"] = 100 * (1 - o[b.at(w)] / (a * x[b.at(w)]))
        out[f"left {w}"] = 1e5 * (o[b.at(w)] - a * x[b.at(w)])
    return out


def draws(wmo: np.ndarray, n: int, seed: int = SEED):
    """Resamples of whole floats, as row positions."""
    return ff.float_draws(pd.DataFrame({"wmo": wmo}), n, seed)


def existence(t: pd.DataFrame, s: dict, has: np.ndarray, b: Bands) -> list[str]:
    """The flattening in subsets, with other averages and other anchors."""
    real = (t["kind"] == "real").to_numpy()
    med, near = t["med"].to_numpy(), (t["back_near"] < 10).to_numpy()
    sets = [("99 real pairs, mean", real, "mean", 442), ("35 with a budget, mean", has, "mean", 442),
            ("  the other 64", real & ~has, "mean", 442)]
    for lab, m in (("99", real), ("35", has)):
        sets += [(f"{lab}: median", m, "median", 442), (f"{lab}: one vote per float", m, "float", 442),
                 (f"{lab}: f_fit (413-586 nm)", m, "mean", -1), (f"{lab}: f at 555 nm", m, "mean", 555)]
    sets += [("99: Mediterranean", real & med, "mean", 442), ("99: elsewhere", real & ~med, "mean", 442),
             ("99: back < 10", real & near, "mean", 442), ("99: back 10-20", real & ~near, "mean", 442)]
    L = ["THE FLATTENING: slope 400-500 nm of the offset minus that of Lr; shortfall of the offset",
         "against f Lr at 400 and 413 nm in % and 1e-5 sr^-1 (95 % range over floats)"]
    for name, m, how, an in sets:
        o, x, w = s["off"][m], s["Lr"][m], t["wmo"].to_numpy()[m]
        v = flat_stats(o, x, w, b, how, an)
        q = pd.DataFrame([flat_stats(o[i], x[i], w[i], b, how, an) for i in draws(w, N_BOOT // 2)])
        lo, hi = q.quantile(.025), q.quantile(.975)
        L.append(f"  {name:28s} n={int(m.sum()):2d} " + "  ".join(
            f"{k} {v[k]:+.1f} ({lo[k]:+.1f}, {hi[k]:+.1f})" for k in v))
    return L


def pc1(off: np.ndarray, m: np.ndarray, scale: np.ndarray) -> tuple[np.ndarray, float]:
    """First principal component (sr^-1, over all bands) and its share of the variance.

    ``off`` is weighted by 1 / ``scale`` per band and centred.
    """
    z = (off - off.mean(0)) / scale
    _, sv, vt = np.linalg.svd(z[:, m], full_matrices=False)
    v = z[:, m] @ vt[0]
    load_ = z.T @ v / (v @ v)                # regress every band on the score
    out = load_ * scale * np.std(v)
    return out * np.sign(out[m].mean()), sv[0]**2 / np.sum(sv**2)


def scatter(t: pd.DataFrame, s: dict, b: Bands) -> list[str]:
    """First principal component of the pair-to-pair scatter, control and real."""
    L = ["", "FIRST PRINCIPAL COMPONENT OF THE SCATTER (unweighted, centred; 1e-5 sr^-1)"]
    one = np.ones(len(b.wave))
    for kind in ("control", "real"):
        m = (t["kind"] == kind).to_numpy()
        o, x, w = s["off"][m], s["Lr"][m].mean(0), t["wmo"].to_numpy()[m]
        p, share = pc1(o, b.fit, one)
        q = [pc1(o[i], b.fit, one)[0] for i in draws(w, N_BOOT // 2)]
        sl = np.array([b.slope(v) for v in q]) - b.slope(x)
        a = p[b.at(442)] / x[b.at(442)]
        L.append(f"  {kind}: {share:.0%} of the variance; slope minus that of Lr {b.slope(p) - b.slope(x):+.2f} "
                 f"({np.nanpercentile(sl, 2.5):+.2f}, {np.nanpercentile(sl, 97.5):+.2f}); at "
                 + ", ".join(f"{k}: {1e5 * p[b.at(k)]:.0f} (f Lr {1e5 * a * x[b.at(k)]:.0f})"
                             for k in BANDS))
    return L


# ── the fits ──────────────────────────────────────────────────────────────────

def fit(y: np.ndarray, X: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Weighted least squares amplitudes of the columns of ``X``."""
    sc = np.abs(X).max(0)
    return np.linalg.lstsq((X / sc) * w[:, None], y * w, rcond=None)[0] / sc


def model_table(off, shp: dict, wmo, b: Bands) -> list[dict]:
    """Every model: amplitudes, what is left per band, T2 test and left-out score.

    ``off`` is pairs x bands and may hold more pairs than the shapes; ``shp`` arrays
    with as many rows as ``off`` are resampled with it, others stay at their mean.
    """
    idx = list(draws(wmo, N_BOOT))
    m = b.fit
    bmean = np.array([off[i].mean(0) for i in idx])
    w = 1 / bmean.std(0)[m]
    own = {k: len(v) == len(off) for k, v in shp.items()}

    def mat(names, i):
        return np.column_stack([shp[k][i].mean(0) if own[k] and i is not None else shp[k].mean(0)
                                for k in names])

    # half-splits by float, the same for every model
    rng = np.random.default_rng(SEED)
    fl = np.unique(wmo)
    splits = []
    for _ in range(N_SPLIT):
        a = np.isin(wmo, rng.permutation(fl)[:len(fl) // 2])
        splits.append((np.flatnonzero(a), np.flatnonzero(~a)))
    kb = [b.at(v) for v in BANDS]
    G = len(fl)
    rows = []
    for names in MODELS:
        y, X = off.mean(0), mat(names, None)
        amp = fit(y[m], X[m], w)
        bamp, bleft = [], []
        for i, yb in zip(idx, bmean):
            Xb = mat(names, i)
            ab = fit(yb[m], Xb[m], w)
            bamp.append(ab)
            bleft.append(yb[kb] - Xb[kb] @ ab)
        bamp, bleft = np.array(bamp), np.array(bleft)
        left = y[kb] - X[kb] @ amp
        # Hotelling-like: what is left at the bands, minus the fitted directions
        ev, U = np.linalg.eigh(np.cov(bleft.T))
        keep = np.argsort(ev)[::-1][:len(kb) - len(names)]
        t2 = np.sum((U[:, keep].T @ left)**2 / ev[keep])
        p = len(keep)
        pval = stats.f.sf(t2 * (G - p) / (p * (G - 1)), p, G - p)
        sc = []
        for a, c in splits:
            for tr, te in ((a, c), (c, a)):
                ab = fit(off[tr].mean(0)[m], mat(names, tr)[m], w)
                sc.append(np.mean(((off[te].mean(0)[m] - mat(names, te)[m] @ ab) * w)**2))
        rows.append({"names": names, "amp": amp, "lo": np.percentile(bamp, 2.5, 0),
                     "hi": np.percentile(bamp, 97.5, 0), "left": left, "sd": bleft.std(0),
                     "p": pval, "rms": np.sqrt(np.mean((y[m] - X[m] @ amp)**2)),
                     "score": np.array(sc)})
    return rows


def model_text(rows: list[dict], title: str) -> list[str]:
    """The table of the models."""
    base = next(r for r in rows if r["names"] == ("Lr",))["score"]
    L = ["", title, "  score: mean squared miss on left-out floats, in units of the error of the mean "
         "offset; then its change from Lr alone and the share of splits that improve",
         "  p: Hotelling T2 of what is left at the bands (approximate); rms in 1e-5 sr^-1",
         "  left (1e-5 sr^-1, 1 sigma) at " + ", ".join(map(str, BANDS))]
    for r in rows:
        am = "; ".join(f"{n} {v * UNITS[n][0]:+.3g} ({lo * UNITS[n][0]:+.3g}, {hi * UNITS[n][0]:+.3g}) "
                       f"{UNITS[n][1]}" for n, v, lo, hi in zip(r["names"], r["amp"], r["lo"], r["hi"]))
        d = r["score"] - base
        L.append(f"  {' + '.join(r['names']):15s} score {r['score'].mean():5.2f} ({d.mean():+.2f}, "
                 f"{np.mean(d < 0):.0%}) p {r['p']:.2g} rms {1e5 * r['rms']:4.1f} | {am}")
        L.append("      left " + " ".join(f"{1e5 * v:+.1f}±{1e5 * e:.1f}"
                                          for v, e in zip(r["left"], r["sd"])))
    return L


def shape_corr(shp: dict, b: Bands) -> list[str]:
    """Correlation (cosine, no mean removed) between the shapes over the fit bands."""
    X = np.array([shp[k].mean(0)[b.fit] for k in SHAPES])
    X = X / np.linalg.norm(X, axis=1)[:, None]
    c = pd.DataFrame(X @ X.T, index=SHAPES, columns=SHAPES)
    L = ["", "LIKENESS OF THE SHAPES over the fit bands (cosine; 1 = the same shape)",
         c.round(3).to_string(), "Slope 400-500 nm and value at 400 / 413 / 555 / 672 nm over that at 442:"]
    for k in SHAPES:
        y = shp[k].mean(0)
        L.append(f"  {k:10s} {b.slope(y):+.2f}  " + " ".join(
            f"{y[b.at(v)] / y[b.at(442)]:.2f}" for v in (400, 413, 555, 672)))
    return L


def cov_models(off: np.ndarray, shp: dict, wmo: np.ndarray, kb: list[int],
               models=None) -> list[dict]:
    """Every model against the bands ``kb`` with the full covariance of the mean offset.

    The scatter between pairs is one shape, close to Lr, so the bands are strongly
    correlated and a plain weighted miss mostly measures that common amplitude.
    The covariance comes from the float resamples. ``p`` is Hotelling's T2 with the
    number of floats as sample size; ``score`` is the same distance on left-out
    floats (half splits), so an extra term must earn its place.
    """
    G = len(np.unique(wmo))
    O = off[:, kb]
    bm = np.array([O[i].mean(0) for i in draws(wmo, N_BOOT)])
    ci_ = np.linalg.inv(np.cov(bm.T))
    rng = np.random.default_rng(SEED)
    fl = np.unique(wmo)
    halves = [np.isin(wmo, rng.permutation(fl)[:G // 2]) for _ in range(N_SPLIT)]

    def amp(y, X):
        sc = np.abs(X).max(0)
        Z = X / sc
        return np.linalg.solve(Z.T @ ci_ @ Z, Z.T @ ci_ @ y) / sc

    out = []
    for names in models or ALL_MODELS:
        X = np.column_stack([shp[k].mean(0)[kb] for k in names])
        y = O.mean(0)
        a = amp(y, X)
        d = y - X @ a
        t2, p = d @ ci_ @ d, len(kb) - len(names)
        ab = np.array([amp(v, X) for v in bm])
        sc = []
        for h in halves:
            for tr in (h, ~h):
                e = O[~tr].mean(0) - X @ amp(O[tr].mean(0), X)
                sc.append(e @ ci_ @ e)
        out.append({"names": names, "amp": a, "lo": np.percentile(ab, 2.5, 0),
                    "hi": np.percentile(ab, 97.5, 0), "left": d, "t2": t2,
                    "p": stats.f.sf(t2 * (G - p) / (p * (G - 1)), p, G - p), "score": np.array(sc)})
    return sorted(out, key=lambda q: q["t2"] if len(q["names"]) == 2 else q["t2"] - 1e9)


def cov_text(rows: list[dict], title: str, bands, n_pair: int = 14) -> list[str]:
    """Table of :func:`cov_models`: all single shapes, the best pairs."""
    L = ["", title, f"  T2, p, median left-out distance; amplitudes (95 %); left (1e-5) at {bands}"]
    one = [r for r in rows if len(r["names"]) == 1]
    for r in one + [r for r in rows if len(r["names"]) == 2][:n_pair]:
        am = "; ".join(f"{n} {v * UNITS[n][0]:+.3g} ({lo * UNITS[n][0]:+.3g}, {hi * UNITS[n][0]:+.3g}) "
                       f"{UNITS[n][1]}" for n, v, lo, hi in zip(r["names"], r["amp"], r["lo"], r["hi"]))
        L.append(f"  {' + '.join(r['names']):18s} T2 {r['t2']:6.1f} p {r['p']:.1e} out "
                 f"{np.median(r['score']):6.1f} | {am} | " + " ".join(f"{1e5 * v:+.1f}" for v in r["left"]))
    return L


def uv_scatter(x: dict) -> list[str]:
    """Does the scatter keep the shape of Lr into the UV, where the mean does not?"""
    w = x["wave"]
    kb = [int(np.argmin(np.abs(w - v))) for v in (351, 371, 390, 400, 413, 442, 490, 555)]
    m = (w >= 350) & (w <= 672)
    L = ["", "PC1 OF THE SCATTER INTO THE UV over that at 442 nm, at " + ", ".join(f"{w[k]:.0f}" for k in kb)]
    for name, o, lr in (("real (35)", x["off"], x["Lr"]), ("control (10)", x["ctl_off"], x["ctl_Lr"])):
        p, sh = pc1(o, m, np.ones(len(w)))
        z, q = p / p[kb[5]], lr.mean(0) / lr.mean(0)[kb[5]]
        L += [f"  {name:13s} {sh:.0%} " + " ".join(f"{z[k]:.2f}" for k in kb),
              f"     Lr            " + " ".join(f"{q[k]:.2f}" for k in kb)]
    y = x["off"].mean(0)
    L.append("  mean offset of the 35 " + " ".join(f"{y[k] / y[kb[5]]:.2f}" for k in kb))
    return L


def aerosol_text(t: pd.DataFrame, has: np.ndarray, x: dict, rng_n: int = N_BOOT) -> list[str]:
    """What an extrapolation error of the aerosol predicts, against the data."""
    L = ["", "AEROSOL: does the offset grow with La, and is the retrieved aerosol different?"]
    d = t[has].assign(La442=1e5 * x["La"][:, int(np.argmin(np.abs(x["wave"] - 442)))])
    r = t[t["kind"] == "real"]
    for name, q, col in (("La(442), 35 pairs", d, "La442"), ("aot_865 near, 99 pairs", r, "aot_865_near")):
        rho, p, _ = ff.spearman(q[col].to_numpy(), q["off442_1e5"].to_numpy())
        hi = q[col] > q[col].median()
        a, c = q.loc[~hi], q.loc[hi]
        L.append(f"  offset(442) against {name}: rho {rho:+.2f} p {p:.2f}; mean {a['off442_1e5'].mean():+.0f} "
                 f"in the lower half ({a[col].mean():.3g}), {c['off442_1e5'].mean():+.0f} in the upper "
                 f"({c[col].mean():.3g})")
        v = [np.polyfit(q[col].to_numpy()[i], q["off442_1e5"].to_numpy()[i], 1)[1]
             for i in draws(q["wmo"].to_numpy(), rng_n)]
        L.append(f"    line at zero aerosol {np.polyfit(q[col], q['off442_1e5'], 1)[1]:+.0f} "
                 f"({np.percentile(v, 2.5):+.0f}, {np.percentile(v, 97.5):+.0f}); 0 if the error is "
                 "proportional to the aerosol")
    L.append(f"  La(442) of the near cycle, median {d['La442'].median():.0f}e-5 sr^-1")
    for kind, q in t.groupby("kind"):
        for col in ("angstrom", "aot_865"):
            v = (q[f"{col}_near"] - q[f"{col}_far"]).to_numpy()
            bs = [v[i].mean() for i in draws(q["wmo"].to_numpy(), rng_n)]
            L.append(f"  {kind}: {col} near - far, mean {v.mean():+.3f} "
                     f"({np.percentile(bs, 2.5):+.3f}, {np.percentile(bs, 97.5):+.3f})")
    return L


def uv_text(x: dict, wmo: np.ndarray, b: Bands) -> list[str]:
    """Models fitted from 400 to 672 nm, tried on the UV bands of the l2gen runs."""
    w = x["wave"]
    m = np.isin(w, b.wave[b.fit])
    uv = [int(np.argmin(np.abs(w - v))) for v in (351, 361, 371, 380, 390)]
    idx = list(draws(wmo, N_BOOT))
    bm = np.array([x["off"][i].mean(0) for i in idx])
    wt = 1 / bm.std(0)[m]
    y = x["off"].mean(0)
    L = ["", "UV, NOT USED IN THE FIT (35 pairs; 1e-5 sr^-1): what each model leaves, 1 sigma",
         "  offset          " + " ".join(f"{w[k]:.0f}: {1e5 * y[k]:+.0f}±{1e5 * bm[:, k].std():.0f}" for k in uv)]
    for names in ALL_MODELS:
        X = np.column_stack([x[k].mean(0) for k in names])
        left = y[uv] - X[uv] @ fit(y[m], X[m], wt)
        bl = []
        for i, yb in zip(idx, bm):
            Xb = np.column_stack([x[k][i].mean(0) for k in names])
            bl.append(yb[uv] - Xb[uv] @ fit(yb[m], Xb[m], wt))
        L.append(f"  {' + '.join(names):15s} " + " ".join(
            f"{1e5 * v:+.0f}±{1e5 * e:.0f}" for v, e in zip(left, np.std(bl, axis=0))))
    return L


# ── figure ────────────────────────────────────────────────────────────────────

SHOW = {("Lr",): ("#111111", "Lr"), ("Rrs",): ("#1a9850", "Rrs"),
        ("La", "const Rrs"): ("#d6336c", "La and a constant"),
        ("dA(750)",): ("#8a3ffc", "aerosol error, zero at 750 nm")}


def fig_blue(off, wmo, shp, x: dict, b: Bands):
    """Mean offset of all pairs with four models, what each leaves, and the UV test."""
    m = b.fit
    bm = np.array([off[i].mean(0) for i in draws(wmo, 1000)])
    lo, hi = 1e5 * np.percentile(bm, [16, 84], axis=0)
    y, w = off.mean(0), np.where(m, b.wave, np.nan)
    wt = 1 / bm.std(0)[m]
    blue = ff.COLORS["real"]
    with plt.rc_context(frs.RC):
        fig, ax = plt.subplots(1, 3, figsize=(17, 5.4), constrained_layout=True)
        ax[0].fill_between(w, lo, hi, color=blue, alpha=.25, lw=0)
        ax[0].plot(w, 1e5 * y, color=blue, lw=2.6, label=f"mean offset ({len(off)} pairs)")
        # third panel: the 35 pairs, fitted on the same bands, shown into the UV
        ow, oy = x["wave"], x["off"].mean(0)
        om = np.isin(ow, b.wave[m])
        see = (ow >= 350) & ((ow < 400) | om)
        gw = np.where(see, ow, np.nan)
        bo = np.array([x["off"][i].mean(0) for i in draws(x["wmo"], 1000)])
        l2, h2 = 1e5 * np.percentile(bo, [16, 84], axis=0)
        ax[2].axvspan(350, 400, color="0.93", lw=0, zorder=0)
        ax[2].text(352, 4, "not used in the fit", fontsize=11, color="0.3")
        ax[2].fill_between(gw, l2, h2, color=blue, alpha=.25, lw=0)
        ax[2].plot(gw, 1e5 * oy, color=blue, lw=2.6, label=f"mean offset ({len(x['off'])} pairs)")
        for n, (c, lab) in SHOW.items():
            X = np.column_stack([shp[k].mean(0) for k in n])
            z = X @ fit(y[m], X[m], wt)
            ax[0].plot(w, 1e5 * z, color=c, lw=1.7, ls="--", label=lab)
            ax[1].plot(w, 1e5 * (y - z), color=c, lw=2, label=lab)
            X = np.column_stack([x[k].mean(0) for k in n])
            ax[2].plot(gw, 1e5 * X @ fit(oy[om], X[om], 1 / bo.std(0)[om]), color=c, lw=1.7, ls="--",
                       label=lab)
        ax[1].axhline(0, color=blue, lw=1)
        ax[0].set(ylabel=r"Rrs offset ($10^{-5}$ sr$^{-1}$)", xlim=(398, 675))
        ax[1].set(ylabel=r"offset $-$ model ($10^{-5}$ sr$^{-1}$)", xlim=(398, 675))
        ax[2].set(ylabel=r"Rrs offset ($10^{-5}$ sr$^{-1}$)", xlim=(350, 675), ylim=(0, 320))
        for a in ax:
            a.set(xlabel="wavelength (nm)")
            a.legend(frameon=False, fontsize=11)
    return fig


# ── main ──────────────────────────────────────────────────────────────────────

def _models(job: tuple) -> list[dict]:
    """:func:`model_table` for a worker process."""
    return model_table(*job)


def main(step: str = "all"):
    """Report and figure (``terms``: read the budgets again first)."""
    t, s, has, shp = load(rebuild=step == "terms")
    b = Bands(t, s["wave"])
    real = (t["kind"] == "real").to_numpy()
    wmo = t["wmo"].to_numpy()
    kb = np.searchsorted(shp["wave"], s["wave"])
    for k, f in EXTRAP.items():
        shp[k] = shp["La"] * f(shp["wave"])
    names = SHAPES + tuple(EXTRAP)
    fshp = {k: shp[k][:, kb] for k in names}
    # all 99: their own Lr from the shortcut; the other shapes from the 35
    all_shp = {**fshp, "Lr": s["Lr"][real]}
    with ProcessPoolExecutor(3) as ex:
        ex1 = ex.submit(existence, t, s, has, b)
        m35 = ex.submit(_models, (s["off"][has], fshp, wmo[has], b))
        m99 = ex.submit(_models, (s["off"][real], all_shp, wmo[real], b))
        L = [f"{int(has.sum())} real pairs with a budget, {len(np.unique(wmo[has]))} floats; "
             f"{int(b.fit.sum())} gas-free bands {RANGE}", ""] + ex1.result()
        rows, rows9 = m35.result(), m99.result()
    L += scatter(t, s, b) + shape_corr(fshp, b)
    # the scale of the NO2 correction, and of the Lr check against the shortcut
    n = shp["n_no2"]
    L += ["", f"NO2 in the correction (vertical, 1e15 cm^-2): median {np.median(n):.1f}, "
          f"{n.min():.1f} to {n.max():.1f}; ozone {1e3 * np.median(shp['o3']):.0f} DU (check)",
          "  1e15 cm^-2 of NO2 is worth (1e-5 sr^-1): " + ", ".join(
              f"{v}: {1e5 * fshp['NO2'].mean(0)[b.at(v)]:.1f}" for v in BANDS)]
    q = fshp["Lr1"].mean(0) / fshp["Lr"].mean(0)
    L.append("  Lr1 / Lr: " + ", ".join(f"{v}: {q[b.at(v)]:.2f}" for v in BANDS))
    L += model_text(rows, "MODELS, the 35 pairs with a budget")
    L += model_text(rows9, "MODELS, all 99 pairs (Lr of each pair; other shapes: mean of the 35)")
    k7, w = [b.at(v) for v in BANDS], shp["wave"]
    k8 = [int(np.argmin(np.abs(w - v))) for v in UV_BANDS]
    with ProcessPoolExecutor(3) as ex:
        c99 = ex.submit(cov_models, s["off"][real], all_shp, wmo[real], k7)
        c35 = ex.submit(cov_models, s["off"][has], fshp, wmo[has], k7)
        cuv = ex.submit(cov_models, shp["off"], {k: shp[k] for k in names}, wmo[has], k8)
        L += cov_text(c99.result(), "FULL COVARIANCE, 99 pairs", BANDS)
        L += cov_text(c35.result(), "FULL COVARIANCE, 35 pairs", BANDS)
        L += cov_text(cuv.result(), "FULL COVARIANCE WITH THE UV, 35 pairs", UV_BANDS)
    L += aerosol_text(t, has, shp) + uv_scatter(shp) + uv_text(shp, wmo[has], b)
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    fig = fig_blue(s["off"][real], wmo[real], {**fshp, **all_shp}, {**shp, "wmo": wmo[has]}, b)
    fig.savefig(FIG, dpi=150)
    plt.close(fig)
    print(f"✓ {REPORT}\n✓ {FIG}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
