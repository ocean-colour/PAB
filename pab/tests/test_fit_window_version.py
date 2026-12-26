"""The fit window and the version stamp as options of a fit.

``papers/bbp/prompts/bbp_fits_600nm.md`` (B11, B12): the "blue" fits cut the
spectrum at 600 nm and are stamped ``2.1-blue``, so that they sit beside the
2.1 release fits without being one of them. These pin

* the **defaults**: no option → ``FitConfig()`` exactly, ids ending in the
  release version, the release window;
* the **stamp**: ``FitConfig.fit_version`` reaches the ``fit_id``, the chain
  NPZ's name and ``fits.pab_version``;
* the **window**: ``--wave-max`` reaches ``prepare_spectrum`` and the
  ``fits.wave_max`` column, and is refused without ``--fit-version``;
* the **report's version logic**: a variant (``"2.1-blue"``) is never the
  default version, never a patch, and is still reported when named.
"""

from __future__ import annotations

import numpy as np
import pytest

from pab import pipeline
from pab.config import pab_version
from pab.db.store import Store
from pab.fit import FitConfig, artifacts, run
from pab.metrics import compare
from pab.tests.test_fit import _fake_result, _seed_matchup

BLUE = "2.1-blue"


def _args(*argv):
    return pipeline.build_parser().parse_args(list(argv))


# --- defaults -----------------------------------------------------------------
def test_defaults_are_the_release_configuration():
    """No option: the very same config, window and stamp as before."""
    args = _args()
    assert args.wave_max is None and args.fit_version is None
    cfg = pipeline.fit_config_from_args(args)
    assert cfg == FitConfig()
    assert cfg.fit_version is None and cfg.version == pab_version
    assert cfg.wave_max == 700.0
    # the release window given explicitly is still the release configuration
    assert pipeline.fit_config_from_args(_args("--wave-max", "700")) == FitConfig()


def test_default_fit_id_and_stamp_are_unchanged():
    with Store.open(":memory:") as store:
        matchup_id, _ = _seed_matchup(store)
        inp = run._gather_fit_input(store, matchup_id, FitConfig())
        assert inp["fit_id"] == run.make_fit_id(matchup_id, 2, 2, "ExpBPow")
        assert inp["fit_id"].endswith(f"_v{pab_version}")


# --- the version stamp --------------------------------------------------------
def test_fit_version_reaches_fit_id_chain_name_and_column(tmp_path, monkeypatch):
    monkeypatch.setattr(artifacts, "DATA_DIR", tmp_path)
    cfg = FitConfig(wave_max=600.0, fit_version=BLUE)
    assert cfg.version == BLUE
    with Store.open(":memory:") as store:
        matchup_id, _ = _seed_matchup(store)
        inp = run._gather_fit_input(store, matchup_id, cfg)
        assert inp["fit_id"] == f"{matchup_id}_2_2_ExpBPow_v{BLUE}"
        run._persist_result(store, inp, _fake_result(), cfg, None)
        row = store.query("SELECT * FROM fits")[0]
        assert row["fit_id"] == inp["fit_id"]
        assert row["pab_version"] == BLUE
        assert row["wave_max"] == 600.0 and row["wave_min"] == 400.0
        # the chain NPZ carries the stamp in its name
        assert row["chains_path"].endswith(f"_v{BLUE}.npz")
        assert (tmp_path / artifacts.CHAINS_SUBDIR / f"{inp['fit_id']}.npz").is_file()


def test_a_variant_fit_does_not_collide_with_the_release_fit(tmp_path, monkeypatch):
    """Both fits of one pixel live side by side; neither is skipped as done."""
    monkeypatch.setattr(artifacts, "DATA_DIR", tmp_path)
    with Store.open(":memory:") as store:
        matchup_id, _ = _seed_matchup(store)
        for cfg in (FitConfig(), FitConfig(wave_max=600.0, fit_version=BLUE)):
            inp = run._gather_fit_input(store, matchup_id, cfg)
            run._persist_result(store, inp, _fake_result(), cfg, None)
        rows = store.query("SELECT pab_version, wave_max FROM fits ORDER BY fit_id")
        assert [(r["pab_version"], r["wave_max"]) for r in rows] == [
            (pab_version, 700.0), (BLUE, 600.0)
        ]


@pytest.mark.parametrize("bad", ["", "a b", "a/b", "../x", "-lead", 2.2])
def test_fit_version_label_is_validated(bad):
    """The label ends up in a file name: no separators, no whitespace."""
    with pytest.raises(ValueError, match="fit_version"):
        FitConfig(fit_version=bad)


# --- the window ---------------------------------------------------------------
def test_wave_max_cuts_the_spectrum():
    wave = np.array([400.0, 500.0, 588.0, 613.0, 699.0])
    rrs = np.full(5, 1e-3)
    w, _, _ = run.prepare_spectrum(wave, rrs, None, config=FitConfig())
    assert w.tolist() == wave.tolist()
    w, _, _ = run.prepare_spectrum(
        wave, rrs, None, config=FitConfig(wave_max=600.0, fit_version=BLUE)
    )
    assert w.tolist() == [400.0, 500.0, 588.0]


def test_cli_options_build_the_blue_config():
    cfg = pipeline.fit_config_from_args(
        _args("--wave-max", "600", "--fit-version", BLUE)
    )
    assert cfg.wave_max == 600.0 and cfg.version == BLUE
    # nothing else moved
    assert cfg == FitConfig(wave_max=600.0, fit_version=BLUE)
    # a stamp alone is allowed (a check run over the release window)
    cfg = pipeline.fit_config_from_args(_args("--fit-version", "2.1-check"))
    assert cfg.wave_max == 700.0 and cfg.version == "2.1-check"


def test_cli_refuses_another_window_without_a_stamp(capsys):
    """A 600 nm fit must never be stamped as a release fit."""
    with pytest.raises(ValueError, match="--fit-version"):
        pipeline.fit_config_from_args(_args("--wave-max", "600"))
    with pytest.raises(SystemExit):
        pipeline.main(["--dry-run", "--wave-max", "600"])
    assert "--fit-version" in capsys.readouterr().err
    with pytest.raises(ValueError, match="wave_min"):
        pipeline.fit_config_from_args(
            _args("--wave-max", "300", "--fit-version", BLUE)
        )
    with pytest.raises(ValueError, match="fit_version"):
        pipeline.fit_config_from_args(_args("--fit-version", "a/b"))


def test_cli_fit_stage_passes_the_config_to_build_fits(tmp_path, monkeypatch):
    """End to end through ``main``: the options reach ``build_fits``."""
    seen = {}

    def fake_build_fits(store, **kw):
        seen.update(kw)
        return {"written": [], "skipped": [], "failed": []}

    monkeypatch.setattr(run, "build_fits", fake_build_fits)
    rc = pipeline.main(
        ["--db", str(tmp_path / "pab.db"), "--stage", "fit", "--matchup", "m1",
         "--wave-max", "600", "--fit-version", BLUE]
    )
    assert rc == 0
    assert seen["config"].wave_max == 600.0 and seen["config"].version == BLUE
    seen.clear()
    rc = pipeline.main(
        ["--db", str(tmp_path / "pab.db"), "--stage", "fit", "--matchup", "m1"]
    )
    assert rc == 0 and seen["config"] == FitConfig()


# --- the report's version logic ----------------------------------------------
def _seed_versions(store, versions):
    matchup_id, pixel_id = _seed_matchup(store)
    for k, ver in enumerate(versions):
        fit_id = f"{matchup_id}_2_2_ExpBPow_v{ver}"
        store.upsert(
            "fits",
            {
                "fit_id": fit_id, "matchup_id": matchup_id, "pixel_id": pixel_id,
                "algorithm": "BING", "model_pair": "ExpBPow", "chisq": 0.5,
                "success": 1, "pab_version": ver,
            },
        )
        store.upsert(
            "fit_results",
            {"fit_id": fit_id, "quantity": "BING_ExpBPow_bbp700",
             "value": 1e-3 * (k + 1)},
        )
    return matchup_id


def test_a_variant_is_neither_a_release_nor_a_patch():
    assert compare.is_variant_version(BLUE)
    assert not compare.is_variant_version("2.1")
    assert not compare.is_variant_version("2.0.1")
    assert not compare.is_patch_version(BLUE)
    assert not compare.is_patch_version("2.0.1-test")
    assert compare.is_patch_version("2.0.1")  # unchanged
    assert compare.base_version(BLUE) == BLUE  # not "2.1"
    assert compare.base_version("2.0.1") == "2.0"  # unchanged
    # the sort key never raises on the mixed label
    assert sorted(["2.1", BLUE, "2.0.1", "2.0"], key=compare._version_key) == [
        "2.0", "2.0.1", "2.1", BLUE
    ]


def test_defaults_skip_a_variant_in_a_store_that_holds_a_release():
    """The blue store is a copy of the v2 database plus the 2.1-blue fits."""
    with Store.open(":memory:") as store:
        _seed_versions(store, ["2.0", "2.0.1", "2.1", BLUE])
        assert compare.newest_bing_version(store) == "2.1"
        assert compare.version_family(store) == ("2.1", [])
        assert compare.resolve_versions(store) == ["2.1"]
        # the 2.0 family keeps its patch, and never picks up the variant
        assert compare.version_family(store, "2.0.1") == ("2.0", ["2.0.1"])
        # default gatherer: one row, the release fit
        df = compare.gather_matchups(store)
        assert len(df) == 1 and df["pab_version"].iloc[0] == "2.1"
        assert set(compare.fit_version_counts(store)) == {"2.1"}


def test_a_variant_is_reported_when_named():
    with Store.open(":memory:") as store:
        _seed_versions(store, ["2.1", BLUE])
        assert compare.version_family(store, BLUE) == (BLUE, [])
        assert compare.resolve_versions(store, BLUE) == [BLUE]
        df = compare.gather_matchups(store, pab_version=BLUE)
        assert len(df) == 1 and df["pab_version"].iloc[0] == BLUE
        assert df["bbp_bing"].iloc[0] == pytest.approx(2e-3)


def test_a_store_of_variants_only_still_has_a_default():
    with Store.open(":memory:") as store:
        _seed_versions(store, [BLUE])
        assert compare.newest_bing_version(store) == BLUE
        assert compare.version_family(store) == (BLUE, [])
