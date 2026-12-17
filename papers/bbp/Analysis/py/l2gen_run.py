"""
Run OCSSW ``l2gen`` on PACE OCI L1B granules of matchups
(``papers/bbp/prompts/atmospheric_corrections.md``, Prompts/l2gen).

Each matchup gets a folder ``$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/``::

    l1b/   the L1B granule
    nasa/  the NASA L2 AOP granule (the reference)
    anc/   getanc's par file (the ancillary files live in $OCSSWROOT/var/anc)
    runs/<run>/  l2gen.par, the L2 output and the log of one run

Every run keeps its par file, so it can be repeated with
``l2gen par=l2gen.par``.

The OCSSW environment comes from ``papers/bbp/ocssw_env.sh`` (sourced in a
bash subprocess for every command).

Usage:
    python papers/bbp/Analysis/py/l2gen_run.py <step> <wmo> <cycle> [run]

    download: L1B and NASA L2 into the matchup folder
    nasa:     the NASA L2 only
    ancnames: print the dynamic ancillary files listed in the NASA L2
    cmc:      fetch the NASA L2's CMC SST file from PO.DAAC into anc_files/
    getanc:   the ancillary par file
    nasaanc:  the ancillary par file from the NASA L2's own list, with the
              files in $PAB_DATA_DIR/scrutinize/anc_files/ (no getanc)
    run:      l2gen with the OCI defaults on a box around the fitted pixel
    compare:  the run against the NASA L2 at the fitted pixel and over the box
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import fig_atmcorr as fa
from pab.pace import cloud, l1b

# ── constants ─────────────────────────────────────────────────────────────────

#: The environment script that sets OCSSWROOT and the X11 library path.
ENV_SCRIPT = Path(__file__).resolve().parents[2] / "ocssw_env.sh"
#: Root of the per-matchup folders.
SCRUTINIZE = fa.frs.CACHE_DIR
#: Half-size of the l2gen box around the fitted pixel (lines and pixels).
HALF_BOX = 50
#: Products written by the baseline run. The NASA V3.2 file holds the same
#: geophysical products (``l2prod`` in its input_parameters).
BASE_PRODUCTS = "Rrs Rrs_unc aot_865 angstrom avw nflh l2_flags"
#: Shared folder for ancillary files fetched outside getanc (``nasaanc`` step).
ANC_DIR = SCRUTINIZE / "anc_files"
#: l2gen keys of the dynamic ancillary files in the NASA input_parameters.
ANC_KEYS = ("met1", "met2", "met3", "ozone1", "ozone2", "ozone3",
            "anc_profile1", "anc_profile2", "anc_profile3",
            "anc_aerosol1", "anc_aerosol2", "anc_aerosol3", "icefile", "sstfile")
#: PO.DAAC collection serving the CMC SST files NASA uses (``cmc`` step).
CMC_SHORT_NAME = "CMC0.1deg-CMC-L4-GLOB-v3.0"


# ── paths and matchups ────────────────────────────────────────────────────────

def matchup_dir(wmo: int, cycle: int) -> Path:
    """``$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/``."""
    return SCRUTINIZE / f"{wmo}_{cycle}"


def matchup_row(wmo: int, cycle: int) -> pd.Series:
    """The row of :func:`fig_atmcorr.load_table` for one matchup."""
    df, _ = fa.load_table()
    row = df[(df["wmo"] == wmo) & (df["cycle"] == cycle)]
    if len(row) != 1:
        raise KeyError(f"{wmo}/{cycle}: {len(row)} matchups in the table")
    return row.iloc[0]


def local_files(wmo: int, cycle: int) -> dict:
    """Paths of the L1B and NASA L2 files of a matchup (may not exist yet)."""
    row = matchup_row(wmo, cycle)
    d = matchup_dir(wmo, cycle)
    return {"l1b": d / "l1b" / l1b.l1b_name_for_aop(row["granule"]),
            "nasa": d / "nasa" / row["granule"], "row": row}


# ── steps ─────────────────────────────────────────────────────────────────────

def download(wmo: int, cycle: int, keys: tuple = ("nasa", "l1b")) -> dict:
    """Download the NASA L2 and/or L1B granules of a matchup (idempotent)."""
    f = local_files(wmo, cycle)
    row = f["row"]
    for key, url in (("nasa", row["url"]), ("l1b", None)):
        if key not in keys:
            continue
        if f[key].exists():
            print(f"have {f[key]}")
            continue
        if url is None:
            url = l1b.l1b_source_for_aop(row["granule"])
        t0 = time.time()
        p = cloud.download_granule(url, f[key].parent)
        print(f"downloaded {p} ({p.stat().st_size / 1e9:.2f} GB, "
              f"{(time.time() - t0) / 60:.1f} min)", flush=True)
    return f


def ocssw(cmd: str, cwd: Path, log: Path | None = None) -> subprocess.CompletedProcess:
    """Run ``cmd`` in bash with the OCSSW environment sourced.

    Output goes to ``log`` if given (and is returned either way).
    """
    script = f"source {shlex.quote(str(ENV_SCRIPT))} >/dev/null && {cmd}"
    res = subprocess.run(["bash", "-c", script], cwd=cwd, capture_output=True, check=False,
                         text=True, env=os.environ.copy())
    if log is not None:
        log.write_text(f"$ {cmd}\n\n{res.stdout}\n--- stderr ---\n{res.stderr}")
    return res


def getanc(wmo: int, cycle: int) -> Path:
    """Fetch the ancillary files for the L1B with ``getanc``.

    Writes ``anc/l2gen.anc`` (a par file naming the files) and the log.
    """
    f = local_files(wmo, cycle)
    adir = matchup_dir(wmo, cycle) / "anc"
    adir.mkdir(parents=True, exist_ok=True)
    out = adir / "l2gen.anc"
    cmd = f"getanc --use_filename {shlex.quote(str(f['l1b']))} --ofile {out.name}"
    res = ocssw(cmd, adir, log=adir / "getanc.log")
    if res.returncode != 0 or not out.exists():
        raise RuntimeError(f"getanc failed ({res.returncode}); see {adir / 'getanc.log'}")
    print(out.read_text())
    return out


def nasa_anc_names(wmo: int, cycle: int) -> dict:
    """The dynamic ancillary files NASA used, from the L2's input_parameters.

    Returns ``{l2gen key: file name}`` for the keys in :data:`ANC_KEYS`
    whose value is a bare file name (static files under ``$OCDATAROOT`` are
    left out, since every OCSSW install has them).
    """
    import h5py

    with h5py.File(local_files(wmo, cycle)["nasa"]) as h:
        p = h["processing_control/input_parameters"].attrs
        out = {}
        for k in ANC_KEYS:
            v = p[k]
            v = (v.decode() if isinstance(v, bytes) else str(v)).strip()
            if v and "$" not in v and "/" not in v:
                out[k] = v
    return out


def fetch_cmc(wmo: int, cycle: int) -> Path:
    """Fetch the CMC SST file of the NASA L2's ancillary list from PO.DAAC.

    PO.DAAC's ``CMC0.1deg-CMC-L4-GLOB-v3.0`` serves the files under the
    names OCSSW uses, through Earthdata (``~/.netrc``), so this works from
    anywhere. The file goes to :data:`ANC_DIR`.
    """
    import earthaccess

    name = nasa_anc_names(wmo, cycle)["sstfile"]
    out = ANC_DIR / name
    if out.exists():
        print(f"have {out}")
        return out
    day = f"{name[:4]}-{name[4:6]}-{name[6:8]}"
    earthaccess.login(strategy="netrc")
    hits = earthaccess.search_data(short_name=CMC_SHORT_NAME, temporal=(day, day))
    hits = [g for g in hits if any(name in u for u in g.data_links())]
    if len(hits) != 1:
        raise RuntimeError(f"{name}: {len(hits)} PO.DAAC granules")
    ANC_DIR.mkdir(parents=True, exist_ok=True)
    earthaccess.download(hits, str(ANC_DIR))
    print(f"downloaded {out}")
    return out


def nasa_anc(wmo: int, cycle: int) -> Path:
    """Write ``anc/l2gen.anc`` naming NASA's ancillary files in :data:`ANC_DIR`.

    Replaces :func:`getanc` when oceandata.sci.gsfc.nasa.gov cannot be
    reached: the files are fetched elsewhere (``fetch_anc.sh``) and copied
    into :data:`ANC_DIR`. Raises, listing the missing names, if any is absent.
    """
    names = nasa_anc_names(wmo, cycle)
    missing = sorted({v for v in names.values() if not (ANC_DIR / v).exists()})
    if missing:
        raise FileNotFoundError(f"missing in {ANC_DIR}:\n  " + "\n  ".join(missing))
    adir = matchup_dir(wmo, cycle) / "anc"
    adir.mkdir(parents=True, exist_ok=True)
    out = adir / "l2gen.anc"
    out.write_text("# ancillary files of the NASA L2 (processing_control/input_parameters)\n"
                   + "".join(f"{k}={ANC_DIR / v}\n" for k, v in names.items()))
    print(out.read_text())
    return out


def box(row: pd.Series, half: int = HALF_BOX, n_line: int = 1709,
        n_pix: int = 1272) -> dict:
    """1-based, inclusive ``sline/eline/spixl/epixl`` around the fitted pixel."""
    ix, iy = int(row["ix"]), int(row["iy"])
    return {"sline": max(1, ix + 1 - half), "eline": min(n_line, ix + 1 + half),
            "spixl": max(1, iy + 1 - half), "epixl": min(n_pix, iy + 1 + half)}


def write_par(wmo: int, cycle: int, run: str, extra: dict | None = None,
              products: str = BASE_PRODUCTS, use_anc: bool = True) -> Path:
    """Write ``runs/<run>/l2gen.par`` for a box around the fitted pixel.

    The par file reads the ancillary par file, so ``l2gen par=l2gen.par``
    repeats the run. ``extra`` adds or overrides options (for the switches of
    prompt 10). ``use_anc=False`` leaves out the ancillary par file, so
    l2gen falls back to its climatologies (a test run, not a baseline).
    """
    f = local_files(wmo, cycle)
    rdir = matchup_dir(wmo, cycle) / "runs" / run
    rdir.mkdir(parents=True, exist_ok=True)
    b = box(f["row"])
    anc = matchup_dir(wmo, cycle) / "anc" / "l2gen.anc"
    lines = [f"# l2gen run '{run}' for {wmo}/{cycle}, fitted pixel "
             f"(ix, iy) = ({int(f['row']['ix'])}, {int(f['row']['iy'])}) 0-based",
             f"par={anc}" if use_anc else "# no ancillary par file: climatology",
             "suite=AOP",                 # the suite of the NASA V3.2 file
             f"ifile={f['l1b']}",
             f"ofile={rdir / 'l2.nc'}",
             f"l2prod={products}",
             "proc_uncertainty=1"]
    lines += [f"{k}={v}" for k, v in b.items()]
    lines += [f"{k}={v}" for k, v in (extra or {}).items()]
    par = rdir / "l2gen.par"
    par.write_text("\n".join(lines) + "\n")
    return par


def run_l2gen(wmo: int, cycle: int, run_name: str = "baseline",
              extra: dict | None = None, use_anc: bool = True,
              products: str = BASE_PRODUCTS) -> Path:
    """Run ``l2gen`` for one matchup and return the output path."""
    par = write_par(wmo, cycle, run_name, extra, products=products, use_anc=use_anc)
    rdir = par.parent
    t0 = time.time()
    res = ocssw("l2gen par=l2gen.par", rdir, log=rdir / "l2gen.log")
    dt = time.time() - t0
    out = rdir / "l2.nc"
    if res.returncode != 0 or not out.exists():
        raise RuntimeError(f"l2gen failed ({res.returncode}) after {dt:.0f} s; "
                           f"see {rdir / 'l2gen.log'}")
    print(f"✓ {out} ({dt / 60:.1f} min)")
    return out


# ── comparison with the NASA L2 ───────────────────────────────────────────────

def read_l2(path: Path, lines: slice, pixels: slice) -> dict:
    """Rrs, lat, lon, aot_865, angstrom and l2_flags over a window of an L2 file.

    netCDF4 applies the scale, offset and fill of each variable.
    """
    import netCDF4

    out = {}
    with netCDF4.Dataset(path) as nc:
        g, n = nc["geophysical_data"], nc["navigation_data"]
        out["wave"] = np.asarray(nc["sensor_band_parameters"]["wavelength_3d"][:], float)
        out["Rrs"] = np.ma.filled(g["Rrs"][lines, pixels, :].astype(float), np.nan)
        for v in ("aot_865", "angstrom"):
            out[v] = np.ma.filled(g[v][lines, pixels].astype(float), np.nan)
        out["l2_flags"] = np.asarray(g["l2_flags"][lines, pixels])
        out["lat"] = np.asarray(n["latitude"][lines, pixels], float)
        out["lon"] = np.asarray(n["longitude"][lines, pixels], float)
    return out


def compare(wmo: int, cycle: int, run_name: str = "baseline") -> dict:
    """Our l2gen output against the NASA L2, at the fitted pixel and over the box.

    The box of our output starts at (sline, spixl) of the NASA grid; the
    lat/lon of the two must agree at every pixel, or the grids are not the
    same and the comparison raises.

    Returns:
        A dict with ``wave``, ``ours`` and ``nasa`` (Rrs at the fitted pixel),
        ``diff`` (ours - NASA), the box statistics ``box_med``, ``box_p95``
        (median and 95th percentile of |diff| per band over pixels valid in
        both), the aerosol products and flags at the pixel, and ``n_valid``.
    """
    f = local_files(wmo, cycle)
    row = f["row"]
    b = box(row)
    ny, nx = b["eline"] - b["sline"] + 1, b["epixl"] - b["spixl"] + 1
    ours = read_l2(matchup_dir(wmo, cycle) / "runs" / run_name / "l2.nc",
                   slice(0, ny), slice(0, nx))
    nasa = read_l2(f["nasa"], slice(b["sline"] - 1, b["eline"]),
                   slice(b["spixl"] - 1, b["epixl"]))
    dlat = np.nanmax(np.abs(ours["lat"] - nasa["lat"]))
    dlon = np.nanmax(np.abs(ours["lon"] - nasa["lon"]))
    if dlat > 1e-4 or dlon > 1e-4:
        raise RuntimeError(f"grids differ: max |Δlat| {dlat:.2e}, |Δlon| {dlon:.2e}")
    if not np.array_equal(ours["wave"], nasa["wave"]):
        raise RuntimeError("band sets differ")

    i, j = int(row["ix"]) - (b["sline"] - 1), int(row["iy"]) - (b["spixl"] - 1)
    d = ours["Rrs"] - nasa["Rrs"]
    ok = np.isfinite(d).all(axis=2)
    ad = np.abs(d[ok])
    return {"wave": nasa["wave"], "ours": ours["Rrs"][i, j], "nasa": nasa["Rrs"][i, j],
            "diff": d[i, j], "box_med": np.median(ad, axis=0),
            "box_p95": np.percentile(ad, 95, axis=0), "n_valid": int(ok.sum()),
            "n_box": int(ok.size), "max_dlatlon": max(dlat, dlon),
            "pixel": {k: (ours[k][i, j], nasa[k][i, j])
                      for k in ("aot_865", "angstrom", "l2_flags")}}


def compare_report(c: dict, quant: float = 2e-6) -> str:
    """Plain-text summary of :func:`compare`."""
    w, dd = c["wave"], c["diff"]
    k = int(np.nanargmax(np.abs(dd)))
    lines = [f"grid check: max |Δlat|,|Δlon| = {c['max_dlatlon']:.1e} deg",
             f"pixel: max |ours - NASA| = {abs(dd[k]):.2e} sr^-1 at {w[k]:.0f} nm; "
             f"{int((np.abs(dd) <= quant).sum())} of {len(dd)} bands within {quant:g}",
             f"box: {c['n_valid']} of {c['n_box']} pixels valid in both; median over "
             f"bands of the per-band median |diff| = {np.median(c['box_med']):.2e}, "
             f"max per-band 95th pct = {np.max(c['box_p95']):.2e}"]
    for key, (a, b) in c["pixel"].items():
        lines.append(f"  {key}: ours {a}, NASA {b}")
    for lam in (413, 442, 490, 555, 620, 672, 698):
        i = int(np.argmin(np.abs(w - lam)))
        lines.append(f"  {w[i]:.0f} nm: ours {c['ours'][i]:.6f}  NASA {c['nasa'][i]:.6f}  "
                     f"diff {dd[i]:+.2e}")
    return "\n".join(lines)


# ── main ──────────────────────────────────────────────────────────────────────

STEPS = ("download", "nasa", "ancnames", "cmc", "getanc", "nasaanc", "run", "compare")


def main(step: str, wmo: int, cycle: int, run_name: str = "baseline"):
    """Run ``step`` (see :data:`STEPS`) for matchup ``wmo``/``cycle``."""
    if step == "download":
        download(wmo, cycle)
    elif step == "nasa":
        download(wmo, cycle, keys=("nasa",))
    elif step == "ancnames":
        for k, v in nasa_anc_names(wmo, cycle).items():
            print(f"{k}={v}")
    elif step == "cmc":
        fetch_cmc(wmo, cycle)
    elif step == "getanc":
        getanc(wmo, cycle)
    elif step == "nasaanc":
        nasa_anc(wmo, cycle)
    elif step == "run":
        run_l2gen(wmo, cycle, run_name)
    elif step == "compare":
        print(compare_report(compare(wmo, cycle, run_name)))
    else:
        raise ValueError(f"Unknown step {step!r}; choose from {STEPS}")


if __name__ == "__main__":
    # python l2gen_run.py <step> <wmo> <cycle> [run]
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]),
         *(sys.argv[4:5] or []))
