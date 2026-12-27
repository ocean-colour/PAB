"""
MODIS near minus far in its own ``back``
(``papers/bbp/prompts/modis_compare.md``, Execution prompts 11 and 13).

Does Aqua MODIS carry an additive offset near its own backscatter, as PACE
does near PACE's? If a step that both processings share makes the offset of
PACE, MODIS should be high there too.

**MODIS offset:** the median MODIS Rrs at MODIS ``back`` < 20° minus that at
> 50°. The water of the two groups differs, so two versions take it out:

* within floats, at equal Argo chlorophyll and bbp(700)
  (:func:`modis_compare.split_within`);
* MODIS − PACE (−D), the same water at the same matchup. PACE's own offset is
  then a nuisance, so PACE's ``back`` groups enter the fit.

**The scan.** Near MODIS's backscatter is the first half of the scan and far
is mostly the second, and MODIS − PACE changes along the scan. The offset is
therefore also taken inside one part of the scan, and with a cubic in the
pixel number beside the ``back`` groups.

**The pairs** (prompt 13): the offsets of the MODIS pairs of
:mod:`modis_pairs` and of control pairs of two far cycles. ``f`` is not
computed: it needs the MODIS Rayleigh tables (prompt 12).

All values in 10⁻⁵ sr⁻¹.

Usage:
    python modis_offset.py offset     # prompt 11: tables and fig_modis_offset.png
    python modis_offset.py pairs      # prompt 13: the pairs, without f
"""

from __future__ import annotations

import argparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import f_pairs as fp              # sibling module: the pair limits
import fig_offset as fo           # sibling module: the bbp bins and models
import modis_compare as mc        # sibling module: the table and the offsets
import modis_depend as md         # sibling module: helpers
import modis_pairs as mp          # sibling module: the MODIS pairs
from modis_match import OUT_DIR, load_sample

# ── constants ─────────────────────────────────────────────────────────────────

BANDS = mc.BLUE + (667, 678)
SEED = mc.SEED
N_BOOT = 400
SCAN = ((0, 450), (450, 900), (900, 1354))
FIG = mc.fa.DEFAULT_OUT_DIR / "fig_modis_offset.png"


# ── data ──────────────────────────────────────────────────────────────────────

def load(own: str = "m_back") -> pd.DataFrame:
    """The table with ``back`` taken from ``own`` and PACE's kept as ``p_back``."""
    t = md.load()
    t["p_back"] = t["back"]
    t["back"] = t[own]
    t["ratio"] = t["R"]
    return t


def pace_sample() -> pd.DataFrame:
    """PACE at the MODIS bands for the whole sample, with or without a MODIS pixel."""
    df = load_sample()
    _, spec = fo.load_table()
    pos = pd.Series(np.arange(len(spec["matchup_id"])), index=spec["matchup_id"])
    rrs = spec["rrs"][pos[df["matchup_id"]].to_numpy()]
    ok = np.isfinite(rrs).all(0)                 # channels present in every spectrum
    for b in BANDS:
        w, _ = mc.band_weights(spec["wave"][ok], b)
        df[f"P_{b}"] = rrs[:, ok] @ w
    return df


# ── fits ──────────────────────────────────────────────────────────────────────

def per_float(t: pd.DataFrame, letter: str, n_min: int) -> pd.DataFrame:
    """Near minus far of the band medians of each float with ``n_min`` in each group."""
    cols = [f"{letter}_{b}" for b in BANDS]
    rows = {}
    for w, g in t.groupby("wmo"):
        a, b = g[g["back"] < mc.NEAR_MAX], g[g["back"] > mc.FAR_MIN]
        if len(a) >= n_min and len(b) >= n_min:
            d = (a[cols].median() - b[cols].median()).to_numpy() * 1e5
            rows[w] = {"n_near": len(a), "n_far": len(b), **dict(zip(BANDS, d))}
    return pd.DataFrame(rows).T


def median_row(name: str, r: pd.DataFrame, rng) -> dict:
    """Median over floats of ``r`` with its bootstrap range."""
    v = r[list(BANDS)].to_numpy()
    b = md.boot_med(v, rng)
    return {"what": name, "floats": len(r),
            **{str(x): md.text(np.median(v, 0)[k], b[:, k], int(x > 600))
               for k, x in enumerate(BANDS)}}


def groups(t: pd.DataFrame) -> list[np.ndarray]:
    """Near and between of MODIS, then of PACE (against far)."""
    out = []
    for k in ("back", "p_back"):
        out += [t[k] < mc.NEAR_MAX, (t[k] >= mc.NEAR_MAX) & (t[k] <= mc.FAR_MIN)]
    return [np.asarray(x, float) for x in out]


def fit_md(t: pd.DataFrame, rng, scan: bool, within: bool, n_boot: int = N_BOOT) -> dict:
    """The MODIS near term of MODIS − PACE, with PACE's groups in the fit.

    Args:
        scan: Add a cubic in the MODIS pixel number.
        within: Least squares with a constant per float (floats are
            resampled); otherwise median regression over all matchups.
    """
    u = t[t.groupby("wmo")["wmo"].transform("size") > 1] if within else t
    x = np.column_stack(groups(u) + ([md.cubic(u["pixel"])[:, 1:]] if scan else []))
    y = -np.column_stack([u[f"D_{b}"] for b in BANDS]) * 1e5
    if within:
        ids = list(u.groupby("wmo").indices.values())

        def solve(sets):
            """Least squares after taking the mean of each float out."""
            f = lambda a: np.concatenate([a[i] - a[i].mean(0) for i in sets])
            return np.linalg.lstsq(f(x), f(y), rcond=None)[0][0]
        obs = solve(ids)
        boot = np.array([solve([ids[k] for k in rng.integers(0, len(ids), len(ids))])
                         for _ in range(n_boot)])
    else:
        x = np.column_stack([x, np.ones(len(x))])
        fit = lambda i: np.array([mc.median_fit(x[i], y[i, k])[0] for k in range(y.shape[1])])
        obs = fit(np.arange(len(x)))
        boot = np.array([fit(rng.integers(0, len(x), len(x))) for _ in range(40)])
    return {"what": f"{'within floats' if within else 'all matchups'}, "
                    f"{'scan in the fit' if scan else 'no scan term'}",
            "n": len(u), **{str(b): md.text(obs[k], boot[:, k], int(b > 600))
                            for k, b in enumerate(BANDS)}}


def both_terms(t: pd.DataFrame, rng, scan: bool, n_boot: int = 2000) -> pd.DataFrame:
    """Each sensor's own near term from one fit of D within floats, and their difference.

    Least squares of PACE − MODIS on near and between of both sensors, with a
    constant per float; PACE's term is its coefficient, MODIS's is minus its
    coefficient. ``MODIS - PACE`` tests whether MODIS has the offset PACE has.
    95 % ranges in brackets; floats are resampled.
    """
    u = t[t.groupby("wmo")["wmo"].transform("size") > 1]
    x = np.column_stack(groups(u) + ([md.cubic(u["pixel"])[:, 1:]] if scan else []))
    y = md.dvals(u, BANDS)
    ids = list(u.groupby("wmo").indices.values())
    xs = [x[i] - x[i].mean(0) for i in ids]
    ys = [y[i] - y[i].mean(0) for i in ids]
    # normal equations per float, so that a resample is only a sum
    a, b = np.stack([v.T @ v for v in xs]), np.stack([v.T @ w for v, w in zip(xs, ys)])

    def terms(k):
        """(MODIS, PACE, MODIS - PACE) near terms of the floats ``k``."""
        c = np.linalg.solve(a[k].sum(0), b[k].sum(0))
        return np.stack([-c[0], c[2], -c[0] - c[2]])
    obs = terms(np.arange(len(ids)))
    boot = np.stack([terms(rng.integers(0, len(ids), len(ids))) for _ in range(n_boot)])
    q = np.percentile(boot, [2.5, 97.5], axis=0)
    return pd.DataFrame([{"term": f"{n}{', scan in the fit' if scan else ''}",
                          **{str(w): f"{obs[i, k]:.{int(w > 600)}f} [{q[0, i, k]:.{int(w > 600)}f}, "
                                     f"{q[1, i, k]:.{int(w > 600)}f}]" for k, w in enumerate(BANDS)}}
                         for i, n in enumerate(("MODIS", "PACE", "MODIS - PACE"))])


def in_scan(t: pd.DataFrame, rng) -> pd.DataFrame:
    """MODIS − PACE, MODIS near minus far, inside one part of the MODIS scan."""
    rows = []
    for lo, hi in SCAN:
        u = t[(t["pixel"] >= lo) & (t["pixel"] < hi)]
        a, b = u[u["back"] < mc.NEAR_MAX], u[u["back"] > mc.FAR_MIN]
        row = {"pixel": f"{lo}-{hi}", "near": len(a), "far": len(b)}
        if min(len(a), len(b)) >= 10:
            va, vb = (-md.dvals(x, BANDS) for x in (a, b))
            bt = md.boot_med(va, rng) - md.boot_med(vb, rng)
            v = np.median(va, 0) - np.median(vb, 0)
            row |= {"PACE back": f"{a['p_back'].median():.0f} / {b['p_back'].median():.0f}",
                    "theta_s": f"{a['m_theta_s'].median():.0f} / {b['m_theta_s'].median():.0f}",
                    **{str(x): md.text(v[k], bt[:, k], int(x > 600)) for k, x in enumerate(BANDS)}}
        rows.append(row)
    return pd.DataFrame(rows).fillna("")


# ── prompt 11 ─────────────────────────────────────────────────────────────────

def offset_report() -> str:
    """All tables of prompt 11; also draws :data:`FIG`."""
    t, rng = load(), np.random.default_rng(SEED)
    pace = pace_sample()
    out = lambda d: d.to_string(index=False)
    L = ["1e-5 sr-1; bootstrap 16-84 %; * the 95 % range leaves out zero",
         f"MODIS back < 20: {(t['back'] < 20).sum()}; > 50: {(t['back'] > 50).sum()}"]

    # per float, MODIS in its own back and PACE in its own, same floats
    m3 = per_float(t, "M", 3)
    p1 = per_float(pace, "P", 1)
    L += ["", "MODIS near - far (own back), floats with >= 3 and >= 3",
          m3.round(1).to_string()]
    rows = [median_row("MODIS, >= 3", m3, rng)]
    for n_min in (3, 1):
        m, p = per_float(t, "M", n_min), per_float(pace, "P", n_min)
        both = m.index.intersection(p.index)
        rows += [median_row(f"MODIS, >= {n_min}, floats in common", m.loc[both], rng),
                 median_row(f"PACE, >= {n_min}, floats in common", p.loc[both], rng)]
        if n_min == 3:
            L += ["", "PACE near - far (own back) of those floats, whole PACE sample",
                  p.loc[both].round(1).to_string()]
    m1 = per_float(t, "M", 1)
    rows += [median_row("MODIS, >= 1", m1, rng),
             median_row("PACE at the same matchups, MODIS near - far", per_float(t, "P", 1), rng),
             median_row("MODIS - PACE at the same matchups", -per_float(t, "D", 1), rng),
             median_row("PACE, own back, >= 1, whole sample", p1, rng)]
    L += ["", "Median over floats", out(pd.DataFrame(rows))]

    # pooled, and at equal water within floats
    o = mc.offsets_pooled(t, BANDS)
    L += ["", "Pooled, MODIS near - far of its own back (PACE offset: PACE at those matchups)",
          out(pd.DataFrame([{"band": b, "MODIS": md.text(*o[b]["dM"], 1),
                             "PACE": md.text(*o[b]["dP"], 1),
                             "PACE - MODIS": md.text(*o[b]["dD"], 1)} for b in BANDS])),
          "", "Within floats, equal chlorophyll and bbp, MODIS near against far",
          out(mc.split_within(t, BANDS)[["band", "MODIS", "PACE offset", "PACE - MODIS"]]),
          "", "MODIS - PACE near MODIS's backscatter, PACE's own back in the fit",
          out(pd.DataFrame([fit_md(t, rng, s, w) for w in (True, False) for s in (False, True)])),
          "", "Each sensor near its own backscatter, one fit within floats [95 % range]",
          out(pd.concat([both_terms(t, rng, k) for k in (False, True)])),
          "", "MODIS - PACE, near - far of MODIS inside one part of its scan",
          out(in_scan(t, rng))]
    for name, key in (("MODIS offset, pooled", "dM"), ("PACE - MODIS, pooled", "dD")):
        L.append(f"index of {name}, 412-547: "
                 + mc.index_of({b: o[b] for b in mc.BLUE}, key))

    # bins of Argo bbp
    bins = {}
    L += ["", "MODIS near - far of its own back in bins of Argo bbp(700)"]
    for b in BANDS:
        r = fo.excess_bins(t.assign(y=t[f"M_{b}"] * 1e5), "y", mc.NEAR_MAX, mc.FAR_MIN)
        bins[b] = r
        s = fo.shape_test(r)
        L += [f"{b} nm: chi2 flat {s['chi2_flat']:.1f}, prop {s['chi2_prop']:.1f} ({s['dof']} dof)",
              r[["lo", "hi", "n_near", "n_far", "exc", "b16", "b84"]].round(
                  {"exc": 1, "b16": 1, "b84": 1}).to_string(index=False)]
    figure(t, pace, rng)
    return "\n".join(L + [f"✓ {FIG}"])


def figure(t: pd.DataFrame, pace: pd.DataFrame, rng) -> None:
    """MODIS's offset beside PACE's: spectrum per float, against ``back``, along the scan."""
    blue, orange, grey = "#2a78d6", "#eb6834", "#898781"
    fig, axs = plt.subplots(1, 3, figsize=(16, 5))
    ax = axs[0]
    for r, col, lab, dx in ((per_float(pace, "P", 1), blue, "PACE, own back", -3),
                            (per_float(t, "M", 1), orange, "MODIS, own back", 3),
                            (per_float(t, "P", 1), grey, "PACE, MODIS's matchups", 0)):
        v = r[list(BANDS)].to_numpy()
        m, q = np.median(v, 0), np.percentile(md.boot_med(v, rng), [16, 84], axis=0)
        ax.errorbar(np.array(BANDS) + dx, m, [m - q[0], q[1] - m], fmt="o-", color=col, ms=5,
                    lw=1.6, label=f"{lab} ({len(r)} floats)")
    ax.set(xlabel="Wavelength (nm)", ylabel=r"Rrs, near − far ($10^{-5}$ sr$^{-1}$)",
           title="Within floats, near (< 20°) − far (> 50°)")
    ax.legend(frameon=False)
    edges = (0, 10, 20, 30, 40, 50, 60, 80, 110)
    for ax, x, e, lab, title in (
            (axs[1], "back", edges, "MODIS back (deg)", "Against MODIS's own back"),
            (axs[2], "pixel", np.arange(0, 1355, 150.4), "Pixel in the MODIS scan",
             "Along the MODIS scan")):
        for b, col in ((412, blue), (547, orange)):
            r = mc.fo.frs.binned_boot(t[x], -t[f"D_{b}"] * 1e5, e).dropna()
            ax.errorbar(r["mid"], r["med"], [r["med"] - r["b16"], r["b84"] - r["med"]], fmt="o-",
                        color=col, ms=5, lw=1.6, label=f"{b} nm")
        ax.set(xlabel=lab, ylabel=r"MODIS − PACE ($10^{-5}$ sr$^{-1}$)", title=title)
        ax.legend(frameon=False)
    for ax in axs:
        ax.axhline(0, color="k", lw=0.8)
        ax.spines[["top", "right"]].set_visible(False)
    for x in (mc.NEAR_MAX, mc.FAR_MIN):
        axs[1].axvline(x, color=grey, lw=0.8, ls=":")
    fig.tight_layout()
    fig.savefig(FIG, dpi=200)
    plt.close(fig)


# ── prompt 13, without f ──────────────────────────────────────────────────────

def pairs_report() -> str:
    """MODIS offsets of the pairs and of the control pairs."""
    rng = np.random.default_rng(SEED)
    t = mp.cycles("m_back")
    real, _ = mp.count("m_back")
    far = t[t["back"] > fp.FAR_MIN]
    c = fp.combine(far, far)
    ctl = fp.closest(c[(c["t_near"] < c["t_far"]) & fp.passes(c)])
    ctl["drawn"] = fp.matched_draw(real["days"], ctl["days"], len(real) // fp.REAL_PER_CONTROL)
    cols = [f"{k}_{b}" for k in "MP" for b in BANDS]
    v = t.set_index("matchup_id")[cols] * 1e5
    rows = []
    for kind, p in (("real", real.assign(drawn=True)), ("control", ctl)):
        d = v.loc[p["matchup_id_near"]].to_numpy() - v.loc[p["matchup_id_far"]].to_numpy()
        for i, (r, x) in enumerate(zip(p.itertuples(), d)):
            rows.append({"kind": kind, "drawn": r.drawn, "pair": f"{r.wmo}/{r.cycle_near}-{r.cycle_far}",
                         "days": r.days, **dict(zip(cols, x))})
    r = pd.DataFrame(rows)
    r.to_csv(OUT_DIR / "modis_pair_offsets.csv", index=False)
    show = r[r["drawn"]].drop(columns="drawn").round(1)
    L = ["near - far (control: earlier - later), 1e-5 sr-1; M MODIS, P PACE at the same matchups",
         show.to_string(index=False), "", "median (bootstrap) and 1 sigma (half the 16-84 % range)"]
    for name, q in (("real", r[r["kind"] == "real"]), ("control, all", r[r["kind"] == "control"]),
                    ("control, drawn", r[(r["kind"] == "control") & r["drawn"]])):
        x = q[cols].to_numpy()
        b, s = md.boot_med(x, rng), np.diff(np.percentile(x, [16, 84], axis=0), axis=0)[0] / 2
        for j, k in enumerate("MP"):
            o = slice(j * len(BANDS), (j + 1) * len(BANDS))
            L.append(f"{name} ({len(q)}) {k}: " + "; ".join(
                f"{w} {md.text(m, bb)} s={ss:.0f}" for w, m, bb, ss in
                zip(BANDS, np.median(x, 0)[o], b[:, o].T, s[o])))
    f = pd.read_csv(OUT_DIR.parent / "f_estimates" / "f_table.csv")
    f = f[f["wmo"].isin(real["wmo"].unique())]
    L += ["", "PACE f (%) of the same floats (f_table.csv)",
          f.groupby(["wmo", "kind"])["f_442"].agg(["size", "median", "min", "max"]).round(2).to_string()]
    return "\n".join(L)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Run the sub-command and store its report."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    ap.add_argument("step", choices=("offset", "pairs"))
    step = ap.parse_args().step
    txt = offset_report() if step == "offset" else pairs_report()
    (OUT_DIR / f"{'offset' if step == 'offset' else 'pair_offsets'}_report.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
