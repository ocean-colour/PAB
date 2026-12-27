"""
What PACE − MODIS depends on
(``papers/bbp/prompts/modis_compare.md``, Execution prompt 7).

``D`` is PACE − MODIS at one band and ``ΔD`` its median over the matchups near
PACE's backscatter (``back`` < 20°) minus that over the far ones (> 50°), as in
:mod:`modis_compare`. All values in 10⁻⁵ sr⁻¹.

**The cut in two.** For each quantity the near and far matchups are cut at
their common median. The change of ΔD (and of the far D) between the halves is
given with its bootstrap range; it counts as seen when the 95 % range leaves
out zero.

**The MODIS scan (E5).** D is corrected for the place of the pixel in the
MODIS scan with a cubic in the pixel number, a median fit to the matchups
between near and far only. Those do not enter ΔD, so the correction cannot
absorb it. The bootstrap repeats the fit.

Usage:
    python modis_depend.py     # all tables, figs/fig_modis_date.png, fig_modis_depend.png
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import fig_offset as fo           # sibling module: the bbp bins and models
import modis_compare as mc        # sibling module: the table and the offsets
from pab.pace import flags as l2f

# ── constants ─────────────────────────────────────────────────────────────────

BANDS = mc.BLUE
NEAR_MAX, FAR_MIN = mc.NEAR_MAX, mc.FAR_MIN
SEED = mc.SEED
N_BOOT = 2000
N_BOOT_FIT = 150
N_BOOT_JOINT = 80
#: Fewest far matchups for a quarter to be shown.
N_MIN_Q = 8
#: Quantities of the cut in two: column -> label.
QUANTS = {"date": "Date (year)", "bbp_argo": "Argo bbp(700) (m⁻¹)",
          "chla": "Argo chlorophyll (mg m⁻³)", "theta_s": "Solar zenith at PACE (deg)",
          "m_back": "MODIS back (deg)", "dt_pace_h": "Aqua − PACE (h)",
          "d_pace_km": "Distance of the pixels (km)", "pixel": "Pixel in the MODIS scan"}
#: Panels of the second figure.
PANELS = ("chla", "theta_s", "m_back", "dt_pace_h", "d_pace_km", "pixel")
FLAGS = ("MODGLINT", "PRODWARN", "HIPOL")
FIG_DATE = mc.fa.DEFAULT_OUT_DIR / "fig_modis_date.png"
FIG_DEPEND = mc.fa.DEFAULT_OUT_DIR / "fig_modis_depend.png"


# ── helpers ───────────────────────────────────────────────────────────────────

def load() -> pd.DataFrame:
    """The table with ``date`` (decimal year), ``quarter`` and the masks ``near``, ``far``."""
    t = mc.load()
    day = t["pace_time"].dt.dayofyear - 1 + t["pace_time"].dt.hour / 24
    t["date"] = t["pace_time"].dt.year + day / np.where(t["pace_time"].dt.is_leap_year, 366, 365)
    t["quarter"] = t["pace_time"].dt.tz_localize(None).dt.to_period("Q")
    t["near"], t["far"] = t["back"] < NEAR_MAX, t["back"] > FAR_MIN
    return t


def boot_med(v: np.ndarray, rng, n: int = N_BOOT) -> np.ndarray:
    """``n`` bootstrap medians of the rows of ``v``, (n, columns)."""
    return np.stack([np.median(v[rng.integers(0, len(v), len(v))], 0) for _ in range(n)])


def dvals(t: pd.DataFrame, bands=BANDS) -> np.ndarray:
    """D of the bands, (matchups, bands), in 10⁻⁵ sr⁻¹."""
    return t[[f"D_{b}" for b in bands]].to_numpy() * 1e5


def text(v, b, dec: int = 0) -> str:
    """``value (16 %, 84 %)`` with a star where the 95 % range leaves out zero."""
    q = mc._q(b)
    star = "*" if q["lo95"] > 0 or q["hi95"] < 0 else ""
    return f"{v:.{dec}f} ({q['lo']:.{dec}f}, {q['hi']:.{dec}f}){star}"


def ddd(t: pd.DataFrame, rng, bands=BANDS) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """ΔD and the far D of a sample: ``(ΔD, its bootstrap, far D, its bootstrap)``."""
    a, b = dvals(t[t["near"]], bands), dvals(t[t["far"]], bands)
    ba, bb = boot_med(a, rng), boot_med(b, rng)
    return np.median(a, 0) - np.median(b, 0), ba - bb, np.median(b, 0), bb


def rows_of(name: str, t: pd.DataFrame, rng, bands=BANDS, dec: int = 0) -> list[dict]:
    """Two report rows (ΔD and far D) of a sample."""
    v, bv, f, bf = ddd(t, rng, bands)
    head = {"sample": name, "near": int(t["near"].sum()), "far": int(t["far"].sum())}
    return [{**head, "what": w, **{str(b): text(x[k], y[:, k], dec) for k, b in enumerate(bands)}}
            for w, x, y in (("dD", v, bv), ("D far", f, bf))]


# ── analyses ──────────────────────────────────────────────────────────────────

def halves(t: pd.DataFrame, col: str, rng) -> tuple[list[dict], np.ndarray, np.ndarray]:
    """ΔD and far D on each side of the median of ``col``, and their change.

    Returns:
        ``(rows, z of the change of ΔD, z of the change of the far D)``, z being
        the change over half its 16-84 % range, per band.
    """
    u = t[t["near"] | t["far"]]
    cut = u[col].median()
    lo, hi = u[u[col] <= cut], u[u[col] > cut]
    a, b = ddd(lo, rng), ddd(hi, rng)
    rows = rows_of(f"{col} <= {cut:.4g}", lo, rng)[:1] + rows_of(f"{col} > {cut:.4g}", hi, rng)[:1]
    out = []
    for w, i in (("change of dD", 0), ("change of D far", 2)):
        v, bv = b[i] - a[i], b[i + 1] - a[i + 1]
        rows.append({"sample": "", "near": "", "far": "", "what": w,
                     **{str(x): text(v[k], bv[:, k]) for k, x in enumerate(BANDS)}})
        q = np.percentile(bv, [16, 84], axis=0)
        out.append(v / ((q[1] - q[0]) / 2))
    return rows, out[0], out[1]


def cubic(pixel) -> np.ndarray:
    """Terms of a cubic in the pixel number, scaled to ±1 over the scan."""
    x = (np.asarray(pixel, float) - 676.5) / 676.5
    return np.stack([np.ones_like(x), x, x ** 2, x ** 3], -1)


def scan_fit(m: pd.DataFrame, bands=BANDS) -> np.ndarray:
    """Cubic coefficients of D against the pixel, (4, bands), by median regression."""
    v = dvals(m, bands)
    return np.stack([mc.median_fit(cubic(m["pixel"]), v[:, k]) for k in range(v.shape[1])], 1)


def corrected(t: pd.DataFrame, rng, bands=BANDS, dec: int = 0) -> tuple[pd.DataFrame, np.ndarray]:
    """ΔD and far D after the correction for the MODIS scan.

    The correction is zero on average over the matchups it is fitted to, so
    that the level of D is kept.

    Returns:
        ``(table, coefficients)``.
    """
    mid = t[~t["near"] & ~t["far"]].reset_index(drop=True)
    near, far = t[t["near"]], t[t["far"]]

    def one(m, a, b):
        c = scan_fit(m, bands)
        base = (cubic(m["pixel"]) @ c).mean(0)
        f = lambda x: np.median(dvals(x, bands) - (cubic(x["pixel"]) @ c - base), 0)
        return f(a), f(b), c

    a, b, c = one(mid, near, far)
    take = lambda x: x.iloc[rng.integers(0, len(x), len(x))]
    boot = [one(take(mid), take(near), take(far))[:2] for _ in range(N_BOOT_FIT)]
    ba, bb = (np.stack([x[i] for x in boot]) for i in (0, 1))
    rows = [{"what": w, **{str(x): text(v[k], bv[:, k], dec) for k, x in enumerate(bands)}}
            for w, v, bv in (("dD", a - b, ba - bb), ("D near", a, ba), ("D far", b, bb))]
    return pd.DataFrame(rows), c


def joint(t: pd.DataFrame, rng, bands=BANDS, dec: int = 0) -> pd.DataFrame:
    """ΔD from one median fit of D over all matchups, with other terms beside it.

    The terms are near and between (against far), and in turn the cubic of the
    MODIS scan, a level for every quarter, and both.
    """
    group = np.column_stack([t["near"], ~t["near"] & ~t["far"]]).astype(float)
    quarter = pd.get_dummies(t["quarter"].astype(str)).to_numpy(float)
    scan = cubic(t["pixel"])
    v = dvals(t, bands)
    rows = []
    for name, x in (("scan", [scan]), ("quarter", [quarter]), ("both", [quarter, scan[:, 1:]])):
        x = np.column_stack([group, *x])
        row = {"what": f"dD, fit with {name}"}
        for k, b in enumerate(bands):
            i = rng.integers(0, len(t), (N_BOOT_JOINT, len(t)))
            row[str(b)] = text(mc.median_fit(x, v[:, k])[0],
                               np.array([mc.median_fit(x[m], v[m, k])[0] for m in i]), dec)
        rows.append(row)
    return pd.DataFrame(rows)


def drift(t: pd.DataFrame, rng) -> pd.DataFrame:
    """D at the start minus the end of the MODIS scan, by group and by year."""
    rows = []
    for name, sel in (("all", t["back"] > 0), ("near", t["near"]), ("far", t["far"]),
                      ("between", ~t["near"] & ~t["far"]), ("2024", t["year"] == 2024),
                      ("2025", t["year"] == 2025)):
        a, b = t[sel & (t["pixel"] < 450)], t[sel & (t["pixel"] >= 900)]
        v = np.median(dvals(a), 0) - np.median(dvals(b), 0)
        bv = boot_med(dvals(a), rng) - boot_med(dvals(b), rng)
        rows.append({"group": name, "n start": len(a), "n end": len(b),
                     **{str(x): text(v[k], bv[:, k]) for k, x in enumerate(BANDS)}})
    return pd.DataFrame(rows)


def bbp_bins(t: pd.DataFrame) -> list[str]:
    """ΔD and far D in bins of Argo bbp(700), with the flat and ∝ bbp models."""
    L = []
    for b in BANDS:
        d = t.assign(ratio=t["R"], y=t[f"D_{b}"] * 1e5)
        r = fo.excess_bins(d, "y", NEAR_MAX, FAR_MIN)
        far = fo.frs.binned_boot(d.loc[d["far"], "bbp_argo"], d.loc[d["far"], "y"],
                                 fo.BBP_EDGES)["med"]
        r["D far"] = far.to_numpy()
        s = fo.shape_test(r)
        L += ["", f"{b} nm: chi2 flat {s['chi2_flat']:.1f}, prop to bbp {s['chi2_prop']:.1f} "
              f"({s['dof']} dof); dD ~ bbp^k, k = {s['k']:.2f} +- {s['k_err']:.2f}",
              r[["lo", "hi", "n_near", "n_far", "exc", "b16", "b84", "D far"]]
              .round({k: 1 for k in ("exc", "b16", "b84", "D far")}).to_string(index=False)]
    return L


# ── report ────────────────────────────────────────────────────────────────────

def report() -> str:
    """All tables of prompt 7; also draws the two figures."""
    t = load()
    rng = np.random.default_rng(SEED)
    tab = lambda r: pd.DataFrame(r).to_string(index=False)
    L = ["1e-5 sr-1; bootstrap 16-84 %; * the 95 % range leaves out zero"]

    # date
    rows = []
    for q, g in t[t["far"]].groupby("quarter"):
        v = dvals(g)
        bv = boot_med(v, rng)
        rows.append({"quarter": str(q), "n far": len(g),
                     **{str(b): text(np.median(v, 0)[k], bv[:, k]) for k, b in enumerate(BANDS)}})
    L += ["", "D of the far matchups by quarter", tab(rows), "", "By year"]
    rows = []
    for y, g in t.groupby("year"):
        rows += rows_of(str(y), g, rng)
        o = mc.offsets_pooled(g)
        rows.append({"sample": str(y), "near": "", "far": "", "what": "PACE offset",
                     **{str(b): text(*o[b]["dP"]) for b in BANDS}})
    L.append(tab(rows))
    a, b = ddd(t[t["year"] == 2024], rng), ddd(t[t["year"] == 2025], rng)
    for w, i in (("dD", 0), ("D far", 2)):
        L.append(f"  2025 minus 2024, {w}: " + "; ".join(
            f"{x} {text(b[i][k] - a[i][k], b[i + 1][:, k] - a[i + 1][:, k])}"
            for k, x in enumerate(BANDS)))

    L += ["", "In bins of Argo bbp(700)", *bbp_bins(t)]

    # cut in two
    summary = []
    L += ["", "Cut in two at the median of the near and far matchups"]
    for c in QUANTS:
        rows, z, zf = halves(t, c, rng)
        L += ["", tab(rows)]
        summary.append({"quantity": c, **{f"dD {b}": z[k] for k, b in enumerate(BANDS)},
                        **{f"far {b}": zf[k] for k, b in enumerate(BANDS)}})
    L += ["", "Change over its 1 sigma, high half minus low half",
          pd.DataFrame(summary).round(1).to_string(index=False)]

    # flags
    rows = rows_of("all", t, rng)
    has = {f: l2f.is_set(t["m_l2_flags"].astype("int64"), f) for f in FLAGS}
    for f in FLAGS:
        rows += rows_of(f"no {f}", t[~has[f]], rng)
    rows += rows_of("none of them", t[~np.any(list(has.values()), 0)], rng)
    L += ["", "Without the MODIS flags", tab(rows)]

    # the MODIS scan
    fix, coef = corrected(t, rng)
    L += ["", "Start (pixel < 450) minus end (>= 900) of the MODIS scan",
          drift(t, rng).to_string(index=False),
          "", "Corrected for the MODIS scan (cubic from the matchups between near and far)",
          fix.to_string(index=False), joint(t, rng).to_string(index=False)]
    figure_date(t)
    figure_depend(t, coef)
    return "\n".join(L + [f"✓ {FIG_DATE}", f"✓ {FIG_DEPEND}"])


# ── figures ───────────────────────────────────────────────────────────────────

BLUE_C, ORANGE_C, GREY_C = "#2a78d6", "#eb6834", "#898781"


def figure_date(t: pd.DataFrame) -> None:
    """D of the far matchups against date, with the size of ΔD for scale."""
    rng = np.random.default_rng(SEED)
    f = t[t["far"]]
    fig, axs = plt.subplots(2, 3, figsize=(13, 7), sharex=True)
    dd = ddd(t, rng)[0]
    for k, (ax, b) in enumerate(zip(axs.flat, BANDS)):
        y = f[f"D_{b}"] * 1e5
        ax.plot(f["date"], y, ".", color=GREY_C, ms=4, alpha=0.5, mew=0)
        for q, g in f.groupby("quarter"):
            if len(g) < N_MIN_Q:
                continue
            v = g[[f"D_{b}"]].to_numpy() * 1e5
            m, (lo, hi) = np.median(v), np.percentile(boot_med(v, rng), [16, 84])
            ax.errorbar(q.year + (q.quarter - 0.5) / 4, m, [[m - lo], [hi - m]], fmt="o",
                        color=BLUE_C, ms=6, lw=1.8, label="quarter" if q.quarter == 3 and
                        q.year == 2024 else None)
        for yr, g in f.groupby("year"):
            m = g[f"D_{b}"].median() * 1e5
            ax.plot([g["date"].min(), g["date"].max()], [m, m], color=ORANGE_C, lw=2,
                    label="year" if yr == 2024 else None)
        ax.axhline(0, color="k", lw=0.8)
        lim = np.percentile(np.abs(y), 88)
        ax.annotate("", (2026.32, dd[k] / 2), (2026.32, -dd[k] / 2),
                    arrowprops={"arrowstyle": "|-|,widthA=0.3,widthB=0.3", "color": "k"})
        ax.text(2026.29, dd[k] / 2, "ΔD", ha="right", va="bottom", fontsize=9)
        ax.set(title=f"{b} nm", ylim=(-lim, lim), xlim=(2024.1, 2026.4),
               ylabel=r"PACE − MODIS ($10^{-5}$ sr$^{-1}$)" if k in (0, 3) else "",
               xticks=[2024.5, 2025, 2025.5, 2026])
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelbottom=True)
    axs[0, 0].legend(frameon=False, fontsize=9, loc="lower left")
    axs[1, 2].axis("off")
    axs[1, 2].text(0, 0.6, "Far matchups only (PACE back > 50°).\nBars: bootstrap 16–84 % ranges."
                   "\nΔD: size of the near − far\ndifference of prompt 6.", fontsize=11, va="center")
    fig.subplots_adjust(left=0.065, right=0.99, top=0.95, bottom=0.06, wspace=0.16, hspace=0.25)
    fig.savefig(FIG_DATE, dpi=200)
    plt.close(fig)


def figure_depend(t: pd.DataFrame, coef: np.ndarray, bands=(412, 547)) -> None:
    """D against the other quantities, near and far matchups in four groups each."""
    rng = np.random.default_rng(SEED)
    fig, axs = plt.subplots(2, len(PANELS), figsize=(19, 7), sharey="row")
    u = t[t["near"] | t["far"]]
    for r, b in enumerate(bands):
        for ax, c in zip(axs[r], PANELS):
            edges = np.quantile(u[c], [0, .25, .5, .75, 1])
            edges[-1] *= 1.0001
            for g, col, lab in (("near", ORANGE_C, "near (< 20°)"), ("far", BLUE_C, "far (> 50°)")):
                d = u[u[g]]
                x, y, e = [], [], []
                for lo, hi in zip(edges[:-1], edges[1:]):
                    s = d[(d[c] >= lo) & (d[c] < hi)]
                    v = s[[f"D_{b}"]].to_numpy() * 1e5
                    if len(s) < 10:
                        continue
                    x.append(s[c].median()); y.append(np.median(v))
                    e.append(np.percentile(boot_med(v, rng), [16, 84]))
                y, e = np.array(y), np.array(e)
                ax.errorbar(x, y, [y - e[:, 0], e[:, 1] - y], fmt="o-", color=col, ms=5, lw=1.6,
                            label=lab)
            if c == "pixel":
                p = np.linspace(0, 1353, 100)
                ax.plot(p, cubic(p) @ coef[:, list(BANDS).index(b)], color=GREY_C, ls="--",
                        lw=1.6, label="fit, back 20–50°")
                ax.legend(frameon=False, fontsize=8)
            ax.axhline(0, color="k", lw=0.8)
            if c == "chla":
                ax.set_xscale("log")
                ax.set_xticks([0.03, 0.1, 0.3], ["0.03", "0.1", "0.3"])
                ax.minorticks_off()
            if r:
                ax.set_xlabel(QUANTS[c])
            ax.spines[["top", "right"]].set_visible(False)
        axs[r, 0].set_ylabel(f"{b} nm: PACE − MODIS " + r"($10^{-5}$ sr$^{-1}$)")
    axs[0, 0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG_DEPEND, dpi=200)
    plt.close(fig)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Print the report and draw the figures."""
    print(report())


if __name__ == "__main__":
    main()
