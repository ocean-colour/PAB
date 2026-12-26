"""
An additive, geometry-dependent offset in PACE Rrs
(``papers/bbp/prompts/additive_offset.md``, Prompts/Offset figures).

All figures use only the cached per-matchup table and observed spectra of
:func:`fig_red_scan.build_table` (2,730 matchups, 577 floats, 136 bands). No
downloads, no new fits.

Every offset is measured relative to the **far** group (``back`` > 40°),
where PACE and Argo agree best; **near** is ``back`` < 20°. ``back`` is the
angle between the pixel-to-sensor and pixel-to-sun directions
(:func:`fig_red_scan.view_angles`); ``back`` = 0 is exact backscatter.

Figure 1 (``papers/bbp/figs/fig_offset_bbp.png``): does the Rrs excess near
backscatter scale with the particle load?

* Left: near minus far, for Rrs(555) and the red continuum (mean of the 12
  gas-free bands of :data:`RED_CONT_BANDS`), against Argo bbp(700) in the bins
  of :data:`BBP_EDGES`; medians with bootstrap 16-84 % ranges, and per-float
  values. The additive (flat) and multiplicative (∝ bbp) predictions are drawn
  through the bin holding the sample's median bbp.
* Right: R = PACE / Argo bbp(700) against Argo bbp(700), near and far, with
  R = 1 + Δbb/bbp fitted to each group.

Figure 2 (``papers/bbp/figs/fig_offset_geom.png``): does the offset follow the
scan position or the sun-view geometry? For Argo bbp(700) of 4-12e-4 m^-1,
the mid-swath and high-edge medians minus the low-edge median in the same θ_s
bin, against the zone's median ``back`` (left) and ``iy`` (middle); and the
far-reference check (right): Rrs and R within the far group against ``back``.

Usage:
    python papers/bbp/Analysis/py/fig_offset.py <n>      # figure n (default 1)
"""
from __future__ import annotations

import sys

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.stats import spearmanr
from ocpy.water import absorption as water_abs   # used for the report only
from ocpy.water import scattering as water_bb

import fig_red_scan as frs   # sibling module: the table, geometry and binning

# ── defaults ──────────────────────────────────────────────────────────────────

PAB_VERSION = frs.PAB_VERSION
DEFAULT_OUT_DIR = frs.DEFAULT_OUT_DIR
RC = frs.RC

#: The red continuum: the 12 gas-free OCI bands (nm) between the O₂-γ, H₂O
#: and O₂-B bands (prompt doc, Definitions).
RED_CONT_BANDS = (618, 620, 623, 640, 663, 665, 666, 667, 668, 670, 671, 672)

#: Near and far groups (deg of ``back``): near < NEAR_MAX, far > FAR_MIN.
NEAR_MAX = 20.0
FAR_MIN = 40.0
#: The stricter split of the robustness test.
NEAR_MAX_STRICT = 15.0
FAR_MIN_STRICT = 50.0

#: Argo bbp(700) bin edges of figure 1 (m^-1), left-closed.
BBP_EDGES = np.array([3.0, 4.5, 6.5, 10.0, 16.0, 50.0]) * 1e-4

#: Minimum matchups per group for a bin to be shown, and per group for a
#: float to enter the per-float values.
N_MIN_BIN = 20
N_MIN_FLOAT = 3

N_BOOT = frs.N_BOOT
SEED = frs.SEED

#: Quantities of the left panels: column -> (label, colour).
QUANTITIES = {
    "rrs555": (r"$R_{rs}(555)$", "C2"),
    "rrs_cont": (r"red continuum $\langle R_{rs}\rangle$", "C3"),
}
GROUP_COLORS = {"near": "C3", "far": "C0"}


# ── table ─────────────────────────────────────────────────────────────────────

def red_continuum(spec: dict) -> np.ndarray:
    """Mean Rrs over :data:`RED_CONT_BANDS` per matchup (sr⁻¹).

    Raises if any band is not on the grid (to within 0.5 nm).
    """
    w = spec["wave"]
    idx = [int(np.argmin(np.abs(w - lam))) for lam in RED_CONT_BANDS]
    miss = np.abs(w[idx] - np.array(RED_CONT_BANDS))
    if miss.max() > 0.5:
        raise RuntimeError(f"red-continuum band {RED_CONT_BANDS[int(np.argmax(miss))]} "
                           "nm is not on the L2 grid")
    return spec["rrs"][:, idx].mean(axis=1)


def group_of(back, near_max: float = NEAR_MAX, far_min: float = FAR_MIN) -> np.ndarray:
    """'near', 'far' or '' for each ``back`` (deg)."""
    back = np.asarray(back, float)
    out = np.full(len(back), "", dtype=object)
    out[back < near_max] = "near"
    out[back > far_min] = "far"
    return out


def load_table() -> tuple[pd.DataFrame, dict]:
    """The cached table with ``rrs_cont`` and ``group`` added, and the spectra."""
    df, spec = frs.build_table()
    df["rrs_cont"] = red_continuum(spec)
    df["group"] = group_of(df["back"])
    return df, spec


# ── figure 1 analysis ─────────────────────────────────────────────────────────

def _boot_median(x: np.ndarray, rng, n_boot: int = N_BOOT) -> np.ndarray:
    """``n_boot`` bootstrap medians of ``x``."""
    return np.median(x[rng.integers(0, len(x), (n_boot, len(x)))], axis=1)


def excess_bins(df: pd.DataFrame, col: str, near_max: float = NEAR_MAX,
                far_min: float = FAR_MIN, edges=BBP_EDGES, n_min: int = N_MIN_BIN,
                rng=None) -> pd.DataFrame:
    """Median near minus median far of ``col`` in Argo bbp(700) bins.

    The 16-84 % range comes from bootstrap resamples drawn independently in
    each group. Bins with fewer than ``n_min`` matchups in either group are NaN.

    Returns:
        One row per bin: ``lo, hi, n_near, n_far, bbp_med`` (median Argo bbp
        of the near and far matchups together), ``exc, b16, b84``,
        ``R_near, R_far`` (median ratio of each group).
    """
    rng = rng or np.random.default_rng(SEED)
    g = group_of(df["back"], near_max, far_min)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        inb = ((df["bbp_argo"] >= lo) & (df["bbp_argo"] < hi)).to_numpy()
        a = df.loc[inb & (g == "near"), col].to_numpy(float)
        b = df.loc[inb & (g == "far"), col].to_numpy(float)
        row = {"lo": lo, "hi": hi, "n_near": len(a), "n_far": len(b),
               "bbp_med": df.loc[inb & (g != ""), "bbp_argo"].median(),
               "R_near": df.loc[inb & (g == "near"), "ratio"].median(),
               "R_far": df.loc[inb & (g == "far"), "ratio"].median(),
               "exc": np.nan, "b16": np.nan, "b84": np.nan}
        if len(a) >= n_min and len(b) >= n_min:
            row["exc"] = np.median(a) - np.median(b)
            boot = _boot_median(a, rng) - _boot_median(b, rng)
            row["b16"], row["b84"] = np.percentile(boot, [16, 84])
        rows.append(row)
    return pd.DataFrame(rows)


def per_float(df: pd.DataFrame, near_max: float = NEAR_MAX, far_min: float = FAR_MIN,
              n_min: int = N_MIN_FLOAT) -> pd.DataFrame:
    """Per-float near minus far medians, for floats with ≥ ``n_min`` in each group.

    Returns:
        One row per float: ``wmo, n_near, n_far, bbp_med`` (median Argo bbp
        over its near and far matchups) and ``exc_<col>`` for each column of
        :data:`QUANTITIES`.
    """
    g = group_of(df["back"], near_max, far_min)
    d = df.assign(group=g)
    rows = []
    for wmo, s in d.groupby("wmo"):
        a, b = s[s["group"] == "near"], s[s["group"] == "far"]
        if len(a) < n_min or len(b) < n_min:
            continue
        row = {"wmo": wmo, "n_near": len(a), "n_far": len(b),
               "bbp_med": s.loc[s["group"] != "", "bbp_argo"].median()}
        for col in QUANTITIES:
            row[f"exc_{col}"] = a[col].median() - b[col].median()
        rows.append(row)
    return pd.DataFrame(rows)


def _r_model(bbp, dbb):
    """R = 1 + Δbb / bbp."""
    return 1.0 + dbb / bbp


def fit_dbb(df: pd.DataFrame, group: str, near_max: float = NEAR_MAX,
            far_min: float = FAR_MIN, edges=BBP_EDGES, n_boot: int = N_BOOT,
            rng=None) -> dict:
    """Δbb of R = 1 + Δbb/bbp for one group, two ways.

    * ``binned``: weighted least squares of the binned median R against the
      bin's median Argo bbp, with the bootstrap 16-84 % half-range of each
      median as its error (``curve_fit``, ``absolute_sigma``).
    * ``direct``: since R − 1 = (PACE − Argo)/Argo, Δbb is the PACE minus Argo
      bbp(700) of each matchup; its median over the group's matchups in the
      binned range, with a bootstrap 16-84 % range.

    Returns:
        ``{"binned": (dbb, err), "direct": (dbb, lo, hi), "bins": table}``.
    """
    rng = rng or np.random.default_rng(SEED)
    g = group_of(df["back"], near_max, far_min)
    d = df[(g == group) & (df["bbp_argo"] >= edges[0]) & (df["bbp_argo"] < edges[-1])]
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = d[(d["bbp_argo"] >= lo) & (d["bbp_argo"] < hi)]
        r = s["ratio"].to_numpy(float)
        b16, b84 = np.percentile(_boot_median(r, rng, n_boot), [16, 84])
        rows.append({"lo": lo, "hi": hi, "n": len(s), "bbp": s["bbp_argo"].median(),
                     "R": np.median(r), "b16": b16, "b84": b84})
    bins = pd.DataFrame(rows)
    sig = 0.5 * (bins["b84"] - bins["b16"])
    p, cov = curve_fit(_r_model, bins["bbp"], bins["R"], p0=[4e-4], sigma=sig,
                       absolute_sigma=True)
    diff = (d["bbp700"] - d["bbp_argo"]).to_numpy(float)
    lo, hi = np.percentile(_boot_median(diff, rng, n_boot), [16, 84])
    return {"binned": (float(p[0]), float(np.sqrt(cov[0, 0]))),
            "direct": (float(np.median(diff)), float(lo), float(hi)),
            "bins": bins, "n": len(d)}


def shape_test(b: pd.DataFrame) -> dict:
    """Compare the flat and ∝ bbp models over the shown bins of ``b``.

    Each model has one free amplitude fitted by weighted least squares
    (errors: the bootstrap 16-84 % half-range). Also a free power law
    exc ∝ bbp^k, whose index k is 0 for additive and 1 for proportional.

    Returns:
        ``{"chi2_flat", "chi2_prop", "dof", "k", "k_err"}``.
    """
    ok = np.isfinite(b["exc"])
    x, y = b["bbp_med"][ok].to_numpy(), b["exc"][ok].to_numpy()
    s = 0.5 * (b["b84"] - b["b16"])[ok].to_numpy()
    out = {"dof": int(ok.sum()) - 1}
    for name, shape in (("flat", np.ones_like(x)), ("prop", x / np.median(x))):
        a = np.sum(y * shape / s**2) / np.sum(shape**2 / s**2)
        out[f"chi2_{name}"] = float(np.sum(((y - a * shape) / s) ** 2))
    try:
        p, cov = curve_fit(lambda xx, a, k: a * (xx / np.median(x)) ** k, x, y,
                           p0=[np.median(y), 0.0], sigma=s, absolute_sigma=True)
        out["k"], out["k_err"] = float(p[1]), float(np.sqrt(cov[1, 1]))
    except RuntimeError:
        out["k"] = out["k_err"] = np.nan
    return out


def r_models(bins: pd.DataFrame) -> dict:
    """Additive, Rrs-multiplicative and combined models of the binned R.

    * additive: R = 1 + Δbb/bbp;
    * multiplicative in Rrs: a factor g on Rrs scales the total bb, so
      bbp_PACE = g (bb_w + bbp) − bb_w and R = g + (g − 1) bb_w(700)/bbp;
    * both: R = g + (g − 1) bb_w/bbp + Δbb/bbp.

    Args:
        bins: The ``bins`` table of :func:`fit_dbb` (``bbp, R, b16, b84``).

    Returns:
        ``{model: (params, errors, chi2, dof)}``.
    """
    bbw = float(water_bb.bbw_from_l23(np.array([700.0]))[0])
    sig = 0.5 * (bins["b84"] - bins["b16"])
    models = {
        "additive": (lambda x, d: 1 + d / x, [4e-4]),
        "mult Rrs": (lambda x, g: g + (g - 1) * bbw / x, [1.5]),
        "both": (lambda x, d, g: g + (g - 1) * bbw / x + d / x, [3e-4, 1.0]),
    }
    out = {}
    for name, (fn, p0) in models.items():
        p, cov = curve_fit(fn, bins["bbp"], bins["R"], p0=p0, sigma=sig,
                           absolute_sigma=True)
        chi2 = float(np.sum(((bins["R"] - fn(bins["bbp"], *p)) / sig) ** 2))
        out[name] = (p, np.sqrt(np.diag(cov)), chi2, len(bins) - len(p))
    return out


def far_rrs_scaling(df: pd.DataFrame, edges=BBP_EDGES) -> dict:
    """Power-law index of the far group's median Rrs against median Argo bbp.

    An error proportional to Rrs would give an offset ∝ bbp^k with this k,
    so it is the k such an error predicts in figure 1.
    """
    f = df[group_of(df["back"]) == "far"]
    x, ys = [], {c: [] for c in QUANTITIES}
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = f[(f["bbp_argo"] >= lo) & (f["bbp_argo"] < hi)]
        x.append(s["bbp_argo"].median())
        for c in QUANTITIES:
            ys[c].append(s[c].median())
    return {c: float(np.polyfit(np.log(x), np.log(y), 1)[0]) for c, y in ys.items()}


def offset_bbp_analysis(df: pd.DataFrame, near_max: float = NEAR_MAX,
                        far_min: float = FAR_MIN) -> dict:
    """Everything figure 1 and its Q&A report need, for one near/far split."""
    rng = np.random.default_rng(SEED)
    g = group_of(df["back"], near_max, far_min)
    out = {"near_max": near_max, "far_min": far_min,
           "n_near": int((g == "near").sum()), "n_far": int((g == "far").sum()),
           "bins": {}, "shape": {}, "rho": {}}
    for col in QUANTITIES:
        out["bins"][col] = excess_bins(df, col, near_max, far_min, rng=rng)
        out["shape"][col] = shape_test(out["bins"][col])
    pf = per_float(df, near_max, far_min)
    out["floats"] = pf
    for col in QUANTITIES:
        r, p = spearmanr(pf["bbp_med"], pf[f"exc_{col}"])
        out["rho"][col] = (float(r), float(p))
    out["dbb"] = {grp: fit_dbb(df, grp, near_max, far_min, rng=rng)
                  for grp in ("near", "far")}
    out["r_models"] = r_models(out["dbb"]["near"]["bins"])
    out["far_k"] = far_rrs_scaling(df)
    return out


def offset_bbp_report(oa: dict) -> str:
    """Plain-text tables of :func:`offset_bbp_analysis` for the Q&A."""
    lines = [f"near: back < {oa['near_max']:g} (n={oa['n_near']}); "
             f"far: back > {oa['far_min']:g} (n={oa['n_far']})"]
    b5, bc = oa["bins"]["rrs555"], oa["bins"]["rrs_cont"]
    tab = pd.DataFrame({
        "bbp bin (1e-4)": [f"{1e4 * lo:g}-{1e4 * hi:g}" for lo, hi in zip(b5.lo, b5.hi)],
        "n near/far": [f"{a}/{b}" for a, b in zip(b5.n_near, b5.n_far)],
        "bbp med (1e-4)": (1e4 * b5.bbp_med).round(2),
        "555 exc (1e-5)": [f"{1e5 * e:.1f} ({1e5 * l:.1f},{1e5 * h:.1f})"
                           for e, l, h in zip(b5.exc, b5.b16, b5.b84)],
        "cont exc (1e-5)": [f"{1e5 * e:.2f} ({1e5 * l:.2f},{1e5 * h:.2f})"
                            for e, l, h in zip(bc.exc, bc.b16, bc.b84)],
        "R near": b5.R_near.round(2), "R far": b5.R_far.round(2)})
    lines.append(tab.to_string(index=False))
    for col in QUANTITIES:
        s = oa["shape"][col]
        lines.append(f"{col}: chi2 flat {s['chi2_flat']:.1f}, chi2 prop "
                     f"{s['chi2_prop']:.1f} (dof {s['dof']}); power-law index "
                     f"k = {s['k']:.2f} ± {s['k_err']:.2f}")
    pf = oa["floats"]
    lines.append(f"per float: {len(pf)} floats; Spearman rho(exc, bbp): " + ", ".join(
        f"{c} {r:+.2f} (p={p:.2g})" for c, (r, p) in oa["rho"].items()))
    lines.append("per-float medians (1e-5 sr^-1): " + ", ".join(
        f"{c} {1e5 * pf[f'exc_{c}'].median():.2f}" for c in QUANTITIES))
    for grp, f in oa["dbb"].items():
        lines.append(f"Δbb {grp} (n={f['n']}): binned fit {1e4 * f['binned'][0]:.2f} ± "
                     f"{1e4 * f['binned'][1]:.2f}; direct median(PACE−Argo) "
                     f"{1e4 * f['direct'][0]:.2f} ({1e4 * f['direct'][1]:.2f},"
                     f"{1e4 * f['direct'][2]:.2f})  [1e-4 m^-1]")
    for name, (p, e, chi2, dof) in oa["r_models"].items():
        lines.append(f"R near model {name}: params {np.round(p, 5).tolist()} ± "
                     f"{np.round(e, 5).tolist()}, chi2 {chi2:.1f} (dof {dof})")
    lines.append("far-group Rrs ∝ bbp^k: " + ", ".join(
        f"{c} k = {k:.2f}" for c, k in oa["far_k"].items()))
    return "\n".join(lines)


# ── figure 1 ──────────────────────────────────────────────────────────────────

#: Major ticks of the log bbp axes (m^-1) and of the log R axis.
BBP_TICKS = (3e-4, 5e-4, 1e-3, 2e-3, 5e-3)
R_TICKS = (0.3, 0.5, 1.0, 2.0, 3.0, 5.0)


def _log_ticks(ax, axis: str, ticks, fmt: str):
    """Fixed major ticks with plain labels and no minor labels on a log axis."""
    a = ax.xaxis if axis == "x" else ax.yaxis
    a.set_major_locator(mpl.ticker.FixedLocator(ticks))
    a.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: fmt.format(v)))
    a.set_minor_formatter(mpl.ticker.NullFormatter())


def fig_offset_bbp(df: pd.DataFrame | None = None, out=None):
    """Near-minus-far Rrs excess and the bbp ratio against Argo bbp(700) (figure 1).

    Left: the excess of Rrs(555) and the red continuum. Middle: R near and far
    with R = 1 + Δbb/bbp. Right: the near-group R with the additive,
    Rrs-multiplicative and combined models of :func:`r_models`.

    Args:
        df: The table of :func:`load_table`; read if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, oa)``: the Figure and :func:`offset_bbp_analysis` output.
    """
    if df is None:
        df, _ = load_table()
    oa = offset_bbp_analysis(df)
    pf = oa["floats"]
    bbp_all = df.loc[df["group"] != "", "bbp_argo"].median()
    xx = np.geomspace(BBP_EDGES[0], BBP_EDGES[-1], 200)

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(18.0, 8.0), constrained_layout=True)
        gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1])
        axl = [fig.add_subplot(gs[0, 0])]
        axl.append(fig.add_subplot(gs[1, 0], sharex=axl[0]))
        axr = fig.add_subplot(gs[:, 1])
        axm = fig.add_subplot(gs[:, 2], sharex=axr, sharey=axr)

        for ax, (col, (label, c)) in zip(axl, QUANTITIES.items()):
            b = oa["bins"][col]
            ok = np.isfinite(b["exc"])
            for e in BBP_EDGES:
                ax.axvline(e, color="0.9", lw=0.8, zorder=0)
            ax.axhline(0.0, color="0.3", ls="--", lw=1, zorder=1)
            ax.scatter(pf["bbp_med"], 1e5 * pf[f"exc_{col}"], s=18, color="0.55",
                       alpha=0.7, lw=0, zorder=2,
                       label=f"per float ({len(pf)}; ≥ {N_MIN_FLOAT} near and far)")
            ax.errorbar(b["bbp_med"][ok], 1e5 * b["exc"][ok],
                        yerr=[1e5 * (b["exc"] - b["b16"])[ok],
                              1e5 * (b["b84"] - b["exc"])[ok]],
                        color=c, marker="o", ms=6, lw=1.8, capsize=3, zorder=4,
                        label="binned median, bootstrap 16–84 %")
            # the two predictions through the bin holding the median bbp
            k = int(np.argmin(np.abs(np.log(b["bbp_med"].where(ok) / bbp_all))))
            x0, y0 = b["bbp_med"][k], 1e5 * b["exc"][k]
            ax.plot(xx, np.full_like(xx, y0), color="k", lw=1.2, ls="-",
                    zorder=3, label="additive (flat)")
            ax.plot(xx, y0 * xx / x0, color="k", lw=1.2, ls=":", zorder=3,
                    label=r"multiplicative ($\propto b_{bp}$)")
            ax.set_ylabel(f"near − far {label}\n" r"(10$^{-5}$ sr$^{-1}$)")
            lo, hi = np.nanpercentile(1e5 * pf[f"exc_{col}"], [2, 98])
            top = max(hi, np.nanmax(1e5 * b["b84"])) * 1.3
            ax.set_ylim(min(lo, 0) * 1.3, top)
        axl[0].set_xscale("log")
        axl[0].set_xlim(BBP_EDGES[0] * 0.9, BBP_EDGES[-1] * 1.1)
        for ax in axl:
            _log_ticks(ax, "x", BBP_TICKS, "{:.4g}")
        axl[0].tick_params(labelbottom=False)
        axl[1].set_xlabel(r"$b_{bp}^{\rm Argo}(700)$ (m$^{-1}$)")
        axl[0].legend(loc="upper left", frameon=False, fontsize=8.5)
        axl[0].set_title(f"near: back < {NEAR_MAX:g}° (n = {oa['n_near']}); "
                         f"far: back > {FAR_MIN:g}° (n = {oa['n_far']})", fontsize=11)

        # right: R against bbp, near and far
        axr.axhline(1.0, color="0.3", ls="--", lw=1, zorder=1)
        for e in BBP_EDGES:
            axr.axvline(e, color="0.9", lw=0.8, zorder=0)
        for grp, c in GROUP_COLORS.items():
            s = df[df["group"] == grp]
            axr.scatter(s["bbp_argo"], s["ratio"], s=5, color=c, alpha=0.15, lw=0,
                        zorder=1)
            f = oa["dbb"][grp]
            bb = f["bins"]
            axr.errorbar(bb["bbp"], bb["R"], yerr=[bb["R"] - bb["b16"], bb["b84"] - bb["R"]],
                         color=c, marker="o", ms=6, lw=0, elinewidth=1.8, capsize=3,
                         zorder=4)
            dbb, err = f["binned"]
            axr.plot(xx, _r_model(xx, dbb), color=c, lw=1.6, zorder=3,
                     label=f"{grp}: Δbb = ({1e4 * dbb:.1f} ± {1e4 * err:.1f})"
                           r" × 10$^{-4}$ m$^{-1}$")
        axr.set_xscale("log")
        axr.set_yscale("log")
        axr.set_xlim(BBP_EDGES[0] * 0.9, BBP_EDGES[-1] * 1.1)
        axr.set_ylim(0.3, 6.0)
        _log_ticks(axr, "x", BBP_TICKS, "{:.4g}")
        _log_ticks(axr, "y", R_TICKS, "{:g}")
        axr.set_xlabel(r"$b_{bp}^{\rm Argo}(700)$ (m$^{-1}$)")
        axr.set_ylabel(r"R = $b_{bp}^{\rm PACE}(700)$ / $b_{bp}^{\rm Argo}(700)$")
        axr.legend(loc="upper right", frameon=False, fontsize=10,
                   title=r"R = 1 + Δbb / $b_{bp}$", title_fontsize=10)
        axr.set_title("binned median R, bootstrap 16–84 %", fontsize=11)

        # third column (Q&A/Offset figures 5, Q10): models of the near-group R
        bbw = float(water_bb.bbw_from_l23(np.array([700.0]))[0])
        curves = {
            "additive": (lambda x, d: 1 + d / x, "C3", "-",
                         lambda p: f"Δbb = {1e4 * p[0]:.1f}" r"×10$^{-4}$"),
            "mult Rrs": (lambda x, g: g + (g - 1) * bbw / x, "C2", "--",
                         lambda p: f"g = {p[0]:.2f}"),
            "both": (lambda x, d, g: g + (g - 1) * bbw / x + d / x, "k", ":",
                     lambda p: f"Δbb = {1e4 * p[0]:.1f}" r"×10$^{-4}$" f", g = {p[1]:.2f}"),
        }
        names = {"additive": "additive: 1 + Δbb/bbp",
                 "mult Rrs": r"× g on $R_{rs}$: g + (g − 1) $b_{bw}$/bbp",
                 "both": "both"}
        axm.axhline(1.0, color="0.3", ls="--", lw=1, zorder=1)
        for e in BBP_EDGES:
            axm.axvline(e, color="0.9", lw=0.8, zorder=0)
        bb = oa["dbb"]["near"]["bins"]
        axm.errorbar(bb["bbp"], bb["R"], yerr=[bb["R"] - bb["b16"], bb["b84"] - bb["R"]],
                     color=GROUP_COLORS["near"], marker="o", ms=7, lw=0, elinewidth=1.8,
                     capsize=3, zorder=4, label="near, binned median R")
        for key, (fn, c, ls, plab) in curves.items():
            p, _, chi2, dof = oa["r_models"][key]
            axm.plot(xx, fn(xx, *p), color=c, ls=ls, lw=1.8, zorder=3,
                     label=f"{names[key]}\n  {plab(p)}; χ² = {chi2:.1f} ({dof} dof)")
        axm.set_xlabel(r"$b_{bp}^{\rm Argo}(700)$ (m$^{-1}$)")
        axm.tick_params(labelleft=False)
        axm.legend(loc="upper right", frameon=False, fontsize=9)
        axm.set_title(f"near group: additive or multiplicative? "
                      r"($b_{bw}(700)$ = " f"{1e4 * bbw:.1f}" r"×10$^{-4}$)", fontsize=11)
        fig.suptitle(f"PAB v{PAB_VERSION}: |Δt| ≤ {frs.fbb.DTIME_MAX:g} h, "
                     f"Δx < {frs.fbb.DX_MAX:g} km, {len(df)} matchups; "
                     f"bins with ≥ {N_MIN_BIN} near and far", fontsize=11)

        if out is not None:
            fig.savefig(out)
    return fig, oa


# ── figure 2: scan position or sun-view geometry ──────────────────────────────

#: Argo bbp(700) range of figure 2 (m^-1), left-closed.
GEOM_BBP = (4e-4, 12e-4)
#: θ_s bins (deg, left-closed); the last is θ_s ≥ 50°.
THETA_S_EDGES = frs.THETA_S_EDGES
#: Minimum matchups in each zone (or far-check bin) for a cell to be shown.
N_MIN_CELL = 15
#: Zones compared with the low edge, and the reference zone.
GEOM_ZONES = ("mid-swath", "high edge")
REF_ZONE = "low edge"

#: Far-reference check (Q&A/Offset figures 1, Q1): Argo bbp ranges (m^-1) and
#: ``back`` bins (deg, left-closed) within the far group; the last bin is the
#: reference.
FAR_BBP = {"3–4.5": (3e-4, 4.5e-4), "4.5–12": (4.5e-4, 12e-4)}
FAR_BACK_EDGES = (40.0, 50.0, 60.0, 90.0)
FAR_COLORS = {"3–4.5": "C1", "4.5–12": "C0"}


def _diff_boot(a: np.ndarray, b: np.ndarray, rng) -> tuple[float, float, float]:
    """median(a) − median(b) with a bootstrap 16-84 % range (independent draws)."""
    boot = _boot_median(a, rng) - _boot_median(b, rng)
    lo, hi = np.percentile(boot, [16, 84])
    return float(np.median(a) - np.median(b)), float(lo), float(hi)


def geom_cells(df: pd.DataFrame, rng=None) -> pd.DataFrame:
    """Zone-minus-low-edge medians in θ_s bins (the table behind figure 2).

    Sample: Argo bbp(700) in :data:`GEOM_BBP`. For each θ_s bin and each zone
    of :data:`GEOM_ZONES`, the zone's median Rrs(555) and red continuum minus
    the low-edge median in the same θ_s bin. Cells with fewer than
    :data:`N_MIN_CELL` matchups in either zone are NaN.

    Returns:
        One row per (θ_s bin, zone): ``ts_lo, ts_hi, zone, n, n_ref``,
        ``back, iy, bbp`` (medians of the zone), ``back_ref, iy_ref, bbp_ref``
        (the low edge), ``ts`` (median θ_s of the zone) and, per quantity,
        ``d_<col>, d_<col>_lo, d_<col>_hi``.
    """
    rng = rng or np.random.default_rng(SEED)
    d = df[(df["bbp_argo"] >= GEOM_BBP[0]) & (df["bbp_argo"] < GEOM_BBP[1])]
    zone = frs.zone_of(d["iy"])
    rows = []
    for lo, hi in zip(THETA_S_EDGES[:-1], THETA_S_EDGES[1:]):
        ints = ((d["theta_s"] >= lo) & (d["theta_s"] < hi)).to_numpy()
        ref = d[ints & (zone == REF_ZONE)]
        for z in GEOM_ZONES:
            s = d[ints & (zone == z)]
            row = {"ts_lo": lo, "ts_hi": hi, "zone": z, "n": len(s), "n_ref": len(ref),
                   "back": s["back"].median(), "iy": s["iy"].median(),
                   "bbp": s["bbp_argo"].median(), "ts": s["theta_s"].median(),
                   "back_ref": ref["back"].median(), "iy_ref": ref["iy"].median(),
                   "bbp_ref": ref["bbp_argo"].median()}
            for col in QUANTITIES:
                v = (np.nan,) * 3
                if len(s) >= N_MIN_CELL and len(ref) >= N_MIN_CELL:
                    v = _diff_boot(s[col].to_numpy(float), ref[col].to_numpy(float), rng)
                row[f"d_{col}"], row[f"d_{col}_lo"], row[f"d_{col}_hi"] = v
            rows.append(row)
    return pd.DataFrame(rows)


def far_check(df: pd.DataFrame, rng=None) -> pd.DataFrame:
    """Rrs and R within the far group against ``back`` (the far-reference check).

    For each Argo bbp range of :data:`FAR_BBP` and each ``back`` bin of
    :data:`FAR_BACK_EDGES`: the median Rrs(555) and red continuum minus those
    of the last (reference) bin, and the median R, each with a bootstrap
    16-84 % range. Bins with fewer than :data:`N_MIN_CELL` are NaN.

    Returns:
        One row per (bbp range, back bin): ``bbp_range, lo, hi, n, back, bbp,
        ts`` (medians), ``R, R_lo, R_hi`` and ``d_<col>, d_<col>_lo, d_<col>_hi``.
    """
    rng = rng or np.random.default_rng(SEED)
    rows = []
    for name, (b0, b1) in FAR_BBP.items():
        f = df[(df["back"] >= FAR_BACK_EDGES[0]) & (df["bbp_argo"] >= b0)
               & (df["bbp_argo"] < b1)]
        ref = f[f["back"] >= FAR_BACK_EDGES[-2]]
        for lo, hi in zip(FAR_BACK_EDGES[:-1], FAR_BACK_EDGES[1:]):
            s = f[(f["back"] >= lo) & (f["back"] < hi)]
            row = {"bbp_range": name, "lo": lo, "hi": hi, "n": len(s),
                   "back": s["back"].median(), "bbp": s["bbp_argo"].median(),
                   "ts": s["theta_s"].median(),
                   "R": np.nan, "R_lo": np.nan, "R_hi": np.nan}
            ok = len(s) >= N_MIN_CELL and len(ref) >= N_MIN_CELL
            if ok:
                r = s["ratio"].to_numpy(float)
                row["R"] = float(np.median(r))
                row["R_lo"], row["R_hi"] = np.percentile(_boot_median(r, rng), [16, 84])
            for col in QUANTITIES:
                v = (np.nan,) * 3
                if ok:
                    v = _diff_boot(s[col].to_numpy(float), ref[col].to_numpy(float), rng)
                row[f"d_{col}"], row[f"d_{col}_lo"], row[f"d_{col}_hi"] = v
            rows.append(row)
    return pd.DataFrame(rows)


def single_valued(cells: pd.DataFrame, col: str) -> pd.DataFrame:
    """High-edge offsets against the mid-swath curve at the same ``back``.

    The mid-swath cells, sorted by ``back``, are linearly interpolated at each
    high-edge cell's ``back`` (only inside the mid-swath ``back`` range). A
    single-valued function of ``back`` gives residuals consistent with zero.

    Returns:
        One row per high-edge cell inside the range: ``ts_lo, back, high,
        mid_interp, resid, sigma`` (the high cell's half 16-84 % range and the
        two bracketing mid cells' combined in quadrature), all in sr⁻¹.
    """
    m = cells[(cells["zone"] == "mid-swath") & np.isfinite(cells[f"d_{col}"])]
    m = m.sort_values("back")
    h = cells[(cells["zone"] == "high edge") & np.isfinite(cells[f"d_{col}"])]
    half = lambda t: 0.5 * (t[f"d_{col}_hi"] - t[f"d_{col}_lo"])
    rows = []
    for _, r in h.iterrows():
        if not (m["back"].min() <= r["back"] <= m["back"].max()):
            continue
        y = np.interp(r["back"], m["back"], m[f"d_{col}"])
        sm = np.interp(r["back"], m["back"], half(m))
        rows.append({"ts_lo": r["ts_lo"], "back": r["back"], "high": r[f"d_{col}"],
                     "mid_interp": y, "resid": r[f"d_{col}"] - y,
                     "sigma": float(np.hypot(sm, 0.5 * (r[f"d_{col}_hi"] - r[f"d_{col}_lo"])))})
    return pd.DataFrame(rows)


def geom_report(cells: pd.DataFrame, far: pd.DataFrame) -> str:
    """Plain-text tables of figure 2 for the Q&A (Rrs in 1e-5 sr^-1, bbp in 1e-4 m^-1)."""
    c = cells.copy()
    c["θs"] = [f"{lo:g}–{hi:g}" for lo, hi in zip(c.ts_lo, c.ts_hi)]
    for col in QUANTITIES:
        c[col] = [f"{1e5 * v:.1f} ({1e5 * l:.1f},{1e5 * h:.1f})" if np.isfinite(v) else "--"
                  for v, l, h in zip(c[f"d_{col}"], c[f"d_{col}_lo"], c[f"d_{col}_hi"])]
    c["n / n_low"] = [f"{a}/{b}" for a, b in zip(c.n, c.n_ref)]
    c["back / low"] = [f"{a:.1f}/{b:.1f}" for a, b in zip(c.back, c.back_ref)]
    c["iy / low"] = [f"{a:.0f}/{b:.0f}" for a, b in zip(c.iy, c.iy_ref)]
    c["bbp / low"] = [f"{1e4 * a:.2f}/{1e4 * b:.2f}" for a, b in zip(c.bbp, c.bbp_ref)]
    lines = ["zone minus low edge, by θ_s bin:",
             c[["θs", "zone", "n / n_low", "back / low", "iy / low", "bbp / low",
                *QUANTITIES]].to_string(index=False)]
    for col in QUANTITIES:
        sv = single_valued(cells, col)
        lines.append(f"\nsingle-valued test, {col}: high-edge cell minus mid-swath "
                     "curve at the same back")
        if len(sv):
            t = sv.assign(**{k: 1e5 * sv[k] for k in ("high", "mid_interp", "resid", "sigma")})
            t["resid/sigma"] = sv["resid"] / sv["sigma"]
            lines.append(t.round(2).to_string(index=False))
        else:
            lines.append("  (no high-edge cell inside the mid-swath back range)")
    f = far.copy()
    f["back bin"] = [f"{lo:g}–{hi:g}" for lo, hi in zip(f.lo, f.hi)]
    f["R"] = [f"{v:.2f} ({l:.2f},{h:.2f})" if np.isfinite(v) else "--"
              for v, l, h in zip(far.R, far.R_lo, far.R_hi)]
    for col in QUANTITIES:
        f[col] = [f"{1e5 * v:.1f} ({1e5 * l:.1f},{1e5 * h:.1f})" if np.isfinite(v) else "--"
                  for v, l, h in zip(far[f"d_{col}"], far[f"d_{col}_lo"], far[f"d_{col}_hi"])]
    f["bbp"] = (1e4 * far["bbp"]).round(2)
    lines += ["\nfar-reference check: minus the back ≥ 60° bin",
              f[["bbp_range", "back bin", "n", "bbp", "ts", "R", *QUANTITIES]]
              .round(1).to_string(index=False)]
    return "\n".join(lines)


def fig_offset_geom(df: pd.DataFrame | None = None, out=None):
    """Zone-minus-low-edge offsets against ``back`` and ``iy`` (figure 2).

    Left column: mid-swath and high-edge minus low-edge medians (θ_s bins) for
    Rrs(555) (top) and the red continuum (bottom), against the zone's median
    ``back``. Middle column: the same against the zone's median ``iy``. Right
    column: the far-reference check (:func:`far_check`): Rrs(555) and red
    continuum minus the ``back`` ≥ 60° bin, and R, within the far group.

    Args:
        df: The table of :func:`load_table`; read if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, cells, far)``.
    """
    if df is None:
        df, _ = load_table()
    rng = np.random.default_rng(SEED)
    cells = geom_cells(df, rng=rng)
    far = far_check(df, rng=rng)
    zcol = frs.ZONE_COLORS

    def _err(ax, x, t, col, color, label, marker="o", annotate=True):
        ok = np.isfinite(t[f"d_{col}"])
        y = 1e5 * t[f"d_{col}"][ok]
        ax.errorbar(x[ok], y, yerr=[y - 1e5 * t[f"d_{col}_lo"][ok],
                                    1e5 * t[f"d_{col}_hi"][ok] - y],
                    color=color, marker=marker, ms=6, ls="none", elinewidth=1.2,
                    capsize=3, label=label, zorder=3)
        if annotate:   # label each cell with its θ_s bin
            for xx, yy, lo in zip(x[ok], y, t["ts_lo"][ok]):
                ax.annotate(f"{lo:g}", (xx, yy), xytext=(5, 4), textcoords="offset points",
                            fontsize=7.5, color=color)

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(15.0, 8.5), constrained_layout=True)
        gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 0.9])
        gl = gs[0, 0].subgridspec(2, 1)
        gm = gs[0, 1].subgridspec(2, 1)
        gr = gs[0, 2].subgridspec(3, 1)
        axb = [fig.add_subplot(gl[0])]
        axb.append(fig.add_subplot(gl[1], sharex=axb[0]))
        axi = [fig.add_subplot(gm[0], sharey=axb[0])]
        axi.append(fig.add_subplot(gm[1], sharex=axi[0], sharey=axb[1]))
        axf = [fig.add_subplot(gr[0])]
        axf += [fig.add_subplot(gr[k], sharex=axf[0]) for k in (1, 2)]

        for k, (col, (label, _)) in enumerate(QUANTITIES.items()):
            for ax in (axb[k], axi[k]):
                ax.axhline(0.0, color="0.3", ls="--", lw=1, zorder=1)
            for z in GEOM_ZONES:
                t = cells[cells["zone"] == z]
                _err(axb[k], t["back"].to_numpy(), t, col, zcol[z], f"{z} − low edge")
                _err(axi[k], t["iy"].to_numpy(), t, col, zcol[z], f"{z} − low edge")
            # the low edge's own back and iy, for orientation
            ref = cells.drop_duplicates("ts_lo")
            for ax, x in ((axb[k], ref["back_ref"]), (axi[k], ref["iy_ref"])):
                ax.plot(x, np.zeros(len(x)), "s", color=zcol[REF_ZONE], ms=6, mfc="none",
                        zorder=2, label="low edge (reference)")
            axb[k].set_ylabel(f"zone − low edge {label}\n" r"(10$^{-5}$ sr$^{-1}$)")
        axb[0].tick_params(labelbottom=False)
        axi[0].tick_params(labelbottom=False)
        axb[1].set_xlabel("median back of the zone (deg)")
        axi[1].set_xlabel(r"median cross-track pixel $i_y$ of the zone")
        axb[1].set_xlim(0, 70)
        axi[1].set_xlim(0, frs.IY_MAX)
        axb[0].legend(loc="upper right", frameon=False, fontsize=8.5)
        axb[0].set_title("against sun–view geometry", fontsize=11)
        axi[0].set_title("against scan position", fontsize=11)

        # far-reference check
        for name, c in FAR_COLORS.items():
            t = far[far["bbp_range"] == name]
            ok = np.isfinite(t["R"])
            x = t["back"].to_numpy()
            for k, col in enumerate(QUANTITIES):
                _err(axf[k], x, t.assign(ts_lo=t["lo"]), col, c,
                     rf"$b_{{bp}}$ {name} × 10$^{{-4}}$", annotate=False)
            axf[2].errorbar(x[ok], t["R"][ok], yerr=[(t["R"] - t["R_lo"])[ok],
                                                     (t["R_hi"] - t["R"])[ok]],
                            color=c, marker="o", ms=6, lw=1.2, capsize=3, zorder=3)
        for k, (col, (label, _)) in enumerate(QUANTITIES.items()):
            axf[k].axhline(0.0, color="0.3", ls="--", lw=1, zorder=1)
            axf[k].set_ylabel(f"{label} − (back ≥ 60°)\n" r"(10$^{-5}$ sr$^{-1}$)",
                              fontsize=10)
        axf[2].axhline(1.0, color="0.3", ls="--", lw=1, zorder=1)
        axf[2].set_ylabel(r"R (far group)", fontsize=10)
        for ax in axf[:2]:
            ax.tick_params(labelbottom=False)
        axf[2].set_xlabel("median back (deg), far group only")
        axf[0].legend(loc="upper right", frameon=False, fontsize=8.5)
        axf[0].set_title("far-reference check", fontsize=11)

        fig.suptitle(f"PAB v{PAB_VERSION}: zones and θ_s bins (labels: θ_s bin start, deg) "
                     r"for $b_{bp}^{\rm Argo}(700)$ = "
                     f"{1e4 * GEOM_BBP[0]:g}–{1e4 * GEOM_BBP[1]:g}"
                     r" × 10$^{-4}$ m$^{-1}$; median, bootstrap 16–84 %, "
                     f"cells with n ≥ {N_MIN_CELL}", fontsize=11)
        if out is not None:
            fig.savefig(out)
    return fig, cells, far


# ── figure 3: the spectrum of the offset ──────────────────────────────────────

#: ``back`` bins of figure 3 (deg, left-closed); "0–20" is the reference
#: offset of the reference curves and the power-law fits.
SPEC_BINS = {"0–10": (0, 10), "10–20": (10, 20), "20–30": (20, 30),
             "30–40": (30, 40), "0–20": (0, 20)}
SPEC_COLORS = {"0–10": "C3", "10–20": "C1", "20–30": "C2", "30–40": "C0",
               "0–20": "k"}
#: Bins of the bottom panel, and the one each is normalized to.
SHAPE_BINS = ("0–10", "10–20", "20–30", "30–40")
NORM_BIN = "10–20"
#: Wavelength ranges (nm, inclusive) of the power-law fits, and the band the
#: reference curves are scaled at.
FIT_RANGES = {"413–586": (413.0, 586.0), "413–672": (413.0, 672.0)}
SCALE_WAVE = 442.0
#: Bands with 1 − T below this for O₂, H₂O and O₄ (at the sample's median air
#: mass) count as gas-free (fig_red_scan's continuum test; O₃ is smooth and
#: kept).
GAS_FREE_THRESH = frs.CONT_THRESH

#: Flat-Δbb reference curve (Q&A/Offset figures 3, Q9). Above/below-surface
#: conversion rrs = Rrs / (0.52 + 1.7 Rrs) (Lee et al. 2002) and the Gordon
#: et al. (1988) quadratic rrs = g0 u + g1 u², u = bb / (a + bb).
RRS_A, RRS_B = 0.52, 1.7
GORDON_G0, GORDON_G1 = 0.0949, 0.0794
#: Spectral slope of bbp used to carry Argo bbp(700) to other bands.
BBP_ETA = 1.0
FLAT_COLOR = "C5"
CHECK_COLOR = "0.45"


# ── flat-Δbb model ────────────────────────────────────────────────────────────

def _Rrs_to_u(Rrs):
    """u = bb / (a + bb) from above-water Rrs (Lee 2002 + Gordon 1988)."""
    rrs = Rrs / (RRS_A + RRS_B * Rrs)
    return (-GORDON_G0 + np.sqrt(GORDON_G0**2 + 4 * GORDON_G1 * rrs)) / (2 * GORDON_G1)


def _u_to_Rrs(u):
    """Above-water Rrs from u (inverse of :func:`_Rrs_to_u`)."""
    rrs = GORDON_G0 * u + GORDON_G1 * u**2
    return RRS_A * rrs / (1 - RRS_B * rrs)


def reference_iops(wave: np.ndarray, Rrs_ref: np.ndarray, bbp700: float) -> dict:
    """Total a and bb that reproduce ``Rrs_ref`` with the Gordon model.

    bb = bb_w (``ocpy.water.scattering.bbw_from_l23``) + bbp700 (700/λ)^η with
    η = :data:`BBP_ETA`; then a = bb (1 − u)/u. So a includes everything in
    the water, not only pure water.
    """
    bb = water_bb.bbw_from_l23(wave) + bbp700 * (700.0 / wave) ** BBP_ETA
    u = _Rrs_to_u(Rrs_ref)
    return {"bb": bb, "a": bb * (1 - u) / u, "u": u}


def implied_dbb(wave, Rrs_ref, offset, bbp700) -> np.ndarray:
    """The extra bb (m⁻¹) at each band that turns ``Rrs_ref`` into ``Rrs_ref + offset``.

    Holds a fixed at :func:`reference_iops`; exact within the Gordon model.
    A wavelength-independent result means a flat Δbb explains the offset.
    """
    iop = reference_iops(wave, Rrs_ref, bbp700)
    u2 = _Rrs_to_u(Rrs_ref + offset)
    return iop["a"] * u2 / (1 - u2) - iop["bb"]


def flat_dbb_offset(wave, Rrs_ref, bbp700, dbb: float) -> np.ndarray:
    """Rrs change (sr⁻¹) from adding a wavelength-independent ``dbb`` (m⁻¹)."""
    iop = reference_iops(wave, Rrs_ref, bbp700)
    bb2 = iop["bb"] + dbb
    return _u_to_Rrs(bb2 / (iop["a"] + bb2)) - Rrs_ref


def gas_free(df: pd.DataFrame, wave: np.ndarray) -> np.ndarray:
    """Boolean mask of the gas-free bands of ``wave`` (see :data:`GAS_FREE_THRESH`)."""
    m = float(np.median(df["airmass"]))
    ab = frs.absorption_on_grid(frs.gas_absorption(frs.load_gas_table(), m), wave)
    return np.all([ab[g] < GAS_FREE_THRESH for g in frs.CONT_GASES], axis=0)


def float_offsets(df: pd.DataFrame, spec: dict, lo: float, hi: float,
                  far_min: float = FAR_MIN, n_min: int = N_MIN_FLOAT,
                  sel=None) -> dict:
    """Per-float median spectrum at ``lo`` ≤ back < ``hi`` minus at back > far_min.

    Args:
        sel: Optional boolean mask restricting the matchups.

    Returns:
        ``{"diff": n_float x n_band, "far": n_float x n_band (the far median),
        "back": per-float median back in the bin, "wmo": ..., "bbp": ...}``.
    """
    sel = np.ones(len(df), bool) if sel is None else np.asarray(sel)
    rrs = spec["rrs"]
    out = {"diff": [], "far": [], "back": [], "wmo": [], "bbp": []}
    back = df["back"].to_numpy()
    for wmo, idx in df[sel].groupby("wmo").groups.items():
        idx = np.asarray(idx)
        b = back[idx]
        inb, far = idx[(b >= lo) & (b < hi)], idx[b > far_min]
        if len(inb) < n_min or len(far) < n_min:
            continue
        f = np.median(rrs[far], axis=0)
        out["diff"].append(np.median(rrs[inb], axis=0) - f)
        out["far"].append(f)
        out["back"].append(np.median(back[inb]))
        out["wmo"].append(wmo)
        out["bbp"].append(df.loc[np.concatenate([inb, far]), "bbp_argo"].median())
    return {k: np.array(v) for k, v in out.items()}


def _boot_rows(x: np.ndarray, rng, n_boot: int = N_BOOT) -> np.ndarray:
    """Bootstrap (over rows) medians of an ``n x m`` array: ``n_boot x m``."""
    return np.nanmedian(x[rng.integers(0, len(x), (n_boot, len(x)))], axis=1)


def power_law(wave: np.ndarray, y: np.ndarray, sig: np.ndarray, mask: np.ndarray) -> dict:
    """Power-law index of ``y`` ∝ λ^n over ``mask``, two ways.

    * ``loglog``: unweighted least squares of log y on log λ, positive
      values only (``n_neg`` bands dropped); NaN with fewer than two.
    * ``weighted``: ``curve_fit`` of A (λ/500)^n in linear space with errors
      ``sig`` (absolute), keeping negative values.
    """
    m = mask & np.isfinite(y)
    pos = m & (y > 0)
    # no slope if (nearly) every band is negative
    n_ll = np.polyfit(np.log(wave[pos]), np.log(y[pos]), 1)[0] if pos.sum() > 1 else np.nan
    p, cov = curve_fit(lambda w, a, n: a * (w / 500.0) ** n, wave[m], y[m],
                       p0=[np.median(y[m]), -4.0], sigma=sig[m], absolute_sigma=True)
    return {"loglog": float(n_ll), "weighted": float(p[1]),
            "weighted_err": float(np.sqrt(cov[1, 1])), "n_band": int(m.sum()),
            "n_neg": int((m & ~pos).sum())}


def spec_analysis(df: pd.DataFrame, spec: dict) -> dict:
    """Everything figure 3 and its Q&A report need.

    Returns:
        A dict with ``wave``, ``free`` (gas-free mask); per bin of
        :data:`SPEC_BINS`: ``med[bin]``, ``lo[bin]``, ``hi[bin]`` (median over
        floats of the offset spectrum and bootstrap 16-84 %), ``n[bin]``,
        ``back[bin]`` (median over floats of their median back); ``far``
        (median over the 0–20 floats of their far spectrum); ``fits``
        (``{range: power_law dict}`` for the 0–20 offset); ``shape``
        (``{quantity: {bin: (value, lo, hi)}}`` normalized to
        :data:`NORM_BIN`); and ``check`` (the prompt's mid-swath minus low
        edge per-float offset with its fits).
    """
    rng = np.random.default_rng(SEED)
    wave = spec["wave"]
    free = gas_free(df, wave)
    cont = np.isin(wave, RED_CONT_BANDS)
    i442, i555 = (int(np.argmin(np.abs(wave - lam))) for lam in (442, 555))
    out = {"wave": wave, "free": free, "med": {}, "lo": {}, "hi": {}, "n": {},
           "back": {}, "boot": {}}
    for name, (lo, hi) in SPEC_BINS.items():
        fo = float_offsets(df, spec, lo, hi)
        out["n"][name] = len(fo["diff"])
        out["back"][name] = float(np.median(fo["back"])) if len(fo["back"]) else np.nan
        if len(fo["diff"]) == 0:
            continue
        out["med"][name] = np.median(fo["diff"], axis=0)
        bt = _boot_rows(fo["diff"], rng)
        out["boot"][name] = bt
        out["lo"][name], out["hi"][name] = np.percentile(bt, [16, 84], axis=0)
        if name == "0–20":
            out["far"] = np.median(fo["far"], axis=0)
            out["floats_020"] = fo

    # power laws of the 0–20 offset
    y = out["med"]["0–20"]
    sig = 0.5 * (out["hi"]["0–20"] - out["lo"]["0–20"])
    out["fits"] = {k: power_law(wave, y, sig, free & (wave >= a) & (wave <= b))
                   for k, (a, b) in FIT_RANGES.items()}

    # shape: each quantity per bin over its NORM_BIN value (bootstrap ratio)
    def q(arr):
        return {"442": arr[..., i442], "555": arr[..., i555],
                "red continuum": arr[..., cont].mean(axis=-1)}
    out["shape"] = {k: {} for k in q(y)}
    ref_b = q(out["boot"][NORM_BIN])
    ref_m = q(out["med"][NORM_BIN])
    for name in SHAPE_BINS:
        if name not in out["med"]:
            continue
        mb, bb = q(out["med"][name]), q(out["boot"][name])
        for k in mb:
            r = bb[k] / ref_b[k]
            out["shape"][k][name] = (float(mb[k] / ref_m[k]),
                                     *np.percentile(r, [16, 84]).astype(float))
    out["abs"] = {name: {k: float(v) for k, v in q(out["med"][name]).items()}
                  for name in out["med"]}

    # the prompt's check: mid-swath minus low edge per float, oligotrophic
    # sample (fig_red_scan.zone_spectra), as absolute differences
    d = frs.oligo(df)
    zone = frs.zone_of(d["iy"])
    per, refs, bbps = [], [], []
    for _, s in d.assign(zone=zone).groupby("wmo"):
        mid, low = s.index[s["zone"] == "mid-swath"], s.index[s["zone"] == "low edge"]
        if len(mid) >= frs.N_PER_FLOAT_ZONE and len(low) >= frs.N_PER_FLOAT_ZONE:
            ref = np.median(spec["rrs"][low], axis=0)
            per.append(np.median(spec["rrs"][mid], axis=0) - ref)
            refs.append(ref)
            bbps.append(d.loc[np.concatenate([mid, low]), "bbp_argo"].median())
    per = np.array(per)
    cm = np.median(per, axis=0)
    clo, chi = np.percentile(_boot_rows(per, rng), [16, 84], axis=0)
    out["check"] = {"n": len(per), "med": cm, "lo": clo, "hi": chi,
                    "ref": np.median(np.array(refs), axis=0),
                    "bbp": float(np.median(bbps)),
                    "fits": {k: power_law(wave, cm, 0.5 * (chi - clo),
                                          free & (wave >= a) & (wave <= b))
                             for k, (a, b) in FIT_RANGES.items()}}

    # flat-Δbb test (Q9): the Δbb each offset implies at every band, and the
    # Rrs offset of a flat Δbb matched to the 0–20° offset at 442 nm
    i0 = int(np.argmin(np.abs(wave - SCALE_WAVE)))
    out["bbp_020"] = float(np.median(out["floats_020"]["bbp"]))
    out["dbb"] = {}
    for key, ref, bbp, med, lo, hi in (
            ("0–20", out["far"], out["bbp_020"], y, out["lo"]["0–20"], out["hi"]["0–20"]),
            ("mid − low", out["check"]["ref"], out["check"]["bbp"], cm, clo, chi)):
        out["dbb"][key] = {"med": implied_dbb(wave, ref, med, bbp),
                           "lo": implied_dbb(wave, ref, lo, bbp),
                           "hi": implied_dbb(wave, ref, hi, bbp),
                           "bbp": bbp, "a": reference_iops(wave, ref, bbp)["a"]}
    out["dbb_442"] = float(out["dbb"]["0–20"]["med"][i0])
    out["flat"] = flat_dbb_offset(wave, out["far"], out["bbp_020"], out["dbb_442"])
    return out


def spec_report(sa: dict) -> str:
    """Plain-text tables of :func:`spec_analysis` for the Q&A (Rrs in 1e-5 sr^-1)."""
    w = sa["wave"]
    lines = ["floats per bin (≥ 3 in the bin and ≥ 3 at back > 40), median back:"]
    lines += [f"  {k}: {sa['n'][k]} floats, back {sa['back'][k]:.1f}" for k in SPEC_BINS]
    lines.append(f"gas-free bands: {int(sa['free'].sum())} of {len(w)}; excluded in "
                 f"413-672: {w[~sa['free'] & (w >= 413) & (w <= 672)].astype(int).tolist()}")
    rows = []
    for lam in (413, 442, 490, 530, 555, 586, 620, 640, 672):
        i = int(np.argmin(np.abs(w - lam)))
        row = {"λ": int(w[i]), "far Rrs": 1e5 * sa["far"][i]}
        for k in SPEC_BINS:
            if k in sa["med"]:
                row[k] = (f"{1e5 * sa['med'][k][i]:.1f} "
                          f"({1e5 * sa['lo'][k][i]:.1f},{1e5 * sa['hi'][k][i]:.1f})")
        rows.append(row)
    lines.append(pd.DataFrame(rows).round(1).to_string(index=False))
    for lab, fits in (("0–20 offset", sa["fits"]),
                      (f"check: mid − low edge ({sa['check']['n']} floats)",
                       sa["check"]["fits"])):
        lines.append(f"power law, {lab}: " + "; ".join(
            f"{k}: log-log {f['loglog']:.2f}, weighted {f['weighted']:.2f} ± "
            f"{f['weighted_err']:.2f} ({f['n_band']} bands, {f['n_neg']} ≤ 0)"
            for k, f in fits.items()))
    lines.append(f"shape, normalized to {NORM_BIN}: value (16-84)")
    for k, d in sa["shape"].items():
        lines.append(f"  {k}: " + ", ".join(f"{b} {v:.2f} ({l:.2f},{h:.2f})"
                                            for b, (v, l, h) in d.items()))
    lines.append("absolute (1e-5): " + "; ".join(
        f"{b}: " + ", ".join(f"{k} {1e5 * v:.1f}" for k, v in d.items())
        for b, d in sa["abs"].items()))
    # ratios to the reference curves at a few bands, 0–20 offset
    y = sa["med"]["0–20"]
    i0 = int(np.argmin(np.abs(w - SCALE_WAVE)))
    refs = {"λ^-4": (w / w[i0]) ** -4, "λ^-1": (w / w[i0]) ** -1,
            "const": np.ones_like(w), "far Rrs": sa["far"] / sa["far"][i0]}
    lines.append("0–20 offset / reference curve (scaled at 442):")
    for lam in (490, 555, 586, 620, 640, 672):
        i = int(np.argmin(np.abs(w - lam)))
        lines.append(f"  {int(w[i])}: " + ", ".join(
            f"{k} {y[i] / (y[i0] * r[i]):.2f}" for k, r in refs.items())
            + f", flat Δbb {y[i] / sa['flat'][i]:.2f}")
    lines.append(f"flat Δbb matched at 442: {1e4 * sa['dbb_442']:.2f}e-4 m^-1; "
                 f"bbp(700) of the reference: 0–20 {1e4 * sa['bbp_020']:.2f}e-4, "
                 f"mid − low {1e4 * sa['check']['bbp']:.2f}e-4")
    lines.append("implied Δbb (1e-4 m^-1) and the reference a (m^-1), a_w (IOCCG):")
    aw = water_abs.a_water(w, data="IOCCG")
    for lam in (413, 442, 490, 530, 555, 586, 620, 640, 663, 672):
        i = int(np.argmin(np.abs(w - lam)))
        lines.append(f"  {int(w[i])}: " + "; ".join(
            f"{k} {1e4 * d['med'][i]:.2f} ({1e4 * d['lo'][i]:.2f},{1e4 * d['hi'][i]:.2f}) "
            f"a={d['a'][i]:.4f}" for k, d in sa["dbb"].items()) + f"; a_w={aw[i]:.4f}")
    return "\n".join(lines)


def fig_offset_spec(df: pd.DataFrame | None = None, spec: dict | None = None,
                    out=None):
    """The spectrum of the offset and how it changes with ``back`` (figure 3).

    Top: per-float median spectrum in each ``back`` bin minus the float's
    median at ``back`` > 40°, median over floats (log y; non-positive values
    are not drawn), with λ⁻⁴, λ⁻¹, constant and far-Rrs reference curves
    scaled to the 0–20° offset at 442 nm, the Rrs change of a flat Δbb matched
    there (:func:`flat_dbb_offset`), and the mid-swath minus low-edge offset
    of the oligotrophic floats (Q&A/Offset figures 3, Q8). Middle: the Δbb
    each offset implies at every band (:func:`implied_dbb`). Bottom: the
    offset at 442 nm,
    555 nm and the red continuum per ``back`` bin, normalized to the 10–20°
    bin.

    Returns:
        ``(fig, sa)``: the Figure and :func:`spec_analysis` output.
    """
    if df is None or spec is None:
        df, spec = load_table()
    sa = spec_analysis(df, spec)
    w = sa["wave"]
    i0 = int(np.argmin(np.abs(w - SCALE_WAVE)))
    y0 = sa["med"]["0–20"][i0]

    with mpl.rc_context(RC):
        fig, (ax, axd, axs) = plt.subplots(3, 1, figsize=(8.5, 13.5),
                                           constrained_layout=True,
                                           gridspec_kw={"height_ratios": [1.5, 0.9, 0.9]})
        for name in SPEC_BINS:
            if name not in sa["med"]:
                continue
            c = SPEC_COLORS[name]
            x, y = frs._gapped(w, sa["med"][name])
            _, lo = frs._gapped(w, sa["lo"][name])
            _, hi = frs._gapped(w, sa["hi"][name])
            y = np.where(y > 0, y, np.nan)
            if name == "0–20":
                ax.fill_between(x, np.where(lo > 0, lo, 1e-7), hi, color=c,
                                alpha=0.12, lw=0)
            ax.plot(x, y, color=c, lw=2.2 if name == "0–20" else 1.3,
                    ls="-" if name != "0–20" else "--",
                    label=f"back {name}° ({sa['n'][name]} floats)")
        refs = {r"$\lambda^{-4}$": ((w / w[i0]) ** -4, "0.25", "-"),
                r"$\lambda^{-1}$": ((w / w[i0]) ** -1, "0.25", ":"),
                "constant": (np.ones_like(w), "0.25", "-."),
                r"far-group $R_{rs}$ (multiplicative)": (sa["far"] / sa["far"][i0],
                                                         "C4", "-")}
        for lab, (r, c, ls) in refs.items():
            x, y = frs._gapped(w, y0 * r)
            ax.plot(x, y, color=c, ls=ls, lw=1.1, alpha=0.9, label=lab)
        x, y = frs._gapped(w, sa["flat"])
        ax.plot(x, np.where(y > 0, y, np.nan), color=FLAT_COLOR, lw=1.6,
                label=f"flat Δbb = {1e4 * sa['dbb_442']:.1f}" r"×10$^{-4}$ m$^{-1}$")
        # the second offset spectrum (Q8): mid-swath minus low edge
        ck = sa["check"]
        x, y = frs._gapped(w, ck["med"])
        ax.plot(x, np.where(y > 0, y, np.nan), color=CHECK_COLOR, lw=1.8, ls=(0, (5, 1, 1, 1)),
                label=f"mid-swath − low edge, oligotrophic ({ck['n']} floats)")
        # gas-affected bands, shaded
        for i in np.where(~sa["free"])[0]:
            ax.axvspan(w[i] - 0.6, w[i] + 0.6, color="0.85", lw=0, zorder=0)
        ax.set_yscale("log")
        ax.set_ylim(5e-6, 3e-3)
        ax.set_xlim(w[0], w[-1])
        ax.set_xlabel("wavelength (nm)")
        ax.set_ylabel(r"offset: $R_{rs}$(bin) − $R_{rs}$(back > 40°)  (sr$^{-1}$)")
        f = sa["fits"]
        ax.set_title(f"median over floats; power-law index of the 0–20° offset: "
                     f"{f['413–586']['weighted']:.1f} (413–586 nm), "
                     f"{f['413–672']['weighted']:.1f} (413–672 nm)", fontsize=10)
        ax.legend(loc="lower left", frameon=False, fontsize=8, ncol=2)

        # middle: the Δbb each offset implies at every band
        for key, c, ls in (("0–20", "k", "--"), ("mid − low", CHECK_COLOR, (0, (5, 1, 1, 1)))):
            d = sa["dbb"][key]
            x, y = frs._gapped(w, 1e4 * d["med"])
            _, lo = frs._gapped(w, 1e4 * d["lo"])
            _, hi = frs._gapped(w, 1e4 * d["hi"])
            axd.fill_between(x, lo, hi, color=c, alpha=0.12, lw=0)
            lab = ("back 0–20° − back > 40°" if key == "0–20"
                   else "mid-swath − low edge, oligotrophic")
            axd.plot(x, y, color=c, lw=1.8, ls=ls,
                     label=f"{lab} " r"($b_{bp}(700)$ = " f"{1e4 * d['bbp']:.1f}"
                           r"×10$^{-4}$)")
        for i in np.where(~sa["free"])[0]:
            axd.axvspan(w[i] - 0.6, w[i] + 0.6, color="0.85", lw=0, zorder=0)
        axd.axhline(0.0, color="0.6", ls=":", lw=1)
        axd.set_xlim(w[0], w[-1])
        axd.set_ylim(-2, 12)
        axd.set_xlabel("wavelength (nm)")
        axd.set_ylabel(r"implied Δbb (10$^{-4}$ m$^{-1}$)")
        axd.legend(loc="upper left", frameon=False, fontsize=8.5)
        axd.set_title("extra bb that reproduces the offset at each band "
                      "(Gordon model, a fixed); flat = a constant Δbb", fontsize=10)

        # bottom: shape against back
        mids = {b: sa["back"][b] for b in SHAPE_BINS}
        for j, (k, c) in enumerate((("442", "C0"), ("555", "C2"),
                                    ("red continuum", "C3"))):
            d = sa["shape"][k]
            bs = [b for b in SHAPE_BINS if b in d]
            x = np.array([mids[b] for b in bs]) + (j - 1) * 0.6
            v = np.array([d[b][0] for b in bs])
            lo = np.array([d[b][1] for b in bs])
            hi = np.array([d[b][2] for b in bs])
            axs.errorbar(x, v, yerr=[v - lo, hi - v], color=c, marker="o", ms=6,
                         lw=1.4, capsize=3, label=f"{k} nm" if k != "red continuum" else k)
        axs.axhline(1.0, color="0.3", ls="--", lw=1)
        axs.axhline(0.0, color="0.6", ls=":", lw=1)
        axs.set_xlabel("median back of the bin (deg)")
        axs.set_ylabel(f"offset / offset at back {NORM_BIN}°")
        axs.set_xlim(0, 40)
        axs.legend(loc="upper right", frameon=False, fontsize=9)
        fig.suptitle(f"PAB v{PAB_VERSION}: offset spectrum per float "
                     f"(≥ {N_MIN_FLOAT} matchups in the bin and at back > {FAR_MIN:g}°), "
                     "all Argo bbp; grey: gas bands", fontsize=10)
        if out is not None:
            fig.savefig(out)
    return fig, sa


# ── CLI ───────────────────────────────────────────────────────────────────────

#: Figures by number: ``python fig_offset.py <n>``.
FIGURES = {
    1: "near-minus-far Rrs excess and R against Argo bbp(700) (fig_offset_bbp.png)",
    2: "zone-minus-low-edge offsets against back and iy (fig_offset_geom.png)",
    3: "offset spectrum by back bin, with reference curves (fig_offset_spec.png)",
}


def main(flg: int):
    """Make figure ``flg`` (see :data:`FIGURES`) into :data:`DEFAULT_OUT_DIR`."""
    if flg == 1:
        df, _ = load_table()
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_offset_bbp.png"
        fig, oa = fig_offset_bbp(df, out=out)
        plt.close(fig)
        print(offset_bbp_report(oa))
        # robustness: the stricter near/far split (no figure)
        print("\n--- strict split ---")
        print(offset_bbp_report(offset_bbp_analysis(df, NEAR_MAX_STRICT, FAR_MIN_STRICT)))
        print(f"✓ {out}")
    elif flg == 2:
        df, _ = load_table()
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_offset_geom.png"
        fig, cells, far = fig_offset_geom(df, out=out)
        plt.close(fig)
        print(geom_report(cells, far))
        print(f"✓ {out}")
    elif flg == 3:
        df, spec = load_table()
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_offset_spec.png"
        fig, sa = fig_offset_spec(df, spec, out=out)
        plt.close(fig)
        print(spec_report(sa))
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown figure {flg}; choose from {FIGURES}")


if __name__ == "__main__":
    # python fig_offset.py <n>; no argument means figure 1
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
