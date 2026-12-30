"""
Adjacency against thin cloud: the four tests and three checks
(``papers/bbp/prompts/clouds.md``, Prompts/Analysis, prompt 7).

Tested against the table "What adjacency and thin cloud predict" of the prompt
doc: adjacency from :mod:`cloud_predict`, thin cloud (white) from the ``l2gen``
runs of :mod:`cloud_white`. A third signal, ``cloudlike`` = white tilted by
(lambda / 442)^-0.35, was added after the clear-sky profile was seen (K30).

**Fixed before the first run:**

* the ``new`` pairs are new data; ``real`` and ``control`` are given apart;
* main measures: ``cf50`` (the one of P1), ``ex_865`` at the pixel, ``bright5``
  around it. The *best* measure is the one with the largest \\|rho\\| with the
  change of Rrs(442) among all of them; it is chosen on 442 nm, so only the
  other bands and the aerosol are independent of the choice;
* the strict clear level is the main one, the relaxed one (``_any``) next to it (K29);
* ranges are 95 % from resampling whole floats, p as in :mod:`cloud_tests`.
  Inside each test the p-values of the single correlations are corrected by Holm;
* test 1 follows a family when its measure keeps a partial rho whose range
  excludes zero while the other family is held fixed. If both do: both;
* test 2: the sign of the slope of ``angstrom`` (+ adjacency, - thin cloud) and
  of ``aot_865`` (about 0 / +) on ``cf50``, and the two per 100e-5 sr^-1 of
  Rrs(442);
* test 3: the slope at each band is a mean spectrum per unit of the measure. A
  shape is excluded when Hotelling's p < 0.05. (After the first run a p that
  includes the error of the mean shape over the 16 cycles was added, ``p_shape``.) The same fit with ``angstrom``
  and ``aot_865`` as two more "bands" is the joint test of tests 2 and 3;
* test 4: least-squares shares of a Rayleigh and a white spectrum;
* mid-swath and edge pixels: below and above the median view angle of the cycles;
* the clearest third of a measure is taken over the whole sample; a pair takes
  the cloudier of its two cycles.

Usage:
    python papers/bbp/Analysis/py/cloud_mechanism.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import cloud_flags as cf
import cloud_l1b_measures as cm
import cloud_pairs as cp
import cloud_predict as pr
import cloud_tests as ct
import cloud_white as cw
import f_blue as fb
import f_follow as ff
import f_pairs as fp
import fig_atmcorr as fa
import fig_offset as fo
import fig_red_scan as frs

# ── constants ─────────────────────────────────────────────────────────────────

REPORT = cf.OUT_DIR / "cloud_mechanism_report.txt"
CSV = cf.OUT_DIR / "cloud_mechanism.csv"
FIG_DIR = frs.DEFAULT_OUT_DIR
N_BOOT, N_PROC = 2000, 10
PIXEL = ("ex_865", "ex_1250", "ex_1620", "p1378", "sd865", "sd865_rel", "sd865_good")
AROUND = ("bright2", "bright5", "bright10", "adj5", "cf50")
RELAXED = ("ex_865_any", "bright5_any")
RINGS = [f"cf_{cf.name_ring(*r)}" for r in cf.RINGS]
MAIN = ("cf50", "ex_865", "bright5")
BANDS = fb.BANDS
SHOW = (400, 413, 442, 490, 555, 620, 672)
SHAPES = ("adjacency", "thin cloud", "cloudlike")
SCATTER_L2 = 1.11
#: Cuts on cloud that are tried: (measure, limit, keep above).
CUTS = (("dist", 5, True), ("dist", 10, True), ("dist", 15, True), ("dist", 25, True),
        ("cf50", .20, False), ("cf50", .10, False), ("cf50", .05, False), ("adj5", .02, False))


# ── data ──────────────────────────────────────────────────────────────────────

def matchups() -> pd.DataFrame:
    """All 2,730 matchups with the cloud measures, Dbb and the retrieved aerosol."""
    m = ct.load_matchups()
    a = pd.read_csv(fa.CACHE_AER)[["matchup_id", "aot_865", "angstrom"]]
    m = m.merge(a, on="matchup_id", how="left", validate="1:1")
    return ct.add_bins(m)[0]


def pairs() -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """The pairs, their Rrs differences (1e-5 sr^-1) and the wavelengths."""
    p = ct.load_pairs()
    with np.load(cp.SPECTRA) as z:
        return p, 1e5 * z["off"], z["wave"]


def predictions(wave: np.ndarray) -> dict:
    """Per mechanism and D_rho(442) = 0.001: change of Rrs (1e-5), angstrom, aot_865; 16 cycles."""
    a, w = np.load(pr.NPZ), np.load(cw.OUT)
    k = np.searchsorted(a["wave"], wave)
    if not np.array_equal(a["wave"][k], wave) or not np.array_equal(a["wave"], w["wave"]):
        raise RuntimeError("the bands of the predictions differ")
    f = 1e-3 / cw.D_TILT
    return {"adjacency": (1e5 * a["adjacency_net"][:, k], a["adjacency_ang"], a["adjacency_aot"]),
            "thin cloud": (1e5 * w["box_100"][:, k], w["box_ang_100"], w["box_aot_100"]),
            "cloudlike": (f * 1e5 * w["box_tilt"][:, k], f * w["box_ang_tilt"], f * w["box_aot_tilt"])}


# ── statistics ────────────────────────────────────────────────────────────────

def resid(y: np.ndarray, Z: np.ndarray) -> np.ndarray:
    """``y`` less its fit on the columns of ``Z`` and a constant."""
    A = np.column_stack([np.ones(len(y)), Z])
    return y - A @ np.linalg.lstsq(A, y, rcond=None)[0]


def partial(d: pd.DataFrame, x: str, y: str, z: list[str]) -> float:
    """Spearman's rho of x and y with every column of ``z`` held fixed (rank regression)."""
    r = d[[x, y, *z]].rank().to_numpy()
    return ct.corr(resid(r[:, 0], r[:, 2:]), resid(r[:, 1], r[:, 2:])) if z else ct.corr(r[:, 0], r[:, 1])


def ptest(job: tuple) -> dict:
    """One (partial) correlation with its float range and p. job = (kind, name, d, x, y, z)."""
    kind, name, d, x, y, z = job
    d = d[["wmo", x, y, *z]].astype(float).replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    v = partial(d, x, y, z)
    b = np.array([partial(d.iloc[i], x, y, z) for i in ff.float_draws(d, N_BOOT)])
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return {"kind": kind, "name": name, "x": x, "y": y, "held": "+".join(z), "n": len(d),
            "floats": d["wmo"].nunique(), "rho": v, "lo": lo, "hi": hi,
            "p": 2 * stats.norm.sf(abs(v / np.nanstd(b)))}


def slopes(x: np.ndarray, Y: np.ndarray, wmo: np.ndarray, n: int = N_BOOT) -> tuple[np.ndarray, np.ndarray]:
    """Least-squares slopes of the columns of ``Y`` on ``x``, and their float resamples."""
    def f(i):
        a = x[i] - x[i].mean()
        return a @ Y[i] / (a @ a)
    return f(np.arange(len(x))), np.array([f(i) for i in ff.float_draws(pd.DataFrame({"wmo": wmo}), n)])


def rng95(b: np.ndarray):
    """95 % range over the resamples."""
    return np.nanpercentile(b, [2.5, 97.5], axis=0)


def fit_shapes(y: np.ndarray, B: np.ndarray, shp: dict, names: tuple, G: int, sc: dict) -> dict:
    """Generalised least squares of the shapes ``names`` on ``y``; Hotelling's p of the miss.

    ``p_fit`` takes the shapes as exact. ``p_shape`` adds the error of the mean
    shape over the 16 cycles (covariances ``sc``) at the fitted amplitude, and fits again.
    """
    ci = np.linalg.inv(np.cov(B.T))
    X = np.column_stack([shp[n] for n in names])

    def amp(v):
        return np.linalg.solve(X.T @ ci @ X, X.T @ ci @ v)
    a, ab = amp(y), np.array([amp(v) for v in B])
    d, p = y - X @ a, len(y) - len(names)
    t2 = float(d @ ci @ d)
    aa = a
    for _ in range(5):
        c2 = np.linalg.inv(np.cov(B.T) + sum(q * q * sc[n] for q, n in zip(aa, names)))
        aa = np.linalg.solve(X.T @ c2 @ X, X.T @ c2 @ y)
    e = y - X @ aa
    t3 = float(e @ c2 @ e)
    return {"names": names, "amp_shape": aa,
            "p_shape": float(stats.f.sf(t3 * (G - p) / (p * (G - 1)), p, G - p)), "amp": a, "rng": rng95(ab), "left": d, "t2": t2,
            "p_fit": float(stats.f.sf(t2 * (G - p) / (p * (G - 1)), p, G - p)),
            "p_amp": 2 * stats.norm.sf(np.abs(a / ab.std(0)))}


def scale(v: pd.Series) -> np.ndarray:
    """Normal scores (rank to a standard normal), so that a few bright boxes do not rule."""
    return np.asarray(stats.norm.ppf((v.rank().to_numpy() - .5) / len(v)))


# ── the tests ─────────────────────────────────────────────────────────────────

def corr_jobs(m: pd.DataFrame, p: pd.DataFrame) -> list[tuple]:
    """Every correlation of tests 1 and 2."""
    J, g = [], {n: m[m["group"] == n] for n, _, _ in cf.GROUPS}
    sets = {"new": p[p["set"] == "new"], "real": p[p["set"] == "real"], "control": p[p["set"] == "control"]}
    new = sets["new"]
    for s, d in sets.items():
        J += [(f"1 single {s}", c, d, f"d_{c}", "off442", []) for c in PIXEL + AROUND + RELAXED]
        for a, b in (("ex_865", "bright5"), ("ex_865_any", "bright5_any"), ("ex_865", "cf50"),
                     ("sd865_good", "bright5"), ("p1378", "bright5")):
            J += [(f"1 both {s}", f"{a} | {b}", d, f"d_{a}", "off442", [f"d_{b}"]),
                  (f"1 both {s}", f"{b} | {a}", d, f"d_{b}", "off442", [f"d_{a}"])]
        J += [(f"2 pairs {s}", f"{y} on {c}", d, f"d_{c}", f"d_{y}", [])
              for y in ("angstrom", "aot_865") for c in (*MAIN, *RELAXED, "adj5")]
    J += [("1 both new", "p1378 | water vapour", new, "d_p1378", "off442", ["d_wv"]),
          ("1 both new", "cf50 | aerosol", new, "d_cf50", "off442", ["d_angstrom", "d_aot_865"]),
          ("1 both new", "ex_865 | aerosol", new, "d_ex_865", "off442", ["d_angstrom", "d_aot_865"])]
    for tag, q in (("Mediterranean", True), ("elsewhere", False)):
        d = new[new["med"] == q]
        J += [("1 region", f"{c}, {tag}", d, f"d_{c}", "off442", []) for c in (*MAIN, *RELAXED)]
        J += [("2 region", f"{y} on {c}, {tag}", d, f"d_{c}", f"d_{y}", [])
              for y in ("angstrom", "aot_865") for c in ("cf50", "ex_865_any")]
    # single matchups
    for k, d in g.items():
        J += [("1 rings", f"{k}: {c}", d, c, "dbb", []) for c in RINGS]
        for i in range(1, len(RINGS)):             # a ring with every ring inside it held fixed
            J.append(("1 rings, inner held", f"{k}: {RINGS[i]}", d, RINGS[i], "dbb", RINGS[:i]
                      if i < 2 else RINGS[1:i]))
        for y in ("angstrom", "aot_865"):
            J += [("2 matchups", f"{k}: {y} on {c}", d, c, y, []) for c in ("dist", *RINGS)]
            for tag, q in (("Mediterranean", True), ("elsewhere", False)):
                J.append(("2 matchups region", f"{k}: {y} on dist, {tag}", d[d["med"] == q], "dist", y, []))
            w = d[d.groupby("wmo")["wmo"].transform("size") >= ff.MIN_FLOAT].copy()
            for c in ("dist", y):                  # ranks inside each float
                w[f"r_{c}"] = ct.strat_ranks(w[c], w["wmo"])
            J.append(("2 matchups within floats", f"{k}: {y} on dist", w, "r_dist", f"r_{y}", []))
        for tag, q in (("Mediterranean", True), ("elsewhere", False)):
            J += [("1 rings region", f"{k}: {c}, {tag}", d[d["med"] == q], c, "dbb", [])
                  for c in ("cf_3_5", "cf_10_15", "cf_25_50")]
    return J


def holm(t: pd.DataFrame) -> pd.Series:
    """Holm-corrected p within each ``kind``."""
    out = pd.Series(index=t.index, dtype=float)
    for _, g in t.groupby("kind"):
        o = g["p"].sort_values()
        out[o.index] = np.minimum(1, np.maximum.accumulate(o.to_numpy() * np.arange(len(o), 0, -1)))
    return out


def spectrum(p: pd.DataFrame, off: np.ndarray, wave: np.ndarray, sel, x: np.ndarray, S: dict) -> dict:
    """Slope of the Rrs, angstrom and aot_865 differences on ``x`` for the pairs ``sel``, and the fits."""
    sel = np.asarray(sel) & np.isfinite(x)
    xx, w = x[sel], p["wmo"].to_numpy()[sel]
    Y = np.column_stack([off[sel], p.loc[sel, ["d_angstrom", "d_aot_865"]].to_numpy(float)])
    v, B = slopes(xx, Y, w)
    G = len(np.unique(w))
    kb = [int(np.argmin(np.abs(wave - b))) for b in BANDS]
    kj = kb + [len(wave), len(wave) + 1]
    full = {n: np.r_[q[0].mean(0), q[1].mean(), q[2].mean()] for n, q in S.items()}
    out = {"v": v, "B": B, "n": int(sel.sum()), "G": G, "fit": {}, "joint": {}}
    for key, k in (("fit", kb), ("joint", kj)):
        shp = {n: q[k] for n, q in full.items()}
        sc = {n: np.cov(np.column_stack(q)[:, k].T) / len(q[1]) for n, q in S.items()}
        for names in ((n,) for n in SHAPES):
            out[key][names] = fit_shapes(v[k], B[:, k], shp, names, G, sc)
        out[key][("adjacency", "thin cloud")] = fit_shapes(v[k], B[:, k], shp, ("adjacency", "thin cloud"), G, sc)
    k4 = kb[BANDS.index(442)]
    for n, j in (("angstrom", len(wave)), ("aot_865", len(wave) + 1)):
        out[f"{n}_per100"] = (100 * v[j] / v[k4], *rng95(100 * B[:, j] / B[:, k4]))
    return out


def profile_shares(z: dict, use: np.ndarray, side: int, wmo: np.ndarray) -> list[dict]:
    """Per distance bin: medians of the flat profile, exponent, Rayleigh and white parts."""
    S = pr.Sensor()
    lam = np.array([cm.WAVE[b] for b in cm.PROFILE])
    X = np.column_stack([S.at("tau", lam) / S.at("tau", 442.3)[0], np.ones(4)])
    P = 1e3 * z["profile"][use, 1, side]           # cycles x bands x bins
    w, out = wmo[use], []
    for g in range(P.shape[2]):
        y = P[:, :, g]
        ok = np.isfinite(y).all(1)
        y, ww = y[ok], w[ok]
        v = np.median(y, 0)
        B = np.array([np.median(y[i], 0) for i in ff.float_draws(pd.DataFrame({"wmo": ww}), N_BOOT)])
        ci = np.linalg.inv(np.cov(B.T))

        def amp(q, ci=ci):
            return np.linalg.solve(X.T @ ci @ X, X.T @ ci @ q)
        with np.errstate(invalid="ignore", divide="ignore"):
            e, eb = (np.log(q[..., 3] / q[..., 0]) / np.log(lam[3] / lam[0]) for q in (v, B))
        a, ab = amp(v), np.array([amp(q) for q in B])
        out.append({"n": int(ok.sum()), "v": v, "rng": rng95(B), "exp": e, "exp_rng": rng95(eb),
                    "share": a, "share_rng": rng95(ab)})
    return out


# ── report ────────────────────────────────────────────────────────────────────

def r1(v, lo, hi, f="+.1f") -> str:
    """Value and range."""
    return f"{v:{f}} ({lo:{f}} to {hi:{f}})"


def corr_text(t: pd.DataFrame, kinds) -> list[str]:
    """The correlations of ``kinds`` as text."""
    L = []
    for k in kinds:
        q = t[t["kind"] == k]
        L += ["", f" [{k}]  Holm over {len(q)}"]
        L += [f"  {r.name_:42s} n={r.n:4d} ({r.floats:3d})  rho {r.rho:+.2f} ({r.lo:+.2f} to {r.hi:+.2f})"
              f"  p {r.p:.2g}  Holm {r.holm:.2g}" for r in q.rename(columns={"name": "name_"}).itertuples()]
    return L


def spec_text(title: str, s: dict, wave: np.ndarray, S: dict) -> list[str]:
    """One spectrum of slopes and its fits."""
    kb = [int(np.argmin(np.abs(wave - b))) for b in SHOW]
    lo, hi = rng95(s["B"])
    k4, n = kb[SHOW.index(442)], len(wave)
    L = ["", f" {title}: n={s['n']} ({s['G']} floats)",
         "  slope of Rrs (1e-5 sr^-1) at " + str(SHOW) + ": " + "  ".join(r1(s["v"][k], lo[k], hi[k], "+.0f") for k in kb),
         f"  over that at 442 nm: " + " ".join(f"{s['v'][k] / s['v'][k4]:+.2f}" for k in kb)
         + "   (adjacency " + " ".join(f"{S['adjacency'][0].mean(0)[k] / S['adjacency'][0].mean(0)[k4]:.2f}" for k in kb)
         + "; thin cloud " + " ".join(f"{S['thin cloud'][0].mean(0)[k] / S['thin cloud'][0].mean(0)[k4]:.2f}" for k in kb) + ")",
         f"  angstrom {r1(s['v'][n], lo[n], hi[n], '+.3f')}; aot_865 {r1(s['v'][n + 1], lo[n + 1], hi[n + 1], '+.4f')}; "
         f"per 100e-5 sr^-1 at 442: angstrom {r1(*s['angstrom_per100'], '+.2f')}, aot_865 {r1(*s['aot_865_per100'], '+.4f')}"]
    for key, lab in (("fit", "Rrs, 7 bands"), ("joint", "Rrs + angstrom + aot_865")):
        for names, f in s[key].items():
            L.append(f"    {lab:26s} {' + '.join(names):24s} T2 {f['t2']:6.1f} p(fit) {f['p_fit']:.2g}, with the error of the shape {f['p_shape']:.2g} (amp "
                     + ", ".join(f"{q:+.2f}" for q in f["amp_shape"]) + f") | D_rho(442) 1e-3: "
                     + "; ".join(f"{r1(a, x, y, '+.2f')} p {q:.2g}" for a, x, y, q in
                                 zip(f["amp"], f["rng"][0], f["rng"][1], f["p_amp"]))
                     + " | left " + " ".join(f"{v:+.1f}" for v in f["left"][:7])
                     + ("" if key == "fit" else f"; {f['left'][7]:+.3f} {f['left'][8]:+.4f}"))
    return L


def med_range(v: np.ndarray, wmo: np.ndarray, func=np.median) -> tuple:
    """``func`` of ``v`` with its float range."""
    b = [func(v[i]) for i in ff.float_draws(pd.DataFrame({"wmo": wmo}), N_BOOT)]
    return (float(func(v)), *np.percentile(b, [2.5, 97.5]))


def checks(m: pd.DataFrame, p: pd.DataFrame, best: str) -> list[str]:
    """The three checks."""
    f = pd.read_csv(fp.OUT_DIR / "f_table.csv").rename(columns={"matchup_id_near": "matchup_id_1",
                                                                 "matchup_id_far": "matchup_id_2"})
    q = p.merge(f[["matchup_id_1", "matchup_id_2", "f_442"]], on=["matchup_id_1", "matchup_id_2"], how="left")
    real = q[q["set"] == "real"].reset_index(drop=True)
    L = ["", "CHECK 1. THE NEAR-BACKSCATTER OFFSET FOR THE CLEAREST THIRD (a pair: its cloudier cycle)",
         f"  every real pair: median f {r1(*med_range(real['f_442'].to_numpy(), real['wmo'].to_numpy()), '+.2f')} %, n={len(real)}"]
    for c, far in (("dist", True), ("cf50", False), ("adj5", False), ("ex_865_any", False), ("bright5_any", False),
                   ("sd865", False), ("p1378", False)):
        if c == "dist":
            v = real[["d_cloud_km_1", "d_cloud_km_2"]].fillna(ct.NO_CLOUD).min(axis=1)
        else:
            v = real[[f"{c}_1", f"{c}_2"]].max(axis=1)
        d = real[(v.rank(ascending=not far, method="first") <= v.notna().sum() / 3)]
        L.append(f"    clearest third by {c:12s} n={len(d)} median f "
                 + r1(*med_range(d["f_442"].to_numpy(), d["wmo"].to_numpy()), "+.2f") + " %")
    near, far_ = (m["back"] < 20).to_numpy(), (m["back"] > 40).to_numpy()

    def nmf(d):
        d = d.reset_index(drop=True)
        n, g, v = (d["back"] < 20).to_numpy(), (d["back"] > 40).to_numpy(), d["dbb"].to_numpy()
        return ct.float_range(d, lambda i: np.median(v[i][n[i]]) - np.median(v[i][g[i]]), 1000)
    L.append(f"  single matchups, median Dbb at back < 20 minus > 40 (1e-4 m^-1): all "
             f"{r1(*nmf(m), '+.2f')}, n={near.sum()}/{far_.sum()}")
    for c, up in (("dist", True), ("cf50", False), ("adj5", False)):
        r = m[c].rank(pct=True, method="average", ascending=not up)
        d = m[r <= 1 / 3] if (r <= 1 / 3).sum() > 100 else m[r <= r.min()]
        L.append(f"    clearest third by {c:6s} n={int((d['back'] < 20).sum())}/{int((d['back'] > 40).sum())}: {r1(*nmf(d), '+.2f')}")

    L += ["", "CHECK 2. FLOAT 3902641: 33-32 (f = +3.9 %) AGAINST 44-43 (+0.9 %)"]
    t = pd.read_csv(cm.CSV).merge(m, on="matchup_id", suffixes=("", "_m"))
    t = t[t["wmo"] == 3902641].set_index("cycle")
    cols = ("back", "dist", "cf50", "adj5", "bright5_any", "ex_865", "ex_1250", "p1378", "sd865", "n_clear",
            "aot_865", "angstrom")
    L.append("    cycle " + " ".join(f"{c:>11s}" for c in cols))
    for c in (33, 32, 44, 43):
        if c in t.index:
            L.append(f"    {c:5d} " + " ".join(f"{t.at[c, k]:11.5g}" for k in cols))

    L += ["", f"CHECK 3. THE SPREAD OF f (half 16-84 %) BEFORE AND AFTER A REGRESSION ON CLOUD; expected from Rrs {SCATTER_L2} %"]
    for s in ("real", "control"):
        for c in dict.fromkeys(("cf50", "adj5", "ex_865_any", best)):
            d = q[(q["set"] == s) & q[f"d_{c}"].notna()].reset_index(drop=True)
            x, y = scale(d[f"d_{c}"]), d["f_442"].to_numpy()

            def two(i, x=x, y=y):
                b = np.polyfit(x[i], y[i], 1)
                a, r = ff.half_width(y[i]), ff.half_width(y[i] - np.polyval(b, x[i]))
                return a, r, r - a, 1 - np.var(y[i] - np.polyval(b, x[i])) / np.var(y[i])
            v, lo, hi = ct.float_range(d, two, 1000)
            L.append(f"    {s:8s} on d_{c:11s} n={len(d):3d}: {r1(v[0], lo[0], hi[0], '.2f')} -> {r1(v[1], lo[1], hi[1], '.2f')}; "
                     f"change {r1(v[2], lo[2], hi[2], '+.2f')}; share of the variance {100 * v[3]:.0f} %")
    return L


def cuts(m: pd.DataFrame) -> list[str]:
    """What cuts on cloud would keep, and the medians of R and Dbb."""
    L = ["", "A CUT ON CLOUD FOR THE MATCHUP SAMPLE (not applied): matchups kept, median R, median Dbb (1e-4)"]

    def row(lab, d):
        out = [f"  {lab:18s} {len(d):4d}"]
        for g in [None] + [n for n, _, _ in cf.GROUPS]:
            q = d if g is None else d[d["group"] == g]
            tot = len(m) if g is None else int((m["group"] == g).sum())
            out.append(f"{g or 'all'}: {len(q)} ({100 * len(q) / tot:.0f} %) R {q['ratio'].median():.2f} Dbb {q['dbb'].median():+.2f}")
        return " | ".join(out)
    L.append(row("no cut", m))
    for c, lim, up in CUTS:
        L.append(row(f"{c} {'>' if up else '<'} {lim}", m[m[c] > lim] if up else m[m[c] < lim]))
    # the same inside fixed Argo bbp and region, for the main cut
    L.append("  dist > 15 km against the rest, inside classes of region and fifth of Argo bbp: Dbb kept minus cut, "
             "mean over the classes")
    for g, _, _ in cf.GROUPS:
        d = m[m["group"] == g].reset_index(drop=True)
        v, s, k = d["dbb"].to_numpy(), d["med_fifth"].to_numpy(), (d["dist"] > 15).to_numpy()

        def f(i, v=v, s=s, k=k):
            o = [np.median(v[i][(s[i] == c) & k[i]]) - np.median(v[i][(s[i] == c) & ~k[i]]) for c in np.unique(s)
                 if ((s[i] == c) & k[i]).sum() > 4 and ((s[i] == c) & ~k[i]).sum() > 4]
            return np.mean(o)
        a, lo, hi = ct.float_range(d, f, 1000)
        L.append(f"    {g:10s} {r1(float(a), float(lo), float(hi), '+.2f')}")
    return L


def convert(p: pd.DataFrame, S: dict, wave: np.ndarray, SP: dict) -> list[str]:
    """The excess of the L1B at the pixel against the change of Rrs: size per 0.001."""
    k4 = int(np.argmin(np.abs(wave - 442)))
    L = ["", "FROM REFLECTANCE TO Rrs (new pairs): change of Rrs(442), angstrom, aot_865 per 0.001 of the excess "
         "at the pixel (relaxed level in brackets)",
         "  predicted per 0.001: " + "; ".join(
             f"{n} {q[0].mean(0)[k4]:+.0f}, {q[1].mean():+.3f}, {q[2].mean():+.4f}" for n, q in S.items())]
    d = p[p["set"] == "new"]
    for c in ("ex_442", "ex_865"):
        for t in ("", "_any"):
            q = d[d[f"d_{c}{t}"].notna()]
            x = 1e3 * q[f"d_{c}{t}"].to_numpy()
            Y = q[["off442", "d_angstrom", "d_aot_865"]].to_numpy(float)
            lim = np.percentile(np.abs(x), 95)
            for lab, u in (("all", np.ones(len(x), bool)), ("without the 5 % largest", np.abs(x) <= lim)):
                v, B = slopes(x[u], Y[u], q["wmo"].to_numpy()[u])
                lo, hi = rng95(B)
                L.append(f"  per {c}{t:4s} {lab:24s} n={u.sum():3d}: " + "; ".join(
                    r1(v[i], lo[i], hi[i], f) for i, f in enumerate(("+.0f", "+.3f", "+.4f"))))
    L.append("  excess per unit of cf50 (1e-3), and what it predicts for the slope of P1:")
    for t in ("", "_any"):
        q = d[d[f"d_ex_442{t}"].notna()]
        x = q["d_cf50"].to_numpy()
        v, B = slopes(x, np.column_stack([1e3 * q[f"d_ex_{b}{t}"] for b in ("442", "555", "670", "865")]
                                         + [q["off442"]]), q["wmo"].to_numpy())
        lo, hi = rng95(B)
        L.append(f"  {t or 'strict':6s} n={len(q)}: " + ", ".join(
            f"{b} {r1(v[i], lo[i], hi[i])}" for i, b in enumerate(("442", "555", "670", "865")))
            + "; predicted slope from the 442 nm excess: " + ", ".join(
                f"{n} {r1(*(S[n][0].mean(0)[k4] * a for a in (v[0], lo[0], hi[0])), '+.0f')}" for n in S)
            + f"; found on the same pairs {r1(v[4], lo[4], hi[4], '+.0f')}")
    s = SP["new, cf50"]
    L.append(f"  slope of P1 on all pairs: {r1(s['v'][k4], *rng95(s['B'])[:, k4], '+.0f')}")
    return L


# ── figures ───────────────────────────────────────────────────────────────────

COL = {"adjacency": "#257de0", "thin cloud": "#f47230", "cloudlike": "#7a5195"}
INK, GREY = "#222222", "#8a8a8a"
LAB = {"ex_865": "excess, 865 nm", "ex_1250": "excess, 1250 nm", "ex_1620": "excess, 1620 nm", "p1378": "1378 nm",
       "sd865": "scatter, 5 × 5", "sd865_rel": "scatter / clear level", "sd865_good": "scatter, unmasked",
       "bright2": "brightness, 2 km", "bright5": "brightness, 5 km", "bright10": "brightness, 10 km",
       "adj5": "flag sum, 5 km", "cf50": "fraction, 50 km"}


def forest(ax, q: pd.DataFrame, labels, color):
    """Rho with its range, one row each."""
    y = np.arange(len(q))[::-1]
    ax.errorbar(q["rho"], y, xerr=[q["rho"] - q["lo"], q["hi"] - q["rho"]], fmt="o", ms=8, mec="white", lw=2,
                color=color)
    ax.set_yticks(y, labels)
    ax.axvline(0, color=GREY, lw=.8)


def fig_measure(t: pd.DataFrame):
    """Test 1: single measures, both families together, the rings."""
    fig, ax = plt.subplots(1, 3, figsize=(16.5, 5.6), constrained_layout=True)
    q = t[(t["kind"] == "1 single new") & ~t["name"].str.endswith("_any")]
    forest(ax[0], q, [LAB[n] for n in q["name"]], "#257de0")
    ax[0].axhline(len(AROUND) - .5, color=GREY, lw=.8, ls=":")
    ax[0].set(xlabel="ρ with the change of Rrs(442)")
    ax[0].set_title("new pairs, one measure at a time", loc="left", fontsize=13)
    q = t[(t["kind"] == "1 both new") & t["name"].isin(
        [f"{a} | {b}" for a, b in (("ex_865", "bright5"), ("bright5", "ex_865"), ("ex_865_any", "bright5_any"),
                                   ("bright5_any", "ex_865_any"), ("ex_865", "cf50"), ("cf50", "ex_865"))])]
    nm = {"ex_865": "pixel", "bright5": "around", "cf50": "fraction 50 km"}
    lab = [" | ".join(nm[u.replace("_any", "")] for u in n.split(" | ")) + ("\n(relaxed level)" if "_any" in n else "")
           for n in q["name"]]
    forest(ax[1], q, lab, "#f47230")
    ax[1].set(xlabel="partial ρ with the change of Rrs(442)")
    ax[1].set_title("one | the other held fixed", loc="left", fontsize=13)
    x = np.arange(len(RINGS))
    for i, ((g, _, _), c) in enumerate(zip(cf.GROUPS, ct.BLUES)):
        q = t[(t["kind"] == "1 rings") & t["name"].str.startswith(g + ":")]
        ax[2].errorbar(x + .12 * (i - 1), q["rho"], [q["rho"] - q["lo"], q["hi"] - q["rho"]], fmt="o-", color=c, ms=7,
                       mec="white", lw=2, label=g.replace("back", "back (°)"))
    ax[2].axhline(0, color=GREY, lw=.8)
    ax[2].set_xticks(x, [r[3:].replace("_", "–") for r in RINGS])
    ax[2].set(xlabel="ring (km)", ylabel="ρ of Δbb and the cloud fraction")
    ax[2].set_title("all matchups", loc="left", fontsize=13)
    ax[2].legend(frameon=False, fontsize=11)
    return fig


def fig_aerosol(m: pd.DataFrame, p: pd.DataFrame, SP: dict, S: dict):
    """Test 2: the aerosol against the distance, and against the change of Rrs."""
    fig, ax = plt.subplots(1, 3, figsize=(16.5, 5.2), constrained_layout=True)
    edges = np.array([2.3, 5, 8, 14, 25, 45, 200, ct.NO_CLOUD * 10])
    x = np.arange(len(edges) - 1)
    for a, c, lab in ((ax[0], "angstrom", "Ångström exponent"), (ax[1], "aot_865", "aerosol optical depth, 865 nm")):
        for i, ((g, _, _), col) in enumerate(zip(cf.GROUPS, ct.BLUES)):
            d = m[(m["group"] == g) & m[c].notna()].copy()
            d["bin"] = np.searchsorted(edges, d["dist"], side="right") - 1
            q = ct.medians(d, "bin", range(len(x)), cols=(c,), n_min=10)
            a.errorbar(x + .12 * (i - 1), q[c], [q[c] - q[c + "_lo"], q[c + "_hi"] - q[c]], fmt="o-", color=col, ms=7,
                       mec="white", lw=2, label=g.replace("back", "back (°)"))
        a.set_xticks(x, ["< 5", "5–8", "8–14", "14–25", "25–45", "> 45", "none"])
        a.set(xlabel="distance to the nearest cloud (km)", ylabel=lab)
        a.set_title("all matchups", loc="left", fontsize=13)
    ax[0].set_ylim(top=1.95)
    ax[0].legend(frameon=False, fontsize=11, loc="upper left")
    k4 = int(np.argmin(np.abs(SP["wave"] - 442)))
    n = len(SP["wave"])
    for c, mk in (("new, cf50", "o"), ("new, ex_865 (ranks)", "s"), ("new, ex_865_any (ranks)", "D")):
        s = SP[c]
        sd = SP["sd_cf50"] if c.endswith("cf50") else 1
        v, (lo, hi) = s["v"] * sd, rng95(s["B"] * sd)
        ax[2].errorbar(v[k4], v[n], xerr=[[v[k4] - lo[k4]], [hi[k4] - v[k4]]], yerr=[[v[n] - lo[n]], [hi[n] - v[n]]],
                       fmt=mk, color=INK, ms=9, mec="white", lw=1.6,
                       label={"o": "fraction, 50 km", "s": "excess at the pixel", "D": "excess, relaxed level"}[mk])
    g = np.linspace(0, 65, 20)
    for q in SHAPES:
        ax[2].plot(g, g * S[q][1].mean() / S[q][0].mean(0)[k4], color=COL[q], lw=2.4, label=q)
    ax[2].axhline(0, color=GREY, lw=.8)
    ax[2].axvline(0, color=GREY, lw=.8)
    ax[2].set(xlabel=r"change of Rrs(442) per sd of cloud ($10^{-5}$ sr$^{-1}$)", ylabel="change of the Ångström exponent",
              ylim=(-.25, .15), xlim=(-15, 125))
    ax[2].set_title("new pairs, and the predictions (lines)", loc="left", fontsize=13)
    ax[2].legend(frameon=False, fontsize=10, loc="lower right")
    return fig


def fig_spectrum(SP: dict, S: dict, free: np.ndarray):
    """Test 3: the slope spectra with the fitted shapes."""
    fig, ax = plt.subplots(1, 3, figsize=(16.5, 5.2), constrained_layout=True)
    w = SP["wave"]
    for a, (c, title) in zip(ax, (("new, cf50", "new pairs, fraction within 50 km (per sd)"),
                                  ("new, ex_865 (ranks)", "new pairs, 865 nm excess (per sd)"),
                                  ("old, cf50", "f pairs (not new data), fraction (per sd)"))):
        s, sd = SP[c], (SP["sd_cf50"] if "cf50" in c else 1)
        lo, hi = rng95(s["B"] * sd)
        v = s["v"] * sd
        a.fill_between(w[free], lo[:-2][free], hi[:-2][free], color=INK, alpha=.15, lw=0)
        a.plot(w[free], v[:-2][free], "o", ms=5, color=INK, mec="white", mew=.5, label="found")
        for n in SHAPES[:2]:
            f = s["fit"][(n,)]
            a.plot(w, sd * f["amp"][0] * S[n][0].mean(0), color=COL[n], lw=2.4, label=f"{n}, p = {f['p_shape']:.2g}")
        a.axhline(0, color=GREY, lw=.8)
        a.set(xlabel="wavelength (nm)", ylabel=r"change of Rrs ($10^{-5}$ sr$^{-1}$)", xlim=(395, 680))
        a.set_title(title, loc="left", fontsize=13)
        a.legend(frameon=False, fontsize=11)
    return fig


def fig_profile(PF: dict):
    """Test 4: the profile, its spectrum, and the parts by side and view angle."""
    fig, ax = plt.subplots(1, 3, figsize=(16.5, 5.2), constrained_layout=True)
    x = np.arange(len(cm.BINS) - 1)
    lab = [f"{a}–{b}" for a, b in zip(cm.BINS, cm.BINS[1:])]
    r = PF["all"]
    for i, b in enumerate(cm.PROFILE):
        v = np.array([q["v"][i] for q in r])
        lo, hi = (np.array([q["rng"][j][i] for q in r]) for j in (0, 1))
        ax[0].errorbar(x + .07 * (i - 1.5), v, [v - lo, hi - v], fmt="o-", color=cm.COL[b], ms=7, mec="white", lw=2, label=f"{b} nm")
    ax[0].set_title("all cycles with a clear level", loc="left", fontsize=13)
    lam = np.array([cm.WAVE[b] for b in cm.PROFILE])
    for g, c in zip((0, 1, 2), ct.BLUES[::-1]):
        q = r[g]
        ax[1].errorbar(lam + 3 * (g - 1), q["v"] / q["v"][0], [(q["v"] - q["rng"][0]) / q["v"][0], (q["rng"][1] - q["v"]) / q["v"][0]],
                       fmt="o-", color=c, ms=7, mec="white", lw=2, label=f"{lab[g]} km")
    s, ww = pr.Sensor(), np.arange(440, 871, 5)
    ax[1].plot(ww, s.at("tau", ww) / s.at("tau", 442)[0], color=COL["adjacency"], lw=2, ls="--", label="Rayleigh")
    ax[1].axhline(1, color=COL["thin cloud"], lw=2, ls="--", label="white")
    ax[1].set(xlabel="wavelength (nm)", ylabel="excess over that at 442 nm", ylim=(0, 1.3))
    ax[1].set_title("its spectrum", loc="left", fontsize=13)
    ax[1].legend(frameon=False, fontsize=11, ncol=2)
    for i, (k, c) in enumerate((("mid-swath", "#00a07f"), ("edge", "#7a5195"), ("sun side", "#f47230"), ("other side", "#257de0"))):
        v = np.array([q["v"][3] for q in PF[k]])
        lo, hi = (np.array([q["rng"][j][3] for q in PF[k]]) for j in (0, 1))
        ax[2].errorbar(x + .07 * (i - 1.5), v, [v - lo, hi - v], fmt="o-", color=c, ms=7, mec="white", lw=2, label=k)
    ax[2].set_title("865 nm, by position", loc="left", fontsize=13)
    for a in (ax[0], ax[2]):
        a.set_xticks(x, lab)
        a.axhline(0, color=GREY, lw=.8)
        a.set(xlabel="distance to cloud (km)", ylabel=r"excess of $\rho_t$ of clear pixels ($10^{-3}$)")
        a.legend(frameon=False, fontsize=11)
    return fig


# ── main ──────────────────────────────────────────────────────────────────────

def _spec(job):
    return spectrum(*job)


def main():
    """Every test, the report and the figures."""
    m = matchups()
    p, off, wave = pairs()
    S = predictions(wave)
    air = p[["theta_s_1", "theta_v_1"]].to_numpy()
    free = fo.gas_free(pd.DataFrame({"airmass": (1 / np.cos(np.radians(air))).sum(1)}), wave) & (wave >= 400) & (wave <= 672.5)
    J = corr_jobs(m, p)
    is_new, old = (p["set"] == "new").to_numpy(), (p["set"] != "new").to_numpy()

    # spectra; the old pairs less the mean of their set
    cen = p.copy()
    ofc = off.copy()
    for s in ("real", "control"):
        k = (p["set"] == s).to_numpy()
        ofc[k] -= ofc[k].mean(0)
        for c in ("d_angstrom", "d_aot_865"):
            cen.loc[k, c] -= p.loc[k, c].mean()

    def ranks(c, sel):
        x = np.full(len(p), np.nan)
        ok = sel & p[f"d_{c}"].notna().to_numpy()
        x[ok] = scale(p.loc[ok, f"d_{c}"])
        return x
    x50 = p["d_cf50"].to_numpy(float)
    with ProcessPoolExecutor(N_PROC) as ex:
        t = pd.DataFrame(ex.map(ptest, J, chunksize=4))
        t["holm"] = holm(t)
        t.to_csv(CSV, index=False)
        one = t[(t["kind"] == "1 single new") & ~t["name"].str.endswith("_any")]
        best = one.loc[one["rho"].abs().idxmax(), "name"]
        W = {"new, cf50": (p, off, wave, is_new, x50, S),
             "new, ex_865 (ranks)": (p, off, wave, is_new, ranks("ex_865", is_new), S),
             "new, ex_865_any (ranks)": (p, off, wave, is_new, ranks("ex_865_any", is_new), S),
             "new, bright5 (ranks)": (p, off, wave, is_new, ranks("bright5", is_new), S),
             f"new, best = {best} (ranks)": (p, off, wave, is_new, ranks(best, is_new), S),
             "new, cf50, Mediterranean": (p, off, wave, is_new & p["med"].to_numpy(), x50, S),
             "new, cf50, elsewhere": (p, off, wave, is_new & ~p["med"].to_numpy(), x50, S),
             "old, cf50": (cen, ofc, wave, old, x50, S),
             "old, ex_865_any (ranks)": (cen, ofc, wave, old, ranks("ex_865_any", old), S)}
        SP = dict(zip(W, ex.map(_spec, W.values())))
    SP["wave"], SP["sd_cf50"] = wave, float(np.std(x50[is_new]))

    # the profile
    lt, _, z = cm.tables()
    if not np.array_equal(z["matchup_id"], lt["matchup_id"].to_numpy(str)):
        raise RuntimeError("the profiles do not follow the measures")
    w = lt["wmo"].to_numpy()
    every, mid = np.ones(len(lt), bool), (lt["theta_v"] <= lt["theta_v"].median()).to_numpy()
    med = np.array([ff.basin(a, o) in ct.MED for a, o in zip(lt["lat"], lt["lon"])])
    PF = {"all": profile_shares(z, every, 0, w), "mid-swath": profile_shares(z, mid, 0, w),
          "edge": profile_shares(z, ~mid, 0, w), "sun side": profile_shares(z, every, 1, w),
          "other side": profile_shares(z, every, 2, w), "Mediterranean": profile_shares(z, med, 0, w),
          "elsewhere": profile_shares(z, ~med, 0, w)}

    L = [f"Ranges are 95 % over {N_BOOT} resamples of whole floats. Pairs: earlier minus later cycle, or near minus far.",
         "", "TEST 1. WHICH MEASURE THE CHANGE OF Rrs(442) FOLLOWS", f"  best single measure on the new pairs: {best}"]
    L += corr_text(t, ("1 single new", "1 both new", "1 region", "1 single real", "1 both real", "1 single control",
                       "1 both control", "1 rings", "1 rings, inner held", "1 rings region"))
    L += ["", "TEST 2. THE RETRIEVED AEROSOL"]
    L += corr_text(t, ("2 pairs new", "2 region", "2 pairs real", "2 pairs control", "2 matchups",
                       "2 matchups within floats", "2 matchups region"))
    L += ["", " medians over single matchups, nearest third of the distance, farthest third, near minus far"]
    for g, _, _ in cf.GROUPS:
        d = m[(m["group"] == g)]
        for c, f in (("angstrom", "+.3f"), ("aot_865", "+.4f")):
            a, lo, hi = ct.thirds(d[d[c].notna()], c)
            L.append(f"  {g:10s} {c:8s} " + "  ".join(r1(a[i], lo[i], hi[i], f) for i in range(3)))
    L += ["", "TEST 3. THE SPECTRUM OF THE CHANGE (amplitude: the D_rho(442) that the shape needs, per unit of the measure;",
          "  cf50: per unit of cloud fraction, sd of the new pairs " + f"{SP['sd_cf50']:.3f}; ranks: per sd)"]
    for k in W:
        L += spec_text(k, SP[k], wave, S)
    L += convert(p, S, wave, SP)
    L += ["", "TEST 4. THE CLEAR-SKY PROFILE (1e-3; minus the plane): bands " + str(cm.PROFILE)
          + "; exponent 442-865; Rayleigh and white part at 442 nm"]
    for k, r in PF.items():
        for g, q in enumerate(r):
            L.append(f"  {k:13s} {cm.BINS[g]:2d}-{cm.BINS[g + 1]:<2d} km n={q['n']:3d}: "
                     + "  ".join(r1(q["v"][i], q["rng"][0][i], q["rng"][1][i], "+.2f") for i in range(4))
                     + f" | exp {r1(q['exp'], *q['exp_rng'], '+.2f')} | Rayleigh {r1(q['share'][0], *q['share_rng'][:, 0], '+.2f')}"
                     + f", white {r1(q['share'][1], *q['share_rng'][:, 1], '+.2f')}")
    k4 = int(np.argmin(np.abs(wave - 442)))
    q = PF["all"][1]
    L.append("  the excess at 442 nm at 3-5 km in Rrs units (1e-5 sr^-1): " + ", ".join(
        f"as {n} {q['v'][0] * S[n][0].mean(0)[k4]:+.0f}" for n in SHAPES)
             + f"; its Rayleigh part alone {q['share'][0] * S['adjacency'][0].mean(0)[k4]:+.0f}"
             + f", the white part {q['share'][1] * S['thin cloud'][0].mean(0)[k4]:+.0f}")
    L += checks(m, p, best) + cuts(m)
    text = "\n".join(L)
    REPORT.write_text(text + "\n", encoding="utf-8")
    print(text)
    with plt.rc_context(frs.RC):
        for n, f in (("measure", fig_measure(t)), ("aerosol", fig_aerosol(m, p, SP, S)),
                     ("spectrum", fig_spectrum(SP, S, free)), ("profile", fig_profile(PF))):
            f.savefig(FIG_DIR / f"fig_cloud_mech_{n}.png", dpi=170)
            plt.close(f)
    print(f"✓ {REPORT}")


if __name__ == "__main__":
    main()
