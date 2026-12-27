"""
The aerosol products of PACE and Aqua MODIS
(``papers/bbp/prompts/modis_compare.md``, Execution prompt 9).

Both files give the optical thickness in the near infrared (``aot_865`` of
PACE, ``aot_869`` of MODIS) and the Ångström exponent, labelled "443 to 865 nm"
in both. MODIS's thickness is moved to 865 nm with its own exponent (a change
below 1 %). The products are:

    tau   aerosol optical thickness at 865 nm, in 10⁻³
    alpha Ångström exponent, in 10⁻²
    t443  optical thickness at 443 nm from the two, in 10⁻³

As in :mod:`modis_compare`, ``P_``, ``M_`` and ``D_`` are PACE, MODIS and
PACE − MODIS, near and far refer to PACE's ``back`` (< 20°, > 50°), and Rrs is
in 10⁻⁵ sr⁻¹.

Usage:
    python modis_aerosol.py     # all tables, and figs/fig_modis_aerosol.png
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import fig_atmcorr as fat         # sibling module: the partial correlation
import modis_compare as mc        # sibling module: the table and the offsets
import modis_depend as md         # sibling module: helpers
from pab.pace import flags as l2f

# ── constants ─────────────────────────────────────────────────────────────────

AER = ("tau", "alpha", "t443")
RRS = (412, 443, 547, 667)
SEED = mc.SEED
N_BOOT_FIT = 80
FIG = mc.fa.DEFAULT_OUT_DIR / "fig_modis_aerosol.png"


# ── data ──────────────────────────────────────────────────────────────────────

def load() -> pd.DataFrame:
    """The table with ``P_, M_, D_`` of the aerosol products.

    They are divided by 1e5, because the offset functions of
    :mod:`modis_compare` multiply by it.
    """
    t = md.load()
    tau_m = t["aot_869"] * (865 / 869) ** -t["m_angstrom"]
    for s, tau, alpha in (("P", t["aot_865"], t["angstrom"]), ("M", tau_m, t["m_angstrom"])):
        t[f"{s}_tau"] = tau * 1e3 / 1e5
        t[f"{s}_alpha"] = alpha * 1e2 / 1e5
        t[f"{s}_t443"] = tau * (443 / 865) ** -alpha * 1e3 / 1e5
    for k in AER:
        t[f"D_{k}"] = t[f"P_{k}"] - t[f"M_{k}"]
    return t


# ── analyses ──────────────────────────────────────────────────────────────────

def agreement(t: pd.DataFrame, rng) -> pd.DataFrame:
    """The two sensors against each other, over all matchups."""
    rows = []
    for k in AER:
        d = t[[f"D_{k}"]].to_numpy() * 1e5
        rows.append({"product": k, "PACE": t[f"P_{k}"].median() * 1e5,
                     "MODIS": t[f"M_{k}"].median() * 1e5,
                     "PACE - MODIS": md.text(np.median(d), md.boot_med(d, rng), 1),
                     "p16": np.percentile(d, 16), "p84": np.percentile(d, 84),
                     "rho": spearmanr(t[f"P_{k}"], t[f"M_{k}"])[0]})
    return pd.DataFrame(rows).round(2)


def against_back(t: pd.DataFrame) -> pd.DataFrame:
    """Medians of PACE, MODIS and the difference in bins of PACE ``back``."""
    out = []
    for k in AER:
        for s in "PMD":
            r = mc.fo.frs.binned_boot(t["back"], t[f"{s}_{k}"] * 1e5, mc.BACK_EDGES)
            out.append(pd.Series([f"{m:.0f} ({a:.0f}, {b:.0f})" for m, a, b in
                                  zip(r["med"], r["b16"], r["b84"])], name=f"{s} {k}"))
    out.insert(0, pd.Series([f"{a}-{b}" for a, b in
                             zip(mc.BACK_EDGES[:-1], mc.BACK_EDGES[1:])], name="back"))
    return pd.concat(out, axis=1)


def partials(t: pd.DataFrame) -> pd.DataFrame:
    """Spearman ρ of D(Rrs) with D(tau) and D(alpha), plain and at fixed ``back``."""
    bad = np.any([l2f.is_set(t["m_l2_flags"].astype("int64"), f) for f in md.FLAGS], 0)
    rows = []
    for name, u in (("all", t), ("back < 50", t[t["back"] < 50]), ("near", t[t["near"]]),
                    ("far", t[t["far"]]), ("no flags", t[~bad])):
        for k in AER:
            row = {"sample": name, "n": len(u), "with": k}
            for b in RRS:
                r, p = fat.partial_spearman(u[f"D_{k}"], u[f"D_{b}"], u["back"])
                row[f"{b}"] = f"{spearmanr(u[f'D_{k}'], u[f'D_{b}'])[0]:+.2f} / {r:+.2f} ({p:.0e})"
            rows.append(row)
    return pd.DataFrame(rows)


def fit_aerosol(t: pd.DataFrame, rng, bands=RRS) -> pd.DataFrame:
    """ΔD with the aerosol differences as terms of the fit.

    Median regression of D(Rrs) on near, between (against far) and a constant;
    then with D(tau), with D(alpha), and with both. The coefficient of near is
    ΔD at equal aerosol differences.
    """
    group = np.column_stack([t["near"], ~t["near"] & ~t["far"], np.ones(len(t))]).astype(float)
    tau, alpha = (t[[f"D_{k}"]].to_numpy() * 1e5 for k in ("tau", "alpha"))
    rows = []
    for name, x in (("none", []), ("tau", [tau]), ("alpha", [alpha]), ("both", [tau, alpha])):
        x = np.column_stack([group, *x])
        row = {"terms": name}
        for b in bands:
            y = t[f"D_{b}"].to_numpy() * 1e5
            i = rng.integers(0, len(t), (N_BOOT_FIT, len(t)))
            c, boot = mc.median_fit(x, y), np.array([mc.median_fit(x[j], y[j]) for j in i])
            row[f"dD {b}"] = md.text(c[0], boot[:, 0], 1 if b > 600 else 0)
            if name == "both":
                row[f"per 0.01 tau {b}"] = md.text(c[3] * 10, boot[:, 3] * 10, 1)
                row[f"per 0.1 alpha {b}"] = md.text(c[4] * 10, boot[:, 4] * 10, 1)
        rows.append(row)
    return pd.DataFrame(rows)


def equal_aerosol(t: pd.DataFrame, rng) -> pd.DataFrame:
    """ΔD of the matchups whose aerosol agrees between the sensors, and of the rest.

    "Agrees" is |D(tau)| and |D(alpha)| both below their medians over all matchups.
    """
    a = t["D_tau"].abs() * 1e5
    b = t["D_alpha"].abs() * 1e5
    ok = (a < a.median()) & (b < b.median())
    print(f"equal aerosol: |D tau| < {a.median():.0f}e-3 and |D alpha| < {b.median():.0f}e-2")
    rows = []
    for name, u in (("equal aerosol", t[ok]), ("the others", t[~ok]),
                    ("MODIS back <= 38", t[t["m_back"] <= 38]),
                    ("MODIS back > 38", t[t["m_back"] > 38])):
        rows += md.rows_of(name, u, rng, RRS, 1)[:1]
        rows += md.rows_of("", u, rng, AER, 1)[:1]
    r = pd.DataFrame(rows)
    # the Rrs and the aerosol rows side by side
    x, y = r.iloc[::2].reset_index(drop=True), r.iloc[1::2].reset_index(drop=True)
    return pd.concat([x[["sample", "near", "far", *map(str, RRS)]], y[list(AER)]], axis=1)


def report() -> str:
    """All tables of prompt 9; also draws :data:`FIG`."""
    t = load()
    rng = np.random.default_rng(SEED)
    out = lambda d: d.to_string(index=False)
    L = ["tau, t443 in 1e-3; alpha in 1e-2; Rrs in 1e-5 sr-1; bootstrap 16-84 %; "
         "* the 95 % range leaves out zero",
         "", f"All {len(t)} matchups", out(agreement(t, rng)),
         "", "Against PACE back", out(against_back(t))]

    def table(o: dict) -> str:
        """PACE's and MODIS's near - far, and their difference."""
        return out(pd.DataFrame([{"product": k, "PACE near-far": md.text(*o[k]["dP"], 0),
                                  "MODIS near-far": md.text(*o[k]["dM"], 0),
                                  "PACE - MODIS": md.text(*o[k]["dD"], 0)} for k in o]))
    L += ["", "Near minus far, pooled", table(mc.offsets_pooled(t, AER))]
    for n_min in (3, 1):
        o, n = mc.offsets_float(t, AER, n_min=n_min)
        L += ["", f"Near minus far, per float, at least {n_min}: {n} floats", table(o)]
    L += ["", "Near minus far within floats (least squares, a constant per float)",
          out(mc.split_within(t, AER, water=False))]
    # the same two sensors, by MODIS's own angle
    s = t.assign(back=t["m_back"])
    L += ["", "Near minus far of MODIS's own back, pooled (near < 20, far > 50)",
          table(mc.offsets_pooled(s, AER))]
    L += ["", "D(Rrs) with D(aerosol): Spearman / partial at fixed PACE back (p)", out(partials(t)),
          "", "dD of Rrs with the aerosol differences in the fit",
          fit_aerosol(t, rng).T.to_string(header=False),
          "", "dD of Rrs and of the aerosol", out(equal_aerosol(t, rng))]
    figure(t)
    return "\n".join(L + [f"✓ {FIG}"])


# ── figure ────────────────────────────────────────────────────────────────────

def figure(t: pd.DataFrame) -> None:
    """Both products against PACE ``back``, their difference, and D(443) against it."""
    blue, orange, grey = "#2a78d6", "#eb6834", "#898781"
    fig, axs = plt.subplots(2, 3, figsize=(14, 8))
    for i, (k, f, name, lim, dlim) in enumerate((
            ("tau", 1e2, "τ(865)", (0, 0.14), (-0.06, 0.05)),
            ("alpha", 1e3, "Ångström exponent", (0, 1.8), (-1.3, 1.3)))):
        def binned(ax, y, color, label, marker="o"):
            r = mc.fo.frs.binned_boot(t["back"], y, mc.BACK_EDGES).dropna()
            x = [t["back"][(t["back"] >= a) & (t["back"] < b)].median()
                 for a, b in zip(r["lo"], r["hi"])]
            ax.errorbar(x, r["med"], [r["med"] - r["b16"], r["b84"] - r["med"]], fmt=marker + "-",
                        color=color, ms=5, lw=1.6, label=label, zorder=3)
        binned(axs[i, 0], t[f"P_{k}"] * f, blue, "PACE")
        binned(axs[i, 0], t[f"M_{k}"] * f, orange, "MODIS", "s")
        axs[i, 0].set(ylim=lim, ylabel=name)
        d = t[f"D_{k}"] * f
        axs[i, 1].plot(t["back"], d, ".", color=grey, ms=3.5, alpha=0.45, mew=0)
        binned(axs[i, 1], d, blue, None)
        axs[i, 1].set(ylim=dlim, ylabel=f"PACE − MODIS, {name}")
        axs[i, 1].axhline(0, color="k", lw=0.8)
        for ax in axs[i, :2]:
            ax.set(xlim=(0, 80), xlabel="PACE back (deg)")
            for x in (mc.NEAR_MAX, mc.FAR_MIN):
                ax.axvline(x, color=grey, lw=0.8, ls=":")
        # D(443) against the aerosol difference, near and far, in five equal groups
        ax = axs[i, 2]
        edges = np.quantile(d, np.linspace(0, 1, 6))
        edges[-1] += 1e-9
        for sel, color, lab in ((t["near"], orange, "near (< 20°)"), (t["far"], blue, "far (> 50°)")):
            y = t["D_443"] * 1e5
            ax.plot(d[sel], y[sel], ".", color=color, ms=4, alpha=0.35, mew=0)
            r = mc.fo.frs.binned_boot(d[sel], y[sel], edges, n_min=10).dropna()
            x = [d[sel & (d >= a) & (d < b)].median() for a, b in zip(r["lo"], r["hi"])]
            ax.errorbar(x, r["med"], [r["med"] - r["b16"], r["b84"] - r["med"]], fmt="o-",
                        color=color, ms=5, lw=1.6, label=lab, zorder=3)
        ax.axhline(0, color="k", lw=0.8)
        ax.set(xlim=dlim, ylim=(-250, 300), xlabel=f"PACE − MODIS, {name}",
               ylabel=r"PACE − MODIS, Rrs(443) ($10^{-5}$ sr$^{-1}$)")
    axs[0, 0].legend(frameon=False)
    axs[0, 2].legend(frameon=False)
    for ax in axs.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG, dpi=200)
    plt.close(fig)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    """Print the report and draw the figure."""
    print(report())


if __name__ == "__main__":
    main()
