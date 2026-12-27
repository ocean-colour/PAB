"""
The table of ``f`` from the shortcut, for every real and control pair
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompt 3).

For each pair of ``f_pairs.csv`` (:mod:`f_pairs`):

* the **offset** Rrs(near) − Rrs(far) of the NASA L2 spectra kept in the
  matchup table, with sigma = hypot of the two Rrs uncertainties;
* **f_442** = 100 offset(442) / Lr_Rrs(442) of the near cycle, with Lr_Rrs
  from the shortcut (:mod:`f_shortcut`). For a control pair the earlier cycle
  takes the near cycle's place;
* **f_fit**: the one percentage of Lr_Rrs that best fits the offset over the
  gas-free bands from 413 to 586 nm (weighted least squares), its formal
  1 sigma, the reduced chi², and the largest residual as a fraction of the
  offset at the same band and at 442 nm. ``f_fit_c`` comes from the same fit
  with a free additive constant.
* the **quantities of F8** for both cycles.

**Errors.** The bands of one spectrum are correlated and the L2 files give no
covariance. The formal 1 sigma of ``f_fit`` takes the bands as independent, so
it is a lower limit. ``f_fit_err_corr`` takes them as fully correlated (every
band wrong by its own 1 sigma, all with the same sign), an upper limit.

The slow parts run in the background and can be restarted; what is done is
skipped:

* ``fetch``: the MERRA-2 MET and PROFILE files (:func:`l2gen_humid.fetch`);
* ``clouds``: the fraction of CLDICE pixels in the 101 x 101 box around the
  fitted pixel, by a remote read of the L2 flags, cached one row per matchup.

Usage:
    python papers/bbp/Analysis/py/f_table.py fetch | clouds | status | table
"""

from __future__ import annotations

import csv
import sys
import time

import h5py
import numpy as np
import pandas as pd

import f_pairs as fp
import f_shortcut as fs
import fig_atmcorr as fa
import fig_offset as fo
import fig_red_scan as frs
import l2gen_humid as lh
import l2gen_run as lr
from pab.pace import flags

# ── constants ─────────────────────────────────────────────────────────────────

CSV = fp.OUT_DIR / "f_table.csv"
REPORT = fp.OUT_DIR / "f_table_report.txt"
CLOUDS = fp.OUT_DIR / "f_clouds.csv"
#: The l2gen results of the pairs run (:mod:`f_collect`).
L2GEN_CSV = fp.OUT_DIR / "f_l2gen.csv"
CLOUD_COLS = ("matchup_id", "cloud_frac", "flagged_frac", "n_box", "read_s", "error")
#: Bit masks: cloud or ice, and any flag of the standard ocean mask.
CLDICE = flags.flag_value(["CLDICE"])
FLAGGED = flags.flag_value(flags.STANDARD_OCEAN_MASK)
#: Attempts per granule of the remote read.
N_TRY = 3
#: Bands of the fit (nm), gas-free only, and the band of f_442.
FIT_RANGE = fs.FIT_RANGE
WAVE = fs.WAVE
#: Per-cycle columns of the table (quantities of F8 and the pair list).
SIDE_COLS = ("back", "theta_s", "theta_v", "ix", "iy", "airmass", "lat", "lon", "bbp_argo",
             "chla", "aot_865", "angstrom", "absaer", "rh925", "windspeed", "pressure",
             "ozone", "cloud_frac")


# ── background steps ──────────────────────────────────────────────────────────

def pairs() -> pd.DataFrame:
    """The pair list, and the pairs already run that it does not hold.

    Those three were picked by hand and miss a limit, so their ``kind`` is
    ``earlier``: they belong to neither the real nor the control pairs.
    """
    p = pd.read_csv(fp.CSV)
    for c in ("t_near", "t_far"):
        p[c] = pd.to_datetime(p[c], format="ISO8601", utc=True)
    df = fs.tables()[0]
    c = fp.combine(df, df)
    key = list(zip(c["wmo"], c["cycle_near"], c["cycle_far"]))
    held = set(zip(p["wmo"], p["cycle_near"], p["cycle_far"]))
    x = c[[k in fp.DONE and k not in held for k in key]].copy()
    x["kind"], x["already_run"], x["far_reused"] = "earlier", True, False
    x["bbp10"] = x["dbb"].abs() <= fp.BBP_TIGHT
    x["chl_neg"] = x["chla_far"] < 0
    return pd.concat([p, x[[k for k in p if k in x]]], ignore_index=True)


def missing_files(p: pd.DataFrame) -> tuple[list[str], int]:
    """MERRA-2 files still to fetch, and the number needed."""
    names = lh.needed_files(p)
    return [f for f in names if not (lr.ANC_DIR / f).exists()], len(names)


def fetch():
    """Fetch the missing MET and PROFILE files, the small MET files first."""
    todo, n = missing_files(pairs())
    print(f"{len(todo)} of {n} files to fetch", flush=True)
    for kind in ("MET", "PROFILE"):
        bad = lh.fetch([f for f in todo if f".{kind}." in f])
        print(f"{kind} done; failed: {bad or 'none'}", flush=True)


def matchups(p: pd.DataFrame) -> pd.DataFrame:
    """The distinct matchups of the pairs, as rows of the matchup table."""
    ids = set(p["matchup_id_near"]) | set(p["matchup_id_far"])
    df, _, _ = fs.tables()
    out = df[df["matchup_id"].isin(ids)]
    if len(out) != len(ids):
        raise RuntimeError(f"{len(ids) - len(out)} matchups are not in the table")
    return out


def read_box(sess, r) -> dict:
    """Fractions of CLDICE and of any standard-mask pixel in the box of ``r``."""
    b = lr.box(pd.Series({"ix": r.ix, "iy": r.iy}))
    with sess.open(r.url, block_size=fa.BLOCK_SIZE, cache_type=fa.CACHE_TYPE) as f, \
            h5py.File(f, "r") as h:
        v = h["geophysical_data/l2_flags"][b["sline"] - 1:b["eline"],
                                           b["spixl"] - 1:b["epixl"]]
    v = v.astype(np.int64) & 0xFFFFFFFF
    return {"cloud_frac": float(np.mean((v & CLDICE) != 0)),
            "flagged_frac": float(np.mean((v & FLAGGED) != 0)),
            "n_box": int(v.size)}


def clouds(limit: int | None = None):
    """Read the flag box of every matchup not yet cached (failed ones again)."""
    done = pd.read_csv(CLOUDS) if CLOUDS.exists() else pd.DataFrame(columns=CLOUD_COLS)
    ok = done[done["cloud_frac"].notna()]
    todo = matchups(pairs())
    todo = todo[~todo["matchup_id"].isin(ok["matchup_id"])]
    todo = todo.iloc[:limit] if limit else todo
    print(f"{len(ok)} cached, {len(todo)} to read", flush=True)
    ok.to_csv(CLOUDS, index=False)                 # drops the failed rows
    sess = fa._session()                           # pylint: disable=protected-access
    with open(CLOUDS, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CLOUD_COLS)
        for k, r in enumerate(todo.itertuples(index=False), 1):
            row = {"matchup_id": r.matchup_id, "error": ""}
            for attempt in range(N_TRY):
                t0 = time.time()
                try:
                    row.update(read_box(sess, r), error="")
                    break
                except Exception as e:  # pylint: disable=broad-except
                    row["error"] = f"{type(e).__name__}: {e}"[:200]
                    time.sleep(5 * (attempt + 1))
                    sess = fa._session()           # pylint: disable=protected-access
            row["read_s"] = round(time.time() - t0, 1)
            w.writerow(row)
            fh.flush()
            print(f"  {k}/{len(todo)} {r.matchup_id} {row['read_s']} s {row['error']}",
                  flush=True)


def status():
    """How much of the background work is done."""
    p = pairs()
    todo, n = missing_files(p)
    print(f"MERRA-2: {n - len(todo)} of {n} files here "
          f"({sum('.MET.' in f for f in todo)} MET, "
          f"{sum('.PROFILE.' in f for f in todo)} PROFILE to go)")
    c = pd.read_csv(CLOUDS) if CLOUDS.exists() else pd.DataFrame(columns=CLOUD_COLS)
    print(f"cloud boxes: {c['cloud_frac'].notna().sum()} of {len(matchups(p))} read, "
          f"{c['cloud_frac'].isna().sum()} failed")


# ── f ─────────────────────────────────────────────────────────────────────────

def fit_f(x: np.ndarray, y: np.ndarray, sig: np.ndarray) -> dict:
    """``f_fit`` and friends (%): y = f x, and y = f x + c, over given bands.

    Args:
        x: Lr_Rrs of the near cycle. y: The offset. sig: Its 1 sigma per band.
    """
    w = 1 / sig**2
    sxx = np.sum(w * x * x)
    f = np.sum(w * x * y) / sxx
    res = y - f * x
    # two parameters: percentage and constant
    a = np.column_stack([x, np.ones_like(x)])
    cov = np.linalg.inv(a.T @ (w[:, None] * a))
    f2, c = cov @ (a.T @ (w * y))
    k = int(np.argmax(np.abs(res)))
    return {"f_fit": 100 * f, "f_fit_err": 100 / np.sqrt(sxx),
            # every band wrong by +1 sigma together
            "f_fit_err_corr": 100 * np.sum(w * np.abs(x) * sig) / sxx,
            "chi2_red": np.sum(w * res**2) / (len(x) - 1), "n_band": len(x),
            "max_res_1e5": 1e5 * res[k],
            "max_res_frac": np.max(np.abs(res / np.where(y == 0, np.nan, y))),
            "f_fit_c": 100 * f2, "f_fit_c_err": 100 * np.sqrt(cov[0, 0]),
            "const_1e5": 1e5 * c, "const_err_1e5": 1e5 * np.sqrt(cov[1, 1])}


def cycle_inputs(m: pd.DataFrame) -> dict:
    """Per matchup id: the shortcut's inputs, Lr_Rrs, Rrs, sigma, and F8 columns."""
    _, spec = fo.load_table()
    pos = {i: k for k, i in enumerate(spec["matchup_id"])}
    aer = pd.read_csv(fa.CACHE_AER).set_index("matchup_id")
    cl = (pd.read_csv(CLOUDS).set_index("matchup_id")["cloud_frac"] if CLOUDS.exists()
          else pd.Series(dtype=float))
    out = {}
    for r in m.itertuples(index=False):
        x = fs.shortcut_inputs(r.wmo, r.cycle)
        k = pos[r.matchup_id]
        out[r.matchup_id] = {
            "Lr": fs.shortcut(spec["wave"], x)["Lr_Rrs"], "Rrs": spec["rrs"][k],
            "sig": spec["sigma"][k],
            "cols": {"airmass": r.airmass, "aot_865": x["aot_865"], "angstrom": x["angstrom"],
                     "absaer": bool(int(aer.at[r.matchup_id, "l2_flags"])
                                    & flags.flag_value(["ABSAER"])),
                     "rh925": x["rh"], "windspeed": x["windspeed"], "pressure": x["pressure"],
                     "ozone": x["ozone"], "cloud_frac": cl.get(r.matchup_id, np.nan)}}
    return out


def build() -> pd.DataFrame:
    """The table: one row per pair."""
    p = pairs()
    todo, _ = missing_files(p)
    if todo:
        raise FileNotFoundError(f"{len(todo)} MERRA-2 files missing: run the fetch step")
    cyc = cycle_inputs(matchups(p))
    wave = fo.load_table()[1]["wave"]
    k = int(np.argmin(np.abs(wave - WAVE)))
    rows = []
    for r in p.to_dict("records"):
        a, b = cyc[r["matchup_id_near"]], cyc[r["matchup_id_far"]]
        off, sig = a["Rrs"] - b["Rrs"], np.hypot(a["sig"], b["sig"])
        am = [a["cols"]["airmass"], b["cols"]["airmass"]]
        fit = (fo.gas_free(pd.DataFrame({"airmass": am}), wave)
               & (wave >= FIT_RANGE[0]) & (wave <= FIT_RANGE[1]))
        if not (np.isfinite(off[fit]).all() and (sig[fit] > 0).all()):
            raise RuntimeError(f"{r['wmo']}/{r['cycle_near']}: bad Rrs or sigma")
        row = {**r, "off442_1e5": 1e5 * off[k], "off442_err_1e5": 1e5 * sig[k],
               "Lr442_1e5": 1e5 * a["Lr"][k], "f_442": 100 * off[k] / a["Lr"][k],
               "f_442_err": 100 * sig[k] / a["Lr"][k],
               **fit_f(a["Lr"][fit], off[fit], sig[fit]), "f_source": "shortcut"}
        row["max_res_frac442"] = abs(row["max_res_1e5"] / row["off442_1e5"])
        for side, c in (("near", a), ("far", b)):
            row.update({f"{n}_{side}": v for n, v in c["cols"].items()})
        rows.append(row)
    t = pd.DataFrame(rows)
    first = [c for c in t if not c.endswith(("_near", "_far"))] + ["cycle_near", "cycle_far"]
    return t[first + [c for c in t if c not in first]]


# ── report ────────────────────────────────────────────────────────────────────

def _dist(x: pd.Series, rng) -> str:
    """Median with a bootstrap 1 sigma range, and the 16th and 84th percentiles."""
    x = x.to_numpy(float)
    med = np.median(x[rng.integers(0, len(x), (frs.N_BOOT, len(x)))], axis=1)
    lo, hi = np.percentile(med, [16, 84])
    q = np.percentile(x, [16, 84])
    return f"{np.median(x):+6.2f} ({lo:+.2f} to {hi:+.2f})   {q[0]:+6.2f}  {q[1]:+6.2f}"


def report_text(t: pd.DataFrame) -> str:
    """The numbers asked for in prompt 3."""
    rng = np.random.default_rng(frs.SEED)
    real, ctl = t[t["kind"] == "real"], t[t["kind"] == "control"]
    # the eight pairs already run were picked for a large R: any pair with their near cycle
    picked = {(w, n) for w, n, _ in fp.DONE}
    new = real[[(w, n) not in picked for w, n in zip(real["wmo"], real["cycle_near"])]]
    L = ["f (%): median (its bootstrap 16-84 % range), 16th and 84th percentile of the pairs"]
    for name, d in (("real", real), ("  without the picked near cycles", new),
                    ("  without chl < 0", real[~real["chl_neg"]]),
                    ("  one pair per far cycle",
                     real.sort_values("days").drop_duplicates(["wmo", "cycle_far"])),
                    ("control", ctl), ("  days-matched", ctl[ctl["days_matched"] == True])):  # noqa: E712
        for c in ("f_442", "f_fit"):
            L.append(f"  {name:34s} n={len(d):3d} {c}: {_dist(d[c], rng)}")
    L += ["", "Per-pair medians:"]
    for name, d in (("real", real), ("control", ctl)):
        L.append(f"  {name:8s} f_442_err {d['f_442_err'].median():.2f}; f_fit_err "
                 f"{d['f_fit_err'].median():.3f} (independent bands), "
                 f"{d['f_fit_err_corr'].median():.2f} (fully correlated); reduced chi2 "
                 f"{d['chi2_red'].median():.2f} (16-84 %: "
                 f"{d['chi2_red'].quantile(.16):.2f}-{d['chi2_red'].quantile(.84):.2f}); "
                 f"bands {d['n_band'].min()}-{d['n_band'].max()}")
        L.append(f"           largest residual / offset at the same band: "
                 f"{d['max_res_frac'].median():.2f}; / offset at 442 nm: "
                 f"{d['max_res_frac442'].median():.2f}; |offset| > 2 sigma at 442 nm: "
                 f"{int((d['off442_1e5'].abs() > 2 * d['off442_err_1e5']).sum())} of {len(d)}; "
                 f"f_442 > 0: {int((d['f_442'] > 0).sum())}")
        m = d["f_fit_c"] - d["f_fit"]
        L.append(f"           free constant: f_fit moves by {m.median():+.2f} (16-84 %: "
                 f"{m.quantile(.16):+.2f} to {m.quantile(.84):+.2f}), median |move| "
                 f"{m.abs().median():.2f}; f_fit_c_err {d['f_fit_c_err'].median():.2f}; "
                 f"constant {d['const_1e5'].median():+.1f}e-5; "
                 f"f_fit_c: {_dist(d['f_fit_c'], rng)}")
        g = d["f_fit"] - d["f_442"]
        L.append(f"           f_fit - f_442: median {g.median():+.2f}, 16-84 % "
                 f"{g.quantile(.16):+.2f} to {g.quantile(.84):+.2f}, largest "
                 f"{g.loc[g.abs().idxmax()]:+.2f}; Pearson r {d['f_442'].corr(d['f_fit']):.3f}")
    L += ["", "The pairs already run (l2gen f_442 of the doc: 3.37, 4.16, 0.38, 2.50, 0.87):",
          t.loc[t["already_run"], ["wmo", "cycle_near", "cycle_far", "f_442", "f_442_err",
                                   "f_fit", "chi2_red", "f_fit_c"]].round(2).to_string(index=False)]
    miss = t[[f"{c}_{s}" for c in SIDE_COLS for s in ("near", "far")]].isna().sum()
    L += ["", f"Missing values in the F8 columns: {miss[miss > 0].to_dict() or 'none'}"]
    ext = t.reindex(t["f_442"].abs().sort_values(ascending=False).index).head(8)
    L += ["", "Largest |f_442|:", ext[["kind", "wmo", "cycle_near", "cycle_far", "days", "f_442",
                                       "f_442_err", "f_fit", "Lr442_1e5", "bbp_argo_near",
                                       "bbp_argo_far", "chla_near"]].round(5).to_string(index=False)]
    return "\n".join(L)


def add_l2gen(t: pd.DataFrame) -> pd.DataFrame:
    """Add the ``*_l2gen`` and ``lr_*`` columns of :mod:`f_collect`, if collected.

    ``f_442`` and ``f_fit`` stay those of the shortcut for every pair, so the
    column has one definition; ``f_source`` says which pairs also have l2gen.
    """
    if not L2GEN_CSV.exists():
        return t
    g = pd.read_csv(L2GEN_CSV)
    key = ["wmo", "cycle_near", "cycle_far"]
    out = t.merge(g.drop(columns="kind"), on=key, how="left", validate="1:1")
    has = out["f_442_l2gen"].notna()
    if has.sum() != len(g):
        raise RuntimeError(f"{len(g) - has.sum()} l2gen pairs are not in the table")
    out.loc[has, "f_source"] = "shortcut+l2gen"
    return out


def table():
    """Build the table; write the CSV and the report."""
    t = add_l2gen(build())
    t.to_csv(CSV, index=False)
    txt = report_text(t)
    REPORT.write_text(txt + "\n")
    print(txt)
    print(f"✓ {CSV} ({len(t)} pairs, {t.shape[1]} columns)\n✓ {REPORT}")


# ── main ──────────────────────────────────────────────────────────────────────

def main(step: str = "table"):
    """Run ``step`` (see the module doc)."""
    steps = {"fetch": fetch, "clouds": clouds, "status": status, "table": table}
    if step not in steps:
        raise ValueError(f"Unknown step {step!r}")
    steps[step]()


if __name__ == "__main__":
    main(*sys.argv[1:2])
