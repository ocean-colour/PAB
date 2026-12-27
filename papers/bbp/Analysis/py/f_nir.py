"""
Can a small radiance error in the near infrared make the offset?
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompt 7c).

``l2gen`` is run with changed gains at its aerosol bands only. With
``aer_opt = -18`` (spectral matching, ``aerosol.c`` ``smaer_pca``) these are the
eight ``mbac_wave`` bands: 751, 753, 774, 777, 779, 865, 867, 870 nm. The long
end sets the aerosol amount, and the mean ratio of the others to it picks the
models. So an error is applied to a whole group:

* ``short``: 751-779 nm; ``long``: 865-870 nm; ``all``: the eight bands;
* ``b751``, ``b870``: one band only (as first proposed, +-1 % only).

A gain of 1 + e means that Lt is higher by e. The visible gains are untouched.
``nir_base`` has the unchanged gains and must reproduce the baseline.

Steps:
    python papers/bbp/Analysis/py/f_nir.py run      # every missing run
    python papers/bbp/Analysis/py/f_nir.py status
    python papers/bbp/Analysis/py/f_nir.py report   # report and figure
"""

from __future__ import annotations

import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pandas as pd

import f_blue as fb
import f_follow as ff
import f_pairs as fp
import f_shortcut as fs
import f_table as ft
import fig_red_scan as frs
import l2gen_budget as lb
import l2gen_run as lr
import l2gen_switches as sw

# ── constants ─────────────────────────────────────────────────────────────────

STATUS = fp.OUT_DIR / "f_nir_status.csv"
PAIRS = tuple(sw.PAIRS) + tuple(sw.LR_ONLY_PAIRS)
CYCLES = sorted({(w, c) for w, n, f in PAIRS for c in (n, f)})
SHORT, LONG = (751, 753, 774, 777, 779), (865, 867, 870)
GROUPS = {"short": SHORT, "long": LONG, "all": SHORT + LONG, "b751": (751,), "b870": (870,)}
#: Errors of the gain (%) per group.
STEPS = {"short": (-1, -.5, .5, 1), "long": (-2, -1, -.5, .5, 1, 2), "all": (-2, -1, -.5, .5, 1, 2),
         "b751": (-1, 1), "b870": (-1, 1)}
#: Radiances at three aerosol bands, written by ``nir_base``.
NIR = (751, 777, 870)
BASE_EXTRA = " " + " ".join(f"{p}_{b}" for p in ("Lt", "Lr", "La", "TLg", "tLf") for b in NIR)
N_JOB = 8
REPORT = fp.OUT_DIR / "f_nir_report.txt"
FIG = ff.FIG_DIR / "fig_f_nir.png"
#: Bands of the tables (nm).
SHOW = (351, 380, 400, 413, 442, 490, 555, 620, 672)
N_BOOT = 2000


# ── runs ──────────────────────────────────────────────────────────────────────

def run_name(group: str, step: float) -> str:
    """Folder name of a run, e.g. ``nir_short_m050`` for -0.5 %."""
    return f"nir_{group}_{'m' if step < 0 else 'p'}{abs(step) * 100:03.0f}"


def jobs() -> list[tuple]:
    """Every run: (wmo, cycle, name, group, step)."""
    out = [(w, c, "nir_base", None, 0.0) for w, c in CYCLES]
    return out + [(w, c, run_name(g, s), g, s) for g, st in STEPS.items() for s in st
                  for w, c in CYCLES]


def gains(wmo: int, cycle: int, group: str | None, step: float):
    """The vicarious gains with ``step`` % added at the bands of ``group``."""
    w, g = sw.vcal_gain(wmo, cycle)
    g = g.copy()
    for b in GROUPS.get(group, ()):
        k = [i for i, x in enumerate(w) if round(x) == b]
        if len(k) != 1:
            raise RuntimeError(f"{len(k)} bands at {b} nm")
        g[k[0]] *= 1 + step / 100
    return g


def done(job: tuple) -> bool:
    """A run counts only with its marker, written after l2gen has ended well."""
    return (sw.run_path(*job[:3]).parent / "ok").exists()


def one(job: tuple) -> list:
    """Run one job; returns its line of the status file.

    Jobs run in processes: netCDF4 is not safe in threads.
    """
    wmo, cycle, name, group, step = job
    t0, err = time.time(), ""
    try:
        g = sw._gain_str(gains(wmo, cycle, group, step))      # pylint: disable=protected-access
        out = lr.run_l2gen(wmo, cycle, name, extra={"gain": g},
                           products=sw.PRODUCTS + (BASE_EXTRA if group is None else ""))
        (out.parent / "ok").write_text("")
    except Exception as e:  # pylint: disable=broad-except
        err = f"{type(e).__name__}: {e}"[:200]
    return [wmo, cycle, name, "failed" if err else "done", round(time.time() - t0), err]


def run(limit: int | None = None):
    """Every missing run, N_JOB at once."""
    todo = [j for j in jobs() if not done(j)][:limit]
    print(f"{len(jobs()) - len(todo)} done or left out, {len(todo)} to run", flush=True)
    lr.matchup_row(*CYCLES[0])                      # fill the table cache once, before the fork
    with ProcessPoolExecutor(N_JOB) as ex, open(STATUS, "a", newline="", encoding="utf-8") as fh:
        for line in ex.map(one, todo):
            csv.writer(fh).writerow(line)
            fh.flush()
    status()


def status():
    """How many runs are complete."""
    j = jobs()
    left = [x for x in j if not done(x)]
    print(f"{len(j) - len(left)} of {len(j)} runs complete", *[x[:3] for x in left[:10]])


# ── reading ───────────────────────────────────────────────────────────────────

def read(job: tuple) -> dict:
    """Change of Rrs (sr^-1) and of the aerosol against ``nir_base``, pixel and box.

    The box value is the median over pixels that pass the standard ocean mask in
    both runs. ``same`` says whether the pixel keeps its two models.
    """
    wmo, cycle, name = job[:3]
    i, j = lb._pixel(wmo, cycle)                               # pylint: disable=protected-access
    v = []
    for run_ in (name, "nir_base"):
        with netCDF4.Dataset(sw.run_path(wmo, cycle, run_)) as nc:
            g = nc["geophysical_data"]
            d = {k: np.ma.filled(g[k][:].astype(float), np.nan)
                 for k in ("Rrs", "aot_865", "angstrom", "aer_model_min", "aer_model_max")}
            d["ok"] = (g["l2_flags"][:].astype(np.int64) & 0xFFFFFFFF & ft.FLAGGED) == 0
            v.append(d)
    a, b = v
    ok = a["ok"] & b["ok"] & np.isfinite(a["Rrs"][..., 0]) & np.isfinite(b["Rrs"][..., 0])
    out = {"n": int(ok.sum())}
    for k in ("Rrs", "aot_865", "angstrom"):
        d = a[k] - b[k]
        out[f"px_{k}"] = d[i, j]
        out[f"box_{k}"] = (np.nanmedian(d[ok], axis=0) if ok.any()
                           else np.full(d.shape[2:], np.nan))
    out["same"] = all(a[k][i, j] == b[k][i, j] for k in ("aer_model_min", "aer_model_max"))
    m = ok
    out["frac_same"] = float(np.mean((a["aer_model_min"][m] == b["aer_model_min"][m])
                                     & (a["aer_model_max"][m] == b["aer_model_max"][m]))) \
        if m.any() else np.nan
    return out


def base(cy: tuple) -> dict:
    """``nir_base`` at the pixel: NIR radiances, aerosol, and its match to the baseline."""
    wmo, cycle = cy
    i, j = lb._pixel(wmo, cycle)                               # pylint: disable=protected-access
    with netCDF4.Dataset(sw.run_path(wmo, cycle, "nir_base")) as nc, \
            netCDF4.Dataset(sw.run_path(wmo, cycle, "baseline")) as nb:
        g = nc["geophysical_data"]
        x = np.ma.filled(g["Rrs"][:].astype(float), np.nan)
        y = np.ma.filled(nb["geophysical_data"]["Rrs"][:].astype(float), np.nan)
        out = {"diff": float(np.nanmax(np.abs(x - y))),
               "aot": float(g["aot_865"][i, j]), "ang": float(g["angstrom"][i, j])}
        for k in BASE_EXTRA.split():
            out[k] = float(np.ma.filled(g[k][i, j], np.nan))
    b = lb.read_budget(wmo, cycle)
    out["La442"] = 1e5 * lb.to_rrs_units(b)["terms"]["La"][int(np.argmin(np.abs(b["wave"] - 442)))]
    out["wave"] = b["wave"]
    return out


class Response:
    """Responses of every run, by (cycle, group, step)."""

    def __init__(self):
        jj = [x for x in jobs() if x[3] is not None]
        with ProcessPoolExecutor(N_JOB) as ex:
            self.base = dict(zip(CYCLES, ex.map(base, CYCLES)))
            self.r = {((w, c), g, s): v for (w, c, _, g, s), v in zip(jj, ex.map(read, jj, chunksize=4))}
        self.wave = self.base[CYCLES[0]]["wave"]

    def per_pct(self, cy: tuple, group: str, what: str = "box_Rrs", size: float | None = None):
        """Change per +1 % of Lt, from the symmetric pair of steps ``size`` (default 0.5 or 1)."""
        size = size or (1 if group.startswith("b") else .5)
        return (self.r[(cy, group, size)][what] - self.r[(cy, group, -size)][what]) / (2 * size)

    def at(self, lam: float) -> int:
        """Index of the band nearest ``lam``."""
        return int(np.argmin(np.abs(self.wave - lam)))


# ── report ────────────────────────────────────────────────────────────────────

NEAR = [(w, n) for w, n, _ in PAIRS]
FAR = [(w, f) for w, _, f in PAIRS]


def _row(v, R: Response, scale: float = 1e5, fmt: str = "+6.1f") -> str:
    return " ".join(f"{scale * v[R.at(b)]:{fmt}}" for b in SHOW)


def response_text(R: Response) -> list[str]:
    """Sizes, linearity, model changes and the aerosol products."""
    L = ["Match of nir_base to the baseline, largest |Rrs| difference over the boxes: "
         + f"{max(b['diff'] for b in R.base.values()):.1e} sr^-1",
         "", "Base state: aot_865, angstrom, La(442) 1e-5, and per band Lr/Lt, La/Lt at " + str(NIR)]
    for cy, b in R.base.items():
        L.append(f"  {cy[0]}/{cy[1]:<4d} {'near' if cy in NEAR else 'far '} {b['aot']:.3f} {b['ang']:+.2f} "
                 f"{b['La442']:5.0f}  " + " ".join(f"{b[f'Lr_{n}'] / b[f'Lt_{n}']:.2f}" for n in NIR)
                 + "  " + " ".join(f"{b[f'La_{n}'] / b[f'Lt_{n}']:.2f}" for n in NIR))
    L += ["", "CHANGE OF Rrs PER +1 % OF Lt (1e-5 sr^-1), mean of the 8 near cycles, at " + str(SHOW)]
    for g in GROUPS:
        for what in ("box_Rrs", "px_Rrs"):
            v = np.array([R.per_pct(c, g, what) for c in NEAR])
            L.append(f"  {g:5s} {what[:3]} {_row(v.mean(0), R)}   sd at 442: {1e5 * v[:, R.at(442)].std(ddof=1):.0f}")
        q = [np.mean([R.per_pct(c, g, f"box_{k}") for c in NEAR]) for k in ("aot_865", "angstrom")]
        L.append(f"        aot_865 {q[0]:+.4f}  angstrom {q[1]:+.3f}")
    L += ["", "LINEARITY: change at 442 nm (1e-5) for each step (%), mean over all 16 cycles; box, pixel;",
          "  then the share of cycles whose pixel keeps its models, and of box pixels that do"]
    for g, st in STEPS.items():
        for s in st:
            r = [R.r[(c, g, s)] for c in CYCLES]
            k = R.at(442)
            L.append(f"  {g:5s} {s:+.1f}: {1e5 * np.nanmean([x['box_Rrs'][k] for x in r]):+7.1f} "
                     f"{1e5 * np.nanmean([x['px_Rrs'][k] for x in r]):+7.1f}   "
                     f"{np.mean([x['same'] for x in r]):.2f} {np.nanmean([x['frac_same'] for x in r]):.2f}")
    with netCDF4.Dataset(fs.SHARE / "oci" / "oci_uncertainty_v2_20260410.nc") as nc:
        w = np.rint(nc["wavelength"][:])
        u = np.asarray(nc["vicarious_cal"]["relative_uncertainty"][:])
        c = np.asarray(nc["vicarious_cal"]["correlation_coefficient"][:])
        n = [int(np.argmin(np.abs(w - b))) for b in SHORT + LONG]
    L += ["", "NASA's relative uncertainty of the calibration (%) at " + str(SHORT + LONG) + ": "
          + " ".join(f"{100 * u[i]:.2f}" for i in n) + f"; correlation 751-870 {c[n[0], n[-1]]:.2f}, "
          f"777-870 {c[n[3], n[-1]]:.2f}"]
    L += ["", "PER CYCLE at 442 nm per +1 %, box (n good pixels): short, long, all"]
    for cy in CYCLES:
        L.append(f"  {cy[0]}/{cy[1]:<4d} {'near' if cy in NEAR else 'far '} n={R.r[(cy, 'all', .5)]['n']:5d} "
                 + " ".join(f"{1e5 * R.per_pct(cy, g)[R.at(442)]:+7.1f}" for g in ("short", "long", "all")))
    return L


def offsets() -> dict:
    """The mean-offset data of prompt 7b: 99 pairs in the visible, 35 with the UV."""
    t, s, has, x = fb.load()
    real, wmo = (t["kind"] == "real").to_numpy(), t["wmo"].to_numpy()
    return {"off": s["off"][real], "wmo": wmo[real], "wave": s["wave"], "Lr": s["Lr"][real],
            "uv_off": x["off"], "uv_wmo": wmo[has], "uv_wave": x["wave"], "uv_Lr": x["Lr"],
            "uv_white": x["white"], "uv_Lt": x["Lt'"], "uv_dA": x["La"] * np.log(750.0 / x["wave"]), "b": fb.Bands(t, s["wave"])}


def sources(R: Response, D: dict) -> dict:
    """Whole hypotheses, per +1 % (white: per 1e-4 of L/F0), in the l2gen bands.

    A source acts on the visible directly and on the aerosol bands through the
    extrapolation. The visible part is the mean of the 35 near cycles of prompt
    7b, the response that of the eight near cycles.

    * ``Lr NIR``: Lt holds 1 % more Rayleigh than the tables, at the aerosol bands only;
    * ``Lr every``, ``Lt every``: the same at every band; ``white every``: added
      light of constant reflectance (glint, foam, thin cloud).
    """
    f0 = fs.sensor_info()
    f0 = {n: 10 * float(f0["F0"][np.argmin(np.abs(np.rint(f0["wave"]) - n))]) for n in NIR}

    def nir(num):
        """Response to an added radiance num(cycle, band), as a fraction of Lt in %."""
        out = []
        for c in NEAR:
            q = {n: 100 * num(c, n) / R.base[c][f"Lt_{n}"] for n in NIR}
            # 751-753 are two and 774-779 three of the five short bands
            out.append((0.4 * q[751] + 0.6 * q[777]) * R.per_pct(c, "short")
                       + q[870] * R.per_pct(c, "long"))
        return np.array(out).mean(0)

    lr_ = nir(lambda c, n: 0.01 * R.base[c][f"Lr_{n}"])
    wh = nir(lambda c, n: 1e-4 * f0[n])
    al = np.mean([R.per_pct(c, "all") for c in NEAR], axis=0)
    return {"Lr NIR": lr_[None], "Lr every": 0.01 * D["uv_Lr"] + lr_,
            "Lt every": 0.01 * D["uv_Lt"] + al, "white every": 1e-4 * D["uv_white"] + wh}


MODELS = [("short",), ("long",), ("all",), ("short", "long"), ("Lr",), ("dA(750)",),
          ("Lr NIR",), ("Lr every",), ("Lt every",), ("white every",)]


def mix(R: Response, names: tuple, amp, what: str, cy: list) -> np.ndarray:
    """Sum of the responses of ``names`` at ``amp`` (%), one row per cycle."""
    return np.array([sum(a * R.per_pct(c, g, what) for a, g in zip(amp, names)) for c in cy])


def fit_text(R: Response, D: dict) -> tuple[list[str], dict]:
    """The responses as shapes for the mean offset, their size and predictions."""
    k = np.searchsorted(R.wave, D["wave"])
    uv = {g: np.array([R.per_pct(c, g) for c in NEAR]) for g in ("short", "long", "all")}
    uv.update({"Lr": D["uv_Lr"], "dA(750)": D["uv_dA"], **sources(R, D)})
    vis = {g: v[:, k] for g, v in uv.items()}
    vis["Lr"] = D["Lr"]
    b = D["b"]
    kv = [b.at(w) for w in fb.BANDS]
    ku = [R.at(w) for w in fb.UV_BANDS]
    L, best = ["", "THE RESPONSES AS SHAPES OF THE MEAN OFFSET (amplitudes: % of Lt; Lr: %/100; p: Hotelling)"], {}
    for title, off, shp, wmo, kb, bands in (
            ("99 pairs, 400-672 nm", D["off"], vis, D["wmo"], kv, fb.BANDS),
            ("35 pairs, with the UV", D["uv_off"], uv, D["uv_wmo"], ku, fb.UV_BANDS)):
        L.append(f" {title}; left (1e-5) at {bands}")
        for q in sorted(fb.cov_models(off, shp, wmo, kb, MODELS), key=lambda q: q["t2"]):
            L.append(f"  {' + '.join(q['names']):13s} T2 {q['t2']:6.1f} p {q['p']:.1e} | "
                     + "; ".join(f"{a:+.3f} ({lo:+.3f}, {hi:+.3f})" for a, lo, hi in
                                 zip(q["amp"], q["lo"], q["hi"]))
                     + " | " + " ".join(f"{1e5 * v:+.1f}" for v in q["left"]))
    # weighted fit over the gas-free bands, as in 7b; used for the figure and the size
    m = b.fit
    bm = np.array([D["off"][i].mean(0) for i in fb.draws(D["wmo"], N_BOOT)])
    wt = 1 / bm.std(0)[m]
    y = D["off"].mean(0)
    rng = np.random.default_rng(1)
    L += ["", "WEIGHTED FIT over the gas-free bands: amplitude with 95 % range (floats and response cycles",
          "  resampled), left at " + str(fb.BANDS) + ", then left in the UV of the 35 pairs at 351, 371, 390"]
    wu = np.isin(R.wave, D["wave"][m])
    wtu = 1 / np.array([D["uv_off"][i].mean(0)[wu] for i in fb.draws(D["uv_wmo"], N_BOOT)]).std(0)
    for names in MODELS:
        X = np.column_stack([vis[n].mean(0) for n in names])
        a = fb.fit(y[m], X[m], wt)
        ab = []
        for yb in bm:
            Xb = np.column_stack([vis[n][rng.integers(0, len(vis[n]), len(vis[n]))].mean(0) for n in names])
            ab.append(fb.fit(yb[m], Xb[m], wt))
        lo, hi = np.percentile(ab, [2.5, 97.5], axis=0)
        U = np.column_stack([uv[n].mean(0) for n in names])
        yu = D["uv_off"].mean(0)
        au = fb.fit(yu[wu], U[wu], wtu)
        ul = yu - U @ au
        best[names] = {"amp": a, "curve": X @ a, "uv": U @ au}
        L.append(f"  {' + '.join(names):13s} " + "; ".join(f"{v:+.3f} ({p:+.3f}, {q:+.3f})" for v, p, q in zip(a, lo, hi))
                 + " | " + " ".join(f"{1e5 * (y - X @ a)[j]:+.0f}" for j in kv)
                 + " | " + " ".join(f"{1e5 * ul[R.at(v)]:+.0f}" for v in (351, 371, 390)))
    return L, best


def prediction_text(R: Response, best: dict) -> list[str]:
    """Aerosol dependence, retrieved aerosol, near against far, and the size as % of Lr."""
    L = ["", "PREDICTIONS, with the amplitudes of the weighted fit"]
    k = R.at(442)
    la = np.array([R.base[c]["La442"] for c in CYCLES])
    for names in MODELS[:4]:
        a = best[names]["amp"]
        L.append(f" {' + '.join(names)} at " + ", ".join(f"{v:+.2f} %" for v in a))
        # as a percentage of the Rayleigh radiance of the bands
        for g, v in zip(names, a):
            for n in {"short": (751, 777), "long": (870,), "all": NIR}[g]:
                r = np.mean([R.base[c][f"Lt_{n}"] / R.base[c][f"Lr_{n}"] for c in NEAR])
                L.append(f"    {g}: {v:+.2f} % of Lt is {v * r:+.2f} % of Lr at {n} nm "
                         f"and {v * np.mean([R.base[c][f'Lt_{n}'] / R.base[c][f'La_{n}'] for c in NEAR]):+.2f} % of La")
        for what in ("box", "px"):
            z = 1e5 * mix(R, names, a, f"{what}_Rrs", CYCLES)[:, k]
            hi = la > np.median(la)
            rho, p, _ = ff.spearman(la, z)
            L.append(f"    {what}: change at 442 against La(442), 16 cycles: rho {rho:+.2f} p {p:.3f}; "
                     f"{z[~hi].mean():+.0f} for La {la[~hi].mean():.0f}, {z[hi].mean():+.0f} for La {la[hi].mean():.0f}")
        q = [mix(R, names, a, f"box_{w}", NEAR).mean() for w in ("angstrom", "aot_865")]
        L.append(f"    retrieved in the near cycle: angstrom {q[0]:+.3f}, aot_865 {q[1]:+.4f} "
                 "(seen, near - far, 99 pairs: +0.19 and -0.020)")
        n = 1e5 * mix(R, names, a, "box_Rrs", NEAR)
        f = 1e5 * mix(R, names, a, "box_Rrs", FAR)
        d = (n - f)[:, k]
        L.append(f"    near {n[:, k].mean():+.0f}, far {f[:, k].mean():+.0f}; the same error in both leaves "
                 f"{d.mean():+.0f} +- {d.std(ddof=1) / np.sqrt(len(d)):.0f} at 442 nm; per pair "
                 + " ".join(f"{v:+.0f}" for v in d))
    return L


# ── figure ────────────────────────────────────────────────────────────────────

GCOL = {"short": "#d6336c", "long": "#1a9850", "all": "#8a3ffc", "b751": "#b07d00", "b870": "0.5"}


def fig_nir(R: Response, D: dict, best: dict):
    """Responses, the best mix against the offset, and the response against the aerosol."""
    b, m = D["b"], D["b"].fit
    seen = np.isin(R.wave, D["wave"][m]) | (R.wave < 400) & (R.wave >= 350)
    wu = np.where(seen, R.wave, np.nan)
    blue = ff.COLORS["real"]
    with plt.rc_context(frs.RC):
        fig, ax = plt.subplots(1, 3, figsize=(17, 5.4), constrained_layout=True)
        lab = {"short": "751-779 nm", "long": "865-870 nm", "all": "all eight bands",
               "b751": "751 nm only", "b870": "870 nm only"}
        for g, c in GCOL.items():
            v = 1e5 * np.array([R.per_pct(cy, g) for cy in NEAR]).mean(0)
            ax[0].plot(wu, v, color=c, lw=2, ls=":" if g.startswith("b") else "-", label=lab[g])
        ax[0].axhline(0, color="0.5", lw=.8)
        ax[0].set(ylabel=r"change of Rrs per +1 % of $L_t$ ($10^{-5}$ sr$^{-1}$)", xlabel="wavelength (nm)")
        ax[1].axvspan(350, 400, color="0.93", lw=0, zorder=0)
        ax[1].text(352, 4, "not used in the fit", fontsize=11, color="0.3")
        y = D["uv_off"]
        bo = np.array([y[i].mean(0) for i in fb.draws(D["uv_wmo"], 1000)])
        lo, hi = 1e5 * np.percentile(bo, [16, 84], axis=0)
        ax[1].fill_between(wu, lo, hi, color=blue, alpha=.25, lw=0)
        ax[1].plot(wu, 1e5 * y.mean(0), color=blue, lw=2.6, label=f"mean offset ({len(y)} pairs)")
        for n, c, t_ in ((("short",), GCOL["short"], "error at 751-779 nm"),
                         (("long",), GCOL["long"], "error at 865-870 nm"),
                         (("all",), GCOL["all"], "error at all eight"),
                         (("Lr",), "#111111", "Lr")):
            ax[1].plot(wu, 1e5 * best[n]["uv"], color=c, lw=1.7, ls="--", label=t_)
        ax[1].set(xlabel="wavelength (nm)", ylabel=r"Rrs offset ($10^{-5}$ sr$^{-1}$)", ylim=(-10, 300))
        k = R.at(442)
        for g in ("short", "long", "all"):
            for cy, mk in ((NEAR, "o"), (FAR, "s")):
                ax[2].plot([R.base[c]["La442"] for c in cy],
                           [1e5 * best[(g,)]["amp"][0] * R.per_pct(c, g)[k] for c in cy], ls="", marker=mk,
                           ms=8, color=GCOL[g], mec="white", mfc=GCOL[g] if mk == "o" else "none",
                           mew=1 if mk == "o" else 0)
                if mk == "s":
                    ax[2].lines[-1].set(markeredgecolor=GCOL[g], markeredgewidth=1.6)
            ax[2].plot([], [], ls="", marker="o", color=GCOL[g], label=lab[g])
        ax[2].axhline(1e5 * D["off"].mean(0)[b.at(442)], color=blue, lw=1.6, label="mean offset")
        ax[2].set(xlabel=r"$L_a$(442) ($10^{-5}$ sr$^{-1}$); filled near, open far",
                  ylabel=r"change of Rrs(442) at the fitted size ($10^{-5}$ sr$^{-1}$)", ylim=(0, 130))
        for a in ax:
            a.legend(frameon=False, fontsize=11)
    return fig


def report():
    """The report and the figure."""
    if any(not done(j) for j in jobs()):
        raise RuntimeError("runs are missing: see status")
    R, D = Response(), offsets()
    ls, best = fit_text(R, D)
    L = response_text(R) + ls + prediction_text(R, best)
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    fig = fig_nir(R, D, best)
    fig.savefig(FIG, dpi=150)
    plt.close(fig)
    print(f"✓ {REPORT}\n✓ {FIG}")


# ── main ──────────────────────────────────────────────────────────────────────

def main(step: str = "status", limit: str | None = None):
    """Run ``step`` (see the module doc)."""
    if step == "run":
        run(int(limit) if limit else None)
    elif step == "status":
        status()
    elif step == "report":
        report()
    else:
        raise ValueError(f"Unknown step {step!r}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
