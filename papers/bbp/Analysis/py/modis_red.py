"""
PACE against Aqua MODIS in the red, 667 and 678 nm
(``papers/bbp/prompts/modis_compare.md``, Execution prompt 8).

The analysis is that of :mod:`modis_compare` (near against far in PACE's
``back``) and :mod:`modis_depend` (corrections), at :data:`RED`. All values in
10⁻⁵ sr⁻¹.

**Noise.** The 1σ of one matchup is half the 16-84 % range of D among the far
matchups; it holds the noise of both sensors and all that differs between the
two looks. The 3 × 3 scatter of MODIS is the pixel noise of MODIS alone.
The number of matchups needed for a detection is that at which the difference
of two medians, with n matchups in each group, reaches :data:`N_SIGMA` σ:
n = 2 (N_SIGMA · 1.253 σ / offset)², for a normal scatter.

Usage:
    python modis_red.py     # all tables, and figs/fig_modis_red.png
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import modis_compare as mc        # sibling module: the table and the offsets
import modis_depend as md         # sibling module: the corrections
from pab.pace import flags as l2f

# ── constants ─────────────────────────────────────────────────────────────────

RED = (667, 678)
#: PACE's red-continuum offset (``additive_offset_report.md``), 10⁻⁵ sr⁻¹.
OFFSET = (4.0, 6.0)
N_SIGMA = 3
SEED = mc.SEED
FIG = mc.fa.DEFAULT_OUT_DIR / "fig_modis_red.png"


# ── analyses ──────────────────────────────────────────────────────────────────

def half_range(x) -> float:
    """Half the 16-84 % range."""
    lo, hi = np.percentile(np.asarray(x, float), [16, 84])
    return (hi - lo) / 2


def noise(t: pd.DataFrame) -> pd.DataFrame:
    """The 1σ of one matchup, and the matchups a detection needs in each group."""
    f = t[t["far"]]
    rows = []
    for b in RED:
        s = half_range(f[f"D_{b}"] * 1e5)
        need = [int(np.ceil(2 * (N_SIGMA * 1.253 * s / o) ** 2)) for o in OFFSET]
        rows.append({"band": b, "3x3 of MODIS": t[f"Mstd_{b}"].median() * 1e5,
                     "PACE error": t[f"Pe_{b}"].median() * 1e5,
                     "D far": s, "MODIS Rrs far": half_range(f[f"M_{b}"] * 1e5),
                     "PACE Rrs far": half_range(f[f"P_{b}"] * 1e5),
                     f"n for {OFFSET[0]:.0f}": need[0], f"n for {OFFSET[1]:.0f}": need[1]})
    return pd.DataFrame(rows).round(1)


def level(t: pd.DataFrame) -> pd.DataFrame:
    """D, its share of positive values and the ratio in bins of PACE's ``back``."""
    rng = np.random.default_rng(SEED)
    rows = []
    edges = list(zip(mc.BACK_EDGES[:-1], mc.BACK_EDGES[1:])) + [(0, 180)]
    for lo, hi in edges:
        g = t[(t["back"] >= lo) & (t["back"] < hi)]
        row = {"back": f"{lo}-{hi}", "n": len(g)}
        for b in RED:
            for k, f, dec in (("D", 1e5, 1), ("Q", 1, 2)):
                v = g[[f"{k}_{b}"]].to_numpy() * f
                q = np.percentile(md.boot_med(v, rng), [16, 84])
                row[f"{k} {b}"] = f"{np.median(v):.{dec}f} ({q[0]:.{dec}f}, {q[1]:.{dec}f})"
            row[f"PACE higher {b} %"] = round(100 * (g[f"D_{b}"] > 0).mean())
        rows.append(row)
    return pd.DataFrame(rows)


def report() -> str:
    """All tables of prompt 8; also draws :data:`FIG`."""
    t = md.load()
    rng = np.random.default_rng(SEED)
    out = lambda d: d.to_string(index=False)
    L = ["1e-5 sr-1; bootstrap 16-84 %; * the 95 % range leaves out zero",
         "", "Noise of one matchup (1 sigma), and matchups per group for "
         f"{N_SIGMA} sigma", out(noise(t)),
         "", "Pooled", out(mc.offset_table(mc.offsets_pooled(t, RED)))]
    for n_min in (3, 1):
        o, n = mc.offsets_float(t, RED, n_min=n_min)
        L += ["", f"Per float, at least {n_min} near and far: {n} floats", out(mc.offset_table(o))]
    L += ["", "Split within floats, at equal chlorophyll and bbp", out(mc.split_within(t, RED)),
          "", "Both angles at once", out(mc.fit_both(t, RED)),
          "", "Corrected for the MODIS scan", out(md.corrected(t, rng, RED, 1)[0]),
          out(md.joint(t, rng, RED, 1))]
    bad = np.any([l2f.is_set(t["m_l2_flags"].astype("int64"), f) for f in md.FLAGS], 0)
    rows = []
    for name, u in (("all", t), ("none of the flags", t[~bad]), ("MODIS back <= 40", t[t["m_back"] <= 40]),
                    ("MODIS back > 40", t[t["m_back"] > 40]), ("2024", t[t["year"] == 2024]),
                    ("2025", t[t["year"] == 2025])):
        rows += md.rows_of(name, u, rng, RED, 1)
    L += ["", "Subsets", out(pd.DataFrame(rows)), "", "Against PACE back", out(level(t))]

    # the fluorescence, and the water of the groups
    rows = []
    for name, g in (("near", t[t["near"]]), ("far", t[t["far"]])):
        row = {"group": name}
        for c in ("m_nflh", "m_chlor_a", "chla", "bbp_argo"):
            v = g[[c]].to_numpy()
            q = np.percentile(md.boot_med(v, rng), [16, 84])
            row[c] = f"{np.median(v):.3g} ({q[0]:.3g}, {q[1]:.3g})"
        rows.append(row)
    L += ["", "Fluorescence line height of MODIS (W m-2 um-1 sr-1) and the water",
          out(pd.DataFrame(rows))]
    for name, x in (("D_678 - D_667", (t["D_678"] - t["D_667"]) * 1e5),):
        L.append(f"Spearman of {name} with nflh: "
                 f"{x.corr(t['m_nflh'], method='spearman'):.2f}; median {x.median():.1f}")

    m = t["M_645"]
    L += ["", f"645 nm: present in {m.notna().sum()} of {len(t)}; 3x3 scatter "
          f"{t['Mstd_645'].median() * 1e5:.1f} (667: {t['Mstd_667'].median() * 1e5:.1f}, "
          f"678: {t['Mstd_678'].median() * 1e5:.1f}); negative in {(m < 0).sum()}"]
    figure(t)
    return "\n".join(L + [f"✓ {FIG}"])


# ── figure ────────────────────────────────────────────────────────────────────

def figure(t: pd.DataFrame) -> None:
    """D and the ratio against PACE ``back`` at the two bands."""
    blue, orange, grey = "#2a78d6", "#eb6834", "#898781"
    fig, axs = plt.subplots(2, 2, figsize=(11, 7.6), sharex=True, sharey="row")
    for j, b in enumerate(RED):
        for i, (k, f, unity) in enumerate((("D", 1e5, 0), ("Q", 1, 1))):
            ax, y = axs[i, j], t[f"{k}_{b}"] * f
            ax.plot(t["back"], y, ".", color=grey, ms=3.5, alpha=0.45, mew=0)
            for sel, col, lab, dx in ((np.ones(len(t), bool), blue, "all", -0.6),
                                      ((t["m_back"] > mc.M_FAR_MIN).to_numpy(), orange,
                                       f"MODIS back > {mc.M_FAR_MIN:.0f}°", 0.6)):
                r = mc.fo.frs.binned_boot(t["back"][sel], y[sel], mc.BACK_EDGES).dropna()
                x = [t["back"][sel & (t["back"] >= lo) & (t["back"] < hi)].median()
                     for lo, hi in zip(r["lo"], r["hi"])]
                ax.errorbar(np.array(x) + dx, r["med"], [r["med"] - r["b16"], r["b84"] - r["med"]],
                            fmt="o-", color=col, ms=5, lw=1.6, label=lab, zorder=3)
            ax.axhline(unity, color="k", lw=0.8)
            for x in (mc.NEAR_MAX, mc.FAR_MIN):
                ax.axvline(x, color=grey, lw=0.8, ls=":")
            ax.spines[["top", "right"]].set_visible(False)
        axs[0, j].set_title(f"{b} nm")
        axs[1, j].set_xlabel("PACE back (deg)")
    axs[0, 0].set(ylabel=r"PACE − MODIS ($10^{-5}$ sr$^{-1}$)", ylim=(-20, 25), xlim=(0, 80))
    axs[1, 0].set(ylabel="PACE / MODIS", ylim=(0.4, 2.2))
    axs[0, 0].legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG, dpi=200)
    plt.close(fig)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Print the report and draw the figure."""
    print(report())


if __name__ == "__main__":
    main()
