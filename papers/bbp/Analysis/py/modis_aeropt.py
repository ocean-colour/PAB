"""
PACE with MODIS's way of choosing the aerosol model
(``papers/bbp/prompts/modis_compare.md``, Q&A/Execution E6).

NASA's ``l2gen`` picks the aerosol models of PACE by spectral matching
(``aer_opt`` = −18) and those of MODIS from the multi-scattering epsilon of two
near-infrared bands with the humidity (−17). Here ``l2gen`` runs both cycles of
the six pairs of :data:`l2gen_switches.PAIRS` on PACE with −17, all else as
NASA has it. If the near − far offset comes from the spectral matching, it
should go away.

Two cycles are also run again with −18 given explicitly (:data:`REPEAT`). They
must equal the stored baseline, which shows that machine and set-up are the same.

Outputs: ``$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/runs/sw_aer17/`` (and
``sw_aer18``), and ``scrutinize/modis_compare/aeropt_report.txt``.

Usage:
    python modis_aeropt.py run       # the runs (kept if on disk)
    python modis_aeropt.py report    # the table
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import l2gen_budget as lb         # sibling module: model names, bands
import l2gen_run as lr            # sibling module: the l2gen driver
import l2gen_switches as lsw      # sibling module: the pairs and the reader
from modis_match import OUT_DIR   # sibling module: the cache folder

# ── constants ─────────────────────────────────────────────────────────────────

#: Cycles run again with −18.
REPEAT = ((3902641, 33), (2902882, 96))
#: l2gen processes at once.
N_PARALLEL = 5
#: Report bands (nm): the MODIS bands on the OCI grid, and those of the switches.
WAVES = (412, 442, 488, 532, 547, 555, 620, 667, 672, 678)
REPORT = OUT_DIR / "aeropt_report.txt"


# ── runs ──────────────────────────────────────────────────────────────────────

def one(job: tuple) -> str:
    """Run one ``(wmo, cycle, aer_opt)``; an output on disk is kept."""
    wmo, cycle, opt = job
    run = f"sw_aer{-opt}"
    if lsw.run_path(wmo, cycle, run).exists():
        return f"have {wmo}/{cycle} {run}"
    lr.run_l2gen(wmo, cycle, run, extra={"aer_opt": opt}, products=lsw.PRODUCTS)
    return f"done {wmo}/{cycle} {run}"


def run_all() -> None:
    """All runs, :data:`N_PARALLEL` at a time."""
    jobs = [(w, c, -18) for w, c in REPEAT]
    jobs += [(w, c, -17) for w, n, f in lsw.PAIRS for c in (n, f)]
    with ThreadPoolExecutor(N_PARALLEL) as ex:
        for msg in ex.map(one, jobs):
            print(msg, flush=True)


# ── report ────────────────────────────────────────────────────────────────────

def report() -> str:
    """Offsets of every pair with −18 and −17, and the aerosol retrieved."""
    L = []
    for w, c in REPEAT:
        a, b = (lsw.read_pixel(w, c, r) for r in ("sw_aer18", "baseline"))
        L.append(f"{w}/{c}: -18 run here minus the stored baseline, largest |dRrs| "
                 f"{np.nanmax(np.abs(a['Rrs'] - b['Rrs'])):.1e}")
    rows, aer = [], []
    for w, n, f in lsw.PAIRS:
        off = {}
        for opt, run in ((-18, "sw_probe"), (-17, "sw_aer17")):
            p = {c: lsw.read_pixel(w, c, run) for c in (n, f)}
            k = [lb._band(p[n]["wave"], x) for x in WAVES]    # pylint: disable=protected-access
            off[opt] = (p[n]["Rrs"] - p[f]["Rrs"])[k] * 1e5
            rows.append({"pair": f"{w}/{n}-{f}", "aer_opt": opt, **dict(zip(WAVES, off[opt]))})
            for side, c in (("near", n), ("far", f)):
                q = p[c]
                aer.append({"cycle": f"{w}/{c}", "side": side, "aer_opt": opt,
                            "models": "/".join(lb.model_name(int(q[m])) for m in
                                               ("aer_model_min", "aer_model_max")),
                            "ratio": q["aer_model_ratio"], "aot_865": q["aot_865"],
                            "angstrom": q["angstrom"], "Rrs 442": q["Rrs"][k[1]] * 1e5,
                            "Rrs 672": q["Rrs"][k[8]] * 1e5})
        rows.append({"pair": "", "aer_opt": "removed", **dict(zip(WAVES, 1 - off[-17] / off[-18]))})
    L += ["", "near - far, 1e-5 sr-1; removed = fraction of the -18 offset that -17 takes away",
          pd.DataFrame(rows).round(2).to_string(index=False),
          "", "each cycle", pd.DataFrame(aer).round(3).to_string(index=False)]
    return "\n".join(L)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Run the sub-command."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    ap.add_argument("step", choices=("run", "report"))
    if ap.parse_args().step == "run":
        run_all()
    else:
        txt = report()
        REPORT.write_text(txt + "\n")
        print(txt)


if __name__ == "__main__":
    main()
