"""
PACE against Aqua MODIS at the same matchup
(``papers/bbp/prompts/modis_compare.md``, Execution prompts 5 and on).

**The response functions** are those of ``l2gen``: ``HMODISA_RSRs.hdf`` of the
OCSSW tree (``share/modisa/cal/``), with 16 bands at 380–2199 nm. The file is
fetched from the OCSSW server and checked against the checksum of its manifest,
and read once with OCSSW's ``hdp`` (it is HDF4) into :data:`RSR_CSV`.

**The in-band part** of a band is the stretch about its peak where the response
is at least :data:`IN_BAND` of the peak. The rest is dropped.

**PACE at a MODIS band** is the mean of the PACE spectrum weighted by the
in-band response. PACE is interpolated linearly between its channels, so the
mean is a fixed set of weights on them (:func:`band_weights`). The response
below 400 nm, where our PACE spectra start, is dropped and the rest normalised.
The error uses the same weights on the Rrs uncertainty, which takes the
channels as fully correlated.

**The table** :data:`TABLE_CSV` has one row per matchup with a MODIS pixel. For
band ``b``: ``P_b``, ``Pe_b`` (PACE and its error), ``M_b``, ``Mmed_b``,
``Mstd_b`` (MODIS pixel, 3 × 3 median and scatter), ``D_b`` = P − M and ``Q_b``
= P / M. All Rrs in sr⁻¹. Quantities of MODIS start with ``m_``; ``back``,
``theta_s``, ``theta_v`` and ``dphi`` are those of PACE.

Usage:
    python modis_compare.py rsr      # fetch the response functions
    python modis_compare.py build    # write the table
    python modis_compare.py report   # the tables of prompt 5
    python modis_compare.py back     # prompt 6: D against PACE's back, and the figure
"""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from scipy.optimize import linprog

import fig_atmcorr as fa          # sibling module: PACE's aerosol products
import fig_offset as fo           # sibling module: the PACE spectra
import l2gen_humid as lh          # sibling module: Argo chlorophyll
import modis_match as mm          # sibling module: the MODIS pixels

# ── constants ─────────────────────────────────────────────────────────────────

RSR_DIR = mm.OUT_DIR / "rsr"
RSR_URL = "https://oceandata.sci.gsfc.nasa.gov/manifest/tags/initial/modisa/cal/HMODISA_RSRs.hdf"
RSR_SHA256 = "b17a31299e0bc167b8eb59b5ebfcc00f39b26bd06a5edb510081591fcbfee922"
RSR_CSV = RSR_DIR / "aqua_modis_rsr.csv"
#: The bands of the file, in order (nm).
RSR_BANDS = (412, 443, 469, 488, 531, 547, 555, 645, 667, 678, 748, 859, 869, 1240, 1640, 2130)
#: The in-band limit, as a fraction of the peak.
IN_BAND = 0.01
#: Range and gap (nm) of our PACE spectra.
WAVE_RANGE, WAVE_GAP = fo.frs.WAVE_RANGE, fo.frs.WAVE_GAP

BANDS = mm.BANDS
#: Land bands: in the table, not in the results (M25, M29).
LAND = (469, 555, 645)
OCEAN = tuple(b for b in BANDS if b not in LAND)

TABLE_CSV = mm.OUT_DIR / f"modis_compare_v{fa.PAB_VERSION}.csv"
SEED = fa.SEED

#: The five bands of the main result (nm).
BLUE = (412, 443, 488, 531, 547)
#: Near and far in PACE's ``back`` (deg), and the MODIS limit of the check.
NEAR_MAX, FAR_MIN, M_FAR_MIN = 20.0, 50.0, 40.0
#: Bins of ``back`` in the figure (deg).
BACK_EDGES = (0, 10, 20, 30, 40, 50, 60, 110)
N_BOOT = 4000
FIG_BACK = fa.DEFAULT_OUT_DIR / "fig_modis_back.png"


# ── response functions ────────────────────────────────────────────────────────

def fetch_rsr() -> None:
    """Download the response file if needed, verify it, and write :data:`RSR_CSV`."""
    hdf = RSR_DIR / RSR_URL.rsplit("/", 1)[1]
    if not hdf.exists():
        RSR_DIR.mkdir(parents=True, exist_ok=True)
        r = requests.get(RSR_URL, timeout=60)
        r.raise_for_status()
        hdf.write_bytes(r.content)
    if hashlib.sha256(hdf.read_bytes()).hexdigest() != RSR_SHA256:
        raise RuntimeError(f"{hdf}: not the file of the OCSSW manifest")
    hdp = Path(os.environ["OS_COLOR"]) / "ocssw" / "opt" / "bin" / "hdp"
    dump = lambda name: np.array(subprocess.run(
        [hdp, "dumpsds", "-n", name, "-d", str(hdf)], check=True, capture_output=True,
        text=True).stdout.split(), float)
    wave = dump("wavelength")
    rsr = dump("RSR").reshape(len(RSR_BANDS), len(wave))
    df = pd.DataFrame(rsr.T, columns=[str(b) for b in RSR_BANDS])
    df.insert(0, "wavelength", wave)
    df.to_csv(RSR_CSV, index=False)
    print(f"✓ {RSR_CSV}")


def in_band(band: int) -> tuple[np.ndarray, np.ndarray]:
    """Wavelengths (nm) and response of the in-band part of a band."""
    t = pd.read_csv(RSR_CSV)
    w, r = t["wavelength"].to_numpy(), t[str(band)].to_numpy()
    k = int(np.argmax(np.where(np.abs(w - band) < 30, r, -1)))
    ok = r >= IN_BAND * r[k]
    lo = k - int(np.argmin(ok[k::-1])) + 1      # first step out of band on each side
    hi = k + int(np.argmin(ok[k:]))
    return w[lo:hi], r[lo:hi]


def band_weights(wave: np.ndarray, band: int) -> tuple[np.ndarray, dict]:
    """Weights on the PACE channels ``wave`` of the mean over a MODIS band.

    Returns:
        ``(weights, info)``: the weights sum to 1; ``info`` has the in-band
        limits, the centre, and the percent of the response below the range of
        ``wave`` (dropped) and inside its gap (interpolated).
    """
    w, r = in_band(band)
    use = (w >= WAVE_RANGE[0]) & (w <= WAVE_RANGE[1])
    gap = (w > WAVE_GAP[0]) & (w < WAVE_GAP[1])
    info = {"band": band, "from": w[0], "to": w[-1], "centre": (w * r).sum() / r.sum(),
            "centre_used": (w * r)[use].sum() / r[use].sum(),
            "outside %": 100 * r[~use].sum() / r.sum(), "gap %": 100 * r[gap].sum() / r.sum()}
    if gap.any():
        raise RuntimeError(f"band {band} falls on the gap of the PACE spectra")
    w, r = w[use], r[use] / r[use].sum()
    # Each response sample is shared between the two PACE channels around it.
    out = np.zeros(len(wave))
    hi = np.clip(np.searchsorted(wave, w), 1, len(wave) - 1)
    f = (w - wave[hi - 1]) / (wave[hi] - wave[hi - 1])
    np.add.at(out, hi, r * f)
    np.add.at(out, hi - 1, r * (1 - f))
    return out, info


# ── table ─────────────────────────────────────────────────────────────────────

def build() -> pd.DataFrame:
    """Write :data:`TABLE_CSV` (see the module doc)."""
    df, spec = fo.load_table()
    pos = pd.Series(np.arange(len(df)), index=spec["matchup_id"])
    px = pd.read_csv(mm.PIXELS_CSV)
    px = px[px["stage"] == "ok"].reset_index(drop=True)
    row = pos[px["matchup_id"]].to_numpy()

    t = px[["matchup_id"]].copy()
    # the matchup, Argo, and PACE's geometry and aerosol
    s = mm.load_sample()[["matchup_id", "wmo", "cycle", "pace_time", "year", "bgroup"]]
    aer = fa.load_aerosol()[["matchup_id", "back", "theta_s", "theta_v", "dphi", "airmass",
                             "bbp_argo", "ratio", "rrs_cont", "aot_865", "angstrom",
                             "l2_flags"]].rename(columns={"ratio": "R"})
    chl = lh.load()[["matchup_id", "chla"]]
    for o in (s, aer, chl):
        t = t.merge(o, on="matchup_id", how="left", validate="1:1")
    # MODIS besides Rrs
    t = t.join(px[[*mm.GEOM_COLS, "dt_float_h", "dt_pace_h", "d_float_km", "d_pace_km",
                   "n_box", "aot_869"]])
    for c, new in (("angstrom", "m_angstrom"), ("chlor_a", "m_chlor_a"), ("nflh", "m_nflh"),
                   ("l2_flags", "m_l2_flags")):
        t[new] = px[c].astype("int64") if c == "l2_flags" else px[c]
    # Rrs, collected first: adding 80 columns one by one is slow and warns
    c = {}
    for b in BANDS:
        w, _ = band_weights(spec["wave"], b)
        c[f"P_{b}"] = spec["rrs"][row] @ w
        c[f"Pe_{b}"] = spec["sigma"][row] @ w
        near = int(np.argmin(np.abs(spec["wave"] - b)))
        c[f"Pnear_{b}"] = spec["rrs"][row, near]
        c[f"M_{b}"], c[f"Mmed_{b}"], c[f"Mstd_{b}"] = (px[f"Rrs_{b}{e}"]
                                                       for e in ("", "_med", "_std"))
        c[f"D_{b}"] = c[f"P_{b}"] - c[f"M_{b}"]
        c[f"Q_{b}"] = c[f"P_{b}"] / c[f"M_{b}"]
    t = pd.concat([t, pd.DataFrame(c)], axis=1)
    must = [k for k in t if k != "chla" and not k.startswith("Mstd_")]
    if t[must].isna().any(axis=None):
        raise RuntimeError(f"missing values in {[k for k in must if t[k].isna().any()]}")
    t.to_csv(TABLE_CSV, index=False)
    print(f"✓ {TABLE_CSV}: {len(t)} matchups, {t['wmo'].nunique()} floats, {t.shape[1]} columns")
    return t


def load() -> pd.DataFrame:
    """The table, with ``pace_time`` parsed."""
    t = pd.read_csv(TABLE_CSV)
    t["pace_time"] = pd.to_datetime(t["pace_time"], format="mixed", utc=True)
    px = pd.read_csv(mm.PIXELS_CSV)[["matchup_id", "pixel"]]
    return t.merge(px, on="matchup_id", validate="1:1")


# ── report ────────────────────────────────────────────────────────────────────

def med_range(x, rng) -> tuple[float, float, float]:
    """Median and its bootstrap 16-84 % range."""
    x = np.asarray(x, float)
    return (np.median(x), *np.percentile(fo._boot_median(x, rng), [16, 84]))


def report() -> str:
    """The tables of prompt 5."""
    _, spec = fo.load_table()
    t = load()
    rng = np.random.default_rng(SEED)
    L = ["In-band response (nm) and the part outside our PACE spectra",
         pd.DataFrame([band_weights(spec["wave"], b)[1] for b in BANDS]).round(2)
         .to_string(index=False)]

    rows = []
    for b in BANDS:
        d = t[f"P_{b}"] - t[f"Pnear_{b}"]
        rows.append({"band": b, "PACE channel": spec["wave"][np.argmin(np.abs(spec["wave"] - b))],
                     "diff 1e-5": d.median() * 1e5,
                     "p16": d.quantile(.16) * 1e5, "p84": d.quantile(.84) * 1e5,
                     "diff %": 100 * (d / t[f"Pnear_{b}"]).median()})
    L += ["", "PACE: band average minus nearest channel (median over matchups)",
          pd.DataFrame(rows).round(2).to_string(index=False)]

    rows = []
    for b in BANDS:
        D, Q = t[f"D_{b}"], t[f"Q_{b}"]
        m, lo, hi = med_range(D * 1e5, rng)
        q, qlo, qhi = med_range(Q, rng)
        rows.append({"band": f"{b}{'*' if b in LAND else ''}",
                     "PACE": t[f"P_{b}"].median() * 1e5, "MODIS": t[f"M_{b}"].median() * 1e5,
                     "D": m, "D16": lo, "D84": hi,
                     "p16 of D": D.quantile(.16) * 1e5, "p84 of D": D.quantile(.84) * 1e5,
                     "ratio": q, "r16": qlo, "r84": qhi,
                     "PACE err": t[f"Pe_{b}"].median() * 1e5,
                     "M<=0": int((t[f"M_{b}"] <= 0).sum())})
    L += ["", f"PACE - MODIS over all {len(t)} matchups (1e-5 sr-1; * land band)",
          pd.DataFrame(rows).set_index("band").round(
              {k: 1 for k in ("PACE", "MODIS", "D", "D16", "D84", "p16 of D", "p84 of D",
                              "PACE err")} | {k: 3 for k in ("ratio", "r16", "r84")}).to_string()]
    L.append(f"without Argo chlorophyll: {int(t['chla'].isna().sum())}")
    return "\n".join(L)


# ── near against far (prompt 6) ───────────────────────────────────────────────

def _q(x) -> dict:
    """16-84 % and 95 % ranges of bootstrap values."""
    lo2, lo, hi, hi2 = np.nanpercentile(x, [2.5, 16, 84, 97.5])
    return {"lo": lo, "hi": hi, "lo95": lo2, "hi95": hi2}


def offsets_pooled(t: pd.DataFrame, bands=BLUE, cluster: bool = False, rng=None) -> dict:
    """Near and far medians of D, P and M over all matchups, with one bootstrap.

    D, P and M are resampled together, so that ΔD and PACE's offset can be
    compared: the water is the same in both.

    Args:
        t: The table; ``back`` and :data:`NEAR_MAX`, :data:`FAR_MIN` set the groups.
        cluster: Resample floats in place of matchups.

    Returns:
        ``{band: {name: (value, boot)}}`` for ``Dnear, Dfar, dD, dP, dM``
        (10⁻⁵ sr⁻¹) and ``seen`` = 1 − ΔD / PACE's offset.
    """
    rng = rng or np.random.default_rng(SEED)
    t = t[(t["back"] < NEAR_MAX) | (t["back"] > FAR_MIN)]
    near = (t["back"] < NEAR_MAX).to_numpy()
    cols = [f"{k}_{b}" for b in bands for k in "DPM"]
    v = t[cols].to_numpy() * 1e5

    def groups():
        """Row numbers of one resample of (near, far)."""
        if cluster:
            ids = [g for g in t.groupby("wmo").indices.values()]
            i = np.concatenate([ids[k] for k in rng.integers(0, len(ids), len(ids))])
            return i[near[i]], i[~near[i]]
        a, b = np.flatnonzero(near), np.flatnonzero(~near)
        return rng.choice(a, len(a)), rng.choice(b, len(b))

    med = lambda a, b: np.stack([np.median(v[a], 0), np.median(v[b], 0)])
    obs = med(np.flatnonzero(near), np.flatnonzero(~near))
    n = N_BOOT if not cluster else N_BOOT // 4
    boot = np.stack([med(*groups()) for _ in range(n)])
    return _collect(obs, boot, bands)


def _collect(obs, boot, bands) -> dict:
    """The named quantities from (near, far) medians; see :func:`offsets_pooled`."""
    out = {}
    for k, b in enumerate(bands):
        d, p, m = 3 * k, 3 * k + 1, 3 * k + 2
        q = lambda f: (f(obs), f(np.moveaxis(boot, 0, -1)))
        out[b] = {"Dnear": q(lambda x: x[0, d]), "Dfar": q(lambda x: x[1, d]),
                  "dD": q(lambda x: x[0, d] - x[1, d]), "dP": q(lambda x: x[0, p] - x[1, p]),
                  "dM": q(lambda x: x[0, m] - x[1, m]),
                  "seen": q(lambda x: 1 - (x[0, d] - x[1, d]) / (x[0, p] - x[1, p]))}
    return out


def offsets_float(t: pd.DataFrame, bands=BLUE, n_min: int = 3, rng=None) -> tuple[dict, int]:
    """As :func:`offsets_pooled`, within floats: the median over floats of the
    float's median near and far; floats with ``n_min`` in each are used and
    resampled. ``Dnear`` and ``Dfar`` are medians over the same floats.

    Returns:
        ``(offsets, number of floats)``. ΔD, PACE's and MODIS's offsets are
        medians over floats of the differences.
    """
    rng = rng or np.random.default_rng(SEED)
    cols = [f"{k}_{b}" for b in bands for k in "DPM"]
    rows = []
    for _, g in t.groupby("wmo"):
        a, b = g[g["back"] < NEAR_MAX], g[g["back"] > FAR_MIN]
        if len(a) >= n_min and len(b) >= n_min:
            rows.append([a[cols].median(), b[cols].median()])
    v = np.array(rows, float) * 1e5                       # float, near/far, column
    f = np.concatenate([v, (v[:, :1] - v[:, 1:])], 1)     # third row: near - far
    idx = rng.integers(0, len(f), (N_BOOT, len(f)))
    obs, boot = np.median(f, 0), np.median(f[idx], 1)
    out = {}
    for k, b in enumerate(bands):
        d, p, m = 3 * k, 3 * k + 1, 3 * k + 2
        q = lambda i, j: (obs[i, j], boot[:, i, j])
        out[b] = {"Dnear": q(0, d), "Dfar": q(1, d), "dD": q(2, d), "dP": q(2, p),
                  "dM": q(2, m), "seen": (1 - obs[2, d] / obs[2, p],
                                          1 - boot[:, 2, d] / boot[:, 2, p])}
    return out, len(f)


def case(o: dict) -> str:
    """Which case of prompt 6 holds at a band, on the 95 % ranges."""
    diff = _q(o["dD"][1] - o["dP"][1])
    d, p = _q(o["dD"][1]), _q(o["dP"][1])
    same, zero = diff["lo95"] <= 0 <= diff["hi95"], d["lo95"] <= 0 <= d["hi95"]
    if p["lo95"] <= 0 <= p["hi95"]:
        return "PACE offset not seen"
    return {(True, False): "1: PACE only", (False, True): "2: MODIS sees it",
            (True, True): "cannot tell", (False, False): "3: in part"}[same, zero]


def offset_table(o: dict) -> pd.DataFrame:
    """One row per band, values with 16-84 % ranges as text, and the case."""
    f = lambda v, dec=1: (f"{v[0]:.{dec}f} ({_q(v[1])['lo']:.{dec}f}, {_q(v[1])['hi']:.{dec}f})")
    return pd.DataFrame([{"band": b, "D near": f(x["Dnear"]), "D far": f(x["Dfar"]),
                          "dD": f(x["dD"]), "PACE offset": f(x["dP"]), "MODIS offset": f(x["dM"]),
                          "seen by MODIS": f(x["seen"], 2), "case": case(x)}
                         for b, x in o.items()])


def median_fit(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Coefficients of the median (least absolute deviation) regression y = X c."""
    n, k = X.shape
    r = linprog(np.r_[np.zeros(k), np.ones(2 * n)], A_eq=np.c_[X, np.eye(n), -np.eye(n)],
                b_eq=y, bounds=[(None, None)] * k + [(0, None)] * (2 * n), method="highs")
    return r.x[:k]


def fit_both(t: pd.DataFrame, bands=BLUE, n_boot: int = 120) -> pd.DataFrame:
    """D on the geometry of both sensors at once (E4).

    Median regression of D on five terms: a constant (both sensors far), PACE
    near, PACE between, MODIS near, MODIS between. ``pace`` is the part of D
    that goes with PACE near; ``modis`` is minus the coefficient of MODIS near,
    so it is the offset of MODIS near its own backscatter. All matchups.
    """
    rng = np.random.default_rng(SEED)
    col = lambda b: [b < NEAR_MAX, (b >= NEAR_MAX) & (b <= FAR_MIN)]
    X = np.stack([np.ones(len(t)), *col(t["back"]), *col(t["m_back"])], -1).astype(float)
    rows = []
    for b in bands:
        y = t[f"D_{b}"].to_numpy() * 1e5
        c = median_fit(X, y)
        i = rng.integers(0, len(y), (n_boot, len(y)))
        boot = np.array([median_fit(X[k], y[k]) for k in i])
        row = {"band": b}
        for name, j, sgn in (("both far", 0, 1), ("pace", 1, 1), ("modis", 3, -1)):
            q = _q(sgn * boot[:, j])
            row[name] = f"{sgn * c[j]:.1f} ({q['lo']:.1f}, {q['hi']:.1f})"
            row[f"{name} 95"] = f"{q['lo95']:.0f}, {q['hi95']:.0f}"
        rows.append(row)
    return pd.DataFrame(rows)


def _within(u: pd.DataFrame, cols: list, water: bool) -> np.ndarray:
    """Coefficient of PACE near in a linear fit within floats (``fl``), per column."""
    near = (u["back"] < NEAR_MAX).to_numpy()
    mid = ((u["back"] >= NEAR_MAX) & (u["back"] <= FAR_MIN)).to_numpy()
    x = [near, mid] + ([np.log10(u["chla"].clip(1e-3)), np.log10(u["bbp_argo"])] if water else [])
    x, y, f = np.column_stack(x).astype(float), u[cols].to_numpy() * 1e5, u["fl"].to_numpy()
    n = np.bincount(f)
    # Subtract the mean of each float: only differences within a float count.
    dm = lambda a: a - np.stack([np.bincount(f, a[:, j]) for j in range(a.shape[1])], 1)[f] / n[f, None]
    return np.linalg.lstsq(dm(x), dm(y), rcond=None)[0][0]


def split_within(t: pd.DataFrame, bands=BLUE, water: bool = True, n_boot: int = 400) -> pd.DataFrame:
    """PACE's offset split into a PACE − MODIS part and a MODIS part, within floats.

    Least squares of P, D and M on PACE near and PACE between (against far),
    with a constant per float and, with ``water``, log Argo chlorophyll and log
    Argo bbp(700). The fit is linear, so P = D + M holds for the coefficients.
    Floats with two matchups or more; floats are resampled.
    """
    rng = np.random.default_rng(SEED)
    u = t[t.groupby("wmo")["wmo"].transform("size") > 1].copy()
    u["fl"] = u.groupby("wmo").ngroup()
    cols = [f"{k}_{b}" for b in bands for k in "PDM"]
    obs = _within(u, cols, water)
    ids = list(u.groupby("fl").indices.values())
    boot = []
    for _ in range(n_boot):
        k = rng.integers(0, len(ids), len(ids))
        v = u.iloc[np.concatenate([ids[i] for i in k])].copy()
        v["fl"] = np.repeat(np.arange(len(k)), [len(ids[i]) for i in k])
        boot.append(_within(v, cols, water))
    boot = np.array(boot)
    rows = []
    for k, b in enumerate(bands):
        row = {"band": b}
        for j, name in enumerate(("PACE offset", "PACE - MODIS", "MODIS")):
            q = _q(boot[:, 3 * k + j])
            row[name] = f"{obs[3 * k + j]:.0f} ({q['lo']:.0f}, {q['hi']:.0f})"
        q = _q(boot[:, 3 * k + 2] / boot[:, 3 * k])
        row["seen by MODIS"] = f"{obs[3 * k + 2] / obs[3 * k]:.2f} ({q['lo']:.2f}, {q['hi']:.2f})"
        row["seen 95"] = f"{q['lo95']:.2f}, {q['hi95']:.2f}"
        rows.append(row)
    print(f"within floats: {len(u)} matchups, {len(ids)} floats")
    return pd.DataFrame(rows)


def by_scan(t: pd.DataFrame) -> pd.DataFrame:
    """ΔD in groups of MODIS ``back`` and of the pixel in the MODIS scan."""
    mb, px = t["m_back"], t["pixel"]
    rows = []
    for name, sel in (("MODIS back < 20", mb < 20), ("20-40", (mb >= 20) & (mb <= 40)),
                      ("> 40", mb > 40), ("pixel < 450", px < 450),
                      ("450-900", (px >= 450) & (px < 900)), (">= 900", px >= 900)):
        u = t[sel]
        near = u["back"] < NEAR_MAX
        o = offsets_pooled(u)
        rows.append({"group": name, "near": near.sum(), "far": (u["back"] > FAR_MIN).sum(),
                     "back of near": round(u.loc[near, "back"].median(), 1),
                     **{str(b): f"{x['dD'][0]:.0f} ({_q(x['dD'][1])['lo']:.0f}, "
                                f"{_q(x['dD'][1])['hi']:.0f})" for b, x in o.items()}})
    # near matchups in one range of back, so that both groups are equally close
    for name, sel in (("10-20, MODIS <= 40", mb <= 40), ("10-20, MODIS > 40", mb > 40)):
        u = t[sel & ((t["back"] > FAR_MIN) | t["back"].between(10, NEAR_MAX, "left"))]
        near = u["back"] < NEAR_MAX
        o = offsets_pooled(u)
        rows.append({"group": name, "near": near.sum(), "far": (~near).sum(),
                     "back of near": round(u.loc[near, "back"].median(), 1),
                     **{str(b): f"{x['dD'][0]:.0f} ({_q(x['dD'][1])['lo']:.0f}, "
                                f"{_q(x['dD'][1])['hi']:.0f})" for b, x in o.items()}})
    return pd.DataFrame(rows)


def index_of(o: dict, key: str) -> str:
    """Power-law index of a quantity over the bands of ``o``."""
    w = np.array(list(o), float)
    y = np.array([o[b][key][0] for b in o])
    s = np.array([(_q(o[b][key][1])["hi"] - _q(o[b][key][1])["lo"]) / 2 for b in o])
    try:
        r = fo.power_law(w, y, s, np.ones(len(w), bool))
    except RuntimeError as e:
        return f"no fit ({e})"
    # The bands are not independent, so the range is taken from the bootstrap.
    boot = []
    for k in range(300):
        try:
            boot.append(fo.power_law(w, np.array([o[b][key][1][k] for b in o]), s,
                                     np.ones(len(w), bool))["weighted"])
        except RuntimeError:
            pass
    lo, hi = np.percentile(boot, [16, 84])
    return f"{r['weighted']:.1f} (bootstrap {lo:.1f}, {hi:.1f}; {len(boot)} of 300 fits)"


def back_report() -> str:
    """The tables of prompt 6; also draws :data:`FIG_BACK`."""
    t = load()
    near, far = t["back"] < NEAR_MAX, t["back"] > FAR_MIN
    L = [f"near {near.sum()}, far {far.sum()}   (1e-5 sr-1; 16-84 % ranges)"]
    pooled = offsets_pooled(t)
    L += ["", "Pooled", offset_table(pooled).to_string(index=False)]
    cl = offsets_pooled(t, cluster=True)
    L += ["", "Pooled, floats resampled: 16-84 % of dD, of the PACE offset; case"]
    L += [f"  {b}: {_q(x['dD'][1])['lo']:.1f}, {_q(x['dD'][1])['hi']:.1f};  "
          f"{_q(x['dP'][1])['lo']:.1f}, {_q(x['dP'][1])['hi']:.1f};  {case(x)}"
          for b, x in cl.items()]
    for n_min in (3, 1):
        o, n = offsets_float(t, n_min=n_min)
        L += ["", f"Per float, at least {n_min} near and {n_min} far: {n} floats",
              offset_table(o).to_string(index=False)]
        if n_min == 1:
            within = o
    m = t[t["m_back"] > M_FAR_MIN]
    mo = offsets_pooled(m)
    L += ["", f"MODIS back > {M_FAR_MIN:.0f}: near {(m['back'] < NEAR_MAX).sum()}, "
          f"far {(m['back'] > FAR_MIN).sum()}", offset_table(mo).to_string(index=False)]
    L += ["", "Both angles at once, all matchups (95 % range beside)",
          fit_both(t).to_string(index=False)]
    for water in (False, True):
        L += ["", f"PACE's offset split within floats, "
              f"{'at equal Argo chlorophyll and bbp' if water else 'no water terms'}",
              split_within(t, water=water).to_string(index=False)]
    g = pd.cut(t["back"], [0, NEAR_MAX, FAR_MIN, 180], labels=["near", "between", "far"], right=False)
    L += ["", "The water of the groups (medians)",
          t.groupby(g, observed=True)[["chla", "bbp_argo", "theta_s", "m_theta_s", "m_back"]]
          .median().to_string(),
          "", "dD by the geometry of MODIS", by_scan(t).to_string(index=False),
          "", "D of all matchups by pixel of the MODIS scan (medians)",
          (t.groupby(pd.cut(t["pixel"], range(0, 1500, 150), right=False), observed=True)
           [[f"D_{b}" for b in BLUE]].median() * 1e5).round(0).to_string()]
    L += ["", "The absolute level, near and far matchups: D / MODIS of the medians (%)"]
    L += [f"  near {b}: {100 * t.loc[near, f'D_{b}'].median() / t.loc[near, f'M_{b}'].median():.1f}"
          for b in BLUE]
    rng = np.random.default_rng(SEED)
    rows = []
    for b in BLUE:
        f = t[far]
        pc = 100 * f[f"D_{b}"] / f[f"M_{b}"]
        lev = 100 * f[f"D_{b}"].median() / f[f"M_{b}"].median()
        q = med_range(pc, rng)
        rows.append({"band": b, "D far": f[f"D_{b}"].median() * 1e5, "MODIS": f[f"M_{b}"].median() * 1e5,
                     "D/M of medians %": lev, "median D/M %": q[0], "p16": q[1], "p84": q[2],
                     "scatter of D": (f[f"D_{b}"].quantile(.84) - f[f"D_{b}"].quantile(.16)) / 2e-5,
                     "3x3 scatter": f[f"Mstd_{b}"].median() * 1e5,
                     "PACE error": f[f"Pe_{b}"].median() * 1e5})
    L.append(pd.DataFrame(rows).round(1).to_string(index=False))
    L += ["", "Power-law index, 412-547 nm (five bands)"]
    for name, o in (("pooled", pooled), ("within floats, >= 1 and 1", within),
                    ("MODIS far", mo)):
        for key in ("dD", "dP", "Dfar"):
            L.append(f"  {name:26s} {key:5s} {index_of(o, key)}")
    figure_back(t, pooled, within)
    return "\n".join(L + [f"✓ {FIG_BACK}"])


def figure_back(t: pd.DataFrame, pooled: dict, within: dict) -> None:
    """D against PACE ``back`` at the five bands, and the spectrum of the offsets."""
    blue, orange, green, grey = "#2a78d6", "#eb6834", "#1baf7a", "#898781"
    fig, axs = plt.subplots(2, 3, figsize=(13, 7.6))
    for ax, b in zip(axs.flat, BLUE):
        y = t[f"D_{b}"] * 1e5
        ax.plot(t["back"], y, ".", color=grey, ms=3, alpha=0.45, mew=0, zorder=1)
        for sel, col, lab, dx in ((np.ones(len(t), bool), blue, "all", -0.7),
                                  (t["m_back"] > M_FAR_MIN, orange,
                                   f"MODIS back > {M_FAR_MIN:.0f}°", 0.7)):
            r = fo.frs.binned_boot(t["back"][sel], y[sel], BACK_EDGES).dropna()
            x = [t["back"][sel & (t["back"] >= lo) & (t["back"] < hi)].median()
                 for lo, hi in zip(r["lo"], r["hi"])]
            ax.errorbar(np.array(x) + dx, r["med"], [r["med"] - r["b16"], r["b84"] - r["med"]],
                        fmt="o-", color=col, ms=5, lw=1.6, label=lab, zorder=3)
        ax.axhline(0, color="k", lw=0.8)
        for x in (NEAR_MAX, FAR_MIN):
            ax.axvline(x, color=grey, lw=0.8, ls=":")
        lim = np.percentile(np.abs(y), 90)
        ax.set(title=f"{b} nm", xlim=(0, 80), ylim=(-lim, lim), xlabel="PACE back (deg)",
               ylabel=r"PACE − MODIS ($10^{-5}$ sr$^{-1}$)")
    axs[0, 0].legend(frameon=False, fontsize=9, loc="lower left")
    ax = axs[1, 2]
    w = np.array(BLUE, float)
    for o, key, col, mk, lab, dx in (
            (pooled, "dP", orange, "s-", "PACE, near − far", -2),
            (pooled, "dD", blue, "o-", "PACE − MODIS, near − far", 0),
            (within, "dP", orange, "s:", "PACE, near − far, within floats", -3),
            (within, "dD", blue, "o:", "PACE − MODIS, near − far, within floats", 1),
            (pooled, "Dfar", green, "^-", "PACE − MODIS, far", 2)):
        y = np.array([o[b][key][0] for b in BLUE])
        r = [_q(o[b][key][1]) for b in BLUE]
        ax.errorbar(w + dx, y, [y - [q["lo"] for q in r], [q["hi"] for q in r] - y], fmt=mk,
                    color=col, ms=5, lw=1.4, label=lab,
                    mfc="white" if ":" in mk else col)
    ax.axhline(0, color="k", lw=0.8)
    ax.set(title="Spectrum", xlabel="Wavelength (nm)", ylabel=r"$10^{-5}$ sr$^{-1}$")
    ax.set_ylim(-40, 290)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    for ax in axs.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG_BACK, dpi=200)
    plt.close(fig)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Run one sub-command (see the module doc)."""
    ap = argparse.ArgumentParser(description="PACE against Aqua MODIS")
    ap.add_argument("step", choices=("rsr", "build", "report", "back"))
    step = ap.parse_args().step
    if step == "rsr":
        fetch_rsr()
    elif step == "build":
        build()
    elif step == "report":
        print(report())
    else:
        print(back_report())


if __name__ == "__main__":
    main()
