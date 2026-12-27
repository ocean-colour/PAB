"""
Batch driver of the ``l2gen`` runs for the f estimates
(``papers/bbp/prompts/f_estimates.md``, Prompts/f estimates, prompts 4 and 5).

``f_batch.py list`` draws the pairs: :data:`N_REAL` real and :data:`N_CONTROL`
control pairs at random from ``f_pairs.csv`` (:mod:`f_pairs`), without the
pairs already run and without looking at f. The order in the list is the order
of the draw.

Steps of one cycle (each needs the ones it uses to be done):

``prep``      NASA L2, L1B, the ancillary files of the NASA L2's own list and
              the par file (as ``l2gen_humid.prep``);
``baseline``  l2gen with the NASA options;
``compare``   the fitted pixel against the NASA L2: every band within one
              quantization step (:data:`QUANT`), same bands missing;
``budget``    the three budget runs; the budget must close to
              :data:`CLOSURE` between 400 and 700 nm;
``probe``     cycles of real pairs only: the reference run of the Lr check,
              which must equal the baseline.

Step of one real pair, when both cycles are done: ``lr_check``
(``l2gen_switches.run_lr_only``); the gain check must equal the probe.

``delete`` removes the L1B file of a cycle when all its steps and the Lr check
of every pair of the list that uses it are done. It only removes a file that
this driver downloaded (marker ``l1b/f_batch_download``): the L1B files of the
earlier l2gen work stay.

Every step runs in its own process, since the HDF5 library is not thread safe,
with its output in ``f_batch_logs/``. ``f_batch_status.csv`` has one line per
cycle (or pair) and step. A re-run skips the steps that are done and retries
the others; an l2gen output without a later log is a killed run and is redone.

At most :data:`N_DOWNLOAD` downloads run at once, over all cycles. A cycle is
not started if the folder would pass :data:`DISK_LIMIT_GB`.

Usage:
    python papers/bbp/Analysis/py/f_batch.py list
    python papers/bbp/Analysis/py/f_batch.py pilot     # 4 real, 1 control pair
    python papers/bbp/Analysis/py/f_batch.py run       # every pair of the list
    python papers/bbp/Analysis/py/f_batch.py status
    python papers/bbp/Analysis/py/f_batch.py stop      # stop pilot or run
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import f_pairs as fp
import l2gen_budget as lb
import l2gen_humid as lh
import l2gen_run as lr
import l2gen_switches as sw

# ── constants ─────────────────────────────────────────────────────────────────

LIST = fp.OUT_DIR / "f_l2gen_list.csv"
STATUS = fp.OUT_DIR / "f_batch_status.csv"
LOG_DIR = fp.OUT_DIR / "f_batch_logs"
LOCK_DIR = fp.OUT_DIR / "f_batch_locks"
PID_FILE = LOCK_DIR / "driver.pid"
STATUS_COLS = ["wmo", "cycle", "step", "status", "seconds", "gb_kept", "note", "time"]
#: The draw (Q&A/Prep F13) and its seed.
N_REAL, N_CONTROL, SEED = 30, 10, 20261225
#: Pairs of the pilot: the first of the draw.
PILOT = {"real": 4, "control": 1}
#: Cycles worked on at once, and downloads at once over all cycles.
N_CYCLE, N_DOWNLOAD = 4, 6
#: One stored step of the L2 Rrs is 2.0005e-6 sr^-1.
QUANT = 2.1e-6
#: Largest |rebuilt - product| Rrs of a closed budget, 400-700 nm (sr^-1). The
#: 16 earlier cycles reach 0.25-0.67e-5.
CLOSURE = 1e-5
#: Limit of the folder $PAB_DATA_DIR/scrutinize (Q&A/Prep F14), and the room a
#: new cycle needs (GB).
DISK_LIMIT_GB, CYCLE_GB = 150.0, 2.5
#: Longest time of a step (s).
TIMEOUT = {"prep": 3 * 3600}
TIMEOUT_DEFAULT = 3600
MARKER = "f_batch_download"


# ── the list ──────────────────────────────────────────────────────────────────

def make_list() -> pd.DataFrame:
    """Draw the pairs for l2gen and write :data:`LIST` (refuses to overwrite it)."""
    if LIST.exists():
        raise FileExistsError(f"{LIST} exists; the draw is made once")
    p = pd.read_csv(fp.CSV)
    p = p[~p["already_run"].astype(bool)]
    out = [p[p["kind"] == kind].sample(n, random_state=SEED).assign(draw=range(1, n + 1))
           for kind, n in (("real", N_REAL), ("control", N_CONTROL))]
    d = pd.concat(out)[["kind", "draw", "wmo", "cycle_near", "cycle_far", "days", "bbp10",
                        "chl_neg", "matchup_id_near", "matchup_id_far"]]
    d.to_csv(LIST, index=False)
    return d


def cycles_of(p: pd.DataFrame) -> list[tuple[int, int]]:
    """Distinct (wmo, cycle) of the pairs, in the order of the pairs."""
    return list(dict.fromkeys((int(r.wmo), int(c)) for r in p.itertuples()
                              for c in (r.cycle_near, r.cycle_far)))


def ordered(p: pd.DataFrame) -> pd.DataFrame:
    """The pairs with those that share a far cycle next to each other."""
    key = p["wmo"].astype(str) + "_" + p["cycle_far"].astype(str)
    return p.iloc[np.argsort(key.map({k: i for i, k in enumerate(key.unique())}),
                             kind="stable")]


# ── locks shared by the step processes ────────────────────────────────────────

@contextlib.contextmanager
def file_lock(name: str):
    """Exclusive lock ``name`` (blocks until it is free)."""
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOCK_DIR / f"{name}.lock", "w", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


@contextlib.contextmanager
def download_slot():
    """One of the :data:`N_DOWNLOAD` download slots (waits for a free one)."""
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    while True:
        for k in range(N_DOWNLOAD):
            fh = open(LOCK_DIR / f"slot{k}.lock", "w", encoding="utf-8")
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                fh.close()
                continue
            try:
                yield
            finally:
                fh.close()
            return
        time.sleep(1)


# ── the steps (each runs in its own process) ──────────────────────────────────

def folder_gb(path: Path) -> float:
    """Size of the files under ``path`` (GB)."""
    n = 0
    for f in path.rglob("*"):
        with contextlib.suppress(FileNotFoundError):    # other steps may be at work
            n += f.stat().st_size if f.is_file() else 0
    return n / 1e9


def drop_incomplete(wmo: int, cycle: int, runs):
    """Remove l2gen outputs of ``runs`` that were cut off (no later log).

    The runs of the earlier l2gen work are left alone.
    """
    if (wmo, cycle) in fp.DONE_CYCLES:
        return
    for run in runs:
        out = sw.run_path(wmo, cycle, run)
        log = out.with_name("l2gen.log")
        if out.exists() and not (log.exists()
                                 and log.stat().st_mtime >= out.stat().st_mtime):
            print(f"removing the unfinished {out}")
            out.unlink()


def have(wmo: int, cycle: int, run: str) -> bool:
    """Is there a complete output of ``run``?"""
    drop_incomplete(wmo, cycle, (run,))
    return sw.run_path(wmo, cycle, run).exists()


def step_prep(wmo: int, cycle: int) -> str:
    """Every input of the cycle (``l2gen_humid.prep`` with shared download slots)."""
    f = lr.local_files(wmo, cycle)
    new = [k for k in ("nasa", "l1b") if not f[k].exists()]
    if new and folder_gb(lr.SCRUTINIZE) + CYCLE_GB > DISK_LIMIT_GB:
        raise RuntimeError(f"disk: {lr.SCRUTINIZE} would pass {DISK_LIMIT_GB:.0f} GB")
    if "l1b" in new:
        f["l1b"].parent.mkdir(parents=True, exist_ok=True)
        (f["l1b"].parent / MARKER).touch()
    for k in new:
        with download_slot():
            lr.download(wmo, cycle, keys=(k,))
        if not f[k].exists():
            raise RuntimeError(f"{f[k].name} did not arrive")

    def one(name):
        with file_lock(name):                  # cycles of one day share files
            if (lr.ANC_DIR / name).exists():
                return None
            with download_slot():
                return lh._fetch_one(name)     # pylint: disable=protected-access

    names = lr.nasa_anc_names(wmo, cycle)
    merra = sorted({v for v in names.values() if v.startswith("GMAO_MERRA2")})
    with ThreadPoolExecutor(N_DOWNLOAD) as ex:
        bad = [b for b in ex.map(one, merra) if b]
    if bad:
        raise RuntimeError(f"not fetched: {bad}")
    with file_lock(names["sstfile"]), download_slot():
        lr.fetch_cmc(wmo, cycle)
    lr.nasa_anc(wmo, cycle)
    return "downloaded " + "+".join(new) if new else "files were here"


def step_baseline(wmo: int, cycle: int) -> str:
    """The l2gen run with the NASA options."""
    if have(wmo, cycle, "baseline"):
        return "was here"
    lr.run_l2gen(wmo, cycle)
    return ""


def step_compare(wmo: int, cycle: int) -> str:
    """The baseline against the NASA L2 at the fitted pixel."""
    c = lr.compare(wmo, cycle)
    print(lr.compare_report(c))
    if not np.array_equal(np.isnan(c["ours"]), np.isnan(c["nasa"])):
        raise RuntimeError("different bands are missing")
    d = float(np.nanmax(np.abs(c["diff"])))
    note = f"max |ours - NASA| {d:.1e} at the pixel; box 95th pct {np.max(c['box_p95']):.1e}"
    if d > QUANT:
        raise RuntimeError(note)
    return note


def step_budget(wmo: int, cycle: int) -> str:
    """The three budget runs and their closure."""
    for run, per_band in lb.BUDGET_RUNS.items():
        if not have(wmo, cycle, run):
            prods = ("Rrs " + " ".join(f"{p}_vvv" for p in per_band.split()) + " "
                     + lb.SCALAR_PRODUCTS)
            lr.run_l2gen(wmo, cycle, run, products=prods)
    b = lb.read_budget(wmo, cycle)             # raises if its Rrs is not the baseline's
    m = (b["wave"] >= 400) & (b["wave"] <= 700)
    res = np.abs(lb.to_rrs_units(b)["rebuilt"] - b["Rrs"])[m]
    if not np.isfinite(res).all():
        raise RuntimeError(f"{int((~np.isfinite(res)).sum())} bands without a budget")
    note = f"closes to {1e5 * res.max():.2f}e-5"
    if res.max() > CLOSURE:
        raise RuntimeError(note)
    return note


def step_probe(wmo: int, cycle: int) -> str:
    """The probe run of the switches; it must equal the baseline."""
    drop_incomplete(wmo, cycle, ("sw_probe",))
    d = np.abs(sw.probe(wmo, cycle)["Rrs"] - sw.read_pixel(wmo, cycle, "baseline")["Rrs"])
    if np.nanmax(d) > 0:
        raise RuntimeError(f"probe differs from the baseline by {np.nanmax(d):.1e}")
    return "equals the baseline"


def step_lr_check(wmo: int, near: int, far: int) -> str:
    """The visible-only Lr check of a real pair."""
    drop_incomplete(wmo, near, ("sw_gain_check", sw.lr_vis_run(wmo, near, far)))
    with file_lock("switches_f"):              # one shared json of f values
        f = sw.lr_f(wmo, near, far)
    sw.run_lr_only(wmo, near, far)
    a = sw.pair_analysis(wmo, near, far)
    if np.any(a["rows"]["gain_check"]["d_off"]):
        raise RuntimeError("the gain check does not reproduce the probe")
    frac = a["rows"]["lr_vis"]["frac"]
    return (f"f {100 * f:+.2f} %; fraction removed at 442/555/620/672 nm "
            + "/".join(f"{frac[k]:.2f}" for k in a["k"]))


STEPS = {"prep": step_prep, "baseline": step_baseline, "compare": step_compare,
         "budget": step_budget, "probe": step_probe, "lr_check": step_lr_check}
#: Steps each step needs. A failed comparison does not stop the budget: the
#: cycle then keeps its L1B file for a look by hand.
NEEDS = {"prep": (), "baseline": ("prep",), "compare": ("baseline",),
         "budget": ("baseline",), "probe": ("baseline",)}


def run_step(step: str, wmo: str, *cycles: str):
    """Entry of a step process; the note goes to stdout as the last line."""
    try:
        note = STEPS[step](int(wmo), *map(int, cycles))
    except Exception as e:  # pylint: disable=broad-except
        import traceback
        traceback.print_exc()
        print("NOTE " + json.dumps(f"{type(e).__name__}: {e}"[:300]), flush=True)
        sys.exit(1)
    print("NOTE " + json.dumps(note), flush=True)


# ── the driver ────────────────────────────────────────────────────────────────

class Driver:
    """Runs the steps of a set of pairs and keeps the status file."""

    def __init__(self, todo: pd.DataFrame, every: pd.DataFrame):
        self.todo, self.every = ordered(todo), every
        self.lock = threading.Lock()
        self.procs: set[subprocess.Popen] = set()
        self.stopping = False
        self.status = {}
        if STATUS.exists():
            for r in pd.read_csv(STATUS, dtype=str, keep_default_na=False).to_dict("records"):
                self.status[(int(r["wmo"]), r["cycle"], r["step"])] = r

    def done(self, wmo, cycle, step) -> bool:
        """Is this step done?"""
        return self.status.get((wmo, str(cycle), step), {}).get("status") == "done"

    def record(self, wmo, cycle, step, status, seconds, gb, note):
        """Write one line of the status file (whole file, atomically)."""
        with self.lock:
            self.status[(wmo, str(cycle), step)] = dict(zip(STATUS_COLS, (
                wmo, str(cycle), step, status, f"{seconds:.0f}", f"{gb:.2f}", note,
                f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S}")))
            tmp = STATUS.with_suffix(".tmp")
            pd.DataFrame(list(self.status.values()), columns=STATUS_COLS).to_csv(tmp, index=False)
            tmp.replace(STATUS)
            print(f"{pd.Timestamp.now():%m-%d %H:%M:%S} {wmo}/{cycle} {step}: {status} "
                  f"({seconds:.0f} s) {note}", flush=True)

    def step(self, step: str, wmo: int, *cycles: int) -> bool:
        """Run one step in its own process, unless it is done."""
        name = "-".join(map(str, cycles))
        if self.done(wmo, name, step):
            return True
        if self.stopping:
            return False
        log = LOG_DIR / f"{wmo}_{name}_{step}.log"
        t0 = time.time()
        with open(log, "w", encoding="utf-8") as fh:
            with self.lock:
                if self.stopping:
                    return False
                p = subprocess.Popen(
                    [sys.executable, "-W", "ignore", str(Path(__file__).resolve()), "step",
                     step, str(wmo), *map(str, cycles)],
                    stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                    start_new_session=True)
                self.procs.add(p)
            try:
                rc = p.wait(TIMEOUT.get(step, TIMEOUT_DEFAULT))
                note = ""
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                rc, note = p.wait(), "timed out"
            with self.lock:
                self.procs.discard(p)
        if self.stopping and rc != 0:
            return False                       # stopped by hand: not a failure
        last = [x for x in log.read_text(encoding="utf-8", errors="replace").splitlines()
                if x.startswith("NOTE ")]
        note = note or (json.loads(last[-1][5:]) if last else f"died with code {rc}, see {log.name}")
        gb = folder_gb(lr.matchup_dir(wmo, cycles[0]))
        self.record(wmo, name, step, "done" if rc == 0 else "failed", time.time() - t0, gb, note)
        return rc == 0

    def cycle_steps(self, wmo, cycle) -> list[str]:
        """The steps of a cycle; the probe only if a real pair uses it."""
        e = self.every[self.every["kind"] == "real"]
        real = ((e["wmo"] == wmo) & ((e["cycle_near"] == cycle) | (e["cycle_far"] == cycle))).any()
        return ["prep", "baseline", "compare", "budget"] + (["probe"] if real else [])

    def cycle(self, wmo: int, cycle: int):
        """Every step of one cycle whose needs are met."""
        ok = {}
        for s in self.cycle_steps(wmo, cycle):
            ok[s] = all(ok[n] for n in NEEDS[s]) and self.step(s, wmo, cycle)

    def pair(self, r, futures: dict):
        """The Lr check of a real pair, then the L1B files no longer needed."""
        cyc = [(int(r.wmo), int(c)) for c in (r.cycle_near, r.cycle_far)]
        for c in cyc:
            futures[c].result()
        if r.kind == "real" and all(self.done(*c, s) for c in cyc for s in ("budget", "probe")):
            self.step("lr_check", cyc[0][0], cyc[0][1], cyc[1][1])
        for c in cyc:
            self.delete(*c)

    def delete(self, wmo: int, cycle: int):
        """Delete the L1B file of a cycle if everything that needs it is done."""
        with self.lock:
            l1b = lr.local_files(wmo, cycle)["l1b"]
        if not l1b.exists() or not (l1b.parent / MARKER).exists():
            return
        if not all(self.done(wmo, cycle, s) for s in self.cycle_steps(wmo, cycle)):
            return
        e = self.every[(self.every["wmo"] == wmo) & (self.every["kind"] == "real")
                       & ((self.every["cycle_near"] == cycle) | (self.every["cycle_far"] == cycle))]
        if not all(self.done(wmo, f"{r.cycle_near}-{r.cycle_far}", "lr_check")
                   for r in e.itertuples()):
            return
        gb = l1b.stat().st_size / 1e9
        l1b.unlink(missing_ok=True)
        self.record(wmo, cycle, "delete", "done", 0, folder_gb(lr.matchup_dir(wmo, cycle)),
                    f"deleted {l1b.name} ({gb:.2f} GB)")

    def stop(self, *_):
        """Signal handler: end every step process and stop."""
        self.stopping = True
        for p in list(self.procs):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGTERM)

    def run(self):
        """All cycles (:data:`N_CYCLE` at once) and pairs."""
        t0 = time.time()
        for s in (signal.SIGTERM, signal.SIGINT):
            signal.signal(s, self.stop)
        cyc = cycles_of(self.todo)
        print(f"PID {os.getpid()}: {len(self.todo)} pairs, {len(cyc)} cycles", flush=True)
        with ThreadPoolExecutor(N_CYCLE) as ex, ThreadPoolExecutor(len(self.todo)) as ep:
            futures = {c: ex.submit(self.cycle, *c) for c in cyc}
            pairs = [ep.submit(self.pair, r, futures) for r in self.todo.itertuples()]
            for p in pairs:
                while not p.done():            # short waits, so that signals get through
                    time.sleep(1)
                if p.exception():
                    print(f"driver error: {p.exception()!r}", flush=True)
        print(f"{'stopped' if self.stopping else 'finished'} after "
              f"{(time.time() - t0) / 60:.1f} min", flush=True)


def drive(what: str):
    """Run the pilot or the whole list; only one driver at a time."""
    every = pd.read_csv(LIST)
    todo = every
    if what == "pilot":
        todo = pd.concat([every[every["kind"] == k].head(n) for k, n in PILOT.items()])
    for d in (LOG_DIR, LOCK_DIR):
        d.mkdir(parents=True, exist_ok=True)
    with open(LOCK_DIR / "driver.lock", "w", encoding="utf-8") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit(f"a driver is already running (PID {PID_FILE.read_text().strip()})")
        PID_FILE.write_text(str(os.getpid()))
        try:
            Driver(todo, every).run()
        finally:
            PID_FILE.unlink(missing_ok=True)
    print_status()


def print_status():
    """Summary of the list and of the status file."""
    every = pd.read_csv(LIST)
    d = Driver(every, every)
    cyc = cycles_of(every)
    pid = PID_FILE.read_text().strip() if PID_FILE.exists() else ""
    alive = bool(pid) and Path(f"/proc/{pid}").exists()
    print(f"driver: {'running, PID ' + pid if alive else 'not running'}")
    for s in ("prep", "baseline", "compare", "budget", "probe"):
        c = [x for x in cyc if s in d.cycle_steps(*x)]
        n = sum(d.done(*x, s) for x in c)
        print(f"  {s:9s} {n:3d} of {len(c)} cycles")
    real = every[every["kind"] == "real"]
    n = sum(d.done(r.wmo, f"{r.cycle_near}-{r.cycle_far}", "lr_check") for r in real.itertuples())
    print(f"  lr_check  {n:3d} of {len(real)} real pairs")
    full = sum(all(d.done(int(r.wmo), int(c), s) for c in (r.cycle_near, r.cycle_far)
                   for s in d.cycle_steps(int(r.wmo), int(c)))
               and (r.kind == "control"
                    or d.done(r.wmo, f"{r.cycle_near}-{r.cycle_far}", "lr_check"))
               for r in every.itertuples())
    print(f"pairs complete: {full} of {len(every)}")
    bad = [r for r in d.status.values() if r["status"] == "failed"]
    print(f"failed steps: {len(bad)}")
    for r in bad:
        print(f"  {r['wmo']}/{r['cycle']} {r['step']}: {r['note']}")
    left = [x for x in cyc if (lr.local_files(*x)["l1b"].parent / MARKER).exists()
            and lr.local_files(*x)["l1b"].exists()]
    print(f"L1B files held by the driver: {len(left)}; {lr.SCRUTINIZE}: "
          f"{folder_gb(lr.SCRUTINIZE):.0f} GB (limit {DISK_LIMIT_GB:.0f})")


def stop():
    """Stop a running driver; what it has done stays done."""
    if not PID_FILE.exists():
        sys.exit("no driver is running")
    pid = int(PID_FILE.read_text())
    cmd = Path(f"/proc/{pid}/cmdline")
    if not cmd.exists() or b"f_batch.py" not in cmd.read_bytes():
        sys.exit(f"PID {pid} is not a running driver")
    os.kill(pid, signal.SIGTERM)
    print(f"stopping PID {pid}")


# ── main ──────────────────────────────────────────────────────────────────────

def main(what: str = "status", *args):
    """See the usage in the module doc."""
    if what == "list":
        d = make_list()
        print(f"✓ {LIST}: {d['kind'].value_counts().to_dict()}, {len(cycles_of(d))} cycles")
    elif what in ("pilot", "run"):
        drive(what)
    elif what == "step":
        run_step(*args)
    elif what == "status":
        print_status()
    elif what == "stop":
        stop()
    else:
        raise ValueError(f"Unknown command {what!r}")


if __name__ == "__main__":
    main(*sys.argv[1:])
