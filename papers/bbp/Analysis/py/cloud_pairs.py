"""
The new pairs at nearly the same ``back``, and the 140 ``f`` pairs, with the
cloud measures of both cycles (``papers/bbp/prompts/clouds.md``,
Prompts/Analysis, prompt 2).

**New pairs** (set ``new``): two matchups of one float with ``back`` within
:data:`BACK_TOL`, and the limits of :mod:`f_pairs` on Argo bbp(700),
chlorophyll (decision F16 for values below zero) and days apart. No cycle of
the 140 ``f`` pairs takes part. Each earlier cycle keeps the later cycle
closest in time. A later cycle may serve several pairs (``reused_2``), and a
cycle may be the later one of a pair and the earlier one of another
(``chained``). The ratios are earlier / later - 1.

The selection (:func:`select`) sees only the columns of
``f_pairs.CYCLE_COLS``: no R, bbp from PACE, Rrs or cloud measure.

**The f pairs** (sets ``real`` and ``control``) come from ``f_pairs.build``.

Side ``_1`` is the earlier cycle and ``_2`` the later one; in a real pair they are
the near and the far cycle, whichever came first. ``d_<name>`` is side 1 minus side 2: earlier minus later, near
minus far for the real pairs. So ``d_cloud_km_1`` is the distance to cloud of
side 1 and ``d_d_cloud_km`` its difference. A difference of the distance to cloud is empty
when a box holds no cloud (decision K24 ranks those as the farthest; the two
sides are kept for that).

Outputs in ``$PAB_DATA_DIR/scrutinize/clouds/``: ``cloud_pairs.csv``,
``cloud_pairs_spectra.npz`` (``off`` and its 1 sigma ``sig`` at every band,
sr^-1, one row per pair in the order of the CSV) and
``cloud_pairs_report.txt``; and ``figs/fig_cloud_pairs.png``.

Usage:
    python papers/bbp/Analysis/py/cloud_pairs.py
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import cloud_flags as cf
import f_follow as ff
import f_pairs as fp
import fig_atmcorr as fa
import fig_offset as fo
import fig_red_scan as frs
import l2gen_humid as lh

# ── constants ─────────────────────────────────────────────────────────────────

#: Max difference of ``back`` (deg) of a new pair.
BACK_TOL = 10.0
#: The limits in the order they are applied; bbp, chl and days are those of f_pairs.
LIMITS = {f"back within {BACK_TOL:.0f} deg":
          lambda c: (c["back_near"] - c["back_far"]).abs() <= BACK_TOL,
          **dict(list(fp.LIMITS.items())[1:])}
#: The count on the laptop (Q&A/Prep entry 2): pairs, floats, pairs by group of mean back.
EXPECTED = (199, 51, (27, 141, 31))
WAVE = 442

CSV = cf.OUT_DIR / "cloud_pairs.csv"
SPECTRA = cf.OUT_DIR / "cloud_pairs_spectra.npz"
REPORT = cf.OUT_DIR / "cloud_pairs_report.txt"
FIG = frs.DEFAULT_OUT_DIR / "fig_cloud_pairs.png"
SETS = ("new", "real", "control")
COLORS = {"new": "#257de0", "real": "#f47230", "control": "#00b894"}

#: Columns of cloud_measures.csv that are no measure to difference.
NOT_MEASURES = {"matchup_id", "wmo", "cycle", "granule", "ix", "iy", "back", "theta_s", "theta_v",
                "read_ok", "lat", "lon", "scan_time", "n_line", "sun_zen_calc", "sun_az",
                "l2_flags_same", "center_flagged", "di", "dj", "cloud_axis", "cloud_sunside",
                "cloud_sun_sep", "no_cloud", "tilt_slew", "d_censored", "n_box"}


# ── selection ─────────────────────────────────────────────────────────────────

def passes(c: pd.DataFrame, skip: str | None = None) -> pd.Series:
    """True where a combination meets every limit (but the one named ``skip``)."""
    ok = pd.Series(True, index=c.index)
    for name, test in LIMITS.items():
        if name != skip:
            ok &= test(c)
    return ok


def limit_counts(c: pd.DataFrame) -> pd.DataFrame:
    """What each limit leaves, in the form of :func:`f_pairs.limit_counts`."""
    rows = [{"limit": "start (same float, no f cycle)", "seq_comb": len(c),
             "seq_earlier": fp.n_near(c)}]
    seq = pd.Series(True, index=c.index)
    for name, test in LIMITS.items():
        ok = test(c)
        seq &= ok
        without = c[passes(c, skip=name)]
        rows.append({"limit": name, "seq_comb": int(seq.sum()), "seq_earlier": fp.n_near(c[seq]),
                     "alone_comb_removed": int((~ok).sum()),
                     "alone_earlier_removed": fp.n_near(c) - fp.n_near(c[ok]),
                     "dropped_comb": len(without), "dropped_earlier": fp.n_near(without)})
    t = pd.DataFrame(rows)
    return t.astype({k: "Int64" for k in t if k != "limit"})


def select(df: pd.DataFrame, f: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """``(new pairs, limit counts, info)``; ``f`` holds the 140 pairs to stay clear of."""
    used = fp.cycles_of(f)
    free = df[[k not in used for k in zip(df["wmo"], df["cycle"])]]
    free = free[["wmo"] + fp.CYCLE_COLS]           # nothing else is seen from here on
    c = fp.combine(free, free)
    c = c[c["t_near"] < c["t_far"]]                # each pair once, the earlier cycle first
    ok = c[passes(c)]
    new = fp.closest(ok)
    if fp.cycles_of(new) & used:
        raise RuntimeError("a new pair holds a cycle of the f pairs")
    info = {"used": len(used), "free": len(free), "free_floats": free["wmo"].nunique(),
            "pass": len(ok)}
    return new, limit_counts(c), info


# ── table ─────────────────────────────────────────────────────────────────────

def add_flags(p: pd.DataFrame) -> pd.DataFrame:
    """Reuse, chains and the sign of chlorophyll, within each set."""
    p["chl_neg"] = p["chla_far"] < 0
    p["reused_2"] = p.duplicated(["set", "wmo", "cycle_far"], keep=False)
    p["chained"] = False
    for s in SETS:
        m = p["set"] == s
        one, two = (set(zip(p.loc[m, "wmo"], p.loc[m, f"cycle_{k}"])) for k in ("near", "far"))
        both = one & two
        p.loc[m, "chained"] = [(w, a) in both or (w, b) in both for w, a, b in
                               zip(p.loc[m, "wmo"], p.loc[m, "cycle_near"], p.loc[m, "cycle_far"])]
    return p


def build(df: pd.DataFrame) -> tuple[pd.DataFrame, dict, pd.DataFrame, dict]:
    """``(pairs, spectra, limit counts, info)``."""
    f = fp.build(df)[0]
    new, counts, info = select(df, f)
    p = pd.concat([new.assign(set="new"), f.assign(set=f["kind"])], ignore_index=True)
    p = add_flags(p)
    p["region"] = [ff.basin(a, o) for a, o in zip(p["lat_near"], p["lon_near"])]
    p["back_mean"] = (p["back_near"] + p["back_far"]) / 2

    # the selection is fixed; only now join the aerosol, the cloud and Rrs
    aer = pd.read_csv(fa.CACHE_AER).set_index("matchup_id")[["aot_865", "angstrom"]]
    cl = cf.load_measures().set_index("matchup_id")
    meas = [k for k in cl if k not in NOT_MEASURES and not k.startswith(("n_", "miss_"))]
    side = aer.join(cl[meas + ["no_cloud", "tilt_slew", "d_censored", "miss_50", "miss_adj"]])
    out = p[["set", "wmo", "cycle_near", "cycle_far", "days", "region", "back_mean", "chl_neg",
             "reused_2", "chained", "dbb", "dchl"]].copy()
    geom = ["back", "theta_s", "theta_v", "lat", "lon", "bbp_argo", "chla"]
    cols = {}
    for k, s in (("near", "1"), ("far", "2")):
        x = side.loc[p[f"matchup_id_{k}"]].reset_index(drop=True)
        cols.update({f"matchup_id_{s}": p[f"matchup_id_{k}"], f"t_{s}": p[f"t_{k}"]})
        cols.update({f"{g}_{s}": p[f"{g}_{k}"] for g in geom})
        cols.update({f"{g}_{s}": x[g] for g in x})
    for g in [g for g in geom if g not in ("lat", "lon")] + ["aot_865", "angstrom"] + meas:
        cols[f"d_{g}"] = cols[f"{g}_1"].astype(float) - cols[f"{g}_2"].astype(float)

    _, spec = fo.load_table()
    pos = pd.Series(np.arange(len(spec["matchup_id"])), index=spec["matchup_id"])
    i, j = (pos[p[f"matchup_id_{k}"]].to_numpy() for k in ("near", "far"))
    sp = {"key": (p["matchup_id_near"] + "|" + p["matchup_id_far"]).to_numpy(str),
          "set": p["set"].to_numpy(str), "wave": spec["wave"],
          "off": spec["rrs"][i] - spec["rrs"][j],
          "sig": np.hypot(spec["sigma"][i], spec["sigma"][j])}
    b = int(np.argmin(np.abs(spec["wave"] - WAVE)))
    cols[f"d_Rrs{WAVE}"], cols[f"d_Rrs{WAVE}_err"] = sp["off"][:, b], sp["sig"][:, b]
    out = pd.concat([out.rename(columns={"cycle_near": "cycle_1", "cycle_far": "cycle_2"}),
                     pd.DataFrame(cols)], axis=1)
    return out, sp, counts, info


# ── checks and report ─────────────────────────────────────────────────────────

def check_f(p: pd.DataFrame, s: dict) -> str:
    """The f pairs and their spectra against ``f_table.csv`` and ``f_spectra.npz``."""
    t = ff.load()
    m = p["set"] != "new"
    key = s["key"][m]
    with np.load(ff.SPECTRA) as z:
        old = {k: z["off"][i] for i, k in enumerate(z["key"])}
    if set(key) != set(t["matchup_id_near"] + "|" + t["matchup_id_far"]):
        raise RuntimeError("the f pairs differ from f_table.csv")
    d = max(np.nanmax(np.abs(s["off"][m][i] - old[k])) for i, k in enumerate(key))
    e = t.set_index(t["matchup_id_near"] + "|" + t["matchup_id_far"])["off442_err_1e5"][key]
    de = np.abs(1e5 * p.loc[m, "d_Rrs442_err"].to_numpy() - e.to_numpy()).max()
    return (f"f pairs: the same {len(key)} as f_table.csv; largest difference of the offsets "
            f"from f_spectra.npz {d:.1e} sr^-1, of sigma(442) {de:.1e}e-5")


def groups(q: pd.DataFrame) -> list[int]:
    """Pairs by group of mean ``back``."""
    return [int(cf.in_group(q.rename(columns={"back": "x", "back_mean": "back"}), a, b).sum())
            for _, a, b in cf.GROUPS]


def n_cycles(q: pd.DataFrame) -> int:
    """Distinct cycles on both sides."""
    return len(set(q["matchup_id_1"]) | set(q["matchup_id_2"]))


def n_shared(q: pd.DataFrame) -> float:
    """Effective number of pairs, given the cycles they share.

    With independent cycles, two pairs that share one cycle have differences
    with a correlation of +-0.5, the same sign in both variables. The variance
    of their correlation under the null then grows by sum(r_ij^2) / n.
    """
    a, b = q["matchup_id_1"].to_numpy(), q["matchup_id_2"].to_numpy()
    share = sum((x[:, None] == y[None, :]).astype(int) for x in (a, b) for y in (a, b))
    r = np.where(np.eye(len(q), dtype=bool), 1.0, 0.5 * share)
    return len(q)**2 / np.sum(r**2)


def icc(q: pd.DataFrame, col: str) -> float:
    """Intraclass correlation of ``col`` within floats (one-way analysis of variance)."""
    g = q.groupby("wmo")[col]
    n, k, m = len(q), g.ngroups, g.size()
    within = ((q[col] - g.transform("mean"))**2).sum() / (n - k)
    between = (m * (g.mean() - q[col].mean())**2).sum() / (k - 1)
    n0 = (n - (m**2).sum() / n) / (k - 1)
    return float((between - within) / (between + (n0 - 1) * within))


def spread_line(x: pd.Series) -> str:
    """Spread of a difference."""
    x = x.dropna()
    q = x.quantile([.05, .16, .5, .84, .95])
    return (f"n={len(x):3d}  5/16/50/84/95 %: " + " ".join(f"{v:+.3f}" for v in q)
            + f"  half-width {(q[.84] - q[.16]) / 2:.3f}  sd {x.std():.3f}")


def report_text(p: pd.DataFrame, s: dict, counts: pd.DataFrame, info: dict) -> str:
    """The numbers asked for in prompt 2."""
    new = p[p["set"] == "new"]
    got = (len(new), new["wmo"].nunique(), tuple(groups(new)))
    L = [f"Cycles of the 140 f pairs left out: {info['used']}; matchups left {info['free']} "
         f"of {info['free_floats']} floats", "Limits of the new pairs:",
         counts.to_string(index=False, na_rep="-"), "",
         f"{info['pass']} combinations -> {len(new)} pairs. Expected {EXPECTED}, got {got}: "
         f"{'the same' if got == EXPECTED else 'DIFFERENT'}", check_f(p, s), ""]
    for k in SETS:
        q = p[p["set"] == k]
        n = q["wmo"].value_counts()
        L += [f"{k}: {len(q)} pairs, {len(n)} floats, {n_cycles(q)} distinct cycles",
              "  mean back < 20 / 20-40 / > 40: " + " / ".join(map(str, groups(q))),
              f"  regions: {q['region'].value_counts().to_dict()}",
              f"  days 16/50/84 %: {np.percentile(q['days'], [16, 50, 84]).round(1)}, "
              f"range {q['days'].min():.2f}-{q['days'].max():.1f}; by days 0-7/7-14/14-21/21-30: "
              + "/".join(map(str, np.histogram(q["days"], [0, 7, 14, 21, 30.001])[0])),
              f"  later cycle in more than one pair: {int(q['reused_2'].sum())} pairs; chained: "
              f"{int(q['chained'].sum())}; chl < 0: {int(q['chl_neg'].sum())}",
              f"  largest floats: {n.head(5).to_dict()}; the largest 5 hold "
              f"{100 * n.head(5).sum() / len(q):.0f} %, the largest 10 "
              f"{100 * n.head(10).sum() / len(q):.0f} %; floats with one pair {int((n == 1).sum())}; "
              f"effective number of floats {len(q)**2 / (n**2).sum():.1f}",
              f"  same granule on both sides: {int((q['matchup_id_1'].str.split('_', n=2).str[2] == q['matchup_id_2'].str.split('_', n=2).str[2]).sum())}",
              f"  a side with: disc cut by > 25 % "
              f"{int(((q['miss_50_1'] > cf.MAX_MISS) | (q['miss_50_2'] > cf.MAX_MISS)).sum())}, "
              f"change of tilt {int((q['tilt_slew_1'] | q['tilt_slew_2']).sum())}, "
              f"no cloud in the box {int((q['no_cloud_1'] | q['no_cloud_2']).sum())}", ""]

    L.append("Spread of the difference of the CLDICE fraction within 50 km (P1):")
    for k in SETS:
        x = p.loc[p["set"] == k, "d_cf50"]
        L.append(f"  {k:8s} {spread_line(x)}  |d| > 0.1: {100 * (x.abs() > .1).mean():.0f} %, "
                 f"> 0.2: {100 * (x.abs() > .2).mean():.0f} %, d = 0: {int((x == 0).sum())}")
    for name, a, b in cf.GROUPS:
        x = new.loc[(new["back_mean"] >= a) & (new["back_mean"] < b), "d_cf50"]
        L.append(f"  new, {name:10s} {spread_line(x)}")
    allm = cf.load_measures()["cf50"]
    L.append(f"  for scale: sd of the fraction itself over all matchups {allm.std():.3f}; two "
             f"unrelated matchups would differ with sd {np.sqrt(2) * allm.std():.3f}")
    L += ["  Smallest |rho| that a two-sided 5 % test finds with 80 % power (Fisher z, "
          "approximate):"]
    n_eff = len(new)**2 / (new["wmo"].value_counts()**2).sum()
    for lab, n in ((f"every pair independent (n={len(new)})", len(new)),
                   (f"pairs that share a cycle allowed for (n={n_shared(new):.0f})",
                    n_shared(new)),
                   (f"one independent value per float (n={new['wmo'].nunique()})",
                    new["wmo"].nunique()),
                   (f"effective number of floats (n={n_eff:.0f})", n_eff)):
        L.append(f"    {lab}: {np.tanh((1.96 + 0.842) / np.sqrt(n - 3)):.2f}")

    L.append(f"  Correlation of d_cf50 between the pairs of one float (ICC): "
             f"{icc(new, 'd_cf50'):+.2f}")

    L += ["", "The other differences:"]
    for c in ("d_adj5", "d_cf_0_3", "d_cf_3_5", "d_cf_5_10", "d_cf_10_15", "d_cf_15_25",
              "d_cf_25_50", "d_d_cloud_km", "d_cloud_cover", "d_aot_865", "d_angstrom", "d_back",
              "d_theta_s", "d_theta_v", "d_km_scan"):
        for k in SETS:
            L.append(f"  {c:14s} {k:8s} {spread_line(p.loc[p['set'] == k, c])}")
    L += ["", "Spearman's rho of d_cf50 with the differences of the geometry, new pairs "
          "(descriptive): " + ", ".join(
              f"{c} {new['d_cf50'].corr(new[c], method='spearman'):+.2f}"
              for c in ("d_back", "d_theta_s", "d_theta_v", "d_km_scan"))]
    miss = p[[c for c in p if c.startswith("d_") and not c.endswith(("_1", "_2"))]].isna().groupby(p["set"]).sum().T
    L += ["", "Empty differences:", miss[miss.sum(axis=1) > 0].to_string()]
    return "\n".join(L)


# ── figure ────────────────────────────────────────────────────────────────────

def fig_cloud_pairs(p: pd.DataFrame):
    """Histograms of mean ``back``, days apart, latitude and date (as fig_f_pairs)."""
    q = {k: p[p["set"] == k] for k in SETS}
    t = p["t_1"].dt.tz_localize(None)
    months = mdates.date2num(pd.date_range(
        t.min().to_period("Q").start_time, t.max() + pd.offsets.QuarterBegin(startingMonth=1),
        freq="QS"))
    panels = (("back_mean", np.arange(0, 80.1, 5), "Mean back of the two cycles (deg)"),
              ("days", np.arange(0, 30.1, 2.5), "Days apart"),
              ("lat_1", np.arange(-70, 80.1, 10), "Latitude of the earlier (near) cycle (deg)"),
              ("t_1", months, "Date of the earlier (near) cycle"))
    with plt.rc_context(frs.RC):
        fig, axes = plt.subplots(2, 2, figsize=(10, 7.5), constrained_layout=True)
        for ax, (c, bins, label) in zip(axes.flat, panels):
            for k in SETS:
                v = q[k][c]
                v = mdates.date2num(v.dt.tz_localize(None)) if c == "t_1" else v
                if np.histogram(v, bins)[0].sum() != len(v):
                    raise RuntimeError(f"{label}: values outside the bins")
                style = ({"color": COLORS[k], "alpha": .85, "rwidth": .94} if k == "new" else
                         {"histtype": "step", "lw": 2, "color": COLORS[k],
                          "ls": "-" if k == "real" else "--"})
                name = {"new": "new pairs, same back", "real": "f pairs, near/far",
                        "control": "f pairs, control"}[k]
                ax.hist(v, bins, label=f"{name} ({len(v)})", **style)
            ax.set(xlabel=label, ylabel="Pairs")
        ax = axes[1, 1]
        loc = mdates.MonthLocator((1, 7))
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
        axes[1, 0].legend(frameon=False, loc="upper left")
    return fig


def main():
    """Build the pairs; write the CSV, the spectra, the report and the figure."""
    p, s, counts, info = build(lh.load())
    p.to_csv(CSV, index=False)
    np.savez(SPECTRA, **s)
    txt = report_text(p, s, counts, info)
    REPORT.write_text(txt + "\n")
    print(txt)
    fig = fig_cloud_pairs(p)
    fig.savefig(FIG, dpi=200)
    plt.close(fig)
    print(f"✓ {CSV} ({len(p)} pairs, {p.shape[1]} columns)\n✓ {SPECTRA}\n✓ {REPORT}\n✓ {FIG}")


if __name__ == "__main__":
    main()
