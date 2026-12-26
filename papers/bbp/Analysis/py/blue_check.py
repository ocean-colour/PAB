"""Compare two fits of the same pixels that differ only by their version stamp
(``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits prompt 1).

The fit window and the version stamp became options of the ``pab`` command.
The check of that change is a fit over the **standard** window made through
the new options and stamped ``2.1-check``. It must agree with the v2.1 fit of
the same pixel to within the Monte Carlo noise, since both replay the same
spectrum and use the same configuration.

For each matchup and each of bbp(700), B_nw and β this prints the posterior
median and the 16–84 % interval of both fits, and the difference of the
medians in two units:

* the **Monte Carlo error** of that difference. Each chain has 16 walkers;
  the error of a chain's median is taken from the scatter of the 16
  per-walker medians, divided by √16.
* the **posterior half-width** (half of the 16–84 % interval).

χ² is read from the ``fits`` table of the store.

Usage:
    python blue_check.py <store dir> <ref chains dir> <ref version> <new version> <matchups.csv>

    store dir:      holds ``pab.db`` and ``fit_chains/`` with the new fits
    ref chains dir: holds the reference chain files (``$PAB_DATA_DIR/v2/fit_chains``)
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from pab.fit import FitConfig

#: Production steps dropped before the posterior statistics (as in the fits).
BURN = FitConfig().analysis_burn
#: Percentiles of the reported interval.
PERC = (16.0, 50.0, 84.0)
#: The quantities compared, in print order.
QUANTITIES = ("bbp700", "Bnw", "beta")


# ── chains ────────────────────────────────────────────────────────────────────

def load_samples(path: Path) -> dict[str, np.ndarray]:
    """Posterior samples of bbp(700), B_nw and β from one chain file.

    Returns arrays of shape (steps after burn-in, walkers). ``Bnw`` in the
    chain is log10 of the amplitude at 600 nm; it is returned in m⁻¹.
    """
    with np.load(path, allow_pickle=False) as z:
        chains = z["chains"]
        names = [str(n) for n in z["param_names"]]
    burn = BURN if chains.shape[0] > BURN else chains.shape[0] // 2
    post = chains[burn:].astype(float)
    bnw = 10.0 ** post[:, :, names.index("Bnw")]
    beta = post[:, :, names.index("beta")]
    # the Pow model: b_bnw(λ) = B_nw (600/λ)^β
    return {"bbp700": bnw * (600.0 / 700.0) ** beta, "Bnw": bnw, "beta": beta}


def summarize(samples: np.ndarray) -> dict[str, float]:
    """Median, 16–84 % interval and the Monte Carlo error of the median."""
    lo, med, hi = np.percentile(samples, PERC)
    per_walker = np.median(samples, axis=0)
    mc = float(np.std(per_walker, ddof=1) / np.sqrt(per_walker.size))
    return {"med": float(med), "lo": float(lo), "hi": float(hi), "mc": mc}


# ── store ─────────────────────────────────────────────────────────────────────

def fit_rows(db: Path, matchups: list[str], versions: tuple[str, str]) -> pd.DataFrame:
    """The ``fits`` rows of ``matchups`` at the two versions (read-only)."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        marks = ", ".join("?" for _ in matchups)
        return pd.read_sql(
            "SELECT fit_id, matchup_id, pab_version, chisq, wave_min, wave_max, "
            "nsteps, nburn, nwalkers, rrs_source, created FROM fits "
            f"WHERE algorithm = 'BING' AND pab_version IN (?, ?) "
            f"AND matchup_id IN ({marks})",
            con, params=[*versions, *matchups],
        )
    finally:
        con.close()


# ── report ────────────────────────────────────────────────────────────────────

def compare(store: Path, ref_chains: Path, ref: str, new: str,
            matchups: list[str]) -> str:
    """Text report of the two versions for every matchup."""
    rows = fit_rows(store / "pab.db", matchups, (ref, new))
    lines = []
    for mid in matchups:
        r = rows[rows.matchup_id == mid].set_index("pab_version")
        if ref not in r.index or new not in r.index:
            lines.append(f"{mid}: missing a fit ({list(r.index)})")
            continue
        lines.append(mid)
        for v in (ref, new):
            lines.append(
                f"  {v:10s} chisq {r.loc[v, 'chisq']:.4f}  window "
                f"{r.loc[v, 'wave_min']:g}-{r.loc[v, 'wave_max']:g}  "
                f"{r.loc[v, 'nsteps']}+{r.loc[v, 'nburn']} steps, "
                f"{r.loc[v, 'nwalkers']} walkers  {r.loc[v, 'rrs_source'][:16]}…"
            )
        same = r.loc[ref, "rrs_source"] == r.loc[new, "rrs_source"]
        lines.append(f"  same replayed spectrum: {same}")
        s_ref = load_samples(ref_chains / f"{r.loc[ref, 'fit_id']}.npz")
        s_new = load_samples(store / "fit_chains" / f"{r.loc[new, 'fit_id']}.npz")
        lines.append(f"  {'':8s}{ref + ' median [16, 84]':>42s}"
                     f"{new + ' median [16, 84]':>42s}   diff/MC  diff/half-width")
        for q in QUANTITIES:
            a, b = summarize(s_ref[q]), summarize(s_new[q])
            d = b["med"] - a["med"]
            mc = np.hypot(a["mc"], b["mc"])
            half = 0.5 * (a["hi"] - a["lo"])
            fmt = lambda s: f"{s['med']:.5g} [{s['lo']:.5g}, {s['hi']:.5g}]"  # noqa: E731
            lines.append(f"  {q:8s}{fmt(a):>42s}{fmt(b):>42s}   {d / mc:+7.2f}  {d / half:+7.3f}")
    return "\n".join(lines)


def main(store: str, ref_chains: str, ref: str, new: str, csv: str) -> None:
    """Print the comparison for the matchups listed in ``csv``."""
    matchups = pd.read_csv(csv)["matchup_id"].tolist()
    print(compare(Path(store), Path(ref_chains), ref, new, matchups))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:])
