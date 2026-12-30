"""
L1B panels of 24 cycles: does ``CLDICE`` see what the eye sees?
(``papers/bbp/prompts/clouds.md``, Prompts/Analysis, prompt 8).

**The pairs.** Four named in the prompt; the four ``new`` pairs with the largest
and the four with the smallest absolute difference of the ``CLDICE`` fraction
within 50 km (``cf50``). 17 ``new`` pairs have a difference of exactly zero, so
the smallest four are drawn among them with a fixed seed, one pair per float.
Rrs, f, R and bbp are not used in the choice.

**The eye.** ``blind`` draws every cycle under a code letter in shuffled order,
without float, date, flags or Rrs(442): a colour composite, ``rhot``(865) and
``rhot``(1378) on scales that show faint light, and in a last column the flags.
The readings go to :data:`EYE` before ``report`` puts them next to Rrs(442).

**The figures** use ``draw_panel`` of ``papers/bbp/py/l1b_gallery.py`` on the
boxes of :mod:`cloud_l1b` (no file is downloaded), with the scale of the earlier
galleries for ``rhot``(865). ``check`` compares such a panel with ``load_panel``
where the L1B file is on disk.

Usage:
    python papers/bbp/Analysis/py/cloud_panels.py select | blind | check | figure | faint | report
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h5py
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.ndimage import binary_dilation

import cloud_flags as cf
import cloud_l1b as cl
import cloud_l1b_measures as cm
import cloud_pairs as cp
import f_table as ft
import fig_red_scan as frs
import l2gen_samescan as ls
from pab.pace import flags

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "py"))
import l1b_gallery as lg   # noqa: E402  pylint: disable=wrong-import-position
import plot_L1B as pl      # noqa: E402  pylint: disable=wrong-import-position

# ── constants ─────────────────────────────────────────────────────────────────

NAMED = ((6990686, 24, 20), (1902370, 1, 17), (3902641, 33, 32), (3902641, 44, 43))
N_EACH, SEED = 4, 20261230
HALF_KM = 50.0
EYE = cf.OUT_DIR / "cloud_panels_eye.csv"
REPORT = cf.OUT_DIR / "cloud_panels_report.txt"
BLIND = cf.OUT_DIR / "panels_blind"
FIG = frs.DEFAULT_OUT_DIR / "fig_cloud_panels.png"
PLOT = {"wave": 865.0, "half_width_km": HALF_KM, "pace_circle_km": [5, 15, 50],
        "argo_circle_km": [], "scale_km": 20.0}
NORM_1378 = (5e-4, 0.05)
C_CLOUD, C_STRAY = "#ff3da5", "#35d0ff"
GLINT = {n: flags.flag_value([n]) for n in ("HIGLINT", "MODGLINT")}


# ── selection and data ────────────────────────────────────────────────────────

def pairs() -> pd.DataFrame:
    """The 12 pairs in the order of the pages: (group, wmo, cycle_1, cycle_2)."""
    p = pd.read_csv(cp.CSV)
    n = p[p["set"] == "new"].assign(a=lambda q: q["d_cf50"].abs()).sort_values("a", kind="stable")
    big = n.iloc[::-1].drop_duplicates("wmo").head(N_EACH)
    zero = n[n["a"] == 0]
    small = zero.sample(frac=1, random_state=SEED).drop_duplicates("wmo").head(N_EACH)
    rows = [("named", *q) for q in NAMED]
    rows += [(g, int(r["wmo"]), int(r["cycle_1"]), int(r["cycle_2"]))
             for g, t in (("largest", big), ("smallest", small)) for _, r in t.iterrows()]
    return pd.DataFrame(rows, columns=["group", "wmo", "cycle_1", "cycle_2"])


def cycles() -> pd.DataFrame:
    """The 24 cycles, two rows per pair, with the row ``k`` of the flag boxes."""
    d = ls.load().reset_index(drop=True)
    d["k"] = np.arange(len(d))
    d = d.set_index(["wmo", "cycle"])
    m = cf.load_measures().set_index("matchup_id")
    v = pd.read_csv(cm.CSV).set_index("matchup_id")
    w = pd.read_csv(cl.lr.SCRUTINIZE / "atmcorr_aerosol_v2.1.csv").drop_duplicates("matchup_id")
    m = m.join(w.set_index("matchup_id")[["aot_865", "angstrom"]])
    out = []
    for i, r in pairs().iterrows():
        for s in (1, 2):
            q = d.loc[(r["wmo"], r[f"cycle_{s}"])]
            mid = q["matchup_id"]
            out.append({"pair": i, "side": s, "group": r["group"], "wmo": r["wmo"],
                        "cycle": r[f"cycle_{s}"], "matchup_id": mid, "k": int(q["k"]),
                        "t": q["time_start"], "back": q["back"], "Rrs442": q["Rrs442"],
                        "ratio": q["ratio"], "glint": q["glint"],
                        "bbp_argo": q["bbp_argo"], "bbp_pace": q["bbp_argo"] * q["ratio"],
                        **m.loc[mid, ["lat", "lon", "d_cloud_km", "no_cloud", "cf50", "stray50",
                                      "adj5", "aot_865", "angstrom", "km_scan", "km_track"]],
                        **v.loc[mid, ["ex_865_any", "p1378", "sd865"]]})
    return pd.DataFrame(out)


def load_box(mid: str, k: int, band: str = "865") -> dict:
    """One cycle in the form ``load_panel`` returns, from the cached boxes."""
    d = cl.load(mid)
    i, j, s0 = d["ix"] - int(d["scan0"]), d["iy"], int(d["scan0"])
    lat, lon = d["latitude"].astype(float), d["longitude"].astype(float)
    dist = pl._great_circle_km(lat, lon, lat[i, j], lon[i, j])   # pylint: disable=protected-access
    jj = np.nonzero(dist[i] <= HALF_KM)[0]
    ii = np.nonzero(dist[:, j] <= HALF_KM)[0]
    a, b, p, q = ii.min(), ii.max() + 1, jj.min(), jj.max() + 1
    cut = (slice(a, b), slice(p, q))
    with h5py.File(cf.BOXES, "r") as h:
        fl = h["flags"][k].astype(np.int64) & 0xFFFFFFFF
        la = h["lat"][k]
    full = np.zeros(lat.shape, np.int64)
    c0, c1 = max(0, j - cf.HALF), min(lat.shape[1], j + cf.HALF + 1)
    at = (slice(cf.HALF - i, cf.HALF - i + lat.shape[0]), slice(c0 - j + cf.HALF, c1 - j + cf.HALF))
    if not np.array_equal(d["latitude"][:, c0:c1], la[at], equal_nan=True):
        raise RuntimeError(f"{mid}: the L1B and L2 grids differ")
    if p < c0 or q > c1:
        raise RuntimeError(f"{mid}: the flag box does not reach {HALF_KM} km")
    full[:, c0:c1] = fl[at]
    return {"m": {"scan": d["ix"], "pixel": j}, "row": None, "edge": False,
            "box": {"s0": s0 + a, "s1": s0 + b, "p0": p, "p1": q,
                    "rhot": d["rhot"][cm.BANDS[band]][cut].astype(float)},
            "all": {n: d["rhot"][x][cut].astype(float) for n, x in cm.BANDS.items()},
            "km_per_pixel": 2 * HALF_KM / (q - p), "km_per_scan": 2 * HALF_KM / (b - a),
            "xlim": (p - .5, q - .5), "ylim": (s0 + b - .5, s0 + a - .5),
            "d_pix": dist[cut], "d_argo": None, "flags": full[cut],
            "water": d["watermask"][cut]}


# ── the blind reading ─────────────────────────────────────────────────────────

def blind():
    """Coded, shuffled working images; the key is not printed."""
    c = cycles()
    BLIND.mkdir(exist_ok=True)
    order = np.random.default_rng(SEED).permutation(len(c))
    pd.DataFrame({"code": [chr(65 + n) for n in range(len(c))],
                  "matchup_id": c["matchup_id"].to_numpy()[order]}).to_csv(BLIND / "key.csv", index=False)
    for page in range(6):
        fig, axes = plt.subplots(4, 4, figsize=(17, 17.6), layout="constrained")
        for n, ax in zip(range(4 * page, 4 * page + 4), axes):
            r = c.iloc[order[n]]
            b = load_box(r["matchup_id"], r["k"])
            v, bx = b["all"], b["box"]
            ext = (bx["p0"] - .5, bx["p1"] - .5, bx["s1"] - .5, bx["s0"] - .5)
            asp = b["km_per_scan"] / b["km_per_pixel"]
            rgb = np.dstack([(v[w] - np.nanpercentile(v[w], 1)) / 0.10 for w in ("670", "555", "442")])
            lo = np.nanpercentile(v["865"], 1)
            show = ((np.clip(np.nan_to_num(rgb), 0, 1)**0.6, {}),
                    (v["865"], {"cmap": "gray", "vmin": lo - 0.001, "vmax": lo + 0.03}),
                    (v["1378"], {"cmap": "gray", "vmin": 4e-4, "vmax": 5e-3}),
                    (v["865"], {"cmap": "gray", "vmin": lo - 0.001, "vmax": lo + 0.03}))
            for x, (z, kw) in zip(ax, show):
                x.imshow(z, extent=ext, interpolation="nearest", **kw)
                x.plot(b["m"]["pixel"], b["m"]["scan"], "+", color="#ff8c00", ms=9)
                x.set(xticks=[], yticks=[], aspect=asp)
            outline(ax[3], b)
            ax[0].set_title(f"{chr(65 + n)}   670/555/442", loc="left", fontweight="bold")
            ax[1].set_title(f"865 nm, {lo:.3f} to +0.03", loc="left")
            ax[2].set_title("1378 nm, 0 to 0.005", loc="left")
            ax[3].set_title("flags: CLDICE, STRAYLIGHT", loc="left")
        fig.savefig(BLIND / f"blind_{page + 1}.png", dpi=75)
        plt.close(fig)
    print(f"✓ {BLIND}")


# ── drawing ───────────────────────────────────────────────────────────────────

def outline(ax, b: dict):
    """Outlines of the ``STRAYLIGHT`` and ``CLDICE`` pixels along the pixel edges."""
    bx, n = b["box"], 6
    x = bx["p0"] - .5 + (np.arange((bx["p1"] - bx["p0"]) * n) + .5) / n
    y = bx["s0"] - .5 + (np.arange((bx["s1"] - bx["s0"]) * n) + .5) / n
    for bit, col, w in ((cf.BITS["stray"], C_STRAY, .6), (ft.CLDICE, C_CLOUD, .8)):
        m = (b["flags"] & bit) != 0
        if m.any():
            ax.contour(x, y, np.kron(m, np.ones((n, n))), levels=[.5], colors=col, linewidths=w)


def title(r: pd.Series) -> str:
    """Three short lines on a cycle."""
    d = "no cloud in box" if r["no_cloud"] else f"cloud at {r['d_cloud_km']:.1f} km"
    return (f"{r['wmo']} / {r['cycle']}   {pd.Timestamp(r['t']):%Y-%m-%d}\n"
            f"back {r['back']:.0f}°,  {d},  {100 * r['cf50']:.1f} % in 50 km\n"
            f"Rrs(442) = {1e5 * r['Rrs442']:.0f}  ($10^{{-5}}$ sr$^{{-1}}$)")


def draw(ax, r: pd.Series, b: dict, band: str):
    """One panel with ``draw_panel``; returns the image."""
    b = {**b, "row": r, "box": {**b["box"], "rhot": b["all"][band]}}
    im = lg.draw_panel(ax, {**b, "d_argo": b["d_pix"]}, PLOT)
    ax.texts[-1].remove()                          # the bbp values: not asked for here
    ax.set_title("", loc="right")
    ax.set_title("", loc="left")
    if band == "1378":
        im.set_norm(LogNorm(*NORM_1378))
    outline(ax, b)
    return im


def faint(ax, r: pd.Series, b: dict, what: str):
    """A panel on a scale that shows faint light: a colour composite, or 865 nm."""
    v = b["all"]
    draw(ax, r, b, "865")
    im = ax.images[0]
    if what == "rgb":
        z = np.dstack([(v[w] - np.nanpercentile(v[w], 1)) / 0.10 for w in ("670", "555", "442")])
        ax.imshow(np.clip(np.nan_to_num(z), 0, 1)**0.6, extent=im.get_extent(), interpolation="nearest")
        ax.set_aspect(b["km_per_scan"] / b["km_per_pixel"])
        ax.set_xlim(*b["xlim"])
        ax.set_ylim(*b["ylim"])
    else:
        lo = np.nanpercentile(v["865"], 1)
        im.set_norm(mpl.colors.Normalize(lo - 0.001, lo + 0.03))
        ax.set_title(f"865 nm, {lo:.3f} to {lo + 0.03:.3f}", loc="right", fontsize=9)


def figure_faint():
    """The same pages in colour and with a stretched 865 nm scale (not asked for in the prompt)."""
    c = cycles()
    with ProcessPoolExecutor(8) as ex:
        box = list(ex.map(load_box, c["matchup_id"], c["k"]))
    for page in range(3):
        with mpl.rc_context(lg.RC):
            fig, axes = plt.subplots(4, 4, figsize=(15.5, 17.6), layout="constrained")
            for n in range(8):
                r, b = c.iloc[8 * page + n], box[8 * page + n]
                ax = axes[n // 2, 2 * (n % 2):2 * (n % 2) + 2]
                faint(ax[0], r, b, "rgb")
                faint(ax[1], r, b, "865")
                ax[0].set_title(title(r), loc="left", fontsize=10)
            out = FIG.with_name(f"{FIG.stem}_faint_{page + 1}.png")
            fig.savefig(out, dpi=110)
            plt.close(fig)
            print(f"✓ {out}")


# ── is the nearest cloud the coast? ───────────────────────────────────────────

def coast_one(ks: list) -> list:
    """Distance to the nearest ``CLDICE`` pixel, all of them and those more than 2 pixels from land."""
    out = []
    with h5py.File(cf.BOXES, "r") as h:
        for k in ks:
            fl, la, lo = h["flags"][k].astype(np.int64) & 0xFFFFFFFF, h["lat"][k], h["lon"][k]
            d, _ = cf.distance_bearing(float(la[cf.HALF, cf.HALF]), float(lo[cf.HALF, cf.HALF]), la, lo)
            d = np.where(np.isfinite(d), d, np.inf)
            cloud = (fl & ft.CLDICE) != 0
            coast = binary_dilation((fl & cf.LAND) != 0, np.ones((3, 3)), iterations=2)
            out.append([k, np.where(cloud, d, np.inf).min(), np.where(cloud & ~coast, d, np.inf).min(),
                        bool(coast.any())])
    return out


def coast() -> list[str]:
    """How often a coast stands for the nearest cloud, and what that does to a cut on distance."""
    d = ls.load().reset_index(drop=True)
    ks = [int(k) for k in np.nonzero(d["matchup_id"].isin(cf.load_measures()["matchup_id"]))[0]]
    with ProcessPoolExecutor(8) as ex:
        q = pd.DataFrame(sum(ex.map(coast_one, np.array_split(ks, 32)), []),
                         columns=["k", "all", "off", "land"]).set_index("k")
    q["wmo"], q["cycle"] = d["wmo"].reindex(q.index), d["cycle"].reindex(q.index)
    L = ["", f"COAST: CLDICE pixels within 2 pixels of land, {len(q)} matchups; {int(q['land'].sum())} have land in the box",
         f"  the nearest CLDICE pixel is one of them: {int((q['off'] > q['all']).sum())} matchups"]
    for km in (10, 15):
        a, b = q["all"] > km, q["off"] > km
        L.append(f"  farther than {km} km from cloud: {int(a.sum())} as defined, {int(b.sum())} without the coast "
                 f"(+{int((b & ~a).sum())})")
    c = cycles().merge(q.reset_index()[["k", "all", "off"]], on="k")
    c = c[c["off"] > c["all"]]
    L.append("  in the panels: " + ", ".join(
        f"{r['wmo']}/{r['cycle']} {r['all']:.1f} km -> " + ("none" if np.isinf(r["off"]) else f"{r['off']:.1f} km")
        for _, r in c.iterrows()))
    return L


def cirrus() -> list[str]:
    """High cloud at pixels that a cut on the distance to ``CLDICE`` would keep (cycles with L1B)."""
    v = pd.read_csv(cm.CSV).set_index("matchup_id")
    m = cf.load_measures().set_index("matchup_id").reindex(v.index)
    far = m["no_cloud"].astype(bool) | (m["d_cloud_km"] > 15)
    L = ["", f"CIRRUS AT THE FITTED PIXEL, {len(v)} cycles with L1B; {int(far.sum())} are > 15 km from CLDICE"]
    for x in (0.002, 0.003, 0.005):
        h = v["p1378"] > x
        L.append(f"  rhot(1378) > {x}: {int(h.sum())} cycles, {int((h & far).sum())} of them > 15 km from CLDICE")
    return L


def without() -> list[str]:
    """Median ``f`` with and without the two pairs of the largest |f| (K33)."""
    import cloud_mechanism as mech             # pylint: disable=import-outside-toplevel
    import f_pairs as fp                       # pylint: disable=import-outside-toplevel
    f = pd.read_csv(fp.OUT_DIR / "f_table.csv").rename(columns={"matchup_id_near": "matchup_id_1",
                                                                 "matchup_id_far": "matchup_id_2"})
    p = pd.read_csv(cp.CSV).merge(f[["matchup_id_1", "matchup_id_2", "f_442"]],
                                  on=["matchup_id_1", "matchup_id_2"], how="left")
    L = ["", "MEDIAN f (%) WITH AND WITHOUT THE PAIR OF THE LARGEST |f| (K33); 95 % over floats"]
    for kind, (wmo, c1, c2) in (("real", NAMED[0]), ("control", NAMED[1])):
        q = p[p["set"] == kind].reset_index(drop=True)
        one = (q["wmo"] == wmo) & (q["cycle_1"] == c1) & (q["cycle_2"] == c2)
        for name, d in (("all", q), (f"without {wmo}/{c1}-{c2} (f = {q.loc[one, 'f_442'].iloc[0]:+.1f})", q[~one])):
            v, w = d["f_442"].to_numpy(), d["wmo"].to_numpy()
            m, lo, hi = mech.med_range(v, w)
            s, slo, shi = mech.med_range(v, w, lambda x: np.diff(np.percentile(x, [16, 84]))[0] / 2)
            L.append(f"  {kind:8s}{name:40s} n={len(d):3d}: median {m:+.2f} ({lo:+.2f} to {hi:+.2f}); "
                     f"half 16-84 % {s:.2f} ({slo:.2f} to {shi:.2f})")
    return L


def figure():
    """The three pages."""
    c = cycles()
    with ProcessPoolExecutor(8) as ex:
        box = list(ex.map(load_box, c["matchup_id"], c["k"]))
    for page in range(3):
        with mpl.rc_context(lg.RC):
            fig, axes = plt.subplots(4, 4, figsize=(15.5, 18.6), layout="constrained")
            for n in range(8):
                r, b = c.iloc[8 * page + n], box[8 * page + n]
                ax = axes[n // 2, 2 * (n % 2):2 * (n % 2) + 2]
                im8, im13 = draw(ax[0], r, b, "865"), draw(ax[1], r, b, "1378")
                ax[0].set_title(title(r), loc="left", fontsize=10)
                ax[1].set_title("1378 nm", loc="right", fontsize=9)
            kw = {"location": "bottom", "shrink": .7, "pad": .01, "extend": "both", "aspect": 40}
            fig.colorbar(im8, ax=axes[:, :2], label="$\\rho_t$(865 nm)", **kw)
            fig.colorbar(im13, ax=axes[:, 2:], label="$\\rho_t$(1378 nm)", **kw)
            fig.legend(handles=[
                Line2D([], [], marker="o", ms=4, color=lg.PIXEL_COLOR, ls="none", label="fitted pixel"),
                Line2D([], [], color=lg.PIXEL_COLOR, ls=":", label="5, 15, 50 km"),
                Patch(fc="none", ec=C_CLOUD, label="CLDICE"),
                Patch(fc="none", ec=C_STRAY, label="STRAYLIGHT")],
                loc="outside lower center", ncols=4, frameon=False)
            out = FIG.with_name(f"{FIG.stem}_{page + 1}.png")
            fig.savefig(out, dpi=110)
            plt.close(fig)
            print(f"✓ {out}")


# ── checks and report ─────────────────────────────────────────────────────────

def check(n: int = 3):
    """The cached panel against ``load_panel``, for ``n`` cycles whose L1B file is on disk.

    None of the 24 cycles has its file there, so other cycles of the cache are used.
    """
    d = ls.load().reset_index(drop=True)
    d["k"] = np.arange(len(d))
    done = 0
    for _, r in d.sample(frac=1, random_state=SEED).iterrows():
        if done == n:
            break
        if not (cl.CACHE / f"{r['matchup_id']}.h5").exists():
            continue
        try:
            pl.l1b_path(r["wmo"], r["cycle"], pl.find_matchup(r["wmo"], r["cycle"]),
                        download=False, l1b_dir=lg.L1B_DIR)
            b = load_box(r["matchup_id"], r["k"])
        except (OSError, RuntimeError, SystemExit):
            continue
        a = lg.load_panel(r, PLOT)
        same = all(a["box"][x] == b["box"][x] for x in ("s0", "s1", "p0", "p1"))
        top = np.nanmax(np.abs(a["box"]["rhot"] - b["box"]["rhot"])) if same else np.nan
        print(f"{r['wmo']}/{r['cycle']}: same box {same}, largest difference of rhot {top:.1e}, "
              f"of the distance {np.nanmax(np.abs(a['d_pix'] - b['d_pix'])) if same else np.nan:.1e} km, "
              f"band {a['box']['band_wave']:.1f} nm", flush=True)
        done += 1
    print(f"{done} compared")


def table() -> pd.DataFrame:
    """The 24 cycles with the blind reading and three numbers on what the flag leaves out."""
    c = cycles()
    e = pd.read_csv(EYE).merge(pd.read_csv(BLIND / "key.csv"), on="code")
    c = c.merge(e, on="matchup_id", validate="one_to_one")
    rows = []
    for _, r in c.iterrows():
        b = load_box(r["matchup_id"], r["k"])
        v, fl, d = b["all"], b["flags"], b["d_pix"]
        sea = (b["water"] == 1) & ((fl & cf.LAND) == 0) & (d <= HALF_KM)
        cloud = (fl & ft.CLDICE) != 0
        lo = np.nanpercentile(v["865"][sea], 5)
        open_ = sea & ~cloud
        hi = open_ & (v["1378"] > 0.003)
        rows.append({
            "floor865": lo, "pix865": v["865"][d == 0][0], "pix1378": v["1378"][d == 0][0],
            # unflagged sea pixels that stand 0.005 above the dark end of the box
            "bright_open": float((open_ & (v["865"] > lo + 0.005)).sum() / sea.sum()),
            "cirrus_open": float(hi.sum() / sea.sum()),
            "cirrus_10": float((hi & (d <= 10)).sum() / (sea & (d <= 10)).sum()),
            "cld_dark": float((cloud & sea & (v["1378"] < 0.002) & (v["865"] < 0.04)).sum()
                              / max(1, (cloud & sea).sum())),
            "glint_flag": float((((fl & (GLINT["HIGLINT"] | GLINT["MODGLINT"])) != 0) & sea).sum() / sea.sum())})
    return pd.concat([c, pd.DataFrame(rows)], axis=1)


def report():
    """Reading, measures and Rrs(442), cycle by cycle and pair by pair."""
    t = table()
    show = ["code", "wmo", "cycle", "back", "d_cloud_km", "cf50", "cover", "haze", "cirrus", "missed",
            "Rrs442", "aot_865", "angstrom", "ex_865_any", "floor865", "pix865", "pix1378",
            "bright_open", "cirrus_open", "cirrus_10", "cld_dark", "glint_flag"]
    L = ["Rrs442 in 1e-5 sr^-1; cover: per cent of the box, by eye, blind; haze, cirrus: 0 to 3, by eye",
         "bright_open: unflagged share of the sea pixels within 50 km that stand 0.005 above its dark end (865 nm)",
         "cirrus_open, cirrus_10: unflagged share with rhot(1378) > 0.003, within 50 and 10 km",
         "cld_dark: share of the CLDICE sea pixels with rhot(865) < 0.04 and rhot(1378) < 0.002", ""]
    L.append(t.assign(Rrs442=1e5 * t["Rrs442"])[show].round(4).to_string(index=False))
    L += ["", "PAIRS (first minus second cycle); eye: the cycle that looks cloudier (cover, then cirrus, then haze)"]
    hit = {}
    for i, g in t.groupby("pair"):
        a, b = g.iloc[0], g.iloc[1]
        ka, kb = [(q["cover"], q["cirrus"], q["haze"]) for q in (a, b)]
        eye = 0 if ka == kb else 1 if ka > kb else 2
        real = eye if max(ka[0], kb[0]) > 0 else 0
        flag = 0 if a["cf50"] == b["cf50"] else 1 if a["cf50"] > b["cf50"] else 2
        high = 1 if a["Rrs442"] > b["Rrs442"] else 2
        L.append(f"  {a['group']:9s}{a['wmo']} {a['cycle']}-{b['cycle']}: eye {eye and (a, b)[eye - 1]['cycle']}, "
                 f"flag {flag and (a, b)[flag - 1]['cycle']}, higher Rrs(442) {(a, b)[high - 1]['cycle']} "
                 f"(d {1e5 * (a['Rrs442'] - b['Rrs442']):+.0f}); d_cf50 {a['cf50'] - b['cf50']:+.3f}, "
                 f"d_cover {a['cover'] - b['cover']:+d}; back {a['back']:.0f}/{b['back']:.0f}")
        hit.setdefault(a["group"], []).append((bool(eye), eye == high, real > 0, real == high,
                                               flag > 0, flag == high))
    L += ["", "The cloudier cycle has the higher Rrs(442):"]
    for g, v in [*hit.items(), ("all", sum(hit.values(), []))]:
        v = np.array(v)
        L.append(f"  {g:9s} by eye {v[:, 1][v[:, 0]].sum()} of {v[:, 0].sum()}; only pairs with some cloud "
                 f"{v[:, 3][v[:, 2]].sum()} of {v[:, 2].sum()}; by the flag {v[:, 5][v[:, 4]].sum()} of {v[:, 4].sum()}")
    L += coast() + cirrus() + without()
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def main(step: str = "select"):
    """Run one step."""
    if step == "select":
        print(pairs().to_string())
    else:
        {"blind": blind, "check": check, "figure": figure, "faint": figure_faint, "report": report}[step]()


if __name__ == "__main__":
    main(*sys.argv[1:])
