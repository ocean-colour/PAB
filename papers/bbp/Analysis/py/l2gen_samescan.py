"""
Find matchup pairs of one float at the same scan position but different
``back`` (``papers/bbp/prompts/atmospheric_corrections.md``, l2gen prompt 11).

In pairs 3902641/33-32 and 41-40 the near cycle is mid-swath and the far
cycle is at the low edge, so ``back`` and scan position change together.
This module searches the matchup table for two matchups of one float with

* ``back`` below :data:`NEAR_MAX` for one and above ``far_min`` for the other,
* fitted pixel columns ``iy`` within ``diy`` of each other,
* Argo bbp(700) within ``dbb`` (fractional),

at a strict tier (the prompt's limits) and at relaxed tiers. Each candidate
gets the Argo mixed-layer chlorophyll (``mld_summary.chla`` in ``pab.db``,
opened read-only) and the NASA Rrs offset (near minus far) at
:data:`REPORT_WAVES`.

``compare`` puts the four pairs with l2gen budgets side by side
(``figs/fig_atmcorr_pairs.png``).

Usage:
    python l2gen_samescan.py            # the candidate report
    python l2gen_samescan.py compare    # the l2gen pairs table and figure
"""

from __future__ import annotations

import sqlite3
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import fig_atmcorr as fa
import fig_offset as fo
import l2gen_budget as lb

# ── constants ─────────────────────────────────────────────────────────────────

#: Near-backscatter limit on ``back`` (deg), as in the prompt.
NEAR_MAX = 20.0
#: Search tiers: name -> (far_min deg, max |Δiy| pixels, max |bbp ratio − 1|).
TIERS = {"strict": (50.0, 50, 0.10),
         "far>45": (45.0, 80, 0.20),
         "far>40": (40.0, 80, 0.20)}
#: Wavelengths (nm) of the reported NASA Rrs offset.
REPORT_WAVES = (442, 555, 672)
#: Max fractional chlorophyll difference for "chl agrees".
CHL_TOL = 0.25
#: The pairs already run (reference rows): (wmo, near, far).
DONE_PAIRS = ((3902641, 33, 32), (3902641, 41, 40))


# ── data ──────────────────────────────────────────────────────────────────────

def argo_chla() -> pd.DataFrame:
    """``wmo, cycle, chla, bbp700_mld`` from ``pab.db`` (read-only)."""
    con = sqlite3.connect(f"file:{fa.frs.DEFAULT_DB}?mode=ro", uri=True)
    try:
        return pd.read_sql("SELECT p.wmo, p.cycle, m.chla, m.bbp700 AS bbp700_mld "
                           "FROM mld_summary m JOIN profiles p USING (profile_id)", con)
    finally:
        con.close()


def load() -> pd.DataFrame:
    """The matchup table with time, chlorophyll and Rrs at :data:`REPORT_WAVES`."""
    df, spec = fa.load_table()
    df = df.merge(argo_chla(), on=["wmo", "cycle"], how="left")
    df["t"] = pd.to_datetime(df["time_start"], format="ISO8601")
    # NASA Rrs of each matchup at the nearest band to each report wavelength
    pos = pd.Series(np.arange(len(spec["matchup_id"])), index=spec["matchup_id"])
    rrs = spec["rrs"][pos[df["matchup_id"]].to_numpy()]
    for w in REPORT_WAVES:
        df[f"Rrs{w}"] = rrs[:, int(np.argmin(np.abs(spec["wave"] - w)))]
    return df


# ── search ────────────────────────────────────────────────────────────────────

def pair_row(a: pd.Series, b: pd.Series) -> dict:
    """One report row for near matchup ``a`` and far matchup ``b``."""
    out = {"wmo": a.wmo, "near": a.cycle, "far": b.cycle,
           "date_near": a.t.date(), "date_far": b.t.date(),
           "days": abs((a.t - b.t).days),
           "ix": f"{a.ix}/{b.ix}", "iy": f"{a.iy}/{b.iy}", "diy": abs(a.iy - b.iy),
           "back": f"{a.back:.1f}/{b.back:.1f}",
           "theta_s": f"{a.theta_s:.1f}/{b.theta_s:.1f}",
           "theta_v": f"{a.theta_v:.1f}/{b.theta_v:.1f}",
           "R": f"{a.ratio:.2f}/{b.ratio:.2f}",
           "bbp_e4": f"{a.bbp_argo * 1e4:.2f}/{b.bbp_argo * 1e4:.2f}",
           "chl": f"{a.chla:.2f}/{b.chla:.2f}",
           "dbb": a.bbp_argo / b.bbp_argo - 1, "dchl": a.chla / b.chla - 1}
    for w in REPORT_WAVES:
        out[f"off{w}"] = (a[f"Rrs{w}"] - b[f"Rrs{w}"]) * 1e5
    return out


def search(df: pd.DataFrame, far_min: float, diy: int, dbb: float) -> pd.DataFrame:
    """All near/far pairs of one float meeting the limits, closest in time first."""
    rows = []
    for _, g in df.groupby("wmo"):
        near, far = g[g["back"] < NEAR_MAX], g[g["back"] > far_min]
        for _, a in near.iterrows():
            for _, b in far.iterrows():
                if abs(a.iy - b.iy) <= diy and abs(a.bbp_argo / b.bbp_argo - 1) <= dbb:
                    rows.append(pair_row(a, b))
    out = pd.DataFrame(rows)
    return out.sort_values("days").reset_index(drop=True) if len(out) else out


def geometry_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Matchup counts by ``iy`` range and ``back`` range."""
    return pd.crosstab(pd.cut(df["iy"], [0, 300, 500, 800, 1000, 1272]),
                       pd.cut(df["back"], [0, 20, 40, 50, 90]))


# ── report ────────────────────────────────────────────────────────────────────

COLS = ["wmo", "near", "far", "date_near", "date_far", "days", "ix", "iy", "back",
        "theta_s", "theta_v", "R", "bbp_e4", "chl", "off442", "off555", "off672"]


def report(df: pd.DataFrame | None = None) -> str:
    """The text report: geometry counts, the tiers and the reference pairs."""
    df = load() if df is None else df
    lines = ["Matchups by iy (rows) and back (columns):",
             geometry_counts(df).to_string(), ""]
    mid = df[(df["iy"] > 500) & (df["iy"] < 900)]
    lines.append("theta_s of mid-swath (500 < iy < 900) matchups by back:")
    lines.append(mid.groupby(pd.cut(mid["back"], [0, 20, 40, 45, 50, 90]),
                             observed=True)["theta_s"].describe()
                 [["count", "min", "50%", "max"]].round(1).to_string())
    fmt = {f"off{w}": "{:.0f}".format for w in REPORT_WAVES}
    for name, (fmin, diy, dbb) in TIERS.items():
        c = search(df, fmin, diy, dbb)
        lines += ["", f"Tier {name}: back < {NEAR_MAX:g} and > {fmin:g}, |Δiy| <= {diy}, "
                      f"bbp within {dbb:.0%}: {len(c)} pairs"]
        if len(c):
            c["chl_ok"] = c["dchl"].abs() <= CHL_TOL
            lines.append(c[COLS + ["chl_ok"]].to_string(formatters=fmt))
    ref = pd.DataFrame([pair_row(df[(df.wmo == w) & (df.cycle == n)].iloc[0],
                                 df[(df.wmo == w) & (df.cycle == f)].iloc[0])
                        for w, n, f in DONE_PAIRS])
    lines += ["", "Pairs already run (reference):", ref[COLS].to_string(formatters=fmt)]
    return "\n".join(lines)


# ── comparison of the l2gen pairs ────────────────────────────────────────────

#: Every pair with l2gen budgets: (wmo, near, far, label note).
ALL_PAIRS = ((3902641, 33, 32, "mid-swath vs low edge"),
             (3902641, 41, 40, "mid-swath vs low edge"),
             (1902605, 309, 221, "same iy"),
             (5905505, 206, 236, "same iy"),
             (2902882, 96, 95, "humid, mid-swath vs low edge"),
             (2902882, 113, 112, "humid, mid-swath vs low edge"))
#: Output figure.
FIG_NAME = "fig_atmcorr_pairs.png"


def pair_table(bas: list[dict]) -> str:
    """Offsets, index, red continuum and geometry of every l2gen pair."""
    lines = ["pair              back      θs        iy        offset 442/555/620/672 (1e-5)"
             "   index 413–586   red cont   offset/Rrs(far) 442"]
    for ba in bas:
        n, f = ba["cyc"][ba["near"]], ba["cyc"][ba["far"]]
        w = ba["wave"]
        i = [lb._band(w, x) for x in (442, 555, 620, 672)]
        red = np.isin(np.round(w).astype(int), fo.RED_CONT_BANDS)
        r = ba["rows"][ba["near"]], ba["rows"][ba["far"]]
        pl = ba["idx"]["offset_weighted"]
        idx = (pl["weighted"], pl["weighted_err"])
        lines.append(f"{ba['wmo']}/{ba['near']}-{ba['far']:<4d} "
                     f"{r[0]['back']:5.1f}/{r[1]['back']:<5.1f} "
                     f"{n['solz']:4.1f}/{f['solz']:<4.1f} "
                     f"{int(r[0]['iy']):4d}/{int(r[1]['iy']):<4d} "
                     + " ".join(f"{ba['offset'][k] * 1e5:6.0f}" for k in i)
                     + f"   {idx[0]:+.2f} ± {idx[1]:.2f}"
                     + f"   {ba['offset'][red].mean() * 1e5:6.1f}"
                     + f"   {ba['offset'][i[0]] / f['Rrs'][i[0]]:.2f}")
    return "\n".join(lines)


def fig_atmcorr_pairs(bas: list[dict], out=None):
    """Offset spectra of every l2gen pair: (a) in sr⁻¹, (b) over Rrs(far)."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for k, ba in enumerate(bas):
        w, off, sig = ba["wave"], ba["offset"] * 1e5, ba["sig"] * 1e5
        rf = ba["cyc"][ba["far"]]["Rrs"]
        r = ba["rows"][ba["near"]], ba["rows"][ba["far"]]
        note = {p[:3]: p[3] for p in ALL_PAIRS}
        lab = (f"{ba['wmo']}/{ba['near']}–{ba['far']} ({note[(ba['wmo'], ba['near'], ba['far'])]}; "
               f"back {r[0]['back']:.0f}/{r[1]['back']:.0f}°)")
        m = (w >= 400) & (w <= 700)
        axes[0].plot(w[m], off[m], color=f"C{k}", label=lab)
        axes[0].fill_between(w[m], (off - sig)[m], (off + sig)[m], color=f"C{k}", alpha=0.12, lw=0)
        # gas-free bands only, below the red edge of the far cycle's Rrs
        mb = m & ba["free"] & (w <= 680)
        axes[1].plot(w[mb], (ba["offset"] / rf)[mb], ".-", ms=3, color=f"C{k}")
    for ax in axes:
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_xlabel("wavelength (nm)")
    axes[0].set_ylabel(r"Rrs(near) − Rrs(far)  ($10^{-5}$ sr$^{-1}$)")
    axes[1].set_ylabel("offset / Rrs(far)")
    axes[0].set_title("(a) NASA Rrs offset at the fitted pixel (band: ±1σ Rrs_unc)", fontsize=10)
    axes[1].set_title("(b) offset / Rrs(far), gas-free bands ≤ 680 nm", fontsize=10)
    axes[1].set_ylim(-0.5, 2)
    axes[0].legend(fontsize=8, loc="upper right")
    fig.suptitle("PAB v2.1: l2gen pairs, near minus far (same float)", fontsize=11)
    fig.tight_layout()
    if out is not None:
        fig.savefig(out, dpi=150)
    return fig


# ── main ──────────────────────────────────────────────────────────────────────

def main(step: str = "candidates"):
    """``candidates``: the search report; ``compare``: the l2gen pair table and figure."""
    if step == "candidates":
        print(report())
    elif step == "compare":
        bas = [lb.budget_analysis(w, n, f) for w, n, f, _ in ALL_PAIRS]
        print(pair_table(bas))
        out = fa.DEFAULT_OUT_DIR / FIG_NAME
        plt.close(fig_atmcorr_pairs(bas, out=out))
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown step {step!r}")


if __name__ == "__main__":
    # python l2gen_samescan.py [candidates|compare]
    main(*(sys.argv[1:2] or []))
