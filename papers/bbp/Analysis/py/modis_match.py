"""
Aqua MODIS granules over the PACE–Argo matchups
(``papers/bbp/prompts/modis_compare.md``, Execution prompt 1).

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

Usage:
    python modis_match.py search [--limit N]   # CMR searches, then the CSV
    python modis_match.py report               # the tables of prompt 1
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd
import requests

import fig_atmcorr as fa          # sibling module: the back groups, the cache folder
import fig_offset as fo           # sibling module: the matchup table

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


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Run one sub-command (see the module doc)."""
    ap = argparse.ArgumentParser(description="Aqua MODIS granules over the PACE-Argo matchups")
    sub = ap.add_subparsers(dest="step", required=True)
    p = sub.add_parser("search", help="search CMR and write modis_granules.csv")
    p.add_argument("--limit", type=int, help="search at most this many new matchups")
    sub.add_parser("report", help="print the tables of prompt 1")
    args = ap.parse_args()

    df = load_sample()
    if args.step == "search":
        n_fail = search(df, limit=args.limit)
        write_csv(df)
        if n_fail:
            raise SystemExit(f"{n_fail} searches failed; run again to repeat them")
    elif args.step == "report":
        print(report(df))


if __name__ == "__main__":
    main()
