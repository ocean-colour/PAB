"""
The list of near/far pairs and far/far control pairs for the ``f`` estimates
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompt 1).

``f`` is the additive Rrs offset of a near-backscatter matchup as a
percentage of its Rayleigh radiance. This module only selects the pairs. It
downloads nothing, and it uses neither R (PACE / Argo bbp) nor the Rrs offset.

**Real pairs.** Two matchups of one float (:func:`l2gen_humid.load`): a near
cycle at ``back`` < 20° and a far cycle at ``back`` > 50°, with Argo bbp(700)
within 20 %, Argo mixed-layer chlorophyll above zero and within 25 %, and at
most 30 days apart. Each near cycle keeps its far cycle closest in time. A far cycle may
serve several near cycles (``far_reused``).

**Control pairs.** Two far cycles of one float within the same limits. The
earlier cycle takes the place of the near cycle, and keeps the later cycle
closest in time. One control pair is wanted for every :data:`REAL_PER_CONTROL`
real pairs. If fewer are available, all are taken. The column
``days_matched`` marks a random subset whose days apart follow the real pairs
(:func:`matched_draw`).

The ratios are near / far − 1 (control: earlier / later − 1), as in
:func:`l2gen_humid.search`. The real pairs before the days limit are checked
against that function.

Outputs: ``$PAB_DATA_DIR/scrutinize/f_estimates/f_pairs.csv`` and
``f_pairs_report.txt``, and ``papers/bbp/figs/fig_f_pairs.png``.

Usage:
    python papers/bbp/Analysis/py/f_pairs.py
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

import fig_red_scan as frs
import l2gen_humid as lh
import l2gen_run as lr
import l2gen_switches as lsw

# ── constants ─────────────────────────────────────────────────────────────────

#: Limits on ``back`` (deg): near below NEAR_MAX, far above FAR_MIN; FAR_START
#: defines the "far" of the starting combinations, before the first limit.
NEAR_MAX = 20.0
FAR_START = 40.0
FAR_MIN = 50.0
#: Max |ratio − 1| of Argo bbp(700), and the tighter value kept as a column.
BBP_TOL = 0.20
BBP_TIGHT = 0.10
#: Max |ratio − 1| of the Argo mixed-layer chlorophyll.
CHL_TOL = lh.CHL_TOL
#: Max days apart.
DAYS_MAX = 30.0
#: One control pair for this many real pairs.
REAL_PER_CONTROL = 2
#: Number of days-apart strata (quantiles of the real pairs) of the matched draw.
N_STRATA = 4
#: Seed of the draw.
SEED = 20261225
#: The eight pairs already run: (wmo, near, far).
DONE = tuple(lsw.PAIRS) + tuple(lsw.LR_ONLY_PAIRS)

OUT_DIR = lr.SCRUTINIZE / "f_estimates"
CSV = OUT_DIR / "f_pairs.csv"
REPORT = OUT_DIR / "f_pairs_report.txt"
FIG = frs.DEFAULT_OUT_DIR / "fig_f_pairs.png"

#: Per-cycle columns carried into the list (R and Rrs are left out on purpose).
CYCLE_COLS = ["cycle", "t", "back", "theta_s", "theta_v", "ix", "iy", "lat", "lon",
              "bbp_argo", "chla", "matchup_id", "granule"]
#: The limits in the order they are applied: name -> test on a combination table.
LIMITS = {
    f"far at back > {FAR_MIN:.0f}": lambda c: c["back_far"] > FAR_MIN,
    f"bbp within {BBP_TOL:.0%}": lambda c: c["dbb"].abs() <= BBP_TOL,
    f"chl > 0 and within {CHL_TOL:.0%}": lambda c: ((c["chla_far"] > 0)
                                            & (c["dchl"].abs() <= CHL_TOL)),
    f"at most {DAYS_MAX:.0f} days": lambda c: c["days"] <= DAYS_MAX,
}
COLORS = {"real": "#257de0", "control": "#f47230"}


# ── combinations and limits ───────────────────────────────────────────────────

def combine(near: pd.DataFrame, far: pd.DataFrame) -> pd.DataFrame:
    """Every combination of a row of ``near`` and a row of ``far`` of one float."""
    c = near[["wmo"] + CYCLE_COLS].merge(far[["wmo"] + CYCLE_COLS], on="wmo",
                                         suffixes=("_near", "_far"))
    c["days"] = (c["t_near"] - c["t_far"]).abs().dt.total_seconds() / 86400.0
    c["dbb"] = c["bbp_argo_near"] / c["bbp_argo_far"] - 1
    c["dchl"] = c["chla_near"] / c["chla_far"] - 1
    return c


def passes(c: pd.DataFrame, skip: str | None = None) -> pd.Series:
    """True where a combination meets every limit (but the one named ``skip``)."""
    ok = pd.Series(True, index=c.index)
    for name, test in LIMITS.items():
        if name != skip:
            ok &= test(c)
    return ok


def n_near(c: pd.DataFrame) -> int:
    """Number of distinct near cycles in ``c``."""
    return len(c.drop_duplicates(["wmo", "cycle_near"]))


def limit_counts(c: pd.DataFrame) -> pd.DataFrame:
    """What each limit leaves: in sequence, on its own, and if only it is dropped.

    Counts are combinations and near cycles. "dropped" is the number left when
    every other limit applies, which shows what relaxing one limit would give.
    """
    rows = [{"limit": f"start (far > {FAR_START:.0f})", "seq_comb": len(c), "seq_near": n_near(c)}]
    seq = pd.Series(True, index=c.index)
    for name, test in LIMITS.items():
        ok = test(c)
        seq &= ok
        without = c[passes(c, skip=name)]
        rows.append({"limit": name, "seq_comb": int(seq.sum()), "seq_near": n_near(c[seq]),
                     "alone_comb_removed": int((~ok).sum()),
                     "alone_near_removed": n_near(c) - n_near(c[ok]),
                     "dropped_comb": len(without), "dropped_near": n_near(without)})
    return pd.DataFrame(rows).astype({k: "Int64" for k in (
        "alone_comb_removed", "alone_near_removed", "dropped_comb", "dropped_near")})


def n_negative_chl(c: pd.DataFrame) -> int:
    """Near cycles gained if two chlorophylls <= 0 that agree within the limit were allowed."""
    ok = pd.Series(True, index=c.index)
    for name, test in LIMITS.items():
        ok &= (c["dchl"].abs() <= CHL_TOL) if name.startswith("chl") else test(c)
    return n_near(c[ok]) - n_near(c[passes(c)])


def closest(c: pd.DataFrame) -> pd.DataFrame:
    """One pair for each near (earlier) cycle: the partner closest in time."""
    return (c.sort_values(["days", "wmo", "cycle_near", "cycle_far"])
            .drop_duplicates(["wmo", "cycle_near"])
            .sort_values(["wmo", "cycle_near"]).reset_index(drop=True))


def check_search(df: pd.DataFrame, c: pd.DataFrame) -> int:
    """Check the pairs before the days limit against :func:`l2gen_humid.search`."""
    s = lh.search(df, FAR_MIN, BBP_TOL, skip=())
    a = set(zip(s["wmo"], s["near"], s["far"]))
    k = c[passes(c, skip=list(LIMITS)[-1])]
    b = set(zip(k["wmo"], k["cycle_near"], k["cycle_far"]))
    if a != b:
        raise RuntimeError(f"differs from l2gen_humid.search: {len(a ^ b)} pairs")
    return len(a)


# ── control pairs ─────────────────────────────────────────────────────────────

def matched_draw(real_days, days, n_want: int, seed: int = SEED) -> np.ndarray:
    """Mark a random subset of ``days`` distributed like ``real_days``.

    The strata are the quantiles of ``real_days``. Each stratum gets the
    share it has in the real pairs. The subset is as large as the scarcest
    stratum allows, up to ``n_want``.
    """
    real_days, days = np.asarray(real_days, float), np.asarray(days, float)
    edges = np.unique(np.quantile(real_days, np.linspace(0, 1, N_STRATA + 1)[1:-1]))
    sr, sc = np.digitize(real_days, edges), np.digitize(days, edges)
    share = np.bincount(sr, minlength=len(edges) + 1) / len(real_days)
    have = np.bincount(sc, minlength=len(edges) + 1)
    n = min([n_want] + [h / s for h, s in zip(have, share) if s > 0])
    rng = np.random.default_rng(seed)
    out = np.zeros(len(days), bool)
    for k, s in enumerate(share):
        m = min(int(round(n * s)), have[k])
        out[rng.choice(np.flatnonzero(sc == k), m, replace=False)] = True
    return out


def control_pairs(df: pd.DataFrame, real: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """The control pairs, and the counts of how they were chosen."""
    far = df[df["back"] > FAR_MIN]
    c = combine(far, far)
    c = c[c["t_near"] < c["t_far"]]                 # each pair once, earlier cycle first
    ok = c[passes(c)]
    k = closest(ok)
    want = int(np.ceil(len(real) / REAL_PER_CONTROL))
    info = {"comb": len(c), "pass": len(ok), "available": len(k), "want": want}
    k["days_matched"] = matched_draw(real["days"], k["days"], want)
    # Enough pairs with the right days: keep the draw. Otherwise keep them all.
    info["all_kept"] = int(k["days_matched"].sum()) < want
    if not info["all_kept"]:
        k = k[k["days_matched"]].reset_index(drop=True)
    return k, info


# ── list ──────────────────────────────────────────────────────────────────────

def build(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """``(pairs, counts, info)``: the list, the limit counts and the control counts."""
    c = combine(df[df["back"] < NEAR_MAX], df[df["back"] > FAR_START])
    counts = limit_counts(c)
    n_search = check_search(df, c)
    real = closest(c[passes(c)])
    ctl, info = control_pairs(df, real)
    info.update(n_search=n_search, n_neg=n_negative_chl(c), comb_real=int(passes(c).sum()))
    p = pd.concat([real.assign(kind="real"), ctl.assign(kind="control")], ignore_index=True)
    p["bbp10"] = p["dbb"].abs() <= BBP_TIGHT
    # reuse is counted within real and within control pairs
    p["far_reused"] = p.duplicated(["kind", "wmo", "cycle_far"], keep=False)
    p["already_run"] = [(w, n, f) in DONE for w, n, f in
                        zip(p["wmo"], p["cycle_near"], p["cycle_far"])]
    p["days_matched"] = p["days_matched"].astype("boolean")   # empty for real pairs
    sides = [f"{k}_{s}" for k in CYCLE_COLS for s in ("near", "far")]
    p = p[["kind", "wmo", "cycle_near", "cycle_far", "days", "bbp10", "far_reused",
           "already_run", "days_matched", "dbb", "dchl"]
          + [k for k in sides if not k.startswith("cycle_")]]
    return p, counts, info


def cycles_of(p: pd.DataFrame) -> set:
    """Distinct (wmo, cycle) of both sides of ``p``."""
    return (set(zip(p["wmo"], p["cycle_near"])) | set(zip(p["wmo"], p["cycle_far"])))


def done_table(df: pd.DataFrame, p: pd.DataFrame) -> pd.DataFrame:
    """How the eight pairs already run fare under the limits."""
    real = p[p["kind"] == "real"].set_index(["wmo", "cycle_near"])["cycle_far"]
    rows = []
    for w, n, f in DONE:
        g = df[df["wmo"] == w]
        c = combine(g[g["cycle"] == n], g[g["cycle"] == f])
        fails = [name for name, test in LIMITS.items() if not test(c).iloc[0]]
        r = c.iloc[0]
        rows.append({"pair": f"{w}/{n}-{f}", "back_far": r.back_far, "dbb_%": 100 * r.dbb,
                     "dchl_%": 100 * r.dchl, "chl_far": r.chla_far, "days": r.days,
                     "fails": "; ".join(fails) or "-",
                     "far kept for this near": real.get((w, n), "none")})
    return pd.DataFrame(rows)


# ── report and figure ─────────────────────────────────────────────────────────

def report_text(df: pd.DataFrame, p: pd.DataFrame, counts: pd.DataFrame, info: dict) -> str:
    """All numbers of prompt 1 as text."""
    real, ctl = p[p["kind"] == "real"], p[p["kind"] == "control"]
    L = ["Limits:", counts.to_string(index=False, na_rep="-"), "",
         f"Pairs before the days limit equal l2gen_humid.search: {info['n_search']}",
         f"Real: {info['comb_real']} combinations -> {len(real)} pairs (one per near cycle)",
         f"Near cycles lost only because both chlorophylls are <= 0: {info['n_neg']}",
         f"Control: {info['comb']} far-far combinations, {info['pass']} within the limits, "
         f"{info['available']} earlier cycles; wanted {info['want']}; "
         f"{'all kept' if info['all_kept'] else 'drawn'}: {len(ctl)}; "
         f"days-matched subset {int(ctl['days_matched'].sum())}", ""]
    m = ctl[ctl["days_matched"]]
    for name, q in (("real", real), ("control", ctl), ("control, days-matched", m), ("all", p)):
        L.append(f"{name}: {len(q)} pairs, {q['wmo'].nunique()} floats, "
                 f"{len(cycles_of(q))} distinct cycles; bbp within 10 %: {int(q['bbp10'].sum())}; "
                 f"in far-reuse: {int(q['far_reused'].sum())}; "
                 f"days 16/50/84 %: {np.percentile(q['days'], [16, 50, 84]).round(1)}; "
                 f"max pairs of one float: {q['wmo'].value_counts().iloc[0]}")
    for name, q in (("control", ctl), ("days-matched", m)):
        k = ks_2samp(real["days"], q["days"])
        L.append(f"KS test of days apart, real against {name}: D={k.statistic:.2f} p={k.pvalue:.2g}")
    L += [f"control cycles used in more than one control pair: "
          f"{2 * len(ctl) - len(cycles_of(ctl))}; also in a real pair: "
          f"{len(cycles_of(ctl) & cycles_of(real))}",
          f"cycles not yet run: {len(cycles_of(p) - DONE_CYCLES)}"]
    for side in ("near", "far"):
        L.append(f"median theta_s / theta_v / iy, {side}: " + "; ".join(
            f"{n} " + " / ".join(f"{q[f'{k}_{side}'].median():.0f}"
                                 for k in ("theta_s", "theta_v", "iy"))
            for n, q in (("real", real), ("control", ctl))))
    L += [f"floats with >= 3 real pairs: {int((real['wmo'].value_counts() >= 3).sum())}; "
          f"top: {real['wmo'].value_counts().head(5).to_dict()}",
          f"south of the equator: real {int((real['lat_near'] < 0).sum())}, "
          f"control {int((ctl['lat_near'] < 0).sum())}",
          "", "The eight pairs already run:",
          done_table(df, p).round({"back_far": 1, "dbb_%": 1, "dchl_%": 1, "chl_far": 3, "days": 1}).to_string(index=False)]
    return "\n".join(L)


#: Cycles with l2gen runs on disk.
DONE_CYCLES = {(w, c) for w, n, f in DONE for c in (n, f)}


def fig_f_pairs(p: pd.DataFrame):
    """Histograms of ``back`` (near), days apart, latitude and date."""
    real, ctl = p[p["kind"] == "real"], p[p["kind"] == "control"]
    rn, cn = (mdates.date2num(q["t_near"].dt.tz_localize(None)) for q in (real, ctl))
    months = mdates.date2num(pd.date_range(
        p["t_near"].min().tz_localize(None).to_period("Q").start_time,
        p["t_near"].max().tz_localize(None) + pd.offsets.QuarterBegin(startingMonth=1),
        freq="QS"))
    panels = ((real["back_near"], None, np.arange(0, 20.1, 2), "back of the near cycle (deg)"),
              (real["days"], ctl["days"], np.arange(0, 30.1, 2.5), "Days apart"),
              (real["lat_near"], ctl["lat_near"], np.arange(-70, 80.1, 10),
               "Latitude of the near (earlier) cycle (deg)"),
              (rn, cn, months, "Date of the near (earlier) cycle"))
    with plt.rc_context(frs.RC):
        fig, axes = plt.subplots(2, 2, figsize=(10, 7.5), constrained_layout=True)
        for ax, (a, b, bins, label) in zip(axes.flat, panels):
            # nothing may fall outside the bins
            for v in (a, b):
                if v is not None and np.histogram(v, bins)[0].sum() != len(v):
                    raise RuntimeError(f"{label}: values outside the bins")
            ax.hist(a, bins, color=COLORS["real"], alpha=0.85, rwidth=0.94,
                    label=f"real pairs ({len(real)})")
            if b is not None:
                ax.hist(b, bins, histtype="step", lw=2, color=COLORS["control"],
                        label=f"control pairs ({len(ctl)})")
            ax.set_xlabel(label)
            ax.set_ylabel("Pairs")
        axes[0, 0].set_xticks(np.arange(0, 21, 4))
        ax = axes[1, 1]
        loc = mdates.AutoDateLocator(maxticks=6)
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
        axes[0, 1].legend(frameon=False)
    return fig


def main():
    """Build the list, and write the CSV, the report and the figure."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = lh.load()
    p, counts, info = build(df)
    p.to_csv(CSV, index=False)
    txt = report_text(df, p, counts, info)
    REPORT.write_text(txt + "\n")
    print(txt)
    fig = fig_f_pairs(p)
    fig.savefig(FIG, dpi=200)
    plt.close(fig)
    print(f"✓ {CSV}\n✓ {REPORT}\n✓ {FIG}")


if __name__ == "__main__":
    main()
