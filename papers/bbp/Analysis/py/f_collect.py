"""
Collect the ``l2gen`` results of the pairs run and test the shortcut on them
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompt 6).

Pairs: the 40 of ``f_l2gen_list.csv`` (:mod:`f_batch`) and the eight run
before (``f_pairs.DONE``). For each, from the budget runs: ``f_442`` and
``f_fit`` (:func:`f_table.fit_f`, on Lr in Rrs units). For the real and the
earlier pairs also the visible-only Lr check at 555, 620 and 672 nm: the
fraction of the offset removed, and what remains in units of the 1 sigma of
the offset.

Classes of the Lr check (:func:`classify`), in this order:

``no offset``  |offset| at 442 nm is below :data:`N_SIG` sigma;
``closes``     the fraction is 0.8-1.2 at 555, 620 and 672 nm;
``over``       the fraction is above 1.2 at 620 and at 672 nm;
``under``      it is below 0.8 at 620 and at 672 nm;
``mixed``      anything else.

Usage:
    python papers/bbp/Analysis/py/f_collect.py     # f_l2gen.csv, report, figure

Then ``f_table.py table`` adds the columns to ``f_table.csv``.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import f_batch as fb
import f_pairs as fp
import f_table as ft
import fig_atmcorr as fa
import fig_offset as fo
import l2gen_budget as lb
import l2gen_run as lr
import l2gen_switches as sw

REPORT = fp.OUT_DIR / "f_l2gen_report.txt"
FIG = fa.DEFAULT_OUT_DIR / "fig_f_shortcut_check.png"
#: Bands of the Lr check (nm), without 442 where the fraction is 1 by construction.
BANDS = (555, 620, 672)
CLOSED = (0.8, 1.2)
N_SIG = 2.0
#: Largest difference of l2gen's Lr check from offset - f Lr (1e-5 sr^-1).
ARITH_TOL = 2.0
#: Processes at once.
N_PROC = 8
STYLE = {"real": ("#257de0", "o", "real"), "control": ("#f47230", "s", "control"),
         "earlier": ("#111111", "^", "run before (the eight)")}


def pair_list() -> pd.DataFrame:
    """The 40 drawn pairs and the eight run before (``kind`` ``earlier``)."""
    d = pd.read_csv(fb.LIST)[["kind", "wmo", "cycle_near", "cycle_far"]]
    e = pd.DataFrame(fp.DONE, columns=["wmo", "cycle_near", "cycle_far"]).assign(kind="earlier")
    return pd.concat([d, e], ignore_index=True)


def classify(off442: float, sig442: float, frac: dict) -> str:
    """Class of one Lr check (see the module doc)."""
    if abs(off442) < N_SIG * sig442:
        return "no offset"
    if all(CLOSED[0] <= frac[b] <= CLOSED[1] for b in BANDS):
        return "closes"
    if min(frac[620], frac[672]) > CLOSED[1]:
        return "over"
    if max(frac[620], frac[672]) < CLOSED[0]:
        return "under"
    return "mixed"


def collect(row: tuple) -> dict:
    """The l2gen numbers of one pair."""
    kind, wmo, near, far = row
    a, b = lb.read_budget(wmo, near), lb.read_budget(wmo, far)
    lr_rrs = lb.to_rrs_units(a)["terms"]["Lr"]
    w, off = a["wave"], a["Rrs"] - b["Rrs"]
    sig = np.hypot(a["Rrs_unc"], b["Rrs_unc"])
    am = [lr.matchup_row(wmo, c)["airmass"] for c in (near, far)]
    fit = (fo.gas_free(pd.DataFrame({"airmass": am}), w)
           & (w >= ft.FIT_RANGE[0]) & (w <= ft.FIT_RANGE[1]))
    k = int(np.argmin(np.abs(w - ft.WAVE)))
    f = ft.fit_f(lr_rrs[fit], off[fit], sig[fit])
    out = {"kind": kind, "wmo": wmo, "cycle_near": near, "cycle_far": far,
           "Lr442_1e5_l2gen": 1e5 * lr_rrs[k], "f_442_l2gen": 100 * off[k] / lr_rrs[k],
           "f_442_err_l2gen": 100 * sig[k] / lr_rrs[k], "f_fit_l2gen": f["f_fit"],
           "f_fit_err_corr_l2gen": f["f_fit_err_corr"]}
    if kind == "control":
        return out
    p = sw.pair_analysis(wmo, near, far)
    if np.any(p["rows"]["gain_check"]["d_off"]):
        raise RuntimeError(f"{wmo}/{near}-{far}: the gain check fails")
    v, frac = p["rows"]["lr_vis"], {}
    for b_ in BANDS:
        i = lb._band(w, b_)                    # pylint: disable=protected-access
        frac[b_] = float(v["frac"][i])
        out.update({f"off{b_}_1e5": 1e5 * off[i], f"lr_frac_{b_}": frac[b_],
                    f"lr_left_{b_}_1e5": 1e5 * v["offset"][i],
                    f"lr_left_{b_}_sig": v["offset"][i] / sig[i],
                    # what plain arithmetic, offset - f Lr, says is left
                    f"lr_arith_{b_}_1e5": 1e5 * (off[i] - off[k] / lr_rrs[k] * lr_rrs[i])})
        # sigma of what is left if the noise at 442 nm, which enters through f,
        # and at this band are independent
        out[f"lr_left_{b_}_sig2"] = v["offset"][i] / np.hypot(
            sig[i], sig[k] * lr_rrs[i] / lr_rrs[k])
        if abs(out[f"lr_left_{b_}_1e5"] - out[f"lr_arith_{b_}_1e5"]) > ARITH_TOL:
            raise RuntimeError(f"{wmo}/{near}-{far}: the Lr check was not run with this pair's f")
    out["lr_class"] = classify(off[k], sig[k], frac)
    return out


def report_text(g: pd.DataFrame, t: pd.DataFrame) -> str:
    """Second test of the shortcut, and the counts of the Lr check."""
    key = ["wmo", "cycle_near", "cycle_far"]
    m = g.merge(t[key + ["f_442", "f_fit", "Lr442_1e5"]], on=key, validate="1:1")
    L = ["Shortcut - l2gen (percentage points of f; Lr in %):"]
    drawn = m["kind"] != "earlier"
    for name, d in (("40 drawn", m[drawn]), ("the eight", m[~drawn])):
        for c in ("f_442", "f_fit"):
            x = d[c] - d[f"{c}_l2gen"]
            L.append(f"  {name:10s} n={len(d)} {c}: median {x.median():+.4f}, median |diff| "
                     f"{x.abs().median():.4f}, largest {x[x.abs().idxmax()]:+.4f}")
        x = 100 * (d["Lr442_1e5"] / d["Lr442_1e5_l2gen"] - 1)
        L.append(f"  {name:10s} Lr(442): median {x.median():+.3f} %, largest "
                 f"{x[x.abs().idxmax()]:+.3f} %")
    L += ["", "f_442 of l2gen (%): median (16th, 84th)"]
    for kind, d in g.groupby("kind"):
        q = d["f_442_l2gen"].quantile([.5, .16, .84]).to_numpy()
        L.append(f"  {kind:8s} n={len(d)}: {q[0]:+.2f} ({q[1]:+.2f}, {q[2]:+.2f})")
    c = g[g["kind"] != "control"]
    L += ["", "Lr check, classes:",
          pd.crosstab(c["kind"], c["lr_class"], margins=True).to_string()]
    has = c[c["lr_class"] != "no offset"]
    left = [f"lr_left_{b}_sig" for b in BANDS]
    for name, d in (("real with offset", has[has["kind"] == "real"]),
                    ("earlier with offset", has[has["kind"] == "earlier"])):
        s = d[left].abs()
        L.append(f"  {name}: n={len(d)}; all three bands within 1 sigma "
                 f"{int((s <= 1).all(axis=1).sum())}, within 2 sigma "
                 f"{int((s <= 2).all(axis=1).sum())}; f > 0 in {int((d['f_442_l2gen'] > 0).sum())}; "
                 "median left (sigma) at 555/620/672: "
                 + "/".join(f"{d[x].median():+.1f}" for x in left)
                 + "; median fraction " + "/".join(f"{d[f'lr_frac_{b}'].median():.2f}" for b in BANDS))
        z = d[[f"{x}2" for x in left]].abs()
        red = (d[["lr_frac_620", "lr_frac_672"]] > CLOSED[1]).any(axis=1)
        L.append(f"     with the 442 nm noise added: within 1 sigma {int((z <= 1).all(axis=1).sum())}, "
                 f"within 2 sigma {int((z <= 2).all(axis=1).sum())}; fraction above 1.2 at 620 or "
                 f"672 nm: {int(red.sum())}")
    arith = max((c[f"lr_left_{b}_1e5"] - c[f"lr_arith_{b}_1e5"]).abs().max() for b in BANDS)
    L.append(f"  l2gen's Lr check against offset - f Lr: largest difference {arith:.2f}e-5 sr^-1")
    show = ["kind", *key, "f_442_l2gen", "lr_class", *[f"lr_frac_{b}" for b in BANDS], *left]
    L += ["", c.sort_values(["lr_class", "kind", "wmo"])[show].round(2).to_string(index=False)]
    return "\n".join(L)


def fig_check(m: pd.DataFrame):
    """Shortcut against l2gen (top) and their difference (bottom)."""
    with plt.rc_context(fa.frs.RC):
        fig, axes = plt.subplots(2, 2, figsize=(11, 9), constrained_layout=True, sharex="col",
                                 height_ratios=(2, 1))
        for j, (c, name) in enumerate((("f_442", r"$f_{442}$"), ("f_fit", r"$f_{fit}$"))):
            x, y = m[f"{c}_l2gen"], m[c]
            lim = (min(x.min(), y.min()) - 0.8, max(x.max(), y.max()) + 0.8)
            axes[0, j].plot(lim, lim, color="0.4", lw=0.8, zorder=0)
            axes[1, j].axhline(0, color="0.4", lw=0.8, zorder=0)
            for kind, (col, mk, lab) in STYLE.items():
                s = m["kind"] == kind
                kw = dict(ls="", marker=mk, ms=8, color=col, mec="white", mew=1)
                axes[0, j].plot(x[s], y[s], label=f"{lab} ({int(s.sum())})", **kw)
                axes[1, j].plot(x[s], (y - x)[s], **kw)
            axes[0, j].set(xlim=lim, ylim=lim, ylabel=f"{name} from the shortcut (%)")
            axes[1, j].set(xlabel=f"{name} from l2gen (%)",
                           ylabel="shortcut $-$ l2gen\n(percentage points)")
        axes[0, 0].legend(loc="upper left", frameon=False)
    return fig


def main():
    """Collect, report, and draw."""
    jobs = [tuple(r) for r in pair_list().itertuples(index=False)]
    with ProcessPoolExecutor(N_PROC) as ex:
        g = pd.DataFrame(list(ex.map(collect, jobs)))
    g.to_csv(ft.L2GEN_CSV, index=False)
    t = ft.build()
    txt = report_text(g, t)
    REPORT.write_text(txt + "\n")
    print(txt)
    m = g.merge(t[["wmo", "cycle_near", "cycle_far", "f_442", "f_fit"]],
                on=["wmo", "cycle_near", "cycle_far"])
    fig = fig_check(m)
    fig.savefig(FIG, dpi=200)
    plt.close(fig)
    print(f"✓ {ft.L2GEN_CSV}\n✓ {REPORT}\n✓ {FIG}")


if __name__ == "__main__":
    main()
