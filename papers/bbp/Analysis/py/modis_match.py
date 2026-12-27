"""
Aqua MODIS granules and pixels over the PACE–Argo matchups
(``papers/bbp/prompts/modis_compare.md``, Execution prompts 1 to 3).

**Sample.** The table of :func:`fig_offset.load_table` (dt ≤ 3 h, dx < 3 km,
no flagged pixels, float 5907147 left out), cut to PACE ``time_start``
before :data:`T_MAX`: 2,175 matchups.

**Search.** One CMR metadata search per matchup for ``MODISA_L2_OC``
granules whose polygon contains the *float* position, within
:data:`SEARCH_H` of the *float* profile time. No data file is opened, and
no login is needed. The answers are cached in :data:`CACHE_CMR`, one JSON
line per matchup (also when nothing was found), so a re-run searches only
what is missing. :data:`SEARCH_H` is wider than the limit of the analysis so
that the median Aqua − float is not cut off by the search itself.

**Candidates.** :data:`GRANULES_CSV` has one row per (matchup, granule),
nearest in time to the float first. NRT granules (``.NRT.`` in the name) are
left out. CMR can hold two records of one file, from two productions; they
have the same name and URL, so only the later one is kept. Rows go to
:data:`LIMIT_H` + :data:`EDGE_H`, so a 5-minute granule that straddles the
limit is kept: apply the limit itself on the scan-line time once it is read.

**Times.** All UTC. *The Aqua time is the start of the granule*, up to 5 min
before the scan line over the float. The PACE time is ``time_start`` of the
table, which is the middle of the PACE granule. ``dt_float_h`` is
Aqua − float and ``dt_pace_h`` is Aqua − PACE, both signed, in hours.

**The pixel** (:func:`read_granule`). The nearest pixel to the float that is
unflagged under :data:`pab.pace.flags.STANDARD_OCEAN_MASK`, within
:data:`MAX_KM` of the float, with a scan-line time within :data:`LIMIT_H` of the
float, and within :data:`MAX_KM` of PACE's fitted pixel (position from
``matchup_pixels`` of ``pab.db``). The candidates are tried in order of time
from the float until one gives a pixel. The files are read lazily over https:
the lines near the float are found from the end points of each scan line, and
only the 256-line chunks that hold them are fetched.

Usage:
    python modis_match.py pilot [--workers N]  # read the 40 pilot matchups, report
    python modis_match.py pixels [--workers N] # read every matchup (prompt 3; ~1 h)
    python modis_match.py pixels-report        # the tables of prompt 3
    python modis_match.py search [--limit N]   # CMR searches, then the CSV
    python modis_match.py report               # the tables of prompt 1
"""

from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sqlite3
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed

import h5py
import numpy as np
import pandas as pd
import requests

import fig_atmcorr as fa          # sibling module: the back groups, the cache folder
import fig_offset as fo           # sibling module: the matchup table
import l2gen_humid as lh          # sibling module: position of PACE's fitted pixel
from pab.pace import flags as l2f
from pab.pace.extract import haversine_km

# ── constants ─────────────────────────────────────────────────────────────────

#: The sample stops here (Decisions, M6/M19).
T_MAX = pd.Timestamp("2026-03-01", tz="UTC")
#: Expected size of the sample: all, ``back`` < 20°, ``back`` > 50°.
N_EXPECTED = (2175, 472, 498)
#: The CMR collection.
SHORT_NAME = "MODISA_L2_OC"
CMR_URL = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
#: Half-width of the CMR search about the float time (h).
SEARCH_H = 6.0
#: Limit on |Aqua − float| of the analysis (h), and the margin kept beyond it.
LIMIT_H = 4.0
EDGE_H = 10.0 / 60.0
#: Limits (h) of the report.
REPORT_LIMITS = (3.0, 4.0)
#: Largest number of records CMR may return for one search (~2 are typical).
PAGE_SIZE = 200
#: Parallel searches, tries per search and timeout (s).
N_PARALLEL = 6
N_TRY = 5
TIMEOUT = 60

OUT_DIR = fa.frs.CACHE_DIR / "modis_compare"
CACHE_CMR = OUT_DIR / "modis_cmr_cache.jsonl"
GRANULES_CSV = OUT_DIR / "modis_granules.csv"

#: Largest distance (km) of the MODIS pixel from the float and from PACE's pixel.
MAX_KM = 3.0
#: Lines searched on each side of the line nearest to the float. Scans of
#: 10 lines overlap away from nadir, so the margin is several scans.
LINE_PAD = 30
#: The ten Rrs bands (nm); 469, 555 and 645 are land bands, stored and not used.
BANDS = (412, 443, 469, 488, 531, 547, 555, 645, 667, 678)
RRS_VARS = tuple(f"Rrs_{b}" for b in BANDS)
#: Other products at the pixel (``nflh`` is for prompt 8).
OTHER_VARS = ("aot_869", "angstrom", "chlor_a", "nflh")
#: Kept of the pixel's scan line, for the angles of prompt 4: its two ends and
#: centre, the solar zenith at the centre, and the detector.
LINE_VARS = ("slat", "slon", "clat", "clon", "elat", "elon", "csol_z", "detnum")

#: Outcomes of one granule, from the first test failed to success. A matchup
#: gets the furthest outcome of its candidates.
STAGES = ("time", "off_swath", "flagged", "pace_dist", "ok")
#: The MODIS angles, filled in by :mod:`modis_geom` (prompt 4).
GEOM_COLS = ("m_theta_s", "m_theta_v", "m_dphi", "m_back", "m_glint", "m_airmass")
PIXEL_COLS = ("matchup_id", "stage", "n_tried", "granule", "rank", "line", "pixel",
              "lat", "lon", "scan_time", "dt_float_h", "dt_pace_h", "d_float_km",
              "d_pace_km", "n_3km", "n_3km_good", "l2_flags", "flags_nearest",
              "flags_all", *RRS_VARS, *(f"{v}_med" for v in RRS_VARS),
              *(f"{v}_std" for v in RRS_VARS), "n_box", *OTHER_VARS, *LINE_VARS,
              "direction", "processing_version", "read_s", "error", *GEOM_COLS)

#: Matchups known to have a float position that changed after the matchup was
#: made (floats 2903938 and 4903828).
N_MOVED = 6

#: The pilot of prompt 2: matchups drawn per year.
PILOT_N = {2024: 14, 2025: 13, 2026: 13}
PILOT_CSV = OUT_DIR / "modis_pixels_pilot.csv"
#: The full extraction of prompt 3, keyed by ``matchup_id``. A status file with
#: one line per matchup is kept beside each cache (``.status``).
PIXELS_CSV = OUT_DIR / f"modis_pixels_v{fa.PAB_VERSION}.csv"
#: Left out by JXP (Q&A/Execution E2): the float position was revised after the
#: matchup was made, and is now 24 km from PACE's pixel.
LEFT_OUT = ("2903938_55_PACE_OCI.20250504T202109.L2.OC_AOP.V3_2.nc",)
#: Fewest near matchups to go on with (prompt 3, C4).
N_NEAR_MIN = 100
#: Parallel reading processes (h5py holds one lock per process, so threads do not help).
N_WORKERS = 5

#: Display names of the back groups of :data:`fig_atmcorr.BACK_GROUPS`.
BACK_LABELS = {"lt20": "<20", "20-50": "20-50", "gt50": ">50"}


# ── sample ────────────────────────────────────────────────────────────────────

def load_profiles() -> pd.DataFrame:
    """Float position and profile time (UTC) of every cycle in ``pab.db`` (read-only)."""
    con = sqlite3.connect(f"file:{fa.frs.DEFAULT_DB}?mode=ro", uri=True)
    try:
        p = pd.read_sql("SELECT wmo, cycle, latitude AS float_lat, longitude AS float_lon, "
                        "time AS float_time FROM profiles", con)
    finally:
        con.close()
    p["float_time"] = pd.to_datetime(p["float_time"], format="mixed", utc=True)
    return p


def load_sample() -> pd.DataFrame:
    """The matchups before :data:`T_MAX`, with float position and time.

    Raises:
        RuntimeError: If the sample size is not :data:`N_EXPECTED`, a float
            position or time is missing, or |PACE − float| does not
            reproduce the table's ``dtime_hours``.
    """
    df, _ = fo.load_table()
    df["pace_time"] = pd.to_datetime(df["time_start"], format="mixed", utc=True)
    df = df[df["pace_time"] < T_MAX]
    n = (len(df), int((df["back"] < 20).sum()), int((df["back"] > 50).sum()))
    if n != N_EXPECTED:
        raise RuntimeError(f"sample is {n}, expected {N_EXPECTED}")

    df = df.merge(load_profiles(), on=["wmo", "cycle"], how="left", validate="many_to_one")
    if df[["float_lat", "float_lon", "float_time"]].isna().any(axis=None):
        raise RuntimeError("a matchup has no float position or time")
    dt = (df["pace_time"] - df["float_time"]).dt.total_seconds() / 3600
    if (dt.abs() - df["dtime_hours"]).abs().max() > 1e-3:
        raise RuntimeError("PACE − float time does not reproduce dtime_hours")

    df["year"] = df["pace_time"].dt.year
    df["bgroup"] = pd.Series(fa.back_group(df["back"]), index=df.index).map(BACK_LABELS)
    return df.reset_index(drop=True)


# ── CMR search ────────────────────────────────────────────────────────────────

def _parse_granule(item: dict) -> dict:
    """The fields we keep of one UMM-G granule record."""
    u = item["umm"]
    span = u["TemporalExtent"]["RangeDateTime"]
    data = u.get("DataGranule", {})
    # The https link of the file; the browse image and the s3 link have other types.
    url = next(r["URL"] for r in u["RelatedUrls"] if r["Type"] == "GET DATA")
    polygons = u["SpatialExtent"]["HorizontalSpatialDomain"]["Geometry"].get("GPolygons", [])
    return {"granule": url.rsplit("/", 1)[1], "url": url,
            "start": span["BeginningDateTime"], "end": span["EndingDateTime"],
            "concept_id": item["meta"]["concept-id"],
            "collection_version": u["CollectionReference"].get("Version"),
            "pge_version": u.get("PGEVersionClass", {}).get("PGEVersion"),
            "production": data.get("ProductionDateTime"),
            "day_night": data.get("DayNightFlag"),
            "polygon": [[(p["Longitude"], p["Latitude"]) for p in g["Boundary"]["Points"]]
                        for g in polygons]}


def cmr_search(lat: float, lon: float, t: pd.Timestamp, half_h: float = SEARCH_H,
               short_name: str = SHORT_NAME) -> list[dict]:
    """Every CMR record of ``short_name`` over a point, within ``half_h`` of ``t``.

    Retried up to :data:`N_TRY` times on a network or server error.
    """
    half = pd.Timedelta(hours=half_h)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    params = {"short_name": short_name, "point": f"{lon:.5f},{lat:.5f}",
              "temporal": f"{t - half:{fmt}},{t + half:{fmt}}", "page_size": PAGE_SIZE}
    for attempt in range(N_TRY):
        try:
            with requests.Session() as s:
                s.trust_env = False       # never send ~/.netrc credentials
                r = s.get(CMR_URL, params=params, timeout=TIMEOUT)
            r.raise_for_status()
            js = r.json()
            break
        except (requests.RequestException, ValueError):
            if attempt == N_TRY - 1:
                raise
            time.sleep(2 ** (attempt + 1))
    if js["hits"] != len(js["items"]):
        raise RuntimeError(f"CMR has {js['hits']} records, returned {len(js['items'])}")
    return [_parse_granule(i) for i in js["items"]]


def read_cache() -> dict:
    """``{matchup_id: records}`` of the searches done with the present :data:`SEARCH_H`."""
    if not CACHE_CMR.exists():
        return {}
    with open(CACHE_CMR, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    return {r["matchup_id"]: r["granules"] for r in rows if r["search_h"] == SEARCH_H}


def search(df: pd.DataFrame, limit: int | None = None) -> int:
    """Search CMR for every matchup of ``df`` not yet in :data:`CACHE_CMR`.

    A search that fails is printed and not cached, so a re-run repeats it.

    Args:
        df: The sample (:func:`load_sample`).
        limit: Search at most this many new matchups (for a test run).

    Returns:
        The number of failed searches.
    """
    done = read_cache()
    todo = df[~df["matchup_id"].isin(done)]
    if limit is not None:
        todo = todo.iloc[:limit]
    print(f"{len(done)} cached, {len(todo)} to search", flush=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    n_fail = 0
    # Only this thread writes, one flushed line per finished search.
    with ThreadPoolExecutor(N_PARALLEL) as ex, open(CACHE_CMR, "a", encoding="utf-8") as fh:
        jobs = {ex.submit(cmr_search, r.float_lat, r.float_lon, r.float_time): r.matchup_id
                for r in todo.itertuples(index=False)}
        for k, job in enumerate(as_completed(jobs), 1):
            mid = jobs[job]
            try:
                rec = {"matchup_id": mid, "search_h": SEARCH_H, "granules": job.result()}
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
            except Exception as e:        # keep the other searches going
                n_fail += 1
                print(f"  FAILED {mid}: {type(e).__name__}: {e}", flush=True)
            if k % 250 == 0 or k == len(jobs):
                print(f"  {k}/{len(jobs)}", flush=True)
    return n_fail


# ── candidates ────────────────────────────────────────────────────────────────

def all_records(df: pd.DataFrame) -> pd.DataFrame:
    """Every cached CMR record of the sample, one row each, with the signed times.

    Nothing is removed here: NRT granules and second records of one file are
    still in, flagged by the columns ``nrt`` and ``repeat``.
    """
    cache = read_cache()
    rows = [{"matchup_id": m, **g} for m in df["matchup_id"] for g in cache.get(m, [])]
    rec = pd.DataFrame(rows)
    keep = ["matchup_id", "wmo", "cycle", "float_lat", "float_lon", "float_time",
            "pace_time", "back", "bgroup", "year"]
    rec = df[keep].merge(rec, on="matchup_id", how="inner", validate="one_to_many")
    for c in ("start", "end", "production"):
        rec[c] = pd.to_datetime(rec[c], format="mixed", utc=True)
    rec["dt_float_h"] = (rec["start"] - rec["float_time"]).dt.total_seconds() / 3600
    rec["dt_pace_h"] = (rec["start"] - rec["pace_time"]).dt.total_seconds() / 3600
    rec["nrt"] = rec["granule"].str.contains(".NRT.", regex=False)
    # Later production first, so that it is the record kept of a file listed twice.
    rec = rec.sort_values(["matchup_id", "granule", "production"],
                          ascending=[True, True, False])
    rec["repeat"] = rec.duplicated(["matchup_id", "granule"])
    return rec


def candidates(rec: pd.DataFrame, max_h: float = LIMIT_H + EDGE_H) -> pd.DataFrame:
    """The granules kept, ranked by |Aqua − float| (``rank`` 1 is the nearest)."""
    c = rec[~rec["nrt"] & ~rec["repeat"] & (rec["dt_float_h"].abs() <= max_h)].copy()
    c["abs_dt"] = c["dt_float_h"].abs()
    c = c.sort_values(["matchup_id", "abs_dt"]).drop(columns="abs_dt")
    c["rank"] = c.groupby("matchup_id").cumcount() + 1
    return c.reset_index(drop=True)


def write_csv(df: pd.DataFrame) -> pd.DataFrame:
    """Write :data:`GRANULES_CSV` from the cache; returns the table."""
    c = candidates(all_records(df)).rename(columns={"start": "aqua_start", "end": "aqua_end"})
    cols = ["matchup_id", "wmo", "cycle", "float_lat", "float_lon", "float_time",
            "pace_time", "back", "rank", "granule", "url", "aqua_start", "aqua_end",
            "dt_float_h", "dt_pace_h", "day_night", "collection_version", "production"]
    c[cols].to_csv(GRANULES_CSV, index=False)
    print(f"✓ {GRANULES_CSV}  ({len(c)} rows, {c['matchup_id'].nunique()} matchups)")
    return c


# ── report ────────────────────────────────────────────────────────────────────

def _yield_table(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """Matchups with a granule within each of :data:`REPORT_LIMITS`, by one column."""
    parts = {str(k): g for k, g in df.groupby(by, sort=True)}
    parts["all"] = df
    rows = []
    for k, g in parts.items():
        row = {by: k, "n": len(g)}
        for h in REPORT_LIMITS:
            m = int((g["near_h"] <= h).sum())
            row[f"<={h:.0f}h"], row[f"<={h:.0f}h %"] = m, round(100 * m / len(g), 1)
        rows.append(row)
    return pd.DataFrame(rows)


def _median_table(near: pd.DataFrame, max_h: float) -> pd.DataFrame:
    """Median times of the nearest candidate by year, within ``max_h``."""
    near = near[near["dt_float_h"].abs() <= max_h]
    parts = {str(k): g for k, g in near.groupby("year")}
    parts["all"] = near
    return pd.DataFrame([{"year": k, "n": len(g),
                          "Aqua-float": g["dt_float_h"].median(),
                          "|Aqua-float|": g["dt_float_h"].abs().median(),
                          "Aqua-PACE": g["dt_pace_h"].median(),
                          "|Aqua-PACE|": g["dt_pace_h"].abs().median()}
                         for k, g in parts.items()]).round(2)


def report(df: pd.DataFrame) -> str:
    """The tables of prompt 1. Every limit is on the granule start time."""
    n_done = int(df["matchup_id"].isin(read_cache()).sum())
    rec = all_records(df)
    wide = candidates(rec, max_h=np.inf)
    near = wide[wide["rank"] == 1]
    df = df.assign(near_h=df["matchup_id"].map(near.set_index("matchup_id")["dt_float_h"].abs()))

    L = [f"matchups searched: {n_done} of {len(df)}",
         f"CMR records within {SEARCH_H:.0f} h: {len(rec)}; NRT: {int(rec['nrt'].sum())}; "
         f"second record of one file: {int((rec['repeat'] & ~rec['nrt']).sum())}"]
    std = set(rec.loc[~rec["nrt"], "matchup_id"])
    L += [f"matchups with NRT granules only: {len(set(rec['matchup_id']) - std)}",
          f"day/night flag: {wide['day_night'].value_counts(dropna=False).to_dict()}",
          f"collection version: {wide['collection_version'].value_counts(dropna=False).to_dict()}",
          f"PGE version: {rec['pge_version'].value_counts(dropna=False).to_dict()}",
          f"file suffix: {wide['granule'].str.split('.', n=2).str[2].value_counts().to_dict()}",
          f"production month: "
          f"{wide['production'].dt.strftime('%Y-%m').value_counts().sort_index().to_dict()}"]

    L += ["", "By year", _yield_table(df, "year").to_string(index=False),
          "", "By PACE back (deg)", _yield_table(df, "bgroup").to_string(index=False)]
    for h in REPORT_LIMITS:
        ok = df["near_h"] <= h
        cross = pd.crosstab(df["year"], df["bgroup"], margins=True)
        hit = pd.crosstab(df["year"][ok], df["bgroup"][ok], margins=True)
        hit = hit.reindex_like(cross).fillna(0).astype(int)
        txt = hit.astype(str) + "/" + cross.astype(str) + \
            " (" + (100 * hit / cross).round(0).astype(int).astype(str) + "%)"
        L += ["", f"Year x back, within {h:.0f} h", txt.to_string()]

    for h in (LIMIT_H, SEARCH_H):
        L += ["", f"Median times (h), nearest granule, within {h:.0f} h of the float",
              _median_table(near, h).to_string(index=False)]
    for h in (*REPORT_LIMITS, SEARCH_H):
        k = wide[wide["dt_float_h"].abs() <= h].groupby("matchup_id").size()
        k = k.reindex(df["matchup_id"], fill_value=0).value_counts().sort_index()
        L.append(f"granules per matchup within {h:.0f} h: {k.to_dict()}")
    return "\n".join(L)


# ── the MODIS pixel ───────────────────────────────────────────────────────────

def _unit(lat, lon) -> np.ndarray:
    """Unit vectors (n, 3) of positions in degrees."""
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def nearest_line(att, lat: float, lon: float) -> int:
    """The scan line whose great circle passes nearest to a position.

    Uses only the end points of each line (``scan_line_attributes``), so the
    line is right to a few km; :func:`read_granule` searches around it.
    """
    n = np.cross(_unit(att["slat"][:], att["slon"][:]), _unit(att["elat"][:], att["elon"][:]))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    off = np.abs(n @ _unit(lat, lon))
    return int(np.nanargmin(off))


def _read(var, sel) -> np.ndarray:
    """``var[sel]`` as float, fills as NaN, scale and offset applied."""
    raw = var[sel]
    get = lambda k, d: np.asarray(var.attrs.get(k, d)).ravel()[0]
    out = raw.astype(float) * float(get("scale_factor", 1.0)) + float(get("add_offset", 0.0))
    if "_FillValue" in var.attrs:
        out[raw == get("_FillValue", 0)] = np.nan
    return out


def read_granule(fs, c: dict) -> dict:
    """The MODIS pixel of one candidate granule, by the rule of the module doc.

    Args:
        fs: An https fsspec session (:func:`fig_atmcorr._session`).
        c: The candidate: ``url``, ``granule``, ``rank``, ``float_lat``,
            ``float_lon``, ``float_time``, ``pace_lat``, ``pace_lon``,
            ``pace_time``.

    Returns:
        A row with ``stage`` (:data:`STAGES`), the counts of pixels within
        :data:`MAX_KM`, ``flags_nearest`` (flags of the pixel nearest to the
        float) and ``flags_all`` (bits set in every pixel within the limit).
        The products are there only when ``stage`` is ``ok``.
    """
    out = {"granule": c["granule"], "rank": c["rank"]}
    # Close both files explicitly: leaving them open at exit segfaults.
    with fs.open(c["url"], block_size=fa.BLOCK_SIZE, cache_type=fa.CACHE_TYPE) as f, \
            h5py.File(f, "r") as h:
        fa.check_flag_bits(h)
        text = lambda k: np.bytes_(h.attrs[k]).decode()
        out["processing_version"] = text("processing_version")
        out["direction"] = text("startDirection")
        geo, nav, att = h["geophysical_data"], h["navigation_data"], h["scan_line_attributes"]

        # lines around the float
        n_line = nav["latitude"].shape[0]
        i0 = nearest_line(att, c["float_lat"], c["float_lon"])
        lo, hi = max(0, i0 - LINE_PAD), min(n_line, i0 + LINE_PAD + 1)
        lines = slice(lo, hi)
        t_line = att["time"][lines]
        hours = lambda ref: (t_line - ref.timestamp()) / 3600
        dt = hours(c["float_time"])
        if np.abs(dt).min() > LIMIT_H:
            return {**out, "stage": "time", "dt_float_h": dt[np.abs(dt).argmin()]}

        # pixels within the limits
        lat, lon = _read(nav["latitude"], lines), _read(nav["longitude"], lines)
        d_float = haversine_km(lat, lon, c["float_lat"], c["float_lon"])
        d_pace = haversine_km(lat, lon, c["pace_lat"], c["pace_lon"])
        near = (d_float <= MAX_KM) & (np.abs(dt) <= LIMIT_H)[:, None]
        out["n_3km"] = int(near.sum())
        if not near.any():
            return {**out, "stage": "off_swath", "d_float_km": float(np.nanmin(d_float))}
        flags = geo["l2_flags"][lines].astype(np.int64) & 0xFFFFFFFF
        good = l2f.good_mask(flags)
        out["n_3km_good"] = int((near & good).sum())
        out["flags_nearest"] = int(flags[np.unravel_index(np.nanargmin(d_float), flags.shape)])
        out["flags_all"] = int(np.bitwise_and.reduce(flags[near]))
        if not (near & good).any():
            return {**out, "stage": "flagged"}
        ok = near & good & (d_pace <= MAX_KM)
        if not ok.any():
            return {**out, "stage": "pace_dist",
                    "d_pace_km": float(d_pace[near & good].min())}

        # the pixel, and the 3 x 3 box about it (cut at the edge of the granule)
        i, j = np.unravel_index(np.where(ok, d_float, np.inf).argmin(), ok.shape)
        line = lo + int(i)
        rows = slice(max(0, line - 1), min(n_line, line + 2))
        cols = slice(max(0, int(j) - 1), int(j) + 2)
        box_good = l2f.good_mask(geo["l2_flags"][rows, cols].astype(np.int64))
        out.update(stage="ok", line=line, pixel=int(j), lat=lat[i, j], lon=lon[i, j],
                   scan_time=pd.Timestamp(t_line[i], unit="s", tz="UTC").isoformat(),
                   dt_float_h=dt[i], dt_pace_h=hours(c["pace_time"])[i],
                   d_float_km=d_float[i, j], d_pace_km=d_pace[i, j],
                   l2_flags=int(flags[i, j]), n_box=int(box_good.sum()))
        at = (line - rows.start, int(j) - cols.start)
        for v in RRS_VARS:
            box = _read(geo[v], (rows, cols))
            use = box[box_good & np.isfinite(box)]
            out[v] = box[at]
            out[f"{v}_med"] = np.median(use) if len(use) else np.nan
            out[f"{v}_std"] = np.std(use, ddof=1) if len(use) > 1 else np.nan
        for v in OTHER_VARS:
            out[v] = _read(geo[v], (slice(line, line + 1), slice(int(j), int(j) + 1)))[0, 0]
        for v in LINE_VARS:
            out[v] = att[v][line]
    return out


_FS = None        # the https session of one worker process


def read_matchup(cands: list[dict]) -> dict:
    """The row of one matchup: its candidates in turn until one gives a pixel.

    A read that fails is repeated up to :data:`fig_atmcorr.N_TRY` times with a
    new session. If it still fails, the row carries ``error``, whatever the
    other candidates gave, unless one of them gave a pixel.
    """
    global _FS
    t0 = time.time()
    best, error, n_tried = {}, "", 0
    for c in cands:
        n_tried += 1
        for attempt in range(fa.N_TRY):
            try:
                _FS = _FS or fa._session()
                row = read_granule(_FS, c)
                break
            except RuntimeError as e:
                if "l2_flags bit" in str(e):
                    raise                    # another flag order: stop the run
                err = e
            except Exception as e:           # network or token: renew and retry
                err = e
            _FS, row = None, None
            time.sleep(5 * (attempt + 1))
        if row is None:
            error = f"{c['granule']}: {type(err).__name__}: {err}"[:200].replace("\n", " ")
            continue
        if not best or STAGES.index(row["stage"]) > STAGES.index(best["stage"]):
            best = row
        if row["stage"] == "ok":
            error = ""
            break
    return {"matchup_id": cands[0]["matchup_id"], **best, "n_tried": n_tried,
            "read_s": round(time.time() - t0, 2), "error": error}


def load_candidates() -> pd.DataFrame:
    """:data:`GRANULES_CSV` with the position of PACE's fitted pixel (``pab.db``).

    Matchups whose distance from the float does not reproduce the
    ``distance_km`` of the matchup table are printed: the float position in
    ``profiles`` is then not the one the matchup was made with.

    Raises:
        RuntimeError: If there are more than :data:`N_MOVED` of them.
    """
    c = pd.read_csv(GRANULES_CSV)
    for k in ("float_time", "pace_time"):
        c[k] = pd.to_datetime(c[k], format="mixed", utc=True)
    df, _ = fo.load_table()
    p = df[["matchup_id", "ix", "iy", "distance_km"]].merge(
        lh.pixel_latlon(), on=["matchup_id", "ix", "iy"], how="left")
    p = p.rename(columns={"lat": "pace_lat", "lon": "pace_lon"})
    c = c.merge(p[["matchup_id", "pace_lat", "pace_lon", "distance_km"]],
                on="matchup_id", how="left", validate="many_to_one")
    d = haversine_km(c["float_lat"], c["float_lon"], c["pace_lat"], c["pace_lon"])
    off = c.loc[np.abs(d - c["distance_km"]) > 0.05, "matchup_id"].unique()
    if len(off) > N_MOVED:
        raise RuntimeError(f"{len(off)} PACE pixel positions do not reproduce distance_km")
    print("float position differs from the one of the matchup:", *off, sep="\n  ")
    return c.sort_values(["matchup_id", "rank"])


def extract(c: pd.DataFrame, cache, n_workers: int = N_WORKERS) -> pd.DataFrame:
    """Read the matchups of ``c`` that are not yet in ``cache``; append each row.

    Rows with an error are read again on a re-run and replaced.
    """
    if cache.exists():
        old = pd.read_csv(cache)
        good = old["error"].isna()
        if not good.all():               # drop the failed rows, to read them again
            tmp = cache.with_suffix(".tmp")
            old[good].to_csv(tmp, index=False)
            tmp.replace(cache)           # atomic: a stop here cannot lose the cache
        done = set(old.loc[good, "matchup_id"])
    else:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(columns=PIXEL_COLS).to_csv(cache, index=False)
        done = set()
    if tuple(pd.read_csv(cache, nrows=0).columns) != PIXEL_COLS:
        pd.read_csv(cache, dtype=str, keep_default_na=False).reindex(
            columns=PIXEL_COLS, fill_value="").to_csv(cache, index=False)
    todo = [g.to_dict("records") for m, g in c.groupby("matchup_id") if m not in done]
    print(f"{len(done)} cached, {len(todo)} to read, {n_workers} processes", flush=True)
    t0 = time.time()
    # Only this process writes. Spawn: forking an fsspec session deadlocks.
    with ProcessPoolExecutor(n_workers, mp_context=mp.get_context("spawn")) as ex, \
            open(cache, "a", newline="", encoding="utf-8") as fh, \
            open(cache.with_suffix(".status"), "a", encoding="utf-8") as st:
        w = csv.DictWriter(fh, fieldnames=PIXEL_COLS)
        jobs = [ex.submit(read_matchup, x) for x in todo]
        for k, job in enumerate(as_completed(jobs), 1):
            try:
                row = job.result()
            except BaseException:        # flag order, dead worker, or Ctrl-C: stop now
                ex.shutdown(wait=False, cancel_futures=True)
                raise
            w.writerow(row)
            fh.flush()
            st.write(f"{pd.Timestamp.now():%Y-%m-%dT%H:%M:%S} {row['matchup_id']} "
                     f"{row.get('stage', 'FAILED')} {row['read_s']} s {row['error']}\n")
            st.flush()
            if k % 25 == 0 or k == len(jobs) or row["error"]:
                print(f"  {k}/{len(jobs)}  {(time.time() - t0) / 60:.1f} min  {row['error']}",
                      flush=True)
    return pd.read_csv(cache)


def draw_pilot(c: pd.DataFrame) -> pd.DataFrame:
    """The candidates of :data:`PILOT_N` matchups per year, drawn with a fixed seed."""
    m = c.drop_duplicates("matchup_id").sort_values("matchup_id")
    rng = np.random.default_rng(fa.SEED)
    ids = np.concatenate([rng.choice(m.loc[m["pace_time"].dt.year == y, "matchup_id"], n,
                                     replace=False) for y, n in PILOT_N.items()])
    return c[c["matchup_id"].isin(ids)]


def pilot_report(px: pd.DataFrame, c: pd.DataFrame) -> str:
    """The tables of prompt 2."""
    m = c.drop_duplicates("matchup_id")[["matchup_id", "wmo", "cycle", "back", "pace_time"]]
    d = m.merge(px, on="matchup_id", validate="1:1")
    d["year"] = d["pace_time"].dt.year
    order = list(STAGES)
    L = [f"{len(d)} matchups; errors: {int(d['error'].notna().sum())}",
         pd.crosstab(d["year"], d["stage"], margins=True)
         .reindex(columns=order + ["All"], fill_value=0).to_string(),
         f"versions: {d['processing_version'].value_counts(dropna=False).to_dict()}",
         f"candidates tried: {d['n_tried'].value_counts().to_dict()}",
         f"rank of the granule used: {d.loc[d['stage'] == 'ok', 'rank'].value_counts().to_dict()}",
         "", "mask bits of the nearest pixel, matchups that end 'flagged':"]
    mask = l2f.flag_value(l2f.STANDARD_OCEAN_MASK)
    fl = d[d["stage"] == "flagged"]
    L.append(str(pd.Series([n for v in fl["flags_nearest"].astype("int64")
                            for n in l2f.decode(v & mask)]).value_counts().to_dict()))
    L.append("bits set in every pixel within the limit: " + str(pd.Series(
        [n for v in fl["flags_all"].astype("int64") for n in l2f.decode(v & mask)],
        dtype=object).value_counts().to_dict()))
    ok = d[d["stage"] == "ok"]
    bits = pd.Series([n for v in ok["l2_flags"].astype("int64") for n in l2f.decode(v)],
                     dtype=object).value_counts().to_dict()
    L += [f"other bits set on the {len(ok)} pixels kept: {bits}",
          f"fill among the ten bands: {int(ok[list(RRS_VARS)].isna().sum().sum())}; "
          f"negative: {(ok[list(RRS_VARS)] < 0).sum().loc[lambda s: s > 0].to_dict()}", "",
          "read time (s) by outcome:",
          d.groupby("stage")["read_s"].describe()[["count", "50%", "mean", "max"]]
          .round(1).to_string()]
    show = ok.head(10)
    t = show[["wmo", "cycle", "year", "back", "line", "pixel", "d_float_km", "d_pace_km",
              "dt_float_h", "dt_pace_h", "n_box", "aot_869", "angstrom", "chlor_a"]].round(2)
    r = (show[list(RRS_VARS)] * 1e5).round(0).astype("Int64")
    s = (show[[f"{v}_std" for v in RRS_VARS]] * 1e5).round(1)
    L += ["", "ten rows", t.to_string(index=False), "", "Rrs (1e-5 sr-1)",
          r.to_string(index=False), "", "3 x 3 scatter (1e-5 sr-1)", s.to_string(index=False),
          "", "median 3 x 3 scatter of all kept pixels (1e-5 sr-1)",
          (ok[[f"{v}_std" for v in RRS_VARS]].median() * 1e5).round(1).to_dict().__str__()]
    return "\n".join(L)


def _funnel(d: pd.DataFrame, by: str) -> pd.DataFrame:
    """Matchups left after each step, by one column of ``d``."""
    parts = {str(k): g for k, g in d.groupby(by, sort=True)} | {"all": d}
    rank = lambda g: g["stage"].map({v: i for i, v in enumerate(STAGES)})  # NaN where nothing was read
    return pd.DataFrame([{by: k, "sample": len(g), "granule": int(g["has_granule"].sum()),
                          "within 4 h": int((rank(g) >= STAGES.index("off_swath")).sum()),
                          "pixel 3 km": int((rank(g) >= STAGES.index("flagged")).sum()),
                          "unflagged": int((rank(g) >= STAGES.index("pace_dist")).sum()),
                          "near PACE px": int((g["stage"] == "ok").sum()),
                          "kept %": round(100 * (g["stage"] == "ok").mean(), 1)}
                         for k, g in parts.items()])


def _flag_table(d: pd.DataFrame, col: str, names) -> pd.DataFrame:
    """Percent of the rows of ``d`` with each flag set in ``col``, by back group."""
    parts = {k: g for k, g in d.groupby("bgroup")} | {"all": d}
    return pd.DataFrame([{"back": k, "n": len(g), **{
        n: round(100 * l2f.is_set(g[col].astype("int64"), n).mean(), 1) for n in names}}
        for k, g in parts.items()])


def pixels_report(df: pd.DataFrame) -> str:
    """The tables of prompt 3, for the sample ``df`` (:func:`load_sample`)."""
    px = pd.read_csv(PIXELS_CSV)
    if px["matchup_id"].duplicated().any():
        raise RuntimeError("a matchup is in the table twice")
    df = df[~df["matchup_id"].isin(LEFT_OUT)]
    c = pd.read_csv(GRANULES_CSV)
    d = df[["matchup_id", "wmo", "cycle", "back", "bgroup", "year"]].merge(
        px, on="matchup_id", how="left", validate="1:1")
    d["has_granule"] = d["matchup_id"].isin(c["matchup_id"])
    n_unread = int((d["has_granule"] & ~d["matchup_id"].isin(px["matchup_id"])).sum())
    ok, fl = d[d["stage"] == "ok"], d[d["stage"] == "flagged"]
    near, far = int((ok["back"] < 20).sum()), int((ok["back"] > 50).sum())
    cols = list(RRS_VARS)
    L = [f"left out: {len(LEFT_OUT)}; not read yet: {n_unread}; "
         f"failed reads: {int(d['error'].notna().sum())}",
         f"candidates tried: {d['n_tried'].value_counts().sort_index().to_dict()}; "
         f"rank used: {ok['rank'].value_counts().sort_index().to_dict()}",
         f"versions: {d['processing_version'].value_counts().to_dict()}",
         "", "By year", _funnel(d, "year").to_string(index=False),
         "", "By PACE back", _funnel(d, "bgroup").to_string(index=False),
         "", "Kept, year x back", pd.crosstab(ok["year"], ok["bgroup"], margins=True).to_string(),
         "", "Flags of the pixels kept (%)",
         _flag_table(ok, "l2_flags", ("MODGLINT", "PRODWARN", "PRODFAIL", "HIPOL", "ABSAER",
                                      "TURBIDW", "COASTZ", "CHLWARN", "ATMWARN")
                     ).to_string(index=False),
         "", "Matchups lost to flags: flags of the pixel nearest to the float (%)",
         _flag_table(fl, "flags_nearest", ("CLDICE", "HILT", "HIGLINT", "STRAYLIGHT", "HISATZEN",
                                           "HISOLZEN", "ATMFAIL", "LOWLW", "MAXAERITER",
                                           "COCCOLITH", "LAND", "CHLFAIL")
                     ).to_string(index=False),
         "", "Distances (km), times (h) and good pixels of 3 x 3 of the pixels kept",
         ok[["d_float_km", "d_pace_km", "dt_float_h", "dt_pace_h", "n_box"]]
         .quantile([0, .16, .5, .84, 1]).round(2).to_string(),
         "", "Rrs of the pixels kept: fill, negative, and median 3 x 3 scatter (1e-5 sr-1)",
         pd.DataFrame({"fill": ok[cols].isna().sum(), "negative": (ok[cols] < 0).sum(),
                       "scatter": [ok[f"{v}_std"].median() * 1e5 for v in cols]})
         .round(1).to_string(),
         "", f"fill in the other products: {ok[list(OTHER_VARS)].isna().sum().to_dict()}",
         f"floats: {ok['wmo'].nunique()}; read time: median {px['read_s'].median():.1f} s, "
         f"max {px['read_s'].max():.0f} s",
         f"near (back < 20): {near}; far (back > 50): {far}"]
    if near < N_NEAR_MIN:
        L.append(f"STOP: fewer than {N_NEAR_MIN} near matchups")
    return "\n".join(L)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Run one sub-command (see the module doc)."""
    ap = argparse.ArgumentParser(description="Aqua MODIS granules over the PACE-Argo matchups")
    sub = ap.add_subparsers(dest="step", required=True)
    p = sub.add_parser("search", help="search CMR and write modis_granules.csv")
    p.add_argument("--limit", type=int, help="search at most this many new matchups")
    sub.add_parser("report", help="print the tables of prompt 1")
    p = sub.add_parser("pilot", help="read the 40 pilot matchups and report (prompt 2)")
    p.add_argument("--workers", type=int, default=N_WORKERS)
    p = sub.add_parser("pixels", help="read every matchup with a granule (prompt 3)")
    p.add_argument("--workers", type=int, default=N_WORKERS)
    sub.add_parser("pixels-report", help="print the tables of prompt 3")
    args = ap.parse_args()

    if args.step == "pixels":
        c = load_candidates()
        px = extract(c[~c["matchup_id"].isin(LEFT_OUT)], PIXELS_CSV, args.workers)
        n_fail = int(px["error"].notna().sum())
        print(f"done: {len(px)} rows, {n_fail} failed")
        if n_fail:
            raise SystemExit("run again to repeat the failed reads")
        return
    if args.step == "pilot":
        c = draw_pilot(load_candidates())
        t0 = time.time()
        px = extract(c, PILOT_CSV, args.workers)
        print(f"wall time {time.time() - t0:.0f} s")
        print(pilot_report(px, c))
        return

    df = load_sample()
    if args.step == "search":
        n_fail = search(df, limit=args.limit)
        write_csv(df)
        if n_fail:
            raise SystemExit(f"{n_fail} searches failed; run again to repeat them")
    elif args.step == "report":
        print(report(df))
    elif args.step == "pixels-report":
        print(pixels_report(df))


if __name__ == "__main__":
    main()
