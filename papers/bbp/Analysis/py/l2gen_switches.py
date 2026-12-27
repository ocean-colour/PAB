"""
Switch one step of the atmospheric correction at a time and see what it
does to the near − far Rrs offset of each l2gen pair
(``papers/bbp/prompts/atmospheric_corrections.md``, l2gen prompt 12).

Pairs: 3902641/33–32 and 41–40 (mid-swath vs low edge), 1902605/309–221
(same column, has the offset) and 5905505/206–236 (same column, no offset);
prompt 14 adds 2902882/96–95 and 113–112 (humid near cycles, NW Pacific, with
and without the offset).

Every cycle first gets a probe run (``sw_probe``, NASA options) that writes
the aerosol it retrieved (models, mixing ratio, ``aot``), both humidities
(``humidity`` = the 925 hPa value l2gen uses since V3.1, ``sfc_humidity`` =
the near-surface value from T10M/QV10M), the pressure and the BRDF factor.

**What this OCSSW install allows.** Only the principal-component aerosol
tables are installed for OCI (``share/oci/aerosol/aerosol_oci_*.nc``), so
only ``aer_opt`` −17 and −18 run. Every fixed-aerosol mode (−2, −5, −8, a
single fixed model) segfaults on the first scan, because those modes need
the phase-function and transmittance tables. The switches therefore work
through the inputs that −18 does accept:

``gain_check``  near cycle only: ``gain`` = the calibration file's
                vicarious gains, unchanged. Must reproduce the baseline (a
                user ``gain`` replaces the calfile gains).
``lr_vis``      near cycle only: ``gain`` = vcal × (1 − f·Lr/Lt′) at the
                Rrs bands (≤ 719 nm), vcal beyond. This removes f·Lr from Lt′
                at the fitted pixel in the visible only, so the NIR aerosol
                retrieval sees the same radiance: an Lr error confined to the
                visible (Q&A/l2gen L4). f is prompt 8's Lr requirement at
                442 nm.
``ref_pair``    ``aermodels`` = the cycle's own two retrieved models. The
                reference for ``swap_*``; it does not reproduce the
                baseline exactly, since spectral matching on a two-model list
                behaves differently.
``swap_near``   the near cycle's ``aermodels`` = the far cycle's two models
                (against ``ref_pair``); ``swap_far`` the reverse.
``one_<m>``     both cycles with a one-model list (:data:`ONE_MODELS`): the
                same, simple aerosol for both, with ``aot`` still retrieved.
``humid_sfc``   relhumid = the near-surface RH (undoes the V3.1 change).
``absaer0``     absaer_opt=0 (NASA uses 2).
``pol0``        pol_opt=0 (NASA uses 3).
``brdf0``       brdf_opt=0 (NASA uses 7); :data:`BRDF_OPT` is the option
                value, so other BRDF models can be tried later.

The aerosol model numbers of the products are 1-based into the
``aermodels`` list of the run.

Usage:
    python l2gen_switches.py run       # probes and all switch runs
    python l2gen_switches.py report    # tables, figure
    python l2gen_switches.py lronly    # Lr check only, for LR_ONLY_PAIRS (prompt 15)
    python l2gen_switches.py table     # one table of every pair (prompt 15)
"""

from __future__ import annotations

import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pandas as pd

import fig_atmcorr as fa
import fig_offset as fo
import l2gen_budget as lb
import l2gen_run as lr

# ── constants ─────────────────────────────────────────────────────────────────

#: Pairs (wmo, near, far).
PAIRS = ((3902641, 33, 32), (3902641, 41, 40), (1902605, 309, 221), (5905505, 206, 236),
         # prompt 14: humid near cycles, NW Pacific (with and without the offset)
         (2902882, 96, 95), (2902882, 113, 112))
#: Products of every switch run.
PRODUCTS = ("Rrs aot_865 angstrom aer_model_min aer_model_max aer_model_ratio "
            "humidity sfc_humidity pressure l2_flags")
#: Extra products of the probe run.
PROBE_EXTRA = " aot_nnn brdf_vvv"
#: brdf_opt of the ``brdf0`` switch.
BRDF_OPT = 0
#: One-model lists of the ``one_<m>`` switches (fine-mode fraction 80, 20, 2 %).
ONE_MODELS = ("r50f80", "r50f20", "r50f02")
#: Switches in report order.
SWITCHES = ("gain_check", "lr_vis", "swap_near", "swap_far") + tuple(
    f"one_{m}" for m in ONE_MODELS) + ("humid_sfc", "absaer0", "pol0", "brdf0")
#: Reference of each switch (offset whose change is reported); default baseline.
REFERENCE = {"swap_near": "ref_pair", "swap_far": "ref_pair"}
#: Runs whose aermodels list is not the default (numbers are not into AER_MODELS).
SHORT_LIST = ("sw_ref_pair", "sw_swap") + tuple(f"sw_one_{m}" for m in ONE_MODELS)
#: Report bands (nm).
WAVES = (442, 555, 620, 672)
#: Labels for the figure and tables.
LABELS = {"baseline": "baseline (NASA options)", "gain_check": "gain = vcal (check)",
          "lr_vis": "near: Lr +f in the visible only (gains)",
          "ref_pair": "ref: own two models (aermodels list)",
          "swap_near": "near takes far's models (vs ref)",
          "swap_far": "far takes near's models (vs ref)",
          **{f"one_{m}": f"both cycles: {m} only" for m in ONE_MODELS},
          "humid_sfc": "near-surface RH", "absaer0": "absaer_opt=0", "pol0": "pol_opt=0",
          "brdf0": f"brdf_opt={BRDF_OPT}"}
#: Cache of the f values used for ``lr_vis``.
F_FILE = lr.SCRUTINIZE / "switches_f.json"
#: Figure name.
FIG_NAME = "fig_atmcorr_switches.png"
#: Pairs that get only the visible-only Lr check (prompt 15, optional):
#: the day-apart 3902641 pairs 16/15 and the control 44/43.
LR_ONLY_PAIRS = ((3902641, 16, 15), (3902641, 44, 43))
#: Text table of every pair's offset, index, f and Lr-check fractions.
TABLE_FILE = lr.SCRUTINIZE / "lr_check_table.txt"


# ── reading ───────────────────────────────────────────────────────────────────

def run_path(wmo: int, cycle: int, run: str):
    """Output file of run ``run`` (``baseline`` or ``sw_*``)."""
    return lr.matchup_dir(wmo, cycle) / "runs" / run / "l2.nc"


def read_pixel(wmo: int, cycle: int, run: str) -> dict:
    """Rrs and scalars at the fitted pixel; also all-band aot and brdf if written."""
    i, j = lb._pixel(wmo, cycle)          # pylint: disable=protected-access
    out = {"run": run}
    with netCDF4.Dataset(run_path(wmo, cycle, run)) as nc:
        g = nc["geophysical_data"]
        out["wave"] = np.asarray(nc["sensor_band_parameters"]["wavelength_3d"][:], float)
        out["Rrs"] = np.ma.filled(g["Rrs"][i, j, :].astype(float), np.nan)
        for k in ("aot_865", "angstrom", "aer_model_min", "aer_model_max", "aer_model_ratio",
                  "humidity", "sfc_humidity", "pressure", "l2_flags"):
            if k in g.variables:
                v = g[k]
                if k == "aer_model_ratio":
                    # l2gen allows −0.1..1.2 but the file's valid range is 0..1,
                    # so read it raw (only the fill value means missing)
                    v.set_auto_maskandscale(False)
                    x = float(v[i, j])
                    out[k] = np.nan if x == float(v.getncattr("_FillValue")) else x
                else:
                    out[k] = float(np.ma.filled(v[i, j], np.nan))
        for p in ("aot", "brdf"):
            ks = [k for k in g.variables if k.startswith(p + "_") and k[len(p) + 1:].isdigit()]
            if len(ks) > 1:
                ks.sort(key=lambda k: int(k.split("_")[1]))
                out[p + "_wave"] = np.array([int(k.split("_")[1]) for k in ks])
                out[p] = np.array([float(np.ma.filled(g[k][i, j], np.nan)) for k in ks])
    return out


# ── runs ──────────────────────────────────────────────────────────────────────

def probe(wmo: int, cycle: int) -> dict:
    """The probe run of one cycle (run once, then read)."""
    if not run_path(wmo, cycle, "sw_probe").exists():
        lr.run_l2gen(wmo, cycle, "sw_probe", products=PRODUCTS + PROBE_EXTRA)
    return read_pixel(wmo, cycle, "sw_probe")


def lr_f(wmo: int, near: int, far: int) -> float:
    """f for ``lr_vis``: prompt 8's Lr requirement at 442 nm (fraction)."""
    cache = json.loads(F_FILE.read_text()) if F_FILE.exists() else {}
    key = f"{wmo}_{near}_{far}"
    if key not in cache:
        ba = lb.budget_analysis(wmo, near, far)
        cache[key] = float(ba["need"]["Lr"][lb._band(ba["wave"], 442)]) / 100  # pylint: disable=protected-access
        F_FILE.write_text(json.dumps(cache, indent=1))
    return cache[key]


def vcal_gain(wmo: int, cycle: int) -> tuple[np.ndarray, np.ndarray]:
    """(wavelength, vicarious gain) of all 286 bands, from the NASA L2."""
    with netCDF4.Dataset(lr.local_files(wmo, cycle)["nasa"]) as nc:
        s = nc["sensor_band_parameters"]
        return np.asarray(s["wavelength"][:], float), np.asarray(s["vcal_gain"][:], float)


def lr_vis_gain(wmo: int, cycle: int, f: float) -> np.ndarray:
    """Gains that remove f·Lr from Lt′ at the Rrs bands (≤ 719 nm) only.

    Lt′ = Lt/(tg_sol·tg_sen·polcor) and Lr are the baseline budget values at
    the fitted pixel, so the change is exact there and approximate elsewhere
    in the box. Bands beyond the Rrs grid (the NIR/SWIR used for the
    aerosol) keep the vicarious gain.
    """
    w286, g = vcal_gain(wmo, cycle)
    b = lb.read_budget(wmo, cycle)
    ltp = b["Lt"] / (b["tg_sol"] * b["tg_sen"] * b["polcor"])
    scale = 1 - f * b["Lr"] / ltp
    out = g.copy()
    for wv, sc in zip(b["wave"], scale):
        i = int(np.argmin(np.abs(w286 - wv)))
        if abs(w286[i] - wv) > 0.01:
            raise RuntimeError(f"no 286-band match for {wv}")
        out[i] = g[i] * sc
    return out


def lr_vis_run(wmo: int, near: int, far: int) -> str:
    """Name of the ``lr_vis`` run of a pair.

    f belongs to the pair, so a near cycle of an earlier pair (:data:`PAIRS`,
    :data:`LR_ONLY_PAIRS`) gets a run of its own for any other far cycle.
    """
    first = {(w, n): f for w, n, f in PAIRS + LR_ONLY_PAIRS}
    return "sw_lr_vis" if first.get((wmo, near), far) == far else f"sw_lr_vis_{far}"


def _gain_str(g: np.ndarray) -> str:
    """The par value of ``gain`` (all 286 bands)."""
    return ",".join(f"{x:.7f}" for x in g)


def _models(p: dict) -> list[str]:
    """Names of the two models retrieved in probe ``p`` (default list order)."""
    i = sorted({int(p["aer_model_min"]), int(p["aer_model_max"])})
    return [lb.model_name(k) for k in i]


def run_pair(wmo: int, near: int, far: int):
    """Probes and every switch run of one pair (runs already on disk are kept)."""
    pr = {c: probe(wmo, c) for c in (near, far)}
    other = {near: far, far: near}
    f = lr_f(wmo, near, far)
    jobs = [(near, "sw_gain_check", {"gain": _gain_str(vcal_gain(wmo, near)[1])}),
            (near, "sw_lr_vis", {"gain": _gain_str(lr_vis_gain(wmo, near, f))})]
    for c in (near, far):
        p = pr[c]
        jobs.append((c, "sw_ref_pair", {"aermodels": "[" + ",".join(_models(p)) + "]"}))
        jobs.append((c, "sw_swap", {"aermodels": "[" + ",".join(_models(pr[other[c]])) + "]"}))
        for m in ONE_MODELS:
            jobs.append((c, f"sw_one_{m}", {"aermodels": f"[{m}]"}))
        jobs.append((c, "sw_humid_sfc", {"relhumid": f"{p['sfc_humidity']:.3f}"}))
        jobs.append((c, "sw_absaer0", {"absaer_opt": 0}))
        jobs.append((c, "sw_pol0", {"pol_opt": 0}))
        jobs.append((c, "sw_brdf0", {"brdf_opt": BRDF_OPT}))
    for c, run, extra in jobs:
        if run_path(wmo, c, run).exists():
            continue
        lr.run_l2gen(wmo, c, run, extra=extra, products=PRODUCTS)


def run_lr_only(wmo: int, near: int, far: int):
    """Probes of both cycles and the near cycle's ``gain_check`` and ``lr_vis`` only."""
    for c in (near, far):
        probe(wmo, c)
    f = lr_f(wmo, near, far)
    for run, extra in (("sw_gain_check", {"gain": _gain_str(vcal_gain(wmo, near)[1])}),
                       (lr_vis_run(wmo, near, far), {"gain": _gain_str(lr_vis_gain(wmo, near, f))})):
        if not run_path(wmo, near, run).exists():
            lr.run_l2gen(wmo, near, run, extra=extra, products=PRODUCTS)


# ── analysis ──────────────────────────────────────────────────────────────────

def _runs_of(switch: str) -> tuple[str, str]:
    """(near run, far run) whose difference is the switch's offset."""
    return {"swap_near": ("sw_swap", "sw_ref_pair"), "swap_far": ("sw_ref_pair", "sw_swap"),
            "lr_vis": ("sw_lr_vis", "sw_probe"), "gain_check": ("sw_gain_check", "sw_probe"),
            # the probe run has the NASA options and writes the aerosol products
            "baseline": ("sw_probe", "sw_probe")}.get(switch, (f"sw_{switch}", f"sw_{switch}"))


def pair_analysis(wmo: int, near: int, far: int) -> dict:
    """Offsets of the baseline, references and switches, with the report numbers."""
    def get(c, run):
        return read_pixel(wmo, c, run) if run_path(wmo, c, run).exists() else None

    base = {c: get(c, "baseline") for c in (near, far)}
    for c in (near, far):          # the probe must equal the baseline
        d = np.nanmax(np.abs(get(c, "sw_probe")["Rrs"] - base[c]["Rrs"]))
        if d > 0:
            raise RuntimeError(f"{wmo}/{c}: probe differs from baseline by {d:.2e}")
    w = base[near]["wave"]
    unc = lb.read_budget(wmo, far)["Rrs_unc"], lb.read_budget(wmo, near)["Rrs_unc"]
    sig = np.hypot(*unc)
    k = [lb._band(w, x) for x in WAVES]      # pylint: disable=protected-access
    red = np.isin(np.round(w).astype(int), fo.RED_CONT_BANDS)
    amass = [1 / np.cos(np.radians(lr.matchup_row(wmo, c)["theta_s"]))
             + 1 / np.cos(np.radians(lr.matchup_row(wmo, c)["theta_v"])) for c in (near, far)]
    free = fo.gas_free(pd.DataFrame({"airmass": amass}), w)
    fit = free & (w >= 413) & (w <= 586)
    bbp_far = float(lr.matchup_row(wmo, far)["bbp_argo"])

    res = {"wmo": wmo, "near": near, "far": far, "wave": w, "k": k, "sig": sig,
           "probe": {c: get(c, "sw_probe") for c in (near, far)}, "rows": {}}
    for name in ("baseline", "ref_pair") + SWITCHES:
        rn, rf = _runs_of(name)
        if name == "lr_vis":
            rn = lr_vis_run(wmo, near, far)
        dn, df_ = get(near, rn), get(far, rf)
        if dn is None or df_ is None:
            continue
        off = dn["Rrs"] - df_["Rrs"]
        ref = REFERENCE.get(name, "baseline")
        row = {"near": dn, "far": df_, "offset": off, "ref": ref}
        res["rows"][name] = row
    for name, row in res["rows"].items():
        refrow = res["rows"].get(row["ref"])
        if refrow is None:
            continue
        d_off = row["offset"] - refrow["offset"]
        row["d_off"] = d_off
        row["frac"] = -d_off / refrow["offset"]          # fraction of the offset removed
        row["red_ref"] = refrow["offset"][red].mean()
        row["red"] = row["offset"][red].mean()
        row["dbb"] = fo.implied_dbb(w, row["far"]["Rrs"], row["offset"], bbp_far)
        # change of each cycle's Rrs against its own reference
        dn = row["near"]["Rrs"] - refrow["near"]["Rrs"]
        dfr = row["far"]["Rrs"] - refrow["far"]["Rrs"]
        row["d_near"], row["d_far"] = dn, dfr
        # requirements (see "What an explanation must reproduce", applied per pair)
        # index of the change, signed so that it is positive at 442 nm
        y = -d_off * np.sign(-d_off[k[0]]) if d_off[k[0]] != 0 else -d_off
        try:
            idx = fo.power_law(w, y, sig, fit) if np.nansum(np.abs(d_off[fit])) > 0 else None
        except (TypeError, ValueError, RuntimeError):
            idx = None
        ref_off = refrow["offset"]
        fr = row["frac"]
        rn_idx = lb._loglog_index(w, row["near"]["Rrs"], fit)   # pylint: disable=protected-access
        ch_idx = lb._loglog_index(w, np.abs(dn), fit) if np.any(dn[fit] != 0) else np.nan  # pylint: disable=protected-access
        row["req"] = {
            # 1: the near cycle's change is not proportional to its Rrs
            "1 additive": bool(np.isfinite(ch_idx) and abs(ch_idx - rn_idx) > 1.0),
            # 2: removes 50–150 % of the pair's offset at 442, 555 nm and in the red
            "2 size": bool(all(0.5 <= fr[x] <= 1.5 for x in (k[0], k[1]))
                           and 0.5 <= -(row["red"] - row["red_ref"]) / row["red_ref"] <= 1.5),
            # 3: the removed part falls steeply (index −3.4 or steeper)
            "3 steep": bool(idx is not None and fr[k[0]] > 0 and idx["weighted"] <= -3.4),
            # 4: acts more on the near (small back) cycle than on the far one
            "4 near>far": bool(abs(dn[k[0]]) > abs(dfr[k[0]])),
        }
        row["idx"] = None if idx is None else idx["weighted"]
        row["ch_idx"], row["rn_idx"] = ch_idx, rn_idx
    return res


def _aer(d: dict) -> str:
    """Short aerosol description of one run at the pixel."""
    if "aer_model_min" not in d:
        return ""
    mn, mx = int(d["aer_model_min"]), int(d["aer_model_max"])
    mods = (f"list#{mn}/{mx}" if d.get("run") in SHORT_LIST
            else f"{lb.model_name(mn)}/{lb.model_name(mx)}")
    return (f"{mods} r={d['aer_model_ratio']:.2f} "
            f"aot865={d['aot_865']:.4f} α={d['angstrom']:.2f} RH={d['humidity']:.0f}")


def pair_report(a: dict) -> str:
    """Text report of one pair."""
    w, k = a["wave"], a["k"]
    L = [f"======== {a['wmo']} {a['near']} (near) − {a['far']} (far)"]
    for c in (a["near"], a["far"]):
        p = a["probe"][c]
        L.append(f" probe {c}: {_aer(p)} sfcRH={p['sfc_humidity']:.0f} p={p['pressure']:.1f} "
                 f"brdf442={p['brdf'][np.argmin(abs(p['brdf_wave'] - 442))]:.4f}")
    L.append(" offsets (1e-5 sr^-1) at " + "/".join(map(str, WAVES))
             + "; Δ = change vs its reference; frac = fraction of the reference offset removed")
    for name, row in a["rows"].items():
        s = (f" {name:<11} off " + " ".join(f"{row['offset'][x] * 1e5:6.1f}" for x in k))
        if "d_off" in row and name != row["ref"]:
            s += ("  | Δ " + " ".join(f"{row['d_off'][x] * 1e5:6.1f}" for x in k)
                  + "  frac " + " ".join(f"{row['frac'][x]:5.2f}" for x in k)
                  + f"  red {row['red'] * 1e5:5.1f} (ref {row['red_ref'] * 1e5:5.1f})")
            s += f"  idx {row['idx']:+.2f}" if row["idx"] is not None else ""
            s += "  req " + "".join("Y" if v else "-" for v in row["req"].values())
        L.append(s)
    L.append(" Rrs at the pixel (1e-5 sr^-1), near | far, at " + "/".join(map(str, WAVES)))
    for name, row in a["rows"].items():
        L.append(f"   {name:<11} " + " ".join(f"{row['near']['Rrs'][x] * 1e5:6.0f}" for x in k)
                 + " | " + " ".join(f"{row['far']['Rrs'][x] * 1e5:6.0f}" for x in k)
                 + f"   near: {_aer(row['near'])}   far: {_aer(row['far'])}")
    L.append(" each cycle's Rrs change vs its reference (1e-5), near | far, at "
             + "/".join(map(str, WAVES)))
    for name, row in a["rows"].items():
        if "d_near" in row and name != row["ref"]:
            L.append(f"   {name:<11} " + " ".join(f"{row['d_near'][x] * 1e5:6.1f}" for x in k)
                     + " | " + " ".join(f"{row['d_far'][x] * 1e5:6.1f}" for x in k))
    L.append(" implied Δbb of what remains (1e-4 m^-1) at " + "/".join(map(str, WAVES)))
    for name, row in a["rows"].items():
        if "dbb" in row:
            L.append(f"   {name:<11} " + " ".join(f"{row['dbb'][x] * 1e4:6.2f}" for x in k))
    return "\n".join(L)


def brdf_prediction(a: dict) -> str:
    """Prediction for brdf0 from the probe BRDF factors: Rrs0 = Rrs / brdf."""
    w, k = a["wave"], a["k"]
    out = []
    pred = {}
    for c in (a["near"], a["far"]):
        p = a["probe"][c]
        b = np.interp(w, p["brdf_wave"], p["brdf"])
        pred[c] = a["rows"]["baseline"]["near" if c == a["near"] else "far"]["Rrs"] / b
    d_pred = (pred[a["near"]] - pred[a["far"]]) - a["rows"]["baseline"]["offset"]
    row = a["rows"].get("brdf0")
    out.append(f" brdf0 predicted Δoffset (1e-5): " + " ".join(f"{d_pred[x] * 1e5:6.1f}" for x in k))
    if row is not None:
        out.append(f" brdf0 actual    Δoffset (1e-5): " + " ".join(f"{row['d_off'][x] * 1e5:6.1f}" for x in k))
    return "\n".join(out)


# ── figure ────────────────────────────────────────────────────────────────────

#: Switches of the two figure columns, with fixed colours.
FIG_GROUPS = (("aerosol models", {"ref_pair": "0.45", "swap_near": "C3", "swap_far": "C4",
                                  "one_r50f80": "C5", "one_r50f20": "C6", "one_r50f02": "C8"}),
              ("other switches", {"lr_vis": "C1", "humid_sfc": "C2", "absaer0": "C9",
                                  "pol0": "C0", "brdf0": "C7"}))


def fig_atmcorr_switches(analyses: list[dict], out=None):
    """Per pair (rows): offset spectra of the baseline and the switches.

    Left column: the aerosol-model switches (aermodels lists). Right column:
    the visible-only Lr check, humidity, absaer, polarization and BRDF.
    """
    fig, axes = plt.subplots(len(analyses), 2, figsize=(13, 3.4 * len(analyses)),
                             sharex=True)
    for r, a in enumerate(analyses):
        w = a["wave"]
        m = (w >= 400) & (w <= 700)
        rows = (lr.matchup_row(a["wmo"], a["near"]), lr.matchup_row(a["wmo"], a["far"]))
        for col, (title, colours) in enumerate(FIG_GROUPS):
            ax = axes[r, col]
            ax.fill_between(w[m], -a["sig"][m] * 1e5, a["sig"][m] * 1e5, color="0.88", lw=0)
            ax.plot(w[m], a["rows"]["baseline"]["offset"][m] * 1e5, color="k", lw=2.2,
                    label=LABELS["baseline"])
            for name, colour in colours.items():
                row = a["rows"].get(name)
                if row is None:
                    continue
                ls = ":" if name == "ref_pair" else "-"
                ax.plot(w[m], row["offset"][m] * 1e5, color=colour, ls=ls, lw=1.3,
                        label=LABELS[name])
            ax.axhline(0, color="0.4", lw=0.7)
            ax.set_title(f"{a['wmo']}/{a['near']}–{a['far']} (back {rows[0]['back']:.0f}/"
                         f"{rows[1]['back']:.0f}°, iy {int(rows[0]['iy'])}/{int(rows[1]['iy'])}): "
                         f"{title}", fontsize=9)
            if col == 0:
                ax.set_ylabel(r"near − far ($10^{-5}$ sr$^{-1}$)")
    for ax in axes[-1]:
        ax.set_xlabel("wavelength (nm)")
    for col in range(2):
        h, l = axes[0, col].get_legend_handles_labels()
        axes[0, col].legend(h, l, fontsize=7, loc="upper right", ncol=2)
    fig.suptitle("PAB v2.1: l2gen switches, near − far Rrs offset at the fitted pixel "
                 "(grey band: ±1σ Rrs_unc)", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    if out is not None:
        fig.savefig(out, dpi=140)
    return fig


def lr_table(pairs) -> str:
    """One table of every pair: offset, index, f at 442 nm and the Lr-check fractions."""
    F = json.loads(F_FILE.read_text())
    L = ["pair              back       iy        offset 442/555/620/672 (1e-5)   "
         "index 413–586      f(442)   Lr check: fraction removed 442/555/620/672   gain check"]
    for wmo, near, far in pairs:
        a = pair_analysis(wmo, near, far)
        ba = lb.budget_analysis(wmo, near, far)
        k = a["k"]
        r = (lr.matchup_row(wmo, near), lr.matchup_row(wmo, far))
        off = a["rows"]["baseline"]["offset"]
        pl = ba["idx"]["offset_weighted"]
        lv = a["rows"].get("lr_vis")
        gc = a["rows"].get("gain_check")
        L.append(f"{wmo}/{near}-{far:<5d} {r[0]['back']:5.1f}/{r[1]['back']:<5.1f} "
                 f"{int(r[0]['iy']):4d}/{int(r[1]['iy']):<4d} "
                 + " ".join(f"{off[x] * 1e5:6.0f}" for x in k)
                 + f"     {pl['weighted']:+6.2f} ± {pl['weighted_err']:5.2f}   "
                 f"{100 * F[f'{wmo}_{near}_{far}']:+6.2f} %   "
                 + (" ".join(f"{lv['frac'][x]:5.2f}" for x in k) if lv else "  —  ")
                 + ("        exact" if gc is not None and not np.any(gc["d_off"]) else "        DIFFERS"))
    return "\n".join(L)


# ── main ──────────────────────────────────────────────────────────────────────

def main(step: str = "report"):
    """``run``: probes and switch runs for every pair; ``report``: tables and figure."""
    if step == "run":
        for p in PAIRS:
            run_pair(*p)
    elif step == "report":
        analyses = [pair_analysis(*p) for p in PAIRS]
        for a in analyses:
            print(pair_report(a))
            print(brdf_prediction(a))
        out = fa.DEFAULT_OUT_DIR / FIG_NAME
        plt.close(fig_atmcorr_switches(analyses, out=out))
        print(f"✓ {out}")
    elif step == "lronly":
        for p in LR_ONLY_PAIRS:
            run_lr_only(*p)
    elif step == "table":
        txt = lr_table(PAIRS + LR_ONLY_PAIRS)
        TABLE_FILE.write_text(txt + "\n")
        print(txt)
        print(f"✓ {TABLE_FILE}")
    else:
        raise ValueError(f"Unknown step {step!r}")


if __name__ == "__main__":
    # python l2gen_switches.py [run|report|lronly|table]
    main(*(sys.argv[1:2] or []))
