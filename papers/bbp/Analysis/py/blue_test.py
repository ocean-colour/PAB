"""The test of the blue fits (``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits
prompt 7; "The test, fixed in advance", B8 and B10).

Do the red bands (613–699 nm) drive the high R = PACE / Argo bbp(700) near
backscatter? Two numbers, on the same matchups for the standard and the blue
fit, in the oligotrophic subset (Argo bbp(700) of 3–8 × 10⁻⁴ m⁻¹):

1. the median R of the near matchups (``back`` < 20°);
2. its ratio to the median R of the far matchups (``back`` > 50°).

The thresholds, :data:`DRIVE`, :data:`NOT_DRIVE` and :data:`RATIO_DRIVE`, and the
rule for what is left out (``blue_table.keep_in_test``) were fixed before the
blue R was looked at. Intervals are 95 % and 68 % bootstrap ranges, resampling
floats.

Also: the table of the test for both fits, R = 1 + Δbb/bbp fitted to the near
group as in ``additive_offset_report.md`` §2, how much of the change in R comes
from B_nw and how much from β, and two figures.

Usage: ``python blue_test.py`` (reads the table cached by ``blue_table.py full``)
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import blue_table as bt
import fig_offset as fo
import fig_red_scan as frs

#: Thresholds of the test, as written in the prompt doc.
DRIVE = 1.3
NOT_DRIVE = 1.7
RATIO_DRIVE = 1.2
N_BOOT = 10000
#: Bins of the standard R in which near and far are compared.
R_EDGES = (0.6, 1.0, 1.4, 1.8, 2.4, 3.5)
SEED = 20261227
FITS = ("std", "blue")
LABEL = {"std": "standard fit (400–700 nm)", "blue": "blue fit (400–588 nm)"}
COLOR = {"std": "C0", "blue": "C3"}
REPORT = bt.STORE / "blue_test_report.txt"
FIG_R = bt.FIG_DIR / "fig_blue_R_vs_R.png"
FIG_TRENDS = bt.FIG_DIR / "fig_blue_R_trends.png"


def subsets(t: pd.DataFrame) -> dict[str, pd.Series]:
    """The rows of the table of the test."""
    near, mid = t.back < fo.NEAR_MAX, t.zone == "mid-swath"
    return {"near": near, "far, back > 50": t.back > bt.TEST_FAR_MIN,
            "low edge": t.zone == "low edge", "mid-swath": mid,
            "mid-swath and near": mid & near, "mid-swath and not near": mid & ~near}


def oligotrophic(t: pd.DataFrame) -> pd.Series:
    """The oligotrophic subset."""
    return t.bbp_argo.between(*bt.OLIGO, inclusive="left")


def float_boot(t: pd.DataFrame, n_boot: int = N_BOOT) -> dict[str, np.ndarray]:
    """Bootstrap of the two numbers for both fits, resampling floats.

    A float brings all its matchups, near and far, each time it is drawn; both
    fits see the same draws.

    Returns:
        ``{"near_std", "far_std", "ratio_std", ..., "ratio_blue"}``, each with
        ``n_boot`` values.
    """
    rng = np.random.default_rng(SEED)
    code, floats = pd.factorize(t.wmo)
    near, far = (t.back < fo.NEAR_MAX).to_numpy(), (t.back > bt.TEST_FAR_MIN).to_numpy()
    out = {f"{g}_{s}": np.empty(n_boot) for g in ("near", "far") for s in FITS}
    groups = {"near": near, "far": far}
    R = {s: t[f"R_{s}"].to_numpy() for s in FITS}
    for b in range(n_boot):
        times = np.bincount(rng.integers(0, len(floats), len(floats)), minlength=len(floats))[code]
        for g, m in groups.items():
            idx = np.repeat(np.flatnonzero(m), times[m])
            for s in FITS:
                out[f"{g}_{s}"][b] = np.median(R[s][idx])
    for s in FITS:
        out[f"ratio_{s}"] = out[f"near_{s}"] / out[f"far_{s}"]
    return out


def outcome(near: float, ratio: float) -> str:
    """The words of the test for its two numbers."""
    if near < DRIVE and ratio < RATIO_DRIVE:
        return "the red bands drive the excess"
    if near > NOT_DRIVE:
        return "the red bands do not drive the excess"
    return "both terms are present"


def two_numbers(t: pd.DataFrame) -> dict[str, float]:
    """Medians and ratio of both fits in the oligotrophic subset of ``t``."""
    o = t[oligotrophic(t)]
    near, far = o[o.back < fo.NEAR_MAX], o[o.back > bt.TEST_FAR_MIN]
    out = {"n_near": len(near), "n_far": len(far)}
    for s in FITS:
        out[f"near_{s}"], out[f"far_{s}"] = near[f"R_{s}"].median(), far[f"R_{s}"].median()
        out[f"ratio_{s}"] = out[f"near_{s}"] / out[f"far_{s}"]
    return out


def split_change(d: pd.DataFrame) -> tuple[float, float, float]:
    """Median R_blue/R_std per matchup, and its parts from B_nw and from β.

    bbp(700) = B_nw (6/7)^β, so the ratio is the product of the two parts
    (exactly per matchup up to the medians of the posterior).
    """
    return ((d.R_blue / d.R_std).median(), (d.Bnw_blue / d.Bnw_std).median(),
            ((6 / 7) ** (d.beta_blue - d.beta_std)).median())


def report(full: pd.DataFrame) -> str:
    """All numbers of the prompt, as text."""
    t = full[bt.keep_in_test(full)]
    o = t[oligotrophic(t)]
    num, boot = two_numbers(t), float_boot(o)
    L = [f"The test: {num['n_near']} near and {num['n_far']} far matchups of "
         f"{o.wmo[o.back < fo.NEAR_MAX].nunique()} and "
         f"{o.wmo[o.back > bt.TEST_FAR_MIN].nunique()} floats", ""]
    for key, name in (("near", "median R near"), ("far", "median R far (> 50)"),
                      ("ratio", "near / far")):
        for s in FITS:
            q = np.percentile(boot[f"{key}_{s}"], [2.5, 16, 84, 97.5])
            L.append(f"{name:22s}{s:5s} {num[f'{key}_{s}']:.3f}   68 % [{q[1]:.2f}, {q[2]:.2f}]"
                     f"   95 % [{q[0]:.2f}, {q[3]:.2f}]")
        d = boot[f"{key}_blue"] - boot[f"{key}_std"]
        L.append(f"{'':22s}blue - std {num[f'{key}_blue'] - num[f'{key}_std']:+.3f}   95 % "
                 f"[{np.percentile(d, 2.5):+.2f}, {np.percentile(d, 97.5):+.2f}]")
    L.append(f"\nOUTCOME: {outcome(num['near_blue'], num['ratio_blue'])}")
    words = pd.Series([outcome(a, b) for a, b in zip(boot["near_blue"], boot["ratio_blue"])])
    L.append("share of the resamples: " + ", ".join(
        f"{k} {100 * v:.1f} %" for k, v in words.value_counts(normalize=True).items()))
    L.append(f"share with near < {DRIVE}: {100 * (boot['near_blue'] < DRIVE).mean():.1f} %, "
             f"ratio < {RATIO_DRIVE}: {100 * (boot['ratio_blue'] < RATIO_DRIVE).mean():.1f} %")

    L.append("\nother choices (not the test): near std, blue | far std, blue | ratio std, blue")
    conv = (full.spread_blue <= 2) & (full.spread_std <= 2)
    for name, d in (("without the rule", full), ("rule, unconverged left out", t[conv[t.index]]),
                    ("rule, std from the database", t.assign(R_std=t.ratio))):
        n = two_numbers(d)
        L.append(f"  {name:30s} n {n['n_near']}/{n['n_far']}: {n['near_std']:.3f} {n['near_blue']:.3f}"
                 f" | {n['far_std']:.3f} {n['far_blue']:.3f} | {n['ratio_std']:.3f} {n['ratio_blue']:.3f}")

    L.append("\nmedian R                       all: n   std  blue | oligotrophic: n   std  blue"
             " | oligotrophic, blue/std per matchup = B_nw part x beta part")
    ol = oligotrophic(t)
    for name, m in subsets(t).items():
        a, b = t[m], t[m & ol]
        L.append(f"  {name:25s} {len(a):6d} {a.R_std.median():6.2f}{a.R_blue.median():6.2f} |"
                 f"       {len(b):6d} {b.R_std.median():8.2f}{b.R_blue.median():6.2f} |  "
                 + " ".join(f"{v:.2f}" for v in split_change(b)))

    L.append("\nmedian R_blue / R_std at the same R_std, oligotrophic: near (n), far (n)")
    for lo, hi in zip(R_EDGES[:-1], R_EDGES[1:]):
        b = o[(o.R_std >= lo) & (o.R_std < hi)]
        v = [(b.R_blue / b.R_std)[m] for m in (b.back < fo.NEAR_MAX, b.back > bt.TEST_FAR_MIN)]
        L.append(f"  R_std {lo:.1f}-{hi:.1f}: " + ", ".join(f"{x.median():.2f} ({len(x)})" for x in v))

    L.append("\nR = 1 + dbb/bbp, near group (back < 20), Argo bbp(700) of 3-50e-4")
    for s in FITS:
        d = t.assign(ratio=t[f"R_{s}"], bbp700=t[f"bbp700_{s}"])
        f = dbb(d)
        L.append(f"  {s}: " + f["text"])
    return "\n".join(L)


def dbb(d: pd.DataFrame) -> dict:
    """The fits of ``additive_offset_report.md`` §2 to the near group of ``d``."""
    f = fo.fit_dbb(d, "near")
    m = fo.r_models(f["bins"])
    txt = [f"{k}: {np.round(p, 5).tolist()} +- {np.round(e, 5).tolist()} chi2 {c:.1f} ({n})"
           for k, (p, e, c, n) in m.items()]
    direct = {k: v for k, v in f.items() if k != "bins"}
    return {"bins": f["bins"], "models": m,
            "text": "; ".join(txt) + f"\n     {direct}\n     binned R "
            + " ".join(f"{r:.2f}" for r in f["bins"]["R"])}


# ── figures ───────────────────────────────────────────────────────────────────

def fig_r_vs_r(t: pd.DataFrame) -> None:
    """R blue against R standard, near and far, oligotrophic and all."""
    with plt.rc_context(fo.RC):
        fig, axes = plt.subplots(1, 2, figsize=(13.5, 6.6), sharex=True, sharey=True,
                                 constrained_layout=True)
        lim = (0.1, 10)
        for ax, d, title in zip(axes, (t[oligotrophic(t)], t),
                                ("oligotrophic (Argo 3–8 × 10$^{-4}$ m$^{-1}$)", "all matchups")):
            for m, c, lab in ((d.back > bt.TEST_FAR_MIN, "C0", "far, back > 50°"),
                              (d.back < fo.NEAR_MAX, "C3", "near, back < 20°")):
                s = d[m]
                ax.plot(s.R_std, s.R_blue, "o", ms=3.5, alpha=0.4, color=c, mew=0,
                        label=f"{lab} (n = {len(s)})")
                ax.plot(s.R_std.median(), s.R_blue.median(), "D", ms=12, color=c, mec="k",
                        mew=1.5, zorder=5,
                        label=f"median: {s.R_std.median():.2f} → {s.R_blue.median():.2f}")
            out = ((d.R_std < lim[0]) | (d.R_std > lim[1]) | (d.R_blue < lim[0]) | (d.R_blue > lim[1]))
            out &= (d.back > bt.TEST_FAR_MIN) | (d.back < fo.NEAR_MAX)
            ax.plot(lim, lim, "k-", lw=1)
            ax.axhline(1, color="0.6", lw=0.8, ls=":")
            ax.axvline(1, color="0.6", lw=0.8, ls=":")
            ax.set(xscale="log", yscale="log", xlim=lim, ylim=lim, aspect="equal",
                   xlabel="R, " + LABEL["std"], title=f"{title}; {int(out.sum())} outside")
            ax.legend(fontsize=11, loc="upper left")
        axes[0].set_ylabel("R, " + LABEL["blue"])
        fig.savefig(FIG_R, dpi=140)
        plt.close(fig)


def fig_trends(t: pd.DataFrame) -> None:
    """Median R of both fits against iy, back and Argo bbp(700)."""
    o = t[oligotrophic(t)]
    with plt.rc_context(fo.RC):
        fig, axes = plt.subplots(1, 3, figsize=(19, 6.2), sharey=True, constrained_layout=True)
        panels = ((axes[0], "iy", np.append(np.arange(0, frs.IY_MAX, frs.IY_BIN), frs.IY_MAX),
                   "Cross-track pixel iy"),
                  (axes[1], "back", np.arange(0, 91, 10), "back (deg)"))
        for ax, col, edges, lab in panels:
            for s in FITS:
                b = frs.binned_boot(o[col], o[f"R_{s}"], edges)
                ax.errorbar(b.mid, b.med, yerr=[b.med - b.b16, b.b84 - b.med], fmt="o-",
                            color=COLOR[s], capsize=3, label=LABEL[s])
            ax.set(xlabel=lab, title="oligotrophic subset")
        axes[0].set_ylabel("Median R = PACE / Argo bbp(700)")
        axes[0].legend(fontsize=12)
        for g, m, ls, mk in (("near", t.back < fo.NEAR_MAX, "-", "o"),
                             ("far > 50°", t.back > bt.TEST_FAR_MIN, "--", "s")):
            for s in FITS:
                d = t[m]
                b = frs.binned_boot(d.bbp_argo, d[f"R_{s}"], fo.BBP_EDGES)
                x = np.sqrt(b.lo * b.hi) * 1e4
                axes[2].errorbar(x, b.med, yerr=[b.med - b.b16, b.b84 - b.med], fmt=mk + ls,
                                 color=COLOR[s], capsize=3, label=f"{g}, {s}")
        axes[2].set(xscale="log", xlabel=r"Argo bbp(700) ($10^{-4}$ m$^{-1}$)",
                    title="all matchups, near and far", xticks=[3, 5, 10, 20, 40],
                    xticklabels=["3", "5", "10", "20", "40"])
        axes[2].minorticks_off()
        axes[2].legend(fontsize=12)
        for ax in axes:
            ax.axhline(1, color="0.5", lw=0.8, ls=":")
        fig.savefig(FIG_TRENDS, dpi=140)
        plt.close(fig)


def main() -> None:
    """Print and store the report, and draw the figures."""
    full = bt.load_full()
    rep = report(full)
    REPORT.write_text(rep + "\n")
    print(rep)
    t = full[bt.keep_in_test(full)]
    fig_r_vs_r(t)
    fig_trends(t)


if __name__ == "__main__":
    main()
