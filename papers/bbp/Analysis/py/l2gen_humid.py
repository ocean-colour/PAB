"""
Find a near/far pair whose near cycle is humid
(``papers/bbp/prompts/atmospheric_corrections.md``, l2gen prompt 14).

The pair without an offset, 5905505/206–236 (Tasman Sea), is the only near
cycle so far with RH ≥ 80 % (r90 aerosol models). This module looks for
other near/far pairs of one float and gives each the relative humidity
l2gen would use, to find a humid near cycle from another region.

**Search.** Two matchups of one float (this doc's sample: the table of
:func:`fig_atmcorr.load_table`, already cut to dt ≤ 3 h, dx < 3 km, no
flagged pixels, float 5907147 left out) with ``back`` < 20° for the near
one and above ``far_min`` for the far one, Argo bbp(700) within ``dbb``
and Argo chlorophyll within :data:`CHL_TOL`, closest in time first, at the
tiers of :data:`TIERS`. The four pairs already run are left out.

**Humidity.** RH is in neither the matchup table nor the L2 AOP files. For
each cycle of the best candidates the MERRA-2 files l2gen would use are
fetched from oceandata (``getfile``, Earthdata ``~/.netrc``) and
interpolated to the fitted pixel and the granule time, as ``anc_acq.c``
does:

* ``rh925``: RH of the PROFILE files at level index 3 (925 hPa), the value
  l2gen uses for aerosol model selection since V3.1;
* ``rh_sfc``: near-surface RH from the MET files' PS, T10M and QV10M,
  converted on the grid with l2gen's ``met_cvt_q_to_rh`` (copied in
  :func:`q_to_rh`).

Both are bilinear in latitude/longitude and linear in time between the two
bracketing files. The file names follow NASA's pattern, read from the
``input_parameters`` of the NASA L2 files of the six cycles already run:
MET and AER at the hour before and after the granule start, PROFILE at the
3-hourly times before and after. :func:`check_names` compares the pattern
with a NASA L2 (``l2gen_run.py ancnames``) once that file is on disk.

Usage:
    python l2gen_humid.py candidates      # search tiers, no RH
    python l2gen_humid.py screen [N]      # near-surface RH of the best N near cycles
    python l2gen_humid.py fetch           # MET + PROFILE files of the selection
    python l2gen_humid.py rh              # the candidate table with RH
    python l2gen_humid.py check <wmo> <cycle>   # pattern vs NASA's own names
    python l2gen_humid.py prep <wmo> <cycle> ...  # downloads, ancillary files, anc par file
"""

from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys
import time
from datetime import timedelta

import netCDF4
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator

import fig_atmcorr as fa
import l2gen_run as lr
import l2gen_samescan as ls

# ── constants ─────────────────────────────────────────────────────────────────

#: Near-backscatter limit on ``back`` (deg).
NEAR_MAX = 20.0
#: Search tiers, best first: name -> (far_min deg, max |bbp ratio − 1|).
TIERS = {"far>50 bbp10": (50.0, 0.10),
         "far>50 bbp20": (50.0, 0.20),
         "far>40 bbp20": (40.0, 0.20)}
#: Max |chl ratio − 1| (Argo mixed-layer chlorophyll).
CHL_TOL = 0.25
#: Pairs already run (wmo, near, far): left out of the search.
DONE_PAIRS = {(3902641, 33, 32), (3902641, 41, 40), (1902605, 309, 221), (5905505, 206, 236)}
#: Parallel downloads in :func:`fetch`.
N_PARALLEL = 6
#: Default number of candidates that get RH.
N_RH = 20
#: Near cycles screened with the MET files (near-surface RH only).
N_SCREEN = 80
#: Screened near cycles with near-surface RH at or above this (%) also get PROFILE files.
RH_SCREEN = 75.0
#: Level index of 925 hPa in the GMAO PROFILE files (``anc_acq.c``).
LEV_925 = 3
#: Humid threshold (%) on the 925 hPa RH of the near cycle.
RH_HUMID = 80.0
#: Rough box of the Tasman Sea (lat, lon), for the region label only.
TASMAN = ((-48.0, -28.0), (145.0, 175.0))
#: Constants of ``met_cvt.h``.
M_DRY, M_WET = 28.9644, 18.01534
ES_WET = (6.107799961, 4.436518521e-1, 1.428945805e-2, 2.650648471e-4,
          3.031240396e-6, 2.034080948e-8, 6.136820929e-11)
ES_ICE = (6.109177956, 5.034698970e-1, 1.886013408e-2, 4.176223716e-4,
          5.824720280e-6, 4.838803174e-8, 1.838826904e-10)
#: Cached candidate table with RH.
CACHE = lr.SCRUTINIZE / "humid_candidates.csv"
#: Text report.
REPORT = lr.SCRUTINIZE / "humid_candidates.txt"


# ── table ─────────────────────────────────────────────────────────────────────

def pixel_latlon() -> pd.DataFrame:
    """Latitude and longitude of every fitted pixel (``matchup_pixels``, read-only)."""
    con = sqlite3.connect(f"file:{fa.frs.DEFAULT_DB}?mode=ro", uri=True)
    try:
        return pd.read_sql("SELECT matchup_id, ix, iy, latitude AS lat, longitude AS lon "
                           "FROM matchup_pixels", con)
    finally:
        con.close()


def load() -> pd.DataFrame:
    """:func:`l2gen_samescan.load` (chl, time, Rrs) with the fitted pixel's lat/lon."""
    df = ls.load()
    ll = pixel_latlon()
    out = df.merge(ll, on=["matchup_id", "ix", "iy"], how="left")
    if out["lat"].isna().any():
        raise RuntimeError(f"{int(out['lat'].isna().sum())} fitted pixels lack lat/lon")
    return out


def region(lat: float, lon: float) -> str:
    """A rough label of where a matchup is (Tasman Sea or lat/lon)."""
    (la0, la1), (lo0, lo1) = TASMAN
    if la0 <= lat <= la1 and lo0 <= lon <= lo1:
        return "Tasman"
    return f"{abs(lat):.0f}{'N' if lat >= 0 else 'S'} {abs(lon):.0f}{'E' if lon >= 0 else 'W'}"


# ── search ────────────────────────────────────────────────────────────────────

def search(df: pd.DataFrame, far_min: float, dbb: float, skip=DONE_PAIRS) -> pd.DataFrame:
    """Near/far pairs of one float within the limits, chl agreeing, closest in time first.

    Pairs (wmo, near, far) in ``skip`` are left out.
    """
    rows = []
    for wmo, g in df.groupby("wmo"):
        near, far = g[g["back"] < NEAR_MAX], g[g["back"] > far_min]
        for _, a in near.iterrows():
            for _, b in far.iterrows():
                if (wmo, a.cycle, b.cycle) in skip:
                    continue
                if abs(a.bbp_argo / b.bbp_argo - 1) > dbb:
                    continue
                if not (np.isfinite(a.chla) and np.isfinite(b.chla) and b.chla > 0
                        and abs(a.chla / b.chla - 1) <= CHL_TOL):
                    continue
                r = ls.pair_row(a, b)
                r.update({"region": region(a.lat, a.lon), "lat": a.lat, "lon": a.lon,
                          "t_near": a.t, "t_far": b.t, "lat_far": b.lat, "lon_far": b.lon,
                          "back_near": a.back, "back_far": b.back})
                rows.append(r)
    out = pd.DataFrame(rows)
    return out.sort_values("days").reset_index(drop=True) if len(out) else out


def candidates(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Every pair of every tier, each pair once (its best tier), best tier then days."""
    df = load() if df is None else df
    parts = []
    for k, (name, (fmin, dbb)) in enumerate(TIERS.items()):
        c = search(df, fmin, dbb)
        if len(c):
            c["tier"], c["tier_k"] = name, k
            parts.append(c)
    out = pd.concat(parts, ignore_index=True)
    out = out.sort_values(["tier_k", "days"]).drop_duplicates(["wmo", "near", "far"])
    return out.reset_index(drop=True)


def best(c: pd.DataFrame, n: int) -> pd.DataFrame:
    """The best ``n`` candidates, at most one per near cycle (its closest far cycle)."""
    return c.drop_duplicates(["wmo", "near"]).head(n).reset_index(drop=True)


# ── ancillary files ───────────────────────────────────────────────────────────

def anc_names(t: pd.Timestamp) -> dict:
    """MERRA-2 MET and PROFILE names NASA uses for a granule starting at ``t``."""
    t = pd.Timestamp(t).tz_localize(None) if pd.Timestamp(t).tzinfo else pd.Timestamp(t)
    h0 = t.floor("h")
    p0 = h0 - timedelta(hours=h0.hour % 3)

    def nm(x, kind):
        return f"GMAO_MERRA2.{x:%Y%m%dT%H%M%S}.{kind}.nc"
    return {"met1": nm(h0, "MET"), "met2": nm(h0 + timedelta(hours=1), "MET"),
            "anc_profile1": nm(p0, "PROFILE"),
            "anc_profile2": nm(p0 + timedelta(hours=3), "PROFILE"),
            "anc_aerosol1": nm(h0, "AER"), "anc_aerosol2": nm(h0 + timedelta(hours=1), "AER")}


def _fetch_one(f: str, tries: int = 8) -> str | None:
    """Fetch one file (to a .part name, renamed when complete); the name if it failed.

    oceandata answers now and then with a 500 or a TLS error, so each file is
    tried up to ``tries`` times.
    """
    out = lr.ANC_DIR / f
    part = out.with_name(out.name + ".part")
    for k in range(tries):
        print(f"fetching {f}" + (f" (try {k + 1})" if k else ""), flush=True)
        r = subprocess.run(["curl", "-fsSL", "--netrc", "-b", "/dev/null", "-o", str(part),
                            f"https://oceandata.sci.gsfc.nasa.gov/getfile/{f}"], check=False)
        if r.returncode == 0:
            part.rename(out)
            return None
        part.unlink(missing_ok=True)
        time.sleep(60)
    return f


def fetch(names: list[str]) -> list[str]:
    """Fetch files from oceandata into ``anc_files/`` (skips those present); returns failures.

    Each request spends ~35 s in the Earthdata redirects before the first
    byte, so :data:`N_PARALLEL` downloads run at once.
    """
    lr.ANC_DIR.mkdir(parents=True, exist_ok=True)
    todo = [f for f in sorted(set(names))
            if not ((lr.ANC_DIR / f).exists() and (lr.ANC_DIR / f).stat().st_size > 0)]
    with ThreadPoolExecutor(N_PARALLEL) as ex:
        return [f for f in ex.map(_fetch_one, todo) if f]


def check_names(wmo: int, cycle: int) -> str:
    """The pattern of :func:`anc_names` against the NASA L2's own list."""
    row = lr.matchup_row(wmo, cycle)
    pat = anc_names(pd.Timestamp(row["time_start"]))
    nasa = lr.nasa_anc_names(wmo, cycle)
    lines = []
    for k, v in pat.items():
        lines.append(f"  {k:13s} pattern {v}  NASA {nasa.get(k, '-')}  "
                     f"{'ok' if nasa.get(k) == v else 'DIFFERS'}")
    return "\n".join(lines)


# ── humidity ──────────────────────────────────────────────────────────────────

def _poly(c, t):
    """Horner evaluation of the ``met_cvt.h`` saturation polynomials."""
    out = np.zeros_like(t) + c[-1]
    for a in c[-2::-1]:
        out = out * t + a
    return out


def q_to_rh(p_pa, t_k, q):
    """RH (%) from pressure (Pa), temperature (K), specific humidity (kg/kg).

    A copy of ``met_cvt_q_to_rh`` (OCSSW ``src/l2gen/met_cvt.c``), including
    its volume mixing ratio and the clip to 0–100 %.
    """
    p = np.asarray(p_pa, float) / 100.0
    t = np.maximum(np.asarray(t_k, float) - 273.15, -50.0)
    es = np.minimum(_poly(ES_WET, t), _poly(ES_ICE, t))
    q = np.asarray(q, float)
    x = q * M_DRY / (q * M_DRY + (1 - q) * M_WET)
    return np.clip(100.0 * x * p / es, 0.0, 100.0)


def _interp_grid(lat_g, lon_g, field, lat, lon) -> float:
    """Bilinear value of a global (lat, lon) field at one point, wrapping longitude."""
    lon_e = np.concatenate([lon_g, [lon_g[0] + 360.0]])
    f_e = np.concatenate([field, field[:, :1]], axis=1)
    x = ((lon - lon_g[0]) % 360.0) + lon_g[0]
    return float(RegularGridInterpolator((lat_g, lon_e), f_e)((lat, x)))


def _file_time(name: str) -> pd.Timestamp:
    return pd.Timestamp(name.split(".")[1])


def _time_interp(t: pd.Timestamp, f1: str, v1: float, f2: str, v2: float) -> float:
    t1, t2 = _file_time(f1), _file_time(f2)
    w = (t - t1) / (t2 - t1)
    return float((1 - w) * v1 + w * v2)


def humidity(t, lat: float, lon: float, keys=("rh925", "rh_sfc")) -> dict:
    """``rh925`` and/or ``rh_sfc`` (%) at one point and time (see the module doc)."""
    t = pd.Timestamp(t)
    t = t.tz_localize(None) if t.tzinfo else t
    n = anc_names(t)
    vals = {}
    for key, files in (("rh925", (n["anc_profile1"], n["anc_profile2"])),
                       ("rh_sfc", (n["met1"], n["met2"]))):
        if key not in keys:
            continue
        v = []
        for f in files:
            with netCDF4.Dataset(lr.ANC_DIR / f) as nc:
                la, lo = np.asarray(nc["lat"][:], float), np.asarray(nc["lon"][:], float)
                if key == "rh925":
                    if abs(float(nc["lev"][LEV_925]) - 925.0) > 0.1:
                        raise RuntimeError(f"{f}: level {LEV_925} is not 925 hPa")
                    fld = 100.0 * np.ma.filled(nc["RH"][LEV_925].astype(float), np.nan)
                else:
                    fld = q_to_rh(nc["PS"][:], nc["T10M"][:], nc["QV10M"][:])
            v.append(_interp_grid(la, lo, fld, lat, lon))
        vals[key] = _time_interp(t, files[0], v[0], files[1], v[1])
    return vals


def _have(names) -> bool:
    return all((lr.ANC_DIR / f).exists() for f in names)


def add_rh(c: pd.DataFrame) -> pd.DataFrame:
    """The candidates with the RH of both cycles; NaN where the files are not fetched."""
    c = c.copy()
    for side, tk, lak, lok in (("near", "t_near", "lat", "lon"),
                               ("far", "t_far", "lat_far", "lon_far")):
        r925, rsfc = [], []
        for _, r in c.iterrows():
            n = anc_names(r[tk])
            keys = tuple(k for k, fs in (("rh925", (n["anc_profile1"], n["anc_profile2"])),
                                         ("rh_sfc", (n["met1"], n["met2"]))) if _have(fs))
            h = humidity(r[tk], r[lak], r[lok], keys=keys)
            r925.append(h.get("rh925", np.nan))
            rsfc.append(h.get("rh_sfc", np.nan))
        c[f"rh925_{side}"], c[f"rhsfc_{side}"] = r925, rsfc
    return c


def needed_files(c: pd.DataFrame, kinds=("met", "anc_profile"),
                 sides=("t_near", "t_far")) -> list[str]:
    """MET and/or PROFILE names of the cycles of every candidate in ``c``."""
    out = []
    for tk in sides:
        for t in c[tk]:
            n = anc_names(t)
            out += [v for k, v in n.items() if k.rstrip("12") in kinds]
    return sorted(set(out))


def screen(n: int) -> pd.DataFrame:
    """Near-surface RH of the near cycle of the best ``n`` near cycles (MET files only).

    A cheap first pass (3 MB per MET file against 53 MB per PROFILE file),
    so that humid near cycles beyond the best :data:`N_RH` are not missed.
    """
    c = best(candidates(), n)
    bad = fetch(needed_files(c, kinds=("met",), sides=("t_near",)))
    if bad:
        raise RuntimeError(f"failed: {bad}")
    c["rhsfc_near"] = [humidity(r.t_near, r.lat, r.lon, keys=("rh_sfc",))["rh_sfc"]
                       for _, r in c.iterrows()]
    return c


def selection(n: int, n_screen: int, rh_min: float) -> pd.DataFrame:
    """The best ``n`` candidates plus every screened one with near-surface RH ≥ ``rh_min``."""
    s = screen(n_screen)
    keep = (s.index < n) | (s["rhsfc_near"] >= rh_min)
    return s[keep].drop(columns="rhsfc_near").reset_index(drop=True)


# ── report ────────────────────────────────────────────────────────────────────

COLS = ["tier", "wmo", "near", "far", "region", "date_near", "date_far", "days", "ix", "iy",
        "back", "theta_s", "theta_v", "R", "bbp_e4", "chl", "off442", "off555", "off672"]
RH_COLS = ["rh925_near", "rhsfc_near", "rh925_far", "rhsfc_far"]


def reference_rows(df: pd.DataFrame) -> pd.DataFrame:
    """The four pairs already run, in the same format (with RH if files exist)."""
    rows = []
    for w, n, f in sorted(DONE_PAIRS):
        a = df[(df.wmo == w) & (df.cycle == n)].iloc[0]
        b = df[(df.wmo == w) & (df.cycle == f)].iloc[0]
        r = ls.pair_row(a, b)
        r.update({"tier": "done", "region": region(a.lat, a.lon), "lat": a.lat, "lon": a.lon,
                  "t_near": a.t, "t_far": b.t, "lat_far": b.lat, "lon_far": b.lon})
        rows.append(r)
    return pd.DataFrame(rows)


def report_text(c: pd.DataFrame, ref: pd.DataFrame | None = None) -> str:
    """The candidate table as text."""
    fmt = {k: "{:.0f}".format for k in ("off442", "off555", "off672") + tuple(RH_COLS)}
    cols = COLS + [k for k in RH_COLS if k in c.columns]
    L = [c[cols].to_string(formatters=fmt)]
    if ref is not None:
        L += ["", "Pairs already run:", ref[[k for k in cols if k in ref.columns]]
              .to_string(formatters=fmt)]
    return "\n".join(L)


# ── main ──────────────────────────────────────────────────────────────────────

def prep(wmo: int, cycle: int) -> None:
    """Everything a cycle needs before its l2gen baseline.

    The L1B and NASA L2, the MERRA-2 files of the NASA L2's own list (into
    ``anc_files/``), its CMC SST file from PO.DAAC, and ``anc/l2gen.anc``
    (:func:`l2gen_run.nasa_anc`).
    """
    lr.download(wmo, cycle)
    names = lr.nasa_anc_names(wmo, cycle)
    bad = fetch([v for k, v in names.items() if v.startswith("GMAO_MERRA2")])
    if bad:
        raise RuntimeError(f"{wmo}/{cycle}: failed {bad}")
    lr.fetch_cmc(wmo, cycle)
    lr.nasa_anc(wmo, cycle)


def main(step: str = "candidates", *args):
    """Run ``step`` (see the module doc)."""
    if step == "candidates":
        df = load()
        c = candidates(df)
        print(f"{len(c)} pairs; by tier: {c['tier'].value_counts().to_dict()}; "
              f"{c.drop_duplicates(['wmo', 'near']).shape[0]} distinct near cycles, "
              f"{c['wmo'].nunique()} floats")
        print(report_text(best(c, int(args[0]) if args else 40)))
    elif step == "screen":
        s = screen(int(args[0]) if args else N_SCREEN)
        s.to_csv(lr.SCRUTINIZE / "humid_screen.csv", index=False)
        print(s[["wmo", "near", "far", "region", "days", "back", "tier", "rhsfc_near"]]
              .sort_values("rhsfc_near", ascending=False).to_string())
    elif step == "fetch":
        # stage 1: the near cycle's files of every selected candidate
        sel = selection(N_RH, N_SCREEN, RH_SCREEN)
        names = needed_files(sel, sides=("t_near",))
        print(f"{len(sel)} candidates; stage 1, near cycles: {len(names)} files", flush=True)
        bad = fetch(names)
        # stage 2: the far cycle's files of the best N_RH and of humid near cycles
        sel = add_rh(sel)
        far = sel[(sel.index < N_RH) | (sel["rh925_near"] >= RH_HUMID)]
        names = needed_files(far, sides=("t_far",))
        print(f"stage 2, far cycles of {len(far)} candidates: {len(names)} files", flush=True)
        bad += fetch(names)
        print("failed:", bad or "none")
    elif step == "rh":
        df = load()
        c = add_rh(selection(N_RH, N_SCREEN, RH_SCREEN))
        ref = add_rh(reference_rows(df))
        c.to_csv(CACHE, index=False)
        txt = report_text(c, ref)
        REPORT.write_text(txt + "\n")
        print(txt)
        print(f"✓ {CACHE}\n✓ {REPORT}")
    elif step == "check":
        print(check_names(int(args[0]), int(args[1])))
    elif step == "prep":
        # prep <wmo> <cycle> [<cycle> ...]
        wmo = int(args[0])
        for cyc in map(int, args[1:]):
            prep(wmo, cyc)
    else:
        raise ValueError(f"Unknown step {step!r}")


if __name__ == "__main__":
    main(*sys.argv[1:])
