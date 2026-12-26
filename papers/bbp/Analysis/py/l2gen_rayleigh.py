"""
Rayleigh test of the l2gen pairs (``papers/bbp/prompts/atmospheric_corrections.md``,
Prompts/l2gen 10).

Prompt 8 found that each pair's offset equals a nearly constant percentage
of the near cycle's Rayleigh radiance Lr (about +4 %). Here the surface
pressure of the near cycle is raised so that Lr rises by that percentage
(``full``) and by half of it (``half``), and the far cycle gets the
``full`` pressure as a control. Every run keeps the budget products of
:mod:`l2gen_budget`, so the change of each term (and of the retrieved
aerosol) can be followed.

``pressure=`` sets one value for the whole box; it is the pixel's own
pressure (written by l2gen in a probe run) times (1 + f). Lr is not exactly
proportional to the pressure, so f starts at the target percentage and is
rescaled once if the Lr change at 442 nm misses the target by more than
:data:`LR_TOL` (relative).

Usage:
    python papers/bbp/Analysis/py/l2gen_rayleigh.py [run|report]
"""

from __future__ import annotations

import json
import sys

import matplotlib.pyplot as plt
import netCDF4
import numpy as np

import fig_atmcorr as fa         # sibling module: figure dir, version
import l2gen_budget as lb        # sibling module: budget runs and reading
import l2gen_run as lr           # sibling module: the l2gen driver

# ── constants ─────────────────────────────────────────────────────────────────

#: The pairs (wmo, near, far).
PAIRS = ((3902641, 33, 32), (3902641, 41, 40))
#: Band at which the Lr change is set (nm).
LR_WAVE = 442.0
#: Relative tolerance on the achieved Lr change before f is rescaled.
LR_TOL = 0.10
#: Bands of the report.
REPORT_WAVES = (442, 555, 620, 672)
#: Run tags.
TAG_FULL, TAG_HALF = "_ray_full", "_ray_half"
#: Where the chosen f values are kept (per pair).
F_FILE = lr.SCRUTINIZE / "rayleigh_f.json"
#: Figure name.
FIG_NAME = "fig_atmcorr_rayleigh_3902641.png"
#: Window of the figure (nm).
PLOT_RANGE = (400.0, 720.0)


# ── pressure and runs ─────────────────────────────────────────────────────────

def pixel_pressure(wmo: int, cycle: int) -> float:
    """Surface pressure (hPa) l2gen uses at the fitted pixel (probe run)."""
    out = lr.matchup_dir(wmo, cycle) / "runs" / "pressure_probe" / "l2.nc"
    if not out.exists():
        out = lr.run_l2gen(wmo, cycle, "pressure_probe", products="Rrs pressure windspeed")
    i, j = lb._pixel(wmo, cycle)    # pylint: disable=protected-access
    with netCDF4.Dataset(out) as nc:
        return float(nc["geophysical_data"]["pressure"][i, j])


def target_pct(wmo: int, near: int, far: int) -> float:
    """Percentage by which the near cycle's Lr must rise at 442 nm (prompt 8)."""
    ba = lb.budget_analysis(wmo, near, far)
    return float(ba["need"]["Lr"][lb._band(ba["wave"], LR_WAVE)])  # pylint: disable=protected-access


def lr_change(wmo: int, cycle: int, tag: str) -> float:
    """Relative change of Lr (radiance) at 442 nm of run ``tag`` against the baseline."""
    base, run = lb.read_budget(wmo, cycle), lb.read_budget(wmo, cycle, tag)
    k = lb._band(base["wave"], LR_WAVE)    # pylint: disable=protected-access
    return float(run["Lr"][k] / base["Lr"][k] - 1)


def run_pair(wmo: int, near: int, far: int) -> dict:
    """The ``full`` and ``half`` runs of the near cycle and the far control.

    Returns the f values used (also written to :data:`F_FILE`).
    """
    tgt = target_pct(wmo, near, far) / 100
    p_near, p_far = pixel_pressure(wmo, near), pixel_pressure(wmo, far)
    f = tgt
    for attempt in range(2):
        lb.run_budget(wmo, near, TAG_FULL, extra={"pressure": f"{p_near * (1 + f):.3f}"})
        got = lr_change(wmo, near, TAG_FULL)
        print(f"  {near}: f = {f:.4f} → ΔLr(442) = {100 * got:+.2f}% (target {100 * tgt:+.2f}%)")
        if abs(got / tgt - 1) <= LR_TOL or attempt == 1:
            break
        f *= tgt / got
    lb.run_budget(wmo, near, TAG_HALF, extra={"pressure": f"{p_near * (1 + f / 2):.3f}"})
    lb.run_budget(wmo, far, TAG_FULL, extra={"pressure": f"{p_far * (1 + f):.3f}"})
    rec = {"target": tgt, "f": f, "p_near": p_near, "p_far": p_far,
           "dLr_full": lr_change(wmo, near, TAG_FULL), "dLr_half": lr_change(wmo, near, TAG_HALF),
           "dLr_far": lr_change(wmo, far, TAG_FULL)}
    allf = json.loads(F_FILE.read_text()) if F_FILE.exists() else {}
    allf[f"{wmo}_{near}_{far}"] = rec
    F_FILE.write_text(json.dumps(allf, indent=1))
    return rec


# ── analysis ──────────────────────────────────────────────────────────────────

def _terms(b: dict) -> dict:
    """Rrs and the radiance terms of a budget read, in Rrs units."""
    r = lb.to_rrs_units(b)
    return {"Rrs": b["Rrs"], **r["terms"]}


def rayleigh_analysis(wmo: int, near: int, far: int) -> dict:
    """The runs of one pair against its baseline."""
    rec = json.loads(F_FILE.read_text())[f"{wmo}_{near}_{far}"]
    rd = {("near", "base"): lb.read_budget(wmo, near),
          ("far", "base"): lb.read_budget(wmo, far),
          ("near", "full"): lb.read_budget(wmo, near, TAG_FULL),
          ("near", "half"): lb.read_budget(wmo, near, TAG_HALF),
          ("far", "full"): lb.read_budget(wmo, far, TAG_FULL)}
    t = {k: _terms(v) for k, v in rd.items()}
    w = rd[("near", "base")]["wave"]
    offset = t[("near", "base")]["Rrs"] - t[("far", "base")]["Rrs"]
    sig = np.hypot(rd[("near", "base")]["Rrs_unc"], rd[("far", "base")]["Rrs_unc"])
    out = {"wmo": wmo, "near": near, "far": far, "wave": w, "rec": rec, "rd": rd, "t": t,
           "offset": offset, "sig": sig}
    for run in ("full", "half"):
        d = t[("near", run)]["Rrs"] - t[("near", "base")]["Rrs"]
        out[f"dRrs_{run}"] = d
        out[f"remain_{run}"] = offset + d
        out[f"dterms_{run}"] = {k: t[("near", run)][k] - t[("near", "base")][k]
                                for k in t[("near", run)]}
    out["dRrs_far"] = t[("far", "full")]["Rrs"] - t[("far", "base")]["Rrs"]
    out["remain_both"] = t[("near", "full")]["Rrs"] - t[("far", "full")]["Rrs"]
    out["dterms_far"] = {k: t[("far", "full")][k] - t[("far", "base")][k]
                         for k in t[("far", "full")]}
    return out


def _aer(b: dict) -> str:
    """Aerosol summary of one run."""
    lo, hi = int(b["aer_model_min"]), int(b["aer_model_max"])
    return (f"aot_865 {b['aot_865']:.4f}  α {b['angstrom']:.3f}  "
            f"{lb.model_name(lo)}/{lb.model_name(hi)} ratio {b['aer_model_ratio']:.3f}  "
            f"P {b.get('pressure', np.nan):.1f}")   # absent from the prompt-8 runs


def rayleigh_report(ra: dict) -> str:
    """Plain-text report of :func:`rayleigh_analysis`."""
    w, rec = ra["wave"], ra["rec"]
    ks = [lb._band(w, lam) for lam in REPORT_WAVES]    # pylint: disable=protected-access
    hdr = " ".join(f"{w[k]:8.0f}" for k in ks)
    L = [f"== pair {ra['wmo']} {ra['near']}/{ra['far']}: target ΔLr(442) "
         f"{100 * rec['target']:+.2f}%, f = {100 * rec['f']:.2f}% "
         f"(P {rec['p_near']:.1f} → {rec['p_near'] * (1 + rec['f']):.1f} hPa)",
         f"   achieved ΔLr(442): full {100 * rec['dLr_full']:+.2f}%, half "
         f"{100 * rec['dLr_half']:+.2f}%, far control {100 * rec['dLr_far']:+.2f}%",
         f"   bands                  {hdr}",
         "   offset (1e-5)          " + " ".join(f"{1e5 * ra['offset'][k]:8.1f}" for k in ks)]
    for run in ("full", "half"):
        d, rem = ra[f"dRrs_{run}"], ra[f"remain_{run}"]
        L.append(f"   ΔRrs near {run:4s} (1e-5) " + " ".join(f"{1e5 * d[k]:8.1f}" for k in ks))
        L.append(f"     fraction removed     " + " ".join(f"{-d[k] / ra['offset'][k]:8.2f}"
                                                       for k in ks))
        L.append(f"     remaining (1e-5)     " + " ".join(f"{1e5 * rem[k]:8.1f}" for k in ks))
    L.append("   ΔRrs far full (1e-5)   " + " ".join(f"{1e5 * ra['dRrs_far'][k]:8.1f}" for k in ks))
    L.append("   near−far, both full    " + " ".join(f"{1e5 * ra['remain_both'][k]:8.1f}"
                                                   for k in ks))
    L.append("   -- term changes, Rrs units (1e-5): Lr, La, Lt'")
    for run, dt in (("near full", ra["dterms_full"]), ("near half", ra["dterms_half"]),
                    ("far full", ra["dterms_far"])):
        for key in ("Lr", "La", "Lt'"):
            L.append(f"   {run:9s} Δ{key:3s}          " + " ".join(f"{1e5 * dt[key][k]:8.1f}"
                                                             for k in ks))
    L.append("   -- aerosol")
    for key, lab in ((("near", "base"), "near base"), (("near", "full"), "near full"),
                     (("near", "half"), "near half"), (("far", "base"), "far base"),
                     (("far", "full"), "far full")):
        L.append(f"   {lab:9s} {_aer(ra['rd'][key])}")
    # flatness of what remains (near full), over 413-586 nm relative to the offset
    m = (w >= 413) & (w <= 586)
    for run in ("full", "half"):
        rem = ra[f"remain_{run}"]
        L.append(f"   remaining/offset ({run}), 413–586 nm: median "
                 f"{np.median(rem[m] / ra['offset'][m]):+.2f}, range "
                 f"{np.min(rem[m] / ra['offset'][m]):+.2f} to {np.max(rem[m] / ra['offset'][m]):+.2f}; "
                 f"|remaining| < σ in {int((np.abs(rem[m]) < ra['sig'][m]).sum())} of {int(m.sum())} bands")
    return "\n".join(L)


# ── figure ────────────────────────────────────────────────────────────────────

def fig_atmcorr_rayleigh(ras: list[dict], out=None):
    """One panel per pair: the offset, the change each run makes, what remains."""
    with plt.rc_context({"font.size": 11}):
        fig, axes = plt.subplots(1, len(ras), figsize=(7.5 * len(ras), 6.2),
                                 constrained_layout=True, sharey=True)
        for ax, ra in zip(np.atleast_1d(axes), ras):
            w, rec = ra["wave"], ra["rec"]
            pr = (w >= PLOT_RANGE[0]) & (w <= PLOT_RANGE[1])
            s = 1e5
            ax.fill_between(w[pr], s * (ra["offset"] - ra["sig"])[pr],
                            s * (ra["offset"] + ra["sig"])[pr], color="m", alpha=0.12, lw=0)
            ax.plot(w[pr], s * ra["offset"][pr], color="m", lw=2.5,
                    label=f"offset {ra['near']} − {ra['far']} (±σ)")
            ax.plot(w[pr], -s * ra["dRrs_full"][pr], color="C0", lw=1.8,
                    label=f"−ΔRrs({ra['near']}), Lr +{100 * rec['dLr_full']:.1f}%")
            ax.plot(w[pr], -s * ra["dRrs_half"][pr], color="C0", ls="--", lw=1.5,
                    label=f"−ΔRrs({ra['near']}), Lr +{100 * rec['dLr_half']:.1f}%")
            ax.plot(w[pr], s * ra["remain_full"][pr], color="k", lw=1.8,
                    label="remaining offset (full)")
            ax.plot(w[pr], s * ra["remain_half"][pr], color="k", ls="--", lw=1.3,
                    label="remaining offset (half)")
            ax.plot(w[pr], s * ra["remain_both"][pr], color="C1", lw=1.5,
                    label=f"control: both cycles +{100 * rec['f']:.1f}% P")
            ax.axhline(0, color="0.5", lw=0.8)
            back = [lr.matchup_row(ra["wmo"], c)["back"] for c in (ra["near"], ra["far"])]
            ax.set_title(f"{ra['wmo']} cycles {ra['near']}/{ra['far']} "
                         f"(back {back[0]:.0f}°/{back[1]:.0f}°): pressure "
                         f"+{100 * rec['f']:.1f}% on the near cycle", fontsize=10.5)
            ax.set_xlabel("wavelength (nm)")
            ax.legend(fontsize=8.5, frameon=False, loc="upper right")
        np.atleast_1d(axes)[0].set_ylabel("Rrs difference (10$^{-5}$ sr$^{-1}$)")
        fig.suptitle(f"PAB v{fa.PAB_VERSION}: does a larger Rayleigh term in the near cycle "
                     "remove the pair's offset?", fontsize=12)
        if out is not None:
            fig.savefig(out)
    return fig


# ── main ──────────────────────────────────────────────────────────────────────

STEPS = ("run", "report")


def main(step: str = "report"):
    """Run ``step`` (see :data:`STEPS`) for every pair of :data:`PAIRS`."""
    if step == "run":
        for pair in PAIRS:
            print(f"pair {pair}")
            print(run_pair(*pair))
    elif step == "report":
        ras = [rayleigh_analysis(*pair) for pair in PAIRS]
        fa.DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = fa.DEFAULT_OUT_DIR / FIG_NAME
        plt.close(fig_atmcorr_rayleigh(ras, out=out))
        for ra in ras:
            print(rayleigh_report(ra))
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown step {step!r}; choose from {STEPS}")


if __name__ == "__main__":
    # python l2gen_rayleigh.py [run|report]
    main(*(sys.argv[1:2] or []))
