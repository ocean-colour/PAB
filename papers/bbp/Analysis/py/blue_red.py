"""The red difference of the blue fits: observed minus predicted red Rrs
(``papers/bbp/prompts/bbp_fits_600nm.md``, Blue fits prompt 8).

The blue fit saw 400–588 nm. Its posterior predicts Rrs at the 60 bands at
613–699 nm, and the red difference is what the red detector measured minus that
prediction. This module gives its distribution, what it follows (``back`` or the
cross-track pixel), its spectrum, and how often the prediction's 16–84 %
interval holds the observation. The matchups are those of the test
(``blue_table.keep_in_test``). Differences are in 1e-5 sr⁻¹ in the report;
intervals are 95 % ranges from resampling floats.

Usage: ``python blue_red.py`` (reads the caches of ``blue_table.py full``)
"""

from __future__ import annotations

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import blue_table as bt
import fig_offset as fo
import fig_red_scan as frs

SEED = 20261227
N_BOOT = 2000
UNIT = 1e5
#: Shown bands of the spectrum table (nm).
TABLE_WAVES = (613, 620, 630, 640, 650, 660, 672, 683, 699)
#: Bands at and beyond this hold the fluorescence peak; left out of the shape fits.
FL_START = 673.0
#: Coarse cells of the joint table and of the additive model.
BACK_CELLS = (0, 20, 30, 40, 50, 90)
IY_CELLS = (0, 300, 500, 750, 1000, frs.IY_MAX)
REPORT = bt.STORE / "blue_red_report.txt"
FIG_DIFF = bt.FIG_DIR / "fig_blue_red_difference.png"
FIG_SPEC = bt.FIG_DIR / "fig_blue_red_spectrum.png"


def load() -> tuple[pd.DataFrame, dict]:
    """The table and the spectra of the matchups of the test, with the red
    differences in 1e-5 sr⁻¹ (``d``) and the standard fit's own (``d_std``)."""
    t = bt.load_full()
    z = np.load(bt.FULL_SPECTRA)
    if not np.array_equal(z["matchup_id"], t.matchup_id.to_numpy(str)):
        raise RuntimeError("table and spectra are not in the same order")
    keep = bt.keep_in_test(t).to_numpy()
    sp = {k: z[k][keep].astype(float) for k in ("obs", "sig", "std_med", "blue_med")}
    sp["wave"] = z["wave"]
    t = t[keep].reset_index(drop=True)
    t = t.copy()        # one block again, after the many columns of the csv
    t["d"], t["d_std"] = t.red_diff * UNIT, t.red_resid_std * UNIT
    red = sp["wave"] > bt.CUT
    # the mean residual over the red bands in units of the Rrs uncertainty
    for s, k in (("blue", "blue_med"), ("std", "std_med")):
        t[f"zres_{s}"] = ((sp["obs"] - sp[k]) / sp["sig"])[:, red].mean(axis=1)
    t["date"] = pd.to_datetime(t.time_start, format="mixed", utc=True).dt.tz_localize(None)
    return t, sp


def boot_diff(t: pd.DataFrame, a, b=None, col: str = "d") -> tuple[float, float, float]:
    """Median of ``col`` over ``a`` (minus that over ``b``), 95 % range over floats."""
    rng = np.random.default_rng(SEED)
    code, fl = pd.factorize(t.wmo)
    y = t[col].to_numpy()
    ia, ib = np.flatnonzero(a), None if b is None else np.flatnonzero(b)
    f = lambda i: np.median(y[i])  # noqa: E731
    val = f(ia) - (0 if ib is None else f(ib))
    out = np.empty(N_BOOT)
    for k in range(N_BOOT):
        n = np.bincount(rng.integers(0, len(fl), len(fl)), minlength=len(fl))[code]
        out[k] = f(np.repeat(ia, n[ia])) - (0 if ib is None else f(np.repeat(ib, n[ib])))
    return (val, *np.percentile(out, [2.5, 97.5]))


def fmt(v) -> str:
    """``value (lo, hi)``."""
    return f"{v[0]:+.1f} ({v[1]:+.1f}, {v[2]:+.1f})"


def groups(t: pd.DataFrame) -> dict[str, pd.Series]:
    """Rows of the distribution table."""
    near, mid = t.back < fo.NEAR_MAX, t.zone == "mid-swath"
    return {"all": near | True, "low edge": t.zone == "low edge", "mid-swath": mid,
            "high edge": t.zone == "high edge", "near": near,
            "far, back > 50": t.back > bt.TEST_FAR_MIN,
            "oligotrophic": t.bbp_argo.between(*bt.OLIGO, inclusive="left")}


# ── back or scan pixel ────────────────────────────────────────────────────────

def additive_model(t: pd.DataFrame) -> str:
    """Variance of the red difference that ``back``, ``iy`` and the date explain.

    Ordinary least squares on cell indicators (:data:`BACK_CELLS`,
    :data:`IY_CELLS`, calendar quarters), with log Argo bbp(700) and the log
    predicted red level always in. ``d`` is clipped to its 1–99 % range.
    """
    y = t.d.clip(*t.d.quantile([0.01, 0.99])).to_numpy()
    ind = lambda c: pd.get_dummies(c, drop_first=True).to_numpy(float)  # noqa: E731
    base = np.column_stack([np.ones(len(t)), np.log(t.bbp_argo), np.log(t.cont_pred)])
    X = {"back": ind(pd.cut(t.back, BACK_CELLS, right=False)),
         "iy": ind(pd.cut(t.iy, IY_CELLS, right=False)),
         "date": ind(t.date.dt.to_period("Q"))}

    def r2(*names):
        A = np.column_stack([base] + [X[n] for n in names])
        r = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
        return 1 - r.var() / y.var()

    full = r2(*X)
    return (f"R2: levels only {r2():.3f}, all three {full:.3f}; added to the levels: "
            + ", ".join(f"{n} {r2(n) - r2():.3f}" for n in X)
            + "; lost when dropped from all: "
            + ", ".join(f"{n} {full - r2(*[k for k in X if k != n]):.3f}" for n in X))


def within_floats(t: pd.DataFrame) -> list[str]:
    """``back`` against the scan pixel within floats, where the water is similar.

    Medians per float (≥ 3 matchups in each group), then the median over floats;
    and a least-squares fit of ``d`` with one constant per float and cells in
    ``back`` and ``iy`` together, relative to back ≥ 50 and iy < 300.
    """
    rng = np.random.default_rng(SEED)
    near, mid = t.back < fo.NEAR_MAX, t.zone == "mid-swath"
    far, low = t.back > fo.FAR_MIN, t.zone == "low edge"
    L = ["\nwithin floats (>= 3 matchups in each group), median over floats"]
    for name, a, b in (("near - far", near, far), ("mid-swath: near - not near", mid & near, mid & ~near),
                       ("not near: mid-swath - low edge", mid & ~near, low & ~near)):
        A, B = (t[m].groupby("wmo").d.agg(["median", "size"]) for m in (a, b))
        j = A[A["size"] >= fo.N_MIN_FLOAT].join(B[B["size"] >= fo.N_MIN_FLOAT], how="inner", rsuffix="_b")
        v = (j["median"] - j["median_b"]).to_numpy()
        bs = np.median(v[rng.integers(0, len(v), (N_BOOT, len(v)))], axis=1)
        L.append(f"  {name:32s}{fmt((np.median(v), *np.percentile(bs, [2.5, 97.5])))}  {len(v)} floats")

    y = t.d.clip(*t.d.quantile([0.01, 0.99])).to_numpy()
    B = pd.get_dummies(pd.cut(t.back, BACK_CELLS, right=False)).iloc[:, :-1]
    P = pd.get_dummies(pd.cut(t.iy, IY_CELLS, right=False)).iloc[:, 1:]
    code, fl = pd.factorize(t.wmo)

    def solve(cols, n):
        """Weighted within-float least squares; ``n`` repeats of each float."""
        X = np.column_stack([c.to_numpy(float) for c in cols])
        cnt = np.bincount(code, minlength=len(fl))[:, None]
        dm = lambda Z: Z - (np.stack([np.bincount(code, z, len(fl)) for z in Z.T], 1) / cnt)[code]  # noqa: E731
        Xd, yd, w = dm(X), dm(y[:, None])[:, 0], np.sqrt(n[code])
        c = np.linalg.lstsq(Xd * w[:, None], yd * w, rcond=None)[0]
        return c, 1 - ((yd - Xd @ c) ** 2).sum() / (yd**2).sum()

    one = np.ones(len(fl))
    c, full = solve([B, P], one)
    bs = np.array([solve([B, P], np.bincount(rng.integers(0, len(fl), len(fl)),
                                             minlength=len(fl)).astype(float))[0] for _ in range(500)])
    for k, (lab, v) in enumerate(zip([f"back {i}" for i in B] + [f"iy {i}" for i in P], c)):
        L.append(f"  joint fit, {lab:20s}{fmt((v, *np.percentile(bs[:, k], [2.5, 97.5])))}")
    L.append(f"  within-float R2: back alone {solve([B], one)[1]:.3f}, iy alone {solve([P], one)[1]:.3f}, "
             f"both {full:.3f}")
    return L


def follow_report(t: pd.DataFrame, cond, name: str) -> list[str]:
    """The comparisons that separate ``back`` from the scan pixel."""
    near, mid = t.back < fo.NEAR_MAX, t.zone == "mid-swath"
    o = np.ones(len(t), bool) if cond is None else cond
    L = [f"\n{name}"]
    L.append(f"  mid-swath near       {fmt(boot_diff(t, o & mid & near))}  n {int((o & mid & near).sum())}")
    L.append(f"  mid-swath not near   {fmt(boot_diff(t, o & mid & ~near))}  n {int((o & mid & ~near).sum())}")
    L.append(f"  their difference     {fmt(boot_diff(t, o & mid & near, o & mid & ~near))}")
    far = t.back > fo.FAR_MIN
    for z in frs.ZONES:
        m = o & far & (t.zone == z)
        L.append(f"  back > 40, {z:10s}{fmt(boot_diff(t, m))}  n {int(m.sum())}, "
                 f"median back {t.back[m].median():.0f}")
    L.append("  back > 40, mid - low " + fmt(boot_diff(
        t, o & far & mid, o & far & (t.zone == "low edge"))))
    L.append("  back > 40, high - low " + fmt(boot_diff(
        t, o & far & (t.zone == "high edge"), o & far & (t.zone == "low edge"))))
    tab = t[o].pivot_table(index=pd.cut(t.back[o], BACK_CELLS, right=False),
                           columns=pd.cut(t.iy[o], IY_CELLS, right=False), values="d",
                           aggfunc=["median", "size"], observed=False)
    txt = pd.DataFrame({c: [f"{m:5.1f} ({int(n)})" if n >= frs.N_MIN_BIN else "-" for m, n in
                            zip(tab["median"][c], tab["size"][c])]
                        for c in tab["median"]}, index=tab.index)
    L.append("  median by back (rows) and iy (columns):\n" + txt.to_string())
    return L


# ── the spectrum ──────────────────────────────────────────────────────────────

def spectra_medians(t: pd.DataFrame, sp: dict) -> dict:
    """Median observed − predicted per band for near and far (68 % ranges over
    floats), the near − far offset of ``fig_offset``, and the shape fits."""
    rng = np.random.default_rng(SEED)
    red = sp["wave"] > bt.CUT
    w = sp["wave"][red]
    diff = (sp["obs"] - sp["blue_med"])[:, red] * UNIT
    code, fl = pd.factorize(t.wmo)
    out = {"wave": w, "med": {}, "boot": {}, "pred": {}}
    masks = {"near": (t.back < fo.NEAR_MAX).to_numpy(),
             "far": (t.back > bt.TEST_FAR_MIN).to_numpy()}
    draws = [np.bincount(rng.integers(0, len(fl), len(fl)), minlength=len(fl))[code]
             for _ in range(500)]
    for g, m in masks.items():
        idx = np.flatnonzero(m)
        out["med"][g] = np.median(diff[idx], axis=0)
        out["pred"][g] = np.median(sp["blue_med"][:, red][idx], axis=0) * UNIT
        out["boot"][g] = np.array([np.median(diff[np.repeat(idx, n[idx])], axis=0)
                                   for n in draws])
    # near minus far within floats, as the offset of additive_offset_report.md §4
    # (back < 20 minus back > 40, floats with >= 3 matchups in each): of the
    # observed Rrs, and of the part the blue fit does not predict
    pair = {k: fo.float_offsets(t, {"rrs": y}, 0, fo.NEAR_MAX)["diff"]
            for k, y in (("obs", sp["obs"][:, red] * UNIT), ("unexplained", diff))}
    out["n_floats"] = len(pair["obs"])
    out["med"]["near - far"] = np.median(pair["unexplained"], axis=0)
    out["boot"]["near - far"] = fo._boot_rows(pair["unexplained"], rng, 500)
    out["obs_boot"] = fo._boot_rows(pair["obs"], rng, 500)
    df, spec = fo.load_table()
    sa = fo.spec_analysis(df, spec)
    if not np.array_equal(sa["wave"], sp["wave"]):
        raise RuntimeError("the offset spectrum is on another grid")
    out["offset"] = np.median(pair["obs"], axis=0)
    out["offset_s4"] = sa["med"]["0–20"][red] * UNIT      # as published, for a check
    out["free"] = sa["free"][red]
    use = out["free"] & (w < FL_START)
    out["use"] = use
    out["shape"] = {}
    for g, y in out["med"].items():
        shapes = {"constant": np.ones_like(w),
                  "scale of the prediction": out["pred"]["near" if g != "far" else "far"],
                  "near - far offset": out["offset"]}
        out["shape"][g] = {}
        for k, s in shapes.items():
            a = (y[use] @ s[use]) / (s[use] @ s[use])
            rms = np.sqrt(np.mean((y[use] - a * s[use]) ** 2))
            out["shape"][g][k] = (a, rms, rms / np.sqrt(np.mean(y[use] ** 2)))
    return out


# ── the report ────────────────────────────────────────────────────────────────

def report(t: pd.DataFrame, s: dict) -> str:
    """All numbers of the prompt, as text."""
    L = [f"Red difference (618-672 nm continuum), 1e-5 sr^-1, {len(t)} matchups", "",
         f"{'':16s}   n  | difference 5 16 50 84 95 %        >0 |  ratio 16 50 84 | "
         "predicted level | standard fit's residual 50 %, >0 | mean over 613-699 nm in sigma: std blue"]
    for g, m in groups(t).items():
        d = t[m]
        L.append(f"{g:16s}{len(d):5d} | "
                 + " ".join(f"{v:6.1f}" for v in np.percentile(d.d, [5, 16, 50, 84, 95]))
                 + f"  {100 * (d.d > 0).mean():3.0f}% | "
                 + " ".join(f"{v:.2f}" for v in np.percentile(d.red_ratio, [16, 50, 84]))
                 + f" | {d.cont_pred.median() * UNIT:5.1f} | {d.d_std.median():5.1f} "
                 f"{100 * (d.d_std > 0).mean():3.0f}% | {d.zres_std.median():+.2f} "
                 f"{d.zres_blue.median():+.2f}")
    L.append("Spearman rho of the difference with: " + ", ".join(
        f"{c} {t.d.corr(t[c], method='spearman'):+.2f}" for c in
        ("back", "iy", "rrs_cont", "cont_pred", "bbp_argo", "theta_s", "airmass", "R_std", "R_blue",
         "bbp700_blue", "rrs442", "beta_blue")))
    dn = (t.date - t.date.min()).dt.days
    L.append(f"with the date {t.d.corr(dn, method='spearman'):+.2f}")
    ol = groups(t)["oligotrophic"].to_numpy()
    L += follow_report(t, None, "all matchups")
    L += follow_report(t, ol, "oligotrophic subset")
    L += within_floats(t)
    L.append("\nadditive model, all: " + additive_model(t))
    L.append("additive model, oligotrophic: " + additive_model(t[ol]))

    L.append("\nspectrum, 1e-5 sr^-1 (68 % over floats)")
    for lam in TABLE_WAVES:
        i = int(np.argmin(np.abs(s["wave"] - lam)))
        L.append(f"  {s['wave'][i]:.0f}: " + ", ".join(
            f"{g} {y[i]:5.1f} ({np.percentile(s['boot'][g][:, i], 16):.1f}, "
            f"{np.percentile(s['boot'][g][:, i], 84):.1f})" for g, y in s["med"].items())
            + f" | predicted near {s['pred']['near'][i]:.1f}, far {s['pred']['far'][i]:.1f}"
            f" | near - far offset of Rrs {s['offset'][i]:.1f} (section 4: {s['offset_s4'][i]:.1f})")
    cont = np.isin(s["wave"], fo.RED_CONT_BANDS)
    b = s["boot"]["near - far"][:, cont].mean(axis=1)
    L.append(f"near - far within {s['n_floats']} floats, continuum: observed "
             f"{s['offset'][cont].mean():.1f}, not predicted {s['med']['near - far'][cont].mean():.1f} "
             f"(95 % {np.percentile(b, 2.5):.1f}, {np.percentile(b, 97.5):.1f})")
    L.append(f"shape fits, {int(s['use'].sum())} gas-free bands below {FL_START:.0f} nm: "
             "amplitude, rms left, as a fraction of the rms")
    for g, d in s["shape"].items():
        L.append(f"  {g:11s}" + "; ".join(f"{k} {a:.2f}, {r:.2f}, {f:.2f}"
                                          for k, (a, r, f) in d.items()))

    L.append("\nobserved continuum inside the 16-84 % interval of the prediction (68 % expected)")
    inside = (t.cont_obs >= t.cont_pred_lo) & (t.cont_obs <= t.cont_pred_hi)
    above = t.cont_obs > t.cont_pred_hi
    sig_p = 0.5 * (t.cont_pred_hi - t.cont_pred_lo)
    sig_c = t.sig_full
    for g, m in groups(t).items():
        z1, z2 = t.red_z[m], (t.red_diff / np.hypot(sig_p, sig_c))[m]
        L.append(f"  {g:16s} inside {100 * inside[m].mean():3.0f}%, above {100 * above[m].mean():3.0f}%; "
                 f"|z| < 1 with the noise of Rrs: bands independent {100 * (z1.abs() < 1).mean():3.0f}%, "
                 f"fully correlated {100 * (z2.abs() < 1).mean():3.0f}%; median half-width "
                 f"{sig_p[m].median() * UNIT:.1f}, noise {t.cont_sig[m].median() * UNIT:.1f} / "
                 f"{sig_c[m].median() * UNIT:.1f}")
    return "\n".join(L)


# ── figures ───────────────────────────────────────────────────────────────────

def fig_difference(t: pd.DataFrame) -> None:
    """The red difference against iy, back, the date and the red level."""
    q = pd.date_range("2024-01-01", t.date.max() + pd.offsets.QuarterBegin(startingMonth=1), freq="QS")
    level = np.quantile(t.rrs_cont, np.linspace(0, 1, 11)) * UNIT
    near, far = t.back < fo.NEAR_MAX, t.back > bt.TEST_FAR_MIN
    panels = (("iy", t.iy, np.append(np.arange(0, frs.IY_MAX, frs.IY_BIN), frs.IY_MAX),
               "Cross-track pixel iy"),
              ("back", t.back, np.arange(0, 91, 10), "back (deg)"),
              ("date", pd.Series(mdates.date2num(t.date), t.index), mdates.date2num(q), "Date"),
              ("level", t.rrs_cont * UNIT, level,
               r"Red continuum Rrs, 618–672 nm ($10^{-5}$ sr$^{-1}$)"))
    with plt.rc_context(fo.RC):
        fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.5), sharey=True, constrained_layout=True)
        for ax, (name, x, edges, lab) in zip(axes.ravel(), panels):
            ax.plot(x, t.d, ".", ms=3, color="0.75", alpha=0.6, zorder=1)
            sets = [("all", slice(None), "k", "o-")]
            if name != "back":
                sets += [("near, back < 20°", near, "C3", "s--"), ("far, back > 50°", far, "C0", "^--")]
            for lb, m, c, f in sets:
                xm, ym = x[m], t.d[m]
                b = frs.binned_boot(xm, ym, edges).dropna()
                xc = b.mid if name != "level" else [xm[(xm >= lo) & (xm < hi)].median()
                                                    for lo, hi in zip(b.lo, b.hi)]
                ax.errorbar(xc, b.med, yerr=[b.med - b.b16, b.b84 - b.med], fmt=f, color=c,
                            capsize=3, label=lb, zorder=3)
            ax.axhline(0, color="0.4", lw=0.9)
            ax.set_xlabel(lab)
            ax.set_ylim(-12, 28)
            if name == "date":
                ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
            if name == "level":
                ax.set_xlim(*np.percentile(t.rrs_cont, [0.5, 98]) * UNIT)
            if name == "back":
                ax.set_xlim(0, 80)
        for ax in axes[:, 0]:
            ax.set_ylabel("Red Rrs, observed − predicted\n" r"($10^{-5}$ sr$^{-1}$)")
        axes[0, 0].legend(fontsize=12, loc="upper right")
        n_out = int(((t.d < -12) | (t.d > 28)).sum())
        fig.suptitle(f"Red difference of the blue fits (median, 16–84 % bootstrap; "
                     f"{n_out} of {len(t)} points outside)", fontsize=15)
        fig.savefig(FIG_DIFF, dpi=140)
        plt.close(fig)


def fig_spectrum(s: dict) -> None:
    """Observed − predicted per red band, and the three shapes."""
    w, use = s["wave"], s["use"]
    colors = {"near": "C3", "far": "C0", "near - far": "C2"}
    with plt.rc_context(fo.RC):
        fig, axes = plt.subplots(1, 3, figsize=(20, 6.4), sharex=True, constrained_layout=True)
        for g in ("near", "far"):
            lo, hi = np.percentile(s["boot"][g], [16, 84], axis=0)
            axes[0].plot(w, s["med"][g], "o-", ms=4, color=colors[g], label=f"{g}, observed − predicted")
            axes[0].fill_between(w, lo, hi, color=colors[g], alpha=0.25, lw=0)
        lo, hi = np.percentile(s["boot"]["near - far"], [16, 84], axis=0)
        axes[1].plot(w, s["med"]["near - far"], "o-", ms=4, color="C2",
                     label="the part the blue fit does not predict")
        axes[1].fill_between(w, lo, hi, color="C2", alpha=0.25, lw=0)
        axes[1].plot(w, s["offset"], "k-", lw=1.5, label="offset of the observed Rrs")
        axes[1].set_title(f"near − far within {s['n_floats']} floats", fontsize=14)
        y = s["med"]["near"]
        axes[2].plot(w, y, "o", ms=5, color="C3", label="near, observed − predicted")
        for (k, sh), c, ls in zip((("constant", np.ones_like(w)),
                                   ("scale of the prediction", s["pred"]["near"]),
                                   ("near - far offset", s["offset"])), ("0.4", "C1", "k"), (":", "--", "-")):
            a, _, f = s["shape"]["near"][k]
            axes[2].plot(w, a * sh, ls, color=c, lw=1.8,
                         label=f"{k.replace(' - ', ' − ')} × {a:.2f} (left: {100 * f:.0f} %)")
        axes[2].set_title("shapes fitted to the near group", fontsize=14)
        axes[0].set_title("medians, 16–84 % over floats", fontsize=14)
        for ax in axes:
            # bands left out of the shape fits: gas absorption or fluorescence
            for lam in w[~use]:
                ax.axvspan(lam - 0.6, lam + 0.6, color="0.92", lw=0, zorder=0)
            ax.axhline(0, color="0.4", lw=0.9)
            ax.set_xlabel("Wavelength (nm)")
            ax.legend(fontsize=11)
        axes[0].set_ylabel(r"$R_{rs}$ ($10^{-5}$ sr$^{-1}$)")
        fig.savefig(FIG_SPEC, dpi=140)
        plt.close(fig)


def main() -> None:
    """Print and store the report, and draw the figures."""
    t, sp = load()
    # noise of the observed continuum if the errors of its 12 bands are fully
    # correlated: the mean sigma instead of the quadrature sum over 12
    idx = bt.red_continuum_idx(sp["wave"])
    t["sig_full"] = sp["sig"][:, idx].mean(axis=1)
    s = spectra_medians(t, sp)
    rep = report(t, s)
    REPORT.write_text(rep + "\n")
    print(rep)
    fig_difference(t)
    fig_spectrum(s)


if __name__ == "__main__":
    main()
