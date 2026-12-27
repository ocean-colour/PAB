"""``nautilus/blue_checkpoint.py``: the lock and the order of the copies, with a
slow copy standing in for a slow CephFS."""

from __future__ import annotations

import importlib.util
import sqlite3
import threading
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "nautilus" / "blue_checkpoint.py"
pytestmark = pytest.mark.skipif(not SCRIPT.is_file(), reason="needs the source tree")
V = "2.1-blue"


@pytest.fixture
def ck():
    spec = importlib.util.spec_from_file_location("blue_checkpoint", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def run_dir(tmp_path):
    """A local store with three blue fits and a 2.1 fit, and an empty output."""
    (tmp_path / "chains").mkdir()
    (tmp_path / "out").mkdir()
    con = sqlite3.connect(tmp_path / "pab.db")
    con.execute("CREATE TABLE fits (fit_id TEXT, algorithm TEXT, pab_version TEXT)")
    con.execute("INSERT INTO fits VALUES ('old', 'BING', '2.1')")
    con.commit()
    con.close()
    for k in range(3):
        add_fit(tmp_path, f"f{k}")
    return tmp_path


def add_fit(d, fid):
    (d / "chains" / f"{fid}.npz").write_bytes(fid.encode() * 1000)
    con = sqlite3.connect(d / "pab.db")
    con.execute("INSERT INTO fits VALUES (?, 'BING', ?)", (fid, V))
    con.commit()
    con.close()


def go(ck, d):
    return ck.checkpoint(d / "pab.db", d / "chains", d / "out", V)


def test_copies_the_new_chains_and_the_database(ck, run_dir):
    assert "3 fits; 3 new chain files" in go(ck, run_dir)
    add_fit(run_dir, "f3")
    assert "4 fits; 1 new chain files" in go(ck, run_dir)
    out = run_dir / "out"
    assert ck.fit_ids(out / "pab.db", V) == ["f0", "f1", "f2", "f3"]
    assert (out / "fit_chains" / "f3.npz").read_bytes() == b"f3" * 1000
    assert not list(out.rglob("*.tmp"))
    assert "nothing new" in go(ck, run_dir)


def test_the_database_is_not_replaced_when_a_chain_copy_fails(ck, run_dir):
    go(ck, run_dir)
    add_fit(run_dir, "f3")
    (run_dir / "chains" / "f3.npz").unlink()
    with pytest.raises(FileNotFoundError):
        go(ck, run_dir)
    assert ck.fit_ids(run_dir / "out" / "pab.db", V) == ["f0", "f1", "f2"]


def test_a_snapshot_does_not_lock_out_the_writer(ck, run_dir):
    """The job puts the live database in WAL mode: a commit during an open read
    (a snapshot in progress) succeeds, and the copy is a plain database."""
    con = sqlite3.connect(run_dir / "pab.db")
    con.execute("PRAGMA journal_mode = WAL")
    con.close()
    reader = sqlite3.connect(run_dir / "pab.db", isolation_level=None)
    reader.execute("BEGIN")
    reader.execute("SELECT COUNT(*) FROM fits").fetchone()
    add_fit(run_dir, "f3")
    reader.close()
    assert "4 fits" in go(ck, run_dir)
    out = sqlite3.connect(run_dir / "out" / "pab.db")
    assert out.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    out.close()


def test_a_second_checkpoint_waits_for_a_slow_one(ck, run_dir, monkeypatch):
    """The failure of the slice: two checkpoints on a slow disk at once."""
    real, active, most, order = ck.copy_atomic, [0], [0], []
    guard = threading.Lock()

    def slow(src, dst):
        if dst.name == "pab.db":
            with guard:
                active[0] += 1
                most[0] = max(most[0], active[0])
            time.sleep(0.4)
            with guard:
                active[0] -= 1
        order.append(dst.name)
        return real(src, dst)

    monkeypatch.setattr(ck, "copy_atomic", slow)
    lines = []
    first = threading.Thread(target=lambda: lines.append(go(ck, run_dir)))
    first.start()
    time.sleep(0.15)
    add_fit(run_dir, "f3")                      # finished during the first one
    lines.append(go(ck, run_dir))
    first.join()
    assert most[0] == 1                         # never two at once
    assert order.index("f3.npz") > order.index("pab.db")
    assert order[-1] == "pab.db"                # chain files first, then the database
    assert ck.fit_ids(run_dir / "out" / "pab.db", V) == ["f0", "f1", "f2", "f3"]
