"""Checkpoint a DB-local fit run to the PVC: chain files first, then the database.

Used by ``nautilus/blue_fit_run.sh`` (papers/bbp/prompts/bbp_fits_600nm.md, Blue
fits prompt 4). One checkpoint, under an exclusive lock:

1. snapshot the local database (``sqlite3`` backup, local disk to local disk);
2. copy to ``<out>/fit_chains/`` the chain file of every ``--version`` fit **in
   the snapshot** that is not there yet;
3. copy the snapshot to ``<out>/pab.db`` (temporary name, then a rename).

It does nothing when no fit was added since the last checkpoint of this pod.

In that order every fit in ``<out>/pab.db`` has its chain file in
``<out>/fit_chains/``, so a resume, which skips the fits of the database, loses
nothing. A file appears under its final name only when it is complete.

The lock is what the slice of prompt 3 lacked: a checkpoint still running when
the next one started wrote the same temporary file, and the job hung. A second
checkpoint now waits for the first.

Usage:
    python blue_checkpoint.py --db /scratch/pab.db --chains /scratch/blue/fit_chains \
        --out /data/blue_fits --version 2.1-blue
"""

from __future__ import annotations

import argparse
import fcntl
import os
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

#: Copies in flight at once; CephFS is slow per file, not per byte.
N_THREADS = 8


def fit_ids(db: Path, version: str) -> list[str]:
    """The ``fit_id`` of every BING fit of ``version`` in ``db`` (read-only)."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return [r[0] for r in con.execute(
            "SELECT fit_id FROM fits WHERE algorithm = 'BING' AND pab_version = ? "
            "ORDER BY fit_id", (version,))]
    finally:
        con.close()


def snapshot(db: Path, snap: Path) -> None:
    """A consistent copy of the live database ``db``."""
    snap.unlink(missing_ok=True)
    src, dst = sqlite3.connect(db), sqlite3.connect(snap)
    try:
        src.backup(dst)
        dst.execute("PRAGMA journal_mode = DELETE")   # the live one is in WAL mode
    finally:
        dst.close()
        src.close()


def copy_atomic(src: Path, dst: Path) -> int:
    """Copy ``src`` to ``dst`` through a temporary name; return the bytes."""
    tmp = dst.with_name(dst.name + ".tmp")
    with open(src, "rb") as fi, open(tmp, "wb") as fo:
        while block := fi.read(1 << 22):
            fo.write(block)
        fo.flush()
        os.fsync(fo.fileno())
    size = src.stat().st_size
    if tmp.stat().st_size != size:
        raise OSError(f"short copy of {src}")
    os.replace(tmp, dst)
    return size


def checkpoint(db: Path, chains: Path, out: Path, version: str) -> str:
    """Make one checkpoint (see the module docstring); return a log line."""
    with open(db.with_name("checkpoint.lock"), "w") as lock:
        t0 = time.monotonic()
        fcntl.flock(lock, fcntl.LOCK_EX)
        t1 = time.monotonic()
        snap = db.with_name(db.name + ".snap")
        snapshot(db, snap)
        ids = fit_ids(snap, version)
        # what the last checkpoint of this pod held (local file; the database on
        # the PVC is never opened with SQLite)
        done = db.with_name("checkpoint.done")
        if (out / "pab.db").exists() and done.exists() and done.read_text().split() == ids:
            return f"checkpoint: {len(ids)} fits; nothing new"
        out_chains = out / "fit_chains"
        out_chains.mkdir(parents=True, exist_ok=True)
        there = set(os.listdir(out_chains))
        new = [f"{i}.npz" for i in ids if f"{i}.npz" not in there]
        with ThreadPoolExecutor(N_THREADS) as ex:   # raises if any copy fails
            size = sum(ex.map(lambda n: copy_atomic(chains / n, out_chains / n), new))
        t2 = time.monotonic()
        size_db = copy_atomic(snap, out / "pab.db")
        t3 = time.monotonic()
        done.write_text("\n".join(ids))
    return (f"checkpoint: {len(ids)} fits; {len(new)} new chain files "
            f"({size / 1e6:.1f} MB in {t2 - t1:.1f} s); database "
            f"{size_db / 1e6:.0f} MB in {t3 - t2:.1f} s; waited {t1 - t0:.1f} s for the lock")


def main() -> None:
    """Command line."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("--db", "--chains", "--out"):
        ap.add_argument(name, required=True, type=Path)
    ap.add_argument("--version", required=True)
    a = ap.parse_args()
    line = checkpoint(a.db, a.chains, a.out, a.version)
    print(time.strftime("[%Y-%m-%dT%H:%M:%SZ]", time.gmtime()), line, flush=True)


if __name__ == "__main__":
    main()
