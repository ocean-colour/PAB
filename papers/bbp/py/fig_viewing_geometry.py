"""
The viewing geometry of PACE OCI as used in ``papers/bbp/prompts/red_excess.md``
and ``papers/bbp/Analysis/py/fig_red_scan.py`` (Prompts/Scan figures 5).

Figure (``papers/bbp/figs/fig_viewing_geometry.png``), four panels:

(a) A 3-D sketch at one pixel of the directions and angles: the zenith, the
    directions from the pixel to the sun and to the sensor, the specular
    (mirror) direction of the sun, θ_s, θ_v, the relative azimuth ``dphi``,
    the angle from anti-solar ``back`` and the angle from specular ``glint``.
(b) The sky seen from the pixel, in a frame where the sun's azimuth is up:
    radius θ_v, angle ``dphi``. Every matchup's sensor position is plotted,
    coloured by scan zone, with the median track along the scan (labelled by
    ``iy``) and contours of ``back`` and ``glint`` for the median θ_s.
(c) Binned medians of θ_v, ``|dphi|``, ``back`` and ``glint`` against the
    cross-track pixel ``iy``, with the scan zones and the scan centre.
(d) The definitions, in words and formulas.

Conventions (``pab/pace/l1b.py``): ``solar_azimuth`` and ``sensor_azimuth`` are
the azimuths (clockwise from north) of the directions from the pixel to the
sun and to the sensor; ``dphi`` = sensor − solar azimuth, wrapped to
(−180°, 180°]. So ``dphi`` = 0 puts the sensor on the sun's side of the pixel:
it looks along the sun's rays (backscatter, ``back`` = 0), and ``dphi`` = 180°
puts it on the mirror side (towards glint).

The data panels use the per-matchup table of ``fig_red_scan.py`` (the Matchup
Sample less the collapsed fits; all Argo bbp(700) values), read from its cache.

Usage:
    python papers/bbp/py/fig_viewing_geometry.py          # figure 1
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# fig_red_scan.py lives in papers/bbp/Analysis/py; reuse its table, zones and
# angle definitions rather than re-deriving them.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Analysis" / "py"))
import fig_red_scan as frs  # noqa: E402  (needs the path above)

# ── defaults ──────────────────────────────────────────────────────────────────

#: Output directory for figures: ``papers/bbp/figs/``.
DEFAULT_OUT_DIR = Path(__file__).resolve().parent.parent / "figs"

#: Example geometry of the 3-D sketch (deg): θ_s, θ_v, dphi.
EXAMPLE = (35.0, 30.0, 45.0)

#: Contour levels of panel (b), deg.
BACK_LEVELS = (10, 20, 30, 45, 60)
GLINT_LEVELS = (20, 30, 45)

#: Cross-track bins of panels (b) and (c), pixels.
IY_EDGES = np.arange(0, 1300, 100)

#: OCI tilt away from glint, deg (fore/aft, along track).
TILT = 20.0

RC = frs.RC


# ── geometry ──────────────────────────────────────────────────────────────────

def unit(theta, phi):
    """Unit vector at zenith angle ``theta`` and azimuth ``phi`` (deg).

    Frame: z up, azimuth measured clockwise from +y (the sun's azimuth in
    this module), so x = sinθ sinφ, y = sinθ cosφ, z = cosθ.
    """
    t, p = np.radians(theta), np.radians(phi)
    return np.array([np.sin(t) * np.sin(p), np.sin(t) * np.cos(p), np.cos(t)])


def arc(a, b, r: float = 1.0, n: int = 40):
    """Points on the great-circle arc between unit vectors ``a`` and ``b``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    om = np.arccos(np.clip(np.dot(a, b), -1, 1))
    t = np.linspace(0, 1, n)[:, None]
    pts = (np.sin((1 - t) * om) * a + np.sin(t * om) * b) / np.sin(om)
    return r * pts


def add_mirrored_dphi(df: pd.DataFrame, db=None) -> pd.DataFrame:
    """Add ``lat`` (fitted pixel) and ``dphi_n``, ``dphi`` mirrored in the south.

    The sign of ``dphi`` follows the hemisphere: at a given scan edge it is
    negative in the north and positive in the south (the sun sits on the
    other side of the track). ``back`` and ``glint`` depend only on
    cos(dphi), so ``dphi_n`` = ``dphi`` × (+1 north, −1 south) puts each scan
    edge on one side without changing either angle.
    """
    store = frs.vdata.open_store(Path(db or frs.DEFAULT_DB))
    try:
        lat = store.query_df(
            "SELECT f.matchup_id, x.latitude AS lat FROM fits f "
            "JOIN matchup_pixels x ON x.pixel_id = f.pixel_id "
            "WHERE f.algorithm = 'BING' AND f.pab_version = ? AND f.success = 1",
            (frs.PAB_VERSION,))
    finally:
        store.close()
    lat = lat.drop_duplicates("matchup_id")
    out = df.merge(lat, on="matchup_id", how="left")
    out["dphi_n"] = out["dphi"] * np.where(out["lat"] >= 0, 1.0, -1.0)
    return out


def track(df: pd.DataFrame) -> pd.DataFrame:
    """Median geometry per :data:`IY_EDGES` bin of the cross-track pixel."""
    g = df.groupby(pd.cut(df["iy"], IY_EDGES, right=False), observed=True)
    out = g.agg(iy=("iy", "median"), n=("iy", "size"),
                theta_v=("theta_v", "median"), theta_s=("theta_s", "median"),
                dphi=("dphi_n", "median"),
                adphi=("dphi", lambda x: np.median(np.abs(x))),
                back=("back", "median"), glint=("glint", "median"))
    return out.reset_index(drop=True)


# ── panels ────────────────────────────────────────────────────────────────────

def _panel_sketch(ax, theta_s: float, theta_v: float, dphi: float):
    """Panel (a): the directions and angles at one pixel, in 3-D."""
    z = np.array([0.0, 0.0, 1.0])
    s = unit(theta_s, 0.0)               # pixel -> sun
    v = unit(theta_v, dphi)              # pixel -> sensor
    r = unit(theta_s, 180.0)             # specular (mirror) direction of the sun

    # sea surface and a faint upper hemisphere
    sq = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0], [-1, -1, 0]]) * 1.1
    ax.plot(*sq.T, color="0.6", lw=0.8)
    ph = np.linspace(0, 2 * np.pi, 120)
    ax.plot(np.cos(ph), np.sin(ph), 0 * ph, color="0.85", lw=0.8)
    for p0 in (0, 90):
        m = np.array([unit(t, p0) for t in np.linspace(-90, 90, 60)])
        ax.plot(*m.T, color="0.9", lw=0.6)

    def vec(u, c, label, ls="-"):
        ax.plot([0, u[0]], [0, u[1]], [0, u[2]], color=c, lw=2.2, ls=ls)
        ax.text(*(1.12 * u), label, color=c, fontsize=10, ha="center")

    vec(z, "0.3", "zenith")
    vec(s, "goldenrod", "sun")
    vec(v, "C3", "sensor")
    vec(r, "C9", "specular\n(glint)", ls="--")
    # the anti-solar direction: where sunlight goes after the pixel
    ax.plot([0, -0.6 * s[0]], [0, -0.6 * s[1]], [0, -0.6 * s[2]], color="goldenrod",
            lw=1.0, ls=":")
    ax.text(*(-0.68 * s), "anti-solar\n(sun's rays)", color="goldenrod", fontsize=8,
            ha="center")

    # projections on the surface and the azimuth arc
    for u, c in ((s, "goldenrod"), (v, "C3")):
        ax.plot([0, u[0]], [0, u[1]], [0, 0], color=c, lw=0.8, ls=":")
    pa = np.array([unit(90, p) for p in np.linspace(0, dphi, 30)]) * 0.35
    ax.plot(*pa.T, color="k", lw=1.2)
    ax.text(*(unit(90, dphi / 2) * 0.45), r"$\Delta\phi$", fontsize=11)

    # zenith angles, back and glint
    # arcs: (from, to, radius, colour, label, label offset added to the
    # arc's midpoint, chosen by eye so labels clear the vectors)
    for a, b, rr, c, lab, off in (
            (z, s, 0.42, "goldenrod", r"$\theta_s$", (0.12, -0.05, 0.02)),
            (z, v, 0.26, "C3", r"$\theta_v$", (0.12, 0.05, -0.04)),
            (s, v, 0.78, "C2", "back", (0.05, 0.0, 0.10)),
            (r, v, 0.55, "C9", "glint", (-0.12, 0.0, 0.12))):
        p = arc(a, b, rr)
        ax.plot(*p.T, color=c, lw=1.6)
        ax.text(*(p[len(p) // 2] + np.array(off)), lab, color=c, fontsize=11,
                ha="center")

    ax.set_xlim(-1, 1)
    ax.set_ylim(-1, 1)
    ax.set_zlim(0, 1.2)
    ax.set_box_aspect((1, 1, 0.6))
    ax.view_init(elev=22, azim=-60)
    ax.set_axis_off()
    ax.set_title(f"(a) one pixel: θ_s = {theta_s:g}°, θ_v = {theta_v:g}°, "
                 f"Δφ = {dphi:g}°", fontsize=11)


def _panel_sky(ax, df: pd.DataFrame, tr: pd.DataFrame):
    """Panel (b): sensor positions in the sky seen from the pixel."""
    ax.set_theta_zero_location("N")      # the sun's azimuth is up
    ax.set_theta_direction(-1)           # azimuths run clockwise
    for zname, (z0, z1) in frs.ZONES.items():
        s = df[(df["iy"] >= z0) & (df["iy"] < z1)]
        ax.scatter(np.radians(s["dphi_n"]), s["theta_v"], s=3, alpha=0.25,
                   color=frs.ZONE_COLORS[zname], lw=0,
                   label=rf"{zname}, $i_y$ {z0}–{z1}")
    mid = df[(df["iy"] >= 300) & (df["iy"] < 500)]
    ax.scatter(np.radians(mid["dphi_n"]), mid["theta_v"], s=3, alpha=0.2,
               color="0.6", lw=0, label=r"$i_y$ 300–500")

    # median track along the scan, labelled by iy (every other bin)
    ax.plot(np.radians(tr["dphi"]), tr["theta_v"], "k-", lw=1.2)
    for _, r in tr.iloc[::2].iterrows():
        ax.plot(np.radians(r["dphi"]), r["theta_v"], "ko", ms=3)
        ax.annotate(f"{r['iy']:.0f}", (np.radians(r["dphi"]), r["theta_v"]),
                    xytext=(5, -9), textcoords="offset points", fontsize=8,
                    fontweight="bold")

    # contours of back and glint for the median sun; labelled by hand along
    # Δφ = ±25° (clabel crowds the labels near the pole)
    ts = float(df["theta_s"].median())
    phi = np.linspace(-np.pi, np.pi, 721)
    tv = np.linspace(0, 70, 281)
    P, T = np.meshgrid(phi, tv)
    back, glint = frs.view_angles(ts, T, np.degrees(P))
    ax.contour(P, T, back, levels=BACK_LEVELS, colors="C2", linewidths=0.9)
    ax.contour(P, T, glint, levels=GLINT_LEVELS, colors="C9",
               linewidths=0.9, linestyles="--")
    for lev in BACK_LEVELS:
        if ts + lev < 68:
            ax.text(np.radians(-6), ts + lev, f"{lev}°", color="C2", fontsize=8,
                    ha="center", va="center",
                    bbox={"fc": "white", "ec": "none", "pad": 0.5, "alpha": 0.8})
    for lev in GLINT_LEVELS:
        if ts + lev < 68:
            ax.text(np.radians(174), ts + lev, f"{lev}°", color="C9", fontsize=8,
                    ha="center", va="center",
                    bbox={"fc": "white", "ec": "none", "pad": 0.5, "alpha": 0.8})
    ax.plot(0, ts, marker="*", color="goldenrod", ms=14, mec="k", mew=0.5)
    ax.plot(np.pi, ts, marker="o", color="C9", ms=7, mec="k", mew=0.5)
    ax.annotate("sun", (0, ts), xytext=(8, 0), textcoords="offset points",
                fontsize=9)
    ax.annotate("specular", (np.pi, ts), xytext=(8, -4), textcoords="offset points",
                fontsize=9)

    ax.set_rlim(0, 70)
    ax.set_rticks([20, 40, 60])
    ax.set_yticklabels(["20°", "40°", "60°"], fontsize=8)
    ax.set_xticks(np.radians([0, 45, 90, 135, 180, 225, 270, 315]))
    ax.set_xticklabels(["Δφ=0\n(sun side)", "45°", "90°", "135°",
                        "180° (mirror side)", "−135°", "−90°", "−45°"], fontsize=8)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.32, -0.16), frameon=False,
              fontsize=8, markerscale=4)
    ax.set_title("(b) sensor in the sky seen from the pixel:\n"
                 r"radius $\theta_v$, angle $\Delta\phi$ (southern hemisphere "
                 r"mirrored, $\Delta\phi \to -\Delta\phi$)" "\n"
                 f"contours: back (solid), glint (dashed) at θ_s = {ts:.0f}°",
                 fontsize=10)


def _panel_scan(ax, tr: pd.DataFrame):
    """Panel (c): median angles against the cross-track pixel."""
    for zname, (z0, z1) in frs.ZONES.items():
        ax.axvspan(z0, z1, color=frs.ZONE_COLORS[zname], alpha=0.08, lw=0)
        ax.text(0.5 * (z0 + z1), 92, zname, ha="center", fontsize=9,
                color=frs.ZONE_COLORS[zname])
    for col, c, lab in (("theta_v", "C3", r"$\theta_v$"),
                        ("adphi", "k", r"$|\Delta\phi|$"),
                        ("back", "C2", "back"),
                        ("glint", "C9", "glint"),
                        ("theta_s", "goldenrod", r"$\theta_s$")):
        ax.plot(tr["iy"], tr[col], "o-", color=c, ms=3.5, lw=1.6, label=lab)
    ax.axvline(frs.IY_MAX / 2, color="0.6", ls=":", lw=1)
    ax.annotate(f"scan centre (pixel {frs.IY_MAX // 2})\nnot nadir: "
                f"±{TILT:g}° tilt keeps θ_v ≳ 20°",
                (frs.IY_MAX / 2, 8), xytext=(10, 0), textcoords="offset points",
                fontsize=8, color="0.3")
    ax.set_xlim(0, frs.IY_MAX)
    ax.set_ylim(0, 100)
    ax.set_xlabel(r"cross-track pixel $i_y$")
    ax.set_ylabel("median angle (deg)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.62, 0.88), frameon=False,
              fontsize=9, ncol=3)
    ax.set_title("(c) median angles across the scan "
                 f"({len(tr)} bins of {IY_EDGES[1]} pixels)", fontsize=11)


DEFINITIONS = "\n".join([
    r"$\theta_s$  solar zenith angle at the pixel",
    r"$\theta_v$  sensor (view) zenith angle at the pixel",
    r"$\Delta\phi$ = dphi = sensor azimuth $-$ solar azimuth, in ($-180°$, 180°]",
    "      both azimuths: from the pixel towards the sun / sensor",
    "      Δφ = 0: sensor on the sun's side (looks along the sun's rays)",
    "      Δφ = 180°: sensor on the mirror side (towards glint)",
    "",
    "back = angle between pixel→sensor and pixel→sun",
    r"      cos(back) = cos$\theta_s$cos$\theta_v$ + sin$\theta_s$sin$\theta_v$cos$\Delta\phi$",
    "      = 180° − scattering angle; 0 = exact backscatter (\"hot spot\")",
    "glint = angle between pixel→sensor and the specular direction",
    r"      cos(glint) = cos$\theta_s$cos$\theta_v$ $-$ sin$\theta_s$sin$\theta_v$cos$\Delta\phi$",
    "",
    r"M = 1/cos$\theta_s$ + 1/cos$\theta_v$   air-mass factor (gas absorption)",
    "",
    r"$i_y$  cross-track pixel, 0–1271 (L2 'pixels' index); scan centre 636",
    r"zones: low edge $i_y$ < 300, mid-swath 500–1000, high edge ≥ 1000",
    r"OCI tilts ±20° fore/aft to avoid glint, so $\theta_v$ never reaches 0",
])


def _panel_text(ax):
    """Panel (d): the definitions."""
    ax.set_axis_off()
    ax.text(0.0, 1.0, "(d) definitions (pab/pace/l1b.py, fig_red_scan.py)",
            fontsize=11, va="top", transform=ax.transAxes)
    ax.text(0.0, 0.92, DEFINITIONS, fontsize=9.5, va="top", family="sans-serif",
            transform=ax.transAxes, linespacing=1.45)


# ── figure ────────────────────────────────────────────────────────────────────

def fig_viewing_geometry(df: pd.DataFrame | None = None, out=None):
    """The four-panel viewing-geometry figure (see the module docstring).

    Args:
        df: The table of :func:`fig_red_scan.build_table`; read from its cache
            (or built) if ``None``.
        out: Path to save the PNG; ``None`` does not save.

    Returns:
        ``(fig, tr)``: the Figure and the per-bin medians of :func:`track`.
    """
    if df is None:
        df, _ = frs.build_table()
    df = add_mirrored_dphi(df)
    tr = track(df)

    with mpl.rc_context(RC):
        fig = plt.figure(figsize=(13.0, 11.5), constrained_layout=True)
        gs = fig.add_gridspec(2, 2)
        _panel_sketch(fig.add_subplot(gs[0, 0], projection="3d"), *EXAMPLE)
        _panel_sky(fig.add_subplot(gs[0, 1], projection="polar"), df, tr)
        _panel_scan(fig.add_subplot(gs[1, 0]), tr)
        _panel_text(fig.add_subplot(gs[1, 1]))
        fig.suptitle(f"PACE OCI viewing geometry at the PAB v{frs.PAB_VERSION} "
                     f"matchups (n = {len(df)})", fontsize=13)
        if out is not None:
            fig.savefig(out)
    return fig, tr


# ── CLI ───────────────────────────────────────────────────────────────────────

#: Figures by number: ``python fig_viewing_geometry.py <n>``.
FIGURES = {
    1: "OCI viewing geometry: sketch, sky map, angles vs iy, definitions "
       "(fig_viewing_geometry.png)",
}


def main(flg: int):
    """Make figure ``flg`` (see :data:`FIGURES`) into :data:`DEFAULT_OUT_DIR`."""
    if flg == 1:
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = DEFAULT_OUT_DIR / "fig_viewing_geometry.png"
        fig, tr = fig_viewing_geometry(out=out)
        plt.close(fig)
        print(tr.round(1).to_string(index=False))
        print(f"✓ {out}")
    else:
        raise ValueError(f"Unknown figure {flg}; choose from {FIGURES}")


if __name__ == "__main__":
    # python fig_viewing_geometry.py <n>; no argument means figure 1
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
