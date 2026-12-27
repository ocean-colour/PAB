"""
The two primary tests of cloud against Rrs and bbp, their controls, and the
granule cloud cover (``papers/bbp/prompts/clouds.md``, Prompts/Analysis,
prompt 3).

* **P1**: the ``new`` pairs of :mod:`cloud_pairs`; Spearman's rho of the
  difference of Rrs(442) against that of the ``CLDICE`` fraction within 50 km.
  One-sided, rho > 0.
* **P2**: single matchups; rho of Dbb = PACE - Argo bbp(700) against the
  distance to the nearest ``CLDICE`` pixel (km), in three groups of ``back``.
  Two-sided. No cloud in the box takes the largest rank (K24).

**Fixed before the tests were run:**

* Every range is a 95 % range from resampling whole floats. The p-value is
  normal, from rho / (its standard deviation over the float resamples), as
  ``p_float`` of :func:`f_follow.dependence`. The plain p-value, which takes
  the rows as independent, is given next to it and decides nothing.
* The four p-values are corrected by Holm.
* Verdict. *Holds*: Holm p < 0.05 (P1: with rho > 0). *Fails*: it does not
  hold, and the 95 % range rules out the size of interest. That is rho =
  +0.29 for P1 (the earlier lead), and for P2 a difference of
  :data:`DBB_SIZE` between the nearest and the farthest third, a fifth of the
  near-backscatter Dbb. *Not decided*: anything else.
* All matchups and pairs take part (K25). The repeat without cut discs and
  changes of tilt is a check.
* A control is called not flat when its p-value (floats) is below 0.05.
* P2 within bins of Argo bbp(700): the ranks are taken inside each fifth of
  Argo bbp of the group, then pooled.
* The split by region (``region`` rows: Mediterranean and elsewhere, and P2
  with the region held fixed) was added AFTER the results were seen. It
  changes no verdict.
* The exploratory tests are corrected together, by Holm, over their number.

Nothing here looks at the spectrum of the Rrs change, or at ``aot_865`` or
``angstrom`` against cloud (they wait for prompt 7).

Outputs: ``cloud_tests_report.txt`` and ``cloud_tests.csv`` in
``$PAB_DATA_DIR/scrutinize/clouds/``; ``figs/fig_cloud_p1.png``,
``fig_cloud_p2.png`` and ``fig_cloud_granule.png``.

Usage:
    python papers/bbp/Analysis/py/cloud_tests.py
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
import cloud_pairs as cp
import f_follow as ff
import fig_red_scan as frs
import l2gen_samescan as ls

# ── constants ─────────────────────────────────────────────────────────────────

REPORT = cf.OUT_DIR / "cloud_tests_report.txt"
CSV = cf.OUT_DIR / "cloud_tests.csv"
FIG_DIR = frs.DEFAULT_OUT_DIR
N_BOOT = 4000
N_PROC = 8
#: Sizes of comparison: the earlier rho, the scatter of one pair at 442 nm
#: (1e-5 sr^-1), the near-backscatter Dbb and the size of interest (1e-4 m^-1).
RHO_LEAD, PAIR_SCATTER, NEAR_DBB, DBB_SIZE = 0.29, 110.0, 5.0, 1.0
#: Bins of Argo bbp(700): of the stratified P2, and of the medians.
N_STRATA, N_BBP = 5, 3
#: Rank value of "no cloud in the box" (km).
NO_CLOUD = 1e6
MED = ("W Mediterranean", "Tyrrhenian Sea", "Adriatic Sea", "Ionian, Levant")
MEASURES = ["cf50", *(f"cf_{cf.name_ring(*r)}" for r in cf.RINGS),
            *(f"adj{s}" for s in cf.ADJ_SCALES)]


# ── data ──────────────────────────────────────────────────────────────────────

def load_matchups() -> pd.DataFrame:
    """The cloud measures with Argo and PACE bbp(700); Dbb in 1e-4 m^-1."""
    m = cf.load_measures()
    d = ls.load()[["matchup_id", "bbp_argo", "bbp700", "ratio", "chla"]]
    m = m.merge(d, on="matchup_id", validate="1:1")
    m["dbb"] = 1e4 * (m["bbp700"] - m["bbp_argo"])
    m["dist"] = m["d_cloud_km"].fillna(NO_CLOUD)
    if not np.isfinite(m[["dbb", "ratio", "dist"]]).all().all():
        raise RuntimeError("missing Dbb, R or distance")
    m["group"] = ""
    for name, a, b in cf.GROUPS:
        m.loc[cf.in_group(m, a, b), "group"] = name
    m["med"] = [ff.basin(a, o) in MED for a, o in zip(m["lat"], m["lon"])]
    m["bad_geom"] = (m["miss_50"] > cf.MAX_MISS) | m["tilt_slew"]
    return m


def load_pairs() -> pd.DataFrame:
    """The pairs with the Rrs differences at 442, 555 and 672 nm (1e-5 sr^-1)."""
    p = pd.read_csv(cp.CSV).copy()                 # one block, room for new columns
    with np.load(cp.SPECTRA) as z:
        if not np.array_equal(z["key"], (p["matchup_id_1"] + "|" + p["matchup_id_2"]).to_numpy(str)):
            raise RuntimeError("the spectra do not follow cloud_pairs.csv")
        for w in (442, 555, 672):
            k = int(np.argmin(np.abs(z["wave"] - w)))
            p[f"off{w}"], p[f"sig{w}"] = 1e5 * z["off"][:, k], 1e5 * z["sig"][:, k]
    # nearest cloud: a side with none ranks as the farthest
    a, b = p["d_cloud_km_1"].fillna(NO_CLOUD), p["d_cloud_km_2"].fillna(NO_CLOUD)
    p["d_dist"] = a - b
    p["med"] = p["region"].isin(MED)
    p["bad_geom"] = ((p["miss_50_1"] > cf.MAX_MISS) | (p["miss_50_2"] > cf.MAX_MISS)
                     | p["tilt_slew_1"] | p["tilt_slew_2"])
    return p


# ── statistics ────────────────────────────────────────────────────────────────

def corr(x: np.ndarray, y: np.ndarray) -> float:
    """Pearson's r (NaN when one is constant)."""
    x, y = x - x.mean(), y - y.mean()
    s = np.sqrt((x @ x) * (y @ y))
    return float(x @ y / s) if s > 0 else np.nan


def rho_of(x, y, z=None) -> float:
    """Spearman's rho; partial, with ``z`` held fixed, when ``z`` is given."""
    x, y = stats.rankdata(x), stats.rankdata(y)
    r = corr(x, y)
    if z is None:
        return r
    z = stats.rankdata(z)
    a, b = corr(x, z), corr(y, z)
    return (r - a * b) / np.sqrt((1 - a * a) * (1 - b * b))


def strat_ranks(v: pd.Series, by: pd.Series) -> pd.Series:
    """Ranks within each stratum, scaled to -0.5 to 0.5."""
    g = v.groupby(by)
    return (g.rank() - 0.5) / g.transform("size") - 0.5


def test(job: dict) -> dict:
    """One correlation: rho, float range and p-values.

    ``job``: ``name``, ``d`` (columns ``wmo, x, y`` and optionally ``z`` to hold
    fixed or ``s`` strata), ``side`` (1: rho > 0, 2: two-sided).
    """
    d = job["d"].replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    x, y = d["x"].to_numpy(float), d["y"].to_numpy(float)
    z = d["z"].to_numpy(float) if "z" in d else None
    if "s" in d:                                   # ranks inside the strata, then pooled
        x, y = (strat_ranks(d[c], d["s"]).to_numpy() for c in "xy")

        def f(i):
            return corr(x[i], y[i])
    else:
        def f(i):
            return rho_of(x[i], y[i], None if z is None else z[i])
    every = np.arange(len(d))
    rho = f(every)
    bs = np.array([f(i) for i in ff.float_draws(d, N_BOOT)])
    side = job.get("side", 2)
    zs = rho / np.nanstd(bs)
    t = rho * np.sqrt((len(d) - 2) / (1 - rho**2))
    p, p0 = ((stats.norm.sf(zs), stats.t.sf(t, len(d) - 2)) if side == 1 else
             (2 * stats.norm.sf(abs(zs)), 2 * stats.t.sf(abs(t), len(d) - 2)))
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    return {"kind": job["kind"], "name": job["name"], "n": len(d), "floats": d["wmo"].nunique(),
            "rho": rho, "lo": lo, "hi": hi, "side": side, "p": p, "p_plain": p0}


def make(kind: str, name: str, d: pd.DataFrame, x: str, y: str, side: int = 2, **more) -> dict:
    """A job of :func:`test`; ``more`` maps ``z`` or ``s`` to a column."""
    c = {"wmo": d["wmo"], "x": d[x], "y": d[y], **{k: d[v] for k, v in more.items()}}
    return {"kind": kind, "name": name, "side": side, "d": pd.DataFrame(c)}


def float_range(d: pd.DataFrame, func, n: int = N_BOOT) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``func(positions)`` on all rows, and its 95 % range over floats."""
    d = d.reset_index(drop=True)
    v = np.asarray(func(np.arange(len(d))), float)
    b = np.array([func(i) for i in ff.float_draws(d, n)], float)
    lo, hi = np.nanpercentile(b, [2.5, 97.5], axis=0)
    return v, lo, hi


def slope(d: pd.DataFrame, x: str, y: str):
    """Least-squares slope of y on x with its float range."""
    a, b = d[x].to_numpy(float), d[y].to_numpy(float)
    return float_range(d, lambda i: np.polyfit(a[i], b[i], 1)[0])


def thirds(d: pd.DataFrame, y: str = "dbb") -> tuple:
    """Median ``y`` of the nearest and the farthest third, and near minus far."""
    r = d["dist"].rank().to_numpy() / len(d)
    near, far, v = r <= 1 / 3, r > 2 / 3, d[y].to_numpy()

    def f(i):
        a, b = np.median(v[i][near[i]]), np.median(v[i][far[i]])
        return a, b, a - b
    return float_range(d, f)


def thirds_strat(d: pd.DataFrame) -> tuple:
    """As :func:`thirds`, near minus far inside each fifth of Argo bbp, averaged."""
    r = (strat_ranks(d["dist"], d["fifth"]) + .5).to_numpy()
    v, s = d["dbb"].to_numpy(), d["fifth"].to_numpy()

    def f(i):
        out = []
        for k in range(N_STRATA):
            m = s[i] == k
            a, b = v[i][m & (r[i] <= 1 / 3)], v[i][m & (r[i] > 2 / 3)]
            out.append(np.median(a) - np.median(b) if len(a) and len(b) else np.nan)
        return np.nanmean(out)
    return float_range(d, f)


def medians(d: pd.DataFrame, by: str, keys, cols=("dbb", "ratio"), n_min: int = 15) -> pd.DataFrame:
    """Median of each column in each class of ``by``, with 95 % float ranges."""
    k, v = d[by].to_numpy(), d[list(cols)].to_numpy()

    def f(i):
        return np.concatenate([np.median(v[i][k[i] == q], axis=0) if (k[i] == q).any()
                               else np.full(len(cols), np.nan) for q in keys])
    val, lo, hi = (a.reshape(len(keys), -1) for a in float_range(d, f, N_BOOT // 4))
    n = np.array([(k == q).sum() for q in keys])
    out = {"key": list(keys), "n": n}
    for j, c in enumerate(cols):
        for tag, a in (("", val), ("_lo", lo), ("_hi", hi)):
            out[c + tag] = np.where(n >= n_min, a[:, j], np.nan)
    return pd.DataFrame(out)


# ── the list of tests ─────────────────────────────────────────────────────────

def all_jobs(m: pd.DataFrame, p: pd.DataFrame) -> list[dict]:
    """Every correlation of the prompt."""
    new = p[p["set"] == "new"]
    g = {name: m[m["group"] == name] for name, _, _ in cf.GROUPS}
    jobs = [make("primary", "P1", new, "d_cf50", "off442", 1)]
    jobs += [make("primary", f"P2 {k}", d, "dist", "dbb") for k, d in g.items()]
    # checks of the primary tests
    jobs += [make("check", "P1, no cut disc or tilt change", new[~new["bad_geom"]], "d_cf50", "off442", 1),
             make("check", "P1, pixel size held fixed", new, "d_cf50", "off442", 1, z="d_km_scan"),
             make("check", "P1, one pair per later cycle",
                  new.sort_values("days").drop_duplicates(["wmo", "cycle_2"]), "d_cf50", "off442", 1)]
    for k, d in g.items():
        jobs += [make("check", f"P2 {k}, no cut disc or tilt change", d[~d["bad_geom"]], "dist", "dbb"),
                 make("check", f"P2 {k}, pixel size held fixed", d, "dist", "dbb", z="km_scan"),
                 make("check", f"P2 {k}, within fifths of Argo bbp", d, "dist", "dbb", s="fifth")]
        many = d[d.groupby("wmo")["wmo"].transform("size") >= ff.MIN_FLOAT]
        jobs.append(make("check", f"P2 {k}, ranks within floats (3+)", many, "dist", "dbb", s="wmo"))
    # controls
    jobs += [make("control", "pairs: Argo bbp", new, "d_cf50", "d_bbp_argo"),
             make("control", "pairs: Argo bbp, ratio", new, "d_cf50", "dbb"),
             make("control", "pairs: Argo chlorophyll", new, "d_cf50", "d_chla")]
    jobs += [make("control", f"matchups {k}: Argo bbp", d, "dist", "bbp_argo") for k, d in g.items()]
    # the old pairs
    for s in ("real", "control"):
        d = p[p["set"] == s]
        jobs += [make("old", f"{s}, whole box", d, "d_cloud_box", "off442"),
                 make("old", f"{s}, within 50 km", d, "d_cf50", "off442")]
    # by region, added after the results were seen
    for tag, q in (("Mediterranean", True), ("elsewhere", False)):
        jobs.append(make("region", f"P1, {tag}", new[new["med"] == q], "d_cf50", "off442"))
        old = p[(p["set"] != "new") & (p["med"] == q)].copy()
        old["y"] = old["off442"] - old.groupby("set")["off442"].transform("median")
        jobs.append(make("region", f"f pairs less the median of their set, {tag}", old, "d_cf50", "y"))
    for k, d in g.items():
        jobs += [make("region", f"P2 {k}, {tag}", d[d["med"] == q], "dist", "dbb")
                 for tag, q in (("Mediterranean", True), ("elsewhere", False))]
        jobs += [make("region", f"P2 {k}, region held fixed", d, "dist", "dbb", s="med"),
                 make("region", f"P2 {k}, region and Argo bbp held fixed", d, "dist", "dbb",
                      s="med_fifth")]
    # exploratory
    jobs += [make("explore", f"P1 {c}", new, f"d_{c}", "off442") for c in MEASURES[1:]]
    jobs += [make("explore", "P1 distance", new, "d_dist", "off442")]
    jobs += [make("explore", f"P1 cf50, {w} nm", new, "d_cf50", f"off{w}") for w in (555, 672)]
    jobs += [make("explore", f"P2 {k}: {c}", d, c, "dbb") for k, d in g.items() for c in MEASURES]
    return jobs


# ── report ────────────────────────────────────────────────────────────────────

def line(r) -> str:
    """One test as text."""
    return (f"  {r.name_:44s} n={r.n:4d} ({r.floats:3d} floats)  rho {r.rho:+.3f} "
            f"({r.lo:+.3f} to {r.hi:+.3f})  p {r.p:.2g} (plain {r.p_plain:.2g})")


def verdict(r, holm: float, size: tuple) -> str:
    """The verdict fixed in the module doc; ``size`` = (lo, hi, size of interest)."""
    lo, hi, s = size
    if holm < 0.05 and (r.side == 2 or r.rho > 0):
        return "HOLDS"
    # a two-sided size is excluded when the whole range lies inside +-s
    out = hi < s if r.side == 1 else (lo > -s and hi < s)
    return "FAILS" if out else "NOT DECIDED"


def report_text(m: pd.DataFrame, p: pd.DataFrame, t: pd.DataFrame, gran: dict) -> str:
    """All the numbers."""
    new = p[p["set"] == "new"]
    t = t.rename(columns={"name": "name_"})
    k = {x: list(t[t["kind"] == x].itertuples(index=False)) for x in t["kind"].unique()}
    L = [f"Ranges are 95 % over {N_BOOT} resamples of whole floats; p from rho / its sd over them.",
         "", "PRIMARY TESTS (P1 one-sided, P2 two-sided)"]
    v, lo, hi = slope(new, "d_cf50", "off442")
    size = {"P1": (k["primary"][0].lo, k["primary"][0].hi, RHO_LEAD)}
    th = {}
    for name, _, _ in cf.GROUPS:
        th[name] = thirds(m[m["group"] == name])
        size[f"P2 {name}"] = (th[name][1][2], th[name][2][2], DBB_SIZE)
    for r in k["primary"]:
        L.append(line(r) + f"  Holm {r.holm:.2g}  -> {verdict(r, r.holm, size[r.name_])}")
    sd = new["d_cf50"].std()
    L += ["", f"P1 slope: {v:+.0f} ({lo:+.0f} to {hi:+.0f}) x 1e-5 sr^-1 per unit of cloud fraction",
          f"  one sd of the cloud difference ({sd:.3f}) moves Rrs(442) by {v * sd:+.0f} "
          f"({lo * sd:+.0f} to {hi * sd:+.0f}); scatter of one pair {PAIR_SCATTER:.0f}",
          f"  the Rrs(442) difference of the new pairs: median {new['off442'].median():+.0f}, half "
          f"16-84 % width {ff.half_width(new['off442']):.0f}, sd {new['off442'].std():.0f}, median "
          f"sigma {new['sig442'].median():.0f}; share of the variance explained "
          f"{100 * corr(new['d_cf50'].to_numpy(), new['off442'].to_numpy())**2:.1f} %", "",
          "P2 medians of Dbb (1e-4 m^-1): nearest third, farthest third, nearest minus farthest"]
    for name, (a, b, c) in th.items():
        d = m[m["group"] == name]
        q = d["dist"].rank() / len(d)
        L.append(f"  {name:10s} " + "   ".join(f"{a[i]:+.2f} ({b[i]:+.2f} to {c[i]:+.2f})"
                                               for i in range(3))
                 + f"   nearest < {d.loc[q <= 1 / 3, 'dist'].max():.1f} km, farthest > "
                   f"{d.loc[q > 2 / 3, 'dist'].min():.1f} km; sd of Dbb {d['dbb'].std():.1f}")
    L += ["  the same difference inside fifths of Argo bbp, averaged:"]
    for name in th:
        a, b, c = thirds_strat(m[m["group"] == name])
        L.append(f"  {name:10s} {a:+.2f} ({b:+.2f} to {c:+.2f})")
    for title, x in (("CHECKS OF THE PRIMARY TESTS (they change no verdict)", "check"),
                     ("CONTROLS (should show nothing; two-sided)", "control"),
                     ("THE OLD PAIRS WITH THE NEW MEASURES (not new data; two-sided; "
                      "whole box expected +0.21, +0.46)", "old")):
        L += ["", title] + [line(r) for r in k[x]]
    L += ["", "BY REGION (added after the results were seen; two-sided; no correction)"]
    L += [line(r) for r in k["region"]]
    x, y, w = (new[c].to_numpy() for c in ("d_cf50", "off442", "med"))
    v, lo, hi = float_range(new, lambda i: rho_of(x[i][~w[i]], y[i][~w[i]])
                            - rho_of(x[i][w[i]], y[i][w[i]]))
    L.append(f"  P1, rho elsewhere minus Mediterranean: {v:+.2f} ({lo:+.2f} to {hi:+.2f}); sd of the "
             f"cloud difference {new.loc[~new['med'], 'd_cf50'].std():.2f} elsewhere, "
             f"{new.loc[new['med'], 'd_cf50'].std():.2f} Mediterranean")
    for name, _, _ in cf.GROUPS:
        d = m[m["group"] == name]
        L.append(f"  {name:10s} medians, Mediterranean / elsewhere: "
                 + "; ".join(f"{lab} " + " / ".join(f"{f * d.loc[d['med'] == q, c].median():.1f}"
                                                    for q in (True, False))
                             for lab, c, f in (("Dbb", "dbb", 1), ("distance (km)", "dist", 1),
                                               ("Argo bbp (1e-4)", "bbp_argo", 1e4))))
    n = len(k["explore"])
    L += ["", f"EXPLORATORY: {n} tests, two-sided, Holm over all of them"]
    L += [line(r) + f"  Holm {r.holm:.2g}" for r in k["explore"]]
    L += ["", f"Smallest Holm p of the exploratory tests: "
          f"{min(r.holm for r in k['explore']):.2g}; plain p < 0.05 (floats): "
          f"{sum(r.p < .05 for r in k['explore'])} of {n}, {0.05 * n:.0f} expected by chance "
          "if independent"]
    L += ["", "Dbb (1e-4 m^-1) and R by thirds of the distance to cloud, in thirds of Argo bbp "
          "(descriptive, K11):"]
    for name, _, _ in cf.GROUPS:
        for b in range(N_BBP):
            d = m[(m["group"] == name) & (m["bbp_bin"] == b)]
            q = medians(d, "dist_third", range(3))
            L.append(f"  {name:10s} {gran['bbp_names'][b]:26s} n={'/'.join(map(str, q['n']))}  "
                     "Dbb " + " / ".join(f"{r.dbb:+.2f} ({r.dbb_lo:+.2f} to {r.dbb_hi:+.2f})"
                                         for r in q.itertuples())
                     + "  R " + " / ".join(f"{r.ratio:.2f} ({r.ratio_lo:.2f} to {r.ratio_hi:.2f})"
                                           for r in q.itertuples()))
    L += ["", f"GRANULE CLOUD COVER (thirds: {gran['cc_names']}); Dbb and R, medians"]
    for (name, b), q in gran["table"].items():
        L.append(f"  {name:10s} {gran['bbp_names'][b] if b >= 0 else 'all Argo bbp':26s} "
                 f"n={'/'.join(map(str, q['n']))}  Dbb "
                 + " / ".join(f"{r.dbb:+.2f} ({r.dbb_lo:+.2f} to {r.dbb_hi:+.2f})"
                              for r in q.itertuples())
                 + "  R " + " / ".join(f"{r.ratio:.2f} ({r.ratio_lo:.2f} to {r.ratio_hi:.2f})"
                                       for r in q.itertuples()))
    return "\n".join(L)


def add_bins(m: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Bins of Argo bbp, of the distance and of the granule cloud cover."""
    e = m["bbp_argo"].quantile(np.linspace(0, 1, N_BBP + 1)).to_numpy()
    m["bbp_bin"] = np.clip(np.searchsorted(e, m["bbp_argo"], side="right") - 1, 0, N_BBP - 1)
    m["fifth"] = m.groupby("group")["bbp_argo"].transform(
        lambda v: pd.qcut(v, N_STRATA, labels=False))
    m["med_fifth"] = m["med"] * 10 + m.groupby(["group", "med"])["bbp_argo"].transform(
        lambda v: pd.qcut(v, N_STRATA, labels=False))
    q = m.groupby("group")["dist"].rank(pct=True)
    m["dist_third"] = np.clip((q * 3).apply(np.ceil).astype(int) - 1, 0, 2)
    c = m["cloud_cover"].quantile([0, 1 / 3, 2 / 3, 1]).to_numpy()
    m["cc_third"] = np.clip(np.searchsorted(c, m["cloud_cover"], side="right") - 1, 0, 2)
    info = {"bbp_names": [f"Argo bbp < {1e4 * e[1]:.1f}e-4",
                          *(f"Argo bbp {1e4 * a:.1f}-{1e4 * b:.1f}e-4" for a, b in zip(e[1:-2], e[2:-1])),
                          f"Argo bbp > {1e4 * e[-2]:.1f}e-4"],
            "cc_names": "/".join(f"{a:.0f}-{b:.0f} %" for a, b in zip(c[:-1], c[1:])),
            "cc_mid": m.groupby("cc_third")["cloud_cover"].median().to_numpy()}
    return m, info


# ── figures ───────────────────────────────────────────────────────────────────

GREY, INK = "#8a8a8a", "#333333"
#: Ordered steps of one hue for the bins of Argo bbp, low to high.
BLUES = ("#84b9f3", "#257de0", "#0e3f7a")


def get(t: pd.DataFrame, name: str) -> pd.Series:
    """The row of one test."""
    return t.set_index("name").loc[name]


def fig_p1(p: pd.DataFrame, t: pd.DataFrame):
    """Rrs(442) difference against the difference of the cloud fraction."""
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.5), sharex=True, sharey=True,
                            constrained_layout=True)
    for ax, s, title in zip(axs, cp.SETS, ("New pairs, same back (P1)", "f pairs, near/far",
                                           "f pairs, control")):
        d = p[p["set"] == s]
        x, y = d["d_cf50"].to_numpy(), d["off442"].to_numpy()
        ax.errorbar(x, y, d["sig442"], fmt="none", ecolor=GREY, alpha=.25, lw=.8)
        ax.plot(x, y, "o", color=cp.COLORS[s], ms=5, mec="white", mew=.5)
        g = np.linspace(x.min(), x.max(), 50)
        v, lo, hi = float_range(d, lambda i: np.polyval(np.polyfit(x[i], y[i], 1), g))
        ax.fill_between(g, lo, hi, color=INK, alpha=.15, lw=0)
        ax.plot(g, v, color=INK, lw=2)
        r = get(t, "P1" if s == "new" else f"{s}, within 50 km")
        ax.set_title(f"{title}\nρ = {r.rho:+.2f} ({r.lo:+.2f} to {r.hi:+.2f}), n = {len(d)}",
                     fontsize=11, loc="left")
        ax.axhline(0, color=GREY, lw=.8, zorder=0)
        ax.axvline(0, color=GREY, lw=.8, zorder=0)
        ax.set_xlabel("Difference of the CLDICE fraction within 50 km")
        ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("Difference of Rrs(442) (10$^{-5}$ sr$^{-1}$)")
    return fig


def fig_p2(m: pd.DataFrame, t: pd.DataFrame):
    """Dbb against the distance to cloud, with binned medians."""
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.5), sharex=True, sharey=True,
                            constrained_layout=True)
    edges = np.array([2.3, 3, 5, 8, 14, 25, 45, 200, NO_CLOUD * 10])
    mid = np.append(np.sqrt(edges[:-2] * edges[1:-1]), 320)      # last: no cloud
    mid[-2] = 70
    lim = (-22, 27)
    out = 0
    for ax, (name, _, _) in zip(axs, cf.GROUPS):
        d = m[m["group"] == name].copy()
        d["bin"] = np.searchsorted(edges, d["dist"], side="right") - 1
        rng = np.random.default_rng(1)
        x = np.where(d["dist"] == NO_CLOUD, 320 * np.exp(rng.uniform(-.12, .12, len(d))), d["dist"])
        out += int((~d["dbb"].between(*lim)).sum())
        ax.plot(x, d["dbb"], ".", color=GREY, ms=4, alpha=.4, mew=0, rasterized=True)
        q = medians(d, "bin", range(len(mid)), n_min=10)
        ax.errorbar(mid, q["dbb"], [q["dbb"] - q["dbb_lo"], q["dbb_hi"] - q["dbb"]], fmt="o",
                    color=cp.COLORS["new"], ms=8, mec="white", lw=2, label="median, 95 % range")
        ax.axhline(0, color=GREY, lw=.8, zorder=0)
        r = get(t, f"P2 {name}")
        ax.set_title(f"{name}°\nρ = {r.rho:+.2f} ({r.lo:+.2f} to {r.hi:+.2f}), n = {len(d)}",
                     fontsize=11, loc="left")
        ax.set(xscale="log", ylim=lim, xlabel="Distance to the nearest CLDICE pixel (km)")
        ax.set_xticks([3, 10, 30, 100, 320], ["3", "10", "30", "100", "none\nin box"])
        ax.minorticks_off()
        ax.spines[["top", "right"]].set_visible(False)
    axs[0].legend(frameon=False, loc="lower left")
    axs[0].set_ylabel("PACE − Argo bbp(700) (10$^{-4}$ m$^{-1}$)")
    return fig, out


def fig_granule(gran: dict):
    """Dbb and R against the granule cloud cover, by group and Argo bbp."""
    fig, axs = plt.subplots(2, 3, figsize=(13, 7.5), sharex=True, sharey="row",
                            constrained_layout=True)
    for (name, b), q in gran["table"].items():
        if b < 0:
            continue
        j = [g[0] for g in cf.GROUPS].index(name)
        for ax, c in ((axs[0, j], "dbb"), (axs[1, j], "ratio")):
            ax.errorbar(gran["cc_mid"] + 1.5 * (b - 1), q[c], [q[c] - q[f"{c}_lo"], q[f"{c}_hi"] - q[c]],
                        fmt="o-", color=BLUES[b], ms=7, mec="white", lw=2,
                        label=gran["bbp_names"][b].replace("e-4", " × 10$^{-4}$ m$^{-1}$"))
    for j, (name, _, _) in enumerate(cf.GROUPS):
        axs[0, j].set_title(f"{name}°", loc="left", fontsize=11)
        axs[0, j].axhline(0, color=GREY, lw=.8, zorder=0)
        axs[1, j].axhline(1, color=GREY, lw=.8, zorder=0)
        axs[1, j].set_xlabel("Granule cloud cover (%)")
    axs[0, 0].set_ylabel("PACE − Argo bbp(700) (10$^{-4}$ m$^{-1}$)")
    axs[1, 0].set_ylabel("R = PACE / Argo bbp(700)")
    axs[0, 2].legend(frameon=False, fontsize=9, loc="upper right")
    for ax in axs.flat:
        ax.spines[["top", "right"]].set_visible(False)
    return fig


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Run every test once; write the table, the report and the figures."""
    m, gran = add_bins(load_matchups())
    p = load_pairs()
    with ProcessPoolExecutor(N_PROC) as ex:
        t = pd.DataFrame(list(ex.map(test, all_jobs(m, p))))
    t["holm"] = np.nan
    for k in ("primary", "explore"):
        i = t["kind"] == k
        t.loc[i, "holm"] = ff.corrections(t.loc[i, "p"].to_numpy())[0]
    t.to_csv(CSV, index=False)
    gran["table"] = {(name, b): medians(m[(m["group"] == name) & ((m["bbp_bin"] == b) | (b < 0))],
                                        "cc_third", range(3))
                     for name, _, _ in cf.GROUPS for b in range(-1, N_BBP)}
    txt = report_text(m, p, t, gran)
    f2, out = fig_p2(m, t)
    txt += f"\n\nPoints outside the axes of fig_cloud_p2.png: {out}"
    REPORT.write_text(txt + "\n")
    print(txt)
    for fig, name in ((fig_p1(p, t), "p1"), (f2, "p2"), (fig_granule(gran), "granule")):
        fig.savefig(FIG_DIR / f"fig_cloud_{name}.png", dpi=200)
        plt.close(fig)
    print(f"✓ {CSV}\n✓ {REPORT}\n✓ {FIG_DIR}/fig_cloud_p1.png, _p2.png, _granule.png")


if __name__ == "__main__":
    main()
