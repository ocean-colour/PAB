"""``bbp700``/``anw700`` mean 700 nm whatever window was fitted.

Before 2026-12-26 they were read at the nearest *fitted* band, so a fit cut at
600 nm stored bbp(588) as ``bbp700``.
"""

import numpy as np
import pytest

pytest.importorskip("bing")

from pab.fit import FitConfig, run  # noqa: E402
from pab.fit.models import build_models  # noqa: E402

# Adg, Sdg, Aph, Bnw, beta, Bp
PARAMS = np.array([-2.0, 0.015, -2.2, -3.0, 1.3, 0.015])


def _quantities(wave):
    """Quantities of a constant chain fitted on ``wave``."""
    from bing.models import utils as model_utils

    config = FitConfig()
    geom = run.fit_geometry(config, None, None, None)
    _, rt_dict, models = build_models(config, wave, geom=geom)
    model_utils.init_other_bits(models, Chl=np.array([0.1]), Y=None, Rrs=None)
    chain = np.tile(PARAMS, (2, 1, 1))
    q = run.extract_quantities(models, chain, rt_dict, config=config)
    return {d["quantity"]: d["value"] for d in q}


def test_cut_window_reports_700_not_the_last_band():
    full = _quantities(np.arange(400.0, 701.0, 5.0))    # has a band at 700
    cut = _quantities(np.arange(400.0, 590.0, 5.0))
    assert cut.keys() == full.keys()
    assert cut["bbp700"] == pytest.approx(1e-3 * (600 / 700) ** 1.3, rel=1e-9)
    for name in full:
        assert cut[name] == pytest.approx(full[name], rel=1e-9), name


def test_standard_window_still_uses_its_nearest_band():
    q = _quantities(np.arange(399.0, 700.0, 4.0))       # ends at 699
    assert q["bbp700"] == pytest.approx(1e-3 * (600 / 699) ** 1.3, rel=1e-9)
