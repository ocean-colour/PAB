"""What a blue fit loses against the standard fit
(``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits prompt 9).

* **Widths** (16–84 % interval) of log10 bbp(700), log10 B_nw and β, and of
  log10 bbp(λ) at other wavelengths, from the chains.
* **Amplitude or slope:** bbp(700) = B_nw (6/7)^β, so the change of
  log10 bbp(700) between the fits is a part from B_nw plus a part from β.
* **Scatter against Argo:** the 16–84 % spread of log10 R, far group.
* **Two other comparisons, from the same chains:** B_nw, the bbp at 600 nm,
  over Argo bbp(700) (option B2 b: a fixed slope for Argo moves every value by
  one factor, so spread and near/far ratio need no slope), and bbp(700) of the
  posterior samples with β within :data:`BETA_HALF` of 1 (B2 c: this is the
  posterior of a fit with β held there, without a new fit).

The matchups are those of the test. Intervals are 95 % ranges, resampling floats.

Usage: ``python blue_loss.py [chains]``; ``chains`` reads all chains again
(under a minute), otherwise ``blue_loss.csv`` in the store is used.
"""

from __future__ import annotations

import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import blue_table as bt
import fig_offset as fo
from blue_test import oligotrophic

SEED = 20261227
N_BOOT = 2000
#: Wavelengths (nm) of the width curve.
LAMBDAS = (440, 480, 520, 560, 588, 600, 640, 670, 700)
#: The fixed-β approximation, and the fewest samples it may rest on.
BETA_FIX, BETA_HALF = 1.0, 0.1
N_SAMPLES_MIN = 200
FITS = ("std", "blue")
COLOR = {"std": "C0", "blue": "C3"}
LABEL = {"std": "standard fit", "blue": "blue fit"}
CACHE = bt.STORE / "blue_loss.csv"
REPORT = bt.STORE / "blue_loss_report.txt"
FIG = bt.FIG_DIR / "fig_blue_widths.png"
#: 16–84 % width of the flat prior of β over 0–2.
PRIOR_W_BETA = 0.68 * bt.BETA_MAX


def chain_row(fit_id: str) -> dict:
    """Widths of log10 bbp(λ), the B_nw–β correlation and bbp(700) at β ≈ 1."""
    out = {"fit_id": fit_id}
    for s, v in (("std", bt.STD_VERSION), ("blue", bt.BLUE_VERSION)):
        x = bt.iop_samples(bt.load_chain(bt.chain_path(fit_id, v)))
        lb, beta = np.log10(x["Bnw"]), x["beta"]
        for lam in LAMBDAS:
            lo, hi = np.percentile(lb + beta * np.log10(600.0 / lam), bt.PERC)
            out[f"w{lam}_{s}"] = hi - lo
        out[f"corr_{s}"] = np.corrcoef(lb, beta)[0, 1]
        m = np.abs(beta - BETA_FIX) < BETA_HALF
        out[f"nfix_{s}"] = int(m.sum())
        lfix = lb[m] + BETA_FIX * np.log10(6 / 7)
        ok = m.sum() >= N_SAMPLES_MIN
        out[f"lfix_{s}"] = np.median(lfix) if ok else np.nan
        out[f"wfix_{s}"] = np.subtract(*np.percentile(lfix, bt.PERC[::-1])) if ok else np.nan
    return out


def load(rebuild: bool) -> pd.DataFrame:
    """The matchups of the test with the chain columns joined."""
    full = bt.load_full()
    t = full[bt.keep_in_test(full)].reset_index(drop=True)
    if rebuild or not CACHE.exists():
        with ProcessPoolExecutor(bt.N_WORKERS, mp_context=mp.get_context("spawn")) as ex:
            pd.DataFrame(list(ex.map(chain_row, t.fit_id, chunksize=20))).to_csv(CACHE, index=False)
    t = t.merge(pd.read_csv(CACHE), on="fit_id", validate="one_to_one").copy()
    for s in FITS:
        t[f"lR_{s}"] = np.log10(t[f"R_{s}"])
        t[f"lR600_{s}"] = np.log10(t[f"Bnw_{s}"] / t.bbp_argo)
        t[f"lRfix_{s}"] = t[f"lfix_{s}"] - np.log10(t.bbp_argo)
    return t


def spread(x) -> float:
    """Half of the 16–84 % range."""
    lo, hi = np.nanpercentile(x, bt.PERC)
    return 0.5 * (hi - lo)


def boot(t: pd.DataFrame, stat, n_boot: int = N_BOOT) -> tuple:
    """``stat(row indices)`` with a 95 % range, resampling floats of ``t``."""
    rng = np.random.default_rng(SEED)
    code, fl = pd.factorize(t.wmo)
    b = [stat(np.repeat(np.arange(len(t)), np.bincount(
        rng.integers(0, len(fl), len(fl)), minlength=len(fl))[code])) for _ in range(n_boot)]
    return (stat(np.arange(len(t))), *np.nanpercentile(b, [2.5, 97.5]))


def fmt(v, f: str = "{:.3f}") -> str:
    """``value (lo, hi)``."""
    return f"{f} ({f}, {f})".format(*v)


def groups(t: pd.DataFrame) -> dict[str, pd.Series]:
    """All, near and far, and near and far of the oligotrophic subset."""
    near, far, o = t.back < fo.NEAR_MAX, t.back > bt.TEST_FAR_MIN, oligotrophic(t)
    return {"all": near | True, "near": near, "far": far, "oligo near": near & o,
            "oligo far": far & o}


def report(t: pd.DataFrame) -> str:
    """All numbers of the prompt, as text."""
    g = groups(t)
    L = [f"widths (16-84 %), medians over {len(t)} matchups: std, blue, median ratio, "
         "share where blue is wider"]
    for q in ("bbp700", "Bnw", "beta"):
        for k, m in g.items():
            a, b = t.loc[m, f"w_{q}_std"], t.loc[m, f"w_{q}_blue"]
            L.append(f"  {q:7s}{k:11s}{a.median():.3f}  {b.median():.3f}  x{(b / a).median():.2f}"
                     f"  {100 * (b > a).mean():.0f}%")
    L.append(f"  (flat prior of beta: {PRIOR_W_BETA:.2f})")
    L.append("width of log10 bbp(lambda), median: " + "; ".join(
        f"{lam}: {t[f'w{lam}_std'].median():.3f} {t[f'w{lam}_blue'].median():.3f}" for lam in LAMBDAS))
    L.append("correlation of log10 B_nw and beta in the chain, median: " + ", ".join(
        f"{s} {t[f'corr_{s}'].median():+.2f}" for s in FITS))
    for s in FITS:
        r = t[f"R_{s}_hi"] / t[f"R_{s}_lo"]
        L.append(f"  {s}: bbp(700) known to +-{100 * (np.sqrt(r.median()) - 1):.0f} % (median)")

    L.append("\nchange of log10 bbp(700), blue - std: median of the total, of the B_nw part, "
             "of the beta part; share of the beta part in the sum of the medians")
    t["tot"] = np.log10(t.bbp700_blue / t.bbp700_std)
    t["pB"] = np.log10(t.Bnw_blue / t.Bnw_std)
    t["pb"] = (t.beta_blue - t.beta_std) * np.log10(6 / 7)
    for k, m in g.items():
        d = t[m].reset_index(drop=True)
        v = [boot(d, lambda i, c=c: np.median(d[c].to_numpy()[i])) for c in ("tot", "pB", "pb")]
        sh = boot(d, lambda i: np.median(d.pb.to_numpy()[i])
                  / (np.median(d.pb.to_numpy()[i]) + np.median(d.pB.to_numpy()[i])))
        L.append(f"  {k:11s}" + "  ".join(fmt(x, "{:+.3f}") for x in v) + f"  share {fmt(sh, '{:.2f}')}")
    o = t[g["oligo near"] | g["oligo far"]].reset_index(drop=True)
    n = (o.back < fo.NEAR_MAX).to_numpy()
    for c, lab in (("tot", "total"), ("pB", "B_nw part"), ("pb", "beta part")):
        y = o[c].to_numpy()
        L.append(f"  oligo near - far, {lab:10s}" + fmt(boot(
            o, lambda i: np.median(y[i][n[i]]) - np.median(y[i][~n[i]])), "{:+.3f}"))
    L.append(f"  total minus the two parts, per matchup: 95 % within "
             f"{(t.tot - t.pB - t.pb).abs().quantile(0.95):.3f}")

    L.append("\nspread of log10 R (half of 16-84 %), std, blue, blue - std; and the median R")
    kinds = {"bbp(700)": "lR", "bbp(600) = B_nw / Argo bbp(700)": "lR600", "beta fixed at 1": "lRfix"}
    for k in ("far", "oligo far", "oligo near"):
        d = t[g[k]].reset_index(drop=True)
        for lab, c in kinds.items():
            # the same matchups for both fits where a value is missing
            both = d[[f"{c}_std", f"{c}_blue"]].notna().all(axis=1) if c != "lRfix" else d[f"{c}_blue"].notna()
            e = d[both].reset_index(drop=True)
            a, b = (e[f"{c}_{s}"].to_numpy() for s in FITS)
            txt = fmt(boot(e, lambda i: spread(b[i])))
            if c != "lRfix":
                txt = (fmt(boot(e, lambda i: spread(a[i]))) + "  " + txt + "  "
                       + fmt(boot(e, lambda i: spread(b[i]) - spread(a[i])), "{:+.3f}")
                       + f"  R {10 ** np.median(a):.2f} {10 ** np.median(b):.2f}")
            else:
                txt = f"blue only {txt}  R {10 ** np.median(b):.2f}"
            L.append(f"  {k:11s}{lab:33s}n {len(e):4d}  {txt}")
    L.append("median posterior half-width of log10 bbp(700), far: " + ", ".join(
        f"{s} {0.5 * t.loc[g['far'], f'w_bbp700_{s}'].median():.3f}" for s in FITS))
    d = t[g["far"]]
    L.append("Spearman rho of PACE and Argo bbp(700), far, all bbp: " + ", ".join(
        f"{s} {d[f'bbp700_{s}'].corr(d.bbp_argo, method='spearman'):.2f}" for s in FITS)
        + "; of B_nw: " + ", ".join(
        f"{s} {d[f'Bnw_{s}'].corr(d.bbp_argo, method='spearman'):.2f}" for s in FITS)
        + f"; beta fixed, blue {d.lfix_blue.corr(np.log10(d.bbp_argo), method='spearman'):.2f}")
    # a smaller spread could be a compressed range; a rank correlation is blind to it
    d = d.reset_index(drop=True)
    x = d.bbp_argo.to_numpy()
    a, b = (d[f"bbp700_{s}"].to_numpy() for s in FITS)
    L.append("  rho, blue - std: " + fmt(boot(
        d, lambda i: spearmanr(b[i], x[i])[0] - spearmanr(a[i], x[i])[0]), "{:+.3f}"))
    L.append("  spread of log10 bbp(700) itself: " + ", ".join(
        f"{n} {spread(np.log10(v)):.3f}" for n, v in (("Argo", x), ("std", a), ("blue", b))))

    L.append("\nnear / far ratio of the median R, oligotrophic (the test's second number in row 1)")
    for lab, c in kinds.items():
        for s in FITS:
            y = o[f"{c}_{s}"].to_numpy()
            ok = np.isfinite(y)
            L.append(f"  {lab:33s}{s:5s}" + fmt(boot(o, lambda i: 10 ** (
                np.nanmedian(y[i][n[i]]) - np.nanmedian(y[i][~n[i]]))), "{:.2f}")
                + f"  n {int((ok & n).sum())}/{int((ok & ~n).sum())}")
    L.append("beta fixed at 1: enough samples in " + ", ".join(
        f"{s} {100 * t[f'lfix_{s}'].notna().mean():.0f}%" for s in FITS)
        + "; width of log10 bbp(700), median: " + ", ".join(
        f"{s} {t[f'wfix_{s}'].median():.3f}" for s in FITS))
    return "\n".join(L)


def fig_widths(t: pd.DataFrame) -> None:
    """Widths of both fits: three histograms, and the width against wavelength."""
    panels = (("bbp700", r"width of log$_{10}$ bbp(700) (dex)", np.linspace(0, 0.3, 46)),
              ("Bnw", r"width of log$_{10}$ B$_{nw}$ (dex)", np.linspace(0, 0.3, 46)),
              ("beta", "width of β", np.linspace(0, 1.6, 41)))
    with plt.rc_context(fo.RC):
        fig, axes = plt.subplots(1, 4, figsize=(23, 5.8), constrained_layout=True)
        for ax, (q, lab, bins) in zip(axes, panels):
            over = []
            for s in FITS:
                w = t[f"w_{q}_{s}"]
                over.append(int((w > bins[-1]).sum()))
                ax.hist(w, bins, histtype="stepfilled", color=COLOR[s], alpha=0.3)
                ax.hist(w, bins, histtype="step", color=COLOR[s], lw=1.6,
                        label=f"{LABEL[s]}, median {w.median():.3f}")
                ax.axvline(w.median(), color=COLOR[s], ls="--", lw=1.5)
            if q == "beta":
                ax.axvline(PRIOR_W_BETA, color="k", ls=":", lw=1.5, label="flat prior alone")
            ax.set(xlabel=lab, ylabel="matchups")
            ax.set_title("" if not sum(over) else f"beyond the axis: {over[0]} and {over[1]}", fontsize=13)
            ax.set_ylim(0, ax.get_ylim()[1] * 1.25)
            ax.legend(fontsize=11, loc="upper right")
        ax = axes[3]
        for s in FITS:
            q = np.array([np.percentile(t[f"w{lam}_{s}"], [16, 50, 84]) for lam in LAMBDAS])
            ax.plot(LAMBDAS, q[:, 1], "o-", color=COLOR[s], label=f"{LABEL[s]} (median)")
            ax.fill_between(LAMBDAS, q[:, 0], q[:, 2], color=COLOR[s], alpha=0.15, lw=0)
        ax.axvline(588, color="0.4", ls=":", lw=1.2, label="last band of the blue fit")
        ax.set(xlabel="Wavelength (nm)", ylabel=r"width of log$_{10}$ bbp(λ) (dex)", ylim=(0, 0.22))
        ax.set_title("band: 16–84 % of the matchups", fontsize=13)
        ax.legend(fontsize=11, loc="upper left")
        fig.savefig(FIG, dpi=140)
        plt.close(fig)


def main() -> None:
    """Print and store the report, and draw the figure."""
    t = load("chains" in sys.argv[1:])
    rep = report(t)
    REPORT.write_text(rep + "\n")
    print(rep)
    fig_widths(t)


if __name__ == "__main__":
    main()
