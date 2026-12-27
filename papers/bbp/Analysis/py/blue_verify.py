"""Check the blue fits brought back from Nautilus
(``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits prompt 5).

* **Old rows:** every table of the copied database, without the ``2.1-blue``
  fits, equals the same table of ``$PAB_DATA_DIR/v2/pab.db``, row by row.
* **Blue rows:** one fit per matchup of ``blue_selection.csv``, each with 12
  finite results, the 400–600 nm window and a replayed 2.0 spectrum.
* **Chain files:** one per fit, readable, 76 bands at 400–588 nm, finite, with
  the same Rrs as the v2.1 fit; bbp(700) from the chain equals the database.
* **Repeats:** R and β of the 16 pilot cycles against the laptop's table in the
  prompt doc, and bbp(700) of the 50 matchups of the slice of prompt 3.

Reads only. Usage: ``python blue_verify.py``
"""

from __future__ import annotations

import re
import sqlite3
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import blue_table as bt
import fig_offset as fo

V2_DB = bt.DATA / "v2" / "pab.db"
NEW_DB = bt.STORE / "pab.db"
SLICE = bt.STORE / "slice"
DOC = Path(__file__).resolve().parents[2] / "prompts" / "bbp_fits_600nm.md"
#: Tables that hold rows of fits, and so have blue rows to leave out.
FIT_TABLES = ("fits", "fit_results")
N_RESULTS = 12
N_BANDS = 76
N_WORKERS = 12


def check_old_rows() -> bool:
    """Compare every table with the v2 database, in both directions."""
    con = sqlite3.connect(f"file:{NEW_DB}?mode=ro", uri=True)
    con.execute("ATTACH DATABASE ? AS v2", (f"file:{V2_DB}?mode=ro",))
    print("integrity:", con.execute("PRAGMA main.integrity_check").fetchone()[0])
    schema = "SELECT name, sql FROM {}.sqlite_master ORDER BY name"
    ok = con.execute(schema.format("main")).fetchall() == con.execute(schema.format("v2")).fetchall()
    print("same schema:", ok)
    for (t,) in con.execute("SELECT name FROM v2.sqlite_master WHERE type='table' "
                            "AND name NOT LIKE 'sqlite_%'").fetchall():
        old = (f"SELECT * FROM main.{t}" + (f" WHERE fit_id NOT LIKE '%_v{bt.BLUE_VERSION}'"
                                            if t in FIT_TABLES else ""))
        n_new = con.execute(f"SELECT COUNT(*) FROM ({old})").fetchone()[0]
        n_v2 = con.execute(f"SELECT COUNT(*) FROM v2.{t}").fetchone()[0]
        diff = sum(con.execute(f"SELECT COUNT(*) FROM ({a} EXCEPT {b})").fetchone()[0]
                   for a, b in ((old, f"SELECT * FROM v2.{t}"), (f"SELECT * FROM v2.{t}", old)))
        ok &= n_new == n_v2 and diff == 0
        print(f"  {t:16s} {n_v2:8d} rows in v2, {n_new:8d} here, {diff} differ")
    con.close()
    return ok


def blue_rows(db: Path) -> pd.DataFrame:
    """The blue fits of ``db`` with bbp(700), β and the number of results."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return pd.read_sql(
            "SELECT f.fit_id, f.matchup_id, f.wave_min, f.wave_max, f.rrs_source, f.success, "
            "COUNT(r.value) AS n, MAX(CASE WHEN r.quantity LIKE '%\\_bbp700' ESCAPE '\\' "
            "THEN r.value END) AS bbp700 FROM fits f LEFT JOIN fit_results r USING (fit_id) "
            "WHERE f.pab_version = ? GROUP BY f.fit_id", con, params=(bt.BLUE_VERSION,))
    finally:
        con.close()


def chain_check(fit_id: str) -> tuple:
    """(problem or '', median bbp(700), median β) of one blue chain file."""
    ch = bt.load_chain(bt.BLUE_CHAINS / f"{fit_id}.npz")
    std = fit_id.rsplit("_v", 1)[0] + f"_v{bt.STD_VERSION}.npz"
    with np.load(bt.STD_CHAINS / std) as z:
        cut = z["wave"] <= bt.CUT
        same = np.array_equal(z["wave"][cut], ch["wave"]) and np.allclose(
            z["Rrs"][cut], ch["Rrs"], rtol=1e-12, atol=0) and np.allclose(
            z["varRrs"][cut], ch["varRrs"], rtol=1e-9, atol=0)
    bad = []
    if len(ch["wave"]) != N_BANDS or ch["wave"][-1] > bt.CUT:
        bad.append("bands")
    if not np.isfinite(ch["chains"]).all():
        bad.append("not finite")
    if not same:
        bad.append("another spectrum")
    s = bt.iop_samples(ch)
    return ",".join(bad), float(np.median(s["bbp700"])), float(np.median(s["beta"]))


def laptop_table() -> dict:
    """(wmo, cycle) → R, its interval and β of the laptop's blue fits, from entry 2."""
    out = {}
    for line in DOC.read_text().splitlines():
        m = re.match(r"\| (\d+)/(\d+) \| (near|far) \|", line)
        if m:
            c = [x.strip() for x in line.strip("|").split("|")]
            out[int(m[1]), int(m[2])] = (*map(float, re.findall(r"[\d.]+", c[5])), float(c[7]))
    return out


def main() -> None:
    """Run the checks and print one line for each."""
    print("old rows unchanged:", check_old_rows())
    b = blue_rows(NEW_DB)
    want = set(pd.read_csv(bt.STORE / "blue_selection.csv")["matchup_id"])
    good = (b.n == N_RESULTS) & (b.wave_min == 400) & (b.wave_max == 600) & b.rrs_source.str.contains(":replay:")
    files = {p.stem for p in bt.BLUE_CHAINS.glob("*.npz")}
    print(f"blue fits {len(b)}, selection {len(want)}, same matchups: {set(b.matchup_id) == want}, "
          f"complete: {good.sum()}, LM converged: {int(b.success.sum())}, "
          f"chain files match the fits: {files == set(b.fit_id)}")

    with ProcessPoolExecutor(N_WORKERS) as ex:
        res = list(ex.map(chain_check, b.fit_id, chunksize=20))
    b["problem"], b["bbp_chain"], b["beta"] = zip(*res)
    print(f"chain files with a problem: {(b.problem != '').sum()} {b.problem[b.problem != ''].unique()}")
    print(f"bbp700, chain against database: largest relative difference "
          f"{(b.bbp_chain / b.bbp700 - 1).abs().max():.1e}")

    df, _ = fo.load_table()
    p = bt.pilot_rows(df).merge(b[["matchup_id", "bbp_chain", "beta"]], on="matchup_id",
                                suffixes=("_std", ""))
    lap, z = laptop_table(), []
    print("pilot cycles: R (laptop -> Nautilus), beta")
    for r in p.itertuples():
        R0, lo, hi, b0 = lap[r.wmo, r.cycle]
        R1 = r.bbp_chain / r.bbp_argo
        z.append((R1 - R0) / ((hi - lo) / 2))
        print(f"  {r.wmo}/{r.cycle:<4d} {R0:.2f} -> {R1:.3f} ({z[-1]:+.2f} half-widths)   "
              f"{b0:.2f} -> {r.beta:.2f}")
    print(f"  mean {np.mean(z):+.3f}, rms {np.std(z):.3f}, largest {np.abs(z).max():.2f} half-widths")

    s = blue_rows(SLICE / "pab.db").merge(b, on="fit_id", suffixes=("_slice", ""))
    d = s.bbp700 / s.bbp700_slice - 1
    print(f"slice of prompt 3, bbp700: n={len(s)}, mean {100 * d.mean():+.2f} %, "
          f"rms {100 * np.sqrt((d ** 2).mean()):.2f} %, largest {100 * d.abs().max():.1f} %")


if __name__ == "__main__":
    main()
