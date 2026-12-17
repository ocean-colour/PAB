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

Usage:
    python l2gen_samescan.py            # the candidate report
"""

from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

import fig_atmcorr as fa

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


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Print the candidate report."""
    print(report())


if __name__ == "__main__":
    main()
