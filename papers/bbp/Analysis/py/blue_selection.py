"""The matchups of the blue fits on Nautilus, as selection files for ``pab``
(``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits prompt 3).

Writes two CSV files in the format of the v2.1 run's
``versions/v2.1/refit_all.csv`` (columns ``matchup_id, fit_id_v2_0, ix, iy``,
ordered by ``matchup_id``):

* ``blue_selection.csv``: the Matchup Sample of ``fig_offset.load_table()``
  (2,730 matchups);
* ``blue_slice_50.csv``: the 16 cycles of the ``l2gen`` pairs, and 34 more
  matchups drawn at random (fixed seed) from the rest of the selection.

``fit_id_v2_0`` and the pixel come from the v2 database, not from the cached
table: the 2.0 fit is the one whose chain file is replayed. The script checks
that this pixel is the one of the table's v2.1 fit, that the 2.0 chain file
exists, and that the 16 pilot cycles are in both files. The database is only
read.

``ocean14`` environment; needs ``$PAB_DATA_DIR``.

Usage:
    python blue_selection.py    # writes both files to the blue store, with sha256
"""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pandas as pd

import blue_table as bt
import fig_offset as fo

# ── constants ─────────────────────────────────────────────────────────────────

V2_DB = bt.DATA / "v2" / "pab.db"
#: Columns of ``refit_all.csv``.
COLUMNS = ["matchup_id", "fit_id_v2_0", "ix", "iy"]
SELECTION = bt.STORE / "blue_selection.csv"
SLICE = bt.STORE / "blue_slice_50.csv"
#: Size of the Matchup Sample, of the slice, and the seed of the 34 extra rows.
N_SAMPLE = 2730
N_SLICE = 50
SEED = 20261225


# ── selection ─────────────────────────────────────────────────────────────────

def load_v20_fits(db: Path = V2_DB) -> pd.DataFrame:
    """Every BING 2.0 fit with its pixel (read-only), as in ``make_refit_all.py``."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return pd.read_sql(
            "SELECT f.matchup_id, f.fit_id AS fit_id_v2_0, p.ix, p.iy FROM fits f "
            "JOIN matchup_pixels p ON p.pixel_id = f.pixel_id "
            "WHERE f.algorithm = 'BING' AND f.pab_version = '2.0'", con)
    finally:
        con.close()


def build_selection(df: pd.DataFrame) -> pd.DataFrame:
    """The rows of ``df`` in the format of ``refit_all.csv``, checked."""
    sel = df[["matchup_id", "ix", "iy"]].merge(
        load_v20_fits(), on="matchup_id", how="left", validate="one_to_one",
        suffixes=("_table", ""))
    if len(sel) != N_SAMPLE or sel["fit_id_v2_0"].isna().any():
        raise RuntimeError(f"{len(sel)} matchups, {sel['fit_id_v2_0'].isna().sum()} "
                           f"without a 2.0 fit; expected {N_SAMPLE} and 0")
    moved = (sel["ix"] != sel["ix_table"]) | (sel["iy"] != sel["iy_table"])
    if moved.any():
        raise RuntimeError(f"{moved.sum()} matchups whose 2.0 pixel is not the 2.1 pixel")
    missing = [f for f in sel["fit_id_v2_0"]
               if not (bt.STD_CHAINS / f"{f}.npz").is_file()]
    if missing:
        raise RuntimeError(f"{len(missing)} 2.0 chain files missing, e.g. {missing[0]}")
    return sel.astype({"ix": int, "iy": int})[COLUMNS].sort_values(
        "matchup_id", ignore_index=True)


def build_slice(sel: pd.DataFrame, pilot_ids: list[str]) -> pd.DataFrame:
    """The pilot cycles plus a random draw from the rest of the selection."""
    is_pilot = sel["matchup_id"].isin(pilot_ids)
    if is_pilot.sum() != len(pilot_ids):
        raise RuntimeError(f"only {is_pilot.sum()} of {len(pilot_ids)} pilot cycles found")
    extra = sel[~is_pilot].sample(N_SLICE - len(pilot_ids), random_state=SEED)
    return pd.concat([sel[is_pilot], extra]).sort_values("matchup_id", ignore_index=True)


def write_csv(d: pd.DataFrame, path: Path) -> str:
    """Write ``d`` to ``path`` and return its sha256."""
    path.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(path, index=False, lineterminator="\n")   # as in refit_all.csv
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    """Write the selection and the slice, and print their sha256."""
    df, _ = fo.load_table()
    sel = build_selection(df)
    slc = build_slice(sel, list(bt.pilot_rows(df)["matchup_id"]))
    for d, path in ((sel, SELECTION), (slc, SLICE)):
        print(f"{len(d)} matchups -> {path}\n  sha256 {write_csv(d, path)}")


if __name__ == "__main__":
    main()
