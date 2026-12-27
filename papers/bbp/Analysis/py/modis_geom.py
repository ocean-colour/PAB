"""
Viewing geometry of the Aqua MODIS pixels
(``papers/bbp/prompts/modis_compare.md``, Execution prompt 4).

The MODIS L2 files carry no viewing angles. They are computed here from what
:mod:`modis_match` stored for each pixel, without a download.

**Sun.** The direction of the apparent sun at the scan-line time (astropy),
seen from the geodetic vertical of the pixel. No refraction, as NASA.

**Sensor.** Aqua is placed above the centre of the scan line, on the vertical
of the WGS84 ellipsoid. Its height is found per line, from the scan angle at
which the first and last pixels are seen: MODIS samples :data:`N_PIXEL` pixels
at steps of :data:`STEP_DEG`. The ten lines of a scan are taken at the same
moment by detectors that look up to 4.5 km ahead of or behind the satellite,
so the satellite is moved along the track by the offset of the detector.
The zenith and azimuth of the sensor are those of the line from the pixel to
that point. The pixel's own place in the scan is not used, so it is a check:
:func:`scan_residual`.

**Convention.** Angles in degrees; ``dphi`` is the sensor azimuth minus the
solar azimuth, wrapped to ±180°, both as seen from the pixel. This is the
convention of :func:`fig_red_scan.view_angles` and of PACE's angles.

Usage:
    python modis_geom.py check     # ten matchups against NASA's geolocation files
    python modis_geom.py add       # add the angles to modis_pixels_v2.1.csv
    python modis_geom.py report    # tables, and figs/fig_modis_geom.png
"""

from __future__ import annotations

import argparse
import shutil

import earthaccess
import h5py
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from astropy import units as u
from astropy.coordinates import ITRS, get_sun
from astropy.time import Time
from astropy.utils import iers
from scipy.optimize import brentq

import fig_red_scan as frs        # sibling module: back, glint, air mass
import modis_match as mm          # sibling module: the pixels
from pab.pace.extract import haversine_km

iers.conf.auto_download = False   # the tables shipped with astropy are enough

# ── constants ─────────────────────────────────────────────────────────────────

#: Pixels of a MODIS scan line, and the step of the scan angle (deg): 333.333 µs
#: at a scan mirror period of 2 × 1.4771 s, doubled by the reflection.
N_PIXEL = 1354
STEP_DEG = 2 * np.degrees(2 * np.pi / (2 * 1.4771) * 333.333e-6)
#: Pixel index of nadir, and of the ``clat``/``clon`` position of a line.
NADIR = (N_PIXEL - 1) / 2
CENTRE = N_PIXEL // 2
#: Mean of the detector index, and the spacing of the lines at nadir (km).
DET_MEAN, LINE_KM = 4.5, 1.0
#: WGS84.
WGS_A, WGS_E2 = 6378.137, 6.69437999014e-3

#: The columns added to the pixel table.
GEOM_COLS = mm.GEOM_COLS
#: The near and far limits (deg) in ``back``, as for PACE.
NEAR_MAX, FAR_MIN = 20.0, 50.0

#: NASA's geolocation product used in the check (netCDF; ``MODISA_L1_GEO`` of
#: OB.DAAC is HDF4, which ocean14 cannot read), and the number of matchups.
GEO_NAME, GEO_VERSION = "MYD03", "7"
N_CHECK = 10
#: Largest difference in ``back`` allowed (deg).
TOL_BACK = 1.0
CHECK_DIR = mm.OUT_DIR / "geo_check"
CHECK_CSV = mm.OUT_DIR / "modis_geom_check.csv"
FIG = mm.fa.DEFAULT_OUT_DIR / "fig_modis_geom.png"


# ── vectors ───────────────────────────────────────────────────────────────────

def ecef(lat, lon) -> np.ndarray:
    """Earth-fixed position (km) of points on the WGS84 ellipsoid, (n, 3)."""
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    n = WGS_A / np.sqrt(1 - WGS_E2 * np.sin(la) ** 2)
    return np.stack([n * np.cos(la) * np.cos(lo), n * np.cos(la) * np.sin(lo),
                     n * (1 - WGS_E2) * np.sin(la)], -1)


def enu(lat, lon) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """East, north and up unit vectors at a geodetic position, (n, 3) each."""
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    z = np.zeros_like(la)
    return (np.stack([-np.sin(lo), np.cos(lo), z], -1),
            np.stack([-np.sin(la) * np.cos(lo), -np.sin(la) * np.sin(lo), np.cos(la)], -1),
            np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1))


def _norm(v) -> np.ndarray:
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def _dot(a, b) -> np.ndarray:
    return (a * b).sum(-1)


def zen_az(v, lat, lon) -> tuple[np.ndarray, np.ndarray]:
    """Zenith and azimuth (deg, from north by east) of directions ``v`` at a position."""
    e, n, up = enu(lat, lon)
    v = _norm(v)
    return (np.degrees(np.arccos(np.clip(_dot(v, up), -1, 1))),
            np.degrees(np.arctan2(_dot(v, e), _dot(v, n))) % 360)


# ── sun and sensor ────────────────────────────────────────────────────────────

def sun_angles(lat, lon, when) -> tuple[np.ndarray, np.ndarray]:
    """Solar zenith and azimuth (deg) at positions and UTC times."""
    t = Time(pd.DatetimeIndex(when).tz_localize(None).to_numpy(), scale="utc")
    s = get_sun(t).transform_to(ITRS(obstime=t))
    v = np.stack([c.to_value(u.km) for c in (s.x, s.y, s.z)], -1)
    return zen_az(v - ecef(lat, lon), lat, lon)


def _scan_angle(sat, up, p) -> np.ndarray:
    """Angle (deg) at the satellite between the nadir and a point ``p``."""
    return np.degrees(np.arccos(np.clip(_dot(_norm(p - sat), -up), -1, 1)))


def satellite(d: pd.DataFrame, det_shift: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Position of Aqua for the scan line of each pixel.

    Args:
        d: Rows with :data:`modis_match.LINE_VARS`.
        det_shift: Move the satellite along the track by the detector offset.

    Returns:
        ``(position, up, height)``: Earth-fixed position (km), the vertical
        there, and the height (km) above the ellipsoid.
    """
    start, centre, end = (ecef(d[f"{k}lat"], d[f"{k}lon"]) for k in "sce")
    _, _, up = enu(d["clat"], d["clon"])
    across = _norm(end - start)
    # The scan runs from right to left of the motion as seen on the globe
    # (east to west on the ascending side), so this points along the motion.
    along = _norm(np.cross(across, up))
    foot = centre - (CENTRE - NADIR) * LINE_KM * across
    if det_shift:
        foot = foot - (d["detnum"].to_numpy(float) - DET_MEAN)[:, None] * LINE_KM * along

    half = NADIR * STEP_DEG
    h = np.empty(len(d))
    for i in range(len(d)):
        f = lambda x: np.mean([_scan_angle(foot[i] + x * up[i], up[i], p[i])
                               for p in (start, end)]) - half
        h[i] = brentq(f, 500, 1000)
    return foot + h[:, None] * up, up, h


def angles(d: pd.DataFrame, det_shift: bool = True) -> pd.DataFrame:
    """:data:`GEOM_COLS` of each pixel (index of ``d``)."""
    ts, az_s = sun_angles(d["lat"], d["lon"], pd.to_datetime(d["scan_time"], format="ISO8601"))
    sat, _, _ = satellite(d, det_shift)
    tv, az_v = zen_az(sat - ecef(d["lat"], d["lon"]), d["lat"], d["lon"])
    dphi = (az_v - az_s + 180) % 360 - 180
    back, glint = frs.view_angles(ts, tv, dphi)
    return pd.DataFrame(dict(zip(GEOM_COLS, (ts, tv, dphi, back, glint, frs.air_mass(ts, tv)))),
                        index=d.index)


def scan_residual(d: pd.DataFrame) -> np.ndarray:
    """Scan angle of each pixel from the geometry, minus that of its index (deg)."""
    sat, up, _ = satellite(d)
    return _scan_angle(sat, up, ecef(d["lat"], d["lon"])) - np.abs(d["pixel"] - NADIR) * STEP_DEG


# ── check against NASA ────────────────────────────────────────────────────────

def load_pixels() -> pd.DataFrame:
    """The matchups that have a MODIS pixel."""
    p = pd.read_csv(mm.PIXELS_CSV)
    return p[p["stage"] == "ok"].reset_index(drop=True)


def pick_check(d: pd.DataFrame, n: int = N_CHECK) -> pd.DataFrame:
    """``n`` matchups spread over the scan and the latitudes.

    The descending pass and the pixel nearest to nadir come first. Each other
    one is the matchup farthest, in (pixel, latitude), from those taken.
    """
    x = np.stack([d["pixel"] / N_PIXEL, d["lat"] / 180], -1)
    take = [int(np.argmax(d["direction"] == "Descending")),
            int(np.argmin(np.abs(d["pixel"] - NADIR)))]
    while len(take) < n:
        far = np.linalg.norm(x[:, None] - x[take][None], axis=-1).min(1)
        take.append(int(far.argmax()))
    return d.iloc[take].reset_index(drop=True)


def nasa_angles(path, lat: float, lon: float) -> dict:
    """NASA's angles at the pixel of a geolocation file nearest to a position."""
    with h5py.File(path, "r") as h:
        var = {}

        def keep(name, obj):             # returns None, or the visit would stop
            if isinstance(obj, h5py.Dataset):
                var.setdefault(name.rsplit("/", 1)[-1].lower(), obj)

        h.visititems(keep)
        names = {"lat": "latitude", "lon": "longitude", "ts": "solar_zenith",
                 "as": "solar_azimuth", "tv": "sensor_zenith", "av": "sensor_azimuth"}
        ds = {k: var.get(v, var.get(v.replace("_", ""))) for k, v in names.items()}
        if any(v is None for v in ds.values()):
            raise RuntimeError(f"{path}: variables are {sorted(var)}")
        dist = haversine_km(ds["lat"][:], ds["lon"][:], lat, lon)
        i, j = np.unravel_index(np.nanargmin(dist), dist.shape)
        val = {k: float(mm._read(ds[k], (slice(i, i + 1), slice(j, j + 1)))[0, 0])
               for k in ("ts", "as", "tv", "av")}
    val.update(gap_km=float(dist[i, j]), line_geo=int(i), pixel_geo=int(j))
    return val


def check() -> pd.DataFrame:
    """Compare ten matchups with NASA's geolocation; the files are deleted after."""
    d = pick_check(load_pixels())
    earthaccess.login(strategy="netrc")
    CHECK_DIR.mkdir(parents=True, exist_ok=True)
    try:
        files = {}
        hits = []
        for r in d.itertuples():
            t = pd.Timestamp(r.scan_time)
            g = earthaccess.search_data(short_name=GEO_NAME, version=GEO_VERSION,
                                        temporal=(t.isoformat(), t.isoformat()))
            if len(g) != 1:
                raise RuntimeError(f"{r.matchup_id}: {len(g)} geolocation granules")
            hits += g
            files[r.matchup_id] = CHECK_DIR / g[0].data_links()[0].rsplit("/", 1)[-1]
        earthaccess.download(hits, str(CHECK_DIR), threads=5)
        ref = pd.DataFrame([nasa_angles(files[r.matchup_id], r.lat, r.lon)
                            for r in d.itertuples()])
    finally:
        shutil.rmtree(CHECK_DIR)       # made by this function
    ref["dphi"] = (ref["av"] - ref["as"] + 180) % 360 - 180
    ref["back"], _ = frs.view_angles(ref["ts"], ref["tv"], ref["dphi"])
    out = d[["matchup_id", "direction", "pixel", "detnum", "lat"]].join(angles(d))
    out = out.join(ref[["ts", "tv", "dphi", "back", "gap_km", "pixel_geo"]].add_prefix("nasa_"))
    out["back_noshift"] = angles(d, det_shift=False)["m_back"]
    for a, b in (("m_theta_s", "ts"), ("m_theta_v", "tv"), ("m_dphi", "dphi"), ("m_back", "back")):
        out[f"d_{b}"] = out[a] - out[f"nasa_{b}"]
    out["d_dphi"] = (out["d_dphi"] + 180) % 360 - 180
    out.to_csv(CHECK_CSV, index=False)
    return out


def check_report(c: pd.DataFrame) -> str:
    """The table of the check, and pass or fail."""
    t = c.assign(matchup_id=c["matchup_id"].str.split("_PACE").str[0])
    cols = ["matchup_id", "direction", "pixel", "nasa_pixel_geo", "detnum", "lat", "nasa_gap_km",
            "nasa_ts", "d_ts", "nasa_tv", "d_tv", "nasa_dphi", "d_dphi", "nasa_back", "d_back"]
    worst = c["d_back"].abs().max()
    return "\n".join([t[cols].round(3).to_string(index=False),
                      f"largest |difference| in back: {worst:.3f} deg "
                      f"(without the detector shift: "
                      f"{(c['back_noshift'] - c['nasa_back']).abs().max():.3f})",
                      "PASS" if worst <= TOL_BACK else "FAIL"])


# ── table, report, figure ─────────────────────────────────────────────────────

def add() -> None:
    """Write :data:`GEOM_COLS` into the pixel table; every other column is kept as text.

    Raises:
        RuntimeError: If the check has not passed.
    """
    if not CHECK_CSV.exists() or pd.read_csv(CHECK_CSV)["d_back"].abs().max() > TOL_BACK:
        raise RuntimeError("run the check first; it must pass")
    raw = pd.read_csv(mm.PIXELS_CSV, dtype=str, keep_default_na=False)
    ok = pd.read_csv(mm.PIXELS_CSV)
    ok = ok[ok["stage"] == "ok"]
    new = angles(ok).round(4)
    for c in GEOM_COLS:
        raw[c] = new[c].astype(str).reindex(raw.index, fill_value="")
    tmp = mm.PIXELS_CSV.with_suffix(".tmp")
    raw[list(mm.PIXEL_COLS)].to_csv(tmp, index=False)
    tmp.replace(mm.PIXELS_CSV)
    print(f"✓ {mm.PIXELS_CSV}: angles of {len(new)} pixels")


def report() -> str:
    """The tables of prompt 4; also draws :data:`FIG`."""
    s = mm.load_sample()[["matchup_id", "wmo", "back", "theta_v", "dphi", "year"]]
    d = load_pixels().merge(s, on="matchup_id", validate="1:1")
    _, _, h = satellite(d)
    t = pd.to_datetime(d["scan_time"], format="ISO8601")
    dsun = sun_angles(d["clat"], d["clon"], t)[0] - d["csol_z"]
    res = scan_residual(d)
    grp = lambda x: pd.cut(x, [0, NEAR_MAX, FAR_MIN, 180], labels=["<20", "20-50", ">50"],
                           right=False)
    cross = pd.crosstab(grp(d["back"]).rename("PACE back"), grp(d["m_back"]).rename("MODIS back"),
                        margins=True)
    near, far = d["m_back"] < NEAR_MAX, d["m_back"] > FAR_MIN
    g = pd.DataFrame({"n": near, "f": far, "f40": d["m_back"] > 40}).groupby(d["wmo"]).sum()
    q = [0, .05, .16, .5, .84, .95, 1]
    L = [f"{len(d)} pixels",
         f"solar zenith at the line centre, ours - file: median {dsun.median():.4f}, "
         f"max |.| {dsun.abs().max():.3f} deg",
         f"scan angle, geometry - pixel index: median {np.median(res):.3f}, "
         f"max |.| {np.abs(res).max():.3f} deg",
         f"height of Aqua: {h.min():.0f} to {h.max():.0f} km, median {np.median(h):.0f}",
         "", d[[*GEOM_COLS, "back"]].quantile(q).round(1).to_string(),
         "", "histogram of MODIS back (10 deg)",
         str(pd.Series(np.histogram(d["m_back"], np.arange(0, 131, 10))[0],
                       index=np.arange(0, 130, 10)).to_dict()),
         "", cross.to_string(),
         "", "MODIS near and far by year",
         pd.crosstab(d["year"], grp(d["m_back"]), margins=True).to_string(),
         f"MODIS back > 40: {int((d['m_back'] > 40).sum())}; of the PACE-near: "
         f"{int((d.loc[d['back'] < 20, 'm_back'] > 40).sum())}, of the PACE-far: "
         f"{int((d.loc[d['back'] > 50, 'm_back'] > 40).sum())}",
         f"median MODIS back, by PACE group: "
         f"{d.groupby(grp(d['back']), observed=True)['m_back'].median().round(1).to_dict()}",
         f"Spearman of the two back: {d[['back', 'm_back']].corr('spearman').iloc[0, 1]:.2f}",
         f"floats with >= 3 MODIS near and >= 3 far: {int(((g.n >= 3) & (g.f >= 3)).sum())} "
         f"(far > 40: {int(((g.n >= 3) & (g.f40 >= 3)).sum())})"]
    figure(d)
    return "\n".join(L + [f"✓ {FIG}"])


def figure(d: pd.DataFrame) -> None:
    """MODIS ``back``: its distribution, and against PACE's."""
    blue, orange, grey = "#2a78d6", "#eb6834", "#898781"
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.8))
    bins = np.arange(0, 131, 5)
    ax[0].hist(d["back"], bins, histtype="step", lw=2, color=orange, label="PACE")
    ax[0].hist(d["m_back"], bins, histtype="step", lw=2, color=blue, label="Aqua MODIS")
    ax[0].set(xlabel="back (deg)", ylabel="Matchups per 5°", xlim=(0, 125))
    ax[0].legend(frameon=False)
    ax[0].set_title(f"{len(d)} matchups with both sensors", loc="left", fontsize=11)
    ax[1].plot(d["back"], d["m_back"], ".", color=blue, ms=5, alpha=0.5, mew=0)
    ax[1].plot([0, 125], [0, 125], color=grey, lw=1, ls="--")
    ax[1].set(xlabel="PACE back (deg)", ylabel="Aqua MODIS back (deg)",
              xlim=(0, 125), ylim=(0, 125))
    ax[1].set_title("Dashed: equal", loc="left", fontsize=11)
    for a in ax:
        for x in (NEAR_MAX, FAR_MIN):
            a.axvline(x, color=grey, lw=0.8, ls=":")
        a.spines[["top", "right"]].set_visible(False)
    for y in (NEAR_MAX, FAR_MIN):
        ax[1].axhline(y, color=grey, lw=0.8, ls=":")
    fig.tight_layout()
    fig.savefig(FIG, dpi=200)
    plt.close(fig)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Run one sub-command (see the module doc)."""
    ap = argparse.ArgumentParser(description="Viewing geometry of the Aqua MODIS pixels")
    ap.add_argument("step", choices=("check", "add", "report"))
    step = ap.parse_args().step
    if step == "check":
        print(check_report(check()))
    elif step == "add":
        add()
    else:
        print(report())


if __name__ == "__main__":
    main()
