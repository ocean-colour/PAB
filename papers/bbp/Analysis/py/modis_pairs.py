"""
The count of MODIS near/far pairs for the secondary part
(``papers/bbp/prompts/modis_compare.md``, Execution prompt 10).

A pair is two matchups of one float, one near and one far in MODIS's own
``back``, within the limits of Decisions F11 of ``f_estimates.md``
(:mod:`f_pairs`): near < 20°, far > 50°, Argo bbp(700) within 20 %, Argo
chlorophyll within 25 %, at most 30 days apart. Each near cycle keeps its far
cycle closest in time. No Rrs is used.

The time of a cycle is that of the MODIS scan line. The list is written to
``modis_pairs.csv`` beside the table.

Usage:
    python modis_pairs.py
"""

from __future__ import annotations

import pandas as pd

import f_pairs as fp              # sibling module: the limits
import modis_depend as md         # sibling module: the table
from modis_match import OUT_DIR, PIXELS_CSV

CSV = OUT_DIR / "modis_pairs.csv"


def cycles(own: str) -> pd.DataFrame:
    """The matchups in the columns of :mod:`f_pairs`, ``back`` taken from ``own``."""
    t = md.load()
    px = pd.read_csv(PIXELS_CSV).set_index("matchup_id").loc[t["matchup_id"]]
    t["t"] = pd.to_datetime(px["scan_time"].to_numpy(), utc=True, format="mixed")
    t["back"] = t[own]
    for k in fp.CYCLE_COLS:                 # columns the pair count does not use
        if k not in t:
            t[k] = None
    return t


def count(own: str) -> tuple[pd.DataFrame, str]:
    """The pairs in the angle ``own``, and the text of the count."""
    t = cycles(own)
    c = fp.combine(t[t["back"] < fp.NEAR_MAX], t[t["back"] > fp.FAR_START])
    pairs = fp.closest(c[fp.passes(c)])
    g = t.groupby("wmo")["back"]
    n, f = g.apply(lambda x: (x < fp.NEAR_MAX).sum()), g.apply(lambda x: (x > fp.FAR_MIN).sum())
    far = t[t["back"] > fp.FAR_MIN]
    k = fp.combine(far, far)
    ctl = fp.closest(k[(k["t_near"] < k["t_far"]) & fp.passes(k)])
    L = [f"== {own}", fp.limit_counts(c).to_string(index=False, na_rep="-"),
         f"pairs, one per near cycle: {len(pairs)}, from {pairs['wmo'].nunique()} floats; "
         f"distinct far cycles {len(pairs.drop_duplicates(['wmo', 'cycle_far']))}; "
         f"median days apart {pairs['days'].median():.1f}",
         f"control pairs available (two far cycles): {len(ctl)}",
         f"floats with >= 3 near and >= 3 far: {int(((n >= 3) & (f >= 3)).sum())}; "
         f">= 1 and >= 1: {int(((n >= 1) & (f >= 1)).sum())}"]
    return pairs, "\n".join(L)


def main():
    """Count the pairs in MODIS's own ``back``, and in PACE's for comparison."""
    pairs, txt = count("m_back")
    pairs.dropna(axis=1, how="all").to_csv(CSV, index=False)
    txt += "\n\n" + count("back")[1]
    (OUT_DIR / "modis_pairs_report.txt").write_text(txt + "\n")
    print(txt)
    print(pairs[["wmo", "cycle_near", "cycle_far", "days", "dbb", "dchl", "back_near",
                 "back_far", "chla_near"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
