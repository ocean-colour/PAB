"""
Scan-position dependence of the PACE red excess
(``papers/bbp/prompts/red_excess.md``, Prompts/Scan figures).

Q&A/Prep entries 1 and 2 found that PACE bbp(700) / Argo bbp(700), the fitted
bbp slope β and the observed red Rrs all depend on the cross-track pixel
``iy`` (0-1271) of the matchup. This module builds a per-matchup table with
the fitted pixel's geometry and the observed spectrum, and makes the scan
figures from it.

Table (cached under ``$PAB_DATA_DIR/scrutinize/``): the Matchup Sample less
the collapsed fits (:func:`fig_red_excess.load_sample`), joined to

* the pixel that was fitted (``fits.pixel_id`` -> ``matchup_pixels``):
  ``ix, iy, theta_s, theta_v, dphi``;
* the granule: ``time_start, cloud_cover``;
* the observed spectrum from the fit's chain NPZ: ``Rrs`` and
  ``sqrt(varRrs)`` (kept in a separate NPZ; no forward model is run);

and the derived columns ``ratio`` (PACE / Argo bbp(700)), ``rrs442``,
``rrs555`` (nearest band), ``rrs_red`` (mean over 620-680 nm), ``back`` (angle
of the view from the anti-solar direction) and ``glint`` (angle from the
specular direction). In ``pab.db`` ``dphi`` is sensor minus solar azimuth
(``pab/pace/l1b.py``), so ``dphi`` = 0 is the anti-solar side.

Figure 1 (``papers/bbp/figs/fig_red_scan.png``): ``ratio``, β and
``rrs_red``/``rrs555`` against ``iy`` for Argo bbp(700) of 3-8e-4 m^-1, with
binned medians and 16-84 % ranges in bins of 100 pixels.

Figure 2 (``papers/bbp/figs/fig_red_scan_spec.png``): median observed Rrs per
scan zone, and the mid-swath and high-edge medians over the low-edge one,
pooled and per float.

Figure 3 (``papers/bbp/figs/fig_red_scan_gas.png``): the figure 2 ratio
against the OCI gas absorption of the ``l2gen`` gas table, and, per matchup,
the depth of the O₂-γ, H₂O and O₂-B bands in absolute Rrs (band minus a
straight-line continuum) against the air-mass factor
M = 1/cosθs + 1/cosθv, per zone.

Usage:
    python papers/bbp/Analysis/py/fig_red_scan.py <n>      # figure n (default 1)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import spearmanr

from pab.config import DATA_DIR
from pab.fit import artifacts
from pab.viz import data as vdata

import fig_beta_bbp as fbb     # sibling module: defaults and axis styling
import fig_red_excess as fre   # sibling module: the Matchup Sample

# ── defaults ──────────────────────────────────────────────────────────────────

DEFAULT_DB = fbb.DEFAULT_DB
PAB_VERSION = fbb.PAB_VERSION
DEFAULT_OUT_DIR = fbb.DEFAULT_OUT_DIR

#: Expected common wavelength grid of the L2 AOP spectra (Q&A/Prep 1):
#: 136 bands, 400-699 nm, with a gap between 588 and 613 nm.
N_BANDS = 136
WAVE_RANGE = (400.0, 699.0)
WAVE_GAP = (588.0, 613.0)

#: Red window (nm, inclusive), as in fig_red_excess (O₂-B band left out).
RED_WINDOW = fre.RED_WINDOW

#: Argo bbp(700) range of the figures, m^-1 (oligotrophic; Q&A/Prep 1).
BBP_ARGO_RANGE = (3e-4, 8e-4)

#: Cross-track bins of figure 1 (pixels), and the coarser check bins.
IY_MAX = 1272
IY_BIN = 100
CHECK_EDGES = (0, 200, 400, 600, 800, 1000, IY_MAX)

#: Scan zones of figures 2-4 (left-closed ``iy`` ranges) and their colours.
ZONES = {
    "low edge": (0, 300),
    "mid-swath": (500, 1000),
    "high edge": (1000, IY_MAX),
}
ZONE_COLORS = {"low edge": "C0", "mid-swath": "C3", "high edge": "C2"}

#: Figure 2: bootstrap resamples, RNG seed, minimum matchups per zone for a
#: float to enter the per-float ratio, and the bands reported in the Q&A.
N_BOOT = 1000
SEED = 1
N_PER_FLOAT_ZONE = 3
REPORT_WAVES = (442, 490, 555, 615, 640, 660, 680, 698)

#: Figure 3: the gas transmittance table l2gen uses for OCI
#: (``gas_transmittance_file`` in ``share/oci/msl12_defaults.par``).
OS_COLOR = Path(os.environ.get("OS_COLOR",
                               "/Users/xavier/Projects/Oceanography/data/Color"))
GAS_FILE = OS_COLOR / "ocssw" / "share" / "oci" / "oci_gas_transmittance_v4.3.nc"

#: Fixed atmosphere for the 1 − T overlay: H₂O model and column (cm), and the
#: ozone column (atm-cm) used with ``k_oz`` (per atm-cm; see :func:`gas_absorption`).
WV_MODEL = "MidLatSummer"
WV_CM = 2.0
O3_ATMCM = 0.3

#: Absorption bands of figure 3: name -> (gas whose 1 − T defines the band,
#: search range in nm). The band is the bands in the search range where that
#: gas's 1 − T exceeds BAND_THRESH; the continuum is the bands within
#: CONT_WIDTH nm on each side where O₂, H₂O and O₄ all absorb less than
#: CONT_THRESH. O₃ is left out of the continuum test: its Chappuis band is
#: smooth, absorbs ~10 % over all of 500-680 nm at the median M, and a
#: straight-line continuum removes it.
GAS_BANDS = {
    "O₂-γ": ("O2", (620.0, 637.0)),
    "H₂O": ("H2O", (638.0, 666.0)),
    "O₂-B": ("O2", (680.0, 699.5)),
}
BAND_THRESH = 0.01
CONT_THRESH = 0.005
CONT_WIDTH = 10.0
#: When a band has continuum on one side only (O₂-B at the 699 nm end of the
#: grid), that side's window is widened to this many nm so the line has a slope.
CONT_WIDTH_ONE_SIDED = 25.0
CONT_GASES = ("O2", "H2O", "O4")
GAS_COLORS = {"O2": "C4", "H2O": "C9", "O4": "C1", "O3": "C5"}

#: Air-mass bins of figure 3 (left-closed). Chosen from the sample so that
#: every bin holds >= N_MIN_BIN matchups in at least two zones.
AIRMASS_EDGES = (2.0, 2.25, 2.5, 2.75, 3.0, 3.5)
N_MIN_BIN = 20

#: Figure 4: bins of the angle from anti-solar (deg) and of θ_s (deg; the
#: mid-swath column). Bins with fewer than N_MIN_BIN matchups are skipped.
BACK_EDGES = (0, 10, 20, 30, 40, 50, 60, 70, 80)
THETA_S_EDGES = (0, 20, 30, 40, 50, 90)

#: Figure 5: the repeat float of Q&A/Prep 2, its labelled cycles (the
#: day-apart mid-swath / edge pairs) and the iy ranges of its check medians.
FLOAT_WMO = 3902641
FLOAT_CYCLES = (32, 33, 40, 41, 15, 16, 43, 44)
FLOAT_CHECK_EDGES = (0, 300, 500, 1000, IY_MAX)

#: Cache of the table and the spectra. The version and window are in the
#: names so that a change of either cannot silently reuse a stale cache.
CACHE_DIR = Path(DATA_DIR) / "scrutinize"
_TAG = f"v{PAB_VERSION}_{RED_WINDOW[0]:.0f}-{RED_WINDOW[1]:.0f}"
CACHE_TABLE = CACHE_DIR / f"red_scan_{_TAG}.csv"
CACHE_SPEC = CACHE_DIR / f"red_scan_{_TAG}_spectra.npz"

RC = fbb.RC

#: The fitted pixel and the granule of each successful v2.1 BING fit. There
#: is one such fit per matchup in pab.db; ORDER BY keeps the latest first in
#: case that ever changes.
SQL_PIXEL = """
SELECT f.fit_id, f.matchup_id, f.created,
       x.ix, x.iy, x.theta_s, x.theta_v, x.dphi,
       g.time_start, g.cloud_cover
FROM fits f
JOIN matchup_pixels x ON x.pixel_id = f.pixel_id
JOIN matchups m       ON m.matchup_id = f.matchup_id
JOIN granules g       ON g.granule_id = m.granule_id
WHERE f.algorithm = 'BING' AND f.pab_version = ? AND f.success = 1
ORDER BY f.created DESC
"""


# ── geometry ──────────────────────────────────────────────────────────────────

def view_angles(theta_s, theta_v, dphi):
    """Angles of the view from the anti-solar and specular directions (deg).

    With ``dphi`` = sensor minus solar azimuth (``dphi`` = 0 on the anti-solar
    side):

        cos(back)  = cosθs cosθv + sinθs sinθv cos(dphi)
        cos(glint) = cosθs cosθv − sinθs sinθv cos(dphi)

    Returns:
        ``(back, glint)`` in degrees.
    """
    ts, tv, dp = (np.radians(np.asarray(a, dtype=float))
                  for a in (theta_s, theta_v, dphi))
    a = np.cos(ts) * np.cos(tv)
    b = np.sin(ts) * np.sin(tv) * np.cos(dp)
    back = np.degrees(np.arccos(np.clip(a + b, -1.0, 1.0)))
    glint = np.degrees(np.arccos(np.clip(a - b, -1.0, 1.0)))
    return back, glint


def air_mass(theta_s, theta_v):
    """Plane-parallel air-mass factor M = 1/cosθs + 1/cosθv (angles in deg)."""
    return (1.0 / np.cos(np.radians(np.asarray(theta_s, float)))
            + 1.0 / np.cos(np.radians(np.asarray(theta_v, float))))


# ── table ─────────────────────────────────────────────────────────────────────

def _check_grid(wave: np.ndarray, fit_id: str):
    """Stop unless ``wave`` is the expected common grid (see :data:`N_BANDS`)."""
    gap = np.argmax(np.diff(wave))
    ok = (len(wave) == N_BANDS
          and np.isclose(wave[0], WAVE_RANGE[0])
          and np.isclose(wave[-1], WAVE_RANGE[1])
          and np.isclose(wave[gap], WAVE_GAP[0])
          and np.isclose(wave[gap + 1], WAVE_GAP[1]))
    if not ok:
        raise RuntimeError(
            f"{fit_id}: unexpected wavelength grid ({len(wave)} bands, "
            f"{wave[0]:g}-{wave[-1]:g} nm, largest gap {wave[gap]:g}-"
            f"{wave[gap + 1]:g} nm); expected {N_BANDS} bands, "
            f"{WAVE_RANGE[0]:g}-{WAVE_RANGE[1]:g} nm, gap {WAVE_GAP}")


def build_table(db=None, recompute: bool = False):
    """The per-matchup table and the observed spectra, from the cache if present.

    Args:
        db: Path to ``pab.db``; default :data:`DEFAULT_DB`.
        recompute: Rebuild even when the cache exists.

    Returns:
        ``(df, spec)``: the table (one row per matchup, row ``i`` matching row
        ``i`` of the spectra) and a dict with ``wave``, ``rrs`` and ``sigma``
        (``n_matchup x n_band`` arrays).
    """
    if CACHE_TABLE.exists() and CACHE_SPEC.exists() and not recompute:
        print(f"Reusing {CACHE_TABLE} and {CACHE_SPEC}")
        df = pd.read_csv(CACHE_TABLE)
        with np.load(CACHE_SPEC) as npz:
            spec = {k: npz[k] for k in npz.files}
        if not np.array_equal(spec["matchup_id"].astype(str),
                              df["matchup_id"].astype(str).to_numpy()):
            raise RuntimeError("Cached table and spectra are out of step; "
                               "rebuild with recompute=True")
        if "airmass" not in df:              # caches written before prompt 3
            df["airmass"] = air_mass(df["theta_s"], df["theta_v"])
        return df, spec

    db = Path(db or DEFAULT_DB)
    df = fre.load_sample(db)

    # the fitted pixel and the granule; the latest fit per matchup
    vdata.set_data_dir(db.parent)            # v2.1 chains live in v2/fit_chains
    store = vdata.open_store(db)
    try:
        pix = store.query_df(SQL_PIXEL, (PAB_VERSION,))
    finally:
        store.close()
    pix = pix.drop_duplicates("matchup_id", keep="first").drop(columns="created")
    n0 = len(df)
    df = df.merge(pix, on="matchup_id", how="inner")
    if len(df) != n0:
        raise RuntimeError(f"{n0 - len(df)} matchups without a fitted pixel")

    # observed spectra from the chain files; all must share one grid
    print(f"Reading {len(df)} chain files ...")
    wave, rrs, sig = None, [], []
    for fit_id in df["fit_id"]:
        npz = artifacts.load_chains(fit_id)
        w = np.asarray(npz["wave"], dtype=float)
        if wave is None:
            _check_grid(w, fit_id)
            wave = w
        elif not np.array_equal(w, wave):
            _check_grid(w, fit_id)           # raises with the details
            raise RuntimeError(f"{fit_id}: grid differs from the first one")
        rrs.append(np.asarray(npz["Rrs"], dtype=float))
        sig.append(np.sqrt(np.asarray(npz["varRrs"], dtype=float)))
    rrs, sig = np.array(rrs), np.array(sig)

    # derived columns
    df["ratio"] = df["bbp700"] / df["bbp_argo"]
    for lam in (442, 555):
        df[f"rrs{lam}"] = rrs[:, np.argmin(np.abs(wave - lam))]
    red = (wave >= RED_WINDOW[0]) & (wave <= RED_WINDOW[1])
    df["rrs_red"] = rrs[:, red].mean(axis=1)
    df["back"], df["glint"] = view_angles(df["theta_s"], df["theta_v"], df["dphi"])
    df["airmass"] = air_mass(df["theta_s"], df["theta_v"])

    spec = {"wave": wave, "rrs": rrs, "sigma": sig,
            "matchup_id": df["matchup_id"].to_numpy(str)}
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(CACHE_TABLE, index=False)
    np.savez(CACHE_SPEC, **spec)
    print(f"Wrote {CACHE_TABLE} and {CACHE_SPEC}")
    return df, spec


def oligo(df: pd.DataFrame) -> pd.DataFrame:
    """Rows with Argo bbp(700) inside :data:`BBP_ARGO_RANGE` (lower bound inclusive)."""
    lo, hi = BBP_ARGO_RANGE
    return df[(df["bbp_argo"] >= lo) & (df["bbp_argo"] < hi)]


def binned(x, y, edges, q=(16, 50, 84), n_min: int = 1) -> pd.DataFrame:
    """Percentiles of ``y`` in bins of ``x`` (left-closed).

    Returns:
        One row per bin with ``lo, hi, mid, n`` and a column per percentile
        (``p16, p50, p84``). Bins with fewer than ``n_min`` points are NaN.
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = y[(x >= lo) & (x < hi) & np.isfinite(y)]
        p = np.percentile(s, q) if len(s) >= n_min else np.full(len(q), np.nan)
        rows.append({"lo": lo, "hi": hi, "mid": 0.5 * (lo + hi), "n": len(s),
                     **{f"p{k}": v for k, v in zip(q, p)}})
    return pd.DataFrame(rows)


def check_table(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Median ``ratio`` and β in the check bins (:data:`CHECK_EDGES`).

    These are the numbers quoted in Prompts/Scan figures 1 for comparison.
    """
    if df is None:
        df, _ = build_table()
    d = oligo(df)
    r = binned(d["iy"], d["ratio"], CHECK_EDGES, q=(50,))
    b = binned(d["iy"], d["beta"], CHECK_EDGES, q=(50,))
    out = pd.DataFrame({"iy": [f"[{lo}, {hi})" for lo, hi in zip(r.lo, r.hi)],
                        "n": r.n, "ratio": r.p50, "beta": b.p50})
    out.attrs.update(n=len(d), n_floats=d["wmo"].nunique())
    return out


def zone_of(iy) -> np.ndarray:
    """Name of the :data:`ZONES` entry holding each ``iy`` ('' if none)."""
    iy = np.asarray(iy, float)
    out = np.full(len(iy), "", dtype=object)
    for name, (lo, hi) in ZONES.items():
        out[(iy >= lo) & (iy < hi)] = name
    return out


def zone_spectra(df: pd.DataFrame, spec: dict, n_boot: int = N_BOOT,
                 seed: int = SEED) -> dict:
    """Median observed Rrs per scan zone, and the ratios to the low edge.

    Restricted to Argo bbp(700) in :data:`BBP_ARGO_RANGE`.

    * Pooled: the per-band median over all matchups of each zone, and the
      ratio of each zone's median to the low-edge median. Its 16-84 % band
      comes from :data:`N_BOOT` bootstrap resamples of the matchups, drawn
      independently within each zone.
    * Per float: for floats with at least :data:`N_PER_FLOAT_ZONE` matchups in
      both the mid-swath and the low-edge zone, the ratio of the float's
      mid-swath median spectrum to its low-edge median spectrum; then the
      per-band median over floats, with a bootstrap over floats.

    Returns:
        A dict with ``wave``; ``median[zone]``, ``n[zone]``;
        ``ratio[zone]`` and ``ratio_lo/ratio_hi[zone]`` (16/84 %) for the two
        zones other than the low edge; ``float_ratio`` (median over floats),
        ``float_lo/float_hi`` and ``n_float``.
    """
    rng = np.random.default_rng(seed)
    sel = np.zeros(len(df), bool)
    sel[oligo(df).index] = True
    zone = zone_of(df["iy"])
    rrs = spec["rrs"]

    out = {"wave": spec["wave"], "median": {}, "n": {}, "ratio": {},
           "ratio_lo": {}, "ratio_hi": {}}
    boot = {}
    for name in ZONES:
        r = rrs[sel & (zone == name)]
        out["median"][name] = np.median(r, axis=0)
        out["n"][name] = len(r)
        idx = rng.integers(0, len(r), size=(n_boot, len(r)))
        boot[name] = np.median(r[idx], axis=1)           # n_boot x n_band
    ref = "low edge"
    for name in ZONES:
        if name == ref:
            continue
        out["ratio"][name] = out["median"][name] / out["median"][ref]
        bb = boot[name] / boot[ref]
        out["ratio_lo"][name], out["ratio_hi"][name] = np.percentile(bb, [16, 84], axis=0)

    # same float, different zone
    per = []
    d = df[sel]
    for _, s in d.groupby("wmo"):
        z = zone_of(s["iy"])
        mid, low = s.index[z == "mid-swath"], s.index[z == ref]
        if len(mid) >= N_PER_FLOAT_ZONE and len(low) >= N_PER_FLOAT_ZONE:
            num = np.median(rrs[mid], axis=0)
            den = np.median(rrs[low], axis=0)
            # red Rrs is quantized at 2e-6 sr^-1 and can be <= 0 in clear
            # water; a non-positive denominator gives no usable ratio
            den = np.where(den > 0, den, np.nan)
            per.append(num / den)
    per = np.array(per)
    out["n_float"] = len(per)
    out["float_ratio"] = np.nanmedian(per, axis=0)
    idx = rng.integers(0, len(per), size=(n_boot, len(per)))
    out["float_lo"], out["float_hi"] = np.percentile(
        np.nanmedian(per[idx], axis=1), [16, 84], axis=0)
    return out


def zone_report(zs: dict, waves=REPORT_WAVES) -> pd.DataFrame:
    """Table of the figure 2 ratios at ``waves`` (nearest band)."""
    w = zs["wave"]
    rows = []
    for lam in waves:
        i = int(np.argmin(np.abs(w - lam)))
        row = {"wave": w[i]}
        for name in zs["ratio"]:
            row[name] = zs["ratio"][name][i]
            row[f"{name} 16-84"] = f"{zs['ratio_lo'][name][i]:.2f}-{zs['ratio_hi'][name][i]:.2f}"
        row["per float"] = zs["float_ratio"][i]
        row["per float 16-84"] = f"{zs['float_lo'][i]:.2f}-{zs['float_hi'][i]:.2f}"
        rows.append(row)
    return pd.DataFrame(rows)


def binned_boot(x, y, edges, n_boot: int = N_BOOT, n_min: int = N_MIN_BIN,
                rng=None) -> pd.DataFrame:
    """Median of ``y`` in bins of ``x`` with a bootstrap 16-84 % range.

    Returns:
        One row per bin with ``lo, hi, mid, n, med, b16, b84``; bins with
        fewer than ``n_min`` points are NaN.
    """
    rng = rng or np.random.default_rng(SEED)
    x, y = np.asarray(x, float), np.asarray(y, float)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = y[(x >= lo) & (x < hi) & np.isfinite(y)]
        med = b16 = b84 = np.nan
        if len(s) >= n_min:
            med = np.median(s)
            boot = np.median(s[rng.integers(0, len(s), (n_boot, len(s)))], axis=1)
            b16, b84 = np.percentile(boot, [16, 84])
        rows.append({"lo": lo, "hi": hi, "mid": 0.5 * (lo + hi), "n": len(s),
                     "med": med, "b16": b16, "b84": b84})
    return pd.DataFrame(rows)


# ── gas absorption (figure 3) ─────────────────────────────────────────────────

def load_gas_table(path=GAS_FILE) -> xr.Dataset:
    """The OCI gas transmittance table, loaded into memory (file closed)."""
    with xr.open_dataset(path) as ds:
        return ds.load()


def gas_absorption(gt: xr.Dataset, M: float, wv_model: str = WV_MODEL,
                   wv_cm: float = WV_CM, o3_atmcm: float = O3_ATMCM) -> dict:
    """1 − T per gas on the table's wavelength grid, at air-mass factor ``M``.

    * O₂: ``oxygen_transmittance`` interpolated in ``air_mass_factor_mixed``.
    * H₂O: ``water_vapor_transmittance`` for ``wv_model``, interpolated in
      ``air_mass_factor_wv`` and the column ``wv_cm``.
    * O₄: ``o4_transmittance`` as stored; the table gives it no air-mass
      dimension.
    * O₃: T = exp(−k_oz × o3_atmcm × M). ``k_oz`` carries no units attribute;
      at 600 nm it is 0.137, which gives τ ≈ 0.04 for 0.3 atm-cm, the known
      Chappuis optical depth, so it is per atm-cm.

    Returns:
        ``{"wave": ..., "O2": ..., "H2O": ..., "O4": ..., "O3": ...}``.
    """
    models = [str(m) for m in gt["model"].values]
    imod = models.index(wv_model)
    wv = gt["water_vapor_transmittance"].isel(nmodels=imod)
    wv = wv.assign_coords(n_air_mass_factor=gt["air_mass_factor_wv"].values,
                          n_water_vapor=gt["water_vapor"].values)
    t_h2o = wv.interp(n_air_mass_factor=M, n_water_vapor=wv_cm).values
    o2 = gt["oxygen_transmittance"].assign_coords(
        n_air_mass_factor=gt["air_mass_factor_mixed"].values)
    t_o2 = o2.interp(n_air_mass_factor=M).values
    t_o3 = np.exp(-gt["k_oz"].values * o3_atmcm * M)
    return {"wave": gt["wavelength"].values.astype(float),
            "O2": 1.0 - t_o2, "H2O": 1.0 - t_h2o,
            "O4": 1.0 - gt["o4_transmittance"].values, "O3": 1.0 - t_o3}


def absorption_on_grid(absorb: dict, wave: np.ndarray, tol: float = 1.5) -> dict:
    """``absorb`` (from :func:`gas_absorption`) at the bands of ``wave``.

    The L2 band centres are the table's rounded to 1 nm, so each L2 band takes
    the nearest table band; a miss larger than ``tol`` nm raises.
    """
    gw = absorb["wave"]
    idx = np.array([np.argmin(np.abs(gw - w)) for w in wave])
    miss = np.abs(gw[idx] - wave)
    if miss.max() > tol:
        raise RuntimeError(f"L2 band {wave[np.argmax(miss)]:g} nm has no gas-table "
                           f"band within {tol} nm")
    return {"wave": wave, "table_wave": gw[idx],
            **{g: absorb[g][idx] for g in ("O2", "H2O", "O4", "O3")}}


def band_windows(ab: dict) -> dict:
    """Band and continuum windows of :data:`GAS_BANDS` on the L2 grid.

    Args:
        ab: :func:`absorption_on_grid` output.

    Returns:
        ``{name: {"band": idx, "cont": idx, "sides": "both"|"low"|"high"}}``
        with integer indices into the L2 wavelength grid.
    """
    w = ab["wave"]
    clean = np.all([ab[g] < CONT_THRESH for g in CONT_GASES], axis=0)
    out = {}
    for name, (gas, (lo, hi)) in GAS_BANDS.items():
        band = np.where((w >= lo) & (w <= hi) & (ab[gas] > BAND_THRESH))[0]
        b0, b1 = w[band].min(), w[band].max()
        low = np.where(clean & (w < b0) & (w >= b0 - CONT_WIDTH))[0]
        high = np.where(clean & (w > b1) & (w <= b1 + CONT_WIDTH))[0]
        sides = "both"
        if len(high) == 0:
            low = np.where(clean & (w < b0) & (w >= b0 - CONT_WIDTH_ONE_SIDED))[0]
            sides = "low"
        elif len(low) == 0:
            high = np.where(clean & (w > b1) & (w <= b1 + CONT_WIDTH_ONE_SIDED))[0]
            sides = "high"
        out[name] = {"band": band, "cont": np.concatenate([low, high]),
                     "sides": sides}
    return out


def band_depth(rrs: np.ndarray, wave: np.ndarray, win: dict) -> np.ndarray:
    """Band index D per spectrum (sr⁻¹): band mean minus the continuum line.

    The continuum is a least-squares straight line through the continuum
    bands, evaluated at the mean wavelength of the band window.
    """
    wc, yc = wave[win["cont"]], rrs[:, win["cont"]]
    slope, icpt = np.polyfit(wc, yc.T, 1)            # one line per spectrum
    lam = wave[win["band"]].mean()
    return rrs[:, win["band"]].mean(axis=1) - (icpt + slope * lam)


def gas_analysis(df: pd.DataFrame, spec: dict, gt: xr.Dataset | None = None) -> dict:
    """Everything figure 3 and its Q&A report need.

    Restricted to Argo bbp(700) in :data:`BBP_ARGO_RANGE`.

    Returns:
        A dict with ``d`` (the sample, with ``zone`` and a ``D_<band>``
        column per band), ``M_med`` (median air mass), ``ab`` (1 − T on the
        L2 grid at ``M_med``), ``ab_table`` (on the table grid), ``windows``,
        ``bins`` (``{band: {zone: binned_boot table}}``) and ``rho``
        (``{band: {zone: (rho, p, n)}}``).
    """
    gt = load_gas_table() if gt is None else gt
    d = oligo(df).copy()
    d["zone"] = zone_of(d["iy"])
    rrs = spec["rrs"][d.index.to_numpy()]
    wave = spec["wave"]
    m_med = float(np.median(d["airmass"]))
    ab_table = gas_absorption(gt, m_med)
    ab = absorption_on_grid(ab_table, wave)
    windows = band_windows(ab)

    rng = np.random.default_rng(SEED)
    bins, rho = {}, {}
    for name, win in windows.items():
        col = f"D_{name}"
        d[col] = band_depth(rrs, wave, win)
        bins[name], rho[name] = {}, {}
        for zone in ZONES:
            s = d[d["zone"] == zone]
            bins[name][zone] = binned_boot(s["airmass"], s[col], AIRMASS_EDGES, rng=rng)
            r, p = spearmanr(s["airmass"], s[col])
            rho[name][zone] = (float(r), float(p), len(s))
    return {"d": d, "M_med": m_med, "ab": ab, "ab_table": ab_table,
            "windows": windows, "bins": bins, "rho": rho}


def gas_report(ga: dict) -> str:
    """Plain-text tables of :func:`gas_analysis` for the Q&A."""
    w = ga["ab"]["wave"]
    d = ga["d"]
    lines = [f"median M = {ga['M_med']:.3f}"]
    for zone in ZONES:
        m = d.loc[d["zone"] == zone, "airmass"]
        lines.append(f"  {zone}: n={len(m)} M median {m.median():.2f}, "
                     f"16-84 % {m.quantile(.16):.2f}-{m.quantile(.84):.2f}")
    for name, win in ga["windows"].items():
        lines.append(f"{name}: band {w[win['band']].astype(int).tolist()}, "
                     f"continuum {w[win['cont']].astype(int).tolist()} ({win['sides']})")
    for name in ga["windows"]:
        lines.append(f"\n{name}: median D (1e-5 sr^-1) [n] by M bin")
        tab = []
        for zone in ZONES:
            b = ga["bins"][name][zone]
            row = {"zone": zone}
            for _, r in b.iterrows():
                key = f"[{r.lo:g},{r.hi:g})"
                row[key] = (f"{1e5 * r.med:+.2f} ({1e5 * r.b16:+.2f},{1e5 * r.b84:+.2f}) "
                            f"[{int(r.n)}]" if np.isfinite(r.med) else f"-- [{int(r.n)}]")
            s = d.loc[d["zone"] == zone, f"D_{name}"]
            rr, p, n = ga["rho"][name][zone]
            row["all M"] = f"{1e5 * s.median():+.2f} [{n}]"
            row["rho"] = f"{rr:+.2f} (p={p:.1g})"
            tab.append(row)
        lines.append(pd.DataFrame(tab).to_string(index=False))
    return "\n".join(lines)


def geom_analysis(df: pd.DataFrame) -> dict:
    """Binned medians behind figure 4.

    Restricted to Argo bbp(700) in :data:`BBP_ARGO_RANGE`. ``red555`` is
    ``rrs_red``/``rrs555``.

    Returns:
        A dict with ``d`` (the sample with ``zone`` and ``red555``),
        ``back`` (``{quantity: {zone: binned_boot table}}`` over
        :data:`BACK_EDGES`), ``theta_s`` (``{quantity: binned_boot table}``
        for the mid-swath zone over :data:`THETA_S_EDGES`) and ``theta_s_back``
        (median ``back`` and θ_s per θ_s bin, mid-swath).
    """
    d = oligo(df).copy()
    d["zone"] = zone_of(d["iy"])
    d["red555"] = d["rrs_red"] / d["rrs555"]
    rng = np.random.default_rng(SEED)
    out = {"d": d, "back": {}, "theta_s": {}}
    for q in ("ratio", "red555"):
        out["back"][q] = {z: binned_boot(d.loc[d["zone"] == z, "back"],
                                         d.loc[d["zone"] == z, q], BACK_EDGES, rng=rng)
                          for z in ZONES}
        m = d[d["zone"] == "mid-swath"]
        out["theta_s"][q] = binned_boot(m["theta_s"], m[q], THETA_S_EDGES, rng=rng)
    m = d[d["zone"] == "mid-swath"]
    g = pd.cut(m["theta_s"], THETA_S_EDGES, right=False)
    out["theta_s_back"] = m.groupby(g, observed=False).agg(
        n=("back", "size"), back=("back", "median"), theta_v=("theta_v", "median"))
    return out


def geom_report(gm: dict) -> str:
    """Plain-text tables of :func:`geom_analysis` for the Q&A."""
    lines = []
    for q in ("ratio", "red555"):
        lines.append(f"\n{q} against back: median (bootstrap 16-84) [n]")
        tab = []
        for z in ZONES:
            row = {"zone": z}
            for _, r in gm["back"][q][z].iterrows():
                key = f"[{r.lo:g},{r.hi:g})"
                row[key] = (f"{r.med:.3f} ({r.b16:.3f}-{r.b84:.3f}) [{int(r.n)}]"
                            if np.isfinite(r.med) else (f"[{int(r.n)}]" if r.n else ""))
            tab.append(row)
        lines.append(pd.DataFrame(tab).to_string(index=False))
        lines.append(f"\n{q} against theta_s, mid-swath:")
        b = gm["theta_s"][q]
        lines.append(b[["lo", "hi", "n", "med", "b16", "b84"]].round(3).to_string(index=False))
    lines.append("\nmid-swath: median back and theta_v per theta_s bin")
    lines.append(gm["theta_s_back"].round(1).to_string())
    return "\n".join(lines)


def _gapped(wave: np.ndarray, y: np.ndarray):
    """Insert a NaN at the 588-613 nm gap so lines do not bridge it."""
    i = int(np.argmax(np.diff(wave))) + 1
    return np.insert(wave, i, np.nan), np.insert(np.asarray(y, float), i, np.nan)


# ── figure ────────────────────────────────────────────────────────────────────

def fig_red_scan_spec(df: pd.DataFrame | None = None, spec: dict | None = None,
                      out=None):
    """Median observed Rrs by scan zone, and the ratios to the low edge (figure 2).

    Top: the median spectrum of each zone (:data:`ZONES`). Bottom: mid-swath
    and high-edge medians over the low-edge median with bootstrap 16-84 %
    bands, and the per-float mid/low-edge ratio (median over floats). The
    588-613 nm gap is left empty.

    Args:
        df, spec: The table and spectra of :func:`build_table`; built (or
            read) if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, zs)``: the Figure and the dict of :func:`zone_spectra`.
    """
    if df is None or spec is None:
        df, spec = build_table()
    zs = zone_spectra(df, spec)
    w = zs["wave"]

    with mpl.rc_context(RC):
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.5, 8.0), sharex=True,
                                       constrained_layout=True,
                                       gridspec_kw={"height_ratios": [1, 1]})
        for name, (lo, hi) in ZONES.items():
            x, y = _gapped(w, zs["median"][name] * 1e3)
            ax1.plot(x, y, color=ZONE_COLORS[name], lw=1.8,
                     label=rf"{name}, $i_y$ {lo}–{hi} (n = {zs['n'][name]})")
        ax1.set_yscale("log")
        ax1.set_ylabel(r"median $R_{rs}$ (10$^{-3}$ sr$^{-1}$)")
        ax1.legend(loc="upper right", frameon=False)
        ax1.set_title(f"PAB v{PAB_VERSION} observed L2 AOP spectra, "
                      r"$b_{bp}^{\rm Argo}(700)$ = "
                      f"{BBP_ARGO_RANGE[0]:.0e}–{BBP_ARGO_RANGE[1]:.0e}"
                      r" m$^{-1}$", fontsize=11)

        ax2.axhline(1.0, color="0.3", ls="--", lw=1, zorder=1)
        for name in zs["ratio"]:
            c = ZONE_COLORS[name]
            x, lo = _gapped(w, zs["ratio_lo"][name])
            _, hi = _gapped(w, zs["ratio_hi"][name])
            _, y = _gapped(w, zs["ratio"][name])
            ax2.fill_between(x, lo, hi, color=c, alpha=0.25, lw=0)
            ax2.plot(x, y, color=c, lw=1.8, label=f"{name} / low edge, pooled")
        x, lo = _gapped(w, zs["float_lo"])
        _, hi = _gapped(w, zs["float_hi"])
        _, y = _gapped(w, zs["float_ratio"])
        ax2.fill_between(x, lo, hi, color="k", alpha=0.12, lw=0)
        ax2.plot(x, y, color="k", lw=1.6, ls="-.",
                 label=f"mid-swath / low edge, per float "
                       f"(median of {zs['n_float']} floats)")
        ax2.set_ylabel(r"$R_{rs}$ ratio to low edge")
        ax2.set_xlabel("wavelength (nm)")
        ax2.set_xlim(w[0], w[-1])
        ax2.legend(loc="upper left", frameon=False, fontsize=9)

        if out is not None:
            fig.savefig(out)
    return fig, zs


def fig_red_scan_gas(df: pd.DataFrame | None = None, spec: dict | None = None,
                     out=None):
    """Gas bands in the mid/low-edge Rrs ratio and against air mass (figure 3).

    Top: the pooled and per-float mid/low-edge ratios of figure 2, with 1 − T
    for O₂, H₂O, O₄ and O₃ at the sample's median air mass on a second axis,
    and the band (coloured) and continuum (grey) windows shaded. Bottom, one
    panel per band: the band index D (sr⁻¹) against the air-mass factor M,
    binned medians with bootstrap 16-84 % ranges, one line per zone.

    Args:
        df, spec: The table and spectra of :func:`build_table`; built (or
            read) if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, ga, zs)``: the Figure, :func:`gas_analysis` and
        :func:`zone_spectra` outputs.
    """
    if df is None or spec is None:
        df, spec = build_table()
    zs = zone_spectra(df, spec)
    ga = gas_analysis(df, spec)
    w = zs["wave"]
    at = ga["ab_table"]
    band_gas = {name: gas for name, (gas, _) in GAS_BANDS.items()}

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(12.0, 9.0), constrained_layout=True)
        gs = fig.add_gridspec(2, 3, height_ratios=[1.1, 1])
        ax = fig.add_subplot(gs[0, :])

        # windows first, so the lines draw over them
        half = 0.6                                   # nm, half a band's shading
        for name, win in ga["windows"].items():
            c = GAS_COLORS[band_gas[name]]
            for i in win["band"]:
                ax.axvspan(w[i] - half, w[i] + half, color=c, alpha=0.18, lw=0)
            for i in win["cont"]:
                ax.axvspan(w[i] - half, w[i] + half, color="0.6", alpha=0.18, lw=0)

        ax.axhline(1.0, color="0.3", ls="--", lw=1)
        x, y = _gapped(w, zs["ratio"]["mid-swath"])
        ax.plot(x, y, color=ZONE_COLORS["mid-swath"], lw=1.8,
                label="mid-swath / low edge, pooled")
        x, y = _gapped(w, zs["float_ratio"])
        ax.plot(x, y, color="k", lw=1.4, ls="-.",
                label=f"mid-swath / low edge, per float ({zs['n_float']} floats)")
        ax.set_ylabel(r"$R_{rs}$ ratio to low edge")
        ax.set_xlim(w[0], w[-1])
        ax.set_xlabel("wavelength (nm)")

        ax2 = ax.twinx()
        ax2.spines["right"].set_visible(True)
        keep = (at["wave"] >= w[0]) & (at["wave"] <= w[-1])
        labels = {"O2": "O₂", "H2O": f"H₂O ({WV_CM:g} cm, {WV_MODEL})",
                  "O4": "O₄", "O3": f"O₃ ({O3_ATMCM:g} atm-cm)"}
        for g in ("O2", "H2O", "O4", "O3"):
            ax2.plot(at["wave"][keep], 100 * at[g][keep], color=GAS_COLORS[g],
                     lw=1.0, alpha=0.9, label=f"1 − T, {labels[g]}")
        ax2.set_ylabel(f"1 − T (%) at M = {ga['M_med']:.2f}")
        ax2.set_ylim(0, 25)
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=9,
                  ncol=2)
        ax.set_ylim(0.9, 2.3)
        ax.set_title(f"PAB v{PAB_VERSION}, "
                     r"$b_{bp}^{\rm Argo}(700)$ = "
                     f"{BBP_ARGO_RANGE[0]:.0e}–{BBP_ARGO_RANGE[1]:.0e}"
                     r" m$^{-1}$; shaded: band (colour) and continuum (grey) "
                     "windows", fontsize=11)

        # band index against air mass, one panel per band
        for k, name in enumerate(ga["windows"]):
            axb = fig.add_subplot(gs[1, k])
            axb.axhline(0.0, color="0.3", ls="--", lw=1)
            for j, zone in enumerate(ZONES):
                b = ga["bins"][name][zone]
                off = (j - 1) * 0.02                 # small x offset per zone
                ok = np.isfinite(b["med"])
                axb.errorbar(b["mid"][ok] + off, 1e5 * b["med"][ok],
                             yerr=[1e5 * (b["med"] - b["b16"])[ok],
                                   1e5 * (b["b84"] - b["med"])[ok]],
                             color=ZONE_COLORS[zone], marker="o", ms=4, lw=1.5,
                             capsize=2, label=zone)
            axb.set_xlabel("air-mass factor M")
            axb.set_title(name, fontsize=12)
            if k == 0:
                axb.set_ylabel(r"band index $D$ (10$^{-5}$ sr$^{-1}$)")
                axb.legend(frameon=False, fontsize=9)

        if out is not None:
            fig.savefig(out)
    return fig, ga, zs


def fig_red_scan_geom(df: pd.DataFrame | None = None, out=None):
    """Scan zone against sun-view geometry (figure 4).

    Left column: ``ratio`` (top, log) and ``rrs_red``/``rrs555`` (bottom)
    against ``back``, the angle of the view from the anti-solar direction,
    with the points faint and a binned median (bootstrap 16-84 %) per zone.
    Right column: the same for the mid-swath zone against θ_s. Bins with
    fewer than :data:`N_MIN_BIN` matchups are skipped.

    Args:
        df: The table of :func:`build_table`; built (or read) if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, gm)``: the Figure and :func:`geom_analysis` output.
    """
    if df is None:
        df, _ = build_table()
    gm = geom_analysis(df)
    d = gm["d"]
    ylab = {"ratio": r"$b_{bp}^{\rm PACE}(700)$ / $b_{bp}^{\rm Argo}(700)$",
            "red555": r"$\langle R_{rs} \rangle_{"
                      f"{RED_WINDOW[0]:.0f}-{RED_WINDOW[1]:.0f}"
                      r"}$ / $R_{rs}(555)$"}
    lo, hi = np.nanpercentile(d["red555"], [1, 99])
    ylim = {"ratio": (0.1, 20.0), "red555": (max(0.0, lo), hi)}

    def _line(ax, b, color, label, off=0.0):
        ok = np.isfinite(b["med"])
        ax.errorbar(b["mid"][ok] + off, b["med"][ok],
                    yerr=[(b["med"] - b["b16"])[ok], (b["b84"] - b["med"])[ok]],
                    color=color, marker="o", ms=4, lw=1.6, capsize=2,
                    label=label, zorder=3)

    with mpl.rc_context(RC):
        fig, axes = plt.subplots(2, 2, figsize=(11.0, 8.5), sharex="col",
                                 constrained_layout=True)
        m = d[d["zone"] == "mid-swath"]
        for i, q in enumerate(("ratio", "red555")):
            axl, axr = axes[i]
            for j, (z, (z0, z1)) in enumerate(ZONES.items()):
                s = d[d["zone"] == z]
                axl.scatter(s["back"], s[q], s=5, color=ZONE_COLORS[z],
                            alpha=0.15, lw=0, zorder=1)
                _line(axl, gm["back"][q][z], ZONE_COLORS[z],
                      rf"{z}, $i_y$ {z0}–{z1} (n = {len(s)})", off=(j - 1) * 0.6)
            axr.scatter(m["theta_s"], m[q], s=5, color=ZONE_COLORS["mid-swath"],
                        alpha=0.15, lw=0, zorder=1)
            b = gm["theta_s"][q].copy()
            b["mid"] = [0.5 * (a + min(c, 70)) for a, c in zip(b["lo"], b["hi"])]
            _line(axr, b, ZONE_COLORS["mid-swath"], "mid-swath")
            for ax in (axl, axr):
                if q == "ratio":
                    ax.set_yscale("log")
                    ax.axhline(1.0, color="0.3", ls="--", lw=1, zorder=0)
                ax.set_ylim(*ylim[q])
            axl.set_ylabel(ylab[q])
        axes[0, 0].legend(loc="upper right", frameon=False, fontsize=9)
        axes[1, 0].set_xlabel("angle of view from anti-solar direction (deg)")
        axes[1, 1].set_xlabel(r"$\theta_s$ (deg), mid-swath only")
        axes[1, 0].set_xlim(0, 80)
        axes[1, 1].set_xlim(0, 75)
        for ax in axes[:, 1]:
            for e in THETA_S_EDGES[1:-1]:
                ax.axvline(e, color="0.85", lw=0.8, zorder=0)
        fig.suptitle(f"PAB v{PAB_VERSION}, "
                     r"$b_{bp}^{\rm Argo}(700)$ = "
                     f"{BBP_ARGO_RANGE[0]:.0e}–{BBP_ARGO_RANGE[1]:.0e}"
                     r" m$^{-1}$; median and bootstrap 16–84 %, "
                     f"bins with n ≥ {N_MIN_BIN}", fontsize=11)

        if out is not None:
            fig.savefig(out)
    return fig, gm


def float_table(df: pd.DataFrame, wmo: int = FLOAT_WMO) -> pd.DataFrame:
    """Median ``ratio`` (and n) of one float in :data:`FLOAT_CHECK_EDGES` bins."""
    s = df[df["wmo"] == wmo]
    b = binned(s["iy"], s["ratio"], FLOAT_CHECK_EDGES, q=(50,))
    return pd.DataFrame({"iy": [f"[{lo}, {hi})" for lo, hi in zip(b.lo, b.hi)],
                         "n": b.n, "ratio": b.p50})


def fig_red_float(df: pd.DataFrame | None = None, spec: dict | None = None,
                  wmo: int = FLOAT_WMO, out=None):
    """One repeat float seen at every scan position (figure 5).

    Left: the float's observed Rrs spectra, coloured by ``back``. Right:
    ``ratio`` (top, log) and Argo bbp(700) (bottom) against ``iy``, coloured
    by ``back``, with :data:`FLOAT_CYCLES` labelled. All of the float's
    matchups in the table are used (no Argo bbp cut; this float's values are
    all inside :data:`BBP_ARGO_RANGE`).

    Args:
        df, spec: The table and spectra of :func:`build_table`; built (or
            read) if ``None``.
        wmo: The float.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        The matplotlib Figure.
    """
    if df is None or spec is None:
        df, spec = build_table()
    s = df[df["wmo"] == wmo].sort_values("back")
    rrs = spec["rrs"][s.index.to_numpy()]
    w = spec["wave"]
    norm = mpl.colors.Normalize(vmin=0, vmax=float(np.ceil(s["back"].max() / 10) * 10))
    cmap = mpl.colormaps["viridis"]
    t0 = pd.to_datetime(s["time_start"], format="ISO8601")

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(13.0, 6.5), constrained_layout=True)
        gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1])
        ax = fig.add_subplot(gs[:, 0])
        # draw the largest back first so the anti-solar spectra sit on top
        for k in np.argsort(-s["back"].to_numpy()):
            x, y = _gapped(w, rrs[k])
            ax.plot(x, y, color=cmap(norm(s["back"].iloc[k])), lw=1.0, alpha=0.9)
        ax.set_yscale("log")
        ax.set_ylim(5e-5, 2e-2)
        ax.set_xlim(w[0], w[-1])
        ax.set_xlabel("wavelength (nm)")
        ax.set_ylabel(r"observed $R_{rs}$ (sr$^{-1}$)")
        ax.set_title(f"float {wmo}: {len(s)} matchups, "
                     f"{t0.min():%d %b} – {t0.max():%d %b %Y}, "
                     f"θ_s {s['theta_s'].min():.0f}–{s['theta_s'].max():.0f}°",
                     fontsize=11)

        axr = [fig.add_subplot(gs[0, 1])]
        axr.append(fig.add_subplot(gs[1, 1], sharex=axr[0]))
        for a, col, lab in ((axr[0], "ratio",
                             r"$b_{bp}^{\rm PACE}(700)$ / $b_{bp}^{\rm Argo}(700)$"),
                            (axr[1], "bbp_argo",
                             r"$b_{bp}^{\rm Argo}(700)$ (m$^{-1}$)")):
            for e in FLOAT_CHECK_EDGES[1:-1]:
                a.axvline(e, color="0.85", lw=0.8, zorder=0)
            sc = a.scatter(s["iy"], s[col], c=s["back"], cmap=cmap, norm=norm,
                           s=30, edgecolor="k", lw=0.4, zorder=2)
            for _, r in s[s["cycle"].isin(FLOAT_CYCLES)].iterrows():
                a.annotate(f"{int(r['cycle'])}", (r["iy"], r[col]), xytext=(4, 3),
                           textcoords="offset points", fontsize=8)
            a.set_ylabel(lab)
        axr[0].set_yscale("log")
        axr[0].axhline(1.0, color="0.3", ls="--", lw=1, zorder=1)
        # zone medians of the ratio as horizontal segments
        ft = float_table(df, wmo)
        for (lo, hi), med in zip(zip(FLOAT_CHECK_EDGES[:-1], FLOAT_CHECK_EDGES[1:]),
                                 ft["ratio"]):
            if np.isfinite(med):
                axr[0].plot([lo, hi], [med, med], color="C3", lw=1.5, zorder=1)
        axr[1].ticklabel_format(axis="y", style="sci", scilimits=(-3, -3))
        axr[1].set_xlim(0, IY_MAX)
        axr[1].set_xlabel(r"cross-track pixel $i_y$")
        plt.setp(axr[0].get_xticklabels(), visible=False)
        cb = fig.colorbar(sc, ax=axr, pad=0.02)
        cb.set_label("angle from anti-solar, back (deg)")
        sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
        fig.colorbar(sm, ax=ax, pad=0.01).set_label("back (deg)")
        axr[0].set_title("red bars: median per iy range", fontsize=10)

        if out is not None:
            fig.savefig(out)
    return fig


def fig_red_scan(df: pd.DataFrame | None = None, out=None):
    """``ratio``, β and ``rrs_red``/``rrs555`` against ``iy`` (figure 1).

    Matchups with Argo bbp(700) in :data:`BBP_ARGO_RANGE`. Points are drawn
    faintly; the line is the median and the band the 16-84 % range in bins of
    :data:`IY_BIN` pixels.

    Args:
        df: The table of :func:`build_table`; built (or read) if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        The matplotlib Figure.
    """
    if df is None:
        df, _ = build_table()
    d = oligo(df)
    iy = d["iy"].to_numpy(float)
    edges = np.append(np.arange(0, IY_MAX, IY_BIN), IY_MAX)

    panels = [
        ("ratio", d["ratio"],
         r"$b_{bp}^{\rm PACE}(700)$ / $b_{bp}^{\rm Argo}(700)$", True, 1.0),
        ("beta", d["beta"], r"$\beta$ (PACE $b_{bp}$ slope)", False, None),
        ("red", d["rrs_red"] / d["rrs555"],
         r"$\langle R_{rs} \rangle_{" f"{RED_WINDOW[0]:.0f}-{RED_WINDOW[1]:.0f}"
         r"}$ / $R_{rs}(555)$", False, None),
    ]

    with mpl.rc_context(RC):
        fig, axes = plt.subplots(3, 1, figsize=(7.5, 9.0), sharex=True,
                                 constrained_layout=True)
        for ax, (key, y, label, logy, ref) in zip(axes, panels):
            y = y.to_numpy(float)
            ax.scatter(iy, y, s=5, color="0.55", alpha=0.25, lw=0, zorder=1)
            b = binned(iy, y, edges)
            ax.fill_between(b["mid"], b["p16"], b["p84"], color="C0",
                            alpha=0.25, lw=0, zorder=2, step=None)
            ax.plot(b["mid"], b["p50"], "o-", color="C0", ms=4, lw=1.8, zorder=3)
            if ref is not None:
                ax.axhline(ref, color="0.3", ls="--", lw=1, zorder=1)
            if logy:
                ax.set_yscale("log")
                ax.set_ylim(0.1, 20.0)
            # keep the faint points from setting the scale of the linear panels
            if key == "beta":
                ax.set_ylim(*fbb.XLIM)
            if key == "red":
                lo, hi = np.nanpercentile(y, [1, 99])
                ax.set_ylim(max(0.0, lo), hi)
            ax.set_ylabel(label)

        # the middle of the 1272-pixel scan. Not nadir: OCI tilts ±20° away
        # from glint, so θ_v in the sample never drops below ~16°.
        for ax in axes:
            ax.axvline(IY_MAX / 2, color="0.75", ls=":", lw=1, zorder=0)
        axes[-1].set_xlim(0, IY_MAX)
        axes[-1].set_xlabel(r"cross-track pixel $i_y$")
        axes[0].text(0.98, 0.95,
                     f"n = {len(d)} matchups, {d['wmo'].nunique()} floats\n"
                     r"$b_{bp}^{\rm Argo}(700)$ = "
                     f"{BBP_ARGO_RANGE[0]:.0e}–{BBP_ARGO_RANGE[1]:.0e}"
                     r" m$^{-1}$",
                     transform=axes[0].transAxes, ha="right", va="top",
                     fontsize=10)
        axes[0].set_title(f"PAB v{PAB_VERSION}: |Δt| ≤ {fbb.DTIME_MAX:g} h, "
                          f"Δx < {fbb.DX_MAX:g} km; median and 16–84 % "
                          f"in {IY_BIN}-pixel bins", fontsize=11)

        if out is not None:
            fig.savefig(out)
    return fig


# ── CLI ───────────────────────────────────────────────────────────────────────

#: Figures by number: ``python fig_red_scan.py <n>``.
FIGURES = {
    1: "ratio, beta and red/555 Rrs against iy (fig_red_scan.png)",
    2: "median Rrs by scan zone and ratios to the low edge (fig_red_scan_spec.png)",
    3: "gas bands in the ratio, band depth against air mass (fig_red_scan_gas.png)",
    4: "ratio and red/555 against anti-solar angle and theta_s (fig_red_scan_geom.png)",
    5: "float 3902641: spectra by back, ratio and Argo bbp vs iy (fig_red_3902641.png)",
}


def main(flg: int):
    """Make figure ``flg`` (see :data:`FIGURES`) into :data:`DEFAULT_OUT_DIR`."""
    if flg == 1:
        df, _ = build_table()
        chk = check_table(df)
        print(f"Check bins: {chk.attrs['n']} matchups, "
              f"{chk.attrs['n_floats']} floats")
        print(chk.round(2).to_string(index=False))
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_red_scan.png"
        fig = fig_red_scan(df, out=out)
        plt.close(fig)
        print(f"✓ {out}")
    elif flg == 2:
        df, spec = build_table()
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_red_scan_spec.png"
        fig, zs = fig_red_scan_spec(df, spec, out=out)
        plt.close(fig)
        print("Zone sizes:", zs["n"], "floats in per-float ratio:", zs["n_float"])
        print(zone_report(zs).round(3).to_string(index=False))
        print(f"✓ {out}")
    elif flg == 3:
        df, spec = build_table()
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_red_scan_gas.png"
        fig, ga, zs = fig_red_scan_gas(df, spec, out=out)
        plt.close(fig)
        print(gas_report(ga))
        # smooth part of the ratio against the O₃ and O₄ shapes (note only)
        w, ab = zs["wave"], ga["ab"]
        print("\nlambda  mid/low-1  per-float-1  O3 1-T  O4 1-T")
        for lam in (442, 500, 530, 555, 570, 578, 585, 615, 640, 672):
            i = int(np.argmin(np.abs(w - lam)))
            print(f"{w[i]:5.0f}  {zs['ratio']['mid-swath'][i] - 1:+.3f}     "
                  f"{zs['float_ratio'][i] - 1:+.3f}      {ab['O3'][i]:.3f}   "
                  f"{ab['O4'][i]:.4f}")
        print(f"✓ {out}")
    elif flg == 4:
        df, _ = build_table()
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_red_scan_geom.png"
        fig, gm = fig_red_scan_geom(df, out=out)
        plt.close(fig)
        print(geom_report(gm))
        print(f"✓ {out}")
    elif flg == 5:
        df, spec = build_table()
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / f"fig_red_{FLOAT_WMO}.png"
        fig = fig_red_float(df, spec, out=out)
        plt.close(fig)
        print(float_table(df).round(2).to_string(index=False))
        s = df[df["wmo"] == FLOAT_WMO].sort_values("cycle")
        print(s[["cycle", "iy", "back", "theta_s", "ratio", "beta", "bbp_argo",
                 "red555" if "red555" in s else "rrs_red"]].round(4).to_string(index=False))
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown figure {flg}; choose from {FIGURES}")


if __name__ == "__main__":
    # python fig_red_scan.py <n>; no argument means figure 1
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
