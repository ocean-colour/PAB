"""
Atmospheric corrections and the additive offset in PACE Rrs
(``papers/bbp/prompts/atmospheric_corrections.md``, Prompts/Aerosol products).

Do the aerosol products retrieved by NASA change with ``back``? Over the open
ocean the true aerosol should not know where the sensor is.

Step 1 (prompt 2): read ``aot_865``, ``angstrom`` and ``l2_flags`` from the
NASA L2 AOP granule at the fitted pixel (``ix``, ``iy``) of each matchup in a
subset of the sample (:func:`select_subset`). The granules are read lazily over
https through ``earthaccess`` (Q&A/Aerosol products 1): a 1 MiB block cache
needs about three range requests per granule (the HDF5 metadata, the
adjacent ``aot_865`` and ``angstrom`` chunks, and the ``l2_flags`` chunk). The
values are appended to a CSV cache under ``$PAB_DATA_DIR/scrutinize/``, keyed
by ``matchup_id``, so a run can be stopped and resumed, or extended to more
matchups without re-reading.

The matchup table, its geometry and its red continuum come from
:func:`fig_offset.load_table` (2,730 matchups, 577 floats; already the Matchup
Sample: |Δt| ≤ 3 h, Δx < 3 km, unflagged, without float 5907147).

Usage:
    python papers/bbp/Analysis/py/fig_atmcorr.py <n>     # step n (default 1)

    1: extract the aerosol products for the subset (prompt 2) and report.
    2: extend the extraction to the whole sample (Q&A/Aerosol products A6).
"""

from __future__ import annotations

import csv
import sqlite3
import sys
import time
from pathlib import Path

import earthaccess
import h5py
import matplotlib.pyplot as plt   # noqa: F401  (figures of prompts 3-5)
import numpy as np
import pandas as pd

import fig_offset as fo           # sibling module: the table and offsets
import fig_red_scan as frs        # sibling module: geometry, zones, binning
from pab.pace import flags as l2f

# ── constants ─────────────────────────────────────────────────────────────────

PAB_VERSION = frs.PAB_VERSION
DEFAULT_OUT_DIR = frs.DEFAULT_OUT_DIR
SEED = frs.SEED

#: ``back`` groups of the balanced random draw (deg): < 20, 20-50, > 50.
BACK_GROUPS = (("lt20", 0.0, 20.0), ("20-50", 20.0, 50.0), ("gt50", 50.0, 180.0))
#: Matchups drawn at random per ``back`` group from the floats outside the
#: 34 with at least 3 near and 3 far (Q&A/Aerosol products A2).
N_DRAW_PER_GROUP = 100

#: The variables read at the fitted pixel (Q&A/Aerosol products A1).
AER_VARS = ("aot_865", "angstrom", "l2_flags")

#: The cache of the aerosol products, one row per matchup.
CACHE_AER = frs.CACHE_DIR / f"atmcorr_aerosol_v{PAB_VERSION}.csv"
CACHE_COLS = ("matchup_id", "granule", *AER_VARS, "read_s", "error")

#: fsspec settings found best in Q&A/Aerosol products 1.
BLOCK_SIZE = 2 ** 20
CACHE_TYPE = "blockcache"
#: Attempts per granule; the session is renewed between attempts.
N_TRY = 3


# ── table and subset ──────────────────────────────────────────────────────────

def granule_of(matchup_id: str) -> str:
    """The L2 granule file name in a ``matchup_id`` (``<wmo>_<cycle>_<file>``)."""
    return matchup_id.split("_", 2)[2]


def load_table(db: Path | None = None) -> tuple[pd.DataFrame, dict]:
    """:func:`fig_offset.load_table` with the granule name and https URL added.

    The URL is ``granules.data_url`` in ``pab.db`` (opened read-only), joined
    on the granule file name.
    """
    df, spec = fo.load_table()
    df["granule"] = df["matchup_id"].map(granule_of)

    db = Path(db or frs.DEFAULT_DB)
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        urls = pd.read_sql("SELECT data_url FROM granules", con)["data_url"]
    finally:
        con.close()
    by_name = {u.rsplit("/", 1)[1]: u for u in urls.dropna()}
    df["url"] = df["granule"].map(by_name)
    if df["url"].isna().any():
        raise RuntimeError(f"{int(df['url'].isna().sum())} matchups have no "
                           "granule URL in pab.db")
    return df, spec


def back_group(back) -> np.ndarray:
    """The :data:`BACK_GROUPS` label of each ``back`` (deg)."""
    back = np.asarray(back, float)
    out = np.full(len(back), "", dtype=object)
    for name, lo, hi in BACK_GROUPS:
        out[(back >= lo) & (back < hi)] = name
    return out


def select_subset(df: pd.DataFrame, n_per_group: int = N_DRAW_PER_GROUP,
                  seed: int = SEED) -> pd.DataFrame:
    """The matchups to read: two parts, labelled in the column ``part``.

    * ``core``: every matchup of the floats with at least
      :data:`fig_offset.N_MIN_FLOAT` near and far matchups
      (:func:`fig_offset.per_float`; 34 floats).
    * ``draw``: ``n_per_group`` matchups drawn at random, without
      replacement, from each :data:`BACK_GROUPS` group of the other floats.
      The seed is fixed, so the draw repeats.
    """
    core_wmo = set(fo.per_float(df)["wmo"])
    core = df[df["wmo"].isin(core_wmo)].assign(part="core")

    rest = df[~df["wmo"].isin(core_wmo)].copy()
    rest["bgroup"] = back_group(rest["back"])
    rng = np.random.default_rng(seed)
    draws = []
    for name, _, _ in BACK_GROUPS:
        pool = rest[rest["bgroup"] == name]
        take = rng.choice(len(pool), size=min(n_per_group, len(pool)), replace=False)
        draws.append(pool.iloc[np.sort(take)])
    draw = pd.concat(draws).drop(columns="bgroup").assign(part="draw")

    sub = pd.concat([core, draw], ignore_index=True)
    sub["bgroup"] = back_group(sub["back"])
    return sub


# ── remote read ───────────────────────────────────────────────────────────────

def _session():
    """Log in to Earthdata (``~/.netrc``) and return an https fsspec session."""
    earthaccess.login(strategy="netrc")
    return earthaccess.get_fsspec_https_session()


def _decode(var, raw) -> float:
    """Apply ``_FillValue``, ``scale_factor`` and ``add_offset`` to one value."""
    fill = var.attrs.get("_FillValue")
    if fill is not None and raw == np.asarray(fill).ravel()[0]:
        return np.nan
    scale = float(np.asarray(var.attrs.get("scale_factor", 1.0)).ravel()[0])
    offset = float(np.asarray(var.attrs.get("add_offset", 0.0)).ravel()[0])
    return float(raw) * scale + offset


def check_flag_bits(h) -> None:
    """Raise if the file's ``l2_flags`` bit order differs from
    :data:`pab.pace.flags.L2_FLAG_BITS`.

    Reads the ``flag_masks`` and ``flag_meanings`` attributes, which sit in the
    HDF5 metadata already fetched on open (no extra request).
    """
    var = h["geophysical_data/l2_flags"]
    masks = np.asarray(var.attrs["flag_masks"]).astype(np.int64)
    names = var.attrs["flag_meanings"]
    names = (names.decode() if isinstance(names, bytes) else str(names)).split()
    for name, mask in zip(names, masks):
        bit = int(np.log2(mask & 0xFFFFFFFF)) if mask else -1
        # SPARE names several unused bits in the file; skip it
        if name != "SPARE" and name in l2f.L2_FLAG_BITS and l2f.L2_FLAG_BITS[name] != bit:
            raise RuntimeError(f"l2_flags bit of {name}: file {bit}, "
                               f"pab.pace.flags {l2f.L2_FLAG_BITS[name]}")


def read_pixel(fs, url: str, ix: int, iy: int, check_flags: bool = False) -> dict:
    """``aot_865``, ``angstrom`` and ``l2_flags`` at line ``ix``, pixel ``iy``.

    Args:
        fs: An https fsspec session (:func:`_session`).
        url: The granule's https URL.
        ix, iy: 0-based scan line and cross-track pixel.
        check_flags: Also run :func:`check_flag_bits` on this file.

    Returns:
        ``{var: value}``; fills are NaN, ``l2_flags`` is an int.
    """
    out = {}
    # Close both files explicitly: leaving them open at exit segfaults.
    with fs.open(url, block_size=BLOCK_SIZE, cache_type=CACHE_TYPE) as f, \
            h5py.File(f, "r") as h:
        if check_flags:
            check_flag_bits(h)
        g = h["geophysical_data"]
        for name in ("aot_865", "angstrom"):
            out[name] = _decode(g[name], g[name][ix, iy])
        out["l2_flags"] = int(g["l2_flags"][ix, iy])
    return out


def extract_aerosol(sub: pd.DataFrame, cache: Path = CACHE_AER,
                    limit: int | None = None) -> pd.DataFrame:
    """Read the aerosol products for every matchup of ``sub`` not yet cached.

    Serial (Q&A/Aerosol products A3). Each row is appended to ``cache`` as soon
    as it is read, so an interrupted run resumes where it stopped. A granule
    that fails :data:`N_TRY` times is cached with its error and NaN values;
    delete those rows to retry them.

    Args:
        sub: The subset (:func:`select_subset`); needs ``matchup_id``,
            ``granule``, ``url``, ``ix``, ``iy``.
        cache: The CSV cache.
        limit: Read at most this many new matchups (for a test run).

    Returns:
        The cache rows of the matchups in ``sub``.
    """
    cache = Path(cache)
    done = set(pd.read_csv(cache)["matchup_id"]) if cache.exists() else set()
    todo = sub[~sub["matchup_id"].isin(done)]
    if limit is not None:
        todo = todo.iloc[:limit]
    print(f"{len(done)} cached, {len(todo)} to read")

    if len(todo):
        cache.parent.mkdir(parents=True, exist_ok=True)
        new_file = not cache.exists()
        fs = _session()
        checked = bool(done)        # check the flag bit order on the first read
        t0 = time.time()
        with open(cache, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CACHE_COLS)
            if new_file:
                w.writeheader()
            for k, r in enumerate(todo.itertuples(index=False), 1):
                row = {"matchup_id": r.matchup_id, "granule": r.granule, "error": ""}
                for attempt in range(N_TRY):
                    t1 = time.time()
                    try:
                        row.update(read_pixel(fs, r.url, int(r.ix), int(r.iy),
                                              check_flags=not checked))
                        checked = True
                        row["error"] = ""
                        break
                    except RuntimeError:
                        raise                # a flag-bit mismatch: stop
                    except Exception as e:   # network or token: renew and retry
                        row["error"] = f"{type(e).__name__}: {e}"[:200]
                        time.sleep(5 * (attempt + 1))
                        fs = _session()
                row["read_s"] = round(time.time() - t1, 2)
                w.writerow(row)
                fh.flush()
                if k % 25 == 0 or k == len(todo):
                    el = time.time() - t0
                    print(f"  {k}/{len(todo)}  {el / 60:.1f} min  "
                          f"({el / k:.1f} s each)", flush=True)

    aer = pd.read_csv(cache)
    return aer[aer["matchup_id"].isin(sub["matchup_id"])]


# ── report ────────────────────────────────────────────────────────────────────

def extraction_report(sub: pd.DataFrame, aer: pd.DataFrame) -> str:
    """Plain-text summary of the extraction for the Q&A.

    Counts per part and ``back`` group, failed reads, missing retrievals, and
    the ``l2_flags`` bits set on these matchups (all are unflagged under
    :data:`pab.pace.flags.STANDARD_OCEAN_MASK`).
    """
    d = sub.merge(aer, on=["matchup_id", "granule"], how="left")
    lines = [f"subset: {len(d)} matchups, {d['wmo'].nunique()} floats"]

    # counts per part and back group
    tab = d.pivot_table(index="part", columns="bgroup", values="matchup_id",
                        aggfunc="count", fill_value=0)
    tab["all"] = tab.sum(axis=1)
    lines += ["", "matchups per part and back group:", tab.to_string()]
    fl = d.groupby("part")["wmo"].nunique()
    lines += ["floats per part: " + ", ".join(f"{k} {v}" for k, v in fl.items())]

    # failures and missing retrievals
    err = d["error"].fillna("").astype(str) != ""
    lines += ["", f"failed reads: {int(err.sum())}"]
    if err.any():
        lines += ["  " + s for s in d.loc[err, "error"].value_counts().head(5)
                  .to_string().splitlines()]
    ok = d[~err]
    for v in ("aot_865", "angstrom"):
        lines.append(f"{v}: {int(ok[v].isna().sum())} of {len(ok)} are fill")
    lines.append(f"read time: median {ok['read_s'].median():.1f} s, "
                 f"total {d['read_s'].sum() / 60:.0f} min")

    # flag bits on the matchups we call unflagged
    fv = ok["l2_flags"].dropna().astype(np.int64)
    masked = l2f.flag_value(l2f.STANDARD_OCEAN_MASK)
    lines += ["", f"l2_flags: {int((fv & masked != 0).sum())} of {len(fv)} carry "
              "a bit of the standard ocean mask (expected 0)",
              f"          {int((fv == 0).sum())} have no bit set",
              "", "bits set, % of matchups per back group:"]
    rows = []
    groups = [g for g, _, _ in BACK_GROUPS]
    for name, bit in sorted(l2f.L2_FLAG_BITS.items(), key=lambda kv: kv[1]):
        has = (ok["l2_flags"].fillna(0).astype(np.int64) & (1 << bit)) != 0
        if not has.any():
            continue
        row = {"flag": name, "bit": bit, "n": int(has.sum())}
        for g in groups:
            inb = ok["bgroup"] == g
            row[g] = 100 * has[inb].mean() if inb.any() else np.nan
        rows.append(row)
    lines.append(pd.DataFrame(rows).to_string(index=False, float_format="%.1f"))
    return "\n".join(lines)


# ── main ──────────────────────────────────────────────────────────────────────

#: The steps :func:`main` knows.
STEPS = (1, 2)


def main(flg: int):
    """Run step ``flg`` (see :data:`STEPS`) with the module defaults.

    1: :func:`select_subset`, :func:`extract_aerosol` into :data:`CACHE_AER`,
       and :func:`extraction_report` (prompt 2).
    2: the same for every matchup of the sample (A6). Matchups already in
       the cache are not read again; ``part`` is ``core``/``draw`` for the
       subset and ``rest`` for the others.
    """
    if flg == 1:
        df, _ = load_table()
        sub = select_subset(df)
        aer = extract_aerosol(sub)
        print(extraction_report(sub, aer))
        print(f"✓ {CACHE_AER}")
    elif flg == 2:
        df, _ = load_table()
        sub = select_subset(df)
        rest = df[~df["matchup_id"].isin(sub["matchup_id"])].assign(part="rest")
        rest["bgroup"] = back_group(rest["back"])
        full = pd.concat([sub, rest], ignore_index=True)
        aer = extract_aerosol(full)
        print(extraction_report(full, aer))
        print(f"✓ {CACHE_AER}")
    else:
        raise ValueError(f"Unknown step {flg}; choose from {STEPS}")


if __name__ == "__main__":
    # python fig_atmcorr.py <n>; no argument means step 1
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
