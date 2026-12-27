"""
What added white light does to Rrs and to the aerosol, by ``l2gen``
(``papers/bbp/prompts/clouds.md``, Q&A/Analysis K28).

``cloud_predict.py`` took the thin-cloud prediction from the near-infrared runs,
extrapolated by a factor of about 4. Here ``l2gen`` is run with the light itself:
a constant reflectance D_rho at the top of the atmosphere, after the gas
correction, at every band, for D_rho = 0.0005, 0.001 and 0.002 and the 16 cycles
of the eight earlier pairs. The light enters through the gains,

    g -> g (1 + D_rho / rho_t'),   rho_t' = pi Lt' / (F0 f mu0),

with Lt' of the fitted pixel. So it is exact there, and elsewhere in the box it
scales with Lt. ``rho_t'`` comes from the budget (346-719 nm) and from
``nir_base`` at 751, 777 and 870 nm, log-interpolated between them.

**The spectrum of the clear-sky profile** (K30, written after the profile was
seen): D_rho = 0.002 (lambda / 442)^-0.35, runs ``cloudlike_200``.

Usage:
    python papers/bbp/Analysis/py/cloud_white.py run | status | report
"""

from __future__ import annotations

import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import cloud_flags as cf
import cloud_predict as cp
import f_nir as fn
import l2gen_budget as lb
import l2gen_run as lr
import l2gen_switches as sw

STATUS = cf.OUT_DIR / "cloud_white_status.csv"
REPORT = cf.OUT_DIR / "cloud_white_report.txt"
OUT = cf.OUT_DIR / "cloud_white.npz"
DRHO = (0.0005, 0.001, 0.002)
CYCLES = fn.CYCLES
N_JOB = 8
#: Exponent of the clear-sky profile of prompt 6, and its D_rho(442).
TILT, D_TILT = -0.35, 0.002


def jobs() -> list[tuple]:
    """Every run: (wmo, cycle, name, D_rho(442), exponent)."""
    return ([(w, c, f"white_{1e5 * d:03.0f}", d, 0.0) for d in DRHO for w, c in CYCLES]
            + [(w, c, f"cloudlike_{1e5 * D_TILT:03.0f}", D_TILT, TILT) for w, c in CYCLES])


def rho_prime(cy: tuple, S: cp.Sensor) -> tuple[np.ndarray, np.ndarray]:
    """(wavelength, rho_t') of the fitted pixel, gas-corrected."""
    b, n = lb.read_budget(*cy), fn.base(cy)
    w = b["wave"]
    mid = (w >= 400) & (w <= 700)
    fmu = np.median((b["Es"] / (b["t_sol"] * b["tg_sol"] * S.at("f0", w)))[mid])
    ltp = b["Lt"] / (b["tg_sol"] * b["tg_sen"] * b["polcor"])
    ltn = [sum(n[f"{p}_{k}"] for p in ("Lr", "La", "TLg", "tLf")) for k in fn.NIR]
    w2, l2 = np.r_[w, fn.NIR], np.r_[ltp, ltn]
    ok = np.isfinite(l2) & (l2 > 0)
    return w2[ok], np.pi * l2[ok] / (S.at("f0", w2[ok]) * fmu)


def gains(cy: tuple, d: float, k: float = 0.0) -> np.ndarray:
    """The vicarious gains with D_rho = d (lambda / 442)^k added."""
    w, g = sw.vcal_gain(*cy)
    x, r = rho_prime(cy, cp.Sensor())
    return g * (1 + d * (w / 442.0) ** k / np.exp(np.interp(w, x, np.log(r))))


def one(job: tuple) -> list:
    """Run one job; returns its line of the status file."""
    w, c, name, d, k = job
    t0, err = time.time(), ""
    try:
        g = sw._gain_str(gains((w, c), d, k))                    # pylint: disable=protected-access
        out = lr.run_l2gen(w, c, name, extra={"gain": g}, products=sw.PRODUCTS)
        (out.parent / "ok").write_text("")
    except Exception as e:  # pylint: disable=broad-except
        err = f"{type(e).__name__}: {e}"[:200]
    return [w, c, name, "failed" if err else "done", round(time.time() - t0), err]


def run():
    """Every missing run."""
    todo = [j for j in jobs() if not fn.done(j)]
    print(f"{len(todo)} of {len(jobs())} to run", flush=True)
    lr.matchup_row(*CYCLES[0])
    with ProcessPoolExecutor(N_JOB) as ex, open(STATUS, "a", newline="", encoding="utf-8") as fh:
        for line in ex.map(one, todo):
            csv.writer(fh).writerow(line)
            fh.flush()
    status()


def status():
    """How many runs are complete."""
    left = [j[:3] for j in jobs() if not fn.done(j)]
    print(f"{len(jobs()) - len(left)} of {len(jobs())} complete", *left[:10])


def report():
    """The runs against the extrapolation of ``cloud_predict.py``."""
    lr.matchup_row(*CYCLES[0])
    R, S = fn.Response(), cp.Sensor()
    with ProcessPoolExecutor(N_JOB) as ex:
        r = dict(zip([(j[:2], j[3] if j[4] == 0 else "tilt") for j in jobs()], ex.map(fn.read, jobs())))
    P = {c: cp.predict(c, "thin cloud", cp.cycle_state(c, R, S), R, S) for c in CYCLES}
    k = [R.at(b) for b in cp.SHOW]
    isn = np.array([c in fn.NEAR for c in CYCLES])
    L = ["WHITE LIGHT ADDED IN l2gen: change of Rrs (1e-5 sr^-1) at " + str(cp.SHOW)
         + ", angstrom, aot_865; 16 cycles, medians over the box"]

    def lines(y, a, t, lab):
        k4 = y[:, R.at(442)]
        L.append(f"  {lab:26s} mean " + " ".join(f"{v:+6.1f}" for v in y[:, k].mean(0))
                 + f"   {a.mean():+.3f} {t.mean():+.4f}")
        L.append(f"  {'':26s} sd   " + " ".join(f"{v:6.1f}" for v in y[:, k].std(0, ddof=1))
                 + f"   {a.std(ddof=1):.3f} {t.std(ddof=1):.4f}")
        L.append(f"  {'':26s} at 442: {k4.min():+.1f} to {k4.max():+.1f}; near {k4[isn].mean():+.1f}, "
                 f"far {k4[~isn].mean():+.1f}; angstrom {a.min():+.3f} to {a.max():+.3f}, "
                 f"aot {t.min():+.4f} to {t.max():+.4f}")
    save = {"wave": R.wave, "cycles": np.array(CYCLES)}
    for kind in ("box", "px"):
        L += ["", f"  -- {'median over the box' if kind == 'box' else 'the fitted pixel'} --"]
        for d in (*DRHO, "tilt"):
            q = [r[(c, d)] for c in CYCLES]
            y = 1e5 * np.array([x[f"{kind}_Rrs"] for x in q])
            a, t = (np.array([float(x[f"{kind}_{n}"]) for x in q]) for n in ("angstrom", "aot_865"))
            lines(y, a, t, f"D_rho {d}" if d != "tilt" else f"{D_TILT} x (l/442)^{TILT}")
            n = d if d == "tilt" else f"{1e5 * d:03.0f}"
            save[f"{kind}_{n}"] = y / 1e5
            save[f"{kind}_ang_{n}"], save[f"{kind}_aot_{n}"] = a, t
    y = 1e5 * np.array([P[c]["net"] for c in CYCLES])
    L.append("")
    lines(y, np.array([P[c]["ang"] for c in CYCLES]), np.array([P[c]["aot"] for c in CYCLES]),
          "extrapolated, D_rho 0.001")
    m = save["box_100"] * 1e5
    L += ["", "PER CYCLE, D_rho 0.001: l2gen / extrapolated at 442 nm; angstrom; aot_865; good box pixels; "
          "share of them that keep both models"]
    for i, c in enumerate(CYCLES):
        x = r[(c, .001)]
        L.append(f"  {c[0]}/{c[1]:<4d} {'near' if isn[i] else 'far '} {m[i, R.at(442)]:+6.1f} / "
                 f"{y[i, R.at(442)]:+6.1f}; {float(x['box_angstrom']):+.3f} / {P[c]['ang']:+.3f}; "
                 f"{float(x['box_aot_865']):+.4f} / {P[c]['aot']:+.4f}; {x['n']}; {x['frac_same']:.2f}")
    L += ["", "RATIOS OF THE MEANS (95 %, cycles resampled), l2gen"]
    for d in (*DRHO, "tilt"):
        t = d if d == "tilt" else f"{1e5 * d:03.0f}"
        z = 1e5 * save[f"box_{t}"]
        b = z[:, R.at(442)]
        L.append(f"  D_rho {d}: 555/442 {cp.ratio(z[:, R.at(555)], b)}; 672/442 "
                 f"{cp.ratio(z[:, R.at(672)], b)}; log-log slope of the mean, 400-500 nm "
                 f"{cp.loglog(R.wave, z.mean(0)):+.2f}; per 100e-5 sr^-1: angstrom "
                 f"{cp.ratio(save[f'box_ang_{t}'], b, 100)}, aot_865 {cp.ratio(save[f'box_aot_{t}'], b, 100)}")
    np.savez(OUT, **save)
    text = "\n".join(L)
    REPORT.write_text(text + "\n", encoding="utf-8")
    print(text, f"\n✓ {REPORT}")


if __name__ == "__main__":
    {"run": run, "status": status, "report": report}[sys.argv[1]]()
