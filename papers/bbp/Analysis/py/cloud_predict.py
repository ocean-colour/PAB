"""
What adjacency and thin cloud should do to Rrs, ``angstrom`` and ``aot_865``
(``papers/bbp/prompts/clouds.md``, Prompts/Analysis, prompt 4).

No ``l2gen`` run and no matchup is used: only the 336 near-infrared runs of
:mod:`f_nir` and the budgets of the 16 cycles of the eight earlier pairs.

**The added light** is a reflectance D_rho(lambda) at the top of the
atmosphere, after the correction for gas absorption:

* ``adjacency``: proportional to the Rayleigh optical depth ``Tau_r`` of
  ``share/oci/msl12_sensor_info.dat``, with D_rho(442) = 0.001;
* ``thin cloud``: 0.001 at every band.

**Direct term.** D_L = D_rho F0 f mu0 / pi, with f the Earth-Sun distance
factor and mu0 = cos(theta_s). The conversion of the budget is
X tg_sol brdf / (t_sen Es) with Es = F0 f mu0 t_sol tg_sol, so

    direct = D_rho / pi * brdf / (t_sol t_sen).

**Aerosol step.** D_L as a percentage of Lt' (gas-corrected; the sum of the
terms Lr, La, TLg and tLf, with no light from the water) at 751-779 nm and
865-870 nm, times the response of the ``short`` and ``long`` runs of the same
cycle. l2gen takes the mean over the short bands, two near 751 and three near
777 nm. ``brdf`` and the transmittances are kept at their baseline values.

White light is a larger percentage than the runs covered. It is mostly a
change common to all eight bands, so the step is also computed as
``all`` x long + ``short`` x (short - long), which leaves a small difference
only for the less linear part.

Outputs: ``$PAB_DATA_DIR/scrutinize/clouds/cloud_predict_report.txt``,
``cloud_predict.npz`` (the curves per cycle) and ``figs/fig_cloud_predict.png``.

Usage:
    python papers/bbp/Analysis/py/cloud_predict.py
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import cloud_flags as cf
import f_nir as fn
import f_shortcut as fs
import fig_red_scan as frs
import l2gen_budget as lb
import l2gen_run as lr

# ── constants ─────────────────────────────────────────────────────────────────

REPORT = cf.OUT_DIR / "cloud_predict_report.txt"
NPZ = cf.OUT_DIR / "cloud_predict.npz"
FIG = frs.DEFAULT_OUT_DIR / "fig_cloud_predict.png"
D_RHO = 0.001
SHOW = (351, 400, 413, 442, 490, 555, 620, 672)
SLOPE_RANGE = (400.0, 500.0)
#: Offsets to be explained (1e-5 sr^-1) and the reflectances of Marshak et al. (2008).
TARGETS = (79.0, 110.0)
MARSHAK = (0.006, 0.019)
#: Largest steps (%) that the runs cover.
LIMIT = {"short": 1.0, "long": 2.0}
MECH = ("adjacency", "thin cloud")
#: Added light of constant radiance: only for the comparison with Feng and Hu.
EXTRA = "constant radiance"
#: Exponents of a power-law D_rho: how much the answer depends on "exactly white".
TILTS = (-4., -3., -2., -1., -.5, 0., .5, 1.)
CYCLES, NEAR, FAR = fn.CYCLES, fn.NEAR, fn.FAR


# ── the added light ───────────────────────────────────────────────────────────

class Sensor:
    """Rayleigh optical depth and F0 (W m^-2 um^-1) of the OCI bands."""

    def __init__(self):
        t = fs.sensor_info()
        self.w = np.rint(t["wave"].to_numpy())
        self.tau, self.f0 = t["Tau_r"].to_numpy(), 10 * t["F0"].to_numpy()

    def at(self, what: str, wave) -> np.ndarray:
        """``tau`` or ``f0`` at the bands ``wave``."""
        k = [int(np.argmin(np.abs(self.w - x))) for x in np.atleast_1d(wave)]
        if np.abs(self.w[k] - np.rint(np.atleast_1d(wave))).max() > 1:
            raise RuntimeError("band not in the sensor table")
        return getattr(self, what)[k]

    def drho(self, mech: str, wave) -> np.ndarray:
        """The added reflectance at ``wave``, for D_rho(442) = D_RHO."""
        if mech == "adjacency":
            return D_RHO * self.at("tau", wave) / self.at("tau", 442)
        if mech == "thin cloud":
            return np.full(np.size(wave), D_RHO)
        if isinstance(mech, float):                # a power law, exponent mech
            return D_RHO * (np.atleast_1d(wave) / 442.0) ** mech
        return D_RHO * self.at("f0", 442) / self.at("f0", wave)


# ── one cycle ─────────────────────────────────────────────────────────────────

def cycle_state(cy: tuple, R: fn.Response, S: Sensor) -> dict:
    """Factors of one cycle: brdf/(t_sol t_sen), f mu0, Lt' in the near infrared."""
    b = lb.read_budget(*cy)
    w = b["wave"]
    if not np.array_equal(w, R.wave):
        raise RuntimeError("the budget and the runs have different bands")
    fmu = b["Es"] / (b["t_sol"] * b["tg_sol"] * S.at("f0", w))     # f mu0, from every band
    v = (w >= 400) & (w <= 700)
    q = {"wave": w, "fac": b["brdf"] / (b["t_sol"] * b["t_sen"]),
         "fmu": float(np.median(fmu[v])), "fmu_spread": float(np.ptp(fmu[v]) / np.median(fmu[v])),
         "mu0": float(np.cos(np.radians(b["solz"])))}
    n = R.base[cy]
    q["Ltp"] = {k: sum(n[f"{p}_{k}"] for p in ("Lr", "La", "TLg", "tLf")) for k in fn.NIR}
    q["gas"] = {k: n[f"Lt_{k}"] / q["Ltp"][k] for k in fn.NIR}
    # check on one term: the Rayleigh radiance through reflectance
    rho = np.pi * b["Lr"] / (S.at("f0", w) * q["fmu"])
    q["check"] = float(np.nanmax(np.abs(rho / np.pi * q["fac"] / lb.to_rrs_units(b)["terms"]["Lr"] - 1)[v]))
    return q


def percent(mech: str, q: dict, S: Sensor) -> tuple[float, float]:
    """The added light as % of Lt' at the short and at the long bands."""
    p = {k: 100 * S.drho(mech, k)[0] * S.at("f0", k)[0] * q["fmu"] / np.pi / q["Ltp"][k]
         for k in fn.NIR}
    return 0.4 * p[751] + 0.6 * p[777], p[870]


def predict(cy: tuple, mech: str, q: dict, R: fn.Response, S: Sensor, kind: str = "box") -> dict:
    """Direct term, aerosol step and net change of Rrs (sr^-1), and of the aerosol."""
    s, l = percent(mech, q, S)

    def step(what):
        return s * R.per_pct(cy, "short", what) + l * R.per_pct(cy, "long", what)

    def step2(what):
        return l * R.per_pct(cy, "all", what) + (s - l) * R.per_pct(cy, "short", what)
    direct = S.drho(mech, q["wave"]) / np.pi * q["fac"]
    aer = step(f"{kind}_Rrs")
    return {"short": s, "long": l, "direct": direct, "aer": aer, "net": direct + aer,
            "net2": direct + step2(f"{kind}_Rrs"),
            "ang": float(step(f"{kind}_angstrom")), "aot": float(step(f"{kind}_aot_865")),
            "ang2": float(step2(f"{kind}_angstrom")), "aot2": float(step2(f"{kind}_aot_865"))}


# ── numbers ───────────────────────────────────────────────────────────────────

def loglog(w: np.ndarray, y: np.ndarray) -> float:
    """Log-log slope over SLOPE_RANGE; NaN when the change is not positive there."""
    m = (w >= SLOPE_RANGE[0]) & (w <= SLOPE_RANGE[1])
    return float(np.polyfit(np.log(w[m]), np.log(y[m]), 1)[0]) if (y[m] > 0).all() else np.nan


def summary(P: dict, mech: str, R: fn.Response, net: str = "net") -> dict:
    """The predicted numbers of every cycle (arrays over CYCLES)."""
    d = [P[(c, mech)] for c in CYCLES]
    y = np.array([x[net] for x in d])
    k = {b: R.at(b) for b in SHOW}
    tail = "2" if net == "net2" else ""
    return {"net442": 1e5 * y[:, k[442]], "555/442": y[:, k[555]] / y[:, k[442]],
            "672/442": y[:, k[672]] / y[:, k[442]],
            "slope 400-500": np.array([loglog(R.wave, v) for v in y]),
            "angstrom": np.array([x["ang" + tail] for x in d]),
            "aot_865": np.array([x["aot" + tail] for x in d])}


def ratio(a, b, scale: float = 1.0) -> str:
    """Ratio of the means over the cycles, with its 95 % range (cycles resampled).

    A ratio per cycle has no meaning for thin cloud, whose change at 442 nm
    passes through zero.
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    i = np.random.default_rng(1).integers(0, len(a), (4000, len(a)))
    q = scale * a[i].mean(1) / b[i].mean(1)
    lo, hi = np.percentile(q, [2.5, 97.5])
    open_ = "" if (b[i].mean(1) > 0).mean() > .975 else ", open: the 442 nm change may be zero"
    return f"{scale * a.mean() / b.mean():+.3f} ({lo:+.3f} to {hi:+.3f}{open_})"


def ms(v, fmt: str = "+.2f") -> str:
    """Mean, sd and range over the cycles."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return f"{v.mean():{fmt}} (sd {v.std(ddof=1):{fmt[1:]}}; {v.min():{fmt}} to {v.max():{fmt}}; n={len(v)})"


def report_text(P: dict, Q: dict, R: fn.Response, S: Sensor) -> str:
    """All the numbers of prompt 4."""
    isn = np.array([c in NEAR for c in CYCLES])
    k = [R.at(b) for b in SHOW]
    L = ["CHECKS", f"  F0 f mu0 from Es: spread over 400-700 nm at most "
         f"{100 * max(q['fmu_spread'] for q in Q.values()):.2f} %; f = "
         f"{min(q['fmu'] / q['mu0'] for q in Q.values()):.3f} to {max(q['fmu'] / q['mu0'] for q in Q.values()):.3f}",
         f"  the Rayleigh term through reflectance against the budget: largest difference "
         f"{100 * max(q['check'] for q in Q.values()):.2f} % (400-700 nm)",
         "  Lt / (Lr + La + TLg + tLf), the gas transmittance left, at 751, 777, 870 nm: "
         + ", ".join(f"{min(q['gas'][n] for q in Q.values()):.3f}-{max(q['gas'][n] for q in Q.values()):.3f}"
                     for n in fn.NIR)]
    for size in (.5, 1):
        a = np.array([[R.per_pct(c, g, size=size) for g in ("short", "long", "all")] for c in CYCLES])
        d = 1e5 * (a[:, 0] + a[:, 1] - a[:, 2])
        an = np.array([[R.per_pct(c, g, "box_angstrom", size) for g in ("short", "long", "all")]
                       for c in CYCLES])
        L.append(f"  short + long - all, per 1 %, steps of {size} %: at {SHOW} mean "
                 + " ".join(f"{d[:, j].mean():+.1f}" for j in k) + "; rms at 442 "
                 f"{np.sqrt((d[:, R.at(442)]**2).mean()):.1f} against all {1e5 * a[:, 2, R.at(442)].mean():+.1f}; "
                 f"angstrom {(an[:, 0] + an[:, 1] - an[:, 2]).mean():+.3f}")
    L += ["", "BASE: brdf/(t_sol t_sen) at 442 nm " + ms([q["fac"][R.at(442)] for q in Q.values()], "+.3f"),
          "  Lt' as a reflectance at 751, 777, 870 nm (mean): " + ", ".join(
              f"{np.mean([np.pi * q['Ltp'][n] / (S.at('f0', n)[0] * q['fmu']) for q in Q.values()]):.4f}"
              for n in fn.NIR)]
    for m in (*MECH, EXTRA):
        d = [P[(c, m)] for c in CYCLES]
        s, l = np.array([x["short"] for x in d]), np.array([x["long"] for x in d])
        lim = D_RHO * np.minimum(LIMIT["short"] / s, LIMIT["long"] / l)
        L += ["", f"{m.upper()}, per D_rho(442) = {D_RHO}",
              "  D_rho (1e-3) at " + str(SHOW + fn.NIR) + ": "
              + " ".join(f"{1e3 * v:.3f}" for v in S.drho(m, SHOW + fn.NIR)),
              f"  % of Lt': short {ms(s)}, long {ms(l)}",
              f"  D_rho(442) at which a step leaves the runs (short {LIMIT['short']:.0f} %, long "
              f"{LIMIT['long']:.0f} %): {ms(lim, '+.4f')}",
              "  1e-5 sr^-1 at " + str(SHOW)]
        for lab, key in (("direct", "direct"), ("aerosol step", "aer"), ("net", "net"),
                         ("net, by all + short", "net2")):
            y = 1e5 * np.array([x[key] for x in d])[:, k]
            L.append(f"    {lab:20s} all 16 " + " ".join(f"{v:+6.1f}" for v in y.mean(0))
                     + "   sd " + " ".join(f"{v:4.1f}" for v in y.std(0, ddof=1)))
            L.append(f"    {'':20s} near 8 " + " ".join(f"{v:+6.1f}" for v in y[isn].mean(0))
                     + "   far 8 " + " ".join(f"{v:+6.1f}" for v in y[~isn].mean(0)))
        px = 1e5 * np.array([predict(c, m, Q[c], R, S, "px")["net"] for c in CYCLES])[:, k]
        L.append(f"    {'net, fitted pixel':20s} all 16 " + " ".join(f"{v:+6.1f}" for v in px.mean(0))
                 + "   sd " + " ".join(f"{v:4.1f}" for v in px.std(0, ddof=1)))
        for lab, key in (("", "net"), (" (by all + short)", "net2")):
            z = summary(P, m, R, key)
            L.append(f"  numbers{lab}:")
            for n, v in z.items():
                f = "+.4f" if n == "aot_865" else "+.3f" if n == "angstrom" else "+.2f" if n != "net442" else "+.1f"
                L.append(f"    {n:14s} {ms(v, f)}   near {np.nanmean(v[isn]):{f}}, far {np.nanmean(v[~isn]):{f}}")
        z = summary(P, m, R)["net442"]
        L.append("  D_rho(442) needed for " + ", ".join(
            f"{t:.0f}e-5: {D_RHO * t / z.mean():.4f} (cycles {D_RHO * t / z.max():.4f} to "
            f"{D_RHO * t / z.min():.4f})" if z.min() > 0 else
            f"{t:.0f}e-5: {D_RHO * t / z.mean():.4f} from the mean, not reached in "
            f"{int((z <= 0).sum())} of 16 cycles" for t in TARGETS)
                 + f"; Marshak et al. {MARSHAK[0]}-{MARSHAK[1]}")
        L.append(f"  per cycle, net 442 / 672 (1e-5), angstrom: " + "; ".join(
            f"{c[0]}/{c[1]} {1e5 * P[(c, m)]['net'][R.at(442)]:+.0f}/{1e5 * P[(c, m)]['net'][R.at(672)]:+.0f} "
            f"{P[(c, m)]['ang']:+.3f}" for c in CYCLES))
    L += ["", "TELLING THEM APART (values of the 16 cycles; overlap = the ranges meet)"]
    A, B = (summary(P, m, R) for m in MECH)
    for n in ("net442", "angstrom", "aot_865"):
        a, b = A[n], B[n]
        gap = max(a.min() - b.max(), b.min() - a.max())
        f = "+.1f" if n == "net442" else "+.4f"
        L.append(f"  {n:9s} per 0.001: adjacency {a.min():{f}} to {a.max():{f}}; thin cloud {b.min():{f}} "
                 f"to {b.max():{f}}; {'overlap' if gap <= 0 else 'apart'}; difference of the means over "
                 f"the joint sd {(a.mean() - b.mean()) / np.hypot(a.std(ddof=1), b.std(ddof=1)):+.1f}")
    L.append("  Ratios of the means (95 %, cycles resampled); the aerosol per 100e-5 sr^-1 at 442 nm:")
    for m in MECH:
        y = 1e5 * np.array([P[(c, m)]["net"] for c in CYCLES])
        z = summary(P, m, R)
        b = y[:, R.at(442)]
        L.append(f"    {m}: 351/442 {ratio(y[:, R.at(351)], b)}; 400/442 {ratio(y[:, R.at(400)], b)}; "
                 f"490/442 {ratio(y[:, R.at(490)], b)}; 555/442 {ratio(y[:, R.at(555)], b)}; "
                 f"672/442 {ratio(y[:, R.at(672)], b)}")
        L.append(f"      angstrom {ratio(z['angstrom'], b, 100)}; aot_865 {ratio(z['aot_865'], b, 100)}; "
                 f"log-log slope of the mean, 400-500 nm {loglog(R.wave, y.mean(0)):+.2f}")
    L += ["", "HOW MUCH DEPENDS ON THE COLOUR: D_rho = 0.001 (lambda/442)^k, means of 16 cycles",
          "     k  short %  long %   net at " + str(SHOW) + "   angstrom  aot_865  (sd of net 442)"]
    for t in TILTS:
        d = [predict(c, t, Q[c], R, S) for c in CYCLES]
        y = 1e5 * np.array([x["net"] for x in d])[:, k]
        L.append(f"  {t:+4.1f}  {np.mean([x['short'] for x in d]):6.2f}  {np.mean([x['long'] for x in d]):6.2f}   "
                 + " ".join(f"{v:+6.1f}" for v in y.mean(0))
                 + f"   {np.mean([x['ang'] for x in d]):+.3f}  {np.mean([x['aot'] for x in d]):+.4f}  "
                 f"({y[:, SHOW.index(442)].std(ddof=1):.1f})")
    L += ["", "MIXTURES, a share x of D_rho(442) from thin cloud (means): x, net 442, 672/442, angstrom, aot_865"]
    for x in (0, .1, .25, .5, .75, 1):
        y = np.mean([(1 - x) * P[(c, MECH[0])]["net"] + x * P[(c, MECH[1])]["net"] for c in CYCLES], axis=0)
        L.append(f"  {x:.2f}  {1e5 * y[R.at(442)]:+5.1f}  {y[R.at(672)] / y[R.at(442)]:+.3f}  "
                 f"{((1 - x) * A['angstrom'] + x * B['angstrom']).mean():+.3f}  "
                 f"{((1 - x) * A['aot_865'] + x * B['aot_865']).mean():+.4f}")
    L.append(f"  angstrom is unchanged at x = "
             f"{A['angstrom'].mean() / (A['angstrom'].mean() - B['angstrom'].mean()):.2f}")
    L += ["", "FENG AND HU (2016), MODIS-Aqua: Rrs(443) up, Rrs(547) down, Rrs(667) down, aot up, angstrom down"]
    for m in (*MECH, EXTRA):
        y = np.mean([P[(c, m)]["net"] for c in CYCLES], axis=0)
        z = summary(P, m, R)
        L.append(f"  {m:18s} " + ", ".join(f"Rrs({b}) {'up' if y[R.at(b)] > 0 else 'down'}"
                                           for b in (442, 547, 667))
                 + f", aot {'up' if z['aot_865'].mean() > 0 else 'down'}, angstrom "
                   f"{'up' if z['angstrom'].mean() > 0 else 'down'}; 1e-5 at 442, 547, 667: "
                 + " ".join(f"{1e5 * y[R.at(b)]:+.1f}" for b in (442, 547, 667))
                 + f"; cycles with Rrs(547) down {sum(P[(c, m)]['net'][R.at(547)] < 0 for c in CYCLES)}, "
                 f"Rrs(667) down {sum(P[(c, m)]['net'][R.at(667)] < 0 for c in CYCLES)} of 16")
    return "\n".join(L)


# ── figure ────────────────────────────────────────────────────────────────────

COL = {"adjacency": "#257de0", "thin cloud": "#f47230"}
PART = {"direct": ("#84b9f3", "direct term"), "aer": ("#00a07f", "aerosol step"), "net": ("#222222", "net change")}


def fig_predict(P: dict, R: fn.Response, S: Sensor):
    """The added light, and the parts of the change of Rrs for each mechanism."""
    with plt.rc_context(frs.RC):
        fig, ax = plt.subplots(1, 3, figsize=(16.5, 5.2), constrained_layout=True)
        w = np.unique(np.concatenate([R.wave, S.w[(S.w > 700) & (S.w <= 880)]]))
        w = w[(w >= 350)]
        for m in MECH:
            ax[0].plot(w, 1e3 * S.drho(m, w), color=COL[m], lw=2.4, label=m)
            ax[0].plot(fn.NIR, 1e3 * S.drho(m, fn.NIR), "o", color=COL[m], ms=8, mec="white")
        ax[0].axvspan(748, 782, color="0.92", lw=0, zorder=0)
        ax[0].axvspan(862, 873, color="0.92", lw=0, zorder=0)
        ax[0].text(785, 1.75, "aerosol\nbands", fontsize=11, color="0.3", ha="left", va="top")
        ax[0].set(xlabel="wavelength (nm)", ylabel=r"added $\Delta\rho$ ($10^{-3}$)", ylim=(0, None))
        ax[0].legend(frameon=False, fontsize=12, loc="upper center")
        v = (R.wave >= 350) & (R.wave <= 700)
        for a, m in zip(ax[1:], MECH):
            for key, (c, lab) in PART.items():
                y = 1e5 * np.array([P[(cy, m)][key] for cy in CYCLES])[:, v]
                a.fill_between(R.wave[v], y.min(0), y.max(0), color=c, alpha=.15, lw=0)
                a.plot(R.wave[v], y.mean(0), color=c, lw=2.6 if key == "net" else 2, label=lab)
            a.axhline(0, color="0.5", lw=.8)
            a.set_title(m + r", $\Delta\rho$(442) = 0.001", loc="left", fontsize=14)
            a.set(xlabel="wavelength (nm)",
                  ylabel=r"change of Rrs ($10^{-5}$ sr$^{-1}$)")
        lo = min(a.get_ylim()[0] for a in ax[1:])
        hi = max(a.get_ylim()[1] for a in ax[1:])
        for a in ax[1:]:
            a.set_ylim(lo, hi)
        ax[1].legend(frameon=False, fontsize=12)
    return fig


def main():
    """The predictions, the report and the figure."""
    lr.matchup_row(*CYCLES[0])                     # fill the table cache once, before the fork
    R, S = fn.Response(), Sensor()
    Q = {c: cycle_state(c, R, S) for c in CYCLES}
    P = {(c, m): predict(c, m, Q[c], R, S) for c in CYCLES for m in (*MECH, EXTRA)}
    txt = report_text(P, Q, R, S)
    REPORT.write_text(txt + "\n")
    print(txt)
    np.savez(NPZ, wave=R.wave, cycles=np.array([f"{a}_{b}" for a, b in CYCLES]),
             near=np.array([c in NEAR for c in CYCLES]),
             **{f"{m.replace(' ', '_')}_{k}": np.array([P[(c, m)][k] for c in CYCLES])
                for m in MECH for k in ("direct", "aer", "net", "ang", "aot")})
    fig = fig_predict(P, R, S)
    fig.savefig(FIG, dpi=170)
    plt.close(fig)
    print(f"✓ {REPORT}\n✓ {NPZ}\n✓ {FIG}")


if __name__ == "__main__":
    main()
