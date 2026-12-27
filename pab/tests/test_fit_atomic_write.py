"""A fit is written whole or not at all.

On 2026-12-26 a checkpoint held a lock on the database of the blue-fit check.
The commit of a ``fits`` row failed, the row stayed pending, and the next fit's
commit wrote it without its results. 12 of 50 fits were left like that, and a
resume skips every fit with a ``fits`` row (``papers/bbp/prompts/
bbp_fits_600nm.md``, Q&A/Blue fits entry 4).
"""

from __future__ import annotations

import sqlite3

import pytest

from pab.db.store import Store
from pab.fit import artifacts
from pab.fit.models import FitConfig
from pab.tests.test_fit import _fake_result, _seed_matchup


def _persist(store, fit_id):
    mid, pid = store.query("SELECT matchup_id, pixel_id FROM matchup_pixels")[0].values()
    artifacts.persist_fit(store, fit_id=fit_id, matchup_id=mid, pixel_id=pid,
                          result=_fake_result(), config=FitConfig())


def _count(store, table, fit_id):
    return store.query(f"SELECT COUNT(*) AS n FROM {table} WHERE fit_id = ?", (fit_id,))[0]["n"]


@pytest.fixture
def locked(tmp_path):
    """A store on disk, and a reader whose open read blocks its commits."""
    with Store.open(tmp_path / "pab.db") as store:
        _seed_matchup(store)
        store.conn.execute("PRAGMA busy_timeout = 50")
        reader = sqlite3.connect(tmp_path / "pab.db", isolation_level=None)
        reader.execute("BEGIN")
        reader.execute("SELECT COUNT(*) FROM matchups").fetchone()
        yield store, reader
        reader.close()


def test_a_locked_database_leaves_no_half_written_fit(locked):
    store, reader = locked
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        _persist(store, "a")
    reader.execute("COMMIT")
    _persist(store, "b")                        # used to commit the row of "a" too
    assert _count(store, "fits", "a") == 0
    assert _count(store, "fits", "b") == 1 and _count(store, "fit_results", "b") > 0
    _persist(store, "a")                        # and a retry writes it whole
    assert _count(store, "fit_results", "a") == _count(store, "fit_results", "b")


def test_a_failed_single_write_is_not_committed_later(locked):
    store, reader = locked
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        store.upsert("granules", {"granule_id": "X", "data_url": "x"})
    reader.execute("COMMIT")
    store.upsert("granules", {"granule_id": "Y", "data_url": "y"})
    got = {r["granule_id"] for r in store.query("SELECT granule_id FROM granules")}
    assert "Y" in got and "X" not in got


def test_an_error_inside_a_transaction_undoes_all_of_it(locked):
    store, reader = locked
    reader.execute("COMMIT")
    with pytest.raises(ZeroDivisionError), store.transaction():
        store.upsert("granules", {"granule_id": "X", "data_url": "x"})
        1 / 0
    assert not store.query("SELECT 1 FROM granules WHERE granule_id = 'X'")
