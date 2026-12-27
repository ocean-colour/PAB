"""
The flag box of every matchup, and the cloud measures in km
(``papers/bbp/prompts/clouds.md``, Prompts/Analysis, prompt 1).

``run`` reads, from the NASA L2 file of each matchup, ``l2_flags`` and the
latitude and longitude in a box of ± 50 scans and ± 50 pixels around the fitted
pixel (remote reads, :data:`N_PROC` processes, one open per granule). The boxes
go to one HDF5 file, written by the parent process only. ``STATUS`` gets one
line per matchup. A re-run skips what is done and tries the failures again.

``measures`` turns the boxes into ``cloud_measures.csv``, one row per matchup:

* ``d_cloud_km``: distance to the nearest ``CLDICE`` pixel; ``d_cloud_pix``
  its distance in pixels, ``di`` and ``dj`` its offset in scans and pixels.
  ``no_cloud`` is True when the box holds none. ``d_edge_km`` is the distance
  to the nearest unread pixel (box, swath or granule edge): a cloud
  farther than that may not be the nearest one (``d_censored``);
* ``cf50``: ``CLDICE`` fraction of the pixels within 50 km (the measure of P1);
* ``cf_a_b``: the same in rings of a to b km, and ``stray_``, ``hilt_`` and
  ``std_`` for ``STRAYLIGHT``, ``HILT`` and any bit of the standard mask;
* ``adj2``, ``adj5``, ``adj10``: the sum for adjacency, the mean of
  exp(-d/s) over cloud pixels within 25 km divided by its mean over all
  pixels within 25 km, for s = 2, 5 and 10 km;
* ``cloud_axis`` (scan or track) and ``cloud_sunside``;
* ``km_track`` and ``km_scan``: the pixel steps along the track and along the
  scan at the fitted pixel; ``tilt_slew`` marks a change of tilt;
* ``miss_*``: the part of a ring or disc that lies outside the box. It is
  counted on the grid of the fitted pixel continued beyond the edge. A ring is
  left empty when more than :data:`MAX_MISS` is missing, or when it holds no
  pixel besides the fitted one.

Fractions are of pixels, not of area. No Rrs, R or bbp is used here.

Usage:
    python papers/bbp/Analysis/py/cloud_flags.py run [limit] | status | selftest
    python papers/bbp/Analysis/py/cloud_flags.py measures | report | figure
"""

from __future__ import annotations

import csv
import multiprocessing as mp
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import f_table as ft
import fig_atmcorr as fa
import fig_red_scan as frs
import l2gen_run as lr
import l2gen_samescan as ls
from pab.pace import flags

# ── constants ─────────────────────────────────────────────────────────────────

OUT_DIR = lr.SCRUTINIZE / "clouds"
BOXES = OUT_DIR / "cloud_boxes.h5"
STATUS = OUT_DIR / "cloud_flags_status.csv"
CSV = OUT_DIR / "cloud_measures.csv"
REPORT = OUT_DIR / "cloud_flags_report.txt"
FIG = frs.DEFAULT_OUT_DIR / "fig_cloud_measures.png"
STATUS_COLS = ("matchup_id", "ok", "read_s", "error")

HALF = lr.HALF_BOX
SIDE = 2 * HALF + 1
#: Reader processes, and attempts per granule.
N_PROC = 10
N_TRY = 3
#: Value of ``l2_flags`` outside the granule (``valid`` tells them apart too).
OUTSIDE = 0

R_EARTH = 6371.0
RINGS = ((0, 3), (3, 5), (5, 10), (10, 15), (15, 25), (25, 50))
R_DISC = 50.0
R_ADJ = 25.0
ADJ_SCALES = (2, 5, 10)
MAX_MISS = 0.25
#: While OCI changes its tilt, near the equator, the scans lie 2-5 km apart and
#: not 1.2 km: above this scan step (km) ``tilt_slew`` is True, and cloud
#: between the scans is not seen.
SLEW_KM = 1.3
#: Bit masks behind the column prefixes.
BITS = {"cf": ft.CLDICE, "stray": flags.flag_value(["STRAYLIGHT"]),
        "hilt": flags.flag_value(["HILT"]), "std": ft.FLAGGED}
LAND = flags.flag_value(["LAND"])


# ── remote read ───────────────────────────────────────────────────────────────

def _init():
    """One Earthdata session per reader process."""
    global _SESS                                   # pylint: disable=global-statement
    _SESS = fa._session()                          # pylint: disable=protected-access


def read_granule(url: str, rows: list[tuple]) -> list[dict]:
    """Boxes of the matchups ``rows`` = (index, matchup_id, ix, iy) of one granule."""
    global _SESS                                   # pylint: disable=global-statement
    err = ""
    t0 = time.time()
    for attempt in range(N_TRY):
        t0 = time.time()
        try:
            out = []
            with _SESS.open(url, block_size=fa.BLOCK_SIZE, cache_type=fa.CACHE_TYPE) as f, \
                    h5py.File(f, "r") as h:
                v = {"flags": h["geophysical_data/l2_flags"],
                     "lat": h["navigation_data/latitude"],
                     "lon": h["navigation_data/longitude"]}
                n_line, n_pix = v["flags"].shape
                for k, mid, ix, iy in rows:
                    i0, i1 = max(0, ix - HALF), min(n_line, ix + HALF + 1)
                    j0, j1 = max(0, iy - HALF), min(n_pix, iy + HALF + 1)
                    at = (slice(i0 - ix + HALF, i1 - ix + HALF),
                          slice(j0 - iy + HALF, j1 - iy + HALF))
                    box = {"flags": np.full((SIDE, SIDE), OUTSIDE, np.int32),
                           "lat": np.full((SIDE, SIDE), np.nan, np.float32),
                           "lon": np.full((SIDE, SIDE), np.nan, np.float32)}
                    for name, d in v.items():
                        box[name][at] = d[i0:i1, j0:j1]
                    for name in ("lat", "lon"):    # fill value -999
                        box[name][box[name] < -900] = np.nan
                    out.append({"k": k, "matchup_id": mid, "n_line": n_line, "n_pix": n_pix,
                                "scan_time": float(h["scan_line_attributes/time"][ix]), **box})
            dt = (time.time() - t0) / len(rows)
            return [{**o, "read_s": round(dt, 1), "error": ""} for o in out]
        except Exception as e:  # pylint: disable=broad-except
            err = f"{type(e).__name__}: {e}"[:200].replace("\n", " ")
            time.sleep(5 * (attempt + 1))
            try:
                _init()
            except Exception as e2:  # pylint: disable=broad-except
                err += f" | login: {type(e2).__name__}"
    return [{"k": r[0], "matchup_id": r[1], "read_s": round(time.time() - t0, 1),
             "error": err} for r in rows]


def open_cache(ids: list[str]) -> h5py.File:
    """The box file, made on the first run; rows follow the matchup table."""
    if BOXES.exists():
        h = h5py.File(BOXES, "r+")
        if [i.decode() for i in h["matchup_id"][:]] != ids:
            h.close()
            raise RuntimeError(f"{BOXES} was made from another matchup table")
        return h
    n = len(ids)
    h = h5py.File(BOXES, "w")
    h["matchup_id"] = np.array(ids, dtype="S")
    kw = {"chunks": (1, SIDE, SIDE), "compression": "gzip", "shuffle": True}
    h.create_dataset("flags", (n, SIDE, SIDE), "i4", fillvalue=OUTSIDE, **kw)
    h.create_dataset("lat", (n, SIDE, SIDE), "f4", fillvalue=np.nan, **kw)
    h.create_dataset("lon", (n, SIDE, SIDE), "f4", fillvalue=np.nan, **kw)
    for name in ("n_line", "n_pix"):
        h.create_dataset(name, (n,), "i4")
    h.create_dataset("scan_time", (n,), "f8", fillvalue=np.nan)
    h.create_dataset("done", (n,), "i1")
    return h


def run(limit: int | None = None):
    """Read every box not yet in the cache (failures again)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = ls.load()
    h = open_cache(df["matchup_id"].tolist())
    todo = df.assign(k=np.arange(len(df)))[h["done"][:] == 0]
    todo = todo.iloc[:limit] if limit else todo
    jobs = [(url, list(zip(g["k"], g["matchup_id"], g["ix"], g["iy"])))
            for url, g in todo.groupby("url")]
    print(f"{int(h['done'][:].sum())} cached, {len(todo)} to read "
          f"in {len(jobs)} granules", flush=True)
    new = not STATUS.exists()
    n = bad = 0
    t0 = time.time()
    with h, open(STATUS, "a", newline="", encoding="utf-8") as fh, \
            ProcessPoolExecutor(N_PROC, mp_context=mp.get_context("spawn"),
                                initializer=_init) as ex:
        w = csv.DictWriter(fh, fieldnames=STATUS_COLS)
        if new:
            w.writeheader()
        for fut in as_completed([ex.submit(read_granule, *j) for j in jobs]):
            for o in fut.result():
                n += 1
                if o["error"]:
                    bad += 1
                else:
                    for name in ("flags", "lat", "lon", "n_line", "n_pix", "scan_time"):
                        h[name][o["k"]] = o[name]
                    h.flush()
                    h["done"][o["k"]] = 1          # only after the data
                    h.flush()
                w.writerow({"matchup_id": o["matchup_id"], "ok": int(not o["error"]),
                            "read_s": o["read_s"], "error": o["error"]})
                fh.flush()
            if n % 50 < 2:
                print(f"  {n}/{len(todo)} read, {bad} failed, {time.time() - t0:.0f} s",
                      flush=True)
    print(f"done: {n} tried, {bad} failed, {time.time() - t0:.0f} s", flush=True)


def status():
    """How much of the reading is done (from the status file)."""
    s = pd.read_csv(STATUS).drop_duplicates("matchup_id", keep="last")
    print(f"{int(s['ok'].sum())} read, {int((s['ok'] == 0).sum())} failed; "
          f"median {s['read_s'].median():.1f} s per matchup")
    if (s["ok"] == 0).any():
        print(s[s["ok"] == 0].to_string(index=False))


# ── geometry ──────────────────────────────────────────────────────────────────

def distance_bearing(lat0, lon0, lat, lon):
    """Great-circle distance (km) and bearing (deg from north, clockwise)."""
    p0, p = np.radians(lat0), np.radians(lat)
    dl = np.radians(((lon - lon0) + 180) % 360 - 180)      # safe at the date line
    a = np.sin((p - p0) / 2)**2 + np.cos(p0) * np.cos(p) * np.sin(dl / 2)**2
    d = 2 * R_EARTH * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    b = np.arctan2(np.sin(dl) * np.cos(p),
                   np.cos(p0) * np.sin(p) - np.sin(p0) * np.cos(p) * np.cos(dl))
    return d, np.degrees(b) % 360


def sun_angles(t: pd.Timestamp, lat: float, lon: float) -> tuple[float, float]:
    """Solar zenith and azimuth (deg; azimuth from north, clockwise).

    The low-precision formulae of the Astronomical Almanac (about 0.01 deg).
    """
    n = t.timestamp() / 86400 + 2440587.5 - 2451545.0      # days from J2000
    g = np.radians((357.528 + 0.9856003 * n) % 360)
    lam = np.radians((280.460 + 0.9856474 * n) % 360
                     + 1.915 * np.sin(g) + 0.020 * np.sin(2 * g))
    eps = np.radians(23.439 - 4e-7 * n)
    ra = np.arctan2(np.cos(eps) * np.sin(lam), np.cos(lam))
    dec = np.arcsin(np.sin(eps) * np.sin(lam))
    gmst = (18.697374558 + 24.06570982441908 * n) % 24
    ha = np.radians(gmst * 15 + lon) - ra
    p = np.radians(lat)
    zen = np.arccos(np.sin(p) * np.sin(dec) + np.cos(p) * np.cos(dec) * np.cos(ha))
    az = np.arctan2(-np.sin(ha) * np.cos(dec),
                    np.cos(p) * np.sin(dec) - np.sin(p) * np.cos(dec) * np.cos(ha))
    return float(np.degrees(zen)), float(np.degrees(az) % 360)


def local_steps(d: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """East and north km of one scan and of one pixel, at the fitted pixel.

    The mean over the two neighbours, or the one that exists.
    """
    x, y = d * np.sin(np.radians(b)), d * np.cos(np.radians(b))
    out = []
    for di, dj in ((1, 0), (0, 1)):
        v = [s * np.array([x[HALF + s * di, HALF + s * dj], y[HALF + s * di, HALF + s * dj]])
             for s in (1, -1)]
        v = [k for k in v if np.isfinite(k).all()]
        out.append(np.mean(v, axis=0) if v else np.full(2, np.nan))
    return out[0], out[1]


def grid_distance(scan: np.ndarray, pix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Distances of the pixel grid continued past the box, and which are in it.

    The grid has the steps of the fitted pixel everywhere, so for a pixel near
    the swath edge, where the pixel size changes, the missing part is
    approximate.
    """
    n = int(np.ceil(1.5 * R_DISC / min(np.hypot(*scan), np.hypot(*pix)))) + HALF
    k = np.arange(-n, n + 1)
    di, dj = np.meshgrid(k, k, indexing="ij")
    d = np.hypot(di * scan[0] + dj * pix[0], di * scan[1] + dj * pix[1])
    inside = (np.abs(di) <= HALF) & (np.abs(dj) <= HALF)
    return d, (di[inside], dj[inside], inside)


# ── measures ──────────────────────────────────────────────────────────────────

def name_ring(a: int, b: int) -> str:
    """Column suffix of a ring."""
    return f"{a}_{b}"


def measure(v: np.ndarray, lat: np.ndarray, lon: np.ndarray, sun_az: float) -> dict:
    """The cloud measures of one box (see the module doc)."""
    c = (HALF, HALF)
    d, b = distance_bearing(lat[c], lon[c], lat, lon)
    ok = np.isfinite(d)                            # pixels that were read
    v = v.astype(np.int64) & 0xFFFFFFFF
    cloud = ok & ((v & BITS["cf"]) != 0)
    scan, pix = local_steps(d, b)
    out = {"km_track": np.hypot(*scan), "km_scan": np.hypot(*pix),
           "tilt_slew": bool(np.hypot(*scan) > SLEW_KM), "n_box": int(ok.sum()), "cloud_box": cloud.sum() / ok.sum(),
           "center_flagged": bool(v[c] & BITS["std"])}

    # the part of the plane that was not read, on the continued grid
    gd, (di, dj, inside) = grid_distance(scan, pix)
    read = np.zeros(gd.shape, bool)
    read[inside] = ok[di + HALF, dj + HALF]
    out["d_edge_km"] = gd[~read].min()

    # nearest cloud
    out["no_cloud"] = not cloud.any()
    if cloud.any():
        i, j = np.unravel_index(np.argmin(np.where(cloud, d, np.inf)), d.shape)
        di0, dj0 = int(i - HALF), int(j - HALF)
        # split the offset into km along the scan and along the track
        along_track, along_scan = np.linalg.solve(
            np.column_stack([scan, pix]),
            [d[i, j] * np.sin(np.radians(b[i, j])), d[i, j] * np.cos(np.radians(b[i, j]))])
        out.update(d_cloud_km=d[i, j], d_cloud_pix=np.hypot(di0, dj0), di=di0, dj=dj0,
                   d_censored=bool(d[i, j] > out["d_edge_km"]),
                   cloud_axis=("scan" if abs(along_scan * out["km_scan"])
                               >= abs(along_track * out["km_track"]) else "track"))
        sep = abs((b[i, j] - sun_az + 180) % 360 - 180)
        out.update(cloud_sun_sep=sep, cloud_sunside=bool(sep < 90))

    # disc and rings
    for (a, r2), tag in [((0, R_DISC), "50")] + [(r, name_ring(*r)) for r in RINGS]:
        m = ok & (d >= a) & (d < r2)
        g = (gd >= a) & (gd < r2)
        out[f"n_{tag}"] = int(m.sum())
        out[f"miss_{tag}"] = 1 - read[g].mean() if g.any() else np.nan
        # the fitted pixel is unflagged by construction: alone it is no measure
        use = m.sum() > (a == 0) and (tag == "50" or out[f"miss_{tag}"] <= MAX_MISS)
        for k, bit in BITS.items():
            nm = f"{k}{tag}" if tag == "50" else f"{k}_{tag}"
            out[nm] = float(np.mean((v[m] & bit) != 0)) if use else np.nan
        if tag == "50":
            out["land50"] = float(np.mean((v[m] & LAND) != 0))

    # weighted sums for adjacency
    m = ok & (d < R_ADJ)
    out["miss_adj"] = 1 - read[gd < R_ADJ].mean()
    for s in ADJ_SCALES:
        w = np.exp(-d[m] / s)
        out[f"adj{s}"] = float(np.sum(w * cloud[m]) / np.sum(w))
    return out


def measures() -> pd.DataFrame:
    """Build ``cloud_measures.csv`` from the cached boxes."""
    df = ls.load()
    aer = pd.read_csv(fa.CACHE_AER).set_index("matchup_id")
    keep = ["matchup_id", "wmo", "cycle", "granule", "ix", "iy", "back", "theta_s",
            "theta_v", "cloud_cover"]
    rows = []
    with h5py.File(BOXES, "r") as h:
        if [i.decode() for i in h["matchup_id"][:]] != df["matchup_id"].tolist():
            raise RuntimeError("the box file was made from another matchup table")
        done, n_line, st = h["done"][:], h["n_line"][:], h["scan_time"][:]
        for k, r in enumerate(df[keep].to_dict("records")):
            if not done[k]:
                rows.append({**r, "read_ok": False})
                continue
            lat, lon = h["lat"][k].astype(float), h["lon"][k].astype(float)
            t = pd.Timestamp(st[k], unit="s", tz="UTC")
            zen, az = sun_angles(t, lat[HALF, HALF], lon[HALF, HALF])
            rows.append({**r, "read_ok": True, "lat": lat[HALF, HALF], "lon": lon[HALF, HALF],
                         "scan_time": t.isoformat(), "n_line": n_line[k],
                         "sun_zen_calc": zen, "sun_az": az,
                         "l2_flags_same": int(aer.at[r["matchup_id"], "l2_flags"])
                         == int(h["flags"][k, HALF, HALF]) & 0xFFFFFFFF,
                         **measure(h["flags"][k], lat, lon, az)})
    out = pd.DataFrame(rows)
    out.to_csv(CSV, index=False)
    print(f"✓ {CSV} ({len(out)} rows, {out.shape[1]} columns)")
    return out


def selftest():
    """Known answers on a made-up 1.003 x 1.207 km grid at the equator.

    The steps keep every pixel off the ring limits."""
    i, j = np.meshgrid(np.arange(-HALF, HALF + 1), np.arange(-HALF, HALF + 1), indexing="ij")
    km = np.pi * R_EARTH / 180
    lat, lon = i * 1.003 / km, j * 1.207 / km
    v = np.zeros((SIDE, SIDE), np.int32)
    v[HALF, HALF + 6] = BITS["cf"]                 # 7.24 km east, along the scan
    v[HALF - 9, HALF] = BITS["cf"]                 # 9.03 km south, along the track
    m = measure(v, lat, lon, 80.0)
    assert np.isclose(m["d_cloud_km"], 6 * 1.207, atol=1e-3) and (m["di"], m["dj"]) == (0, 6)
    assert m["cloud_axis"] == "scan" and m["cloud_sunside"] and not m["d_censored"]
    assert np.isclose(m["km_scan"], 1.207, atol=1e-4) and np.isclose(m["km_track"], 1.003, atol=1e-4)
    d = np.hypot(i * 1.003, j * 1.207)
    ring = (d >= 5) & (d < 10)
    assert np.isclose(m["cf_5_10"], 2 / ring.sum()) and m["cf_3_5"] == 0
    w = np.exp(-d[d < 25] / 5).sum()
    assert np.isclose(m["adj5"], (np.exp(-6 * 1.207 / 5) + np.exp(-9 * 1.003 / 5)) / w, rtol=1e-3)
    assert m["miss_25_50"] < 0.02                  # the box reaches 50 km
    assert measure(v, lat, lon, 260.0)["cloud_sunside"] is False
    # cut by the swath edge 3 pixels to the west: half the outer ring is gone
    lat2, lon2 = np.where(j < -3, np.nan, lat), np.where(j < -3, np.nan, lon)
    m = measure(v, lat2, lon2, 80.0)
    assert 0.4 < m["miss_25_50"] < 0.5 and np.isnan(m["cf_25_50"])
    assert np.isclose(m["d_edge_km"], 4 * 1.207) and m["d_censored"]
    # sun: equator at noon on the March equinox of 2025 (20 March, 12:07 UTC at 0 E)
    z, _ = sun_angles(pd.Timestamp("2025-03-20T12:07:30Z"), 0.0, 0.0)
    assert z < 0.3
    z, a = sun_angles(pd.Timestamp("2025-06-21T12:02:00Z"), 50.0, 0.0)
    assert abs(z - 26.56) < 0.1 and abs(a - 180) < 1
    print("selftest passed")


# ── report ────────────────────────────────────────────────────────────────────

#: Groups of ``back`` (deg), as in Decisions K11.
GROUPS = (("back < 20", 0, 20), ("back 20-40", 20, 40), ("back > 40", 40, 180))
MAIN = ("d_cloud_km", "d_cloud_pix", "cf50", *(f"cf_{name_ring(*r)}" for r in RINGS),
        *(f"adj{s}" for s in ADJ_SCALES))
NEAR_KM = (3, 5, 10, 15, 25, 50)


def load_measures() -> pd.DataFrame:
    """``cloud_measures.csv``, the matchups that were read."""
    m = pd.read_csv(CSV)
    m = m[m["read_ok"]].copy()
    # rows that were not read turn these into object columns
    full = ["no_cloud", "tilt_slew", "center_flagged", "l2_flags_same"]
    return m.astype({c: bool for c in full})


def in_group(m: pd.DataFrame, a: float, b: float) -> pd.Series:
    """Matchups with a <= back < b."""
    return (m["back"] >= a) & (m["back"] < b)


def check_old(m: pd.DataFrame) -> list[str]:
    """The CLDICE fraction of the whole box against ``f_clouds.csv``."""
    old = pd.read_csv(ft.CLOUDS).set_index("matchup_id")
    bad, short, n = [], 0, 0
    with h5py.File(BOXES, "r") as h:
        pos = {i.decode(): k for k, i in enumerate(h["matchup_id"][:])}
        ix = m.set_index("matchup_id")["ix"]
        for mid, o in old.iterrows():
            if mid not in ix.index:
                bad.append(f"{mid}: not read")
                continue
            k = pos[mid]
            lines = ix[mid] - HALF + np.arange(SIDE)
            # f_clouds.csv stopped at scan 1709; some granules have 1710
            use = np.isfinite(h["lat"][k]) & (lines < 1709)[:, None]
            short += h["n_line"][k] > 1709 and lines[-1] >= 1709
            v = h["flags"][k][use].astype(np.int64)
            f = np.mean((v & BITS["cf"]) != 0)
            n += 1
            if len(v) != o["n_box"] or not np.isclose(f, o["cloud_frac"], atol=1e-12):
                bad.append(f"{mid}: {f:.6f} (n={len(v)}) against "
                           f"{o['cloud_frac']:.6f} (n={o['n_box']})")
    return [f"Check against f_clouds.csv: {n} of {len(old)} matchups compared, "
            f"{len(bad)} differ; {short} boxes hold a scan 1710 that the old read left out "
            "(left out here too, for this check only)", *[f"  {b}" for b in bad]]


def report_text(m: pd.DataFrame, n_all: int) -> str:
    """The numbers asked for in prompt 1."""
    n = len(m)
    has = m[~m["no_cloud"]]
    gr = {name: in_group(m, a, b) for name, a, b in GROUPS}
    L = [f"Matchups: {n_all}; read {n}; failed {n_all - n}",
         f"Checks: fitted pixel with a standard-mask flag {int(m['center_flagged'].sum())}; "
         f"l2_flags equal to the aerosol cache {int(m['l2_flags_same'].sum())} of {n}; "
         f"largest |theta_s computed - table| "
         f"{(m['sun_zen_calc'] - m['theta_s']).abs().max():.3f} deg",
         *check_old(m), "",
         f"No CLDICE pixel in the box: {int(m['no_cloud'].sum())}",
         f"Nearest cloud farther than the nearest unread pixel (d_censored): "
         f"{int((has['d_censored'] == True).sum())}",  # noqa: E712
         f"Scans more than {SLEW_KM} km apart (tilt_slew): {int(m['tilt_slew'].sum())}",
         f"Granule lines: {m['n_line'].value_counts().head(4).to_dict()}",
         f"Matchups with land within 50 km: {int((m['land50'] > 0).sum())}", "",
         "Distribution of each measure (matchups with a value):",
         m[list(MAIN) + ["stray50", "hilt50", "std50", "cloud_cover", "km_scan", "km_track"]]
         .describe(percentiles=[.05, .16, .5, .84, .95]).T.drop(columns="std")
         .assign(zero=lambda t: [(m[c] == 0).sum() for c in t.index]).round(3).to_string(), "",
         "Cloud within x km (matchups, %), all and by group of back:"]
    for x in NEAR_KM:
        w = m["d_cloud_km"] < x
        L.append(f"  < {x:2d} km: {int(w.sum()):4d} ({100 * w.mean():4.1f} %)   " + "   ".join(
            f"{k}: {int(w[g].sum())}/{int(g.sum())} ({100 * w[g].mean():.1f} %)"
            for k, g in gr.items()))

    ai, aj = has["di"].abs(), has["dj"].abs()
    r = has.loc[has["d_cloud_km"].idxmin()]
    L += ["", f"Smallest distance: {r['d_cloud_km']:.2f} km at (di, dj) = ({r['di']:.0f}, "
          f"{r['dj']:.0f}), {r['matchup_id']}; smallest in pixels {has['d_cloud_pix'].min():.2f}",
          f"  nearest cloud inside the STRAYLIGHT window (|di| <= 1 and |dj| <= 2): "
          f"{int(((ai <= 1) & (aj <= 2)).sum())}",
          f"  just outside it (|di| <= 2 and |dj| <= 3): {int(((ai <= 2) & (aj <= 3)).sum())}",
          "  the most common offsets (|di| scans, |dj| pixels): " + ", ".join(
              f"({a:.0f},{b:.0f}) {c}" for (a, b), c in
              pd.Series(list(zip(ai, aj))).value_counts().head(8).items()),
          "", "Smallest and 5th percentile of the distance (km) by group:"]
    for k, g in gr.items():
        d = m.loc[g, "d_cloud_km"]
        L.append(f"  {k:10s} n={int(g.sum()):4d}  no cloud {int(m.loc[g, 'no_cloud'].sum()):3d}  "
                 f"min {d.min():.2f}  5% {d.quantile(.05):.2f}  "
                 f"pixels: min {m.loc[g, 'd_cloud_pix'].min():.2f}  "
                 f"5% {m.loc[g, 'd_cloud_pix'].quantile(.05):.2f}")

    L += ["", "Direction of the nearest cloud:"]
    for k, g in [("all", m["no_cloud"].notna()), *gr.items()]:
        x = m[g & ~m["no_cloud"]]
        L.append(f"  {k:10s} along the scan {100 * (x['cloud_axis'] == 'scan').mean():.1f} %, "
                 f"sun side {100 * (x['cloud_sunside'] == True).mean():.1f} % (n={len(x)})")  # noqa: E712

    L += ["", f"Rings cut by an edge (empty when more than {100 * MAX_MISS:.0f} % is missing):"]
    for tag in [name_ring(*q) for q in RINGS] + ["50", "adj"]:
        x = m[f"miss_{tag}"]
        L.append(f"  {tag:6s} any part missing {int((x > 0).sum()):4d}   more than 25 % "
                 f"{int((x > MAX_MISS).sum()):4d}   largest {100 * x.max():.0f} %"
                 + (f"   empty {int(m[f'cf_{tag}'].isna().sum())}" if f"cf_{tag}" in m else
                    "   (kept)"))
    L.append("  more than 25 % of the 50 km disc missing, by group: " + ", ".join(
        f"{k} {int((m.loc[g, 'miss_50'] > MAX_MISS).sum())}" for k, g in gr.items()))
    L.append("  pixels in the 0-3 km ring, by group (median, min): " + ", ".join(
        f"{k} {m.loc[g, 'n_0_3'].median():.0f}, {m.loc[g, 'n_0_3'].min()}"
        for k, g in gr.items()))

    # a matchup with no cloud in the box gets the top rank of the distance
    x = m.assign(d_cloud_km=m["d_cloud_km"].fillna(1e6), d_cloud_pix=m["d_cloud_pix"].fillna(1e6))
    L += ["", "Median by group of back (no cloud in the box counts as the largest distance):",
          pd.DataFrame({k: x.loc[g, [*MAIN, "cloud_cover", "theta_v", "km_scan"]].median()
                        for k, g in gr.items()}).round(3).to_string(), "",
          "Spearman's rho with back, theta_v and the pixel step along the scan "
          "(descriptive; matchups of one float are not independent):",
          x[[*MAIN, "cloud_cover", "km_scan"]].apply(
              lambda c: x[["back", "theta_v", "km_scan"]].corrwith(c, method="spearman"))
          .T.round(2).to_string(), "",
          "The same within groups of back, rho with back / rho with km_scan:"]
    for c in ("d_cloud_km", "d_cloud_pix", "cf50", "cf_0_3", "cf_3_5", "cf_5_10", "adj5"):
        L.append(f"  {c:11s} " + "   ".join(
            f"{k}: {x.loc[g, c].corr(x.loc[g, 'back'], method='spearman'):+.2f} / "
            f"{x.loc[g, c].corr(x.loc[g, 'km_scan'], method='spearman'):+.2f}"
            for k, g in gr.items()))
    L += ["", "Spearman's rho among the measures:",
          x[[*MAIN, "cloud_cover"]].corr(method="spearman").round(2).to_string()]
    return "\n".join(L)


def report():
    """Write and print the report."""
    n_all = len(pd.read_csv(CSV, usecols=["matchup_id"]))
    txt = report_text(load_measures(), n_all)
    REPORT.write_text(txt + "\n")
    print(txt)
    print(f"✓ {REPORT}")


# ── figure ────────────────────────────────────────────────────────────────────

BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#333333", "#8a8a8a"


def running(ax, x: pd.Series, y: pd.Series, edges: np.ndarray, label: str):
    """Binned median and 16-84 % range of ``y``; NaN counts as the largest value."""
    y = y.fillna(np.inf)
    mid, q = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        s = np.sort(y[(x >= a) & (x < b)])
        if len(s) >= 20:
            mid.append((a + b) / 2)
            q.append([s[int(f * (len(s) - 1))] for f in (.16, .5, .84)])
    q = np.array(q)
    top = ax.get_ylim()[1]
    ax.fill_between(mid, q[:, 0], np.minimum(q[:, 2], top), color=ORANGE, alpha=.22, lw=0,
                    label="16–84 %")
    ax.plot(mid, q[:, 1], color=ORANGE, lw=2, marker="o", ms=5, mec="white", label=label)


def figure():
    """Histograms of the measures, and the distance to cloud against ``back``."""
    m = load_measures()
    no = int(m["no_cloud"].sum())
    fig, axs = plt.subplots(2, 3, figsize=(13.5, 7.6), constrained_layout=True)
    kw = {"color": BLUE, "edgecolor": "white", "linewidth": .8}

    ax = axs[0, 0]
    ax.hist(m["d_cloud_km"], bins=np.geomspace(2, 200, 31), **kw)
    ax.set(xscale="log", xlabel="Distance to the nearest CLDICE pixel (km)", ylabel="Matchups")
    ax.text(.97, .95, f"no cloud in the box: {no}", transform=ax.transAxes, ha="right", va="top")
    ax = axs[0, 1]
    ax.hist(m["cf50"], bins=np.linspace(0, 1, 31), **kw)
    ax.set(xlabel="CLDICE fraction within 50 km (P1)", ylabel="Matchups")
    ax = axs[0, 2]
    ax.hist(m["adj5"], bins=np.linspace(0, 1, 31), **kw)
    ax.set(xlabel="Weighted sum for adjacency (scale 5 km)", ylabel="Matchups")

    ax = axs[1, 0]
    q = m[[f"cf_{name_ring(*r)}" for r in RINGS]].quantile([.16, .5, .84]).to_numpy()
    k = np.arange(len(RINGS))
    ax.vlines(k, q[0], q[2], color=BLUE, lw=2)
    ax.plot(k, q[1], "o", color=BLUE, ms=8, mec="white")
    ax.set_xticks(k, [f"{a}–{b}" for a, b in RINGS])
    ax.set(xlabel="Ring (km)", ylabel="CLDICE fraction (median, 16–84 %)", ylim=(-.02, None))

    edges = np.arange(0, 75, 5)
    for ax, c, unit in ((axs[1, 1], "d_cloud_km", "km"), (axs[1, 2], "d_cloud_pix", "pixels")):
        ax.set(yscale="log", ylim=(1.8, 200), xlabel="back (deg)",
               ylabel=f"Distance to the nearest CLDICE pixel ({unit})")
        ax.plot(m["back"], m[c], ".", color=GREY, ms=3, alpha=.45, mew=0, rasterized=True)
        running(ax, m["back"], m[c], edges, "median")
        ax.legend(frameon=False, loc="upper right", fontsize=9)
    for ax, s in zip(axs.flat, "abcdef"):
        ax.set_title(f"({s})", loc="left", fontsize=11, color=INK)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(FIG, dpi=200)
    plt.close(fig)
    print(f"✓ {FIG}")


# ── main ──────────────────────────────────────────────────────────────────────

def main(step: str = "status", limit: str | None = None):
    """Run ``step`` (see the module doc)."""
    if step == "run":
        run(int(limit) if limit else None)
    elif step == "status":
        status()
    elif step == "measures":
        measures()
    elif step == "report":
        report()
    elif step == "figure":
        figure()
    elif step == "selftest":
        selftest()
    else:
        raise ValueError(f"Unknown step {step!r}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
