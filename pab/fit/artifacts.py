"""Fit artifacts & persistence (Stage 5).

Writes the bulky MCMC chains to an NPZ on disk (keyed by ``fit_id``, under
``PAB_DATA_DIR``) and the scalar fit + namespaced IOP quantities to the DB
(``fits`` + ``fit_results``), stamped with provenance. Chains stay out of the
database — ``fits.chains_path`` records where they live.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from pab.config import DATA_DIR, pab_version, package_versions
from pab.fit.models import prior_set_label

if TYPE_CHECKING:
    from pab.fit.run import FitSpectrumResult

#: Subdirectory of ``PAB_DATA_DIR`` holding the per-fit chain NPZ files.
CHAINS_SUBDIR = "fit_chains"


def chains_path(fit_id: str) -> Path:
    """Path to the NPZ chain file for ``fit_id`` (not created)."""
    return Path(DATA_DIR) / CHAINS_SUBDIR / f"{fit_id}.npz"


def save_chains(fit_id: str, result: FitSpectrumResult) -> Path:
    """Write the MCMC chains + inputs to ``chains_path(fit_id)``; return it.

    Stores ``chains`` (nsteps, nwalkers, nparam), the windowed ``wave``/``Rrs``/
    ``varRrs``, the parameter names, and ``Chl``.
    """
    path = chains_path(fit_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        chains=result.chains.astype(np.float32),
        wave=result.wave,
        Rrs=result.Rrs,
        varRrs=result.varRrs,
        param_names=np.array(result.param_names),
        Chl=result.Chl,
    )
    return path


def load_chains(fit_id: str) -> dict[str, Any]:
    """Load a fit's NPZ chain file into a dict."""
    with np.load(chains_path(fit_id), allow_pickle=False) as npz:
        return {k: npz[k] for k in npz.files}


def persist_fit(
    store,
    *,
    fit_id: str,
    matchup_id: str,
    pixel_id: int | None,
    result: FitSpectrumResult,
    config,
    rrs_source: str = "L2_AOP",
    chains_path: str | None = None,
    figure_path: str | None = None,
    created: str | None = None,
) -> str:
    """Upsert the ``fits`` row and its namespaced ``fit_results`` (idempotent).

    Both go in **one transaction**. A resume skips every fit that has a ``fits``
    row, so a ``fits`` row without its results would never be repaired.

    Quantities are namespaced ``BING_<model_pair>_<quantity>``. Provenance
    (``pab_version``, ``created``, ``pkg_versions`` — which carries the git SHA
    of every source repo) is stamped on the ``fits`` row, along with the
    **schema-v5 radiative-transfer configuration** (``rt_backend``,
    ``include_raman``, ``include_chl_fl``, ``include_cdom_fl``, ``phi_c``,
    ``fit_bp``). Those six are what distinguish a 2.0 fit from a 1.0 one: the
    ``model_pair`` is identical between them, so without them the two
    generations are indistinguishable in the store. Schema v6 adds
    ``geom_mode`` (``FitConfig.geometry_mode``), which is what distinguishes a
    2.1 fit — evaluated at (0, 0, 0) — from a 2.0 / 2.0.1 one.

    Returns:
        The ``fit_id``.
    """
    created = created or datetime.now(UTC).isoformat()
    with store.transaction():
        store.upsert(
            "fits",
            {
                "fit_id": fit_id,
                "matchup_id": matchup_id,
                "pixel_id": pixel_id,
                "algorithm": "BING",
                "model_pair": config.model_pair,
                "anw_model": result.anw_model,
                "bbnw_model": result.bbnw_model,
                "rrs_source": rrs_source,
                # "bing_standard" for BING's own priors (1.0, 2.0); the ceiling
                # string for 2.0.1 -- one helper builds it from the same ceilings
                # build_models applied, so text and bounds cannot drift.
                "prior_set": prior_set_label(config),
                "nsteps": config.nsteps,
                "nburn": config.nburn,
                "nwalkers": result.nwalkers,
                "wave_min": config.wave_min,
                "wave_max": config.wave_max,
                "chisq": result.chisq,
                "aic": result.aic,
                "bic": result.bic,
                "accept_frac": result.accept_frac,
                "success": int(result.success),
                "chains_path": chains_path,
                "figure_path": figure_path,
                "pkg_versions": json.dumps(package_versions()),
                # the config's own stamp when it has one (FitConfig.fit_version),
                # so the column always agrees with the end of the fit_id
                "pab_version": getattr(config, "fit_version", None) or pab_version,
                "created": created,
                # --- schema v5: the RT configuration this fit actually ran ---
                "rt_backend": config.rt_backend,
                "include_raman": int(bool(config.include_Raman)),
                "include_chl_fl": int(bool(config.include_Chl_fl)),
                "include_cdom_fl": int(bool(config.include_CDOM_fl)),
                "phi_c": float(config.phi_C),
                "fit_bp": int(bool(config.fit_Bp)),
                # --- schema v6: where the forward model was evaluated (2.1) ---
                "geom_mode": getattr(config, "geometry_mode", None),
            },
        )
        prefix = f"BING_{config.model_pair}_"
        rows = [
            {
                "fit_id": fit_id,
                "quantity": f"{prefix}{q['quantity']}",
                "value": q["value"],
                "value_lo": q["value_lo"],
                "value_hi": q["value_hi"],
                "unit": q["unit"],
            }
            for q in result.quantities
        ]
        # replace prior rows for this fit so a re-run leaves no stale quantities
        store.execute("DELETE FROM fit_results WHERE fit_id = ?", (fit_id,))
        store.upsert_many("fit_results", rows)
    return fit_id
