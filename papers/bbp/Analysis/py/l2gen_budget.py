"""
The atmospheric-correction budget of an ``l2gen`` pair
(``papers/bbp/prompts/atmospheric_corrections.md``, Prompts/l2gen 8; prompt 9
reuses it for the second pair).

A pair is one float seen at two geometries: ``near`` (small ``back``, the
cycle with the excess Rrs) and ``far`` (the reference). For each cycle the
baseline of prompt 7 is rerun with the intermediate products written out, in
three runs because ``l2gen`` writes at most 1000 products per file
(:data:`BUDGET_RUNS`). The runs are otherwise identical to the baseline
(same par file and ancillary files), so they share its Rrs.

The budget at the fitted pixel, found empirically for this OCSSW
(msl12 10.3.0) and checked in :func:`budget_report`:

    Lt' = Lt / (tg_sol tg_sen polcor)                 gas- and pol-corrected TOA
    Lw  = tg_sol (Lt' - Lr - La - TLg - tLf) / t_sen
    nLw = Lw brdf / (t_sol tg_sol mu0 f_sol)
    Rrs = nLw / F0,   with  Es = F0 f_sol mu0 t_sol tg_sol

so every TOA radiance term X goes to Rrs units with

    X_Rrs = X C,   C = tg_sol brdf / (t_sen Es)

and Rrs = Lt'_Rrs - Lr_Rrs - La_Rrs - TLg_Rrs - tLf_Rrs. The Rrs product
also carries l2gen's Raman correction (raman_opt=2), which this rebuild
does not include; the closure residual bounds it.

Usage:
    python papers/bbp/Analysis/py/l2gen_budget.py <wmo> <near> <far> [step]

    run:    the three budget runs for both cycles
    report: the figure and the report (default)
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pandas as pd

import fig_atmcorr as fa         # sibling module: figure dir, version
import fig_offset as fo          # sibling module: gas-free mask, power law
import l2gen_run as lr           # sibling module: the l2gen driver

# ── constants ─────────────────────────────────────────────────────────────────

#: Per-band products of each budget run (written for every visible band with
#: the ``_vvv`` suffix). F0 and fsol cannot be written by this l2gen (unknown
#: catalogue ID; unsupported netCDF type), hence the use of Es.
BUDGET_RUNS = {"budget_a": "Lt Lr La TLg tLf",
               "budget_b": "t_sol t_sen tg_sol tg_sen polcor",
               "budget_c": "brdf aot nLw Lw Es"}
#: Single-valued products added to every budget run.
SCALAR_PRODUCTS = ("angstrom aer_model_min aer_model_max aer_model_ratio humidity "
                   "solz senz glint_coef l2_flags aot_865 pressure")
#: The model list of ``$OCDATAROOT/oci/msl12_defaults.par`` (``aermodels``);
#: ``aer_model_min/max`` number it from 1 (``aerosol.c``): use :func:`model_name`.
AER_MODELS = [f"r{rh}f{fm}" for rh in (30, 50, 70, 75, 80, 85, 90, 95)
              for fm in ("95", "80", "50", "30", "20", "10", "05", "02", "01", "00")]
#: The pairs, with their figure names (prompts 8 and 9).
PAIRS = {(3902641, 33, 32): "fig_atmcorr_budget_3902641.png",
         (3902641, 41, 40): "fig_atmcorr_budget_3902641_41_40.png"}
#: Bands of the report.
REPORT_WAVES = (442, 555, 670)
#: Range of the power-law fits (nm, inclusive), gas-free bands only.
FIT_RANGE = (413.0, 586.0)
#: Key of the gas- and polarization-corrected TOA radiance.
LTP = "Lt'"
#: The TOA radiance terms (label, colour); Lt' is the gas- and pol-corrected TOA.
RAD_TERMS = {"Lt'": ("TOA Lt′ (gas, pol corrected)", "k"),
             "Lr": ("Rayleigh Lr", "C0"),
             "La": ("aerosol La", "C3"),
             "TLg": ("glint TLg", "C1"),
             "tLf": ("whitecap tLf", "C2")}
#: The multiplicative factors (label, colour, power p in Rrs ∝ f^p, and what
#: the factor multiplies: ``Rrs`` or ``Lt'``).
FACTORS = {"t_sen": ("t_sen", "C4", -1, "Rrs"),
           "t_sol": ("t_sol", "C5", -1, "Rrs"),
           "brdf": ("brdf", "C6", +1, "Rrs"),
           "polcor": ("polcor", "C8", -1, "Lt'"),
           "tg_sen": ("tg_sen", "C9", -1, "Lt'")}
#: Window (nm) of the figure.
PLOT_RANGE = (400.0, 720.0)


# ── runs and reading ──────────────────────────────────────────────────────────

def run_budget(wmo: int, cycle: int, tag: str = "", extra: dict | None = None) -> list[Path]:
    """The three budget runs of one cycle (see :data:`BUDGET_RUNS`).

    ``tag`` is appended to the run names (``budget_a<tag>``...) and ``extra``
    adds par options, for perturbed runs (prompt 10 onwards); the defaults
    give the baseline budget.
    """
    out = []
    for run, per_band in BUDGET_RUNS.items():
        prods = "Rrs " + " ".join(f"{p}_vvv" for p in per_band.split()) + " " + SCALAR_PRODUCTS
        out.append(lr.run_l2gen(wmo, cycle, run + tag, extra=extra, products=prods))
    return out


def _pixel(wmo: int, cycle: int) -> tuple[int, int]:
    """Indices of the fitted pixel within the run box."""
    f = lr.local_files(wmo, cycle)
    b = lr.box(f["row"])
    return int(f["row"]["ix"]) - (b["sline"] - 1), int(f["row"]["iy"]) - (b["spixl"] - 1)


def read_budget(wmo: int, cycle: int, tag: str = "") -> dict:
    """Every budget product at the fitted pixel, on the Rrs band grid.

    ``tag`` selects the runs ``budget_?<tag>`` (see :func:`run_budget`).
    Untagged runs must give the baseline's Rrs exactly; tagged runs are
    perturbed and are not checked against it.

    Returns:
        A dict with ``wave`` (the Rrs bands), ``Rrs``, ``Rrs_unc`` (from the
        baseline run), one array per per-band product, and the scalars.
    """
    i, j = _pixel(wmo, cycle)
    rdir = lr.matchup_dir(wmo, cycle) / "runs"
    out = {}
    for run in BUDGET_RUNS:
        with netCDF4.Dataset(rdir / (run + tag) / "l2.nc") as nc:
            g = nc["geophysical_data"]
            wave = np.asarray(nc["sensor_band_parameters"]["wavelength_3d"][:], float)
            names = np.rint(wave).astype(int)
            rrs = np.ma.filled(g["Rrs"][i, j, :].astype(float), np.nan)
            if "Rrs" in out and not np.array_equal(rrs, out["Rrs"], equal_nan=True):
                raise RuntimeError(f"{run}: Rrs differs from the other budget runs")
            out["wave"], out["Rrs"] = wave, rrs
            for p in BUDGET_RUNS[run].split():
                out[p] = np.array([float(np.ma.filled(g[f"{p}_{n}"][i, j], np.nan))
                                   for n in names])
            for p in SCALAR_PRODUCTS.split():
                if p in g.variables:      # aot_865 is absent from the prompt-8 runs
                    out[p] = float(np.ma.filled(g[p][i, j], np.nan))
    with netCDF4.Dataset(rdir / "baseline" / "l2.nc") as nc:
        g = nc["geophysical_data"]
        base = np.ma.filled(g["Rrs"][i, j, :].astype(float), np.nan)
        out["Rrs_unc"] = np.ma.filled(g["Rrs_unc"][i, j, :].astype(float), np.nan)
        base_aot = float(np.ma.filled(g["aot_865"][i, j], np.nan))
    if not tag:
        if not np.array_equal(base, out["Rrs"], equal_nan=True):
            raise RuntimeError("budget-run Rrs differs from the baseline")
        out["aot_865"] = base_aot
    elif "aot_865" not in out:
        raise RuntimeError(f"budget runs '{tag}' lack aot_865")
    out["l2_flags"] = int(out["l2_flags"])
    return out


# ── the budget in Rrs units ───────────────────────────────────────────────────

def to_rrs_units(b: dict) -> dict:
    """The terms of one cycle in Rrs units (sr⁻¹), and the rebuilt Rrs.

    Returns:
        ``conv`` (C, sr⁻¹ per W m⁻² µm⁻¹ sr⁻¹), ``terms`` ({name: X C}),
        ``rebuilt`` (Lt' − Lr − La − TLg − tLf in Rrs units), and the
        alternative rebuilt Rrs through F0 = nLw/Rrs and the nLw chain
        (``rebuilt_nlw``), which tests the Lw → nLw step.
    """
    conv = b["tg_sol"] * b["brdf"] / (b["t_sen"] * b["Es"])
    ltp = b["Lt"] / (b["tg_sol"] * b["tg_sen"] * b["polcor"])
    terms = {"Lt'": ltp * conv}
    for k in ("Lr", "La", "TLg", "tLf"):
        terms[k] = b[k] * conv
    rebuilt = terms["Lt'"] - terms["Lr"] - terms["La"] - terms["TLg"] - terms["tLf"]
    return {"conv": conv, "terms": terms, "rebuilt": rebuilt,
            "lw_rebuilt": b["tg_sol"] * (ltp - b["Lr"] - b["La"] - b["TLg"] - b["tLf"])
            / b["t_sen"]}


def _band(wave: np.ndarray, lam: float) -> int:
    """Index of the band nearest ``lam``."""
    return int(np.argmin(np.abs(wave - lam)))


def _loglog_index(wave, y, mask) -> float:
    """Power-law index of positive ``y`` over ``mask`` (log-log least squares)."""
    m = mask & np.isfinite(y) & (y > 0)
    return float(np.polyfit(np.log(wave[m]), np.log(y[m]), 1)[0]) if m.sum() > 2 else np.nan


def budget_analysis(wmo: int, near: int, far: int) -> dict:
    """The budget of both cycles, their difference and the report numbers."""
    cyc = {c: read_budget(wmo, c) for c in (near, far)}
    rr = {c: to_rrs_units(cyc[c]) for c in (near, far)}
    w = cyc[near]["wave"]
    bn, bf = cyc[near], cyc[far]
    offset = bn["Rrs"] - bf["Rrs"]
    sig = np.hypot(bn["Rrs_unc"], bf["Rrs_unc"])
    airmass = [1 / np.cos(np.radians(cyc[c]["solz"])) + 1 / np.cos(np.radians(cyc[c]["senz"]))
               for c in (near, far)]
    free = fo.gas_free(pd.DataFrame({"airmass": airmass}), w)
    fit = free & (w >= FIT_RANGE[0]) & (w <= FIT_RANGE[1])
    # term differences in Rrs units (additive terms directly; factors as the
    # Rrs change their near/far ratio produces on the mean spectrum)
    diff = {k: rr[near]["terms"][k] - rr[far]["terms"][k] for k in RAD_TERMS}
    for k, (_, _, p, on) in FACTORS.items():
        base = (0.5 * (bn["Rrs"] + bf["Rrs"]) if on == "Rrs"
                else 0.5 * (rr[near]["terms"]["Lt'"] + rr[far]["terms"]["Lt'"]))
        diff[k] = base * p * np.log(bn[k] / bf[k])
    # the percentage by which each term of the near cycle would have to be
    # wrong to make the offset (sign: + means the true value is larger)
    need = {}
    rn = bn["Rrs"]
    for k in RAD_TERMS:
        x = rr[near]["terms"][k]
        need[k] = 100 * (-offset if k == "Lt'" else offset) / np.where(x > 0, x, np.nan)
    for k in ("t_sen", "t_sol"):
        need[k] = 100 * offset / (rn - offset)
    need["brdf"] = -100 * offset / rn
    idx = {"offset_weighted": fo.power_law(w, offset, sig, fit),
           "offset_loglog": _loglog_index(w, offset, fit)}
    for c in (near, far):
        for k in RAD_TERMS:
            idx[(c, k)] = _loglog_index(w, rr[c]["terms"][k], fit)
        idx[(c, "Rrs")] = _loglog_index(w, cyc[c]["Rrs"], fit)
    for k in diff:
        idx[("diff", k)] = _loglog_index(w, np.abs(diff[k]), fit)
    rows = {c: lr.matchup_row(wmo, c) for c in (near, far)}
    idx["offset_loglog_672"] = _loglog_index(w, offset, free & (w >= 413) & (w <= 672))
    idx["offset_weighted_672"] = fo.power_law(w, offset, sig, free & (w >= 413) & (w <= 672))
    # implied Δbb of the offset, with the far cycle (and its Argo bbp700) as reference
    dbb = fo.implied_dbb(w, bf["Rrs"], offset, float(rows[far]["bbp_argo"]))
    return {"wmo": wmo, "near": near, "far": far, "wave": w, "cyc": cyc, "rr": rr,
            "offset": offset, "sig": sig, "free": free, "fit": fit, "diff": diff,
            "need": need, "idx": idx, "airmass": airmass, "dbb": dbb, "rows": rows}


#: Bands of the pair-offset table.
OFFSET_WAVES = (413, 442, 490, 555, 620, 672)


def pair_report(ba: dict) -> str:
    """The pair's geometry, offset, power-law index and implied Δbb."""
    w, near, far = ba["wave"], ba["near"], ba["far"]
    L = ["== pair"]
    for c in (near, far):
        r = ba["rows"][c]
        L.append(f" {c}: {str(r['time_start'])[:16]}  ix {int(r['ix'])} iy {int(r['iy'])}  "
                 f"back {r['back']:.1f}  θs {r['theta_s']:.1f}  θv {r['theta_v']:.1f}  "
                 f"R {r['bbp700'] / r['bbp_argo']:.2f}  Argo bbp700 {r['bbp_argo']:.2e}")
    bb = [ba["rows"][c]["bbp_argo"] for c in (near, far)]
    L.append(f" Argo bbp700 near/far − 1 = {bb[0] / bb[1] - 1:+.3f}")
    L.append("\n== offset (1e-5 sr^-1), implied Δbb (1e-4 m^-1), at "
             + " ".join(f"{lam}" for lam in OFFSET_WAVES))
    ks = [_band(w, lam) for lam in OFFSET_WAVES]
    L.append("   offset " + " ".join(f"{1e5 * ba['offset'][k]:7.1f}" for k in ks))
    L.append("   σ      " + " ".join(f"{1e5 * ba['sig'][k]:7.1f}" for k in ks))
    L.append("   Δbb    " + " ".join(f"{1e4 * ba['dbb'][k]:7.2f}" for k in ks))
    red = [_band(w, lam) for lam in fo.RED_CONT_BANDS]
    L.append(f"   red continuum (mean of the {len(red)} bands of fig_offset.RED_CONT_BANDS): "
             f"{1e5 * np.mean(ba['offset'][red]):.1f}")
    for key, rng in (("", "413–586"), ("_672", "413–672")):
        p = ba["idx"][f"offset_weighted{key}"]
        L.append(f"   index {rng}: weighted {p['weighted']:.2f} ± {p['weighted_err']:.2f}, "
                 f"log-log {ba['idx'][f'offset_loglog{key}']:.2f}")
    return "\n".join(L)


# ── report ────────────────────────────────────────────────────────────────────

def model_name(number: float) -> str:
    """Name of a default-list model from l2gen's 1-based ``aer_model_min/max``."""
    n = int(number)
    if not 1 <= n <= len(AER_MODELS):
        raise ValueError(f"aerosol model number {n} is outside 1–{len(AER_MODELS)}")
    return AER_MODELS[n - 1]


def _models(b: dict) -> str:
    """The two aerosol models and the ratio, as text."""
    lo, hi = int(b["aer_model_min"]), int(b["aer_model_max"])
    return (f"models {lo} ({model_name(lo)}) and {hi} ({model_name(hi)}), "
            f"ratio {b['aer_model_ratio']:.3f}")


def budget_report(ba: dict) -> str:
    """Plain-text report of :func:`budget_analysis`."""
    w, near, far = ba["wave"], ba["near"], ba["far"]
    cyc, rr = ba["cyc"], ba["rr"]
    ks = [_band(w, lam) for lam in REPORT_WAVES]
    hdr = "  ".join(f"{w[k]:6.0f}" for k in ks)
    L = [f"pair {ba['wmo']} {near} (near) − {far} (far); bands {hdr} nm",
         f"gas-free bands in {FIT_RANGE[0]:.0f}–{FIT_RANGE[1]:.0f} nm: {int(ba['fit'].sum())}"]
    L.append("\n== closure (rebuilt − Rrs product, 1e-5 sr^-1; Lw rebuilt / Lw product)")
    for c in (near, far):
        d = 1e5 * (rr[c]["rebuilt"] - cyc[c]["Rrs"])
        q = rr[c]["lw_rebuilt"] / cyc[c]["Lw"]
        m = (w >= 400) & (w <= 700)
        L.append(f" {c}: " + "  ".join(f"{d[k]:+6.2f}" for k in ks)
                 + f" | max |d| 400–700 nm {np.nanmax(np.abs(d[m])):.2f}; "
                 f"Lw ratio median {np.nanmedian(q[m]):.4f}, 5–95% "
                 f"{np.nanpercentile(q[m], 5):.4f}–{np.nanpercentile(q[m], 95):.4f}")
    L.append("\n== offset (1e-5 sr^-1) and offset / Rrs(far)")
    L.append("  " + "  ".join(f"{1e5 * ba['offset'][k]:6.1f}" for k in ks)
             + " | " + "  ".join(f"{ba['offset'][k] / cyc[far]['Rrs'][k]:.2f}" for k in ks))
    L.append("\n== each term as a fraction of the corrected TOA Lt′ (and gas, polcor)")
    for c in (near, far):
        t = rr[c]["terms"]
        L.append(f" cycle {c}:")
        for k in list(RAD_TERMS)[1:]:
            L.append(f"   {k:5s} " + "  ".join(f"{t[k][q] / t[LTP][q]:6.3f}" for q in ks))
        L.append("   water " + "  ".join(f"{rr[c]['rebuilt'][q] / t[LTP][q]:6.3f}" for q in ks))
        b = cyc[c]
        L.append("   1−tg_sol·tg_sen " + "  ".join(
            f"{1 - b['tg_sol'][q] * b['tg_sen'][q]:6.3f}" for q in ks)
                 + "   polcor−1 " + "  ".join(f"{b['polcor'][q] - 1:+.1e}" for q in ks))
    L.append("\n== aerosol and geometry")
    for c in (near, far):
        b = cyc[c]
        L.append(f" {c}: {_models(b)}; RH {b['humidity']:.1f}%; aot_865 {b['aot_865']:.4f}; "
                 f"aot(442/555/670) " + "/".join(f"{b['aot'][q]:.4f}" for q in ks)
                 + f"; angstrom {b['angstrom']:.3f}; solz {b['solz']:.1f} senz {b['senz']:.1f}; "
                 f"glint_coef {b['glint_coef']:.2e}")
    L.append(f"\n== % error in the near cycle ({near}) term needed to make the offset "
             "(+ = true value larger)")
    for k, v in ba["need"].items():
        L.append(f"   {k:6s} " + "  ".join(f"{v[q]:+9.2f}" for q in ks))
    L.append(f"\n== power-law index over {FIT_RANGE[0]:.0f}–{FIT_RANGE[1]:.0f} nm (gas-free)")
    pw = ba["idx"]["offset_weighted"]
    L.append(f"   offset: weighted {pw['weighted']:.2f} ± {pw['weighted_err']:.2f}, "
             f"log-log {ba['idx']['offset_loglog']:.2f}")
    for k in list(RAD_TERMS) + ["Rrs"]:
        L.append(f"   {k:6s} {near}: {ba['idx'][(near, k)]:+.2f}   {far}: {ba['idx'][(far, k)]:+.2f}"
                 + (f"   |diff|: {ba['idx'][('diff', k)]:+.2f}" if ("diff", k) in ba["idx"] else ""))
    for k in FACTORS:
        L.append(f"   {k:6s} |diff| (Rrs units): {ba['idx'][('diff', k)]:+.2f}")
    L.append("\n== BRDF factor")
    bn, bf = cyc[near]["brdf"], cyc[far]["brdf"]
    for q in ks:
        L.append(f"   {w[q]:.0f} nm: {near} {bn[q]:.4f}  {far} {bf[q]:.4f}  "
                 f"ratio−1 {bn[q] / bf[q] - 1:+.4f}  → ΔRrs {1e5 * ba['diff']['brdf'][q]:+.2f}e-5 "
                 f"vs offset {1e5 * ba['offset'][q]:.1f}e-5 "
                 f"(offset/Rrs(near) {ba['offset'][q] / cyc[near]['Rrs'][q]:.2f})")
    L.append("\n== term differences near − far in Rrs units (1e-5 sr^-1)")
    for k, v in ba["diff"].items():
        L.append(f"   {k:6s} " + "  ".join(f"{1e5 * v[q]:+9.1f}" for q in ks))
    return "\n".join(L)


# ── figure ────────────────────────────────────────────────────────────────────

def fig_atmcorr_budget(ba: dict, out: Path | None = None):
    """The budget figure of a pair.

    (a, b) the radiance terms of each cycle in Rrs units, with Rrs and the
    rebuilt Rrs; (c) the multiplicative factors; (d) near − far of every term
    in Rrs units with the pair's offset.
    """
    w, near, far = ba["wave"], ba["near"], ba["far"]
    pr = (w >= PLOT_RANGE[0]) & (w <= PLOT_RANGE[1])
    with plt.rc_context({"font.size": 11}):
        fig, axes = plt.subplots(2, 2, figsize=(14, 10), constrained_layout=True)
        for ax, c, lab in ((axes[0, 0], near, "near"), (axes[0, 1], far, "far")):
            b, r = ba["cyc"][c], ba["rr"][c]
            for k, (name, col) in RAD_TERMS.items():
                y = r["terms"][k]
                if np.nanmax(y[pr]) > 0:
                    ax.plot(w[pr], np.where(y[pr] > 0, y[pr], np.nan), color=col, label=name)
            ax.plot(w[pr], b["Rrs"][pr], color="0.4", lw=2.5, alpha=0.6, label="Rrs (l2gen)")
            ax.plot(w[pr], r["rebuilt"][pr], color="y", ls="--", lw=1.2,
                    label="Rrs rebuilt from the terms")
            ax.plot(w[pr], np.abs(ba["offset"][pr]), color="m", lw=1.5, ls=":",
                    label="|pair offset|")
            ax.set_yscale("log")
            ax.set_ylim(1e-6, 0.3)
            ax.set_title(f"cycle {c} ({lab}): back {lr.matchup_row(ba['wmo'], c)['back']:.0f}°, "
                         f"{_models(b)}", fontsize=10)
            ax.set_ylabel("Rrs units (sr$^{-1}$)")
            ax.set_xlabel("wavelength (nm)")
        axes[0, 0].legend(fontsize=8.5, frameon=False, loc="lower left", ncol=2)
        ax = axes[1, 0]
        for k, (name, col, _, _) in FACTORS.items():
            ax.plot(w[pr], ba["cyc"][near][k][pr], color=col, label=name)
            ax.plot(w[pr], ba["cyc"][far][k][pr], color=col, ls="--")
        ax.plot(w[pr], ba["cyc"][near]["tg_sol"][pr], color="0.5", label="tg_sol")
        ax.plot(w[pr], ba["cyc"][far]["tg_sol"][pr], color="0.5", ls="--")
        ax.set_title(f"multiplicative factors: solid {near}, dashed {far}", fontsize=10)
        ax.set_xlabel("wavelength (nm)")
        ax.legend(fontsize=8.5, frameon=False, ncol=3, loc="lower right")
        ax = axes[1, 1]
        zero = [k for k in RAD_TERMS if not np.any(ba["diff"][k][pr])]
        for k, (name, col) in RAD_TERMS.items():
            if k not in zero:
                ax.plot(w[pr], ba["diff"][k][pr], color=col, label=name)
        for k, (name, col, _, _) in FACTORS.items():
            ax.plot(w[pr], ba["diff"][k][pr], color=col, ls="--", label=f"{name} (as ΔRrs)")
        ax.plot(w[pr], ba["offset"][pr], color="m", lw=3, alpha=0.7,
                label=f"pair offset Rrs({near}) − Rrs({far})")
        # the terms that would need one percentage at every band, scaled
        for k, col in ((LTP, "k"), ("Lr", "C0")):
            pct = abs(float(np.nanmedian(ba["need"][k][ba["fit"]])))
            ax.plot(w[pr], pct / 100 * ba["rr"][near]["terms"][k][pr], color=col, ls=":",
                    lw=2, label=f"{pct:.1f}% of {k}({near})")
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_yscale("symlog", linthresh=1e-5)
        ax.set_title(f"cycle {near} − cycle {far}, in Rrs units"
                     + (f" ({', '.join(zero)} zero in both)" if zero else ""), fontsize=10)
        ax.set_ylabel("sr$^{-1}$ (symlog, linear below 10$^{-5}$)")
        ax.set_xlabel("wavelength (nm)")
        ax.legend(fontsize=8.5, frameon=False, ncol=3, loc="upper center",
                  bbox_to_anchor=(0.5, -0.12))
        fig.suptitle(f"PAB v{fa.PAB_VERSION}: l2gen budget at the fitted pixel, float "
                     f"{ba['wmo']} cycles {near}/{far}. Rrs units: X·tg_sol·brdf/(t_sen·Es)",
                     fontsize=12)
        if out is not None:
            fig.savefig(out)
    return fig


# ── main ──────────────────────────────────────────────────────────────────────

STEPS = ("run", "report")


def main(wmo: int, near: int, far: int, step: str = "report"):
    """Run ``step`` (see :data:`STEPS`) for the pair ``wmo`` ``near``/``far``."""
    if step == "run":
        for c in (near, far):
            run_budget(wmo, c)
    elif step == "report":
        ba = budget_analysis(wmo, near, far)
        name = PAIRS.get((wmo, near, far), f"fig_atmcorr_budget_{wmo}_{near}_{far}.png")
        fa.DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = fa.DEFAULT_OUT_DIR / name
        plt.close(fig_atmcorr_budget(ba, out=out))
        print(pair_report(ba))
        print(budget_report(ba))
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown step {step!r}; choose from {STEPS}")


if __name__ == "__main__":
    # python l2gen_budget.py <wmo> <near> <far> [step]
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), *(sys.argv[4:5] or []))
