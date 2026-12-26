"""The time of a fit is measured in the worker, not from the time of its write.

``fits.created`` is stamped when the parent writes the fit. In the blue-fit
slice of 2026-12-25 the writes went to a slow disk one after the other, and the
stamps said nothing about the fits (``papers/bbp/prompts/bbp_fits_600nm.md``,
Q&A/Blue fits entries 3 and 4).
"""

from __future__ import annotations

import inspect
import logging
import math
import time

import pytest

from pab.db.store import Store
from pab.fit import artifacts, run
from pab.fit.models import FitConfig
from pab.tests.test_fit import _fake_result, _seed_matchup


def test_fit_only_measures_the_fit_and_counts(monkeypatch):
    """The stamp covers the fit, and the count marks the first (compiling) one."""
    def slow_fit(*args, **kw):
        time.sleep(0.05)
        return _fake_result()

    monkeypatch.setattr(run, "fit_spectrum", slow_fit)
    monkeypatch.setattr(run, "_N_FITS_HERE", 0)
    a = run._fit_only(None, None, None, None, FitConfig())
    b = run._fit_only(None, None, None, None, FitConfig())
    assert (a.worker_fit_no, b.worker_fit_no) == (1, 2)
    assert 0.05 <= a.fit_seconds < 5


def test_a_result_built_elsewhere_has_no_time():
    r = _fake_result()
    assert math.isnan(r.fit_seconds) and r.worker_fit_no == 0


def _timed_stub(wave, Rrs, Rrs_unc, chl, config, geom=None):
    """Picklable stand-in for the worker's fit, with a time."""
    r = _fake_result()
    r.fit_seconds, r.worker_fit_no = 12.3, 2
    return r


def test_the_parallel_run_logs_the_worker_time(caplog, tmp_path, monkeypatch):
    """One line per fit, in the form ``nautilus/blue_fit_run.sh`` reads."""
    from pab.tests.test_pace import make_granule

    monkeypatch.setattr(artifacts, "DATA_DIR", tmp_path)
    monkeypatch.setattr(run, "_fit_only", _timed_stub)
    with Store.open(":memory:") as store, caplog.at_level(logging.INFO, logger="pab.fit"):
        _seed_matchup(store)
        out = run.build_fits(store, opener=lambda _s: make_granule(), jobs=2)
    assert len(out["written"]) == 1
    assert any(m.startswith("fit time: 12.3 s in the worker (its fit no. 2)")
               for m in caplog.messages), caplog.messages


def test_finished_fits_are_not_held_back_by_an_unfinished_one():
    """The last fits are written as they finish, not in the order of a set."""
    src = inspect.getsource(run._build_fits_parallel)
    assert "for f in as_completed(list(pending)):" in src


if __name__ == "__main__":
    pytest.main([__file__])
