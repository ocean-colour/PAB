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
    3: figure ``figs/fig_atmcorr_aerosol.png`` and its report (prompt 3).
    4: figure ``figs/fig_atmcorr_aerosol_thetas.png`` and its report (prompt 4).
    5: figure ``figs/fig_atmcorr_aerosol_offset.png`` and its report (prompt 5).
"""

from __future__ import annotations

import csv
import sqlite3
import sys
import time
from pathlib import Path

import earthaccess
import h5py
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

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


# ── aerosol products against back (prompt 3) ──────────────────────────────────

#: ``back`` bins of figure 3 (deg): 10° over the full range of the sample.
AER_BACK_EDGES = tuple(range(0, 110, 10))
#: Minimum matchups in a bin for a median (all matchups; per zone; per split).
N_MIN_BIN = frs.N_MIN_BIN
#: The two products plotted, with axis labels.
AER_QUANT = {"aot_865": r"$\tau_a(865)$", "angstrom": r"Ångström exponent $\alpha$"}
#: Far references of the per-float differences: this doc's, and the report's.
FAR_REFS = (50.0, 40.0)
#: Bit of the absorbing-aerosol flag.
ABSAER_BIT = l2f.L2_FLAG_BITS["ABSAER"]


def load_aerosol(db: Path | None = None) -> pd.DataFrame:
    """The matchup table joined to the aerosol cache, for every matchup.

    Adds ``zone`` (:func:`fig_red_scan.zone_of`), ``absaer`` (bool) and
    ``bgroup``. Raises if any matchup of the sample is missing from the cache
    or has a failed read.
    """
    df, _ = load_table(db)
    aer = pd.read_csv(CACHE_AER)
    d = df.merge(aer, on=["matchup_id", "granule"], how="left", validate="1:1")
    miss = d["aot_865"].isna() & d["error"].isna()
    bad = d["error"].fillna("").astype(str) != ""
    if miss.any() or bad.any():
        raise RuntimeError(f"aerosol cache: {int(miss.sum())} matchups missing, "
                           f"{int(bad.sum())} failed; run step 2")
    d["zone"] = frs.zone_of(d["iy"])
    d["absaer"] = (d["l2_flags"].to_numpy(np.int64) & (1 << ABSAER_BIT)) != 0
    d["bgroup"] = back_group(d["back"])
    return d


def per_float_aer(d: pd.DataFrame, far_min: float,
                  near_max: float = fo.NEAR_MAX,
                  n_min: int = fo.N_MIN_FLOAT) -> pd.DataFrame:
    """Per-float median near minus median far of each :data:`AER_QUANT`.

    Near is ``back`` < ``near_max``, far is ``back`` > ``far_min``; a float
    enters with at least ``n_min`` matchups in each.

    Returns:
        One row per float: ``wmo, n_near, n_far`` and ``d_<var>``.
    """
    rows = []
    for wmo, s in d.groupby("wmo"):
        a, b = s[s["back"] < near_max], s[s["back"] > far_min]
        if len(a) < n_min or len(b) < n_min:
            continue
        row = {"wmo": wmo, "n_near": len(a), "n_far": len(b)}
        for v in AER_QUANT:
            row[f"d_{v}"] = a[v].median() - b[v].median()
        rows.append(row)
    return pd.DataFrame(rows)


def _boot_median_ci(x, rng, n_boot: int = frs.N_BOOT):
    """Median of ``x`` and its bootstrap 16-84 % range."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    boot = np.median(x[rng.integers(0, len(x), (n_boot, len(x)))], axis=1)
    return (np.median(x), *np.percentile(boot, [16, 84]))


def aerosol_analysis(d: pd.DataFrame) -> dict:
    """Everything figure 3 and its Q&A report need.

    Returns a dict with:

    * ``bins[var][key]``: :func:`fig_red_scan.binned_boot` tables against
      ``back`` for ``key`` in ``all``, each zone, ``absaer`` and ``clean``
      (without ABSAER);
    * ``frac_absaer``: per ``back`` bin, ``n`` and the ABSAER fraction;
    * ``rho[var][key]``: Spearman ρ and p of ``var`` against ``back`` for
      ``all`` and ``clean``;
    * ``pf[far_min]``: :func:`per_float_aer` for each of :data:`FAR_REFS`,
      and ``pf_clean[far_min]`` the same without ABSAER matchups;
    * ``pf_sum``: median per-float differences with bootstrap ranges.
    """
    edges = AER_BACK_EDGES
    rng = np.random.default_rng(SEED)
    subsets = {"all": d, "absaer": d[d["absaer"]], "clean": d[~d["absaer"]]}
    subsets.update({z: d[d["zone"] == z] for z in frs.ZONES})

    bins, rho = {}, {}
    for v in AER_QUANT:
        bins[v] = {k: frs.binned_boot(s["back"], s[v], edges, rng=rng)
                   for k, s in subsets.items()}
        rho[v] = {k: spearmanr(subsets[k]["back"], subsets[k][v])
                  for k in ("all", "clean")}

    # fraction of ABSAER matchups per back bin
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        inb = (d["back"] >= lo) & (d["back"] < hi)
        rows.append({"lo": lo, "hi": hi, "n": int(inb.sum()),
                     "frac": d.loc[inb, "absaer"].mean() if inb.any() else np.nan})
    frac = pd.DataFrame(rows)

    pf = {f: per_float_aer(d, f) for f in FAR_REFS}
    pf_clean = {f: per_float_aer(subsets["clean"], f) for f in FAR_REFS}
    sums = []
    for label, tabs in (("all", pf), ("clean", pf_clean)):
        for f, t in tabs.items():
            row = {"sample": label, "far": f"> {f:g}°", "n_float": len(t)}
            for v in AER_QUANT:
                m, b16, b84 = _boot_median_ci(t[f"d_{v}"], rng) if len(t) else (np.nan,) * 3
                row.update({f"{v}": m, f"{v}_16": b16, f"{v}_84": b84,
                            f"{v}_npos": int((t[f"d_{v}"] > 0).sum()) if len(t) else 0})
            sums.append(row)
    return {"bins": bins, "frac_absaer": frac, "rho": rho, "pf": pf,
            "pf_clean": pf_clean, "pf_sum": pd.DataFrame(sums), "n": len(d),
            "n_float": d["wmo"].nunique()}


def aerosol_report(aa: dict) -> str:
    """Plain-text tables of :func:`aerosol_analysis` for the Q&A."""
    out = [f"{aa['n']} matchups, {aa['n_float']} floats"]
    for v in AER_QUANT:
        for key in ("all", "clean", "absaer", *frs.ZONES):
            b = aa["bins"][v][key]
            out += ["", f"{v}, {key}: median [16-84 %] per back bin"]
            for r in b.itertuples():
                if r.n == 0:
                    continue
                med = (f"{r.med:.4f} [{r.b16:.4f}, {r.b84:.4f}]" if np.isfinite(r.med)
                       else "   –")
                out.append(f"  {r.lo:3.0f}-{r.hi:3.0f}  n={r.n:4d}  {med}")
        for k, (r, p) in aa["rho"][v].items():
            out.append(f"Spearman {v} vs back, {k}: rho = {r:+.3f}, p = {p:.1e}")
    out += ["", "ABSAER fraction per back bin:"]
    for r in aa["frac_absaer"].itertuples():
        if r.n:
            out.append(f"  {r.lo:3.0f}-{r.hi:3.0f}  n={r.n:4d}  {100 * r.frac:5.1f} %")
    out += ["", "per-float near minus far (median [16-84 %], n positive):"]
    for r in aa["pf_sum"].to_dict("records"):
        txt = [f"  {r['sample']:5s} far {r['far']}: {r['n_float']} floats"]
        for v in AER_QUANT:
            txt.append(f"{v} {r[v]:+.4f} [{r[v + '_16']:+.4f}, {r[v + '_84']:+.4f}] "
                       f"({r[v + '_npos']}+)")
        out.append(";  ".join(txt))
    return "\n".join(out)


def _plot_bins(ax, b: pd.DataFrame, color, label, ls="-", marker="o", dx=0.0):
    """Binned medians with their bootstrap range as error bars."""
    ok = np.isfinite(b["med"])
    ax.errorbar(b.loc[ok, "mid"] + dx, b.loc[ok, "med"],
                yerr=[b.loc[ok, "med"] - b.loc[ok, "b16"],
                      b.loc[ok, "b84"] - b.loc[ok, "med"]],
                color=color, ls=ls, marker=marker, ms=5, capsize=2, lw=1.5,
                label=label)


def fig_atmcorr_aerosol(d: pd.DataFrame | None = None, out=None):
    """``aot_865`` and ``angstrom`` against ``back`` (figure 3, prompt 3).

    One row per product. Left: every matchup (grey) with the binned medians
    of all matchups and of each scan zone. Middle: the binned medians with
    and without ABSAER, and (``aot_865`` row) the ABSAER fraction per bin.
    Right: the per-float near minus far differences for far ``back`` > 50°
    and > 40°; the black diamond and bar are the median and the 16-84 %
    spread over floats (the bootstrap error of the median is in the report).

    Args:
        d: The table of :func:`load_aerosol`; read if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, aa)`` with ``aa`` from :func:`aerosol_analysis`.
    """
    d = load_aerosol() if d is None else d
    aa = aerosol_analysis(d)
    with plt.rc_context(frs.RC):
        fig, axes = plt.subplots(2, 3, figsize=(16, 9.5), constrained_layout=True,
                                 gridspec_kw={"width_ratios": [1.25, 1.25, 0.8]})
        for i, (v, lab) in enumerate(AER_QUANT.items()):
            bins = aa["bins"][v]

            # left: scatter, all and per zone
            ax = axes[i, 0]
            ax.scatter(d["back"], d[v], s=3, color="0.75", alpha=0.5,
                       rasterized=True, label="matchups")
            _plot_bins(ax, bins["all"], "k", "all", dx=0.0)
            for j, z in enumerate(frs.ZONES):
                _plot_bins(ax, bins[z], frs.ZONE_COLORS[z], z, ls="--",
                           marker="s", dx=(j - 1) * 1.2)
            ax.set_ylabel(lab)
            if v == "aot_865":
                ax.set_yscale("log")
                ax.set_ylim(0.01, 0.4)
            else:
                ax.set_ylim(-0.3, 2.2)
            ax.legend(loc="best", frameon=False, fontsize=9, ncol=2)

            # middle: with and without ABSAER
            ax = axes[i, 1]
            _plot_bins(ax, bins["all"], "k", "all")
            _plot_bins(ax, bins["clean"], "C4", "without ABSAER", ls="--",
                       marker="s", dx=-1.0)
            _plot_bins(ax, bins["absaer"], "C1", "with ABSAER", ls=":",
                       marker="^", dx=1.0)
            ax.set_ylabel(lab)
            if v == "aot_865":
                tw = ax.twinx()
                f = aa["frac_absaer"]
                ok = f["n"] >= N_MIN_BIN
                tw.bar(0.5 * (f.loc[ok, "lo"] + f.loc[ok, "hi"]),
                       100 * f.loc[ok, "frac"], width=8, color="C1", alpha=0.15)
                tw.set_ylabel("ABSAER fraction (%)", color="C1")
                tw.set_ylim(0, 100)
                tw.spines["right"].set_visible(True)
                ax.set_zorder(tw.get_zorder() + 1)
                ax.patch.set_visible(False)
            ax.legend(loc="upper right", frameon=False, fontsize=9)

            # right: per-float differences
            ax = axes[i, 2]
            for k, (f, col) in enumerate(zip(FAR_REFS, ("C3", "C0"))):
                t = aa["pf"][f]
                y = t[f"d_{v}"].to_numpy(float)
                xj = k + np.random.default_rng(SEED + k).uniform(-0.15, 0.15, len(y))
                ax.scatter(xj, y, s=14, color=col, alpha=0.6)
                ax.errorbar(k + 0.3, np.median(y), fmt="D", color="k", ms=6,
                            yerr=[[np.median(y) - np.percentile(y, 16)],
                                  [np.percentile(y, 84) - np.median(y)]], capsize=3)
            ax.axhline(0, color="0.5", lw=0.8)
            ax.set_xticks([0, 1], [f"far > {FAR_REFS[0]:g}°\n({len(aa['pf'][FAR_REFS[0]])} floats)",
                                   f"far > {FAR_REFS[1]:g}°\n({len(aa['pf'][FAR_REFS[1]])} floats)"])
            ax.set_xlim(-0.5, 1.6)
            ax.set_ylabel(f"near − far, {lab}")

        for ax in axes[1, :2]:
            ax.set_xlabel("back (deg)")
        for ax in axes[:, :2].ravel():
            ax.set_xlim(0, 90)
        axes[0, 0].set_title("all matchups and scan zones")
        axes[0, 1].set_title("with and without ABSAER")
        axes[0, 2].set_title(f"per float (≥ {fo.N_MIN_FLOAT} near and far)")
        axes[1, 0].annotate(r"$\alpha$ floor: 32 matchups, 28 at back < 20°",
                            xy=(12, -0.16), xytext=(30, -0.25), fontsize=9,
                            arrowprops={"arrowstyle": "->", "color": "0.3"})
        fig.suptitle(f"PAB v{PAB_VERSION}: NASA L2 aerosol products at the fitted "
                     f"pixel, {aa['n']} matchups, {aa['n_float']} floats; medians "
                     f"with bootstrap 16–84 %, bins with ≥ {N_MIN_BIN}", fontsize=12)
        if out is not None:
            fig.savefig(out)
    return fig, aa


# ── aerosol products at fixed θ_s (prompt 4) ──────────────────────────────────

#: θ_s bins of figure 4 (deg, left-closed). ≥ 60° overlaps ≥ 45° (A8).
THETA_S_BINS = ((0.0, 30.0), (30.0, 45.0), (45.0, 90.0), (60.0, 90.0))


def _ts_label(lo: float, hi: float) -> str:
    """Label of a θ_s bin."""
    return f"θs ≥ {lo:g}°" if hi >= 90 else f"θs {lo:g}–{hi:g}°"


def thetas_analysis(d: pd.DataFrame) -> dict:
    """Binned medians against ``back`` within each θ_s bin (figure 4).

    For each bin of :data:`THETA_S_BINS` and each :data:`AER_QUANT`:

    * ``bins``: :func:`fig_red_scan.binned_boot` against ``back`` for
      ``all``, ``clean`` (without ABSAER) and each scan zone;
    * ``rho``: Spearman ρ and p against ``back``, for all and clean;
    * ``nf``: median near (< 20°) minus median far (> 50°), with a bootstrap
      16-84 % range drawn independently in each group (NaN if either group
      has fewer than :data:`N_MIN_BIN`);
    * ``n``: matchups in the bin; ``n_near``, ``n_far``; median ``M``.

    The 45-60° bin is reported in ``extra`` for the text.
    """
    rng = np.random.default_rng(SEED)
    out = {}
    bins_all = list(THETA_S_BINS) + [(45.0, 60.0)]
    for lo, hi in bins_all:
        s = d[(d["theta_s"] >= lo) & (d["theta_s"] < hi)]
        subsets = {"all": s, "clean": s[~s["absaer"]]}
        subsets.update({z: s[s["zone"] == z] for z in frs.ZONES})
        res = {"n": len(s), "n_near": int((s["back"] < fo.NEAR_MAX).sum()),
               "n_far": int((s["back"] > FAR_REFS[0]).sum()),
               "M": s["airmass"].median(), "bins": {}, "rho": {}, "nf": {}}
        for v in AER_QUANT:
            res["bins"][v] = {k: frs.binned_boot(t["back"], t[v], AER_BACK_EDGES, rng=rng)
                              for k, t in subsets.items()}
            res["rho"][v] = {k: spearmanr(t["back"], t[v]) for k, t in
                             (("all", s), ("clean", subsets["clean"]))}
            a = s.loc[s["back"] < fo.NEAR_MAX, v].to_numpy(float)
            b = s.loc[s["back"] > FAR_REFS[0], v].to_numpy(float)
            if len(a) >= N_MIN_BIN and len(b) >= N_MIN_BIN:
                boot = fo._boot_median(a, rng) - fo._boot_median(b, rng)
                res["nf"][v] = (np.median(a) - np.median(b), *np.percentile(boot, [16, 84]))
            else:
                res["nf"][v] = (np.nan, np.nan, np.nan)
        out[(lo, hi)] = res
    return out


def thetas_report(ta: dict) -> str:
    """Plain-text tables of :func:`thetas_analysis` for the Q&A."""
    lines = []
    for (lo, hi), r in ta.items():
        lines += ["", f"== {_ts_label(lo, hi)}: {r['n']} matchups, near {r['n_near']}, "
                      f"far(>50) {r['n_far']}, median M {r['M']:.2f}"]
        for v in AER_QUANT:
            nf = r["nf"][v]
            lines.append(f"  {v}: near - far(>50) = {nf[0]:+.4f} [{nf[1]:+.4f}, {nf[2]:+.4f}]")
            for k, (rho, p) in r["rho"][v].items():
                lines.append(f"    Spearman vs back, {k}: rho = {rho:+.3f}, p = {p:.1e}")
            for key in ("all", "clean", *frs.ZONES):
                b = r["bins"][v][key]
                cells = [f"{x.lo:.0f}-{x.hi:.0f}:{x.med:.3f}[{x.b16:.3f},{x.b84:.3f}](n={x.n})"
                         for x in b.itertuples() if np.isfinite(x.med)]
                if cells:
                    lines.append(f"    {key:9s} " + "  ".join(cells))
    return "\n".join(lines)


def fig_atmcorr_aerosol_thetas(d: pd.DataFrame | None = None, out=None):
    """``aot_865`` and ``angstrom`` against ``back`` at fixed θ_s (figure 4).

    One row per product, one column per bin of :data:`THETA_S_BINS`. Each
    panel shows the matchups of that θ_s bin (grey), the binned medians of
    all of them (black), without ABSAER (green, dashed) and per scan zone.

    Args:
        d: The table of :func:`load_aerosol`; read if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, ta)`` with ``ta`` from :func:`thetas_analysis`.
    """
    d = load_aerosol() if d is None else d
    ta = thetas_analysis(d)
    with plt.rc_context(frs.RC):
        fig, axes = plt.subplots(2, len(THETA_S_BINS), figsize=(19, 9),
                                 constrained_layout=True, sharex=True, sharey="row")
        for j, (lo, hi) in enumerate(THETA_S_BINS):
            r = ta[(lo, hi)]
            s = d[(d["theta_s"] >= lo) & (d["theta_s"] < hi)]
            for i, (v, lab) in enumerate(AER_QUANT.items()):
                ax = axes[i, j]
                ax.scatter(s["back"], s[v], s=3, color="0.75", alpha=0.5, rasterized=True)
                b = r["bins"][v]
                _plot_bins(ax, b["all"], "k", "all")
                _plot_bins(ax, b["clean"], "C4", "without ABSAER", ls="--",
                           marker="s", dx=-1.0)
                for k, z in enumerate(frs.ZONES):
                    _plot_bins(ax, b[z], frs.ZONE_COLORS[z], z, ls=":",
                               marker="v", dx=(k - 1) * 1.2 + 1.5)
                rho = r["rho"][v]["all"][0]
                nf = r["nf"][v][0]
                txt = f"ρ = {rho:+.2f}"
                if np.isfinite(nf):
                    txt += f"\nnear − far = {nf:+.3f}" if v == "aot_865" else f"\nnear − far = {nf:+.2f}"
                ax.text(0.97, 0.97, txt, transform=ax.transAxes, ha="right",
                        va="top", fontsize=10)
                if j == 0:
                    ax.set_ylabel(lab)
                if v == "aot_865":
                    ax.set_yscale("log")
                    ax.set_ylim(0.01, 0.4)
                    ax.set_title(f"{_ts_label(lo, hi)}  ({r['n']} matchups, "
                                 f"M = {r['M']:.1f})", fontsize=12)
                else:
                    ax.set_ylim(-0.3, 2.2)
                    ax.set_xlabel("back (deg)")
                ax.set_xlim(0, 90)
        axes[1, 0].legend(loc="lower left", frameon=False, fontsize=9, ncol=2)
        fig.suptitle(f"PAB v{PAB_VERSION}: NASA L2 aerosol products against back "
                     f"at fixed solar zenith; medians with bootstrap 16–84 %, bins "
                     f"with ≥ {N_MIN_BIN}; near < {fo.NEAR_MAX:g}°, far > "
                     f"{FAR_REFS[0]:g}°. θs ≥ 60° is a subset of θs ≥ 45°.",
                     fontsize=12)
        if out is not None:
            fig.savefig(out)
    return fig, ta


# ── Rrs offset against the aerosol products (prompt 5) ────────────────────────

#: Offsets of prompt 5 (sr^-1): Rrs(555), the red continuum, and Rrs(442)
#: for the blue end of the steep spectrum.
OFFSET_COLS = {"rrs555": "Rrs(555)", "rrs_cont": "red continuum", "rrs442": "Rrs(442)"}
#: ``back`` bins (deg) in which the correlations are repeated at fixed back.
OFFSET_BACK_BINS = ((0.0, 20.0), (20.0, 40.0), (40.0, 50.0))
#: Matchups with ``angstrom`` at or below this sit at the floor of the models.
ALPHA_FLOOR = -0.15
#: Minimum matchups for a correlation.
N_MIN_CORR = 20


def offset_table(d: pd.DataFrame, far_min: float = FAR_REFS[0],
                 n_min: int = fo.N_MIN_FLOAT) -> pd.DataFrame:
    """Per-matchup offsets relative to the float's far median.

    Keeps floats with at least ``n_min`` matchups at ``back`` > ``far_min``.
    For each :data:`OFFSET_COLS` column ``c`` adds ``off_<c>`` (the matchup's
    value minus the float's median at ``back`` > ``far_min``), and for each
    aerosol product ``v`` adds ``dv_<v>`` (the same difference, so that the
    aerosol is also compared with the float's own far value). ``ref`` marks
    the reference matchups themselves.
    """
    keep = []
    for _, s in d.groupby("wmo"):
        far = s[s["back"] > far_min]
        if len(far) < n_min:
            continue
        s = s.copy()
        for c in OFFSET_COLS:
            s[f"off_{c}"] = s[c] - far[c].median()
        for v in AER_QUANT:
            s[f"dv_{v}"] = s[v] - far[v].median()
        s["ref"] = s["back"] > far_min
        keep.append(s)
    t = pd.concat(keep, ignore_index=True)
    t["floor"] = t["angstrom"] <= ALPHA_FLOOR
    return t


def partial_spearman(x, y, z) -> tuple[float, float]:
    """Spearman correlation of ``x`` and ``y`` with ``z`` held fixed.

    The ranks of ``x`` and ``y`` are regressed linearly on the rank of ``z``,
    and the residuals are correlated (Pearson). The p-value uses a t test
    with n - 3 degrees of freedom.
    """
    from scipy.stats import rankdata, t as tdist

    rx, ry, rz = (rankdata(np.asarray(a, float)) for a in (x, y, z))
    A = np.column_stack([np.ones_like(rz), rz])
    ex = rx - A @ np.linalg.lstsq(A, rx, rcond=None)[0]
    ey = ry - A @ np.linalg.lstsq(A, ry, rcond=None)[0]
    r = float(np.corrcoef(ex, ey)[0, 1])
    n = len(rx)
    tstat = r * np.sqrt((n - 3) / max(1e-12, 1 - r * r))
    return r, float(2 * tdist.sf(abs(tstat), n - 3))


def _corr_row(s: pd.DataFrame, c: str, x: str) -> dict:
    """Spearman and partial (``back`` fixed) correlation of off_c with x."""
    if len(s) < N_MIN_CORR:
        return {"n": len(s), "rho": np.nan, "p": np.nan, "rho_b": np.nan, "p_b": np.nan}
    r, p = spearmanr(s[x], s[f"off_{c}"])
    rb, pb = partial_spearman(s[x], s[f"off_{c}"], s["back"])
    return {"n": len(s), "rho": r, "p": p, "rho_b": rb, "p_b": pb}


def offset_analysis(d: pd.DataFrame) -> dict:
    """Everything prompt 5 reports.

    Returns a dict with:

    * ``t``: the table of :func:`offset_table`;
    * ``corr``: one row per sample (``all``, ``clean`` = without ABSAER),
      offset, predictor (``aot_865``, ``angstrom``, and the float-relative
      ``dv_*``) and ``back`` range (``< 50`` and each of
      :data:`OFFSET_BACK_BINS`), with Spearman ρ and the partial ρ at fixed
      ``back``. The reference matchups (``back`` > 50°) are left out: their
      offsets are zero by construction;
    * ``near``: median near offset (bootstrap 16-84 %) for all, without
      ABSAER, with ABSAER, at the α floor and above it;
    * ``n_float``, ``n``.
    """
    t = offset_table(d)
    rng = np.random.default_rng(SEED)
    x_cols = ["aot_865", "angstrom", "dv_aot_865", "dv_angstrom"]
    ranges = [("< 50", 0.0, FAR_REFS[0])] + [(f"{lo:g}-{hi:g}", lo, hi)
                                             for lo, hi in OFFSET_BACK_BINS]
    rows = []
    for sample, s0 in (("all", t), ("clean", t[~t["absaer"]])):
        for label, lo, hi in ranges:
            s = s0[(s0["back"] >= lo) & (s0["back"] < hi)]
            for c in OFFSET_COLS:
                for x in x_cols:
                    rows.append({"sample": sample, "back": label, "offset": c,
                                 "x": x, **_corr_row(s, c, x)})
    corr = pd.DataFrame(rows)

    near = t[t["back"] < fo.NEAR_MAX]
    groups = {"all": near, "without ABSAER": near[~near["absaer"]],
              "with ABSAER": near[near["absaer"]],
              "α floor": near[near["floor"]], "above the floor": near[~near["floor"]]}
    nrows = []
    for g, s in groups.items():
        row = {"group": g, "n": len(s), "n_float": s["wmo"].nunique()}
        for c in OFFSET_COLS:
            m, b16, b84 = _boot_median_ci(s[f"off_{c}"], rng)
            row.update({c: m, f"{c}_16": b16, f"{c}_84": b84})
        row["aot_865"] = s["aot_865"].median()
        row["angstrom"] = s["angstrom"].median()
        nrows.append(row)
    return {"t": t, "corr": corr, "near": pd.DataFrame(nrows),
            "n_float": t["wmo"].nunique(), "n": len(t)}


def offset_report(oa: dict) -> str:
    """Plain-text tables of :func:`offset_analysis` for the Q&A."""
    t = oa["t"]
    lines = [f"floats with >= {fo.N_MIN_FLOAT} at back > {FAR_REFS[0]:g}: "
             f"{oa['n_float']}; matchups {oa['n']} "
             f"({int((~t['ref']).sum())} not reference)"]
    c = oa["corr"].copy()
    for col in ("rho", "rho_b"):
        c[col] = c[col].round(3)
    for col in ("p", "p_b"):
        c[col] = c[col].map(lambda v: f"{v:.1e}")
    lines += ["", "correlations (Spearman; _b = partial at fixed back):",
              c.to_string(index=False)]
    nr = oa["near"].copy()
    for k in OFFSET_COLS:
        for suf in ("", "_16", "_84"):
            nr[k + suf] = 1e5 * nr[k + suf]
    lines += ["", "near (< 20°) offsets, 1e-5 sr^-1 (median, bootstrap 16-84 %):",
              nr.round(2).to_string(index=False)]
    return "\n".join(lines)


def fig_atmcorr_aerosol_offset(d: pd.DataFrame | None = None, out=None):
    """Per-matchup Rrs offset against the float-relative aerosol (figure 5).

    Rows: the Rrs(555) and red-continuum offsets (matchup minus the float's
    median at ``back`` > 50°). Columns: ``aot_865`` and ``angstrom`` minus
    the float's median at ``back`` > 50°. Grey: matchups at 20-50°; colour:
    near matchups (< 20°), split by ABSAER; black rings: the α floor. Each
    panel gives the partial Spearman ρ at fixed ``back`` over ``back`` < 50°
    and the Spearman ρ of the near matchups.

    Returns:
        ``(fig, oa)`` with ``oa`` from :func:`offset_analysis`.
    """
    d = load_aerosol() if d is None else d
    oa = offset_analysis(d)
    t = oa["t"]
    mid = t[(t["back"] >= fo.NEAR_MAX) & (t["back"] <= FAR_REFS[0])]
    near = t[t["back"] < fo.NEAR_MAX]
    c = oa["corr"]
    with plt.rc_context(frs.RC):
        fig, axes = plt.subplots(2, 2, figsize=(12, 9.5), constrained_layout=True)
        for i, col in enumerate(("rrs555", "rrs_cont")):
            for j, v in enumerate(AER_QUANT):
                ax = axes[i, j]
                x = f"dv_{v}"
                ax.scatter(mid[x], 1e5 * mid[f"off_{col}"], s=6, color="0.75",
                           label=f"back {fo.NEAR_MAX:g}–{FAR_REFS[0]:g}°")
                for flag, colr, lab in ((False, "C0", "near, no ABSAER"),
                                        (True, "C1", "near, ABSAER")):
                    s = near[near["absaer"] == flag]
                    ax.scatter(s[x], 1e5 * s[f"off_{col}"], s=14, color=colr,
                               alpha=0.8, label=lab)
                fl = near[near["floor"]]
                ax.scatter(fl[x], 1e5 * fl[f"off_{col}"], s=60, facecolor="none",
                           edgecolor="k", lw=1.2, label="α floor")
                ax.axhline(0, color="0.5", lw=0.8)
                ax.axvline(0, color="0.5", lw=0.8)
                r_all = c[(c["sample"] == "all") & (c["back"] == "< 50") &
                          (c["offset"] == col) & (c["x"] == x)].iloc[0]
                r_near = c[(c["sample"] == "all") & (c["back"] == "0-20") &
                           (c["offset"] == col) & (c["x"] == x)].iloc[0]
                ax.text(0.03, 0.97, f"back < {FAR_REFS[0]:g}°, back fixed: "
                        f"ρ = {r_all['rho_b']:+.2f}\nnear: ρ = {r_near['rho']:+.2f}",
                        transform=ax.transAxes, va="top", fontsize=10)
                ax.set_xlabel(f"{AER_QUANT[v]} − float median at back > {FAR_REFS[0]:g}°")
                ax.set_ylabel(f"{OFFSET_COLS[col]} offset (10$^{{-5}}$ sr$^{{-1}}$)")
        lim = np.nanpercentile(1e5 * t.loc[~t["ref"], "off_rrs555"], [1, 99])
        axes[0, 0].set_ylim(lim[0] - 20, lim[1] + 20)
        axes[0, 1].set_ylim(lim[0] - 20, lim[1] + 20)
        lim = np.nanpercentile(1e5 * t.loc[~t["ref"], "off_rrs_cont"], [1, 99])
        axes[1, 0].set_ylim(lim[0] - 5, lim[1] + 5)
        axes[1, 1].set_ylim(lim[0] - 5, lim[1] + 5)
        axes[0, 1].legend(loc="lower right", frameon=False, fontsize=9)
        fig.suptitle(f"PAB v{PAB_VERSION}: Rrs offset against the retrieved aerosol, "
                     f"relative to each float at back > {FAR_REFS[0]:g}° "
                     f"({oa['n_float']} floats)", fontsize=12)
        if out is not None:
            fig.savefig(out)
    return fig, oa


# ── main ──────────────────────────────────────────────────────────────────────

#: The steps :func:`main` knows.
STEPS = (1, 2, 3, 4, 5)


def main(flg: int):
    """Run step ``flg`` (see :data:`STEPS`) with the module defaults.

    1: :func:`select_subset`, :func:`extract_aerosol` into :data:`CACHE_AER`,
       and :func:`extraction_report` (prompt 2).
    2: the same for every matchup of the sample (A6). Matchups already in
       the cache are not read again; ``part`` is ``core``/``draw`` for the
       subset and ``rest`` for the others.
    3: :func:`fig_atmcorr_aerosol` into :data:`DEFAULT_OUT_DIR` and
       :func:`aerosol_report` (prompt 3).
    4: :func:`fig_atmcorr_aerosol_thetas` and :func:`thetas_report` (prompt 4).
    5: :func:`fig_atmcorr_aerosol_offset` and :func:`offset_report` (prompt 5).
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
    elif flg == 3:
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_atmcorr_aerosol.png"
        fig, aa = fig_atmcorr_aerosol(out=out)
        plt.close(fig)
        print(aerosol_report(aa))
        print(f"✓ {out}")
    elif flg == 4:
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_atmcorr_aerosol_thetas.png"
        fig, ta = fig_atmcorr_aerosol_thetas(out=out)
        plt.close(fig)
        print(thetas_report(ta))
        print(f"✓ {out}")
    elif flg == 5:
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_atmcorr_aerosol_offset.png"
        fig, oa = fig_atmcorr_aerosol_offset(out=out)
        plt.close(fig)
        print(offset_report(oa))
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown step {flg}; choose from {STEPS}")


if __name__ == "__main__":
    # python fig_atmcorr.py <n>; no argument means step 1
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
