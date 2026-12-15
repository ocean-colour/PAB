# An additive, geometry-dependent offset in PACE Rrs

## Goals

This prompt doc will be used to measure an additive offset in the PACE L2
Rrs that depends on the sun–view geometry, and to find its origin.

The offset is largest when the sensor views near the backscatter direction.
It does not scale with the particle load of the water. It is what makes the
PACE/Argo bbp(700) ratio rise to about 2 mid-swath in clear water.

The working hypothesis is that it comes from a geometry-dependent step of
the atmospheric correction, with the aerosol step as the first suspect.

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in
retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Here is a tutorial for processing PACE L1B to L2 data with `l2gen`:
`https://nasa.github.io/oceandata-notebooks/notebooks/oci/oci_ocssw_l2gen.html`

The folder `$OS_COLOR/ocssw` contains the OCSSW code. `papers/bbp/ocssw_env.sh`
sets its environment. The `Atmospheric Corrections` sections of
`scrutinize.md` hold the install notes and the earlier `l2gen` plan.

Earlier work, to read before starting:

- `papers/bbp/Analysis/red_scan_report.md`: the report on the scan
  dependence, with all figures and equations.
- `papers/bbp/prompts/scan_angle.md`: the prompt doc that produced it.
  `Q&A/Next steps` entries 1–3 hold the discussion that led to this doc.

### Definitions

These follow `fig_red_scan.py` and `py/fig_viewing_geometry.py`.

- `iy`: cross-track pixel, 0–1271.
- θ_s, θ_v: solar and sensor zenith angles at the pixel.
- `dphi`: sensor azimuth minus solar azimuth. Its sign flips between
  hemispheres; use |`dphi`| or mirror the south.
- `back`: angle between the pixel-to-sensor and pixel-to-sun directions,
  cos(back) = cosθs cosθv + sinθs sinθv cos(dphi). It is 180° minus the
  scattering angle in air; `back` = 0 is exact backscatter.
- `glint`: the same with −cos(dphi).
- M = 1/cosθs + 1/cosθv: the air-mass factor.
- Zones: low edge `iy` < 300, mid-swath 500–1000, high edge ≥ 1000.
- R: PACE bbp(700) / Argo bbp(700).
- **Near** and **far**: `back` < 20° and `back` > 40°.
- **Red continuum**: the mean Rrs over the 12 gas-free bands at 618, 620,
  623, 640, 663, 665, 666, 667, 668, 670, 671 and 672 nm.

### What we know so far

From `scan_angle.md`. Items marked *preliminary* come from scratch
calculations and are to be redone as figures here.

- **The excess is an additive offset in Rrs** *(preliminary)*. Near minus
  far, the red-continuum excess stays at 4–6 × 10⁻⁵ sr⁻¹ while Argo bbp(700)
  rises four-fold. Per float (34 floats) it does not correlate with bbp.
- **R follows 1 + Δbb/bbp** *(preliminary)*, with Δbb ≈ 4 × 10⁻⁴ m⁻¹ near
  backscatter: R is 2.25 at bbp = 4 × 10⁻⁴ m⁻¹ and 1.11 at 2.3 × 10⁻³. Where
  particles are abundant, PACE and Argo agree.
- **The offset follows geometry, not `iy`** *(preliminary)*. At a fixed
  scan zone, mid-swath minus low-edge Rrs(555) is 24–27 × 10⁻⁵ sr⁻¹ at
  `back` 13–17° and 12 × 10⁻⁵ at 36°.
- **Its spectrum** (24 floats, mid-swath minus low edge): 56, 26, 10 and
  5 × 10⁻⁵ sr⁻¹ at 442, 555, 620 and 672 nm. The power-law index is −4.0
  over 413–586 nm, and it falls faster in the red.
- **Its size** is roughly 1–2 % of the Rayleigh path reflectance. This is a
  rough estimate, not a calculation.
- **Narrow gas-band residuals** (O₂-γ, H₂O, O₂-B) sit on top of the smooth
  offset. Both O₂ residuals change sign with air mass. They are set aside
  here (see Deferred).
- **NASA's V3.1 release notes** say a change to the humidity used for
  aerosol-model selection was made "to reduce special artifacts in the Rrs
  retrievals near the backscattering direction (170-180deg scattering
  angle)". Our data are V3.2.
- **Polarization looks too small**: the prelaunch OCI sensitivity is
  usually 0.1–0.2 % (McIntire et al. 2024, from the literature search).
- **A fixed instrument response across the scan is disfavoured**, and so is
  a particulate backscatter peak wider than a few degrees.

### Data already on disk

- `$PAB_DATA_DIR/v2/pab.db` (read-only) and the chains in `v2/fit_chains`.
- The per-matchup table and observed spectra of `fig_red_scan.py`:
  `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and
  `red_scan_v2.1_620-680_spectra.npz`. Load them with
  `fig_red_scan.build_table()`: 2,730 matchups, 577 floats, 136 bands.
- The gas table `$OS_COLOR/ocssw/share/oci/oci_gas_transmittance_v4.3.nc`
  and the OCI defaults `$OS_COLOR/ocssw/share/oci/msl12_defaults.par`.

## Code

- Use Python
- Use matplotlib and/or seaborn
- Have a main() function in the script that calls the other functions.
- Put imports at the top of the script.
- Document the code using docstrings and inline comments.
- Reuse existing code where possible. In particular reuse
  `papers/bbp/Analysis/py/fig_red_scan.py` (`build_table`, `zone_of`,
  `view_angles`, `air_mass`, `binned_boot`, `_gapped`).
- Follow the approach in `talks/AWOC2026/fig_argo.py` for how to call the function from main.
- Have any figures generated be placed in the `figs/` folder.
- Put new analysis modules in `papers/bbp/Analysis/py/`.
- Cache anything slow to build under `$PAB_DATA_DIR/scrutinize/`. Do not
  write to `pab.db`.

If you need to run python, use the `ocean14` conda environment.

## Matchup Sample

We are going to restrict the sample of matchups to those with dt <= 3hr
and dx < 3km.  We will also drop any flagged pixels.
We will also ignore float `wmo = 5907147`.

Unlike the Scan figures work, use **all Argo bbp(700) values** unless a
prompt says otherwise. The spread in bbp is what separates an additive
offset from a multiplicative one.

## Prompts

### Offset figures

All four prompts use only the cached table and spectra. No downloads, no
new fits, no `l2gen`.

1. Create `Analysis/py/fig_offset.py`, figure 1, `figs/fig_offset_bbp.png`:
does the Rrs excess near backscatter scale with the particle load?

   - **Sample:** `fig_red_scan.build_table()`, all 2,730 matchups. Add the
     red-continuum mean (the 12 bands of Definitions) as a column, and the
     near/far label.
   - **Left panels:** near minus far, for Rrs(555) (top) and the red
     continuum (bottom), in sr⁻¹, against Argo bbp(700) on a log axis. Use
     bins with edges at 3.0, 4.5, 6.5, 10, 16 and 50 × 10⁻⁴ m⁻¹, medians
     with bootstrap 16–84 % ranges, and skip a bin unless both groups hold
     at least 20 matchups. Overplot the per-float values for floats with at
     least 3 matchups near and 3 far.
   - **On each left panel** draw the two predictions through the bin nearest
     the median bbp: a flat line (additive) and a line proportional to bbp
     (multiplicative in the particles).
   - **Right panel:** R against Argo bbp(700), near and far separately,
     with the curve R = 1 + Δbb/bbp. Fit Δbb for the near group and for the
     far group and report both with uncertainties.
   - **Check against my scratch numbers.** Near/far counts 590/1,028.
     Rrs(555) excess of 11, 22, 22, 25 and 32 × 10⁻⁵ sr⁻¹ in the five bins;
     red continuum 1.6, 4.5, 5.8, 4.3 and 3.9 × 10⁻⁵; R near of 2.25, 2.12,
     1.71, 1.34 and 1.11; 34 floats, with Spearman ρ of the per-float
     excess against bbp of 0.07 (red) and 0.27 (555 nm). Report your values
     in Q&A/Offset figures. If they differ by more than a few percent, say
     so and stop.
   - **Then test the result:** absorption co-varies with bbp, which could
     hide a proportional signal at 555 nm. Report whether the conclusion
     holds in the red continuum alone, and whether it holds when the far
     group is `back` > 50° and the near group `back` < 15°.

   Use Opus 5.5. Log your work

2. Add figure 2 to `fig_offset.py`, `figs/fig_offset_geom.png`: does the
offset follow the scan position or the sun–view geometry?

   - **Sample:** Argo bbp(700) of 4–12 × 10⁻⁴ m⁻¹, the zones of Definitions.
   - **Left panels:** for θ_s bins of 0–20, 20–30, 30–40, 40–50 and ≥ 50°,
     the mid-swath median minus the low-edge median in the same θ_s bin,
     and the same for the high edge, for Rrs(555) and the red continuum.
     Plot against the median `back` of the zone in that bin. Bootstrap
     16–84 % ranges; skip cells with fewer than 15 matchups in either zone.
   - **Right panels:** the same offsets against the median `iy` of the
     zone in that bin, so the two organizing variables can be compared
     side by side.
   - **Check:** I found mid − low of 24, 24, 27, 17 and 12 × 10⁻⁵ sr⁻¹ at
     555 nm and 8.5, 7.9, 7.1, 3.9 and 2.1 × 10⁻⁵ in the red continuum, with
     mid-swath `back` of 17°, 13°, 15°, 23° and 36°.
   - **Report in Q&A/Offset figures:** the table behind the figure, the
     Argo bbp medians of each cell (to show the water is comparable), and
     whether the offset is a single-valued function of `back` across both
     zones. Do not claim a cause.

   Use Opus 5.5. Log your work

3. Add figure 3 to `fig_offset.py`, `figs/fig_offset_spec.png`: the
spectrum of the offset and how it changes with `back`.

   - **Top panel:** the offset spectrum in absolute Rrs (log y axis),
     400–699 nm with the 588–613 nm gap left empty. Compute it per float
     as the float's median spectrum in a `back` bin minus its median at
     `back` > 40°, then take the median over floats. Use `back` bins of
     0–10, 10–20, 20–30 and 30–40°, and require at least 3 matchups per
     float in both bins. Give the number of floats in each bin.
   - **Reference curves on the top panel**, each scaled to the 0–20° offset
     at 442 nm: λ⁻⁴; λ⁻¹; a constant; and the far-group median Rrs spectrum
     (a multiplicative error).
   - **Bottom panel:** the offset at 442, 555 and the red continuum against
     `back`, each normalized to its value in the 10–20° bin, to show
     whether the spectrum keeps its shape as the offset shrinks.
   - **Fit** a power law to the 0–20° offset over the gas-free bands of
     413–586 nm and separately over 413–672 nm, and report the indices.
     I found −4.0 and −5.8 for mid-swath minus low edge (24 floats).
   - **Report** which reference curve the offset follows in the blue–green
     and in the red, and whether the shape changes with `back`.

   Use Opus 5.5. Log your work

4. Amend `papers/bbp/Analysis/red_scan_report.md` with the results of
prompts 1–3.

   - Add a section "The excess is an additive offset", with the three new
     figures and their key numbers, after the section on the float.
   - Revise the Summary and "What we conclude so far" so they say the
     ratio R depends on the bbp range of the sample, and state which
     hypotheses the new figures disfavour.
   - Keep the rest of the report as it is. Note at the top the date of
     the amendment.

   Use Opus 5.5. Log your work

### Aerosol products

5. Do the aerosol products retrieved by NASA change with `back`? Over the
open ocean the true aerosol should not know where the sensor is.

   - **First, before any bulk read:** open one L2 AOP granule of the sample
     (its URL is `granules.data_url` in `pab.db`) and list the variables it
     holds besides Rrs. I expect `aot_865` and `angstrom`; say what else is
     there (for example `avw`, `nflh`, `chlor_a`, wind or humidity). This
     Mac is outside the AWS region, so `pab.pace.cloud.open_s3` may not
     apply; try a lazy remote read through `earthaccess` and time reading
     one pixel. Report the variables, the time per granule and the bytes
     transferred in Q&A/Aerosol products, and **stop for my go-ahead**.
   - **Then** (after my answer) extract the available aerosol variables at
     the fitted pixel (`ix`, `iy`) for a subset of a few hundred matchups:
     every matchup of the floats that have at least 3 near and 3 far, then
     a random draw from the rest, balanced between near and far. Cache the
     table under `$PAB_DATA_DIR/scrutinize/`.
   - **Figure, `figs/fig_offset_aerosol.png`:** `aot_865` and `angstrom`
     against `back`, with binned medians per zone, and the per-float
     near-minus-far differences.
   - **Report** whether either depends on `back`, and whether the Rrs
     offset of a matchup correlates with its `aot_865` or `angstrom`.

   Use Opus 5.5. Log your work

### l2gen

6. Get `l2gen` running on the first pair and reproduce the NASA L2. The
pair is float 3902641 cycles 33 (mid-swath, `iy` 779, `back` 6°, R = 3.63)
and 32 (low edge, `iy` 236, `back` 46°, R = 0.92), one day apart with Argo
bbp(700) equal to 5 %. Their L2 granules are
`PACE_OCI.20250622T112257.L2.OC_AOP.V3_2.nc` and
`PACE_OCI.20250621T104744.L2.OC_AOP.V3_2.nc`.

   - Read the `Atmospheric Corrections` sections of `scrutinize.md` first:
     `l2gen` is installed and starts on this Mac, but no run has been made.
   - Download the L1B granule and the NASA L2 for each cycle into
     `$PAB_DATA_DIR/scrutinize/3902641_33/` and `.../3902641_32/`. Fetch
     the ancillary files with `getanc`.
   - Run `l2gen` with the OCI defaults on a subset of about 100 × 100
     pixels around the fitted pixel.
   - **Check:** Rrs(λ) at the fitted pixel against the NASA L2, band by
     band. Report the largest difference. Do not go on until it reproduces
     to within the L2 quantization (2 × 10⁻⁶ sr⁻¹), or you can say why not.
   - This may take more than one session. Write the problems you hit, and
     the commands that worked, in Q&A/l2gen.

   Use Opus 5.5. Log your work

7. Rerun the baseline of prompt 6 with the intermediate products written
out, for both cycles, and compare the two geometries.

   - **Add to the output:** the TOA reflectance, the Rayleigh, aerosol and
     glint radiances, the diffuse transmittances, the aerosol optical depth
     and Ångström exponent, the two selected aerosol models and their
     mixing ratio, the relative humidity, the polarization correction
     factor and the BRDF factor. I believe the `l2gen` product names are
     `rhot`, `Lr`, `La`, `TLg`, `t_sol`, `t_sen`, `aot`, `angstrom`,
     `aer_model_min`, `aer_model_max`, `aer_ratio`, `humidity`, `polcor`
     and `brdf`, but these are from memory: check them against the product
     list of this OCSSW version before use.
   - **Figure, `figs/fig_l2gen_3902641_budget.png`:** for each cycle, the
     spectra of each term at the fitted pixel, expressed in the same
     reflectance units as Rrs so they can be compared with the
     56 × 10⁻⁵ sr⁻¹ offset at 442 nm.
   - **Report:** each term as a fraction of the TOA signal at 442, 555 and
     670 nm for both cycles, the aerosol models chosen, and by how many
     percent each atmospheric term would have to be wrong to produce the
     observed Rrs difference between the two cycles.

   Use Opus 5.5. Log your work

8. Draft, to be revised after prompt 7: switch one thing at a time and
see which removes the difference between cycles 33 and 32.

   - **Aerosol first:** fix the aerosol model to the one chosen for the
     other cycle; then change the humidity used for model selection back
     to the near-surface value, if this version exposes that.
   - **Then** `pol_opt = 0`.
   - **Then** `brdf_opt = 0`.
   - For each run, report Rrs(λ) at the fitted pixel for both cycles and
     the change in their difference.

   Use Opus 5.5. Log your work

### Deferred

Agreed earlier and not yet scheduled. No prompts yet.

- **Box time series:** L2 Rrs at fixed sites over every overpass, box
  median and nearest pixel. Box A at the float 3902641 site (42.0° N,
  17.9° E); box B at the float 3902342 site (22.3° N, 176.9° W).
- **Gas corrections:** `l2gen` with `oxaband_opt` and `gas_opt` varied at
  low and high air mass.
- **Fit-side tests:** a fit with bbp tied to Argo, and a free
  `beta_tilde_pi` (the particulate phase function at 180°).
- **`l2gen` on 1902602/95,** the low-sun case.

## Q&A

### Prep

#### 1. Lingering questions before the first prompts (2026-12-14)

The doc and the eight draft prompts above are mine to revise. Nothing has
been run for this doc. These are the choices I made that you may want to
change:

- P1. **Who runs the prompts.** I wrote "Use Opus 5.5" on each, as in the
  Scan figures section. Change it where you want Fable.
> A.
- P2. **The reference end.** Every offset here is measured relative to the
  far group (`back` > 40°), because that is where PACE and Argo agree. That
  does not prove the far end is unbiased: R far was still 1.78 in the
  lowest bbp bin. Do you agree to use it as the reference, with prompt 1
  reporting Δbb for the far group as a check?
> A.
- P3. **The first `l2gen` pair.** I chose float 3902641 cycles 33 and 32,
  as in Q8 of `scan_angle.md`. That skips 1902602/95, which you named
  first in Q3 but which is a low-sun case (`back` 57°) and says little
  about the offset. I listed it under Deferred. Is that right?
> A.
- P4. **Disk and downloads for `l2gen`.** Two L1B granules are about
  1.8 GB each, plus ancillary files, under `$PAB_DATA_DIR/scrutinize/`. Is
  that location and size acceptable?
> A.
- P5. **A Rayleigh calculation.** In `scan_angle.md` I proposed scaling the
  offset by a computed Rayleigh reflectance per matchup. I left it out,
  because prompt 7 gets the Rayleigh term exactly from `l2gen` for the
  pair. Do you want the approximate version across the whole sample
  anyway? It would need either the OCSSW Rayleigh tables or a
  single-scattering formula.
> A.
- P6. **The amended report.** Prompt 4 amends `red_scan_report.md` in place
  (Q23). The alternative is a new report for this doc that supersedes its
  conclusions. Which do you prefer?
> A.

### Offset figures

### Aerosol products

### l2gen

## Logs

### 2026-12-14 (Doc created from scan_angle.md, Next steps prompt 3)

Created this prompt doc, modelled on `scan_angle.md`, with Goals, Context
(including definitions, what we know so far and the data on disk), Code,
Matchup Sample, eight draft prompts in three sections, a Deferred list and
six questions in Q&A/Prep (P1–P6). Nothing was run. Model: Fable 5.2.

- **Carried over:** the decisions of Q20–Q24 in `scan_angle.md`: frame the
  work as an additive Rrs offset; read the aerosol products here; `l2gen`
  ahead of the box time series; aerosol switches first, `pol_opt = 0`
  second; amend the report.
- **Checked:** `papers/bbp/ocssw_env.sh` exists; the L2 granule names of
  float 3902641 cycles 32 and 33 in `pab.db`; `granules.data_url` holds the
  https URL of each L2 granule.
- **Learned:** `pab.pace.cloud.open_s3` is written for in-region S3 access,
  so prompt 5 starts with a timing test of a remote read from this Mac.
- **Not verified:** the `l2gen` product names in prompt 7 (from memory),
  and which variables besides Rrs the L2 AOP files hold.
