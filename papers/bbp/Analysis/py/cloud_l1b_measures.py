"""
Cloud measures from the L1B reflectance, and the clear-sky profile
(``papers/bbp/prompts/clouds.md``, Prompts/Analysis, prompt 6).

Input: the boxes of :mod:`cloud_l1b` (``rhot``) and of :mod:`cloud_flags` (the L2
flags), on the same grid of 101 x 101 pixels. For each cycle of the pairs:

* **clear level** ``clr_<band>``: median ``rhot`` of the pixels with no bit of the
  standard mask, 15-50 km from the fitted pixel and more than 15 km from any
  ``CLDICE`` pixel of the box; ``n_clear`` pixels, empty below :data:`N_MIN`.
  ``*_any`` columns use a relaxed level: the first of > 15, 10, 5 and 0 km from
  cloud with enough pixels (``clear_km`` says which);
* **at the pixel**: ``p1378``, the excess ``ex_<band>`` over the clear level,
  ``sd865`` over 5 x 5 pixels and ``sd865_rel`` = sd865 / clear level,
  ``wv`` = rhot(940) / rhot(865), small when there is much water vapour, and
  ``tqv`` (MERRA-2, kg m^-2) where the files are on disk;
  ``sd865_good`` leaves out the flagged pixels of the 5 x 5 box, which hold
  ``cloud5`` cloud pixels;
* **around it**: ``bright2/5/10``, the sum of prompt 1 with each cloud pixel
  weighted by its ``rhot``(865) minus the clear level; ``br_a_b``, the mean
  ``rhot``(865) of the ``CLDICE`` pixels in each ring;
* **profile**: over all unmasked pixels of the box, the median of ``rhot`` minus
  the clear level in bins of the distance to the nearest ``CLDICE`` pixel, for
  all pixels and for those with that cloud on the sun side or on the other side.
  ``raw`` subtracts the clear level. ``flat`` subtracts a plane in scan and pixel
  fitted to the clear pixels, which takes out the change of the view and sun
  angles over the box.

Nothing here is compared with Rrs, R or bbp.

Usage:
    python papers/bbp/Analysis/py/cloud_l1b_measures.py selftest | measure | report | figure | all
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor

import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

import cloud_flags as cf
import cloud_l1b as cl
import f_table as ft
import fig_red_scan as frs
import l2gen_humid as lh
import l2gen_run as lr
import l2gen_samescan as ls

# ── constants ─────────────────────────────────────────────────────────────────

CSV = cf.OUT_DIR / "cloud_l1b_measures.csv"
PROFILES = cf.OUT_DIR / "cloud_l1b_profiles.npz"
PAIRS = cf.OUT_DIR / "cloud_pairs.csv"
REPORT = cf.OUT_DIR / "cloud_l1b_measures_report.txt"
FIG = frs.DEFAULT_OUT_DIR / "fig_cloud_l1b.png"
HALF = cf.HALF
#: Band name: index in the cache (standard-gain channels only).
BANDS = {"442": 0, "555": 1, "670": 2, "865": 3, "1250": 6, "1378": 8, "1620": 9}
WAVE = {"442": 442.3, "555": 555.0, "670": 669.5, "865": 864.6, "1250": 1250.4,
        "1378": 1378.2, "1620": 1619.6}
I940 = 4
CLEAR_KM, CLEAR_IN, CLEAR_OUT = 15.0, 15.0, 50.0
RELAX = (15.0, 10.0, 5.0, 0.0)
N_MIN = 50
#: Pixels in a bin of one cycle, and clear pixels for the plane.
N_BIN, N_PLANE = 10, 500
PROFILE = ("442", "555", "670", "865")
BINS = (0, 3, 5, 10, 15, 25)
SIDES = ("all", "sun side", "other side")
KINDS = ("raw", "flat")
N_PROC = 8

PIXEL = ("p1378", "ex_865", "ex_1250", "ex_1620", "sd865", "sd865_rel", "sd865_good")
AROUND = ("bright2", "bright5", "bright10", *(f"br_{cf.name_ring(*r)}" for r in cf.RINGS))
FLAG = ("d_cloud_km", "cf50", *(f"cf_{cf.name_ring(*r)}" for r in cf.RINGS), "adj2", "adj5", "adj10")
EXTRA = ("wv", "tqv", "ex_1378", "ex_865_any", "ex_1250_any", "ex_1620_any", "bright2_any",
         "bright5_any", "bright10_any")


# ── one box ───────────────────────────────────────────────────────────────────

def xyz(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Points on the sphere (km). Chords, equal to arcs within 1 m up to 100 km."""
    a, o = np.radians(lat), np.radians(lon)
    return cf.R_EARTH * np.stack([np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)], -1)


def measure(rhot: np.ndarray, sat: np.ndarray, fl: np.ndarray, lat, lon, sun_az, c: tuple) -> tuple:
    """Measures and profile of one box.

    Args:
        rhot, sat: (13, scan, pixel) reflectance and saturation flag.
        fl: ``l2_flags``; lat, lon, sun_az: (scan, pixel). c: The fitted pixel.
    """
    read = np.isfinite(lat) & np.isfinite(lon)
    x = xyz(np.where(read, lat, 0), np.where(read, lon, 0))
    r = np.where(read, np.linalg.norm(x - x[c], axis=-1), np.inf)
    cloud = read & ((fl & ft.CLDICE) != 0)
    good = read & ((fl & ft.FLAGGED) == 0)
    dc, near = np.full(r.shape, np.inf), None
    if cloud.any():
        dc, near = cKDTree(x[cloud]).query(x)
    ring = good & (r >= CLEAR_IN) & (r < CLEAR_OUT)
    clear = ring & (dc > CLEAR_KM)
    out = {"n_clear": int(clear.sum()), "clear_km": np.nan}
    use = {"": clear if clear.sum() >= N_MIN else None, "_any": None}
    for km in RELAX:
        m = ring & (dc > km)
        if m.sum() >= N_MIN:
            use["_any"], out["clear_km"] = m, km
            break

    def level(k, m):
        return float(np.nanmedian(rhot[k][m])) if m is not None else np.nan
    lev = {(b, t): level(k, m) for b, k in BANDS.items() for t, m in use.items()}
    for b, k in BANDS.items():
        out[f"clr_{b}"] = lev[b, ""]
        out[f"p{b}"] = float(rhot[k][c])
        for t in use:
            out[f"ex_{b}{t}"] = out[f"p{b}"] - lev[b, t]
    q = rhot[BANDS["865"]]
    five = (slice(max(0, c[0] - 2), c[0] + 3), slice(max(0, c[1] - 2), c[1] + 3))
    box = q[five]
    # the 5 x 5 box can hold cloud, which only the inner 5 x 3 pixels cannot
    out["cloud5"], g5 = int(cloud[five].sum()), good[five]
    out["sd865_good"] = float(np.nanstd(box[g5], ddof=1)) if g5.sum() >= N_BIN else np.nan
    out["sd865"] = float(np.nanstd(box, ddof=1))
    out["sd865_rel"] = out["sd865"] / lev["865", ""]
    out["wv"] = float(rhot[I940][c] / q[c])
    # around the pixel
    m = r < cf.R_ADJ
    for s in cf.ADJ_SCALES:
        w = np.exp(-r[m] / s)
        for t in use:
            v = np.where(cloud[m], q[m] - lev["865", t], 0.0)
            out[f"bright{s}{t}"] = float(np.sum(w * v) / w.sum()) if np.isfinite(lev["865", t]) else np.nan
    for a, b in cf.RINGS:
        m = cloud & (r >= a) & (r < b)
        out[f"br_{cf.name_ring(a, b)}"] = float(q[m].mean()) if m.any() else np.nan

    # the profile
    prof = np.full((len(KINDS), len(SIDES), len(PROFILE), len(BINS) - 1), np.nan)
    num = np.zeros((len(SIDES), len(BINS) - 1), int)
    if use[""] is None or near is None:
        return out, prof, num
    y, w = lat[cloud][near] - lat, (lon[cloud][near] - lon + 180) % 360 - 180
    to_cloud = np.degrees(np.arctan2(w * np.cos(np.radians(lat)), y))
    sun = np.abs((to_cloud - sun_az + 180) % 360 - 180) < 90
    side = (good, good & sun, good & ~sun)
    i, j = np.meshgrid(*(np.arange(n) / HALF for n in r.shape), indexing="ij")
    A = np.stack([np.ones(r.shape), i, j], -1)
    far = good & (dc > CLEAR_KM)                  # clear pixels of the whole box, for the plane
    for n, b in enumerate(PROFILE):
        z = np.where(sat[BANDS[b]], np.nan, rhot[BANDS[b]])
        ref = [lev[b, ""], np.nan]
        f = far & np.isfinite(z)
        if f.sum() >= N_PLANE:
            ref[1] = A @ np.linalg.lstsq(A[f], z[f], rcond=None)[0]
        for h, m in enumerate(side):
            for g in range(len(BINS) - 1):
                s = m & (dc >= BINS[g]) & (dc < BINS[g + 1]) & np.isfinite(z)
                if b == "442":
                    num[h, g] = s.sum()
                if s.sum() >= N_BIN:
                    for u in range(len(KINDS)):
                        prof[u, h, n, g] = np.median((z - ref[u])[s])
    return out, prof, num


def one(job: tuple) -> tuple:
    """Measures of one cycle of the cache."""
    mid, k, t, lat0, lon0 = job
    d = cl.load(mid)
    with h5py.File(cf.BOXES, "r") as h:
        fl, lat, lon = (h[n][k] for n in ("flags", "lat", "lon"))
    i, j = d["ix"] - int(d["scan0"]), d["iy"]
    n = d["latitude"].shape
    j0, j1 = max(0, j - HALF), min(n[1], j + HALF + 1)
    at = (slice(HALF - i, HALF - i + n[0]), slice(j0 - j + HALF, j1 - j + HALF))
    if not np.array_equal(d["latitude"][:, j0:j1], lat[at], equal_nan=True):
        raise RuntimeError(f"{mid}: the L1B and L2 grids differ")
    out, prof, num = measure(
        d["rhot"][:, :, j0:j1].astype(float), (d["qual"][:, :, j0:j1] & 1) != 0,
        fl[at].astype(np.int64) & 0xFFFFFFFF, lat[at].astype(float), lon[at].astype(float),
        d["solar_azimuth"][:, j0:j1].astype(float), (i, j - j0))
    return {"matchup_id": mid, "tqv": tqv(t, lat0, lon0), **out}, prof, num


def tqv(t: str, lat: float, lon: float) -> float:
    """MERRA-2 column water vapour (kg m^-2), or NaN when the files are not on disk."""
    t = pd.Timestamp(t).tz_localize(None) if pd.Timestamp(t).tzinfo else pd.Timestamp(t)
    a = lh.anc_names(t)
    files, v = (a["met1"], a["met2"]), []
    for f in files:
        if not (lr.ANC_DIR / f).exists():
            return np.nan
        with netCDF4.Dataset(lr.ANC_DIR / f) as nc:
            v.append(lh._interp_grid(np.asarray(nc["lat"][:], float), np.asarray(nc["lon"][:], float),  # pylint: disable=protected-access
                                     np.ma.filled(nc["TQV"][:].astype(float), np.nan), lat, lon))
    return lh._time_interp(t, files[0], v[0], files[1], v[1])          # pylint: disable=protected-access


# ── all cycles ────────────────────────────────────────────────────────────────

def build() -> pd.DataFrame:
    """Measure every cycle of the pairs that is in the cache; write the tables."""
    df = ls.load()
    ids = cl.pair_ids()
    m = cf.load_measures().set_index("matchup_id")
    every = [i for i in df["matchup_id"] if i in ids["f"] | ids["new"]]
    have = [i for i in every if (cl.CACHE / f"{i}.h5").exists()]
    pos = {i: k for k, i in enumerate(df["matchup_id"])}
    start = df.set_index("matchup_id")["time_start"]
    jobs = [(i, pos[i], str(start[i]), m.at[i, "lat"], m.at[i, "lon"]) for i in have]
    with ProcessPoolExecutor(N_PROC) as ex:
        res = list(ex.map(one, jobs, chunksize=4))
    t = pd.DataFrame([r[0] for r in res])
    t.insert(1, "in_f", t["matchup_id"].isin(ids["f"]))
    t.insert(2, "in_new", t["matchup_id"].isin(ids["new"]))
    t.to_csv(CSV, index=False)
    np.savez_compressed(PROFILES, matchup_id=np.array(have), profile=np.array([r[1] for r in res]),
                        n=np.array([r[2] for r in res]), bins=np.array(BINS), bands=np.array(PROFILE),
                        sides=np.array(SIDES), kinds=np.array(KINDS))
    print(f"✓ {CSV} ({len(have)} of {len(every)} cycles)\n✓ {PROFILES}")
    add_to_pairs(t)
    return t


def add_to_pairs(t: pd.DataFrame):
    """The measures of both cycles and their difference, added to ``cloud_pairs.csv``."""
    p = pd.read_csv(PAIRS, float_precision="round_trip")
    before = p.columns
    v = t.set_index("matchup_id")
    names = [c for c in v if c not in ("in_f", "in_new")]
    new = {f"{c}_{s}": v[c].reindex(p[f"matchup_id_{s}"]).to_numpy() for s in "12" for c in names}
    new.update({f"d_{c}": new[f"{c}_1"] - new[f"{c}_2"] for c in names})
    p = pd.concat([p.drop(columns=[c for c in new if c in p]), pd.DataFrame(new)], axis=1)
    p.to_csv(PAIRS, index=False)
    print(f"✓ {PAIRS}: {len(before)} -> {p.shape[1]} columns")


# ── self-test ─────────────────────────────────────────────────────────────────

def selftest():
    """Known answers on a made-up box: one cloud, a halo, and a slope over the scan."""
    i, j = np.meshgrid(np.arange(-HALF, HALF + 1.), np.arange(-HALF, HALF + 1.), indexing="ij")
    km = np.pi * cf.R_EARTH / 180
    lat, lon = i * 1.003 / km, j * 1.207 / km
    fl = np.zeros(lat.shape, np.int64)
    k = (HALF, HALF + 6)
    fl[k] = ft.CLDICE
    d = np.hypot(i * 1.003, (j - 6) * 1.207)
    halo = 0.004 * np.exp(-d / 4)
    rhot = np.full((13, *lat.shape), 0.02) + halo + 1e-4 * j
    rhot[3][k] = 0.5
    c = (HALF, HALF)
    o, p, n = measure(rhot, np.zeros(rhot.shape, bool), fl, lat, lon, np.full(lat.shape, 90.0), c)
    assert abs(o["clr_865"] - 0.02) < 3e-4 and o["clear_km"] == 15
    r = np.hypot(i * 1.003, j * 1.207)
    w = np.exp(-r / 5)
    assert np.isclose(o["bright5"], w[k] * (0.5 - o["clr_865"]) / w[r < 25].sum(), rtol=1e-3)
    assert np.isclose(o["br_5_10"], 0.5) and np.isnan(o["br_0_3"])
    assert np.isclose(o["ex_1250"], rhot[6][c] - o["clr_1250"])
    # the halo comes back; the plane removes the slope, on either side of the cloud
    want = [np.median(halo[(fl == 0) & (d >= a) & (d < b)]) for a, b in zip(BINS, BINS[1:])]
    assert np.allclose(p[1, 0, 0], want, atol=1.5e-4), (p[1, 0, 0], want)
    raw, flat = (p[u, 1, 0, 2] - p[u, 2, 0, 2] for u in (0, 1))
    assert abs(raw) > 5e-4 and abs(flat) < 1e-4
    assert n[0, 0] == n[1, 0] + n[2, 0]
    # a cloud to the east is on the sun side when the sun is in the east: pixels west of it
    west = (fl == 0) & (d < 3) & (j < 6)
    assert abs(n[1, 0] - west.sum()) <= 5
    # cloud everywhere at 12 km spacing: no strict level, a relaxed one
    fl2 = fl.copy()
    fl2[::12, ::10] = ft.CLDICE
    o, _, _ = measure(rhot, np.zeros(rhot.shape, bool), fl2, lat, lon, np.full(lat.shape, 90.0), c)
    assert np.isnan(o["ex_865"]) and np.isnan(o["bright5"]) and o["clear_km"] == 5 and np.isfinite(o["ex_865_any"])
    print("selftest passed")


# ── report ────────────────────────────────────────────────────────────────────

def boot_median(x: np.ndarray, wmo: np.ndarray, n: int = 2000) -> tuple:
    """Median and its 95 % range over the cycles, whole floats resampled."""
    ok = np.isfinite(x)
    x, wmo = x[ok], wmo[ok]
    g = [x[wmo == w] for w in np.unique(wmo)]
    rng = np.random.default_rng(3)
    b = [np.median(np.concatenate([g[k] for k in rng.integers(0, len(g), len(g))])) for _ in range(n)]
    return float(np.median(x)), *np.percentile(b, [2.5, 97.5]), len(x)


def rho_table(t: pd.DataFrame, rows, cols, pre: str = "") -> list[str]:
    """Spearman correlations as text, rows against columns."""
    L = [" " * 13 + " ".join(f"{c:>9s}" for c in cols)]
    for a in rows:
        v = []
        for b in cols:
            q = t[[pre + a, pre + b]].astype(float).dropna() if a != b else pd.DataFrame()
            v.append(f"{spearmanr(q.iloc[:, 0], q.iloc[:, 1])[0]:+9.2f}" if len(q) > 20 else f"{'-':>9s}")
        L.append(f"  {a:11s}" + " ".join(v))
    return L


def tables() -> tuple:
    """The measures joined with those of prompt 1, the pairs, and the profiles."""
    m = cf.load_measures()
    t = pd.read_csv(CSV).merge(m, on="matchup_id", how="left", suffixes=("", "_m"))
    with np.load(PROFILES) as z:
        z = dict(z)
    return t, pd.read_csv(PAIRS), z


def report():
    """Counts, distributions, correlations and the stacked profile."""
    t, p, z = tables()
    ids = cl.pair_ids()
    s = pd.read_csv(cl.STATUS).drop_duplicates("matchup_id", keep="last")
    s = s[s["matchup_id"].isin(ids["f"] | ids["new"])]
    L = ["THE CYCLES"]
    for k in ("f", "new"):
        n = sum(t["matchup_id"].isin(ids[k]))
        L.append(f"  {k} pairs: {len(ids[k])} cycles, {n} measured, "
                 f"{int((s[s['matchup_id'].isin(ids[k])]['ok'] == 0).sum())} failed")
    L.append(f"  in both: {len(ids['f'] & ids['new'])}; read {(s['mb_meta'] + s['mb_data']).sum() / 1e3:.1f} GB")
    has = t["ex_865"].notna()
    L += ["", f"THE CLEAR LEVEL: {int(has.sum())} of {len(t)} cycles; pixels, median "
          f"{t.loc[has, 'n_clear'].median():.0f} (5-95 % {t.loc[has, 'n_clear'].quantile(.05):.0f} to "
          f"{t.loc[has, 'n_clear'].quantile(.95):.0f})",
          "  km from cloud of the relaxed level: " + str(t["clear_km"].value_counts(dropna=False).sort_index(ascending=False).to_dict()),
          f"  cloud fraction within 50 km, median: {t.loc[has, 'cf50'].median():.2f} with a clear level, "
          f"{t.loc[~has, 'cf50'].median():.2f} without"]
    for k, g in p.groupby("set"):
        L.append(f"  pairs with the level in both cycles: {k} {int(g['d_ex_865'].notna().sum())} of {len(g)}; "
                 f"with the relaxed level {int(g['d_ex_865_any'].notna().sum())}")
    L.append("  its value, median (5-95 %): " + "; ".join(
        f"{b} {t[f'clr_{b}'].median():.4f} ({t[f'clr_{b}'].quantile(.05):.4f}-{t[f'clr_{b}'].quantile(.95):.4f})"
        for b in BANDS))
    L += ["", "DISTRIBUTIONS over the cycles: n, 5, 25, 50, 75, 95 %"]
    for c in (*PIXEL, *AROUND, *EXTRA):
        x = t[c].dropna()
        L.append(f"  {c:12s} {len(x):4d}  " + " ".join(f"{v:9.5f}" for v in x.quantile([.05, .25, .5, .75, .95])))
    L.append(f"  cycles with CLDICE inside the 5 x 5 box: {int((t['cloud5'] > 0).sum())} of {len(t)}")
    L += ["", "SPREAD OF THE DIFFERENCE IN A PAIR (sd; n)"]
    for k, g in p.groupby("set"):
        L.append(f"  {k:8s}" + "; ".join(f"{c} {g['d_' + c].std():.4f} ({g['d_' + c].notna().sum()})"
                                         for c in (*PIXEL, "bright5", "ex_865_any", "bright5_any")))
    L += ["", "GEOMETRY AND WATER VAPOUR: Spearman over the cycles"]
    L += rho_table(t, (*PIXEL, "bright2", "bright5", "wv"), ("back", "theta_v", "theta_s", "km_scan", "tqv", "wv"))
    L += ["", "PIXEL MEASURES AGAINST EACH OTHER, cycles"] + rho_table(t, PIXEL, PIXEL)
    L += ["", "THE TWO FAMILIES, cycles: pixel measures (rows) against the surrounding measures"]
    L += rho_table(t, PIXEL, AROUND)
    L += ["  ... and against the CLDICE measures of prompt 1"] + rho_table(t, PIXEL, FLAG)
    L += ["  surrounding measures against the CLDICE measures"] + rho_table(t, AROUND, FLAG)
    n = p[p["set"] == "new"]
    L += ["", f"THE SAME FOR THE DIFFERENCES OF THE {len(n)} NEW PAIRS (what prompt 7 uses)"]
    L += rho_table(n, PIXEL, AROUND, "d_") + rho_table(n, PIXEL, FLAG, "d_")
    L += ["  with the relaxed clear level"]
    L += rho_table(n, ("ex_865_any", "ex_1250_any", "ex_1620_any", "p1378", "sd865"),
                   ("bright2_any", "bright5_any", "bright10_any", "cf50", "cf_0_3", "cf_3_5", "cf_5_10", "adj5"), "d_")
    pr = np.abs([spearmanr(*n[[f"d_{a}", f"d_{b}"]].dropna().T.to_numpy())[0]
                 for a in PIXEL for b in ("bright2", "bright5", "bright10")])
    L.append(f"  |rho| of a pixel measure with bright2, 5, 10: median {np.median(pr):.2f}, largest {pr.max():.2f}")
    L += ["", "THE CLEAR-SKY PROFILE (1e-3 in rhot): median over the cycles with its 95 % range (floats "
          "resampled; n cycles), bins of km from cloud " + str(BINS)]
    w = t["wmo"].to_numpy()
    for u, kind in enumerate(KINDS):
        for h, side in enumerate(SIDES):
            for b, band in enumerate(PROFILE):
                v = [boot_median(1e3 * z["profile"][:, u, h, b, g], w) for g in range(len(BINS) - 1)]
                L.append(f"  {kind:4s} {side:10s} {band}: " + "  ".join(
                    f"{a:+.2f} ({lo:+.2f},{hi:+.2f}; {m})" for a, lo, hi, m in v))
    text = "\n".join(L)
    REPORT.write_text(text + "\n", encoding="utf-8")
    print(text, f"\n✓ {REPORT}")


# ── figure ────────────────────────────────────────────────────────────────────

COL = {"442": "#257de0", "555": "#00a07f", "670": "#f47230", "865": "#7a5195"}


def figure():
    """The profile, and one pixel measure against one surrounding measure."""
    t, p, z = tables()
    with plt.rc_context(frs.RC):
        fig, ax = plt.subplots(1, 3, figsize=(16.5, 5.2), constrained_layout=True)
        x, w = np.arange(len(BINS) - 1), t["wmo"].to_numpy()
        for a, (u, title) in zip(ax, enumerate(("minus the clear level", "minus a plane through the clear pixels"))):
            for n, (b, band) in enumerate(enumerate(PROFILE)):
                v = np.array([boot_median(1e3 * z["profile"][:, u, 0, b, g], w)[:3] for g in x])
                a.errorbar(x + .07 * (n - 1.5), v[:, 0], [v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt="o-",
                           color=COL[band], ms=7, mec="white", lw=2, label=f"{band} nm")
            a.axhline(0, color="0.5", lw=.8)
            a.set_xticks(x, [f"{i}-{j}" for i, j in zip(BINS, BINS[1:])])
            a.set(xlabel="distance to cloud (km)", ylabel=r"excess of $\rho_t$ of clear pixels ($10^{-3}$)")
            a.set_title(title, loc="left", fontsize=14)
        lim = [min(a.get_ylim()[0] for a in ax[:2]), max(a.get_ylim()[1] for a in ax[:2])]
        for a in ax[:2]:
            a.set_ylim(lim)
        ax[0].legend(frameon=False, fontsize=12)
        n = p[p["set"] == "new"]
        ax[2].plot(1e3 * n["d_bright5"], 1e3 * n["d_ex_865"], "o", color="#257de0", ms=6, mec="white", alpha=.8)
        ax[2].set_xscale("symlog", linthresh=1)
        ax[2].set_yscale("symlog", linthresh=1)
        ax[2].axhline(0, color="0.5", lw=.8)
        ax[2].axvline(0, color="0.5", lw=.8)
        ax[2].set(xlabel=r"brightness around it, difference ($10^{-3}$)",
                  ylabel=r"865 nm excess, difference ($10^{-3}$)")
        q = n[["d_bright5", "d_ex_865"]].dropna()
        ax[2].set_title(f"new pairs, n = {len(q)}, ρ = {spearmanr(*q.T.to_numpy())[0]:+.2f}", loc="left", fontsize=14)
        fig.savefig(FIG, dpi=170)
    print(f"✓ {FIG}")


def main(step: str = "all"):
    """Run one step, or all."""
    steps = {"selftest": selftest, "measure": build, "report": report, "figure": figure}
    for f in steps.values() if step == "all" else (steps[step],):
        f()


if __name__ == "__main__":
    main(*sys.argv[1:])
