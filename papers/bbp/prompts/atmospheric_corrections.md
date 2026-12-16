# Atmospheric corrections and the additive offset in PACE Rrs

## Goals

This prompt doc will be used to find the origin of the additive,
geometry-dependent offset in the PACE L2 Rrs.

The offset is measured in `papers/bbp/Analysis/additive_offset_report.md`.
It is largest when the sensor views near the backscatter direction, and it
does not scale with the particle load of the water.

The working hypothesis is that it comes from an additive term of the
atmospheric correction near backscatter. The aerosol step is the first
suspect.

We test this in two ways:

1. Read the aerosol products NASA retrieved, and ask whether they change
   with the sun–view geometry.
2. Run `l2gen` ourselves on one pair of matchups, reproduce the NASA L2,
   and switch one step of the correction at a time.

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in
retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Here is a tutorial for processing PACE L1B to L2 data with `l2gen`:
`https://nasa.github.io/oceandata-notebooks/notebooks/oci/oci_ocssw_l2gen.html`

Earlier work, to read before starting:

- `papers/bbp/Analysis/additive_offset_report.md`: the report on the
  additive offset. It has all the figures, tables and equations this doc
  builds on. Its §8 (aerosol products) and §9 (`l2gen`) are empty and are
  filled by this doc.
- `papers/bbp/prompts/additive_offset.md`: the prompt doc that produced it.
  This doc continues from its unexecuted prompts 5–8.
- `papers/bbp/Analysis/red_scan_report.md`: the earlier report on the scan
  dependence and the gas bands.
- `papers/bbp/prompts/scrutinize.md`, the `Atmospheric Corrections`
  sections (Q&A entries 1–2 and their logs): the `l2gen` plan and the
  install notes.

### Definitions

These follow `Analysis/py/fig_red_scan.py` and `Analysis/py/fig_offset.py`.

- `ix`, `iy`: scan line and cross-track pixel of the fitted pixel, 0-based.
  `iy` runs 0–1271.
- θ_s, θ_v: solar and sensor zenith angles at the pixel.
- `dphi`: sensor azimuth minus solar azimuth. Its sign flips between
  hemispheres; use |`dphi`| or mirror the south.
- `back`: angle between the pixel-to-sensor and pixel-to-sun directions,
  cos(back) = cosθs cosθv + sinθs sinθv cos(dphi). It is 180° minus the
  scattering angle in air; `back` = 0 is exact backscatter.
- M = 1/cosθs + 1/cosθv: the air-mass factor.
- Zones: low edge `iy` < 300, mid-swath 500–1000, high edge ≥ 1000.
- R: PACE bbp(700) / Argo bbp(700).
- **Near** and **far**: `back` < 20° and `back` > 40°.
- **Red continuum**: the mean Rrs over the 12 gas-free bands at 618, 620,
  623, 640, 663, 665, 666, 667, 668, 670, 671 and 672 nm
  (`fig_offset.red_continuum`).
- **Offset**: a difference of Rrs in sr⁻¹ between a matchup (or group) near
  backscatter and a reference far from it.
- **Implied Δbb(λ)**: the extra backscatter, at fixed absorption, that
  turns a reference Rrs spectrum into the reference plus an offset
  (`fig_offset.implied_dbb`, Gordon et al. 1988 model). A flat Δbb(λ) means
  a wavelength-independent extra backscatter explains the offset.

### What we know so far

From `additive_offset_report.md`. Section numbers refer to that report.

- **The offset is additive.** Near minus far, the red-continuum offset
  stays at 4–6 × 10⁻⁵ sr⁻¹ over a four-fold range of Argo bbp(700). An offset
  proportional to bbp is excluded (§2).
- **R depends on the bbp of the sample.** Near backscatter R falls from
  2.25 at Argo bbp(700) = 4 × 10⁻⁴ m⁻¹ to 1.11 at 2.3 × 10⁻³. It follows
  R ≈ 1 + Δbb/bbp with Δbb ≈ 5 × 10⁻⁴ m⁻¹, or 7 × 10⁻⁴ if an overall scale of
  0.81 is also fitted (§2).
- **An error proportional to Rrs does not fit** R against bbp (χ² 165
  against 23 for additive). This disfavours the BRDF normalization and any
  gain as the main cause (§2, §6).
- **The offset follows `back`, not `iy`.** At fixed `iy` it falls by a
  factor of 2–4 as `back` rises from 13° to 36°. At 20–30° it is about half
  its 10–20° value. By 30–40° the blue part is gone (§3, §4).
- **Its spectrum is steep.** A constant and λ⁻¹ are excluded, so glint,
  whitecaps and grey aerosol are excluded (§4, §6). There are two measured
  spectra:

  | λ (nm) | near − far, 34 floats (10⁻⁵ sr⁻¹) | mid-swath − low edge, 24 oligotrophic floats (10⁻⁵ sr⁻¹) |
  |---|---|---|
  | 442 | 129 | 56 |
  | 555 | 31 | 26 |
  | 620 | 16 | 10 |
  | 672 | 6.0 | 5 |
  | power-law index, 413–586 nm | −6.1 ± 0.1 | −3.4 ± 0.2 |
  | power-law index, 413–672 nm | −6.5 ± 0.1 | −4.7 ± 0.2 |

- **In backscatter terms** the mid − low offset matches a flat Δbb of
  2–3 × 10⁻⁴ m⁻¹ from 413 to 672 nm. The near − far offset matches
  3.5–4 × 10⁻⁴ over 490–586 nm, with an excess in the blue (§4).
- **The reference is not clean at `back` 40–50°.** There the far group
  still carries 14 × 10⁻⁵ sr⁻¹ at 555 nm, about half the mid-swath offset.
  Beyond 50° it is clean (§5).
- **Narrow gas-band residuals** (O₂-γ at 627 nm, H₂O, O₂-B at 687 nm) sit
  on top of the smooth offset. They are set aside (see Deferred).
- **NASA's V3.1 release notes** say a change to the humidity used for
  aerosol-model selection was made "to reduce special artifacts in the Rrs
  retrievals near the backscattering direction (170-180deg scattering
  angle)". Our data are V3.2.
- **Polarization looks too small**: the prelaunch OCI sensitivity is
  usually 0.1–0.2 % (McIntire et al. 2024, from the literature search).

**What an explanation must reproduce.** A step of the correction explains
the offset only if switching it changes Rrs by all of the following:

1. An additive amount, not a fraction of Rrs.
2. About 26–56 × 10⁻⁵ sr⁻¹ at 442–555 nm and 5–10 × 10⁻⁵ in the red.
3. A steep fall with wavelength (index −3.4 or steeper).
4. Larger at `back` < 20° than beyond 50°.

### `l2gen` on this Mac

From `scrutinize.md`. No `l2gen` run has been made yet.

- **Install:** OCSSW tag V2026.4 in `$OS_COLOR/ocssw`;
  `l2gen --version` gives `msl12 10.3.0-V2026.4`.
- **Environment:** `source papers/bbp/ocssw_env.sh` in bash or zsh. It sets
  `OCSSWROOT` and a library path that stands in for XQuartz. (The comment
  at the top of that file gives the old path `papers/bbp/py/`.)
- **Workflow from the tutorial:**
  `getanc --use_filename <L1B> --ofile l2gen.anc`, then
  `l2gen par=l2gen.par par=l2gen.anc`.
- **OCI defaults** (as read from the tutorial; check them against
  `$OS_COLOR/ocssw/share/oci/msl12_defaults.par`): suite `OC`,
  `aer_opt=-18`, `brdf_opt=7`, `gas_opt=495`, `glint_opt=3`.
- **`update_luts oci`** needs the `ocean14` python first on the path.
- **The L1B file holds TOA reflectance** (`rhot_blue`, `rhot_red`,
  `rhot_SWIR`), not radiance. `l2gen` converts with
  Lt = rhot · F0 · cos(θ_s) / d² / π / 10.
- **Runtime** for a full granule is about 20–50 minutes by the tutorial's
  rate. A subset is much faster.
- **Helpers in `pab`:** `pab.pace.l1b.l1b_source_for_aop` gives the L1B URL
  for an L2 AOP granule. `pab.pace.cloud.download_granule` downloads it.
  `pab.pace.cloud.open_s3` is written for in-region S3 access and may not
  work from this Mac.

### Data already on disk

- `$PAB_DATA_DIR/v2/pab.db` (read-only) and the chains in `v2/fit_chains`.
  `granules.data_url` holds the https URL of each L2 AOP granule.
- The per-matchup table and observed spectra:
  `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and
  `red_scan_v2.1_620-680_spectra.npz`. Load them with
  `fig_offset.load_table()`: 2,730 matchups, 577 floats, 136 bands, with
  the red continuum and the near/far label added.
- The gas table `$OS_COLOR/ocssw/share/oci/oci_gas_transmittance_v4.3.nc`
  and the OCI defaults `$OS_COLOR/ocssw/share/oci/msl12_defaults.par`.
- One L1B granule from earlier work, not used here:
  `$PAB_DATA_DIR/scrutinize/5906209_224/l1b/`.

## Code

- Use Python
- Use matplotlib and/or seaborn
- Have a main() function in the script that calls the other functions.
- Put imports at the top of the script.
- Document the code using docstrings and inline comments.
- Reuse existing code where possible. In particular reuse
  `papers/bbp/Analysis/py/fig_offset.py` (`load_table`, `group_of`,
  `red_continuum`, `float_offsets`, `implied_dbb`, `power_law`, `gas_free`)
  and `papers/bbp/Analysis/py/fig_red_scan.py` (`zone_of`, `view_angles`,
  `air_mass`, `binned_boot`, `_gapped`).
- Follow the approach in `talks/AWOC2026/fig_argo.py` for how to call the function from main.
- Have any figures generated be placed in the `figs/` folder.
- Put new analysis modules in `papers/bbp/Analysis/py/`. Use one new
  module, `fig_atmcorr.py`, for the figures of this doc.
- Cache anything slow to build under `$PAB_DATA_DIR/scrutinize/`. Do not
  write to `pab.db`.
- Keep `l2gen` inputs, par files and outputs under
  `$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/`. Keep each par file, so a run
  can be repeated.

If you need to run python, use the `ocean14` conda environment.

## Matchup Sample

We are going to restrict the sample of matchups to those with dt <= 3hr
and dx < 3km.  We will also drop any flagged pixels.
We will also ignore float `wmo = 5907147`.

Use **all Argo bbp(700) values** unless a prompt says otherwise.

## Prompts

### Prep

1. Thanks for this prompt doc.  I have read it and I have answered the
questions posed in the Q&A/Prep section.  Please read my responses and
modify the prompts as needed.
Use Fable.  Log your work.

### Aerosol products

1. Do the aerosol products retrieved by NASA change with `back`? Over the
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
     every matchup of the 34 floats that have at least 3 near and 3 far,
     then a random draw from the rest, balanced between `back` < 20°,
     20–50° and > 50°. Cache the table under `$PAB_DATA_DIR/scrutinize/`.
   - **Figure, `figs/fig_atmcorr_aerosol.png`:** `aot_865` and `angstrom`
     against `back`, with binned medians per zone. Use `back` bins of 10°
     over the full range, not only near and far, because the far group is
     not clean at 40–50°. Add the per-float differences, near minus
     `back` > 50°, and also near minus `back` > 40° for comparison with
     the report.
   - **Control for the sun and the air mass.** The true aerosol can vary
     with latitude and season, which also set θ_s. Repeat the binned
     medians within θ_s bins of 0–30, 30–45 and ≥ 45°, and say whether a
     trend with `back` survives at fixed θ_s.
   - **Per-matchup offset.** For floats with at least 3 matchups at
     `back` > 50°, define each matchup's offset as its Rrs(555) and red
     continuum minus the float's median at `back` > 50°. Report whether
     that offset correlates with `aot_865` or `angstrom`, and whether the
     correlation survives when `back` is held fixed (partial correlation,
     or within `back` bins).
   - **State the sign that would explain the offset.** An Rrs that is too
     high means too little aerosol radiance was removed. Because the offset
     rises steeply to the blue, the more likely fault is the spectral slope
     of the aerosol (too low an Ångström exponent near backscatter), not
     its amount at 865 nm. Say whether the data show that sign. Do not
     claim a cause from a correlation.
   - **Write the result** into §8 of `additive_offset_report.md`, with the
     figure and its key numbers.

   Use Opus 5.5. Log your work

### l2gen

2. Get `l2gen` running on the first pair and reproduce the NASA L2. The
pair is float 3902641 cycles 33 (mid-swath, `iy` 779, `back` 6°, R = 3.63)
and 32 (low edge, `iy` 236, `back` 46°, R = 0.92), one day apart with Argo
bbp(700) equal to 5 %. Their L2 granules are
`PACE_OCI.20250622T112257.L2.OC_AOP.V3_2.nc` and
`PACE_OCI.20250621T104744.L2.OC_AOP.V3_2.nc`.

   - Read the "`l2gen` on this Mac" section above and the
     `Atmospheric Corrections` sections of `scrutinize.md` first.
   - Download the L1B granule and the NASA L2 for each cycle into
     `$PAB_DATA_DIR/scrutinize/3902641_33/` and `.../3902641_32/`. Fetch
     the ancillary files with `getanc`.
   - Run `l2gen` with the OCI defaults on a subset of about 100 × 100
     pixels around the fitted pixel.
   - **Check:** Rrs(λ) at the fitted pixel against the NASA L2, band by
     band. Report the largest difference. Do not go on until it reproduces
     to within the L2 quantization (2 × 10⁻⁶ sr⁻¹), or you can say why not.
   - **If it does not reproduce exactly:** our OCSSW is V2026.4 and the
     NASA L2 is processing version V3.2, so the code, tables or ancillary
     data may differ. Report the difference spectrum and compare it with
     the pair's own offset (next bullet). Then stop for my decision.
   - **Measure the pair's own offset** from the NASA L2 spectra already in
     the cache: Rrs(cycle 33) − Rrs(cycle 32) at every band, its power-law
     index over the gas-free bands, and its implied Δbb(λ)
     (`fig_offset.implied_dbb`, with cycle 32 as the reference). Compare
     them with the two sample spectra in "What we know so far". This pair's
     difference, not the sample median, is what prompts 3 and 4 must
     explain.
   - **Note one limit of the pair:** cycle 32 sits at `back` 46°, inside
     the 40–50° range where the far group still carries part of the
     offset. The pair's difference may therefore understate the full
     offset.
   - This may take more than one session. Write the problems you hit, and
     the commands that worked, in Q&A/l2gen.

   Use Opus 5.5. Log your work

3. Rerun the baseline of prompt 2 with the intermediate products written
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
   - **Figure, `figs/fig_atmcorr_budget_3902641.png`:** for each cycle, the
     spectra of each term at the fitted pixel, expressed in the same
     reflectance units as Rrs so they can be compared with the pair's
     offset from prompt 2. State the conversion used, and check it by
     rebuilding Rrs from the terms.
   - **Second panel: the difference between the cycles.** For each term,
     cycle 33 minus cycle 32 in Rrs units, with the pair's Rrs offset
     overplotted. A term can only be the cause if its error could have the
     offset's size and spectral shape.
   - **Report:**
     - each term as a fraction of the TOA signal at 442, 555 and 670 nm for
       both cycles;
     - the aerosol models, mixing ratio, humidity, `aot` and `angstrom`
       chosen for each cycle;
     - by how many percent each atmospheric term would have to be wrong to
       produce the pair's offset, at 442, 555 and 670 nm. A term that needs
       the same percentage at all three bands is a better candidate than
       one that needs very different percentages;
     - the power-law index of each term over 413–586 nm, beside the
       offset's;
     - the BRDF factor of each cycle. The report disfavours a
       multiplicative cause, so say how large the BRDF factor's difference
       is as a fraction of Rrs, and whether it could matter at all.

   Use Opus 5.5. Log your work

4. Draft, to be revised after prompt 3: switch one thing at a time and
see which removes the difference between cycles 33 and 32.

   - **Aerosol first:**
     - fix the aerosol model pair and mixing ratio to those chosen for the
       other cycle;
     - then change the humidity used for model selection back to the
       near-surface value, if this version exposes that (the V3.1 change);
     - then a fixed, simple aerosol (one model, fixed `aot`), to see how
       much of the offset any aerosol choice can move.
   - **Then** `pol_opt = 0`.
   - **Then** `brdf_opt = 0`. The report disfavours the BRDF normalization,
     so this is a control. State beforehand what it should do (a change
     proportional to Rrs), and say whether it did.
   - **For each run report:**
     - Rrs(λ) at the fitted pixel for both cycles;
     - the change in their difference, in sr⁻¹ and as a fraction of the
       pair's offset, at 442, 555, 620 and 672 nm;
     - the implied Δbb(λ) of what remains;
     - which of the four requirements in "What an explanation must
       reproduce" the switch meets.
   - **Figure, `figs/fig_atmcorr_switches_3902641.png`:** the pair's offset
     spectrum for the baseline and for each switch.
   - Do not claim a cause from one pair. Say what the next pair should be.

   Use Opus 5.5. Log your work

### Report

5. Fill §9 of `additive_offset_report.md` with the results of prompts 2–4.

   - Add the budget and switches figures with their key numbers and the
     conversion to Rrs units.
   - Revise the Summary, §6 (hypotheses) and §7 (conclusions) so they say
     which steps of the correction were tested, what each did, and what
     remains open.
   - Keep §1–§5 as they are. Note the date of the revision at the top.

   Use Opus 5.5. Log your work

### Deferred

Carried over from `additive_offset.md`. No prompts yet.

- **More `l2gen` pairs.** The other day-apart pairs of float 3902641 from
  `red_scan_report.md` §7: cycles 41/40 (R 2.60 / 0.62), 16/15 (2.67 /
  0.96), and the control 44/43 (1.57 / 1.05). Also a pair whose reference
  sits at `back` > 50°.
- **`l2gen` on 1902602/95,** the low-sun case.
- **Box time series:** L2 Rrs at fixed sites over every overpass, box
  median and nearest pixel. Box A at the float 3902641 site (42.0° N,
  17.9° E); box B at the float 3902342 site (22.3° N, 176.9° W).
- **Gas corrections:** `l2gen` with `oxaband_opt` and `gas_opt` varied at
  low and high air mass.
- **Fit-side tests:** a fit with bbp tied to Argo, and a free
  `beta_tilde_pi` (the particulate phase function at 180°).
- **The blue excess of the near − far offset** (report §4): its implied Δbb
  is 7–10 × 10⁻⁴ m⁻¹ below 450 nm against 3.5–4 × 10⁻⁴ in the green. It may
  be sampling and season, or a second spectral term.
- **The low-bbp excess that does not depend on `back`** (report §5): at
  Argo bbp(700) 3–4.5 × 10⁻⁴ m⁻¹, R far is 1.5–2.0 at every `back` from 40°
  to 80°. Candidate causes, none tested: the Argo dark offset, the BING
  prior on bbp, Rrs quantization in very clear water.
- **An overall bbp scale of about 0.8** (report §2): the near-group R(bbp)
  is best fitted by an additive Δbb plus a factor g = 0.81 ± 0.04 on Rrs.
  Candidate causes, none tested: BING's bbp scale, the Argo bbp
  calibration, the bbp spectral extrapolation to 700 nm.

## Q&A

### Prep

#### 1. Lingering questions before the first prompts (2026-12-15)

The doc and the five draft prompts above are mine to revise. Nothing has
been run for this doc. I carried prompts 5–8 of `additive_offset.md` over
as prompts 1–4 and changed them where the report called for it. These are
the choices you may want to change:

- P1. **Who runs the prompts.** I kept "Use Opus 5.5" on each, as you
  answered in `additive_offset.md`. Change it where you want Fable.
- P2. **The reference in the aerosol prompt.** The report found the far
  group is not clean at `back` 40–50°. So prompt 1 bins over the full
  range of `back` and takes its per-float differences against
  `back` > 50°, with > 40° shown for comparison. You chose > 40° for
  figure 3 to keep more floats. Is > 50° acceptable here, where the
  per-float differences are one panel of several?
- P3. **If `l2gen` does not reproduce the NASA L2 exactly.** Our OCSSW is
  V2026.4 and the L2 files are V3.2. I wrote prompt 2 to report the
  difference and stop for your decision. Would you set an acceptance level
  now? I would accept a difference below 10 % of the pair's offset at every
  band, provided it is smooth in wavelength.
- P4. **The BRDF switch.** The report disfavours a multiplicative cause.
  I kept `brdf_opt = 0` in prompt 4 as a control, run last, because it is
  cheap and tests the report's conclusion directly. Keep it, or drop it?
- P5. **One pair or more.** Prompts 2–4 use only cycles 33 and 32. Cycle
  32 sits at `back` 46°, where the reference is not clean. The other
  pairs are under Deferred. Do you want a second pair in prompt 4 from the
  start, for example 41/40, at the cost of two more L1B downloads
  (about 1.9 GB each)?
- P6. **Where the results go.** Prompts 1 and 5 fill §8 and §9 of
  `additive_offset_report.md`, which were left empty for this. The
  alternative is a new report for this doc. Which do you prefer?
- P7. **New file names.** I named the module `fig_atmcorr.py` and the
  figures `fig_atmcorr_aerosol.png`, `fig_atmcorr_budget_3902641.png` and
  `fig_atmcorr_switches_3902641.png`. The old prompts had
  `fig_offset_aerosol.png` and `fig_l2gen_3902641_budget.png`. Say so if
  you prefer the old names or adding to `fig_offset.py`.

### Aerosol products

### l2gen

### Report

## Logs

### 2026-12-15 (Doc created from additive_offset.md, Next prompt doc prompt 1)

Created this prompt doc, modelled on `additive_offset.md`. Nothing was run.
Model: Fable 5.2.

- **Sections:** Goals, Context (definitions, what we know so far, `l2gen`
  on this Mac, data on disk), Code, Matchup Sample, five draft prompts, a
  Deferred list and seven questions in Q&A/Prep (P1–P7).
- **Carried over:** prompts 5–8 of `additive_offset.md` as prompts 1–4 here,
  and its Deferred list.
- **Changed because of the report:**
  - **Prompt 1 (aerosol):**
    - bins over the full range of `back`, with `back` > 50° as the
      reference;
    - a control at fixed θ_s;
    - a per-matchup offset;
    - the sign that would explain the offset.
  - **Prompt 2:**
    - measures the pair's own offset and its implied Δbb;
    - says what to do if V2026.4 does not reproduce V3.2;
    - notes that cycle 32 sits at `back` 46°.
  - **Prompt 3:**
    - compares each term with the pair's offset, not the old sample value
      of 56 × 10⁻⁵ sr⁻¹;
    - adds a panel of differences between the cycles and a spectral-shape
      test.
  - **Prompt 4:**
    - adds a fixed-aerosol run;
    - treats `brdf_opt = 0` as a control;
    - reports each run against the four requirements listed in Context.
  - **Prompt 5 (new):** fills §9 of the report.
  - **Deferred:** added more `l2gen` pairs and the blue excess.
- **Checked:**
  - `papers/bbp/ocssw_env.sh` exists; the comment inside it gives an old
    path.
  - `pab.pace.l1b.l1b_source_for_aop`, `pab.pace.cloud.download_granule`
    and `open_s3` exist.
  - The `fig_offset.py` functions named in Code exist.
- **Not verified:** the `l2gen` product names in prompt 3 (from memory),
  the OCI default options (from the tutorial notes in `scrutinize.md`), and
  which variables besides Rrs the L2 AOP files hold.
