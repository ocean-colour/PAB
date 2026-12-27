"""
What ``f`` looks like and what it follows
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompt 7).

Input is ``f_table.csv`` (:mod:`f_table`), its 99 real and 41 control pairs;
the three pairs with ``kind`` = ``earlier`` are left out. ``f`` means
``f_442``; ``f_fit`` is the check (Q&A/Prep F21).

* **Distribution and noise.** Two spreads are used: half the 16-84 % width,
  which ignores the tails, and the standard deviation. The intrinsic spread is
  sqrt(spread² − noise²), with the noise taken (a) from the two Rrs
  uncertainties, or (b) from the control pairs. For (b) the offsets of the
  control pairs are divided by the median Lr of the *real* pairs, because the
  Lr of a control pair is larger (long slant path) and would hide noise.
* **Dependences.** Spearman rank coefficients against the quantities of F8 for
  both cycles. Pairs of one float are not independent, so next to the usual
  p-value there is one from a bootstrap over floats. Holm and
  Benjamini-Hochberg corrections cover the whole table.
* **Days apart** and **floats** (spread within and between, with a
  permutation test).
* **Shape of Lr** (F22): offset − f Lr per band, averaged over all pairs.

Every interval resamples whole floats, the same floats for real and control.

Usage:
    python papers/bbp/Analysis/py/f_follow.py            # everything
    python papers/bbp/Analysis/py/f_follow.py spectra    # rebuild the cache
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import f_pairs as fp
import f_table as ft
import fig_atmcorr as fa
import fig_offset as fo
import fig_red_scan as frs

# ── constants ─────────────────────────────────────────────────────────────────

SPECTRA = fp.OUT_DIR / "f_spectra.npz"
REPORT = fp.OUT_DIR / "f_follow_report.txt"
DEP_CSV = fp.OUT_DIR / "f_dependence.csv"
FIG_DIR = fa.DEFAULT_OUT_DIR
N_BOOT = 4000
#: Processes at once.
N_PROC = 8
SEED = 7
COLORS = fp.COLORS
#: Bands (nm) of the shape test.
BANDS = (400, 413, 442, 490, 555, 620, 672)
#: Range (nm) of the power-law slope of the mean spectra.
SLOPE_RANGE = (413.0, 672.5)
#: The same for the blue alone, where the two part.
BLUE_RANGE = (400.0, 500.0)
#: Fewest pairs of a float in the float comparison.
MIN_FLOAT = 3
#: Quantities of F8, with axis labels, by figure.
GEOMETRY = {"back": "back (°)", "theta_s": "solar zenith angle (°)",
            "theta_v": "view zenith angle (°)", "iy": "scan pixel iy",
            "airmass": "air mass"}
ATMOSPHERE = {"aot_865": "aot_865", "angstrom": "angstrom", "absaer": "ABSAER flag",
              "rh925": "humidity at 925 hPa (%)", "windspeed": "wind speed (m/s)",
              "pressure": "surface pressure (hPa)", "ozone": "ozone (DU)"}
SCENE = {"date": "days since 2024-01-01", "lat": "latitude (°)", "cloud_frac": "cloud fraction"}
#: Not in F8, tested apart: the Argo values.
EXTRA = {"bbp_argo": "Argo bbp(700)", "chla": "Argo chlorophyll"}
MED = (30.0, 46.0, -6.0, 36.5)


def basin(lat: float, lon: float) -> str:
    """Coarse basin of a matchup; the Mediterranean, two thirds of the pairs, is split."""
    if MED[0] <= lat <= MED[1] and MED[2] <= lon <= MED[3]:
        if lon < 10:
            return "W Mediterranean"
        if lon < 15.5 and lat < 43:
            return "Tyrrhenian Sea"
        return "Adriatic Sea" if lat >= 40 else "Ionian, Levant"
    if lat > 50 and 9 < lon < 31:
        return "Baltic Sea"
    if 20 <= lon < 110:
        return "Indian Ocean"
    if -70 <= lon < 20:
        return "Atlantic"
    return "Equatorial Pacific" if abs(lat) < 5 else "other Pacific"


# ── input ─────────────────────────────────────────────────────────────────────

def load() -> pd.DataFrame:
    """Real and control pairs, with date, Mediterranean flag and region added."""
    t = pd.read_csv(ft.CSV)
    t = t[t["kind"].isin(["real", "control"])].reset_index(drop=True)
    for s in ("near", "far"):
        d = pd.to_datetime(t[f"t_{s}"], format="ISO8601", utc=True)
        t[f"date_{s}"] = (d - pd.Timestamp("2024-01-01", tz="UTC")).dt.total_seconds() / 86400
        t[f"absaer_{s}"] = t[f"absaer_{s}"].astype(float)
    t["med"] = (t["lat_near"].between(*MED[:2]) & t["lon_near"].between(*MED[2:]))
    t["region"] = [basin(a, o) for a, o in zip(t["lat_near"], t["lon_near"])]
    # control offsets on the Lr scale of the real pairs (see the module doc)
    lr0 = t.loc[t["kind"] == "real", "Lr442_1e5"].median()
    c = t["kind"] == "control"
    t["f_scaled"] = np.where(c, 100 * t["off442_1e5"] / lr0, t["f_442"])
    t["f_scaled_err"] = np.where(c, 100 * t["off442_err_1e5"] / lr0, t["f_442_err"])
    return t


def spectra(t: pd.DataFrame, rebuild: bool = False) -> dict:
    """Offset and Lr_Rrs spectra (sr^-1) of the pairs of ``t``, cached."""
    key = (t["matchup_id_near"] + "|" + t["matchup_id_far"]).to_numpy(str)
    if SPECTRA.exists() and not rebuild:
        with np.load(SPECTRA) as z:
            s = dict(z)
        if np.array_equal(s["key"], key):
            return s
    cyc = ft.cycle_inputs(ft.matchups(t))
    a = [cyc[i] for i in t["matchup_id_near"]]
    b = [cyc[i] for i in t["matchup_id_far"]]
    s = {"key": key, "wave": fo.load_table()[1]["wave"],
         "off": np.array([x["Rrs"] - y["Rrs"] for x, y in zip(a, b)]),
         "Lr": np.array([x["Lr"] for x in a])}
    np.savez(SPECTRA, **s)
    return s


# ── statistics ────────────────────────────────────────────────────────────────

def float_draws(t: pd.DataFrame, n: int = N_BOOT, seed: int = SEED):
    """Yield row positions of ``t`` for ``n`` resamples of whole floats."""
    rng = np.random.default_rng(seed)
    rows = [np.flatnonzero(t["wmo"].to_numpy() == w) for w in t["wmo"].unique()]
    for _ in range(n):
        yield np.concatenate([rows[k] for k in rng.integers(0, len(rows), len(rows))])


def half_width(x) -> float:
    """Half the 16-84 % width."""
    return 0.5 * float(np.diff(np.percentile(x, [16, 84]))[0])


def sroot(v: float) -> float:
    """Square root that keeps the sign, so a negative excess stays visible."""
    return float(np.sign(v) * np.sqrt(abs(v)))


def spreads(t: pd.DataFrame, col: str, err: str) -> dict:
    """Location, spread, noise and intrinsic spread for one column of ``f``."""
    real = (t["kind"] == "real").to_numpy()
    x, e = t[col].to_numpy(), t[err].to_numpy()
    out = {}
    for name, m in (("real", real), ("ctl", ~real)):
        out[f"med_{name}"], out[f"mean_{name}"] = np.median(x[m]), np.mean(x[m])
        out[f"hw_{name}"], out[f"sd_{name}"] = half_width(x[m]), np.std(x[m], ddof=1)
        out[f"hwerr_{name}"] = np.median(e[m])
        out[f"sderr_{name}"] = np.sqrt(np.mean(e[m]**2))
        for s in ("hw", "sd"):
            out[f"{s}_excess_{name}"] = sroot(out[f"{s}_{name}"]**2 - out[f"{s}err_{name}"]**2)
    for s in ("hw", "sd"):
        out[f"{s}_real_over_ctl"] = sroot(out[f"{s}_real"]**2 - out[f"{s}_ctl"]**2)
    out["med_diff"] = out["med_real"] - out["med_ctl"]
    out["mean_diff"] = out["mean_real"] - out["mean_ctl"]
    return out


def boot_ci(t: pd.DataFrame, func, q=(2.5, 16, 84, 97.5)) -> tuple[dict, pd.DataFrame]:
    """``func(t)`` (a dict) and its percentiles over float resamples."""
    val = func(t)
    d = pd.DataFrame([func(t.iloc[i]) for i in float_draws(t)])
    return val, pd.DataFrame({p: d.quantile(p / 100) for p in q})


def corrections(p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Holm and Benjamini-Hochberg adjusted p-values."""
    n, o = len(p), np.argsort(p)
    holm, bh = np.empty(n), np.empty(n)
    holm[o] = np.minimum(1, np.maximum.accumulate(p[o] * (n - np.arange(n))))
    bh[o] = np.minimum(1, np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1])
    return holm, bh


def within(d: pd.DataFrame, col: str) -> pd.Series:
    """``col`` minus its mean over the float (floats with MIN_FLOAT pairs only)."""
    g = d.groupby("wmo")[col]
    return (d[col] - g.transform("mean")).where(g.transform("size") >= MIN_FLOAT)


def spearman(x, y) -> tuple[float, float, int]:
    """Spearman rho, p and n over the finite values (NaN if x is constant)."""
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 5 or np.ptp(x[m]) == 0:
        return np.nan, np.nan, int(m.sum())
    r = stats.spearmanr(x[m], y[m])
    return float(r.statistic), float(r.pvalue), int(m.sum())


def _dep_row(job: tuple) -> dict:
    """One row of :func:`dependence`: (name, real pairs, control pairs), the quantity as ``x``."""
    q, r, c = job
    x, y = r["x"].to_numpy(float), r["f_442"].to_numpy()
    xi, yi = within(r, "x").to_numpy(), within(r, "f_442").to_numpy()
    rho, p, n = spearman(x, y)
    rin, pin, _ = spearman(xi, yi)
    draws = list(float_draws(r, N_BOOT // 2))
    bs = np.array([spearman(x[i], y[i])[0] for i in draws])
    big = r[np.isfinite(yi)].reset_index(drop=True)      # only floats with enough pairs
    xb, yb = within(big, "x").to_numpy(), within(big, "f_442").to_numpy()
    bi = np.array([spearman(xb[i], yb[i])[0] for i in float_draws(big, N_BOOT // 2)])
    rc = spearman(c["x"].to_numpy(float), c["f_442"].to_numpy())
    return {"quantity": q, "n": n, "rho": rho, "lo95": np.nanpercentile(bs, 2.5),
            "hi95": np.nanpercentile(bs, 97.5), "p": p,
            "p_float": 2 * stats.norm.sf(abs(rho) / np.nanstd(bs)),
            "rho_fit": spearman(x, r["f_fit"].to_numpy())[0],
            "rho_off": spearman(x, r["off442_1e5"].to_numpy())[0],
            "rho_in": rin, "p_in": pin, "p_in_float": 2 * stats.norm.sf(abs(rin) / np.nanstd(bi)),
            "rho_ctl": rc[0], "p_ctl": rc[1]}


def dependence(t: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Spearman of ``f`` against each column, for real and control pairs.

    ``p_float`` is two-sided from rho / (its bootstrap sigma over floats).
    ``rho_in`` uses deviations from the float means: it has no part from
    differences between floats. ``rho_off`` is against the offset in sr^-1.
    """
    keep = ["wmo", "f_442", "f_fit", "off442_1e5"]
    jobs = []
    for q in cols:
        d = t[keep].assign(x=t[q].astype(float))
        jobs.append((q, d[t["kind"] == "real"].reset_index(drop=True), d[t["kind"] == "control"]))
    with ProcessPoolExecutor(N_PROC) as ex:
        d = pd.DataFrame(list(ex.map(_dep_row, jobs)))
    d["holm"], d["bh"] = corrections(d["p"].to_numpy())
    d["holm_float"], d["bh_float"] = corrections(d["p_float"].to_numpy())
    d["holm_in"] = corrections(d["p_in"].to_numpy())[0]
    d["holm_in_float"] = corrections(d["p_in_float"].to_numpy())[0]
    return d.sort_values("p").reset_index(drop=True)


def float_components(d: pd.DataFrame, col: str = "f_442", seed: int = SEED) -> dict:
    """Spread within and between floats with MIN_FLOAT pairs (one-way ANOVA).

    The p-value shuffles the float labels, so it needs no normal errors.
    """
    d = d[d.groupby("wmo")["wmo"].transform("size") >= MIN_FLOAT]
    g, y = pd.factorize(d["wmo"])[0], d[col].to_numpy()
    n = np.bincount(g)
    k, N = len(n), len(y)

    def ms(v):
        m = np.bincount(g, v) / n
        return (np.sum(n * (m - v.mean())**2) / (k - 1), np.sum((v - m[g])**2) / (N - k))

    msb, msw = ms(y)
    n0 = (N - np.sum(n**2) / N) / (k - 1)
    rng = np.random.default_rng(seed)
    sh = np.array([np.divide(*ms(rng.permutation(y))) for _ in range(N_BOOT)])
    return {"floats": k, "pairs": N, "within": np.sqrt(msw), "between": sroot((msb - msw) / n0),
            "F": msb / msw, "p": (1 + np.sum(sh >= msb / msw)) / (N_BOOT + 1),
            "err": np.sqrt(np.mean(d["f_442_err"]**2))}


def shape(t: pd.DataFrame, s: dict) -> dict:
    """Mean offset, mean f Lr and what is left, with float-resampled draws.

    ``f`` is each pair's own ``f_442``, so nothing is left at 442 nm.
    ``rows`` of the draws keep real and control on the same floats.
    """
    k = int(np.argmin(np.abs(s["wave"] - ft.WAVE)))
    flr = s["off"][:, [k]] / s["Lr"][:, [k]] * s["Lr"]
    real = (t["kind"] == "real").to_numpy()
    free = fo.gas_free(pd.DataFrame({"airmass": t[["airmass_near", "airmass_far"]].to_numpy()
                                     .ravel()}), s["wave"])
    fit = free & (s["wave"] >= SLOPE_RANGE[0]) & (s["wave"] <= SLOPE_RANGE[1])
    lw = np.log(s["wave"][fit])
    out = {"wave": s["wave"], "free": free, "fit": fit}

    def slope(y):
        return np.polyfit(lw, np.log(y[fit]), 1)[0] if (y[fit] > 0).all() else np.nan

    for name, m in (("real", real), ("ctl", ~real)):
        i0 = np.flatnonzero(m)
        draws = [i[m[i]] for i in float_draws(t)]
        o = {"off": s["off"][i0].mean(0), "flr": flr[i0].mean(0)}
        bo = np.array([s["off"][i].mean(0) for i in draws if len(i)])
        bl = np.array([flr[i].mean(0) for i in draws if len(i)])
        o.update(boff=bo, bflr=bl, med_left=np.median((s["off"] - flr)[i0], axis=0),
                 # one vote per float
                 float_left=pd.DataFrame((s["off"] - flr)[i0]).groupby(
                     t["wmo"].to_numpy()[i0]).mean().mean().to_numpy())
        if name == "real":
            o["slope_off"], o["slope_lr"] = slope(o["off"]), slope(o["flr"])
            o["bslope"] = np.array([slope(a) - slope(b) for a, b in zip(bo, bl)])
            o["bslope_off"] = np.array([slope(a) for a in bo])
        out[name] = o
    return out


# ── report ────────────────────────────────────────────────────────────────────

def ci(b: pd.DataFrame, k: str) -> str:
    """'(lo to hi)' of the 95 % range."""
    return f"({b.at[k, 2.5]:+.2f} to {b.at[k, 97.5]:+.2f})"


def _noise_set(job: tuple) -> list[str]:
    """Report lines of one subset and column of :func:`noise_text`."""
    name, d, c, e = job
    v, b = boot_ci(d, lambda x: spreads(x, c, e))
    n = d["kind"].value_counts()
    return ([f" {name}, {c}: {n['real']} real, {n['control']} control"]
            + [f"   {k:18s} {v[k]:+6.2f} {ci(b, k)}" for k in v])


def noise_text(t: pd.DataFrame) -> list[str]:
    """Distribution, noise and intrinsic spread."""
    L = ["DISTRIBUTION AND NOISE (%, 95 % range over floats)"]
    sets = {"all": t, "without |f| > 6": t[t["f_442"].abs() <= 6],
            "Mediterranean": t[t["med"]], "elsewhere": t[~t["med"]],
            "at most 15 days": t[t["days"] <= 15],
            "without far cycles in 2+ pairs": t.sort_values("days").drop_duplicates(
                ["kind", "wmo", "cycle_far"])}
    scaled = ("f_scaled", "f_scaled_err")
    jobs = [("all", t, "f_442", "f_442_err"), ("all", t, "f_fit", "f_fit_err_corr")]
    jobs += [(name, d, *scaled) for name, d in sets.items()]
    with ProcessPoolExecutor(N_PROC) as ex:
        for lines in ex.map(_noise_set, jobs):
            L += lines
    for kind, d in t.groupby("kind"):
        z = d["f_442"] / d["f_442_err"]
        L.append(f" {kind}: f/sigma: std {z.std():.2f}, half width {half_width(z):.2f}; "
                 f"Shapiro p {stats.shapiro(d['f_442']).pvalue:.1g}")
    return L


def control_text(t: pd.DataFrame) -> list[str]:
    """Is the control mean zero, and does the reference depend on geometry?"""
    c = t[t["kind"] == "control"].copy()
    L = ["", "CONTROL MEAN (earlier minus later far cycle)"]
    v, b = boot_ci(c, lambda x: {"mean f_442": x["f_442"].mean(), "median f_442": x["f_442"].median(),
                                 "mean f_fit": x["f_fit"].mean()})
    L += [f"   {k:14s} {v[k]:+.2f} {ci(b, k)}" for k in v]
    L.append(f"   Wilcoxon p {stats.wilcoxon(c['f_442']).pvalue:.2f}, "
             f"t-test p {stats.ttest_1samp(c['f_442'], 0).pvalue:.2f}")
    L.append(" control f against the difference (earlier - later) of each quantity:")
    for q in {**GEOMETRY, **ATMOSPHERE, **SCENE, **EXTRA}:
        rho, p, _ = spearman((c[f"{q}_near"] - c[f"{q}_far"]).to_numpy(float), c["f_442"].to_numpy())
        L.append(f"   d {q:11s} rho {rho:+.2f} p {p:.3f}")
    return L


def cloud_adjusted(t: pd.DataFrame) -> dict:
    """``f`` less its linear trend with the cloud difference (common slope, both kinds)."""
    d = t[["f_scaled", "d_cloud_frac"]] - t.groupby("kind")[["f_scaled", "d_cloud_frac"]].transform("mean")
    b = (d["f_scaled"] * d["d_cloud_frac"]).sum() / (d["d_cloud_frac"]**2).sum()
    a = t["f_scaled"] - b * t["d_cloud_frac"]
    real, near = t["kind"] == "real", t["back_near"] < 10
    lo, hi = (t.loc[real & m, "f_442"].median() for m in (near, ~near))
    return {"slope (% per unit)": b, "median, real": a[real].median(),
            "median, control": a[~real].median(), "half width, real": half_width(a[real]),
            "half width, control": half_width(a[~real]), "unadjusted, back < 10": lo,
            "unadjusted, back 10-20": hi, "their difference": lo - hi}


def leads_text(t: pd.DataFrame) -> list[str]:
    """A closer look at the near angle, the solar angle and the cloud fraction."""
    L = ["", "LEADS (picked after seeing the tables, so their p-values are optimistic)"]
    r, c = t[t["kind"] == "real"], t[t["kind"] == "control"]
    ed = (0, 5, 10, 15, 20)
    b = frs.binned_boot(r["back_near"], r["f_442"], ed, n_min=5)
    L += ["  f_442 by back of the near cycle:", b.round(2).to_string(index=False)]
    rk = r[["f_442", "back_near", "theta_s_near", "lat_near", "pressure_near"]].rank()
    pc = -np.linalg.inv(rk.corr().to_numpy())
    pc = pc / np.sqrt(np.outer(np.diag(pc), np.diag(pc)) + 0.0)
    L.append("  partial rank correlation with f, given the others: " + ", ".join(
        f"{k} {pc[0, j]:+.2f}" for j, k in enumerate(rk) if j))
    for name, d in (("real", r), ("control", c), ("both, each less its median", None)):
        if d is None:
            y = pd.concat([x["off442_1e5"] - x["off442_1e5"].median() for x in (r, c)])
            z = pd.concat([x["d_cloud_frac"] for x in (r, c)])
            w = pd.concat([x["wmo"] for x in (r, c)])
        else:
            y, z, w = d["off442_1e5"], d["d_cloud_frac"], d["wmo"]
        k = pd.DataFrame({"y": y, "z": z, "wmo": w}).reset_index(drop=True)
        zz, yy = k["z"].to_numpy(), k["y"].to_numpy()
        bs = [spearman(zz[i], yy[i])[0] for i in float_draws(k, N_BOOT // 2)]
        rho, p, n = spearman(zz, yy)
        L.append(f"  offset(442) against cloud fraction near - far, {name} ({n}): rho {rho:+.2f} "
                 f"({np.percentile(bs, 2.5):+.2f} to {np.percentile(bs, 97.5):+.2f}), p {p:.4f}, "
                 f"p_float {2 * stats.norm.sf(abs(rho) / np.std(bs)):.4f}; "
                 f"slope {np.polyfit(zz, yy, 1)[0]:+.0f}e-5 per unit")
    v, b = boot_ci(t, cloud_adjusted)
    L.append("  f adjusted for the cloud difference (95 % over floats):")
    L += [f"    {k:24s} {v[k]:+.2f} {ci(b, k)}" for k in v]
    return L


def days_text(t: pd.DataFrame) -> list[str]:
    """f and its spread against the days apart."""
    L = ["", "DAYS APART (f_scaled; |dev| is from the median of the kind)"]
    for kind, d in t.groupby("kind"):
        dev = (d["f_scaled"] - d["f_scaled"].median()).abs()
        for nm, y in (("f", d["f_scaled"]), ("|dev|", dev)):
            rho, p, _ = spearman(d["days"].to_numpy(), y.to_numpy())
            L.append(f"   {kind:8s} {nm:6s} rho {rho:+.2f} p {p:.3f}")
        for lo, hi in ((0, 5), (5, 10), (10, 20), (20, 31)):
            s = d.loc[d["days"].between(lo, hi, inclusive="left"), "f_scaled"]
            L.append(f"     {lo:2d}-{hi:2d} d: n {len(s):2d} median {s.median():+.2f} "
                     f"half width {half_width(s):.2f} std {s.std():.2f}")
    return L


def floats_text(t: pd.DataFrame) -> list[str]:
    """Spread within and between floats, and the table of floats and regions."""
    r = t[t["kind"] == "real"]
    L = ["", f"FLOATS with at least {MIN_FLOAT} real pairs (standard deviations, %)"]
    big = r[r["f_442"].abs() <= 6]
    for name, d, c in (("f_442", r, "f_442"), ("f_fit", r, "f_fit"),
                       ("f_442 without |f| > 6", big, "f_442"),
                       ("f_442, far cycles once", r.sort_values("days").drop_duplicates(
                           ["wmo", "cycle_far"]), "f_442")):
        k = float_components(d, c)
        L.append(f"   {name}: {k['floats']} floats, {k['pairs']} pairs: within {k['within']:.2f} "
                 f"between {k['between']:.2f} (F {k['F']:.2f}, p {k['p']:.3f}); "
                 f"mean Rrs error {k['err']:.2f}")
    g = r.groupby("wmo")
    f = pd.DataFrame({"n": g.size(), "region": g["region"].first(), "median": g["f_442"].median(),
                      "mean": g["f_442"].mean(), "std": g["f_442"].std(),
                      "n_far": g["cycle_far"].nunique()})
    L.append(f[f["n"] >= MIN_FLOAT].sort_values("median").round(2).to_string())
    v, b = boot_ci(r, lambda x: {"med": x.loc[x["med"], "f_442"].median(),
                                 "else": x.loc[~x["med"], "f_442"].median(),
                                 "diff": x.loc[x["med"], "f_442"].median()
                                 - x.loc[~x["med"], "f_442"].median()})
    L.append(f" Mediterranean ({int(r['med'].sum())}) {v['med']:+.2f} {ci(b, 'med')}; elsewhere "
             f"({int((~r['med']).sum())}) {v['else']:+.2f} {ci(b, 'else')}; difference "
             f"{v['diff']:+.2f} {ci(b, 'diff')}; Mann-Whitney p "
             f"{stats.mannwhitneyu(r.loc[r['med'], 'f_442'], r.loc[~r['med'], 'f_442']).pvalue:.3f}")
    q = r.groupby("region")["f_442"].agg(["size", "median"])
    L.append(q.round(2).to_string())
    grp = [x["f_442"] for _, x in r.groupby("region") if len(x) >= 5]
    L.append(f" Kruskal-Wallis over {len(grp)} regions with 5+ pairs: p {stats.kruskal(*grp).pvalue:.3f}")
    return L


def shape_text(h: dict) -> list[str]:
    """The ensemble test of the shape of Lr (F22)."""
    L = ["", "SHAPE OF Lr: means over pairs (1e-5 sr^-1), 95 % range over floats",
         "  band   offset   f Lr   left (95 %)            z   fraction f Lr/offset (95 %)   "
         "median left  one vote per float"]
    for name in ("real", "ctl"):
        o = h[name]
        L.append(f" {name}")
        for w in BANDS:
            k = int(np.argmin(np.abs(h["wave"] - w)))
            left, bl = o["off"][k] - o["flr"][k], o["boff"][:, k] - o["bflr"][:, k]
            fr = np.percentile(o["bflr"][:, k] / o["boff"][:, k], [2.5, 97.5])
            lo, hi = 1e5 * np.percentile(bl, [2.5, 97.5])
            z = left / np.std(bl) if np.std(bl) > 1e-12 else np.nan
            L.append(f"  {w}  {1e5 * o['off'][k]:+7.1f} {1e5 * o['flr'][k]:+7.1f} "
                     f"{1e5 * left:+6.1f} ({lo:+.1f} to {hi:+.1f})  {z:+5.1f}   "
                     f"{o['flr'][k] / o['off'][k]:.2f} ({fr[0]:.2f} to {fr[1]:.2f})   "
                     f"{1e5 * o['med_left'][k]:+6.1f}  {1e5 * o['float_left'][k]:+6.1f}")
    o = h["real"]
    blue = h["free"] & (h["wave"] >= BLUE_RANGE[0]) & (h["wave"] <= BLUE_RANGE[1])
    lw = np.log(h["wave"][blue])
    n1, n2 = (np.polyfit(lw, np.log(o[k][blue]), 1)[0] for k in ("off", "flr"))
    ok = (o["boff"][:, blue] > 0).all(axis=1) & (o["bflr"][:, blue] > 0).all(axis=1)
    bd = (np.polyfit(lw, np.log(o["boff"][ok][:, blue]).T, 1)[0]
          - np.polyfit(lw, np.log(o["bflr"][ok][:, blue]).T, 1)[0])
    L.append(f" slope {BLUE_RANGE} nm: offset {n1:.2f}, f Lr {n2:.2f}; difference {n1 - n2:+.2f} "
             f"({np.percentile(bd, 2.5):+.2f} to {np.percentile(bd, 97.5):+.2f})")
    L.append(f" slope {SLOPE_RANGE} nm, gas-free: offset {o['slope_off']:.2f} "
             f"({np.nanpercentile(o['bslope_off'], 2.5):.2f} to "
             f"{np.nanpercentile(o['bslope_off'], 97.5):.2f}), f Lr {o['slope_lr']:.2f}; difference "
             f"{o['slope_off'] - o['slope_lr']:+.2f} ({np.nanpercentile(o['bslope'], 2.5):+.2f} to "
             f"{np.nanpercentile(o['bslope'], 97.5):+.2f}); draws with a negative band: "
             f"{np.isnan(o['bslope']).mean():.1%}")
    return L


# ── figures ───────────────────────────────────────────────────────────────────

def fig_distribution(t: pd.DataFrame, h: dict):
    """Histograms of f_442 and f_fit, and the mean offset spectrum against f Lr."""
    with plt.rc_context(frs.RC):
        fig, axes = plt.subplots(1, 3, figsize=(17, 5.2), constrained_layout=True)
        bins = np.arange(-8, 10.1, 1.0)
        for ax, c, e, name in ((axes[0], "f_442", "f_442_err", r"$f_{442}$"),
                               (axes[1], "f_fit", "f_fit_err_corr", r"$f_{fit}$")):
            for kind in ("real", "control"):
                x = t.loc[t["kind"] == kind, c]
                ax.hist(x, bins=bins, density=True, histtype="stepfilled" if kind == "real"
                        else "step", color=COLORS[kind], alpha=0.45 if kind == "real" else 1,
                        lw=2.2, label=f"{kind} ({len(x)})")
                ax.axvline(x.median(), color=COLORS[kind], lw=1.6, ls="--")
            g = np.linspace(-8, 10, 400)
            ax.plot(g, stats.norm.pdf(g, 0, t[e].median()), color="0.25", lw=1.5,
                    label=r"Rrs uncertainty alone")
            ax.set(xlabel=f"{name} (%)", ylabel="fraction of pairs per 1 %")
            ax.set_ylim(top=0.56)
            ax.legend(frameon=False, fontsize=11, loc="upper right")
        ax, w, m = axes[2], h["wave"], h["free"] & (h["wave"] >= 400) & (h["wave"] <= 700)
        for kind, k in (("real", "real"), ("control", "ctl")):
            o = h[k]
            y = np.where(m, 1e5 * o["off"], np.nan)
            lo, hi = 1e5 * np.percentile(o["boff"], [16, 84], axis=0)
            ax.fill_between(w, np.where(m, lo, np.nan), np.where(m, hi, np.nan),
                            color=COLORS[kind], alpha=0.25, lw=0)
            ax.plot(w, y, color=COLORS[kind], lw=2, label=f"mean offset, {kind}")
        ax.plot(w, np.where(m, 1e5 * h["real"]["flr"], np.nan), color="k", ls="--", lw=1.6,
                label=r"mean of $f \cdot L_r$, real")
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set(xlabel="wavelength (nm)", ylabel=r"Rrs offset ($10^{-5}$ sr$^{-1}$)", xlim=(400, 700))
        ax.legend(frameon=False, fontsize=11)
    return fig


def fig_quantities(t: pd.DataFrame, dep: pd.DataFrame, names: dict, regions: bool = False):
    """f against each quantity: near cycle (top row) and far cycle (bottom row)."""
    n = len(names) + int(regions)
    rho = dep.set_index("quantity")
    r, c = t[t["kind"] == "real"], t[t["kind"] == "control"]
    with plt.rc_context(frs.RC):
        fig, axes = plt.subplots(2, n, figsize=(3.7 * n, 8), constrained_layout=True, sharey=True,
                                 squeeze=False)
        for j, (q, lab) in enumerate(names.items()):
            for i, side in enumerate(("near", "far")):
                ax, k = axes[i, j], f"{q}_{side}"
                x = r[k].to_numpy(float)
                ax.axhline(0, color="0.5", lw=0.8, zorder=0)
                # control: drawn only for the far cycle, where both kinds are far
                if side == "far":
                    ax.plot(c[k], c["f_442"], ls="", marker="s", ms=4, mfc="none",
                            color=COLORS["control"], label="control")
                jit = np.random.default_rng(0).uniform(-.12, .12, len(x)) if q == "absaer" else 0
                ax.plot(x + jit, r["f_442"], ls="", marker="o", ms=5, color=COLORS["real"],
                        mec="white", mew=0.5, alpha=0.75, label="real")
                if q == "absaer":
                    b = frs.binned_boot(x, r["f_442"], [-.5, .5, 1.5], n_min=5)
                    ax.set_xticks([0, 1], ["no", "yes"])
                else:                              # five bins with equal counts
                    ed = np.unique(np.nanquantile(x, np.linspace(0, 1, 6)))
                    ed[-1] += 1e-6 * max(1, abs(ed[-1]))
                    b = frs.binned_boot(x, r["f_442"], ed, n_min=10)
                    b["mid"] = [np.nanmedian(x[(x >= a) & (x < z)]) for a, z in zip(b["lo"], b["hi"])]
                ax.errorbar(b["mid"], b["med"], yerr=[b["med"] - b["b16"], b["b84"] - b["med"]],
                            color="k", marker="D", ms=7, lw=1.6, capsize=3, label="binned median")
                ax.set_title(rf"$\rho$ = {rho.at[k, 'rho']:+.2f}, "
                             rf"$p_{{float}}$ = {rho.at[k, 'p_float']:.2g}", fontsize=12)
                ax.set_xlabel(f"{lab}, {side}", fontsize=12)
                if q != "absaer":
                    ax.xaxis.set_major_locator(plt.MaxNLocator(4))
        if regions:
            g = r.groupby("region")["f_442"]
            order = g.median().sort_values().index
            for ax in axes[:, -1]:
                ax.axis("off")
            ax = fig.add_subplot(axes[0, 0].get_gridspec()[:, -1])
            for k, name in enumerate(order):
                y = g.get_group(name)
                ax.plot(y, np.full(len(y), k), ls="", marker="o", ms=5, color=COLORS["real"],
                        mec="white", mew=0.5, alpha=0.75)
                ax.plot(y.median(), k, marker="D", ms=7, color="k")
            ax.axvline(0, color="0.5", lw=0.8, zorder=0)
            ax.set_yticks(range(len(order)), [f"{o} ({len(g.get_group(o))})" for o in order],
                          fontsize=10)
            ax.set_xlabel("f (%), by region")
        for ax in axes[:, 0]:
            ax.set_ylabel(r"$f_{442}$ (%)")
        axes[1, 0].legend(frameon=False, fontsize=10)
    return fig


def fig_days_floats(t: pd.DataFrame):
    """f against the days apart, and by float."""
    r = t[t["kind"] == "real"]
    with plt.rc_context(frs.RC):
        fig, (a, b) = plt.subplots(1, 2, figsize=(14, 5.6), constrained_layout=True, sharey=True)
        for kind, mk in (("real", "o"), ("control", "s")):
            d = t[t["kind"] == kind]
            a.plot(d["days"], d["f_scaled"], ls="", marker=mk, ms=6, color=COLORS[kind],
                   mec="white", mew=0.6, label=f"{kind} ({len(d)})")
        a.set(xlabel="days apart", ylabel=r"$f_{442}$ (%; control: on the real pairs' $L_r$)")
        a.legend(frameon=False)
        g = r.groupby("wmo")["f_442"]
        order = g.median()[g.size() >= MIN_FLOAT].sort_values().index
        for k, w in enumerate(order):
            y = g.get_group(w)
            b.plot(np.full(len(y), k), y, ls="", marker="o", ms=6, color=COLORS["real"],
                   mec="white", mew=0.6)
            b.plot(k, y.median(), marker="D", ms=8, color="k")
        b.set_xticks(range(len(order)), [f"{w}\n({len(g.get_group(w))})" for w in order],
                     rotation=60, fontsize=10)
        b.set_xlabel(f"float with {MIN_FLOAT} or more pairs (number); diamond: median")
        for ax in (a, b):
            ax.axhline(0, color="0.5", lw=0.8, zorder=0)
    return fig


# ── main ──────────────────────────────────────────────────────────────────────

def main(step: str = "all"):
    """Statistics, report and figures (``spectra``: rebuild the cache first)."""
    t = load()
    h = shape(t, spectra(t, rebuild=step == "spectra"))
    sides = [f"{q}_{s}" for q in {**GEOMETRY, **ATMOSPHERE, **SCENE} for s in ("near", "far")]
    dep = dependence(t, sides)
    # second table: differences near - far, and the Argo values
    diffs = []
    for q in {**GEOMETRY, **ATMOSPHERE, **SCENE}:
        t[f"d_{q}"] = t[f"{q}_near"] - t[f"{q}_far"]
        diffs.append(f"d_{q}")
    dep2 = dependence(t, diffs + ["bbp_argo_near", "chla_near", "dbb", "dchl", "days"])
    pd.concat([dep.assign(table="F8"), dep2.assign(table="extra")]).to_csv(DEP_CSV, index=False)
    fmt = {"float_format": lambda v: f"{v:.3g}", "index": False}
    L = noise_text(t) + control_text(t)
    L += ["", f"DEPENDENCES, F8 ({len(dep)} tests, real pairs)", dep.to_string(**fmt),
          "", f"DEPENDENCES, extra ({len(dep2)} tests)", dep2.to_string(**fmt)]
    L += leads_text(t) + days_text(t) + floats_text(t) + shape_text(h)
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    for name, fig in (("distribution", fig_distribution(t, h)),
                      ("vs_geometry", fig_quantities(t, dep, GEOMETRY)),
                      ("vs_atmosphere", fig_quantities(t, dep, ATMOSPHERE)),
                      ("vs_scene", fig_quantities(t, dep, SCENE, regions=True)),
                      ("days_floats", fig_days_floats(t))):
        fig.savefig(FIG_DIR / f"fig_f_{name}.png", dpi=150)
        plt.close(fig)
        print(f"✓ {FIG_DIR / f'fig_f_{name}.png'}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
