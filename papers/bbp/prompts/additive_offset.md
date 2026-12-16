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

### Prep

1. Thanks for this prompt doc.  I have read it and I have answered the
questions posed in the Q&A/Prep section.  Please read my responses and
modify the prompts as needed.  
Use Fable.  Log your work.

### Offset figures

All four prompts use only the cached table and spectra. No downloads, no
new fits, no `l2gen`. Every offset is measured relative to the far group
(`back` > 40°), as agreed in Q&A/Prep P2.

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
   - **Far-reference check** (added from Q&A/Offset figures 1, Q1): is the
     far group itself free of the offset? Within the far group only, for
     Argo bbp(700) of 3–4.5 and 4.5–12 × 10⁻⁴ m⁻¹ separately, the median
     Rrs(555), red continuum and R in `back` bins of 40–50, 50–60 and
     ≥ 60°, each minus (or for R, beside) the ≥ 60° bin. Add it as a third
     column of panels. Bootstrap 16–84 %; skip cells with fewer than 15.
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
   - **Added after Q8–Q9** (Q&A/Offset figures 3): overplot the mid-swath
     minus low-edge offset of the oligotrophic floats as a second offset
     spectrum; add a flat-Δbb reference curve (the Rrs change of a constant
     Δbb, from the far-group spectrum with the Gordon model); and add a
     panel of the Δbb each offset implies at every band.

   Use Opus 5.5. Log your work

4. Write a new report, `papers/bbp/Analysis/additive_offset_report.md`,
with the results of prompts 1–3. Do not edit `red_scan_report.md`.

   - **Layout:** follow `red_scan_report.md`: a Summary, a section on the
     sample and quantities, one section per figure with the figure, its
     equations and its key numbers, "What we conclude so far", and a
     Files list.
   - **Make it stand alone.** Restate the sample cuts and the definitions
     it uses (`back`, near and far, the red continuum, R), so a reader
     does not need this prompt doc. Cite `red_scan_report.md` for the
     scan-dependence figures and do not repeat them.
   - **State what it supersedes.** Near the top, list the conclusions of
     `red_scan_report.md` that this report changes. In particular, the
     ratio R depends on the bbp range of the sample, so a single value of
     R does not describe the excess.
   - **State which hypotheses** the three figures disfavour, and which
     they leave open.
   - **State the limit of the reference:** every offset is relative to the
     far group, and give the Δbb fitted for the far group in prompt 1.
   - Leave room for the later sections (aerosol products, `l2gen`); they
     will be added by later prompts.

   Use Opus 5.5. Log your work

### Next prompt doc

1. I wish to continue the analysis in a new prompt doc.  We will call it
`atmospheric_corrections.md`.  Create that doc and model it after this one.
Include Context, code instructions etc.  Add the prompts that were not
executed here in that doc.  Modify them according to the new 
`additive_offset_report.md` report as need be.
I will then execute those prompts in the new doc.
Use Fable.  Log your work.

### Aerosol products

**Moved.** Prompt 5 was not executed here. It is continued, with changes, as prompt 1 in
`atmospheric_corrections.md`. Run it there.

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

**Moved.** Prompts 6–8 were not executed here. They are continued, with changes, as prompts 2–4 in
`atmospheric_corrections.md`. Run them there.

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
- **The low-bbp excess that does not depend on `back`** (Q&A/Offset
  figures 2, Q6): at Argo bbp(700) 3–4.5 × 10⁻⁴ m⁻¹, R far is 1.5–2.0 at
  every `back` from 40° to 80°, i.e. PACE − Argo ≈ 3 × 10⁻⁴ m⁻¹ with no
  geometric trend. Candidate causes, none tested: the Argo dark offset,
  the BING prior on bbp, Rrs quantization in very clear water.
- **An overall bbp scale of about 0.8** (Q&A/Offset figures 5, Q11). The
  near-group R(bbp) is best fitted by an additive Δbb plus a factor
  g = 0.81 ± 0.04 on Rrs. Without the geometric offset, PACE bbp(700) would
  sit 10–20 % below Argo (R far ≈ 0.93 at high bbp). Candidate causes, none
  tested: BING's bbp scale, the Argo bbp calibration, the bbp spectral
  extrapolation to 700 nm.

## Q&A

### Prep

#### 1. Lingering questions before the first prompts (2026-12-14)

The doc and the eight draft prompts above are mine to revise. Nothing has
been run for this doc. These are the choices I made that you may want to
change:

- P1. **Who runs the prompts.** I wrote "Use Opus 5.5" on each, as in the
  Scan figures section. Change it where you want Fable.
> A. Yes, we will use Opus 5.5 for most of the prompts.  I will modify as needed
- P2. **The reference end.** Every offset here is measured relative to the
  far group (`back` > 40°), because that is where PACE and Argo agree. That
  does not prove the far end is unbiased: R far was still 1.78 in the
  lowest bbp bin. Do you agree to use it as the reference, with prompt 1
  reporting Δbb for the far group as a check?
> A. Yes, I agree with this
- P3. **The first `l2gen` pair.** I chose float 3902641 cycles 33 and 32,
  as in Q8 of `scan_angle.md`. That skips 1902602/95, which you named
  first in Q3 but which is a low-sun case (`back` 57°) and says little
  about the offset. I listed it under Deferred. Is that right?
> A. Yes, that is sensible
- P4. **Disk and downloads for `l2gen`.** Two L1B granules are about
  1.8 GB each, plus ancillary files, under `$PAB_DATA_DIR/scrutinize/`. Is
  that location and size acceptable?
> A.  Yes, that is a fine location
- P5. **A Rayleigh calculation.** In `scan_angle.md` I proposed scaling the
  offset by a computed Rayleigh reflectance per matchup. I left it out,
  because prompt 7 gets the Rayleigh term exactly from `l2gen` for the
  pair. Do you want the approximate version across the whole sample
  anyway? It would need either the OCSSW Rayleigh tables or a
  single-scattering formula.
> A.  I am fine sticking to the exact term
- P6. **The amended report.** Prompt 4 amends `red_scan_report.md` in place
  (Q23). The alternative is a new report for this doc that supersedes its
  conclusions. Which do you prefer?
> A.  Let us generate a new report for this doc.  We will call it `additive_offset_report.md`. 

#### 2. Changes made after your answers (2026-12-15)

Only P6 changed a prompt. The other five answers confirm the draft.

- P1. No change. Every prompt after Prep still says "Use Opus 5.5".
- P2. No change to the method. I added one sentence at the top of
  "Offset figures" naming the far group as the reference. Prompt 1 already
  fits Δbb for the far group.
- P3. No change. Prompt 6 keeps float 3902641 cycles 33 and 32, and
  1902602/95 stays under Deferred.
- P4. No change. Prompt 6 keeps `$PAB_DATA_DIR/scrutinize/`.
- P5. No change. No per-matchup Rayleigh calculation; prompt 7 supplies
  the exact term for the pair.
- P6. **Prompt 4 rewritten.** It now writes a new, stand-alone
  `papers/bbp/Analysis/additive_offset_report.md` and leaves
  `red_scan_report.md` untouched. I put it beside `red_scan_report.md`;
  say so if you want it elsewhere.

One thing to be aware of: the new report covers prompts 1–3 only. Prompts
5–8 do not yet say to add their results to it. I will add that line to
each when we revise them.

### Offset figures

#### 1. Figure 1: the excess against Argo bbp (2026-12-15)

Module `Analysis/py/fig_offset.py` (`python fig_offset.py 1`), figure
`figs/fig_offset_bbp.png`. Sample: `fig_red_scan.build_table()`, 2,730
matchups; the red continuum is a new column `rrs_cont` (the 12 bands of
Definitions, all on the grid).

**Check against your scratch numbers: all reproduce.** Near/far 590/1,028.
Excess in 10⁻⁵ sr⁻¹, median (bootstrap 16–84 %):

| Argo bbp bin (10⁻⁴ m⁻¹) | n near / far | median bbp | Rrs(555) excess | red-continuum excess | R near | R far |
|---|---|---|---|---|---|---|
| 3.0–4.5 | 68 / 122 | 4.00 | 10.7 (6.6, 14.8) | 1.55 (−0.93, 3.45) | 2.25 | 1.78 |
| 4.5–6.5 | 172 / 276 | 5.41 | 22.0 (19.0, 24.7) | 4.54 (3.60, 5.31) | 2.12 | 1.22 |
| 6.5–10 | 170 / 281 | 7.88 | 21.6 (19.6, 25.0) | 5.77 (4.94, 7.21) | 1.71 | 0.98 |
| 10–16 | 82 / 163 | 12.2 | 25.0 (20.6, 30.1) | 4.25 (2.60, 5.87) | 1.34 | 0.94 |
| 16–50 | 70 / 138 | 23.2 | 31.9 (24.6, 41.3) | 3.90 (−0.50, 6.78) | 1.11 | 0.93 |

Per float: 34 floats, Spearman ρ of the excess against bbp +0.07 (p = 0.71)
in the red and +0.27 (p = 0.12) at 555 nm. All match to rounding.

**Δbb of R = 1 + Δbb/bbp** (10⁻⁴ m⁻¹), fitted two ways:

| group | weighted fit to binned median R | median of PACE − Argo bbp(700) per matchup |
|---|---|---|
| near (n = 562) | 4.9 ± 0.2 | 5.1 (4.7, 5.4) |
| far (n = 980) | 0.2 ± 0.2 | 0.6 (0.4, 0.75) |

The second column uses the identity R − 1 = (PACE − Argo)/Argo, so Δbb is
simply the PACE-minus-Argo difference; the two agree for the near group.
Your scratch Δbb of 4 was an illustration, not a fit; the fit gives 4.9.

**Additive or proportional?** Each prediction fitted with one free
amplitude over the five bins (χ², 4 dof), and a free power law
excess ∝ bbp^k (k = 0 additive, k = 1 proportional):

| split | quantity | χ² flat | χ² ∝ bbp | k |
|---|---|---|---|---|
| near < 20°, far > 40° | Rrs(555) | 8.9 | 20.0 | 0.40 ± 0.16 |
| | red continuum | 3.1 | 13.0 | 0.15 ± 0.33 |
| near < 15°, far > 50° | Rrs(555) | 4.6 | 26.5 | 0.29 ± 0.16 |
| | red continuum | 3.1 | 13.8 | 0.12 ± 0.33 |

**The tests the prompt asked for:**

- **Red continuum alone: the conclusion holds.** k = 0.15 ± 0.33,
  consistent with 0 and 2.6σ from 1; the flat model fits (χ² 3.1 for 4
  dof). In the red, water absorption dominates, so co-varying particle
  absorption cannot hide a proportional signal there the way it could at
  555 nm.
- **At 555 nm the excess rises weakly** (k ≈ 0.3–0.4, 2–2.5σ from 0), and
  neither pure model fits well. The flat one is preferred, and a
  proportional one is excluded (k = 1 is ≥ 3.7σ away).
- **Strict split (near < 15°, far > 50°; 342 / 605 matchups): the
  conclusion holds** and the offset grows, as it should if it follows
  geometry: 28–38 × 10⁻⁵ at 555 nm and 5.5–8.2 × 10⁻⁵ in the red (bins 2–5).
  R near is 2.58 at the lowest bbp and still 1.10 at the highest. Near
  Δbb = 5.7 ± 0.3; far Δbb = 0.3 ± 0.2 (median PACE − Argo −0.06).

**Points for you:**

- Q1. **The lowest bin is low in both quantities** (555: 11; red: 1.6,
  against 22 and 4.5 in the next bin). That is also where the far group is
  itself high (R far = 1.78; 1.62 in the strict split). A far reference
  that carries part of the offset would shrink near − far at low bbp only,
  which is what is seen. This is the P2 caveat showing up: the far end is
  not unbiased at bbp < 4.5 × 10⁻⁴. Should prompt 2 or 3 add a check, e.g.
  the far group's own excess against `back` within 40–80°?
>A. Yes, let's include that check
- Q2. **The far group does not follow R = 1 + Δbb/bbp.** Its binned R
  falls from 1.78 to 0.93–0.98 and stays below 1 above 6.5 × 10⁻⁴. The
  fitted far Δbb (0.2) is pulled by the three high-bbp bins with small
  errors and misses the lowest bin badly. So "Δbb far ≈ 0" should be
  read as "far is near 1 except in the clearest water", plus a ~5 %
  multiplicative low bias at high bbp. I report the fit as asked but would
  not quote it in the report without that caveat.
>A. Agreed.
- Q3. **Per-float excesses are larger than the binned ones** (median over
  34 floats: 31 at 555 nm and 10 in the red, against 22 and 4.5–5.8). The
  per-float sample is the repeatedly-sampled floats, which are likely
  biased in latitude and season. Not a problem for the correlation test,
  but the two numbers should not be quoted as the same quantity.
>A. Ok
- Q4. **The per-float correlation strengthens in the strict split** (20
  floats; ρ = +0.43, p = 0.06 at 555 nm; +0.28, p = 0.24 in the red). With
  20 floats this is not significant, but it is the one statistic that
  moves toward "proportional". I would note it in the report rather than
  ignore it.
>A. Ok

#### 2. Figure 2: scan position or geometry, and the far-reference check (2026-12-15)

Figure 2 added to `fig_offset.py` (`python fig_offset.py 2`), figure
`figs/fig_offset_geom.png`. Sample: Argo bbp(700) of 4–12 × 10⁻⁴ m⁻¹. Per
your answer to Q1, I added the far-reference check to prompt 2 as a third
column of panels.

**Check: all reproduce.** Mid − low at 555 nm: 24.3, 23.8, 27.2, 16.5 and
11.7 (you had 24, 24, 27, 17, 12). Red continuum: 8.5, 7.9, 7.1, 3.9, 2.1.
Mid-swath `back`: 17°, 13°, 15°, 23°, 36°.

**The table behind the figure.** Zone minus low edge in the same θ_s bin;
Rrs in 10⁻⁵ sr⁻¹ (bootstrap 16–84 %), Argo bbp in 10⁻⁴ m⁻¹, zone / low edge:

| θ_s | zone | n | `back` | `iy` | Argo bbp | Rrs(555) | red continuum |
|---|---|---|---|---|---|---|---|
| 0–20 | mid-swath | 133 / 170 | 17.4 / 53.2 | 762 / 180 | 6.17 / 5.81 | 24.3 (20.4, 29.0) | 8.5 (7.2, 10.9) |
| 0–20 | high edge | 50 / 170 | 31.2 / 53.2 | 1072 / 180 | 5.24 / 5.81 | 1.1 (−2.4, 5.6) | 1.9 (0.2, 3.1) |
| 20–30 | mid-swath | 222 / 129 | 13.5 / 52.9 | 760 / 184 | 6.56 / 6.52 | 23.8 (20.6, 26.6) | 7.9 (7.1, 9.0) |
| 20–30 | high edge | 148 / 129 | 30.0 / 52.9 | 1105 / 184 | 6.65 / 6.52 | 8.2 (4.8, 11.0) | 3.7 (2.9, 4.9) |
| 30–40 | mid-swath | 110 / 67 | 14.7 / 54.2 | 752 / 198 | 6.21 / 6.49 | 27.2 (22.4, 30.0) | 7.1 (6.1, 9.0) |
| 30–40 | high edge | 76 / 67 | 28.9 / 54.2 | 1102 / 198 | 6.69 / 6.49 | 20.3 (13.0, 23.8) | 6.5 (5.0, 8.1) |
| 40–50 | mid-swath | 112 / 52 | 23.0 / 60.4 | 782 / 182 | 6.60 / 6.39 | 16.5 (12.9, 21.2) | 3.9 (2.5, 5.1) |
| 40–50 | high edge | 29 / 52 | 31.1 / 60.4 | 1121 / 182 | 5.75 / 6.39 | 7.3 (2.6, 10.6) | 3.5 (−0.3, 5.7) |
| ≥ 50 | mid-swath | 146 / 73 | 36.2 / 63.0 | 773 / 199 | 7.67 / 6.77 | 11.7 (7.7, 16.9) | 2.1 (0.0, 3.5) |
| ≥ 50 | high edge | 53 / 73 | 39.5 / 63.0 | 1073 / 199 | 8.37 / 6.77 | 0.0 (−7.6, 6.4) | 2.6 (−0.9, 6.6) |

**The water is comparable.** Median Argo bbp is 5.2–6.7 × 10⁻⁴ in every
cell but the θ_s ≥ 50° row (7.7 and 8.4 against 6.8 at the low edge). From
figure 1, a 15–25 % difference in bbp moves the excess far less than these
offsets change.

**Scan position does not organize the offset.** The mid-swath zone sits at
`iy` 752–782 in every θ_s bin, yet its offset falls from 27 to 12 × 10⁻⁵ at
555 nm and from 8.5 to 2.1 × 10⁻⁵ in the red as its `back` rises from 13° to
36°. The high edge (`iy` 1072–1121) spans 0–20 × 10⁻⁵ at 555 nm.

**Is it a single-valued function of `back` across both zones?** In the red
continuum, yes within the errors. The four high-edge cells (`back` 29–31°)
sit within 0.2–1.6σ of the mid-swath curve interpolated at the same `back`
(3–6.5 × 10⁻⁵ against 2.8–3.1). At 555 nm, not cleanly: the high-edge cells
all sit at `back` ≈ 29–31° but range from 1 to 20 × 10⁻⁵. Against the
mid-swath curve (≈ 14 at that `back`) the residuals are −2.1σ (θ_s 0–20),
−1.1σ, +0.9σ and −1.1σ. Three of four are consistent with it, and the
θ_s 0–20 cell is the outlier. Read from the figure: `back` orders both zones
far better than `iy` does, but at 555 nm the high edge has a scatter at
fixed `back` that `back` alone does not explain.

**Far-reference check** (far group only, minus the `back` ≥ 60° bin):

| Argo bbp (10⁻⁴) | `back` | n | θ_s | R | Rrs(555) | red continuum |
|---|---|---|---|---|---|---|
| 3–4.5 | 40–50 | 53 | 29 | 1.96 (1.68, 2.31) | 1.6 (−11.8, 12.4) | −3.5 (−7.4, 0.4) |
| 3–4.5 | 50–60 | 36 | 21 | 1.54 (1.35, 1.70) | −2.1 (−16.8, 8.6) | −4.1 (−8.1, −0.7) |
| 3–4.5 | ≥ 60 | 33 | 39 | 1.80 (1.52, 2.17) | 0 | 0 |
| 4.5–12 | 40–50 | 259 | 33 | 1.22 (1.17, 1.28) | 14.0 (11.2, 17.2) | 1.8 (0.6, 2.8) |
| 4.5–12 | 50–60 | 242 | 25 | 1.00 (0.96, 1.05) | 6.7 (4.7, 10.2) | −1.1 (−2.3, 0.0) |
| 4.5–12 | ≥ 60 | 130 | 46 | 0.93 (0.89, 0.99) | 0.1 (−2.6, 3.2) | 0.2 (−1.3, 1.3) |

- **At bbp 4.5–12, the far group still carries part of the offset at
  `back` 40–50°:** 14 × 10⁻⁵ at 555 nm (about half the mid-swath offset),
  1.8 × 10⁻⁵ in the red, and R = 1.22. By 50–60° R is 1.00 and the red is
  flat. So `back` > 40° is not a clean reference at 555 nm. The low edge
  (median `back` 53–63°) is cleaner, but at 555 nm it may still hold a few
  10⁻⁵ relative to ≥ 60°.
- **At bbp 3–4.5, R far is 1.5–2.0 at every `back`,** with no trend in
  `back` and no trend in Rrs (errors ±10 × 10⁻⁵ at 555 nm). So the high
  R far of the lowest bin in figure 1 (1.78) is **not** the geometric
  offset leaking into the far group. It is a separate excess that does
  not depend on `back` in this range. That answers Q1 in the negative: a
  contaminated far reference does not explain the low near − far excess
  in that bin.

**Questions:**

- Q5. **The reference for prompt 3.** Prompt 3 measures the offset
  spectrum against each float's `back` > 40° median. Given the 40–50° row
  above, should it use `back` > 50° instead? The cost is fewer floats
  (figure 1's strict split kept 20 of 34). I would switch to > 50°.
>A. Let's stick with 40deg to keep more floats
- Q6. **The low-bbp excess in R that does not depend on `back`.** At Argo
  bbp 3–4.5 × 10⁻⁴, R ≈ 1.8 means PACE − Argo ≈ 3 × 10⁻⁴ m⁻¹ even far
  from backscatter, comparable to the geometric Δbb of 5 × 10⁻⁴. This
  is outside the scope of this doc (it is not geometric), but it limits
  how well "R = 1 + Δbb/bbp" can be pinned down at low bbp. Do you want it
  added to Deferred? Possible causes to separate later include the Argo
  dark offset, the BING prior on bbp, and the Rrs quantization in very
  clear water; I have not tested any of them.
>A. Yes, let us defer this
- Q7. **The θ_s 0–20 high-edge cell** (offset ≈ 1 at 555 nm, 2σ below the
  mid-swath curve at the same `back`). It has 50 matchups and the lowest
  bbp of the high-edge cells (5.2). Worth a look in prompt 3 (its spectrum),
  or leave it as a 2σ fluctuation?
>A. Let us leave it as a 2σ fluctuation

#### 3. Figure 3: the spectrum of the offset (2026-12-15)

Figure 3 added to `fig_offset.py` (`python fig_offset.py 3`), figure
`figs/fig_offset_spec.png`. All Argo bbp; the reference is `back` > 40°
(Q5). The low-bbp excess is now under Deferred (Q6).

**Method.** For each float: median spectrum in the `back` bin minus median
at `back` > 40°, needing ≥ 3 matchups in each; then the median over floats,
with a bootstrap over floats. The 0–20° bin is computed as a fifth bin. I
define gas-free bands with the `fig_red_scan` continuum test: 1 − T below
0.005 for O₂, H₂O and O₄ at the sample's median air mass. O₃ is smooth and
is kept. That gives 84 of 136 bands. In 413–672 nm the test drops 502–510,
542–545, 568–588, 625–637 and 641–662 nm.

**Floats per bin:** 0–10°: 11; 10–20°: 31; 20–30°: 34; 30–40°: 34;
0–20°: 34. The median `back` values are 6.7°, 14.9°, 25.0°, 34.6° and 13.5°.

**Offset (10⁻⁵ sr⁻¹, bootstrap 16–84 %) and the far-group Rrs:**

| λ | far Rrs | 0–10° | 10–20° | 20–30° | 30–40° | 0–20° |
|---|---|---|---|---|---|---|
| 413 | 691 | 225 (170, 271) | 150 (125, 161) | 79 (67, 95) | −11 (−50, 22) | 158 (128, 173) |
| 442 | 606 | 188 (111, 205) | 128 (96, 137) | 71 (54, 79) | −6 (−25, 13) | 129 (106, 140) |
| 490 | 492 | 110 (72, 136) | 73 (58, 83) | 37 (32, 41) | −2 (−11, 11) | 76 (71, 93) |
| 555 | 152 | 31 (30, 44) | 27 (23, 29) | 17 (16, 19) | 4.7 (1.7, 10) | 31 (29, 32) |
| 586 | 73 | 36 (22, 39) | 22 (16, 25) | 10 (8, 11) | 6.5 (4.2, 7.7) | 22 (20, 26) |
| 620 | 27 | 25 (15, 33) | 15 (11, 16) | 6.4 (5.0, 9.0) | 2.2 (1.7, 4.0) | 16 (15, 17) |
| 640 | 25 | 18 (13, 30) | 11 (7, 13) | 6.0 (4.5, 7.1) | 1.4 (0.7, 2.8) | 13 (10, 13) |
| 672 | 21 | 9.5 (5.2, 17) | 5.0 (3.1, 7.6) | 2.4 (2.1, 3.0) | 3.4 (2.6, 4.0) | 6.0 (4.6, 7.7) |

**Power-law indices** of the 0–20° offset over the gas-free bands:

| range | weighted fit (linear space) | log-log, unweighted |
|---|---|---|
| 413–586 nm (57 bands) | −6.11 ± 0.13 | −5.93 |
| 413–672 nm (71 bands) | −6.53 ± 0.09 | −6.66 |

**Your −4.0 and −5.8: I reproduce the spectrum but not the indices.**
Rerunning your mid-swath minus low edge (24 floats, oligotrophic) gives
exactly your earlier table (54, 56, 34, 27, 26, 15, 10, 8 and 5 at
413–672 nm). Fitting it with the method above gives −3.4 and −4.7. Your
numbers match two other recipes: a log-log fit over 442–586 nm without
413 nm (−4.2), and the two-point slope from 442 to 672 nm (−5.8). The
difference is how the fit was done, not the data. 413 nm sits below the
trend in that spectrum (54 against 56 at 442), which flattens any fit
that includes it.

**Which reference curve does the offset follow?** Here is the 0–20°
offset divided by each reference curve, all scaled to match at 442 nm:

| λ | λ⁻⁴ | λ⁻¹ | constant | far Rrs |
|---|---|---|---|---|
| 490 | 0.89 | 0.65 | 0.59 | 0.73 |
| 555 | 0.60 | 0.30 | 0.24 | 0.96 |
| 586 | 0.53 | 0.23 | 0.17 | 1.44 |
| 620 | 0.47 | 0.17 | 0.12 | 2.68 |
| 640 | 0.43 | 0.14 | 0.10 | 2.43 |
| 672 | 0.25 | 0.07 | 0.05 | 1.37 |

- **Blue–green (413–586 nm):** the offset falls faster than λ⁻⁴ and
  follows the shape of the far-group Rrs closely. In the figure, the
  purple and black-dashed curves overlap from 400 to 570 nm. The offset
  is about 20 % of Rrs there (129/606 at 442 nm, 31/152 at 555 nm).
- **Red (613–699 nm):** none of the four curves fits. The offset is 1.4–2.7
  times the scaled far Rrs, so it is flatter than Rrs, but it falls faster
  than λ⁻⁴. It is 57 % of Rrs at 620 nm and 29 % at 672 nm. Constant and
  λ⁻¹ are excluded everywhere.
- **The O₂-B band (680–695 nm)** shows a strong positive residual in the
  0–20° and 10–20° offsets. This is the gas-band residual set aside under
  Deferred, now seen in the near-minus-far direction too.

**Does the shape change with `back`?** Normalized to the 10–20° bin:

| `back` | 442 nm | 555 nm | red continuum |
|---|---|---|---|
| 0–10° | 1.47 (1.25, 1.98) | 1.14 (1.05, 1.85) | 1.84 (1.16, 2.69) |
| 20–30° | 0.56 (0.45, 0.74) | 0.65 (0.58, 0.78) | 0.47 (0.35, 0.63) |
| 30–40° | −0.05 (−0.21, 0.11) | 0.18 (0.07, 0.38) | 0.33 (0.24, 0.48) |

From 0° to 30° the three bands shrink together within the errors, so the
shape is kept. At 30–40° the blue offset has reached zero while the red
keeps a third of its 10–20° value. So the spectrum is flatter there. The
0–10° bin has only 11 floats, and its errors are wide.

**Questions:**

- Q8. **This offset looks multiplicative in the blue–green, unlike your
  mid − low result.** The mid-swath minus low edge offset was 7 % of Rrs at
  442 nm and rose to 38 % at 620 nm. That rise is why
  `red_scan_report.md` called it not multiplicative. The per-float
  near − far offset here is 20 % at both 442 and 555 nm. Three things
  differ between the two:
  - **The reference:** `back` > 40° here, the low-edge zone there.
  - **The sample:** all bbp here, the oligotrophic floats there.
  - **Season:** near and far are a median of 72 days apart for each float.
    Their θ_s (27° against 31°) and Argo bbp (median ratio 0.97) match on
    average. But bbp varies ±30 % between them per float, and blue Rrs
    responds to chlorophyll.

  Which should the report treat as the offset spectrum? I lean to keeping
  both. I would describe the blue–green shape as "between λ⁻⁴ and Rrs-like,
  depending on the reference and sample", and not as Rayleigh-like.
>A. Yes, let us keep both
- Q9. **A flat Δbb reference curve.** `scan_angle.md` noted that a constant
  extra bb gives an Rrs offset ∝ 1/a_w(λ), which is degenerate with λ⁻⁴ in
  the blue but differs in the red. A curve of Rrs ∝ bb/(a_w + bb) from the
  Pope & Fry / Mason absorption would test this directly in the red, where
  none of the four curves fits. Should I add it to figure 3 before
  prompt 4?
>A. Yes, let us add it to figure 3 before prompt 4

#### 4. Figure 3 revised: both offsets and a flat Δbb (2026-12-15)

Following Q8 (keep both) and Q9 (add a flat-Δbb curve), figure 3 now has
three panels:

- **Top:** as before, plus two curves. The mid-swath minus low-edge offset
  of the 24 oligotrophic floats is drawn in grey dash-dot. The Rrs change
  of a flat Δbb matched to the 0–20° offset at 442 nm is drawn in brown.
- **Middle (new):** the Δbb that reproduces each offset at each band.
- **Bottom:** unchanged.

**The model.** I use the Gordon et al. (1988) quadratic,
rrs = 0.0949 u + 0.0794 u² with u = bb/(a + bb), and the Lee et al.
(2002) conversion rrs = Rrs/(0.52 + 1.7 Rrs).
- **Reference water:** bb = bb_w (`ocpy.water.scattering.bbw_from_l23`)
  plus Argo bbp(700) × (700/λ). Here a is solved from the reference Rrs.
  So a includes phytoplankton and CDOM, not only water. That matters in
  the blue: a(442) = 0.027 m⁻¹ against a_w = 0.007.
- **Implied Δbb:** the extra bb, at fixed a, that turns the reference Rrs
  into the reference plus the offset. This is exact within the model.
- **References:** for the 0–20° offset, the far-group spectrum with bbp(700)
  = 7.7 × 10⁻⁴. For mid − low, the low-edge spectrum with
  5.3 × 10⁻⁴.

**Implied Δbb (10⁻⁴ m⁻¹, from the bootstrap 16–84 % range of the offset):**

| λ | 0–20° − far | mid − low edge, oligotrophic |
|---|---|---|
| 413 | 9.9 (7.9, 10.8) | 2.2 (1.8, 3.4) |
| 442 | 7.3 (6.0, 8.0) | 2.1 (1.7, 2.5) |
| 490 | 3.9 (3.7, 4.8) | 1.3 (0.8, 1.8) |
| 530 | 3.5 (3.3, 4.0) | 2.0 (1.8, 2.4) |
| 555 | 3.7 (3.5, 3.8) | 2.6 (1.9, 2.8) |
| 586 | 4.8 (4.3, 5.6) | 2.8 (1.9, 3.7) |
| 620 | 7.9 (7.5, 8.5) | 4.3 (3.5, 5.6) |
| 640 | 6.7 (5.1, 7.1) | 3.4 (3.1, 5.0) |
| 672 | 3.4 (2.7, 4.4) | 2.4 (1.3, 3.3) |

**What it shows:**

- **The mid − low offset is close to a flat Δbb.** The implied Δbb is
  2–3 × 10⁻⁴ m⁻¹ from 413 to 672 nm, with no trend in λ. The extremes are
  1.3 at 490 nm and 4.3 at 620 nm. No other reference curve comes close
  across the whole range.
- **The 0–20° offset is not.** Its implied Δbb is flat at 3.5–4 × 10⁻⁴
  over 490–586 nm, but rises to 7–10 × 10⁻⁴ below 450 nm and to 8 at 620 nm.
  The flat-Δbb curve matched at 442 nm is twice the offset at 490–555 nm
  (ratios 0.5–0.66). It fits the red at 620–640 nm (1.08, 0.91) and is
  twice the offset at 672 nm (0.47). So this offset is a flat Δbb of
  about 4 × 10⁻⁴ in the green, plus a blue excess that a flat Δbb does not
  produce. That blue excess is what made it look Rrs-like in entry 3.
- **The blue excess is the main difference between the two offsets.** Over
  530–586 nm their implied Δbb differ by 1.3–1.7 times. At 413–442 nm they
  differ by 3.5–4.5 times. The cause is not settled by this figure. The
  0–20° offset includes the more productive floats and a 72-day season gap
  per float, and the blue is where chlorophyll changes Rrs most.
- **The gas bands** (O₂-γ at 627 nm, O₂-B at 687 nm) show as narrow spikes
  in the implied Δbb in both offsets. These are the gas-band residuals
  already under Deferred, not backscatter.

**Caveats:**

- **In the red the solved a is below pure water:** 0.25–0.29 m⁻¹ at
  620–672 nm, against a_w = 0.28–0.44. The observed red Rrs is higher than
  the Gordon model gives for pure water. Raman scattering and chlorophyll
  fluorescence add to it, and so does the excess this doc is about. With
  a_w in place of the solved a, the implied red Δbb would be higher by
  roughly a_w/a, about 1.1–1.6 times. I kept the solved a, so the model
  reproduces the reference spectrum by construction.
- **Two assumptions** set the absolute level: η = 1 for the bbp spectral
  slope, and the Gordon coefficients. The shape against λ, which is what
  tests flatness, depends on them only weakly.
- **Figure 1 found Δbb near ≈ 5 × 10⁻⁴** (PACE − Argo at 700 nm). The
  implied 3.5–4 × 10⁻⁴ (0–20°, green) and 2–3 × 10⁻⁴ (mid − low) are of
  the same order. They need not match, because BING's bbp(700) comes from
  a full-spectrum fit and not from this simple model.

**No new questions.** I suggest that prompt 4 (the report) present the
mid − low offset as "consistent with a flat Δbb of 2–3 × 10⁻⁴ m⁻¹", and
the 0–20° offset as "a flat Δbb of about 4 × 10⁻⁴ plus a blue excess".

#### 5. The report, and a gap in figure 1's test (2026-12-15)

Wrote `papers/bbp/Analysis/additive_offset_report.md`, following the layout
of `red_scan_report.md`:
- Summary, then a table of what it changes in `red_scan_report.md`.
- §1 sample and definitions, with the R = 1 + Δbb/bbp and Gordon-model
  equations.
- §2–4, one section per figure.
- §5 the limit of the reference, including the far-group Δbb of
  (0.2 ± 0.2) × 10⁻⁴ with the Q2 caveat.
- §6 hypotheses disfavoured and open, then §7 conclusions.
- Placeholders §8 (aerosol products) and §9 (`l2gen`), then Files.

`red_scan_report.md` is untouched.

**A gap in figure 1's additive test, found while writing.** The far-group
Rrs itself rises only as bbp^0.24 (555 nm) and bbp^0.31 (red continuum)
across figure 1's bins. So an error proportional to **Rrs**, such as the
BRDF normalization or a gain, would also give an offset ∝ bbp^≈0.3. That is
consistent with the measured k (0.40 ± 0.16 and 0.15 ± 0.33). Figure 1's
left panels exclude an offset ∝ bbp, not one ∝ Rrs.

To close the gap I fitted three models to the near-group binned R. They are
now in `fig_offset.py` (`r_models`, `far_rrs_scaling`) and printed with
figure 1.

| model | parameters | χ² (dof) |
|---|---|---|
| additive: R = 1 + Δbb/bbp | Δbb = (4.9 ± 0.2) × 10⁻⁴ | 23.3 (4) |
| multiplicative in Rrs: R = g + (g − 1) b_bw(700)/bbp | g = 1.31 ± 0.02 | 164.6 (4) |
| both | Δbb = (7.2 ± 0.6) × 10⁻⁴, g = 0.81 ± 0.04 | 3.4 (3) |

- **An Rrs-multiplicative error fails.** It makes R tend to g > 1 at high
  bbp, while R near falls to 1.11. The additive conclusion stands, but it
  rests on R(bbp) and on the mid − low spectrum (7 % of Rrs at 442 nm, 38 %
  at 620 nm), not on figure 1's k alone. The report says so (§2).
- **The combined fit is much better** (χ² 3.4). It pairs an additive Δbb of
  7 × 10⁻⁴ with an overall scale of 0.81, which matches the far group's
  R ≈ 0.93 at high bbp. The report lists this scale as open and outside
  this doc's scope.

**Questions:**

- Q10. **Should the R(bbp) model comparison become a panel?** It is now
  only in the printed output and the report table. I would add the
  multiplicative and combined curves to figure 1's right panel, with the
  additive one. That is a small change.
>A. Yes, make it a panel
- Q11. **The overall scale g ≈ 0.8.** It suggests that, without the
  geometric offset, PACE bbp(700) would sit about 10–20 % below Argo. It may
  be BING's bbp scale, the Argo calibration, or the bbp spectral
  extrapolation. Add it to Deferred?
>A. Yes, add that to deferred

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

### 2026-12-15 (Prep prompt 1: prompts revised after the Q&A answers)

Read the answers to P1–P6 in Q&A/Prep and revised the prompts. Nothing was
run. Model: Fable 5.2.

- **Changed:** prompt 4 (P6). It now writes a new stand-alone report,
  `papers/bbp/Analysis/additive_offset_report.md`, modelled on the layout
  of `red_scan_report.md`, and no longer amends that report. This reverses
  the "amend the report" decision carried over from Q23 of `scan_angle.md`.
- **Added:** one sentence at the top of "Offset figures" naming the far
  group (`back` > 40°) as the reference for every offset (P2).
- **Unchanged:** prompts 1–3 and 5–8. P1, P3, P4 and P5 confirmed the
  draft: Opus 5.5 for the prompts, float 3902641 cycles 33/32 as the first
  `l2gen` pair, downloads under `$PAB_DATA_DIR/scrutinize/`, and no
  approximate Rayleigh calculation across the sample.
- **Recorded:** the changes in Q&A/Prep entry 2.
- **Open:** prompts 5–8 do not yet say to add their results to the new
  report.

### 2026-12-15 (Offset figures prompt 1: fig_offset.py figure 1)

Created `Analysis/py/fig_offset.py` with figure 1,
`figs/fig_offset_bbp.png`: near-minus-far Rrs(555) and red-continuum
excess against Argo bbp(700), and R against bbp for near and far with
R = 1 + Δbb/bbp. It reuses `fig_red_scan.build_table`, `view_angles` and
the RC style; nothing new is cached and `pab.db` is not touched. Model:
Opus 5.5.

- **Checked:** every scratch number of the prompt (counts, the five bin
  excesses at 555 nm and in the red, R near, 34 floats, ρ = 0.07 / 0.27)
  reproduces to rounding.
- **Found:** the red-continuum excess is flat in bbp (power-law index
  k = 0.15 ± 0.33); the 555 nm excess rises weakly (k = 0.40 ± 0.16);
  a proportional offset (k = 1) is excluded in both. Both hold for the
  stricter split (near < 15°, far > 50°), where the offset is larger.
  Near Δbb = (4.9 ± 0.2) × 10⁻⁴ m⁻¹; far (0.2 ± 0.2) × 10⁻⁴.
- **Learned:** Δbb of R = 1 + Δbb/bbp is just PACE − Argo bbp per matchup,
  so its median is a fit-free estimate (5.1 × 10⁻⁴ near), agreeing with the
  binned fit.
- **Open (Q&A/Offset figures 1, Q1–Q4):** the lowest bbp bin is low in
  both excesses where the far reference itself is high (R far 1.78); the
  far group does not follow 1 + Δbb/bbp; per-float excesses are larger
  than the binned ones; the per-float ρ rises to 0.43 (p = 0.06) in the
  strict split.
- **Fixed in passing:** log-axis tick labels overlapped with matplotlib's
  default minor labels; replaced with fixed major ticks.

### 2026-12-15 (Offset figures prompt 2: fig_offset.py figure 2)

Added figure 2 to `Analysis/py/fig_offset.py`, `figs/fig_offset_geom.png`:
mid-swath and high-edge minus low-edge Rrs(555) and red continuum in θ_s
bins, against the zone's median `back` and median `iy`, for Argo bbp
4–12 × 10⁻⁴. Model: Opus 5.5.

- **Prompt changed:** following the answer to Q1, added a far-reference
  check to prompt 2 (Rrs and R within the far group in `back` bins 40–50,
  50–60, ≥ 60°, for bbp 3–4.5 and 4.5–12 × 10⁻⁴), drawn as a third column.
- **Checked:** the prompt's mid − low numbers and mid-swath `back` values
  reproduce (16.5 against 17 at θ_s 40–50 is the largest difference).
- **Found:** at fixed `iy` (mid-swath, 752–782) the offset falls from 27 to
  12 × 10⁻⁵ (555 nm) as `back` rises from 13° to 36°, so `iy` does not
  organize it. In the red continuum the high-edge cells fall on the
  mid-swath curve in `back`; at 555 nm one high-edge cell (θ_s 0–20) is 2σ
  low. The far group at `back` 40–50° still carries about half the
  mid-swath offset at 555 nm (bbp 4.5–12). At bbp 3–4.5, R far is 1.5–2.0
  with no `back` trend, so the low-bbp excess of R is not geometric.
- **Open (Q5–Q7):** use `back` > 50° as the reference in prompt 3; whether
  to defer the non-geometric low-bbp excess; the θ_s 0–20 high-edge cell.
- **Figure choice:** cells are drawn as unconnected points labelled by θ_s
  bin, because lines in θ_s order zigzag in `back`.

### 2026-12-15 (Offset figures prompt 3: fig_offset.py figure 3)

Added figure 3 to `Analysis/py/fig_offset.py`, `figs/fig_offset_spec.png`:
the per-float near-minus-far offset spectrum in `back` bins of 0–10, 10–20,
20–30, 30–40 and 0–20°, against λ⁻⁴, λ⁻¹, constant and far-Rrs reference
curves. Below it, the offset at 442 nm, 555 nm and in the red continuum,
normalized to the 10–20° bin. Model: Opus 5.5.

- **Answers applied:** kept `back` > 40° as the reference (Q5); added the
  low-bbp excess in R that does not depend on `back` to Deferred (Q6); left
  the θ_s 0–20° high-edge cell alone (Q7).
- **Found:** the 0–20° offset has a power-law index of −6.1 ± 0.1
  (413–586 nm) and −6.5 ± 0.1 (413–672 nm). In the blue–green it follows
  the far-group Rrs shape, at about 20 % of Rrs. In the red no reference
  curve fits. The shape holds from 0° to 30° and flattens at 30–40°.
- **Checked:** the prompt's mid − low edge spectrum reproduces band for
  band, but my fit gives −3.4 and −4.7 where the prompt has −4.0 and −5.8.
  The prompt's values match a fit over 442–586 nm (−4.2) and a two-point
  slope from 442 to 672 nm (−5.8), so the fitting recipe differs.
- **Checked:** per float, near and far are matched in θ_s (27° against 31°)
  and Argo bbp (median ratio 0.97), and are a median of 72 days apart.
- **Gas-free bands:** `fig_red_scan` continuum test (O₂, H₂O, O₄ 1 − T
  < 0.005 at the median air mass): 84 of 136 bands.
- **Open:** Q8, the conflict between this offset's Rrs-like blue–green and
  the earlier mid − low result; Q9, a flat-Δbb reference curve.

### 2026-12-15 (Offset figures prompt 3, revised: flat Δbb and both offsets)

Revised figure 3 (`fig_offset.py 3`, `figs/fig_offset_spec.png`) after the
answers to Q8 and Q9. Model: Opus 5.5.

- **Added:** the mid-swath minus low-edge offset of the oligotrophic floats
  (24) on the top panel; a flat-Δbb reference curve; and a new middle panel
  of the Δbb each offset implies at every band. New functions:
  `reference_iops`, `implied_dbb`, `flat_dbb_offset` (Gordon 1988 quadratic,
  Lee 2002 Rrs↔rrs, bb_w from `ocpy.water.scattering.bbw_from_l23`, a
  solved from the reference Rrs). The prompt 3 text now lists these
  additions.
- **Found:** the mid − low offset implies a nearly flat Δbb of
  2–3 × 10⁻⁴ m⁻¹ over 413–672 nm. The 0–20° offset implies 3.5–4 × 10⁻⁴ over
  490–586 nm but 7–10 × 10⁻⁴ in the blue. So it is a flat Δbb plus a blue
  excess, and that blue excess is what made it look Rrs-like.
- **Learned:** in the red the a solved from the observed Rrs (0.25–0.29
  m⁻¹) is below pure-water a_w (0.28–0.44). The red Rrs exceeds the
  pure-water Gordon prediction. Recorded as a caveat.
- **Figure:** top-panel legend moved to the lower left.

### 2026-12-15 (Offset figures prompt 4: additive_offset_report.md)

Wrote `papers/bbp/Analysis/additive_offset_report.md`, a stand-alone report
on prompts 1–3. Model: Opus 5.5.

- **Contents:**
  - Summary, then a table of what it changes in `red_scan_report.md`:
    - R depends on the bbp range;
    - the excess falls with λ in absolute Rrs;
    - the red offset follows `back`;
    - BRDF is disfavoured;
    - the far reference is not clean at 40–50°.
  - Sample and definitions; one section per figure with its tables.
  - The limit of the reference, with the far Δbb and its caveat.
  - Hypotheses disfavoured and open, then conclusions.
  - Placeholders for the aerosol and `l2gen` sections, then Files.

  `red_scan_report.md` is not edited.
- **Found while writing:** figure 1's k test cannot by itself separate an
  additive offset from one proportional to Rrs, because far-group Rrs scales
  as bbp^0.24–0.31. Added `r_models` and `far_rrs_scaling` to
  `fig_offset.py` (printed with figure 1). An Rrs-multiplicative model fits
  R near far worse than additive (χ² 165 against 23). Additive plus a 0.81
  scale fits best (χ² 3.4).
- **Corrected in the report:** the power-law indices from the full
  gas-free fit (mid − low −3.4 and −4.7, not −4.0 and −5.8), with a note on
  the earlier recipe.
- **Open (Q10, Q11):** draw the R(bbp) models on figure 1; defer the overall
  scale g ≈ 0.8.

### 2026-12-15 (Offset figures prompt 4, revised: Q10 and Q11)

Applied the answers to Q10 and Q11 and updated the report. Model: Opus 5.5.

- **Q10:** figure 1 (`fig_offset.py 1`, `figs/fig_offset_bbp.png`) gained a
  third column. It shows the near-group binned R with the additive,
  Rrs-multiplicative and combined models of `r_models`, each labelled with
  its parameters and χ².
- **Q11:** the overall scale g ≈ 0.8 is now under Deferred.
- **Report:**
  - The figure 1 caption describes the new panel.
  - §2 gives the Rrs-multiplicative formula and how far that curve misses.
    It notes that Δbb is 4.9 × 10⁻⁴ with g = 1 and 7.2 × 10⁻⁴ with g free,
    and quotes the first, with the second as the upper end.
  - §2, §6 and the Summary point to Deferred for g.
  - The header notes the revision.

### 2026-12-15 (Next prompt doc prompt 1: atmospheric_corrections.md)

Created `papers/bbp/prompts/atmospheric_corrections.md`, modelled on this
doc. Nothing was run. Model: Fable 5.2.

- **Moved:** prompts 5–8 (aerosol products and `l2gen`) were not executed
  here. They are prompts 1–4 of the new doc, revised to follow
  `additive_offset_report.md`. A note under each section here points to
  the new doc.
- **Added there:** a prompt 5 that fills §9 of the report; prompt 1 fills
  §8. This closes the open item from Prep prompt 1 (prompts 5–8 did not say
  to add their results to the report).
- **Carried over:** the Deferred list, plus more `l2gen` pairs and the blue
  excess of the near − far offset.
- **Open:** seven questions in the new doc's Q&A/Prep (P1–P7).
