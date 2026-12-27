"""
Remote read of the PACE OCI L1B reflectance around a matchup
(``papers/bbp/prompts/clouds.md``, Prompts/Analysis, prompt 5).

**What is read,** for the 101 scans centred on the fitted pixel and the full
swath: ``rhot`` and its quality flag at the bands nearest 442, 555, 670 and
865 nm and at all nine SWIR channels (they share one stored piece, so the seven
others cost nothing); latitude, longitude, the four angles, the geolocation
flag and the water mask; and per scan the time, the mirror side and the flags.

**How.** The file is 1.8 GB, but it is stored in pieces of 40 bands x 16 scans
x 1,272 pixels. The addresses of the pieces come from the metadata of the file.
All pieces of a cycle are then fetched together, and ``h5py`` decodes them as
it would from a file on disk (:class:`RangeFile`). A plain ``h5py`` read
fetches one block after the other and is several times slower (``plain``).

Each cycle is one HDF5 file in ``$PAB_DATA_DIR/scrutinize/clouds/l1b/``, named
by its matchup id. A re-run skips what is there.

``test`` reads every cycle whose L1B file is on disk remotely and compares
each array with that file.

Usage:
    python papers/bbp/Analysis/py/cloud_l1b.py test [n] | plain | pairs | status | report
"""

from __future__ import annotations

import csv
import io
import multiprocessing as mp
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

import cloud_flags as cf
import f_table as ft
import fig_atmcorr as fa
import l2gen_run as lr
import l2gen_samescan as ls
from pab.pace import l1b

# ── constants ─────────────────────────────────────────────────────────────────

OUT_DIR = cf.OUT_DIR
CACHE = OUT_DIR / "l1b"
STATUS = OUT_DIR / "cloud_l1b_status.csv"
TEST = OUT_DIR / "cloud_l1b_test.csv"
PLAIN = OUT_DIR / "cloud_l1b_plain.csv"
REPORT = OUT_DIR / "cloud_l1b_report.txt"
STATUS_COLS = ("matchup_id", "ok", "n_proc", "mb_meta", "mb_data", "n_req", "cmr_s", "read_s",
               "error")

HALF = lr.HALF_BOX
#: Bands asked for (nm), per detector group. All SWIR channels are kept.
BANDS = {"blue": (442, 555), "red": (670, 865)}
GEO = ("latitude", "longitude", "solar_zenith", "solar_azimuth", "sensor_zenith",
       "sensor_azimuth", "quality_flag", "watermask")
SCAN = ("time", "HAM_side", "scan_quality_flags")
#: Block of the metadata reads (bytes). They are small and scattered.
BLOCK = 2 ** 18
N_BLOCK = 128
N_PROC = 6
#: The same for the pairs of prompt 6 (as many as prompt 1 used).
N_PAIRS = 10
N_TRY = 3
#: Cycles read one at a time, for the time of a single read.
N_ALONE = 10
#: The limits of the prompt.
MAX_MB, MAX_S = 200.0, 120.0


# ── remote file ───────────────────────────────────────────────────────────────

class RangeFile(io.RawIOBase):
    """A remote file for ``h5py`` that serves the ranges fetched ahead.

    A read that lies in a range fetched by :meth:`fetch` is served from memory.
    Any other goes to the block cache of the fsspec file. Bytes are counted.
    """

    def __init__(self, fs, url: str, block: int = BLOCK):
        super().__init__()
        self.fs, self.url, self.pos = fs, url, 0
        self.f = fs.open(url, block_size=block, cache_type="blockcache",
                         cache_options={"maxblocks": N_BLOCK})
        self.held: dict[int, bytes] = {}
        self.n_meta = self.n_data = self.n_req = 0
        inner = self.f.cache.fetcher

        def counted(a, b):
            data = inner(a, b)
            self.n_meta += len(data)
            self.n_req += 1
            return data
        self.f.cache.fetcher = counted

    def fetch(self, ranges: list[tuple[int, int]]):
        """Fetch (offset, size) ranges together and hold them."""
        data = self.fs.cat_ranges([self.url] * len(ranges), [a for a, _ in ranges],
                                  [a + n for a, n in ranges], on_error="raise")
        for (a, n), d in zip(ranges, data):
            if len(d) != n:
                raise IOError(f"range {a}+{n}: got {len(d)} bytes")
            self.held[a] = d
        self.n_data += sum(map(len, data))
        self.n_req += len(ranges)

    def readinto(self, buf):                                       # noqa: D102
        n = len(buf)
        d = self.held.get(self.pos)
        if d is not None and len(d) >= n:
            d = d[:n]
        else:
            self.f.seek(self.pos)
            d = self.f.read(n)
        buf[:len(d)] = d
        self.pos += len(d)
        return len(d)

    def seek(self, off, whence=0):                                 # noqa: D102
        self.pos = {0: 0, 1: self.pos, 2: self.f.size}[whence] + off
        return self.pos

    def tell(self):                                                # noqa: D102
        return self.pos

    def readable(self):                                            # noqa: D102
        return True

    def seekable(self):                                            # noqa: D102
        return True

    def close(self):                                               # noqa: D102
        if not self.closed:
            self.f.close()
            self.held.clear()
        super().close()


# ── one cycle ─────────────────────────────────────────────────────────────────

def chosen(h: h5py.File) -> dict:
    """``{group: indices}`` of the bands nearest to :data:`BANDS`, all of SWIR."""
    out = {}
    for g, want in BANDS.items():
        w = h[f"sensor_band_parameters/{g}_wavelength"][:]
        out[g] = [int(np.argmin(np.abs(w - x))) for x in want]
    out["SWIR"] = list(range(h["sensor_band_parameters/SWIR_wavelength"].shape[0]))
    return out


def scans(h: h5py.File, ix: int) -> tuple[int, int]:
    """First scan of the box and one past the last, inside the granule."""
    return max(0, ix - HALF), min(h["geolocation_data/latitude"].shape[0], ix + HALF + 1)


def pieces(h: h5py.File, ix: int) -> list[tuple[int, int]]:
    """(offset, size) of every stored piece the box needs."""
    i0, i1 = scans(h, ix)
    out = set()

    def add(d, bands):
        nb, ns = (d.chunks[0], d.chunks[1]) if d.ndim == 3 else (None, d.chunks[0])
        for i in range(i0 // ns * ns, i1, ns):
            for b in ({k // nb * nb for k in bands} if nb else (None,)):
                c = d.id.get_chunk_info_by_coord((i, 0) if b is None else (b, i, 0))
                if c.byte_offset is not None:      # a piece of fill values only is not stored
                    out.add((c.byte_offset, c.size))
    for g, ks in chosen(h).items():
        for v in ("rhot", "qual"):
            add(h[f"observation_data/{v}_{g}"], ks)
    for v in GEO:
        add(h[f"geolocation_data/{v}"], None)
    return sorted(out)


def extract(h: h5py.File, ix: int) -> dict:
    """The arrays of one cycle, as stored (no scaling), from an open L1B file."""
    i0, i1 = scans(h, ix)
    out, wave, gain = {}, [], []
    rhot, qual = [], []
    for g, ks in chosen(h).items():
        s = h["sensor_band_parameters"]
        for v, box in (("rhot", rhot), ("qual", qual)):
            d = h[f"observation_data/{v}_{g}"]
            box += [d[k, i0:i1, :] for k in ks] if g != "SWIR" else list(d[:, i0:i1, :])
        wave += list(s[f"{g}_wavelength"][:][ks])
        gain += list(s["SWIR_gain_type"][:]) if g == "SWIR" else [0] * len(ks)
    out["rhot"], out["qual"] = np.stack(rhot), np.stack(qual)
    out["wave"], out["high_gain"] = np.array(wave, "f4"), np.array(gain, "u1")
    for v in GEO:
        out[v] = h[f"geolocation_data/{v}"][i0:i1, :]
    for v in SCAN:
        out[f"scan_{v}"] = h[f"scan_line_attributes/{v}"][i0:i1]
    out["scan0"] = np.array(i0, "i4")
    for v in ("date_created", "processing_version"):
        out[v] = np.array(h.attrs[v])
    return out


def write(mid: str, a: dict, ix: int, iy: int):
    """Write one cycle to the cache; the file appears only when complete."""
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = CACHE / f"{mid}.part"
    with h5py.File(tmp, "w") as h:
        for k, v in a.items():
            kw = ({"compression": "gzip", "shuffle": True,
                   "chunks": (1, *v.shape[1:]) if v.ndim == 3 else v.shape}
                  if v.ndim >= 2 else {})
            h.create_dataset(k, data=v, **kw)
        h.attrs.update(ix=ix, iy=iy, matchup_id=mid)
    tmp.rename(CACHE / f"{mid}.h5")


def load(mid: str, decode: bool = True) -> dict:
    """The arrays of one cycle from the cache; fills NaN and angles in degrees."""
    with h5py.File(CACHE / f"{mid}.h5", "r") as h:
        a = {k: v[()] for k, v in h.items()}
        a.update(ix=int(h.attrs["ix"]), iy=int(h.attrs["iy"]))
    if decode:
        for k in ("rhot", *GEO[:6]):
            v = a[k].astype("f4")
            v[a[k] == -32767] = np.nan
            a[k] = v * 0.01 if a[k].dtype == np.int16 else v
    return a


_SESS = None


def _init():
    global _SESS                                   # pylint: disable=global-statement
    _SESS = fa._session()                          # pylint: disable=protected-access


def read_cycle(mid: str, url_l2: str, ix: int, iy: int, n_proc: int = 1) -> dict:
    """Read one cycle remotely into the cache. Returns its status row."""
    row = {"matchup_id": mid, "ok": 0, "n_proc": n_proc, "error": ""}
    for attempt in range(N_TRY):
        try:
            if _SESS is None:
                _init()
            t0 = time.time()
            url = l1b.l1b_source_for_aop(url_l2)
            t1 = time.time()
            with RangeFile(_SESS, url) as f:
                with h5py.File(f, "r") as h:
                    f.fetch(pieces(h, ix))
                    a = extract(h, ix)
                row.update(mb_meta=round(f.n_meta / 1e6, 2), mb_data=round(f.n_data / 1e6, 2),
                           n_req=f.n_req)
            row.update(ok=1, error="", cmr_s=round(t1 - t0, 1), read_s=round(time.time() - t1, 1))
            write(mid, a, ix, iy)
            return row
        except Exception as e:  # pylint: disable=broad-except
            row["error"] = f"{type(e).__name__}: {e}"[:200].replace("\n", " ")
            time.sleep(5 * (attempt + 1))
            globals()["_SESS"] = None
    return row


def run(todo: pd.DataFrame, n_proc: int = N_PROC):
    """Read the cycles of ``todo`` (rows of the matchup table) not yet cached."""
    todo = todo[[not (CACHE / f"{m}.h5").exists() for m in todo["matchup_id"]]]
    print(f"{len(todo)} cycles to read, {n_proc} at a time", flush=True)
    new, t0, bad = not STATUS.exists(), time.time(), 0
    jobs = list(zip(todo["matchup_id"], todo["url"], todo["ix"].astype(int),
                    todo["iy"].astype(int)))
    with open(STATUS, "a", newline="", encoding="utf-8") as fh, \
            ProcessPoolExecutor(n_proc, mp_context=mp.get_context("spawn")) as ex:
        w = csv.DictWriter(fh, fieldnames=STATUS_COLS)
        if new:
            w.writeheader()
        for n, fut in enumerate(as_completed([ex.submit(read_cycle, *j, n_proc)
                                              for j in jobs]), 1):
            o = fut.result()
            bad += not o["ok"]
            w.writerow(o)
            fh.flush()
            print(f"  {n}/{len(jobs)} {o['matchup_id']} {o.get('read_s')} s {o['error']}",
                  flush=True)
    print(f"done: {len(jobs)} tried, {bad} failed, {time.time() - t0:.0f} s", flush=True)


# ── test against the files on disk ────────────────────────────────────────────

def on_disk() -> pd.DataFrame:
    """Matchups whose L1B granule is on disk, with its path."""
    here: dict[str, Path] = {}
    for p in [*lr.SCRUTINIZE.glob("*/l1b/PACE_OCI*.L1B.V3.nc"),
              *lr.SCRUTINIZE.parent.glob("L1B/PACE_OCI*.L1B.V3.nc")]:
        here.setdefault(p.name, p)
    df = ls.load()
    df["path"] = [here.get(l1b.l1b_name_for_aop(u)) for u in df["url"]]
    return df[df["path"].notna()].reset_index(drop=True)


def shift_test(ref: np.ndarray, x: np.ndarray, rank_ref: bool = True) -> tuple:
    """Shift (scan, pixel) within +-2 of ``x`` that follows ``ref`` best, and rho there."""
    best = (-2.0, 0, 0)
    n, m = ref.shape
    r = ref[2:n - 2, 2:m - 2].ravel()
    r = pd.Series(r).rank().to_numpy() if rank_ref else r
    for a in range(-2, 3):
        for b in range(-2, 3):
            y = x[2 + a:n - 2 + a, 2 + b:m - 2 + b].ravel()
            ok = np.isfinite(y) & np.isfinite(r)
            if ok.sum() < 500 or np.std(r[ok]) == 0:
                return np.nan, np.nan, np.nan
            c = np.corrcoef(r[ok], pd.Series(y[ok]).rank())[0, 1]
            best = max(best, (c, a, b))
    return best[1], best[2], best[0]


def compare(r) -> dict:
    """One cycle: remote against disk, and the L1B grid against the L2 grid."""
    a = load(r["matchup_id"], decode=False)
    with h5py.File(r["path"], "r") as h:
        b = extract(h, int(r["ix"]))
    keys = [k for k in b if k not in ("date_created", "processing_version")]
    out = {"matchup_id": r["matchup_id"], "wmo": r["wmo"], "cycle": r["cycle"],
           "month": re.search(r"\.(\d{6})", r["path"].name).group(1),
           "n_scan": a["rhot"].shape[1], "chunks_ok": True,
           "same_date": a["date_created"] == b["date_created"],
           "version": a["processing_version"].item().decode(),
           "n_array": len(keys), "n_differ": sum(
               not (a[k].shape == b[k].shape and a[k].dtype == b[k].dtype
                    and a[k].tobytes() == b[k].tobytes()) for k in keys),
           "max_drhot": float(np.max(np.abs(a["rhot"] - b["rhot"])))
           if a["rhot"].shape == b["rhot"].shape else np.nan}
    with h5py.File(r["path"], "r") as h:
        o = h["observation_data"]
        out["chunks_ok"] = (o["rhot_blue"].chunks == o["rhot_red"].chunks == (40, 16, 1272)
                            and o["rhot_SWIR"].chunks == (9, 16, 1272))
    d = load(r["matchup_id"])
    i, j = d["ix"] - int(d["scan0"]), d["iy"]
    # the 101 x 101 box of the L2 file (prompt 1), at the same scan and pixel numbers
    with h5py.File(cf.BOXES, "r") as h:
        lat, lon, fl = (h[k][int(r["k"])] for k in ("lat", "lon", "flags"))
    j0, j1 = max(0, j - HALF), min(d["latitude"].shape[1], j + HALF + 1)
    at = (slice(HALF - i, HALF - i + d["latitude"].shape[0]),
          slice(j0 - j + HALF, j1 - j + HALF))
    out["dlat_box"] = float(np.nanmax(np.abs(d["latitude"][:, j0:j1] - lat[at])))
    dl = np.abs(d["longitude"][:, j0:j1] - lon[at])
    out["dlon_box"] = float(np.nanmax(np.minimum(dl, 360 - dl)))
    out["n_l2"] = int(np.isfinite(lat[at]).sum())
    out["d_theta_s"] = float(d["solar_zenith"][i, j] - r["theta_s"])
    out["d_theta_v"] = float(d["sensor_zenith"][i, j] - r["theta_v"])
    # radiance against the L2 cloud flag, and SWIR against 865 nm
    k865 = int(np.argmin(np.abs(d["wave"] - 865)))
    k1250 = int(np.argmin(np.abs(d["wave"] - 1250.4)))
    cloud = ((fl[at].astype(np.int64) & ft.CLDICE) != 0).astype(float)
    x865, x1250 = d["rhot"][k865][:, j0:j1], d["rhot"][k1250][:, j0:j1]
    out["cloud_frac"] = cloud.mean()
    out["sh_scan"], out["sh_pix"], out["sh_rho"] = (
        shift_test(cloud, x865) if .02 < cloud.mean() < .98 else (np.nan,) * 3)
    out["sw_scan"], out["sw_pix"], out["sw_rho"] = shift_test(x865, x1250)
    for n, k in (("865", k865), ("1250", k1250)):
        out[f"rhot{n}_pixel"] = float(d["rhot"][k][i, j])
    for k, w in enumerate(d["wave"]):
        out[f"fill_{w:.0f}"] = float(np.isnan(d["rhot"][k]).mean())
        out[f"sat_{w:.0f}"] = float(((d["qual"][k] & 1) != 0).mean())
    out["cache_mb"] = (CACHE / f"{r['matchup_id']}.h5").stat().st_size / 1e6
    return out


def test(limit: int | None = None):
    """Read every cycle that is on disk remotely, and compare."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    d = on_disk()
    d = d.sample(frac=1, random_state=0)           # any date and place among the first
    d = d.iloc[:limit] if limit else d
    print(f"{len(d)} cycles on disk", flush=True)
    run(d.iloc[:N_ALONE], 1)
    run(d)
    compare_all(d)


def compare_all(d: pd.DataFrame):
    """The comparison table, for the cycles of ``d`` that were read."""
    ids = ls.load()["matchup_id"].tolist()
    pos = {m: k for k, m in enumerate(ids)}
    d = d[[(CACHE / f"{m}.h5").exists() for m in d["matchup_id"]]]
    rows = d.assign(k=d["matchup_id"].map(pos)).to_dict("records")
    with ProcessPoolExecutor(N_PROC, mp_context=mp.get_context("spawn")) as ex:
        pd.DataFrame(list(ex.map(compare, rows))).to_csv(TEST, index=False)
    print(f"✓ {TEST}")


def plain(n: int = 3):
    """The same arrays by a plain ``h5py`` read through the block cache, for the cost."""
    sess, out = fa._session(), []                  # pylint: disable=protected-access
    for r in on_disk().sample(frac=1, random_state=0).iloc[:n].itertuples():
        url = l1b.l1b_source_for_aop(r.url)
        t0 = time.time()
        with RangeFile(sess, url, fa.BLOCK_SIZE) as f, h5py.File(f, "r") as h:
            a = extract(h, int(r.ix))
            mb, nr = f.n_meta / 1e6, f.n_req
        b = load(r.matchup_id, decode=False)
        out.append({"matchup_id": r.matchup_id, "mb": mb, "n_req": nr, "s": time.time() - t0,
                    "same": all(np.array_equal(a[k], b[k], equal_nan=b[k].dtype.kind == "f")
                                for k in b if k in a)})
        print(out[-1], flush=True)
    pd.DataFrame(out).to_csv(PLAIN, index=False)


def pair_ids() -> dict:
    """Matchup ids of the cycles of the ``f`` pairs and of the ``new`` pairs."""
    p = pd.read_csv(cf.OUT_DIR / "cloud_pairs.csv")
    return {k: set(g["matchup_id_1"]) | set(g["matchup_id_2"])
            for k, g in p.groupby(p["set"].eq("new").map({True: "new", False: "f"}))}


def read_pairs():
    """Read the cycles of the ``f`` pairs, then those of the ``new`` pairs (prompt 6)."""
    df, ids = ls.load(), pair_ids()
    for k in ("f", "new"):
        print(f"{k} pairs: {len(ids[k])} cycles", flush=True)
        run(df[df["matchup_id"].isin(ids[k])], N_PAIRS)


def status():
    """How much is read."""
    s = pd.read_csv(STATUS).drop_duplicates("matchup_id", keep="last")
    print(f"{int(s['ok'].sum())} read, {int((s['ok'] == 0).sum())} failed; {len(list(CACHE.glob('*.h5')))} "
          f"in the cache; median {s['read_s'].median():.1f} s")


# ── report ────────────────────────────────────────────────────────────────────

def _d(x, f=".1f") -> str:
    x = pd.Series(x).dropna()
    return (f"median {x.median():{f}}, 5-95 % {x.quantile(.05):{f}} to {x.quantile(.95):{f}}, "
            f"largest {x.max():{f}} (n={len(x)})")


def report():
    """Write the report."""
    t = pd.read_csv(TEST)
    s = pd.read_csv(STATUS).drop_duplicates("matchup_id", keep="last")
    df = ls.load()
    one = CACHE / f"{t['matchup_id'].iloc[0]}.h5"
    with h5py.File(one, "r") as h:
        bands = ", ".join(f"{w:.1f}{'*' if g else ''}" for w, g in zip(h["wave"], h["high_gain"]))
    ok = s[s["ok"] == 1]
    mb = ok["mb_meta"] + ok["mb_data"]
    alone = ok[ok["n_proc"] == 1]
    L = ["THE SAMPLE", f"  {len(on_disk())} cycles ({on_disk()['path'].astype(str).nunique()} granules) with "
         f"the L1B file on disk; {len(ok)} read remotely, {int((s['ok'] == 0).sum())} failed; "
         f"months {t['month'].min()} to {t['month'].max()} ({t['month'].nunique()} different)",
         f"  bands (nm; * = high gain): {bands}",
         f"  pieces 40 x 16 x 1272 (SWIR 9 x 16 x 1272): {int(t['chunks_ok'].sum())} of {len(t)}",
         f"  boxes with fewer than 101 scans: {int((t['n_scan'] < 101).sum())}",
         "", "REMOTE AGAINST DISK",
         f"  file made on the same date: {int(t['same_date'].sum())} of {len(t)}; "
         f"processing {t['version'].value_counts().to_dict()}",
         f"  cycles with every array identical ({t['n_array'].iloc[0]} arrays, byte for byte): "
         f"{int((t['n_differ'] == 0).sum())} of {len(t)}; largest difference of rhot "
         f"{t['max_drhot'].max():.1e}"]
    bad = t[t["n_differ"] > 0]
    if len(bad):
        L.append(bad[["matchup_id", "same_date", "n_differ", "max_drhot"]].to_string(index=False))
    L += ["", "THE GRID, L1B against the L2 box of 101 x 101 pixels at the same scan and pixel numbers",
          f"  largest difference of latitude {t['dlat_box'].max():.1e} deg, longitude "
          f"{t['dlon_box'].max():.1e} deg, over {t['n_l2'].sum()} pixels",
          f"  theta_s, L1B minus table: {t['d_theta_s'].min():+.3f} to {t['d_theta_s'].max():+.3f} deg; "
          f"theta_v {t['d_theta_v'].min():+.3f} to {t['d_theta_v'].max():+.3f}",
          "  shift (scan, pixel) at which rhot(865) follows the CLDICE flag best: "
          + str(t.dropna(subset="sh_rho").groupby(["sh_scan", "sh_pix"]).size().to_dict())
          + f"; rho {_d(t['sh_rho'], '.2f')}",
          *("  shift at which rhot(1250) follows rhot(865) best, " + n + ": "
            + str(g.dropna(subset="sw_rho").groupby(["sw_scan", "sw_pix"]).size().to_dict())
            + f"; rho {_d(g['sw_rho'], '.2f')}"
            for n, g in (("CLDICE above 2 % of the box", t[t["cloud_frac"] > .02]),
                         ("CLDICE below 2 %", t[t["cloud_frac"] <= .02]))),
          "", "MISSING AND SATURATED, mean over the cycles (% of the pixels; full swath)"]
    for c in [c for c in t if c.startswith("fill_")]:
        w = c[5:]
        L.append(f"  {w:>5} nm: missing {100 * t[c].mean():.2f} (largest {100 * t[c].max():.1f}), "
                 f"saturated {100 * t['sat_' + w].mean():.2f} (largest {100 * t['sat_' + w].max():.1f})")
    L += ["", "THE COST OF ONE CYCLE",
          f"  MB in all: {_d(mb)}", f"    of them metadata: {_d(ok['mb_meta'])}",
          f"  requests: {_d(ok['n_req'], '.0f')}",
          f"  s, one cycle at a time: {_d(alone['read_s'])}; plus the CMR search {_d(alone['cmr_s'])}",
          f"  s, {N_PROC} at a time: {_d(ok[ok['n_proc'] > 1]['read_s'])}",
          f"  cache: {_d(t['cache_mb'])} MB"]
    if PLAIN.exists():
        p = pd.read_csv(PLAIN)
        L.append(f"  a plain h5py read of {len(p)} cycles: {', '.join(f'{x:.0f}' for x in p['mb'])} MB, "
                 f"{', '.join(f'{x:.0f}' for x in p['s'])} s; same arrays {int(p['same'].sum())} of {len(p)}")
    tot = ok["read_s"] + ok["cmr_s"]
    worst = (mb.max(), tot.max())
    passed = (t["n_differ"] == 0).all() and len(ok) == len(s) and worst[0] < MAX_MB and worst[1] < MAX_S
    L += ["", f"VERDICT: largest {worst[0]:.0f} MB (limit {MAX_MB:.0f}) and {worst[1]:.0f} s (limit "
          f"{MAX_S:.0f}): {'PASS' if passed else 'NOT PASSED, see above'}",
          "", "THE COST OF THE SETS (mean MB per cycle; hours at the measured rate, "
          f"{N_PROC} at a time)"]
    ids = pair_ids()
    have = {f.stem for f in CACHE.glob("*.h5")}
    many = ok[ok["n_proc"] > 1]
    rate = (many["read_s"] + many["cmr_s"]).mean() / N_PROC
    for n, i in (("cycles of the f pairs", ids["f"]), ("cycles of the new pairs", ids["new"]),
                 ("all matchups", set(df["matchup_id"]))):
        left = len(i - have)
        L.append(f"  {n}: {len(i)} cycles, {len(i) * mb.mean() / 1e3:.1f} GB, "
                 f"{len(i) * rate / 3600:.1f} h, cache {len(i) * t['cache_mb'].mean() / 1e3:.1f} GB; "
                 f"{len(i) - left} already read, {left} left: {left * mb.mean() / 1e3:.1f} GB, "
                 f"{left * rate / 3600:.1f} h")
    text = "\n".join(L)
    REPORT.write_text(text + "\n", encoding="utf-8")
    print(text, f"\n✓ {REPORT}")


def main(step: str = "status", n: str | None = None):
    """Run one step."""
    if step == "compare":
        compare_all(on_disk())
    elif step == "test":
        test(int(n) if n else None)
    else:
        {"plain": plain, "pairs": read_pairs, "status": status, "report": report}[step]()


if __name__ == "__main__":
    main(*sys.argv[1:])
