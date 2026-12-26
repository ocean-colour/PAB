"""
The shortcut ``f``: the Rayleigh radiance in Rrs units without an L1B file
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompt 2).

``f`` is a pair's Rrs offset at 442 nm as a percentage of the near cycle's
Rayleigh radiance in Rrs units,

    Lr_Rrs = Lr tg_sol brdf / (t_sen Es).

With Es = F0 fsol mu0 t_sol tg_sol (``get_es.c``) and Lr = F0 fsol rho P
(``rayleigh.c``; rho is the table value, P the pressure factor), the solar
irradiance and the gas transmittance cancel:

    Lr_Rrs = rho P brdf / (mu0 t_sol t_sen).

So ozone is not needed, and the four factors left are computed here as
``l2gen`` (V2026.4) computes them:

* **rho P** (``rayleigh.c``): the Stokes I of the OCI Rayleigh tables,
  bilinear in solar and sensor zenith, a three-term Fourier sum in relative
  azimuth, linear in the wave slope sigma = 0.0731 sqrt(wind speed), times
  the Wang (2004) pressure factor. Q and U only enter ``polcor``.
* **t_sol, t_sen** (``diff_tran_pca``): the Rayleigh–aerosol diffuse
  transmittance of the PCA aerosol tables, mixed between two models, times
  the pressure factor. The retrieval's models are not in the NASA L2.
  At each of the two table humidities around the pixel's RH at 925 hPa, they
  are replaced by the two models that bracket the L2 ``angstrom``, at the
  optical depth ``aot_865``; the two humidities are mixed linearly, as in
  ``aerosol.c``. Two simpler variants: ``fixed`` takes one humidity
  (:data:`RH_SET`) and needs no PROFILE file, ``ray`` has no aerosol.
* **brdf** (``brdf.c``, brdf_opt = 7): Fresnel transmittance of the view and
  solar paths and the Morel f/Q table at the OCI chlorophyll. The
  chlorophyll comes from the final L2 Rrs, where l2gen iterates from the
  uncorrected nLw.

Inputs: the angles, position and Rrs of the matchup table, ``aot_865`` and
``angstrom`` of ``atmcorr_aerosol_v2.1.csv``, sea-level pressure and
wind from the MERRA-2 MET files, and RH from the PROFILE files. The pressure's correction for terrain
height is left out, as all matchups are at sea.

l2gen reports its model numbers 1-based (``aerosol.c``), so they index
``l2gen_budget.AER_MODELS`` after subtracting one.

The test compares every input and factor with ``l2gen`` on the 16 cycles of
the eight pairs already run. An ``l2gen`` run ``f_inputs`` writes the wind,
ozone, azimuth and chlorophyll, which the budget and probe runs lack.

Usage:
    python papers/bbp/Analysis/py/f_shortcut.py inputs   # the f_inputs runs (needs L1B)
    python papers/bbp/Analysis/py/f_shortcut.py          # the test
"""

from __future__ import annotations

import functools
import os
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pandas as pd

import fig_atmcorr as fa
import fig_offset as fo
import l2gen_budget as lb
import l2gen_humid as lh
import l2gen_run as lr
import l2gen_switches as lsw

# ── constants ─────────────────────────────────────────────────────────────────

SHARE = Path(os.environ.get("OS_COLOR", "/nonexistent")) / "ocssw" / "share"
#: Standard pressure (hPa), refractive index of water (``brdf.c``).
P0, NW = 1013.25, 4.0 / 3.0
#: Humidity (%) of the aerosol models of the ``fixed`` variant.
RH_SET = 80
#: Humidities (%) of the aerosol tables; l2gen sets RH >= 95 to 94 (aer_opt -18).
RH_TAB = (30, 50, 70, 75, 80, 85, 90, 95)
RH_CAP, RH_CAPPED = 95.0, 94.0
#: Fine-mode fractions of the models of one humidity.
FMF = ("95", "80", "50", "30", "20", "10", "05", "02", "01", "00")
#: Pass limit on |shortcut / l2gen − 1| at 442 nm (F13).
TOL = 0.02
WAVE = 442.0
#: Bands (nm) of the "worst band" report, gas-free only.
FIT_RANGE = lb.FIT_RANGE
PAIRS = tuple(lsw.PAIRS) + tuple(lsw.LR_ONLY_PAIRS)
INPUT_RUN = "f_inputs"
INPUT_PRODUCTS = ("Rrs windspeed zwind mwind ozone water_vapor pressure humidity solz senz "
                  "sena sola relaz chlor_a l2_flags")
#: Seconds of one OCI granule (1709 lines), for the time of the fitted line.
GRANULE_S, N_LINE = 300.0, 1709

OUT_DIR = lr.SCRUTINIZE / "f_estimates"
CSV = OUT_DIR / "f_shortcut_test.csv"
REPORT = OUT_DIR / "f_shortcut_report.txt"
FIG = fa.DEFAULT_OUT_DIR / "fig_f_shortcut_test.png"

# Fresnel solar-path coefficients of ``fresnel_sol`` (brdf.c): [wind][a..d][wave]
_FS_WAVE = np.array([412., 443., 490., 510., 555., 670.])
_FS_SIGMA = np.array([0.0, 0.1, 0.2, 0.3, 0.4])
_FS_C = np.array([
    [[-0.0087, -0.0122, -0.0156, -0.0163, -0.0172, -0.0172],
     [0.0638, 0.0415, 0.0188, 0.0133, 0.0048, -0.0003],
     [-0.0379, -0.0780, -0.1156, -0.1244, -0.1368, -0.1430],
     [-0.0311, -0.0427, -0.0511, -0.0523, -0.0526, -0.0478]],
    [[-0.0011, -0.0037, -0.0068, -0.0077, -0.0090, -0.0106],
     [0.0926, 0.0746, 0.0534, 0.0473, 0.0368, 0.0237],
     [-5.3e-4, -0.0371, -0.0762, -0.0869, -0.1048, -0.1260],
     [-0.0205, -0.0325, -0.0438, -0.0465, -0.0506, -0.0541]],
    [[6.8e-5, -0.0018, -0.0011, -0.0012, -0.0015, -0.0013],
     [0.1150, 0.1115, 0.1075, 0.1064, 0.1044, 0.1029],
     [0.0649, 0.0379, 0.0342, 0.0301, 0.0232, 0.0158],
     [0.0065, -0.0039, -0.0036, -0.0047, -0.0062, -0.0072]],
    [[-0.0088, -0.0097, -0.0104, -0.0106, -0.0110, -0.0111],
     [0.0697, 0.0678, 0.0657, 0.0651, 0.0640, 0.0637],
     [0.0424, 0.0328, 0.0233, 0.0208, 0.0166, 0.0125],
     [0.0047, 0.0013, -0.0016, -0.0022, -0.0031, -0.0036]],
    [[-0.0081, -0.0089, -0.0096, -0.0098, -0.0101, -0.0104],
     [0.0482, 0.0466, 0.0450, 0.0444, 0.0439, 0.0434],
     [0.0290, 0.0220, 0.0150, 0.0131, 0.0103, 0.0070],
     [0.0029, 0.0004, -0.0017, -0.0022, -0.0029, -0.0033]]])


# ── tables ────────────────────────────────────────────────────────────────────

@functools.lru_cache(maxsize=1)
def sensor_info() -> pd.DataFrame:
    """``wave, F0, Tau_r`` of the 286 bands (``msl12_sensor_info.dat``)."""
    txt = (SHARE / "oci" / "msl12_sensor_info.dat").read_text()
    out = {}
    for key, name in (("Lambda", "wave"), ("F0", "F0"), ("Tau_r", "Tau_r")):
        m = re.findall(rf"^{key}\((\d+)\)\s*=\s*([\d.eE+-]+)", txt, re.M)
        out[name] = pd.Series({int(i): float(v) for i, v in m})
    return pd.DataFrame(out).sort_index().reset_index(drop=True)


def band_index(wave: np.ndarray) -> np.ndarray:
    """Index of each Rrs band in the 286-band list.

    The L2 files give the band centres rounded to 1 nm (``wavelength_3d``).
    """
    w = sensor_info()["wave"].to_numpy()
    k = np.array([int(np.argmin(np.abs(np.rint(w) - x))) for x in wave])
    if np.abs(np.rint(w[k]) - wave).max() > 0 or len(set(k)) != len(k):
        raise RuntimeError("Rrs bands are not in the sensor table")
    return k


@functools.lru_cache(maxsize=1)
def _rayleigh_luts(waves: tuple) -> dict:
    """Stokes I of the Rayleigh tables: ``i[band, sigma, solz, m, senz]`` and the axes."""
    out = {"i": []}
    for lam in waves:
        # the file names hold the rounded band centre, as the L2 does
        f = SHARE / "oci" / "rayleigh" / f"rayleigh_oci_{int(round(lam))}_iqu.nc"
        with netCDF4.Dataset(f) as nc:
            out["i"].append(np.asarray(nc["stokes_i_rayleigh"][..., 0], float))
            axes = {k: np.asarray(nc[v][:], float) for k, v in
                    (("sigma", "wave_mean_square_slope"), ("solz", "solar_zenith"),
                     ("senz", "sensor_zenith"))}
        for k, v in axes.items():
            if k in out and not np.array_equal(out[k], v):
                raise RuntimeError(f"{f.name}: {k} axis differs")
            out[k] = v
    out["i"] = np.array(out["i"])
    return out


@functools.lru_cache(maxsize=None)
def _aer_model(name: str) -> dict:
    """The diffuse-transmittance PCA tables of one aerosol model."""
    with netCDF4.Dataset(SHARE / "oci" / "aerosol" / f"aerosol_oci_{name}.nc") as nc:
        return {"tau": np.asarray(nc["aerosol_optical_thickness"][:], float),
                "senz": np.asarray(nc["sensor_zenith"][:], float),
                "score": np.asarray(nc["diffuse_transmittance_score"][:], float),
                "comp": np.asarray(nc["diffuse_transmittance_component"][:], float),
                "mean": np.asarray(nc["diffuse_transmittance_mean"][:], float),
                "angstrom": float(nc["angstrom"][...])}


@functools.lru_cache(maxsize=1)
def _foq() -> dict:
    """The hyperspectral Morel f/Q table and its axes."""
    with netCDF4.Dataset(SHARE / "common" / "morel_fq_hyperspectral_2026.nc") as nc:
        return {k: np.asarray(nc[k][:], float) for k in
                ("foq", "wave", "solz", "chl", "senz", "phi")}


def _bracket(x: np.ndarray, v: float) -> tuple[int, float]:
    """Lower index and weight of the upper point; extrapolates linearly outside."""
    i = int(np.clip(np.searchsorted(x, v, side="right") - 1, 0, len(x) - 2))
    return i, float((v - x[i]) / (x[i + 1] - x[i]))


# ── the four factors ──────────────────────────────────────────────────────────

def rayleigh_reflectance(wave, solz, senz, dphi, pr, ws) -> np.ndarray:
    """rho P = Lr / (F0 fsol) at the bands ``wave`` (``rayleigh.c``).

    ``dphi`` is sensor minus solar azimuth (deg); l2gen's relative azimuth is
    ``dphi`` − 180.
    """
    lut = _rayleigh_luts(tuple(wave))
    s, h = _bracket(lut["sigma"], 0.0731 * np.sqrt(ws))
    i, p = _bracket(lut["solz"], solz)
    j, q = _bracket(lut["senz"], senz)
    c = lut["i"][:, s:s + 2, i:i + 2, :, j:j + 2]
    c = np.einsum("bsimj,s,i,j->bm", c, [1 - h, h], [1 - p, p], [1 - q, q])
    rho = c @ np.cos(np.radians(dphi - 180.0) * np.arange(3))
    # Wang (2004) pressure correction
    tau = sensor_info()["Tau_r"].to_numpy()[band_index(wave)]
    m = 1 / np.cos(np.radians(solz)) + 1 / np.cos(np.radians(senz))
    x = (-(0.6543 - 1.608 * tau) + (0.8192 - 1.2541 * tau) * np.log(m)) * tau * m
    return rho * (1 - np.exp(-x * pr / P0)) / (1 - np.exp(-x))


def _model_trans(name: str, theta: float, taua: float) -> np.ndarray:
    """Diffuse transmittance of one model at 286 bands, standard pressure."""
    a = _aer_model(name)
    i, r = _bracket(a["tau"], taua)
    j, p = _bracket(a["senz"], theta)
    s = np.einsum("tac,t,a->c", a["score"][i:i + 2, j:j + 2], [1 - r, r], [1 - p, p])
    return np.exp(s @ a["comp"] + a["mean"])


def transmittance(wave, theta, pr, taua, models: tuple, ratio: float) -> np.ndarray:
    """t_sol or t_sen at zenith ``theta`` for a model pair (``diff_tran_pca``)."""
    k = band_index(wave)
    t = ((1 - ratio) * _model_trans(models[0], theta, taua)
         + ratio * _model_trans(models[1], theta, taua))[k]
    tau = sensor_info()["Tau_r"].to_numpy()[k]
    return t * np.exp(-0.5 * tau / np.cos(np.radians(theta)) * (pr / P0 - 1))


def rayleigh_transmittance(wave, theta, pr) -> np.ndarray:
    """The aerosol-free exp(−τ_r/(2μ)), l2gen's own first guess (``atmocor1.c``)."""
    tau = sensor_info()["Tau_r"].to_numpy()[band_index(wave)]
    return np.exp(-0.5 * tau * pr / P0 / np.cos(np.radians(theta)))


def aerosol_sets(angstrom: float, rh: float) -> list[tuple]:
    """``(weight, models, ratio)`` of the one or two table humidities around ``rh``."""
    rh = RH_CAPPED if rh >= RH_CAP else max(rh, RH_TAB[0])
    i, w = _bracket(np.array(RH_TAB, float), rh)
    return [(wt, *model_pair(angstrom, RH_TAB[k])) for k, wt in ((i, 1 - w), (i + 1, w))
            if wt > 0]


def model_pair(angstrom: float, rh: int) -> tuple[tuple, float]:
    """The two models of humidity ``rh`` that bracket ``angstrom``, and the ratio."""
    names = [f"r{rh}f{f}" for f in FMF]
    ang = np.array([_aer_model(n)["angstrom"] for n in names])      # decreasing
    a = float(np.clip(angstrom, ang.min(), ang.max()))
    i, w = _bracket(ang[::-1], a)
    n = names[::-1]
    return (n[i], n[i + 1]), w


def chl_oci(wave, rrs) -> float:
    """OCI chlorophyll of ``get_chl.c`` (Hu index blended with OC4)."""
    def at(lam):
        return float(rrs[int(np.argmin(np.abs(wave - lam)))])
    r443, r555, r670 = at(442.33), at(555.04), at(669.52)
    ci = 0.0
    if r555 > 0 and r443 > 0:
        ci = min(r555 - (r443 + (555 - 443) / (670 - 443) * (r670 - r443)), 0.0)
    hu = float(np.clip(10 ** (-0.4287 + 230.47 * ci), 0.001, 1000))
    if hu <= 0.25:
        return hu
    a = (0.32814, -3.20725, 3.22969, -1.36769, -0.81739)
    x = np.log10(max(r443, at(490), at(510)) / r555)
    oc4 = float(np.clip(10 ** np.polyval(a[::-1], x), 0.001, 1000))
    if hu >= 0.35:
        return oc4
    return hu * (0.35 - hu) / 0.10 + oc4 * (hu - 0.25) / 0.10


def _foq_at(wave, solz, senzp, phi, chl) -> np.ndarray:
    """f/Q at the table band nearest each of ``wave`` (``foqint_morel``)."""
    t = _foq()
    lchl = np.log(t["chl"])
    ij = [_bracket(t["solz"], solz), _bracket(lchl, np.clip(np.log(chl), lchl[0], lchl[-1])),
          _bracket(t["senz"], max(senzp, t["senz"][0])), _bracket(t["phi"], phi)]
    (i, a), (j, b), (k, c), (l, d) = ij
    sub = t["foq"][:, i:i + 2, j:j + 2, k:k + 2, l:l + 2]
    f = np.einsum("wscnp,s,c,n,p->w", sub, [1 - a, a], [1 - b, b], [1 - c, c], [1 - d, d])
    centre = sensor_info()["wave"].to_numpy()[band_index(wave)]
    return f[[int(np.argmin(np.abs(t["wave"] - x))) for x in centre]]


def brdf(wave, solz, senz, dphi, ws, chl) -> np.ndarray:
    """The BRDF factor of brdf_opt = 7 (``ocbrdf``)."""
    # view path: Fresnel transmittance relative to nadir
    mu = np.cos(np.radians(senz))
    sq = np.sqrt(NW**2 - 1 + mu**2)
    r2 = ((mu - sq) / (mu + sq)) ** 2
    q1 = (1 - mu**2 - mu * sq) / (1 - mu**2 + mu * sq)
    view = 0.9795218 / (1 - r2 * (q1**2 + 1) / 2)
    # solar path: polynomial in ln(cos solz), linear in sigma, nearest band
    x = np.log(np.cos(np.radians(min(solz, 80.0))))
    s, h = _bracket(_FS_SIGMA, 0.0731 * np.sqrt(max(ws, 0.0)))
    poly = 1 + np.einsum("spw,p->sw", _FS_C, x ** np.arange(1, 5))
    k = [int(np.argmin(np.abs(_FS_WAVE - lam)))
         for lam in sensor_info()["wave"].to_numpy()[band_index(wave)]]
    sun = ((1 - h) * poly[s] + h * poly[s + 1])[k]
    # Morel f/Q, sun overhead and nadir view over the actual geometry
    senzp = np.degrees(np.arcsin(np.sin(np.radians(senz)) / NW))
    phi = abs((dphi - 180.0 + 180.0) % 360.0 - 180.0)
    foq = _foq_at(wave, 0.0, 0.0, 0.0, chl) / _foq_at(wave, solz, senzp, phi, chl)
    return view * sun * foq


# ── inputs ────────────────────────────────────────────────────────────────────

def met_inputs(start, t, lat: float, lon: float) -> dict:
    """Sea-level pressure (hPa), wind speed (m/s) and ozone (DU) from the MET files.

    Bilinear in position and linear in time, the wind component by component,
    as ``anc_acq_lin`` does. The two files bracket the granule's ``start``; a
    line at ``t`` later than the second file takes that file's value.
    """
    start, t = (x.tz_localize(None) if x.tzinfo else x
                for x in (pd.Timestamp(start), pd.Timestamp(t)))
    n = lh.anc_names(start)
    files = (n["met1"], n["met2"])
    v = {k: [] for k in ("SLP", "U10M", "V10M", "TO3")}
    for f in files:
        with netCDF4.Dataset(lr.ANC_DIR / f) as nc:
            la, lo = np.asarray(nc["lat"][:], float), np.asarray(nc["lon"][:], float)
            for k in v:
                fld = np.ma.filled(nc[k][:].astype(float), np.nan)
                v[k].append(lh._interp_grid(la, lo, fld, lat, lon))  # pylint: disable=protected-access
    t = min(t, lh._file_time(files[1]))                   # pylint: disable=protected-access
    x = {k: lh._time_interp(t, files[0], a, files[1], b)             # pylint: disable=protected-access
         for k, (a, b) in v.items()}
    return {"pressure": x["SLP"] / 100, "windspeed": float(np.hypot(x["U10M"], x["V10M"])),
            "ozone": x["TO3"]}


@functools.lru_cache(maxsize=1)
def tables() -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """The matchup table with ``aot_865`` and ``angstrom``; the L2 bands and Rrs."""
    df = lh.load()
    _, spec = fo.load_table()
    aer = pd.read_csv(fa.CACHE_AER)[["matchup_id", "aot_865", "angstrom"]]
    df = df.merge(aer.drop_duplicates("matchup_id"), on="matchup_id", how="left")
    pos = pd.Series(np.arange(len(spec["matchup_id"])), index=spec["matchup_id"])
    return df, spec["wave"], spec["rrs"][pos[df["matchup_id"]].to_numpy()]


def shortcut_inputs(wmo: int, cycle: int) -> dict:
    """Every input of the shortcut for one matchup (no L1B, no l2gen)."""
    df, w, rrs = tables()
    i = int(np.flatnonzero((df["wmo"] == wmo) & (df["cycle"] == cycle))[0])
    r = df.iloc[i]
    # the fitted line's time within the granule
    t = r["t"] + pd.Timedelta(seconds=GRANULE_S * r["ix"] / N_LINE)
    return {"solz": r["theta_s"], "senz": r["theta_v"], "dphi": r["dphi"],
            "aot_865": r["aot_865"], "angstrom": r["angstrom"],
            "chl": chl_oci(w, rrs[i]), "wave_l2": w, "Rrs": rrs[i],
            "rh": lh.humidity(r["t"], r["lat"], r["lon"], keys=("rh925",))["rh925"],
            **met_inputs(r["t"], t, r["lat"], r["lon"])}


def shortcut(wave, x: dict, aerosol: str = "rh") -> dict:
    """Lr_Rrs and its factors at ``wave`` from the inputs ``x``.

    ``aerosol``: ``rh`` (models bracketing the L2 angstrom at the pixel's
    RH), ``fixed`` (the same at :data:`RH_SET`), ``ray`` (aerosol-free), or
    ``models`` (x's own ``models`` and ``ratio``, the retrieved pair).
    """
    out = {"rho": rayleigh_reflectance(wave, x["solz"], x["senz"], x["dphi"],
                                       x["pressure"], x["windspeed"]),
           "brdf": brdf(wave, x["solz"], x["senz"], x["dphi"], x["windspeed"], x["chl"])}
    sets = ([] if aerosol == "ray" else
            [(1.0, x["models"], x["ratio"])] if aerosol == "models" else
            aerosol_sets(x["angstrom"], RH_SET if aerosol == "fixed" else x["rh"]))
    for k, th in (("t_sol", x["solz"]), ("t_sen", x["senz"])):
        out[k] = (rayleigh_transmittance(wave, th, x["pressure"]) if aerosol == "ray" else
                  sum(wt * transmittance(wave, th, x["pressure"], x["aot_865"], m, q)
                      for wt, m, q in sets))
    out["Lr_Rrs"] = (out["rho"] * out["brdf"]
                     / (np.cos(np.radians(x["solz"])) * out["t_sol"] * out["t_sen"]))
    return out


# ── the truth ─────────────────────────────────────────────────────────────────

def run_inputs():
    """The ``f_inputs`` run of the 16 cycles (kept if on disk)."""
    for wmo, cyc in test_cycles():
        if not (lr.matchup_dir(wmo, cyc) / "runs" / INPUT_RUN / "l2.nc").exists():
            lr.run_l2gen(wmo, cyc, INPUT_RUN, products=INPUT_PRODUCTS)


def test_cycles() -> list[tuple[int, int]]:
    """The 16 cycles of the eight pairs."""
    return list(dict.fromkeys((w, c) for w, n, f in PAIRS for c in (n, f)))


def truth(wmo: int, cycle: int) -> dict:
    """l2gen's inputs, factors and Lr_Rrs at the fitted pixel."""
    b = lb.read_budget(wmo, cycle)
    i, j = lb._pixel(wmo, cycle)                       # pylint: disable=protected-access
    with netCDF4.Dataset(lr.matchup_dir(wmo, cycle) / "runs" / INPUT_RUN / "l2.nc") as nc:
        g = nc["geophysical_data"]
        if not np.array_equal(np.ma.filled(g["Rrs"][i, j].astype(float), np.nan), b["Rrs"],
                              equal_nan=True):
            raise RuntimeError(f"{wmo}/{cycle}: {INPUT_RUN} Rrs differs from the budget's")
        s = {k: float(g[k][i, j]) for k in
             ("windspeed", "ozone", "pressure", "solz", "senz", "sena", "sola", "chlor_a")}
    p = lsw.read_pixel(wmo, cycle, "sw_probe")
    k870 = int(np.argmin(np.abs(p["aot_wave"] - 870)))
    names = lb.AER_MODELS
    mu0 = np.cos(np.radians(s["solz"]))
    f0fsol = b["Es"] / (mu0 * b["t_sol"] * b["tg_sol"])
    # table F0 in mW cm^-2 um^-1, products in W m^-2 um^-1
    f0 = 10 * sensor_info()["F0"].to_numpy()[band_index(b["wave"])]
    return {"wave": b["wave"], "Rrs": b["Rrs"], "rho": b["Lr"] / f0fsol, "t_sol": b["t_sol"],
            "t_sen": b["t_sen"], "brdf": b["brdf"], "tg_sol": b["tg_sol"],
            "fsol": f0fsol / f0, "Lr_Rrs": lb.to_rrs_units(b)["terms"]["Lr"],
            # l2gen's own inputs, in the shortcut's form
            "x": {"solz": s["solz"], "senz": s["senz"], "dphi": s["sena"] - s["sola"],
                  "pressure": s["pressure"], "windspeed": s["windspeed"],
                  "ozone": s["ozone"], "chl": s["chlor_a"],
                  "aot_865": b["aot_865"], "angstrom": b["angstrom"],
                  "aot_870": p["aot"][k870], "rh": b["humidity"],
                  # 1-based numbers; the models of the lower table humidity only
                  "models": (names[int(p["aer_model_min"]) - 1],
                             names[int(p["aer_model_max"]) - 1]),
                  "ratio": p["aer_model_ratio"]}}


# ── the test ──────────────────────────────────────────────────────────────────

#: Runs of the test: name -> (inputs from, aerosol treatment).
VARIANTS = {"shortcut": ("own", "rh"), "fixed": ("own", "fixed"), "ray": ("own", "ray"),
            # l2gen's inputs and retrieved models: tests the code alone
            "code": ("l2gen", "models")}


def test() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """``(inputs, cycles, spectra)`` of the 16 cycles."""
    ti, tc, spec = [], [], {}
    for wmo, cyc in test_cycles():
        tr = truth(wmo, cyc)
        w, x = tr["wave"], shortcut_inputs(wmo, cyc)
        k = lb._band(w, WAVE)                          # pylint: disable=protected-access
        am = 1 / np.cos(np.radians(x["solz"])) + 1 / np.cos(np.radians(x["senz"]))
        fit = (fo.gas_free(pd.DataFrame({"airmass": [am]}), w)
               & (w >= FIT_RANGE[0]) & (w <= FIT_RANGE[1]))
        inp = {"wmo": wmo, "cycle": cyc}
        for key in ("solz", "senz", "dphi", "pressure", "windspeed", "ozone", "chl",
                    "rh", "aot_865", "angstrom"):
            inp[key], inp[f"d_{key}"] = tr["x"][key], x[key] - tr["x"][key]
        inp["d_dphi"] = (inp["d_dphi"] + 180) % 360 - 180
        ti.append(inp)
        row = {"wmo": wmo, "cycle": cyc, "Lr_l2gen": tr["Lr_Rrs"][k], "rh": tr["x"]["rh"],
               "aot_865": tr["x"]["aot_865"], "n_fit": int(fit.sum()),
               "fsol": np.median(tr["fsol"]), "fsol_spread": np.ptp(tr["fsol"][w < 700])}
        res = {}
        for name, (src, aer) in VARIANTS.items():
            xx = x if src == "own" else {**tr["x"], "aot_865": tr["x"]["aot_870"]}
            res[name] = shortcut(w, xx, aerosol=aer)
            r = res[name]["Lr_Rrs"] / tr["Lr_Rrs"] - 1
            row[f"err_{name}"] = r[k]
            m = np.flatnonzero(fit)
            q = m[np.argmax(np.abs(r[m]))]
            row[f"worst_{name}"], row[f"worst_nm_{name}"] = r[q], w[q]
            for fac in ("rho", "t_sol", "t_sen", "brdf"):
                row[f"{fac}_{name}"] = res[name][fac][k] / tr[fac][k] - 1
        row["Lr_shortcut"] = res["shortcut"]["Lr_Rrs"][k]
        tc.append(row)
        spec[(wmo, cyc)] = {"wave": w, "fit": fit, "truth": tr, "own": x, **res}
    return pd.DataFrame(ti), pd.DataFrame(tc), spec


def pair_f(spec: dict) -> pd.DataFrame:
    """``f`` at 442 nm of the eight pairs: l2gen, shortcut, and ray-only (%).

    The l2gen ``f`` uses the budget runs. The shortcut takes the offset from
    the NASA L2 Rrs of the matchup table, as prompt 3 will.
    """
    rows = []
    for wmo, near, far in PAIRS:
        a, b = spec[(wmo, near)], spec[(wmo, far)]
        k = lb._band(a["wave"], WAVE)                  # pylint: disable=protected-access
        wl = a["own"]["wave_l2"]
        kl = int(np.argmin(np.abs(wl - a["wave"][k])))
        off = a["truth"]["Rrs"][k] - b["truth"]["Rrs"][k]
        off_l2 = a["own"]["Rrs"][kl] - b["own"]["Rrs"][kl]
        rows.append({"pair": f"{wmo}/{near}-{far}", "offset_1e5": 1e5 * off,
                     "offset_l2_1e5": 1e5 * off_l2,
                     "f_l2gen": 100 * off / a["truth"]["Lr_Rrs"][k],
                     "f_shortcut": 100 * off_l2 / a["shortcut"]["Lr_Rrs"][k],
                     "f_fixed": 100 * off_l2 / a["fixed"]["Lr_Rrs"][k],
                     "f_ray": 100 * off_l2 / a["ray"]["Lr_Rrs"][k]})
    out = pd.DataFrame(rows)
    out["diff"] = out["f_shortcut"] - out["f_l2gen"]
    return out


def report_text(ti: pd.DataFrame, tc: pd.DataFrame, fp: pd.DataFrame) -> str:
    """The test as text."""
    pct = {c: "{:+.2f}".format for c in tc.columns if c.split("_")[0] in
           ("err", "worst", "rho", "t", "brdf") and "nm" not in c}
    t = tc.copy()
    t[list(pct)] *= 100
    t["Lr_l2gen"] *= 1e5
    t["Lr_shortcut"] *= 1e5
    ids = ["wmo", "cycle"]
    L = ["Inputs: l2gen's value, and shortcut minus l2gen (d_)", ti.round(3).to_string(index=False),
         "", "Lr in Rrs units (1e-5 sr^-1) at 442 nm; shortcut/l2gen - 1 in %",
         t[ids + ["Lr_l2gen", "Lr_shortcut", "err_shortcut", "worst_shortcut",
                  "worst_nm_shortcut", "err_fixed", "worst_fixed", "err_ray", "worst_ray",
                  "err_code", "worst_code"]].round({"Lr_l2gen": 1, "Lr_shortcut": 1}).to_string(index=False, formatters=pct),
         "", "Each factor at 442 nm, computed/l2gen - 1 in %",
         t[ids + [f"{f}_{v}" for v in VARIANTS for f in ("rho", "t_sol", "t_sen", "brdf")]]
         .to_string(index=False, formatters=pct), "",
         "Es / (F0 mu0 t_sol tg_sol) = fsol: spread over the bands below 700 nm "
         f"at most {tc['fsol_spread'].max():.1e}; fsol {tc['fsol'].min():.4f}-{tc['fsol'].max():.4f}",
         "", "f at 442 nm (%)", fp.round(3).to_string(index=False), ""]
    worst = tc["err_shortcut"].abs().max()
    L.append(f"Pass limit {TOL:.0%} at 442 nm on all {len(tc)} cycles: largest error "
             f"{worst:.2%} -> {'PASS' if worst <= TOL else 'FAIL'}; largest over the gas-free "
             f"bands {tc['worst_shortcut'].abs().max():.2%}. Fixed humidity: "
             f"{tc['err_fixed'].abs().max():.2%}; no aerosol: {tc['err_ray'].abs().max():.2%}")
    return "\n".join(L)


def fig_test(spec: dict, fp: pd.DataFrame):
    """Shortcut / l2gen − 1 against wavelength, and ``f`` against ``f``."""
    with plt.rc_context(fa.frs.RC):
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), constrained_layout=True)
        for ax, name, title in ((axes[0], "shortcut", "Shortcut"),
                                (axes[1], "ray", "Shortcut without aerosol")):
            for s in spec.values():
                y = 100 * (s[name]["Lr_Rrs"] / s["truth"]["Lr_Rrs"] - 1)
                m = (s["wave"] >= 400) & (s["wave"] <= 700)
                ax.plot(s["wave"][m], y[m], color="#257de0", lw=1.5, alpha=0.6)
            ax.axhspan(-100 * TOL, 100 * TOL, color="0.92", zorder=0)
            ax.axhline(0, color="0.4", lw=0.8)
            ax.axvline(WAVE, color="0.4", lw=0.8, ls=":")
            ax.set(xlim=(400, 700), xlabel="Wavelength (nm)", title=title,
                   ylabel=r"$L_r$ in $R_{rs}$ units: shortcut / l2gen $-$ 1 (%)")
        ax = axes[2]
        lim = (min(fp["f_l2gen"].min(), 0) - 0.6, fp["f_l2gen"].max() + 0.6)
        ax.plot(lim, lim, color="0.4", lw=0.8)
        ax.plot(fp["f_l2gen"], fp["f_shortcut"], "o", ms=8, color="#257de0")
        ax.set(xlim=lim, ylim=lim, xlabel="f from l2gen (%)", ylabel="f from the shortcut (%)",
               title="The eight pairs")
        ax.set_aspect("equal")
    return fig


def main(step: str = "test"):
    """``inputs``: the l2gen runs with the inputs; ``test``: the comparison."""
    if step == "inputs":
        run_inputs()
        return
    if step != "test":
        raise ValueError(f"Unknown step {step!r}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ti, tc, spec = test()
    fp = pair_f(spec)
    tc.to_csv(CSV, index=False)
    txt = report_text(ti, tc, fp)
    REPORT.write_text(txt + "\n")
    print(txt)
    fig = fig_test(spec, fp)
    fig.savefig(FIG, dpi=200)
    plt.close(fig)
    print(f"✓ {CSV}\n✓ {REPORT}\n✓ {FIG}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
