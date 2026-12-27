"""Correct ``bbp700`` and ``anw700`` of the blue fits in the blue store
(``papers/bbp/prompts/bbp_fits_600nm.md``, question B14).

The fits ran with a PAB that read these two at the nearest *fitted* band, 588 nm
for a blue fit. This recomputes all quantities of each blue fit from its chain
with the corrected ``pab.fit.run.extract_quantities``, checks that the other
quantities repeat the stored ones, and then replaces the values of the two.

The work is done on a copy of ``$PAB_DATA_DIR/scrutinize/blue_fits/pab.db`` that
takes its place only if every check passes. ``SHA256SUMS`` is updated. Nothing
under ``v2/`` is touched. Running it again changes nothing.

Usage: ``python blue_fix700.py``
"""

from __future__ import annotations

import hashlib
import multiprocessing as mp
import os
import shutil
import sqlite3
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import blue_table as bt
from pab.fit import FitConfig, run

DB = bt.STORE / "pab.db"
SUMS = bt.STORE / "SHA256SUMS"
PREFIX = "BING_ExpBPow_"
FIXED = ("bbp700", "anw700")
#: The chains are stored as float32, the database values came from float64.
RTOL = 1e-4
N_WORKERS = 12


def quantities(fit_id: str) -> dict[str, tuple[float, float, float]]:
    """``{name: (value, lo, hi)}`` of one blue fit, from its chain file."""
    ch = bt.load_chain(bt.BLUE_CHAINS / f"{fit_id}.npz")
    models, rt_dict, _ = bt.make_models(ch["wave"], ch["Rrs"], float(ch["Chl"]))
    q = run.extract_quantities(models, np.asarray(ch["chains"], float), rt_dict,
                               config=FitConfig())
    return {d["quantity"]: (d["value"], d["value_lo"], d["value_hi"]) for d in q}


def main() -> None:
    """Recompute, check, and replace the two quantities of every blue fit."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    stored: dict[str, dict] = {}
    for fid, name, *v in con.execute(
            "SELECT fit_id, quantity, value, value_lo, value_hi FROM fit_results "
            "WHERE fit_id LIKE ?", (f"%_v{bt.BLUE_VERSION}",)):
        stored.setdefault(fid, {})[name.removeprefix(PREFIX)] = v
    con.close()
    ids = sorted(stored)
    with ProcessPoolExecutor(N_WORKERS, mp_context=mp.get_context("spawn")) as ex:
        new = dict(zip(ids, ex.map(quantities, ids, chunksize=20)))

    worst = {}
    for fid in ids:
        for name, v in new[fid].items():
            d = np.max(np.abs(np.array(v) / np.array(stored[fid][name]) - 1))
            worst[name] = max(worst.get(name, 0.0), d)
    print(f"{len(ids)} blue fits; largest relative change of each quantity:")
    print("  " + ", ".join(f"{k} {v:.1e}" for k, v in worst.items()))
    if any(v > RTOL for k, v in worst.items() if k not in FIXED):
        raise SystemExit("a quantity that should repeat does not: nothing written")
    if all(worst[k] <= RTOL for k in FIXED):
        print("already corrected: nothing written")
        return

    tmp = DB.with_suffix(".tmp")
    shutil.copy2(DB, tmp)
    con = sqlite3.connect(tmp)
    with con:
        n = con.executemany(
            "UPDATE fit_results SET value=?, value_lo=?, value_hi=? "
            "WHERE fit_id=? AND quantity=?",
            [(*new[f][q], f, PREFIX + q) for f in ids for q in FIXED]).rowcount
    ok = con.execute("PRAGMA integrity_check").fetchone()[0]
    con.close()
    if n != len(FIXED) * len(ids) or ok != "ok":
        raise SystemExit(f"{n} rows updated, integrity {ok}: {tmp} not used")
    sha = hashlib.sha256(tmp.read_bytes()).hexdigest()
    os.replace(tmp, DB)
    lines = [ln for ln in SUMS.read_text().splitlines() if ln.split()[1] != DB.name]
    SUMS.write_text("\n".join(lines + [f"{sha}  {DB.name}"]) + "\n")
    print(f"{n} values replaced; pab.db sha256 {sha}")


if __name__ == "__main__":
    main()
