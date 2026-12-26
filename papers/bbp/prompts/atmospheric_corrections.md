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
2. Run `l2gen` ourselves on two or three pairs of matchups, reproduce the
   NASA L2, and switch one step of the correction at a time.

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
  builds on. The results of this doc do not go into it. They go into a
  new report, `papers/bbp/Analysis/atmospheric_corrections_report.md`
  (Q&A/Prep P6).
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
modify the prompts as needed. Also,
please split the "Aerosol products" prompt into a series of short prompts.
I will then execute them one by one.
Use Fable.  Log your work.

### Aerosol products

Prompts 1–6 answer one question: do the aerosol products retrieved by NASA
change with `back`? Over the open ocean the true aerosol should not know
where the sensor is.

The code for these prompts goes in `Analysis/py/fig_atmcorr.py`. The
results go in the new report,
`papers/bbp/Analysis/atmospheric_corrections_report.md` (prompt 6).

1. Inventory one L2 AOP granule, before any bulk read.

   - Open one L2 AOP granule of the sample. Its URL is `granules.data_url`
     in `pab.db`.
   - List the variables it holds besides Rrs. I expect `aot_865` and
     `angstrom`; say what else is there (for example `avw`, `nflh`,
     `chlor_a`, wind or humidity).
   - This Mac is outside the AWS region, so `pab.pace.cloud.open_s3` may
     not apply. Try a lazy remote read through `earthaccess` and time
     reading one pixel.
   - Report the variables, the time per granule and the bytes transferred
     in Q&A/Aerosol products. Estimate the time for 300 and for all 2,730
     matchups.
   - Do not extract anything else. I will answer before prompt 2.

   Use Opus 5.5. Log your work

2. Extract the aerosol variables at the fitted pixel for a subset of
matchups. Read my answers to prompt 1 in Q&A/Aerosol products first.
Modify this prompt as needed.

   - **Variables:** `aot_865`, `angstrom` and whatever else prompt 1 found
     and I asked for.
   - **Pixel:** the fitted pixel (`ix`, `iy`) of each matchup.
   - **Subset, a few hundred matchups:** every matchup of the 34 floats
     that have at least 3 near and 3 far. Then a random draw from the
     rest, balanced between `back` < 20°, 20–50° and > 50°. Fix the random
     seed.
   - **Cache** the table under `$PAB_DATA_DIR/scrutinize/`, keyed by
     `matchup_id`, so a later run can add matchups without re-reading.
   - **Report** the number of matchups and floats per `back` group, and
     how many pixels have no aerosol retrieval.

   Use Opus 5.5. Log your work

3. Plot the aerosol products against `back`.

   - **Sample:** every matchup of the sample, from the cache of prompt 2
     extended to all 2,730 (Q&A/Aerosol products A6). Check first that
     the cache holds them all and say how many failed.
   - **Figure, `figs/fig_atmcorr_aerosol.png`:** `aot_865` and `angstrom`
     against `back`, with binned medians per zone.
   - **Bins:** 10° in `back` over the full range, not only near and far,
     because the far group is not clean at 40–50°.
   - **Per-float differences:** near minus `back` > 50°. This is the
     reference for this doc (Q&A/Prep P2). Also show near minus
     `back` > 40°, for comparison with the report.
   - **Split by ABSAER** (Q&A/Aerosol products A5). Repeat the binned
     medians for the matchups with and without the ABSAER flag, and give
     the fraction with ABSAER in each `back` bin. Say whether a trend with
     `back` remains without ABSAER.
   - **Report** the binned medians with their bootstrap errors, the median
     per-float differences, and the number of floats in each.

   Use Opus 5.5. Log your work

4. Control for the sun and the air mass. The true aerosol can vary with
latitude and season, which also set θ_s.

   - Repeat the binned medians of prompt 3 within θ_s bins of 0–30, 30–45
     and ≥ 45°, plus ≥ 60° (Q&A/Aerosol products A8).
   - Add this as a second figure, `figs/fig_atmcorr_aerosol_thetas.png`.
   - Say whether a trend with `back` survives at fixed θ_s, for `aot_865`
     and for `angstrom`.

   Use Opus 5.5. Log your work

5. Does the Rrs offset of a matchup follow its aerosol products?

   - **Sample:** floats with at least 3 matchups at `back` > 50°.
   - **Per-matchup offset:** the matchup's Rrs(555) and red continuum,
     minus the float's median of each at `back` > 50°.
   - **Report** whether the offset correlates with `aot_865` or
     `angstrom`.
   - **Then hold `back` fixed** (a partial correlation, or within `back`
     bins) and say whether the correlation survives.
   - **Drop the ABSAER matchups** (Q&A/Aerosol products A5) and repeat.
     Also report the median offset near backscatter with and without
     them, to see how much of the offset sits in the ABSAER pixels.
   - **The α floor** (Q&A/Aerosol products A7). Compare the Rrs offset
     of the near matchups at the floor of the aerosol models
     (`angstrom` ≤ −0.15; 28 matchups at `back` < 20°) with that of the
     other near matchups.
   - Add a figure only if it shows something the numbers do not:
     `figs/fig_atmcorr_aerosol_offset.png`.

   Use Opus 5.5. Log your work

6. State the sign, and write up prompts 1–5.

   - **The sign that would explain the offset.** An Rrs that is too high
     means too little aerosol radiance was removed. Because the offset
     rises steeply to the blue, the more likely fault is the spectral slope
     of the aerosol (too low an Ångström exponent near backscatter), not
     its amount at 865 nm. Say whether the data show that sign. Do not
     claim a cause from a correlation.
   - **Start the new report,**
     `papers/bbp/Analysis/atmospheric_corrections_report.md`. Follow the
     layout of `additive_offset_report.md`: a header with the date, a
     Summary, numbered sections and a Files table.
   - **Write its "Aerosol products" section** with the figures of prompts
     3–5 and their key numbers.
   - Leave a placeholder for the `l2gen` sections (prompt 16).

   Use Opus 5.5. Log your work

### l2gen

7. Get `l2gen` running on the first pair and reproduce the NASA L2. The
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
   - **Measure the pair's own offset** from the NASA L2 spectra already in
     the cache: Rrs(cycle 33) − Rrs(cycle 32) at every band, its power-law
     index over the gas-free bands, and its implied Δbb(λ)
     (`fig_offset.implied_dbb`, with cycle 32 as the reference). Compare
     them with the two sample spectra in "What we know so far". This pair's
     difference, not the sample median, is what prompts 8, 10 and 12 must
     explain.
   - **Check:** Rrs(λ) at the fitted pixel against the NASA L2, band by
     band, for both cycles. Report the largest difference.
   - **Acceptance (Q&A/Prep P3).** Our OCSSW is V2026.4 and the NASA L2 is
     processing version V3.2, so the code, tables or ancillary data may
     differ.
     - If the run reproduces the L2 to within its quantization
       (2 × 10⁻⁶ sr⁻¹), go on.
     - If not, accept it when the difference is below 10 % of the pair's
       offset at every band and smooth in wavelength. Report the difference
       spectrum beside the pair's offset, and go on.
     - Otherwise report the difference spectrum, say what you think
       differs, and stop for my decision.
   - **Note one limit of the pair:** cycle 32 sits at `back` 46°, inside
     the 40–50° range where the far group still carries part of the
     offset. The pair's difference may therefore understate the full
     offset. The second pair (prompt 9) has its reference at 55°.
   - This may take more than one session. Write the problems you hit, and
     the commands that worked, in Q&A/l2gen.

   Use Opus 5.5. Log your work

8. Rerun the baseline of prompt 7 with the intermediate products written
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
     offset from prompt 7. State the conversion used, and check it by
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
   - Write the code so the pair is an argument. Prompt 9 reuses it.

   Use Opus 5.5. Log your work

9. Repeat prompts 7 and 8 for a second pair (Q&A/Prep P5). The pair is
float 3902641 cycles 41 (mid-swath, `ix` 1316, `iy` 557, `back` 18°,
R = 2.60) and 40 (low edge, `ix` 1473, `iy` 131, `back` 55°, R = 0.62),
one day apart with Argo bbp(700) equal to 1 %. Their L2 granules are
`PACE_OCI.20250630T110938.L2.OC_AOP.V3_2.nc` and
`PACE_OCI.20250629T103426.L2.OC_AOP.V3_2.nc`.

   - Download, run and check as in prompt 7, into
     `$PAB_DATA_DIR/scrutinize/3902641_41/` and `.../3902641_40/`. The two
     L1B granules are about 1.9 GB each. Use the same acceptance rule.
   - Measure this pair's own offset, its power-law index and its implied
     Δbb(λ), with cycle 40 as the reference.
   - Make the budget figure of prompt 8 for this pair,
     `figs/fig_atmcorr_budget_3902641_41_40.png`, and the same report
     items.
   - **Compare the two pairs.** This pair's reference is clean
     (`back` 55°), but its near cycle sits at `back` 18°, where the offset
     is weaker than at 6°. Say whether the two offsets differ in size and
     shape as "What we know so far" predicts.
   - Say which terms of the budget differ between the cycles in both
     pairs, and which in only one.

   Use Opus 5.5. Log your work

10. Rayleigh test (Q&A/l2gen L3): does a larger Rayleigh term in the near
cycle remove the pair's offset? Prompt 8 found that the offset of pair
33/32 equals about +4 % of the near cycle's Lr, or −3 % of its Lt′, at
every band. Changing the surface pressure changes the Rayleigh optical
depth, so it changes Lr and nothing else directly.

   - **Find the pressure** l2gen used at each fitted pixel: write the
     `pressure` product (check the name in `product.xml`) in a run with
     the baseline par file.
   - **Runs**, for the near cycle of each pair (33 and 41), with
     `pressure=` set to that value times (1 + f):
     - f chosen so that Lr at 442 nm rises by the percentage prompt 8
       found for that pair (start from f = that percentage; Lr is not
       exactly proportional to pressure, so check the Lr change you got);
     - f = half of that, to see whether the response is linear.
     - `pressure=` sets one value for the whole box, which is fine for the
       fitted pixel.
     - As a control, apply the first f to the far cycle (32 and 40) too.
       It should change that cycle's Rrs by about the same amount, so the
       pair's difference should not close that way.
   - **Expect the change to spread.** A larger Lr also changes the
     aerosol retrieved in the NIR, and with it La in the visible. Keep the
     budget products of prompt 8 in these runs (`l2gen_budget.py`, with
     the run as an argument) and report the change of each term.
   - **Report for each run and pair:**
     - the change in Rrs of the near cycle, and the fraction of the pair's
       offset it removes, at 442, 555, 620 and 672 nm;
     - whether what remains is flat, smaller, or of the other sign;
     - the change in Lr, La, `aot_865`, `angstrom` and the aerosol models.
   - **Figure, `figs/fig_atmcorr_rayleigh_3902641.png`:** one panel per
     pair, with the offset, the change each run makes, and what remains.
   - **Be clear about what this does and does not show.**
     - A real Rayleigh error near backscatter would depend on the
       scattering angle, not on the pressure. The pressure is only a way
       to change Lr by a known amount.
     - If the offset closes, that shows a Lr error of that size would
       explain it. It does not show that Lr is wrong.
     - A ~3 % error in Lt′ (the radiance itself) would close it equally
       well. Prompt 11 tests that alternative.

   Use Opus 5.5. Log your work

11. A pair at the same scan position (Q&A/l2gen L3). In both pairs so far
the near cycle is mid-swath and the far cycle is at the low edge, so
`back` and scan position change together. Find a pair in which only
`back` changes.

   - **Search the matchup table** (the sample of this doc: dt ≤ 3 h,
     dx < 3 km, no flagged pixels, float 5907147 ignored) for two
     matchups of one float with:
     - `back` < 20° for one and > 50° for the other;
     - fitted pixel columns (`iy`) within about 50 pixels of each other;
     - Argo bbp(700) within 10 %;
     - as few days apart as possible. A week or more is acceptable if
       bbp(700) and the Argo chlorophyll agree.
     - The tilt change of PACE (which side of the sub-solar point it
       looks at) and the season both change `back` at a fixed scan
       position, so such pairs may exist. Say if none do.
   - **Report the candidates** in a table: float, cycles, dates, `ix`,
     `iy`, `back`, θ_s, θ_v, R, Argo bbp(700), days apart, and the NASA
     Rrs offset at 442, 555 and 672 nm. Recommend one, and say why.
   - **Ancillary files.** The MERRA-2 files must be fetched on the CA
     workstation. Download the NASA L2 of the recommended pair, read its
     ancillary list, fetch the CMC files from PO.DAAC, add the MERRA-2
     names to `fetch_anc.sh`, then **stop and ask me to fetch them**.
   - **Then, once the files are in `anc_files/`,** repeat prompts 7 and 8
     for this pair: the baseline and its check, its offset and index, and
     the budget figure `figs/fig_atmcorr_budget_<wmo>_<near>_<far>.png`.
   - **Compare all three pairs.**
     - If this pair shows the same offset (size against `back`, and
       shape), scan position is not the cause.
     - If its offset is much smaller or gone, scan position (or the
       radiance at that position) is the stronger candidate.
     - Say whether its budget again points to Lr or Lt′.

   Use Opus 5.5. Log your work

12. Draft, to be revised after prompts 8–11: switch one thing at a time
and see which removes the difference between the mid-swath and the edge
cycle. Run every switch on both pairs (33/32 and 41/40), and on the pair
of prompt 11 if there is one.

   - **First, the visible-only Lr check (Q&A/l2gen L4):** raise the near
     cycle's pressure by prompt 10's f, and hold the aerosol at that
     cycle's baseline retrieval (models, mixing ratio and `aot`). This
     stands in for an Lr error confined to the visible. Prompt 8's
     arithmetic says it should close the offset at every band; say whether
     it does, and so whether the budget arithmetic matches the full chain.
   - **Aerosol next:**
     - fix the aerosol model pair and mixing ratio to those chosen for the
       other cycle of the pair;
     - then change the humidity used for model selection back to the
       near-surface value, if this version exposes that (the V3.1 change);
     - then a fixed, simple aerosol (one model, fixed `aot`), to see how
       much of the offset any aerosol choice can move.
     - then `absaer_opt = 0`, which turns off the absorbing-aerosol test
       (Q&A/Aerosol products A9). Both cycles of pair 33/32 carry the
       ABSAER flag at the fitted pixel; neither cycle of pair 41/40 does.
       So pair 41/40 is a control: the switch should change little there.
   - **Then** `pol_opt = 0`.
   - **Then** `brdf_opt = 0`. The report disfavours the BRDF normalization,
     so this is a control. State beforehand what it should do (a change
     proportional to Rrs), and say whether it did. We may try other BRDF
     models later (Q&A/Prep P4), so keep the BRDF option an argument.
   - **For each run and each pair report:**
     - Rrs(λ) at the fitted pixel for both cycles;
     - the change in their difference, in sr⁻¹ and as a fraction of the
       pair's offset, at 442, 555, 620 and 672 nm;
     - the implied Δbb(λ) of what remains;
     - which of the four requirements in "What an explanation must
       reproduce" the switch meets.
   - **Figure, `figs/fig_atmcorr_switches_3902641.png`:** one panel per
     pair, with the pair's offset spectrum for the baseline and for each
     switch.
   - Say whether each switch acts the same way on both pairs.
   - Do not claim a cause from two pairs of one float. Say what the next
     pair should be.

   Use Opus 5.5. Log your work

### l2gen on the CA workstation (Q&A/l2gen L10)

Prompts 13–15 run on the CA workstation, which can reach
oceandata.sci.gsfc.nasa.gov. Before the first of them, check the setup and
say what had to change:

- **Code:** the user brings the repository up to date with git. The
  modules are `papers/bbp/Analysis/py/l2gen_run.py`, `l2gen_budget.py`,
  `l2gen_rayleigh.py`, `l2gen_samescan.py`, `l2gen_switches.py` and
  `fetch_anc.sh`.
- **OCSSW:** `l2gen --version` must give `msl12 10.3.0-V2026.4`, the
  version used on the laptop. If it differs, say so and stop: the
  baselines would not be comparable. `papers/bbp/ocssw_env.sh` holds
  laptop paths; adapt it (or `OCSSWROOT`) for the workstation, and say
  how.
- **Python:** the `ocean14` environment, or the nearest one on the
  workstation; say which.
- **Data:** `$PAB_DATA_DIR/v2/pab.db` (read-only) and the cached table
  `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` with its
  `_spectra.npz` must exist. If they do not, stop and ask the user to
  copy them from the laptop. The per-matchup folders of the four pairs
  already run (3902641/33, 32, 41, 40; 1902605/309, 221; 5905505/206,
  236) need not be there; re-create those you need with
  `l2gen_run.py download`.
- **Ancillary files:** NASA's own files, as before. Add the names to
  `fetch_anc.sh`, run it with `$PAB_DATA_DIR/scrutinize/anc_files` as the
  output folder, fetch the CMC files with `l2gen_run.py cmc`, then
  `l2gen_run.py nasaanc`. Every new baseline must reproduce the NASA L2
  (prompt 7's check) before anything else is run on it.
- **At the end of each prompt** list the files the user should copy back
  to the laptop (caches and reports under `scrutinize/`); figures and
  modules travel with git.

13. The classic aerosol tables (Q&A/l2gen entry 8). On the laptop only the
principal-component aerosol tables are installed for OCI, so every
fixed-aerosol mode of l2gen (`aer_opt` −2, −5, −8, a fixed model)
segfaults on the first scan.

   - **Find out** whether NASA serves the classic (phase-function and
     transmittance) aerosol tables for OCI for this OCSSW version: in the
     OCSSW installer or `update_luts`, the OCSSW source tree, or
     oceandata. Say where they are, or that they do not exist.
   - **If they exist,** install them in a separate folder (do not replace
     the installed tables) and point `aermodfile` at them only in the runs
     that need them.
   - **Check first** that `aer_opt=-5` with a cycle's own retrieved models
     and ratio (`aermodmin`/`aermodmax` are 1-based, the products 0-based;
     read the ratio raw, since values of −0.1 to 1.2 are masked by the
     file's 0–1 valid range) comes close to that cycle's baseline. Say how
     close, for each cycle of the four pairs. Use `proc_uncertainty=0`.
   - **Then run the aerosol switches as the prompt 12 draft intended,** on
     all four pairs, and add them to `l2gen_switches.py`:
     - the near cycle with the far cycle's model pair and ratio, and the
       reverse (`aer_opt=-5`);
     - a fixed `aot` (`aer_opt=-8`, `taua` at all 286 bands): each cycle
       with its own baseline `aot`, then both cycles with the far cycle's
       `aot`;
     - the visible-only Lr check done with the pressure instead of the
       gains: the near cycle's pressure raised by f, and its aerosol held
       with `aer_opt=-8` at its own `aot`. Compare with the gain version.
   - Report as in prompt 12 (fraction of the offset removed at 442, 555,
     620 and 672 nm, implied Δbb of the remainder, the four requirements),
     and redo `figs/fig_atmcorr_switches.png`.
   - If the tables do not exist, say so, keep the substitutes of prompt
     12, and go on to prompt 14.

   Use Opus 5.5. Log your work

14. A pair whose near cycle is humid (Q&A/l2gen entry 8, next pair 1). The
pair without an offset, 5905505/206–236, is the only near cycle so far with
RH ≥ 80 % (r90 models). Find out whether that goes with humid scenes, with
the region, or is a one-off.

   - **Search the matchup table** (this doc's sample) for near/far pairs of
     one float: `back` < 20° and > 40° (prefer > 50°), Argo bbp(700) within
     10–20 %, Argo chlorophyll within about 25 %, as few days apart as
     possible. Exclude the four pairs already run.
   - **Find the humidity of the near cycle.** RH is not in the matchup
     table or the L2 AOP files. For the best 10–20 candidates, read the
     `anc_profile` names from the NASA L2's input parameters
     (`l2gen_run.py ancnames`), fetch those MERRA-2 PROFILE files, and
     interpolate the RH at 925 hPa (the level l2gen uses since V3.1) to
     the fitted pixel and the overpass time. Also give the near-surface RH
     from the MET file (from T10M, QV10M and PS, as l2gen does).
   - **Report the candidates** in a table: float, cycles, dates, `ix`,
     `iy`, `back`, θ_s, θ_v, R, Argo bbp(700) and chlorophyll, days apart,
     RH (925 hPa and near-surface) of both cycles, and the NASA Rrs offset
     at 442, 555 and 672 nm. Recommend one pair with near-cycle RH ≥ 80 %
     from a region other than the Tasman Sea, and say why. If the table
     allows, also name a humid pair *with* an offset and one without.
   - **Then for the recommended pair:** prompt 7 (baseline and check),
     prompt 8 (budget, offset, index, `figs/fig_atmcorr_budget_<wmo>_<near>_<far>.png`),
     and every switch of `l2gen_switches.py` (add the pair to `PAIRS`).
   - **Say** whether it has the offset, what f (prompt 8's Lr requirement
     at 442 nm) it needs, and how it compares with the four pairs so far.
     Update `figs/fig_atmcorr_pairs.png` (`l2gen_samescan.py compare`).

   Use Opus 5.5. Log your work

15. A pair from another region at fixed θ_s (Q&A/l2gen entry 8, next pair
2). Both 3902641 pairs are from the Adriatic. Find whether the near cycle
again needs f ≈ 4 % of Lr at 442 nm elsewhere.

   - **Search the matchup table** for near/far pairs of one float, not
     3902641 and not in the Adriatic, with the 3902641 geometry: near
     cycle mid-swath with `back` < 20°, far cycle at the low edge (iy <
     300) with `back` > 50°, |Δθ_s| ≤ 3°, Argo bbp(700) within 10 %,
     chlorophyll within about 25 %, at most 3 days apart. Relax the limits
     one at a time if none qualify, and say which.
   - **Report the candidates** in the table of prompt 14 (RH included) and
     recommend one, saying why.
   - **Then for the recommended pair:** prompts 7 and 8, and every switch
     of `l2gen_switches.py`, as in prompt 14.
   - **Say** what f it needs and whether the visible-only Lr check closes
     its offset at every band, as it did for the 3902641 pairs (0.80–1.00).
     Compare all pairs in one table: offset, index, f at 442 nm, and the
     fraction removed by the Lr check at 442, 555, 620 and 672 nm.
   - **Optional, if time allows:** the day-apart pairs of float 3902641
     listed under "Deferred" (16/15, and the control 44/43), with prompts 7
     and 8 and the Lr check only.

   Use Opus 5.5. Log your work

### Report

16. Add the results of prompts 7–15 to
`atmospheric_corrections_report.md`, the report started in prompt 6.

   - Add the `l2gen` sections: the reproduction of the NASA L2, the budget,
     the Rayleigh test, the same-scan-position pairs, the switches, the
     aerosol tables and the two further pairs, for every pair. Include the
     figures, their key numbers and the conversion to Rrs units.
   - Write the Summary, a hypotheses section and a conclusions section.
     They say which steps of the correction were tested, what each did,
     and what remains open. Score each tested step against the four
     requirements in "What an explanation must reproduce".
   - Revise the "Aerosol products" section only where the `l2gen` results
     change its reading. Note the date of the revision at the top.
   - **In `additive_offset_report.md` change one thing only:** add a dated
     line under §7 that points to the new report and says in one sentence
     what it found. Keep the rest as it is.

   Use Fable. Log your work

### Next steps

17. I wish to pursue two additonal lines of investigation: (i) expanding the number of `f` estimates; and (ii) deriving `bbp` with fits that ignore the data at wavelengths longer than 600nm.  This 2nd point is because I am increasingly suspicious that the redder data often has a systematic error that leads to too high of values and we note that it is derived from a separate channel of the OCI instrument.  Please generate two new prompt docs to pursue these lines of investigation.  Call them: `f_estimates.md` and `bbp_fits_600nm.md` and put them in the `papers/bbp/prompts` folder.  In each doc, please include the following:
    - Context
    - References to the reports in this folder
    - An initial set of Q&A that will assist in generating the prompts

    Note that I may perform the analysis on my workstation and/or Nautilus, depending on the amount of data and compute needed.
    Use Fable for this task.
    Log your work.

### Deferred

Carried over from `additive_offset.md`. No prompts yet.

- **More `l2gen` pairs.** Pair 41/40 is now prompt 9; 16/15 and 44/43
  are optional in prompt 15. The other
  day-apart pairs of float 3902641 from `red_scan_report.md` §7: cycles
  16/15 (R 2.67 / 0.96, `back` 14° / 55°) and the control 44/43 (1.57 /
  1.05, `back` 8° / 50°). Also pairs from other floats and other waters.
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
>A. Agreed
- P2. **The reference in the aerosol prompt.** The report found the far
  group is not clean at `back` 40–50°. So prompt 1 bins over the full
  range of `back` and takes its per-float differences against
  `back` > 50°, with > 40° shown for comparison. You chose > 40° for
  figure 3 to keep more floats. Is > 50° acceptable here, where the
  per-float differences are one panel of several?
>A. Ok, let's go with >50° here
- P3. **If `l2gen` does not reproduce the NASA L2 exactly.** Our OCSSW is
  V2026.4 and the L2 files are V3.2. I wrote prompt 2 to report the
  difference and stop for your decision. Would you set an acceptance level
  now? I would accept a difference below 10 % of the pair's offset at every
  band, provided it is smooth in wavelength.
>A. Yes, 10% is fine for now.
- P4. **The BRDF switch.** The report disfavours a multiplicative cause.
  I kept `brdf_opt = 0` in prompt 4 as a control, run last, because it is
  cheap and tests the report's conclusion directly. Keep it, or drop it?
>A. Keep it.  We may experiment with other BRDF models later.
- P5. **One pair or more.** Prompts 2–4 use only cycles 33 and 32. Cycle
  32 sits at `back` 46°, where the reference is not clean. The other
  pairs are under Deferred. Do you want a second pair in prompt 4 from the
  start, for example 41/40, at the cost of two more L1B downloads
  (about 1.9 GB each)?
>A. Yes, let us have at least a second pair.  I expect we will want even more.
- P6. **Where the results go.** Prompts 1 and 5 fill §8 and §9 of
  `additive_offset_report.md`, which were left empty for this. The
  alternative is a new report for this doc. Which do you prefer?
>A. We will generate a new report, named "atmospheric_corrections_report.md".
You can remove those sections from the old report.
- P7. **New file names.** I named the module `fig_atmcorr.py` and the
  figures `fig_atmcorr_aerosol.png`, `fig_atmcorr_budget_3902641.png` and
  `fig_atmcorr_switches_3902641.png`. The old prompts had
  `fig_offset_aerosol.png` and `fig_l2gen_3902641_budget.png`. Say so if
  you prefer the old names or adding to `fig_offset.py`.
>A. I prefer the new names.

#### 2. Prompts revised from your answers (2026-12-15)

I read your answers to P1–P7 and changed the prompts. Nothing was run
apart from reading the matchup table. The prompts are now numbered 1–11.

- **P1.** Every prompt keeps "Use Opus 5.5".
- **P2.** The reference is `back` > 50° (prompt 3). Near minus
  `back` > 40° stays as a comparison only.
- **P3.** Prompt 7 has the acceptance rule: reproduce to the L2
  quantization, or differ by less than 10 % of the pair's offset at every
  band and smoothly in wavelength. Otherwise it stops for you.
- **P4.** `brdf_opt = 0` stays in prompt 10 as a control. The BRDF option
  is kept as an argument for later models.
- **P5.** The second pair is cycles 41/40. Prompt 9 repeats the baseline
  and the budget for it, and prompt 10 runs every switch on both pairs.
- **P6.** The results go in `atmospheric_corrections_report.md`. Prompt 6
  starts it and prompt 11 completes it. I removed the empty §8 and §9
  from `additive_offset_report.md`, and added a pointer to the new report
  in its §6 and its Files table.
- **P7.** The new names are kept. I added three:
  `fig_atmcorr_aerosol_thetas.png` (prompt 4),
  `fig_atmcorr_aerosol_offset.png` (prompt 5, optional) and
  `fig_atmcorr_budget_3902641_41_40.png` (prompt 9).

**The aerosol prompt is now six prompts:**

| prompt | what it does | stops for you |
|---|---|---|
| 1 | inventory one granule; time a remote read | yes |
| 2 | extract the aerosol variables for a few hundred matchups | |
| 3 | `aot_865` and `angstrom` against `back`; per-float differences | |
| 4 | the same at fixed θ_s | |
| 5 | per-matchup Rrs offset against the aerosol products | |
| 6 | the sign that would explain the offset; start the new report | |

**What I learned about the second pair** (from
`red_scan_v2.1_620-680.csv`):

| cycle | `ix` | `iy` | `back` | R | Argo bbp(700) (m⁻¹) |
|---|---|---|---|---|---|
| 41 | 1316 | 557 | 18° | 2.60 | 6.74 × 10⁻⁴ |
| 40 | 1473 | 131 | 55° | 0.62 | 6.80 × 10⁻⁴ |

- Its reference is clean (`back` 55°), unlike cycle 32 at 46°.
- Its near cycle sits at 18°, close to the 20° limit of "near". Its
  offset should be weaker than that of pair 33/32 (`back` 6°).
- Pair 16/15 has `back` 14° / 55° and would be the next choice.

**Choices of mine you may want to change:**

- N1. **The old report.** Prompt 11 adds only one dated line under §7 of
  `additive_offset_report.md`, pointing to the new report. Your draft
  prompt 5 revised its Summary, §6 and §7. I moved that content to the
  new report. Say so if you want the old report revised as well.
- N2. **The budget for the second pair** is a separate prompt (9), before
  the switches. It costs two more `l2gen` runs with intermediate
  products. The alternative is to run only the switches on pair 41/40.
- N3. **"Smooth in wavelength"** in the acceptance rule is not defined by
  a number. Prompt 7 leaves the judgment to the run and shows you the
  difference spectrum either way.

### Aerosol products

#### 1. What an L2 AOP granule holds, and what a remote read costs (2026-12-15)

Prompt 1. One granule was inventoried by a lazy remote read:
`PACE_OCI.20250622T112257.L2.OC_AOP.V3_2.nc` (float 3902641 cycle 33,
`ix` 1221, `iy` 779). The timing was repeated on a second granule
(`20240712T104552`, float 2903869 cycle 32). Nothing was extracted beyond
these two pixels, and nothing was written to the repo or to
`$PAB_DATA_DIR`.

**The file holds little besides Rrs.** The swath is 1709 lines × 1272
pixels, with 172 bands, in 382 MB.

| group | variable | what it is |
|---|---|---|
| `geophysical_data` | `Rrs`, `Rrs_unc` | the two cubes |
| | `aot_865` | aerosol optical thickness at 865 nm |
| | `angstrom` | Ångström exponent, 443 to 865 nm |
| | `avw` | apparent visible wavelength (nm) |
| | `nflh` | normalized fluorescence line height |
| | `l2_flags` | the Level-2 flags |
| `navigation_data` | `latitude`, `longitude`, `tilt` | `tilt` is per scan line |
| `scan_line_attributes` | `csol_z`, `time`, … | per scan line only |
| `sensor_band_parameters` | `F0`, `Tau_r`, `aw`, `bbw`, `k_oz`, `k_no2`, `vcal_gain`, … | per band |

**Not in the file:**

- `chlor_a`.
- The per-pixel geometry (`solz`, `senz`, `relaz`). Ours comes from the
  L1B and is already in `pab.db`.
- Wind, humidity, pressure, ozone and water vapour.
- The aerosol models chosen, their mixing ratio, and `aot` at any other
  wavelength.

So the humidity and the model choice can only come from our own `l2gen`
runs (prompt 8), or from the MERRA-2 ancillary files named below.

**The file records how it was made.** The attributes of
`processing_control/input_parameters` give the full `l2gen` parameter set.
This matters for prompts 7–10.

| item | value in the NASA L2 | note |
|---|---|---|
| software | `l2gen 10.1.0-V2026.2` | ours is `10.3.0-V2026.4` |
| `aer_opt` | −18 | as expected |
| `brdf_opt` | 7 | as expected |
| `gas_opt` | 495, table `oci_gas_transmittance_v4.3.nc` | the table we have |
| `glint_opt` | 3 | as expected |
| `pol_opt` | 3 | new to this doc |
| `absaer_opt` | 2 | new to this doc |
| `oxaband_opt` | 3 | |
| `raman_opt` | 2 | |
| aerosol bands | `aer_wave_short` 751, `aer_wave_long` 870 | 80 models, `aerosol_oci` |
| calibration | `oci_gains_v3.2_20260501.nc` | check ours matches |
| f/Q table | `morel_fq_hyperspectral_2026.nc` | check ours matches |
| ancillary | MERRA-2 `MET`, `PROFILE` and `AER` files at 11:00 and 12:00 | by name |

**Values read at the two pixels:**

| granule | pixel (`ix`, `iy`) | `aot_865` | `angstrom` | `l2_flags` |
|---|---|---|---|---|
| `20250622T112257` (3902641 / 33, `back` 6°) | 1221, 779 | 0.0466 | 1.213 | 131076 |
| `20240712T104552` (2903869 / 32) | 1596, 1173 | 0.0614 | 0.390 | 0 |

The latitude and longitude read back at both pixels match `pab.db`.

**The cycle-33 pixel carries two flags.** 131076 is bits 2 and 17. In the
standard OBPG order these are PRODWARN and ABSAER (absorbing aerosol). I
have not checked that order against the `flag_meanings` of the file. Our
matchup table has this pixel as not flagged, so our flag test does not
include these bits. In this granule 32 % of the pixels have ABSAER set.
This is one pixel and proves nothing, but it is an aerosol-step flag on
the matchup with the largest R of the float.

**Access:**

- Direct S3 is denied from this Mac (an explicit deny for out-of-region
  access).
- A lazy https read works, through the `earthaccess` fsspec session and
  `h5py`.
- `pab.pace.cloud.open_s3` also works, because `earthaccess` falls back to
  https. It is not suited here: its dataset leaves out `aot_865` and
  `angstrom`, and its 8 MiB blocks move far more data.

**Cost.** The number of requests sets the time, not the bytes. Each range
request costs about 0.75–1.2 s from here.

| cache setting, reading 5 variables at one pixel | read time (s) | requests | bytes |
|---|---|---|---|
| block cache, 64 KiB blocks | 30.8 | 43 | 2.8 MB |
| **block cache, 1 MiB blocks** | 2.8 | 4 | 4.2 MB |
| block cache, 2 MiB blocks | 2.75 | 4 | 8.4 MB |
| fsspec default (read-ahead, 5 MiB) | 13.5 | 15 | 80 MB |

With 1 MiB blocks:

- All the HDF5 metadata sits in the first 1 MiB, so the file opens with
  one request.
- `aot_865` and `angstrom` lie next to each other on disk and arrive in
  one more request.
- `l2_flags` lies elsewhere and costs a third request.
- Six repeats on two granules gave 1.8–2.3 s to read and 3.1–4.7 s to
  open, with 3.1 MB moved, for `aot_865`, `angstrom` and `l2_flags`.
- In one process with one login, a granule takes 2.5–4.1 s and 2 MiB for
  `aot_865` and `angstrom` alone.

The bytes are the payload of the range requests, counted by wrapping the
fetcher of the fsspec file. They exclude headers and redirects.

**Estimates** (inferred from the above; serial, one process):

| matchups | variables | time | bytes |
|---|---|---|---|
| 300 | `aot_865`, `angstrom` | 13–23 min | 0.6 GB |
| 300 | + `l2_flags` | 18–28 min | 0.9 GB |
| 2,730 | `aot_865`, `angstrom` | 1.9–3.4 h | 5.5 GB |
| 2,730 | + `l2_flags` | 2.6–4.2 h | 8.6 GB |

Downloading whole granules would be 110 GB for 300 and about 1 TB for
2,730.

Threads gave almost no gain (2 granules in 4.5 s against 5.0–6.8 s
serial). Four separate processes should give close to four times the
speed, but that is not measured, and I have not tested whether the
archive throttles.

**Problems hit:**

- Leaving the `h5py` file open at interpreter exit caused a segfault.
  Close both files explicitly.
- Walking every attribute of the file is slow (47 s, 160 MB with 4 MiB
  blocks). Do it once, not per granule.
- No OPeNDAP URL is advertised for these granules.

**The pattern that worked:**

```python
earthaccess.login(strategy="netrc")            # once per process
fs = earthaccess.get_fsspec_https_session()
with fs.open(url, block_size=2**20, cache_type="blockcache") as f, \
        h5py.File(f, "r") as h:
    g = h["geophysical_data"]
    aot = g["aot_865"][ix, iy] * 1e-4          # int16, fill -32767
    ang = g["angstrom"][ix, iy] * 1e-4 + 2.5   # int16, fill -32767
```

**Questions for you before prompt 2:**

- A1. **Which variables?** I recommend `aot_865`, `angstrom` and
  `l2_flags`. The flags cost about 1 s more per granule and would let us
  ask whether ABSAER or PRODWARN follow `back`. `avw` and `nflh` are
  derived from Rrs, which we already have; I would leave them out.
>A. Yes, do your recommendation.
- A2. **How many matchups?** Prompt 2 asks for a few hundred. The full
  sample of 2,730 costs 3–4 h serial and about 9 GB of transfer, with no
  disk cost. I recommend the subset first (about 25 min), with the cache
  keyed by `matchup_id`, and the rest later if the subset shows a trend.
>A. Yes, do your recommendation.  As with other PAB items, I may do the
full run in the Nautilus system.
- A3. **Serial or four processes?** Serial is enough for the subset. I
  would use processes only for the full sample.
>A. Ok serial
- A4. **The flags in our "not flagged" test.** Should prompt 2 also report
  which `l2_flags` bits are set on the matchups we call not flagged? That
  needs no extra reads once `l2_flags` is extracted.
>A. Yes, do so.

#### 2. The aerosol products at 1,266 fitted pixels (2026-12-15)

Prompt 2. Read `aot_865`, `angstrom` and `l2_flags` at the fitted pixel of
each matchup, as you chose in A1–A3. Code: `fig_atmcorr.py`
(`python fig_atmcorr.py 1`). Cache:
`$PAB_DATA_DIR/scrutinize/atmcorr_aerosol_v2.1.csv`, one row per
`matchup_id`.

**The subset is larger than "a few hundred".** The 34 floats with at least
3 near and 3 far hold 966 matchups by themselves. With the random draw the
total is 1,266.

| part | `back` < 20° | 20–50° | > 50° | all | floats |
|---|---|---|---|---|---|
| core: every matchup of the 34 floats | 244 | 508 | 214 | 966 | 34 |
| draw: random, seed 1, other floats | 100 | 100 | 100 | 300 | 210 |
| total | 344 | 608 | 314 | 1,266 | 244 |

**The read:**

- 1,266 granules in 84 min, serial, with a median of 3.9 s per granule.
- No read failed, and no pixel has a fill value for `aot_865` or
  `angstrom`.
- The cache is written row by row and keyed by `matchup_id`, so a later
  run (on Nautilus, say) only reads the matchups that are missing.
- The cycle-33 pixel of float 3902641 gives `aot_865` = 0.0466, the same
  value as the inventory in entry 1.
- On the first read the code checks the `flag_masks` and `flag_meanings`
  of the file against `pab.pace.flags.L2_FLAG_BITS`. They agree; the file
  names several unused bits "SPARE", which the check skips.

**Flags on the matchups we call not flagged (A4).** None of the 1,266
carries a bit of PAB's standard ocean mask, as expected. 650 (51 %) have
no bit set. The others carry these bits:

| flag | bit | matchups | `back` < 20° | 20–50° | > 50° |
|---|---|---|---|---|---|
| PRODWARN | 2 | 286 | 20.9 % | 21.4 % | 26.8 % |
| ABSAER | 17 | 256 | **27.0 %** | 19.6 % | **14.0 %** |
| MODGLINT | 20 | 146 | 17.4 % | 10.7 % | 6.7 % |
| HIPOL | 29 | 50 | 0 % | 0 % | 15.9 % |
| NAVWARN | 16 | 30 | 2.0 % | 2.0 % | 3.5 % |
| ATMWARN | 22 | 4 | 0.6 % | 0.2 % | 0.3 % |
| TURBIDW | 11 | 2 | 0 % | 0.2 % | 0.3 % |

The same fractions, split by part:

| part | `back` | ABSAER | MODGLINT | HIPOL | PRODWARN |
|---|---|---|---|---|---|
| core | < 20° | 29.5 % | 16.0 % | 0 % | 22.1 % |
| core | 20–50° | 21.9 % | 10.4 % | 0 % | 21.9 % |
| core | > 50° | 17.3 % | 4.7 % | 15.4 % | 27.1 % |
| draw | < 20° | 21.0 % | 21.0 % | 0 % | 18.0 % |
| draw | 20–50° | 8.0 % | 12.0 % | 0 % | 19.0 % |
| draw | > 50° | 7.0 % | 11.0 % | 17.0 % | 26.0 % |

What these show:

- **ABSAER is set about twice as often near backscatter** as beyond 50°.
  That holds in both parts: 30 % against 17 % in the core, 21 % against 7 %
  in the draw. ABSAER is the absorbing-aerosol test of the aerosol step
  (`absaer_opt=2` in the NASA run).
- **ABSAER and PRODWARN are not the same pixels.** 216 matchups have
  PRODWARN without ABSAER, and 186 have ABSAER without PRODWARN.
  PRODWARN does not follow `back`.
- **MODGLINT also rises towards small `back`.** It is a glint warning, and
  the near matchups lie mid-swath (median `iy` 800, θ_v 27°), where the
  view is closer to the specular direction than at the low edge (median
  `iy` 174, θ_v 51°).
- **HIPOL appears only beyond 50°.** That is where the polarization of the
  scene is high, away from backscatter. It does not mark the near group.

These are flag counts, not a cause. `back`, `iy`, θ_v and the glint angle
are tied to each other across the swath, so the flags alone cannot say
which of them sets ABSAER. Prompt 3 plots `aot_865` and `angstrom`
against `back`, and prompt 4 holds θ_s fixed.

**Questions for you:**

- A5. **Use the flags in prompts 3–5?** I propose to add ABSAER as a split
  in prompt 3 (aerosol products with and without ABSAER), and to repeat
  the per-float Rrs offset of prompt 5 with the ABSAER matchups dropped.
  Both use the cache and need no new reads.
>A. Yes, that is fine
- A6. **The full sample.** The remaining 1,464 matchups would take about
  1 h 40 min serial here, or less on Nautilus. Run them now, or wait for
  prompt 3?
>A. Run them now, on this computer

**Full sample (after A6, 2026-12-15).** `python fig_atmcorr.py 2` read
the remaining 1,464 matchups in 96 min. The cache now holds all 2,730
matchups (577 floats), one row each.

- No read failed, and no pixel has a fill value for `aot_865` or
  `angstrom`.
- None carries a bit of the standard ocean mask. 1,535 (56 %) have no bit
  set.

| part | `back` < 20° | 20–50° | > 50° | all | floats |
|---|---|---|---|---|---|
| core | 244 | 508 | 214 | 966 | 34 |
| draw | 100 | 100 | 100 | 300 | 210 |
| rest | 246 | 927 | 291 | 1,464 | 510 |
| all | 590 | 1,535 | 605 | 2,730 | 577 |

Flags over the full sample, % of matchups per `back` group:

| flag | bit | matchups | `back` < 20° | 20–50° | > 50° |
|---|---|---|---|---|---|
| PRODWARN | 2 | 535 | 18.8 % | 18.1 % | 24.1 % |
| ABSAER | 17 | 401 | **21.7 %** | 13.7 % | **10.2 %** |
| MODGLINT | 20 | 384 | 20.3 % | 13.9 % | 8.4 % |
| HIPOL | 29 | 93 | 0 % | 0 % | 15.4 % |
| NAVWARN | 16 | 65 | 3.1 % | 1.7 % | 3.5 % |
| ATMWARN | 22 | 10 | 0.7 % | 0.3 % | 0.2 % |
| SEAICE | 24 | 3 | 0 % | 0.1 % | 0.2 % |
| TURBIDW | 11 | 2 | 0 % | 0.1 % | 0.2 % |

The pattern of the subset holds. ABSAER is set about twice as often at
`back` < 20° as beyond 50°, MODGLINT likewise, and HIPOL appears only
beyond 50°. The fractions are a little lower than in the subset, whose
34 core floats carry more ABSAER.

#### 3. `aot_865` and `angstrom` against `back` (2026-12-15)

Prompt 3. Figure `figs/fig_atmcorr_aerosol.png`, from
`python fig_atmcorr.py 3`.

![aerosol products against back](../figs/fig_atmcorr_aerosol.png)

**Sample.** The cache holds all 2,730 matchups (577 floats), with no failed
reads and no fill values. Bins are 10° in `back`; a median needs at least
20 matchups. The errors are bootstrap 16–84 % ranges of the median.

**Short answer:**

- **`aot_865` does not rise near backscatter.** If anything it is lower:
  the per-float difference, near minus `back` > 50°, is −0.022.
- **`angstrom` is higher near backscatter, by about 0.3.** That is the
  opposite of the sign the doc proposed (too low an Ångström exponent near
  backscatter). Prompt 6 states the sign formally.
- **One exception points the other way:** 32 matchups sit at the floor of
  the aerosol models, α = −0.16, and 28 of them are at `back` < 20°.

**Binned medians, all matchups:**

| `back` (°) | n | `aot_865` | `angstrom` | ABSAER |
|---|---|---|---|---|
| 0–10 | 148 | 0.069 [0.067, 0.073] | 0.95 [0.90, 0.98] | 27.0 % |
| 10–20 | 442 | 0.076 [0.072, 0.078] | 1.03 [1.00, 1.06] | 19.9 % |
| 20–30 | 551 | 0.073 [0.070, 0.076] | 1.01 [0.97, 1.02] | 12.9 % |
| 30–40 | 561 | 0.065 [0.063, 0.067] | 0.99 [0.97, 1.02] | 15.7 % |
| 40–50 | 423 | 0.077 [0.074, 0.080] | 0.77 [0.75, 0.80] | 12.3 % |
| 50–60 | 385 | 0.079 [0.075, 0.084] | 0.70 [0.68, 0.78] | 11.4 % |
| 60–70 | 186 | 0.076 [0.069, 0.078] | 0.61 [0.59, 0.67] | 8.6 % |
| 70–80 | 33 | 0.050 [0.041, 0.053] | 0.66 [0.51, 0.91] | 3.0 % |

- `aot_865` stays between 0.065 and 0.079 out to 70°. Spearman ρ against
  `back` is +0.05.
- `angstrom` is flat near 1.0 below 40°, then steps down to 0.77 at
  40–50° and 0.61 at 60–70°. Spearman ρ = −0.19 (p = 4 × 10⁻²⁴).

**Per-float differences, near (`back` < 20°) minus far.** Floats need at
least 3 matchups in each group. The ranges are bootstrap 16–84 % of the
median over floats.

| far reference | sample | floats | Δ`aot_865` | floats with Δ > 0 | Δ`angstrom` | floats with Δ > 0 |
|---|---|---|---|---|---|---|
| > 50° | all | 26 | −0.022 [−0.026, −0.011] | 5 | **+0.34 [+0.24, +0.46]** | **23** |
| > 40° | all | 34 | −0.017 [−0.029, −0.012] | 8 | +0.27 [+0.22, +0.41] | 29 |
| > 50° | without ABSAER | 19 | −0.023 [−0.026, −0.018] | 3 | +0.25 [+0.24, +0.37] | 16 |
| > 40° | without ABSAER | 28 | −0.018 [−0.026, −0.014] | 7 | +0.25 [+0.22, +0.37] | 23 |

The per-float test compares one water body with itself. In the 26 floats
of the first row, the near matchups lie mid-swath (median `iy` 806) and
the far ones at the low edge (median `iy` 168). Their θ_s differs little:
the median of near minus far is −6°, with a 16–84 % spread of −19° to +8°.
So within a float the sun is nearly fixed, and the retrieved α is higher
when the sensor looks near backscatter. A 0.34 change in α over a day or
two is not what the true aerosol of one site should do every time.

**Scan zones.** The step at 40° shows up inside each zone. Mid-swath, α
drops from 1.02 at 30–40° to 0.55 at 40–50°. At the high edge it drops
from 1.02 to 0.64. **But inside a zone, `back` and θ_s go together.**

| zone | median θ_s at `back` 30–40° | median θ_s at 40–50° |
|---|---|---|
| mid-swath | 55° | 65° |
| high edge | 30° | 59° |

A mid-swath pixel far from backscatter needs a low sun, so the step inside
a zone may be latitude and season. The low edge, at nearly fixed θ_s
(21–25° between 30° and 60° of `back`), still falls from 0.83 at 40–50° to
0.70 at 50–60°. Prompt 4 holds θ_s fixed across the whole sample.

**ABSAER (A5):**

- The flag falls from 27 % of matchups at 0–10° to 3 % at 70–80°.
- ABSAER pixels carry more aerosol and a higher α in every bin (`aot_865`
  0.08–0.13, α 1.03–1.34).
- **Without ABSAER the trend in α remains:** 0.88–1.00 below 40°, then
  0.74, 0.67 and 0.60 beyond. The per-float near − far difference is
  +0.25, with 16 of 19 floats positive. `aot_865` stays flat without
  ABSAER (Spearman ρ = +0.05).

So ABSAER does not make the α trend. It adds to α where it is set, and it
is set more often near backscatter.

**The α floor.** 32 matchups sit at α = −0.16 to −0.15, the lowest
exponent of the NASA aerosol models. 13 are at exactly the minimum.

| `back` group | matchups at the floor | fraction of the group |
|---|---|---|
| < 20° | 28 | 4.7 % |
| 20–50° | 3 | 0.2 % |
| > 50° | 1 | 0.2 % |

- They come from many floats (no float has more than 2).
- Their `aot_865` is ordinary (median 0.069).
- This is the sign the doc proposed: the greyest aerosol picked near
  backscatter. It applies to only 5 % of the near matchups, so it cannot
  set the median offset, but it may mark the worst matchups. It is the
  only feature here that resembles the "special artifacts near the
  backscattering direction" of NASA's V3.1 notes.

**What this does and does not show.** These are products of the
retrieval, not the true aerosol, and a correlation with `back` is not a
cause. The data show three things:

1. The retrieval does depend on the view geometry: α rises by about 0.3
   near backscatter within the same floats.
2. It does not do so by removing less aerosol at 865 nm.
3. The direction of the median change in α is opposite to the one
   proposed, except in the 5 % of near matchups at the α floor.

Whether a higher α near backscatter removes too much or too little
radiance in the blue depends on the phase functions of the chosen
models at these angles. That is for prompt 6, and for the `l2gen` budget
in prompts 8–9.

**Questions for you:**

- A7. **The α floor in prompt 5.** Should prompt 5 also compare the Rrs
  offset of the 28 near matchups at the α floor with that of the other
  near matchups? It needs no new reads.
>A.  yes, add that
- A8. **Prompt 4's θ_s bins.** The θ_s bins of prompt 4 are 0–30, 30–45
  and ≥ 45°. The step in α inside the zones happens at θ_s of 55–65°. I
  would add a fourth bin, ≥ 60°, if it holds enough matchups, or split
  ≥ 45° into 45–60 and ≥ 60°. Agree?
>A. Ok, do >=45 and >=60

#### 4. The aerosol products at fixed θ_s (2026-12-15)

Prompt 4. Figure `figs/fig_atmcorr_aerosol_thetas.png`, from
`python fig_atmcorr.py 4`.

![aerosol products at fixed θ_s](../figs/fig_atmcorr_aerosol_thetas.png)

The θ_s bins are 0–30°, 30–45°, ≥ 45° and ≥ 60° (A8). The ≥ 60° bin is a
subset of ≥ 45°, and 45–60° is given in the text. Each panel shows the
binned medians of all matchups, of those without ABSAER, and of each scan
zone. "Near − far" is the median at `back` < 20° minus the median at
`back` > 50°, with bootstrap 16–84 % ranges drawn in each group.

**Short answer:**

- **At fixed θ_s, the trend of `angstrom` with `back` survives.** α is
  higher near backscatter by +0.33 at θ_s 0–30° and +0.26 at 30–45°. It
  falls with `back` in every θ_s bin (ρ = −0.16 to −0.26), with or without
  ABSAER.
- **`aot_865` does not rise near backscatter at fixed θ_s.** Near minus
  far is −0.014 and −0.015. The weak trend goes the other way
  (ρ = +0.17 and +0.11).

**The counts set what can be tested.**

| θ_s | matchups | near (< 20°) | far (> 50°) | median M |
|---|---|---|---|---|
| 0–30° | 1,284 | 362 | 252 | 2.4 |
| 30–45° | 749 | 221 | 130 | 2.5 |
| ≥ 45° | 697 | 7 | 223 | 3.1 |
| 45–60° | 478 | 7 | 131 | 2.9 |
| ≥ 60° | 219 | 0 | 92 | 3.7 |

Near backscatter needs a high sun, so the near-versus-far test exists only
for θ_s < 45°. Above 45° only the trend within 20–80° can be followed.

**Near minus far at fixed θ_s:**

| θ_s | Δ`aot_865` | Δ`angstrom` | ρ(`aot_865`, `back`) | ρ(`angstrom`, `back`) | ρ(`angstrom`, `back`), without ABSAER |
|---|---|---|---|---|---|
| 0–30° | −0.014 [−0.022, −0.009] | **+0.33 [+0.27, +0.38]** | +0.17 | −0.16 | −0.15 |
| 30–45° | −0.015 [−0.026, −0.007] | **+0.26 [+0.21, +0.36]** | +0.11 | −0.17 | −0.18 |
| ≥ 45° | – | – | +0.07 | −0.26 | −0.27 |
| ≥ 60° | – | – | +0.08 | −0.18 | −0.23 |

**`angstrom` against `back` at fixed θ_s, all matchups:**

| `back` (°) | θ_s 0–30° | 30–45° | 45–60° | ≥ 60° |
|---|---|---|---|---|
| 0–10 | 0.94 | 1.03 | – | – |
| 10–20 | 0.98 | 1.09 | – | – |
| 20–30 | 0.94 | 1.06 | 1.06 | – |
| 30–40 | 0.99 | 1.00 | 1.01 | 0.99 |
| 40–50 | 0.77 | 0.89 | 0.95 | 0.51 |
| 50–60 | 0.67 | 0.87 | 0.63 | 0.73 |
| 60–70 | 0.58 | 0.67 | 0.72 | 0.50 |

- In every θ_s bin, α holds near 1.0 out to `back` 40° and is lower beyond.
- At θ_s 0–30° and 30–45° the fall is smooth beyond 40°.
- At high sun it is a step between 30–40° and 40–50°.

**At fixed θ_s and fixed zone the trend is still there:**

- **Low edge, θ_s 0–30°:** α falls from 0.82 at `back` 40–50° to 0.67 at
  50–60° and 0.58 at 60–70°. This is one zone, one range of θ_s, and
  ordinary values of `aot_865` (0.09–0.11).
- **Mid-swath, θ_s ≥ 60°:** α drops from 1.03 at `back` 30–40° to 0.49 at
  40–50°. Inside this bin the median θ_s still differs (62° against 66°),
  and so does θ_v (30° against 25°). A 4° change of sun is not likely to
  halve the true α, but the bin is small (26 and 57 matchups) and it
  mixes latitudes.
- **High edge, θ_s 0–30°:** α is flat at 1.09 over 20–40°. This range
  lies inside the plateau below 40°.

**`aot_865` at fixed θ_s.** It varies between bins of θ_s: about 0.09 at
0–30°, 0.07 at 30–45° and 0.05–0.06 at ≥ 45°. That is latitude and season,
as the prompt expected. Within a bin it is flat or rises slightly with
`back`. Nowhere is it higher near backscatter.

**What this means.** The rise of α near backscatter, found within floats
in entry 3, is not an artefact of mixing suns or air masses. It holds at
fixed θ_s, with and without ABSAER, and inside one zone. It is still a
correlation with the retrieval geometry: at fixed θ_s, `back` still goes
with θ_v and the scan position. The true aerosol of a site should not
change α by 0.3 with the viewing direction, so this points to the
aerosol model selection depending on the geometry. That is consistent
with NASA's V3.1 note about artifacts near backscatter.

**Questions for you:** none. Prompt 5 now includes the α floor (A7).

#### 5. Does the Rrs offset of a matchup follow its aerosol products? (2026-12-15)

Prompt 5. Run with `python fig_atmcorr.py 5`. I made a figure,
`figs/fig_atmcorr_aerosol_offset.png`, because it shows two things the
correlation table does not. The ABSAER matchups carry the largest near
offsets. And the near offset is positive even where the retrieved aerosol
is lower than the float's far value.

![Rrs offset against the aerosol](../figs/fig_atmcorr_aerosol_offset.png)

**Sample.**

- 54 floats have at least 3 matchups at `back` > 50°. They hold 1,141
  matchups, of which 830 are at `back` ≤ 50°.
- **Offset:** each matchup's Rrs(555), red continuum and Rrs(442), minus
  the float's median at `back` > 50°. Rrs(442) is added for the blue end
  of the steep spectrum.
- **The aerosol is compared two ways:**
  - as retrieved (`aot_865`, `angstrom`);
  - relative to the same float's median at `back` > 50° (Δ`aot_865`,
    Δα). This version takes out the site-to-site differences in aerosol.
- **Correlations** are Spearman, over the 830 matchups at `back` ≤ 50°.
  The reference matchups are left out, because their offsets are zero by
  construction.
- **"`back` fixed"** is a partial Spearman ρ: the ranks of both variables
  are regressed on the rank of `back`. The correlations are also repeated
  within `back` bins of 0–20°, 20–40° and 40–50°.

**Short answer:**

- **The offset is not explained by the retrieved aerosol.** The near
  matchups are offset upwards even where their Δ`aot_865` is negative
  (figure, left).
- **Relative to its own float, a matchup with more aerosol, or a greyer
  aerosol, has a larger red offset.** This holds at fixed `back`.
- **The ABSAER matchups carry about a third of the near matchups and the
  largest offsets.** Without them the near offset is smaller but still
  there.

**Correlations, all matchups at `back` < 50°** (ρ, then ρ at fixed
`back`):

| offset | `aot_865` | `angstrom` | Δ`aot_865` | Δα |
|---|---|---|---|---|
| Rrs(555) | +0.03 / +0.09 | +0.07 / +0.04 | +0.12 / **+0.21** | +0.01 / −0.05 |
| red continuum | +0.11 / +0.18 | −0.10 / −0.14 | +0.22 / **+0.30** | −0.18 / **−0.24** |
| Rrs(442) | +0.05 / +0.11 | +0.14 / +0.12 | +0.12 / +0.19 | +0.11 / +0.06 |

- The retrieved values correlate weakly with the offset (|ρ| ≤ 0.18).
- The float-relative ones correlate more strongly, and holding `back`
  fixed makes these correlations stronger, not weaker. With n = 830, all
  values with |ρ| ≥ 0.12 have p < 10⁻³.

**Within `back` bins** (ρ; the partial ρ is within 0.03 of it in every
bin):

| `back` | n | red cont. vs Δ`aot_865` | red cont. vs Δα | Rrs(555) vs Δ`aot_865` | Rrs(442) vs Δ`aot_865` |
|---|---|---|---|---|---|
| 0–20° | 233 | **+0.43** | **−0.32** | +0.29 | +0.23 |
| 20–40° | 451 | +0.25 | −0.20 | +0.20 | +0.16 |
| 40–50° | 146 | +0.26 | −0.25 | +0.06 | +0.10 |

The link is strongest near backscatter and in the red continuum.
Rrs(555) and Rrs(442) follow Δ`aot_865` more weakly. The sign of
Rrs(442) against Δα flips between bins (from −0.09 to +0.16), so the
blue offset has no clear link with α.

**Without ABSAER** (628 matchups at `back` < 50°), the same pattern holds:

- red continuum against Δ`aot_865`: ρ = +0.26 at fixed `back`;
- red continuum against Δα: ρ = −0.25;
- Rrs(555) against Δ`aot_865`: ρ = +0.22.

In the near bin alone: +0.32, −0.19 and +0.22. So ABSAER does not make
the correlations.

**The near offset with and without ABSAER and the α floor** (10⁻⁵ sr⁻¹;
median and bootstrap 16–84 %):

| near group | n | floats | Rrs(555) | red continuum | Rrs(442) | median `aot_865` | median α |
|---|---|---|---|---|---|---|---|
| all | 233 | 44 | 32 [29, 34] | 9.4 [8.4, 10.1] | 116 [107, 140] | 0.06 | 1.17 |
| without ABSAER | 157 | 42 | 27 [26, 31] | 7.1 [6.5, 8.1] | 93 [75, 108] | 0.05 | 1.12 |
| with ABSAER | 76 | 23 | **48 [44, 53]** | **20 [17, 23]** | **192 [174, 221]** | 0.08 | 1.28 |
| α floor | 9 | 8 | 83 [35, 105] | 26 [11, 32] | 133 [92, 235] | 0.07 | −0.16 |
| above the floor | 224 | 44 | 32 [28, 34] | 9.3 [8.2, 10.0] | 116 [105, 140] | 0.06 | 1.19 |

- **ABSAER.** A third of the near matchups (33 %) carry it. Their offset
  is about 1.8 times that of the rest at 555 nm, 2.8 times in the red
  continuum and 2.1 times at 442 nm. Dropping them lowers the median near
  offset by 16 % at 555 nm, 24 % in the red continuum and 20 % at 442 nm.
  **Most of the offset remains without them** (27, 7 and 93 × 10⁻⁵).
- **The same shows up in R**, over the full sample, which needs no float
  reference. Near matchups with ABSAER have median R = 2.23, against 1.56
  without, at the same median Argo bbp(700) (7.1 and 7.0 × 10⁻⁴ m⁻¹).
- **The α floor (A7).** Only 9 of the 28 near floor matchups are in
  floats with at least 3 matchups beyond 50°. Their Rrs(555) offset is
  83 × 10⁻⁵, against 32 for the other near matchups, but the range is
  wide (35–105) and 9 matchups decide nothing. Over all 28, R is 1.65,
  against 1.67 for the other near matchups. But their Argo bbp(700) is
  twice as high (1.3 × 10⁻³ against 7.0 × 10⁻⁴ m⁻¹). Under
  R ≈ 1 + Δbb/bbp that means a larger Δbb (about 8 × 10⁻⁴ against
  5 × 10⁻⁴), so the floor matchups may carry a larger additive error.
  This rests on a small sample.

**What this shows, and what it does not.**

- **Within the near group, the sign is the one the doc proposed:** a
  greyer aerosol (lower α relative to the float) goes with a larger red
  offset. In the figure (lower right), most near matchups without ABSAER
  sit at Δα of +0.3 to +0.8 with small red offsets. The largest offsets
  sit at lower Δα. The three ABSAER floor matchups, at Δα of −1.4 to
  −0.7, have red offsets of 26–55 × 10⁻⁵. The six floor matchups without
  ABSAER range from −35 to +48 × 10⁻⁵.
- **Across the groups the sign is the opposite.** The near group as a
  whole has a higher α than the far group (entries 3–4).
- **Two readings fit these numbers:**
  1. The aerosol step leaves an additive error that grows with the
     retrieved aerosol load and greyness, and grows most near
     backscatter.
  2. Something that brightens the scene, such as thin cloud, cloud
     adjacency or residual glint, raises both `aot_865` and the red Rrs
     together. MODGLINT is also more frequent near backscatter (entry 2).
- These data cannot separate the two readings, and none of this is a
  cause. The `l2gen` runs (prompts 7–10) can test reading 1 directly.

**Questions for you:**

- A9. **Should prompt 6 take the ABSAER result into the report as a
  candidate in its own right?** ABSAER near matchups have R = 2.23 against
  1.56 without, at the same bbp. That suggests a second `l2gen` test in
  prompt 10: `absaer_opt = 0`. That switch is not in the draft.
>A. Yes, include that second test

#### 6. The sign, and the new report (2026-12-15)

Prompt 6. Started `papers/bbp/Analysis/atmospheric_corrections_report.md`
and wrote its sections 1–6. §7 (`l2gen`) is a placeholder.

**The sign.** The data do not show the proposed sign (too low an α near
backscatter), except in the 5 % of near matchups at the α floor.

| quantity, near minus far (> 50°) | within floats | at θ_s 0–30° | at θ_s 30–45° |
|---|---|---|---|
| τ_a(865) | −0.022 [−0.026, −0.011] (5 of 26 > 0) | −0.014 | −0.015 |
| α | **+0.34 [+0.24, +0.46]** (23 of 26 > 0) | +0.33 | +0.26 |
| implied τ_a(443) = τ_a(865)·(865/443)^α | −0.013 [−0.027, −0.005] (7 of 26 > 0) | −0.009 | −0.004 |

- **The new number is the implied τ_a(443).** I computed it for this
  prompt. Near backscatter the retrieval carries slightly less aerosol
  optical thickness in the blue (about 9 % less), and about 30 % less at
  865 nm. The deficit is therefore less steep than the aerosol, not
  steeper.
- **Within the near group the proposed sign does appear.** A greyer
  aerosol, relative to the float, goes with a larger red offset
  (ρ = −0.32; entry 5).
- **The report explains why the products cannot settle the sign.**
  `l2gen` carries the NIR aerosol reflectance to the blue with the models'
  spectral ratio ε(λ, 870) at the pixel's geometry, and near backscatter
  ε depends on phase functions that α does not describe. An Rrs excess in
  the blue means ε(443, 870) was too small. Across models a higher α
  usually means a larger ε, which points the wrong way, but only the
  budget runs (prompts 8–9) can show ε at the fitted pixel.

**Other changes:**

- **A9 (yes):** prompt 10 now includes `absaer_opt = 0`. Both cycles of
  pair 33/32 carry ABSAER at the fitted pixel (`l2_flags` = PRODWARN,
  ABSAER). Neither cycle of pair 41/40 does (PRODWARN only), so 41/40 is
  a control.
- **The retrieved aerosol of the two pairs:**

  | cycle | `back` | τ_a(865) | α |
  |---|---|---|---|
  | 33 | 6° | 0.047 | 1.21 |
  | 32 | 46° | 0.075 | 1.21 |
  | 41 | 18° | 0.046 | 1.38 |
  | 40 | 55° | 0.034 | 1.20 |

- `additive_offset_report.md`: the Files row now points to the new report
  without "(not yet written)".

**Questions for you:** none. The report is ready for you to read, and
prompt 7 (`l2gen`) is next.

### l2gen

#### 1. `l2gen` on pair 33/32: first session (2026-12-16)

Prompt 7. **Not finished.** `getanc` cannot reach NASA's ancillary server
from this Mac, so there is no baseline yet. Everything that does not need
the ancillary files is done.

**What is done:**

- **The driver.** `papers/bbp/Analysis/py/l2gen_run.py` has the steps
  `download`, `getanc`, `run` and `compare`
  (`python l2gen_run.py <step> <wmo> <cycle> [run]`). Each run writes
  `runs/<run>/l2gen.par`, `l2.nc` and `l2gen.log` under
  `$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/`.
- **Downloads.** The L1B and the NASA L2 of both cycles are on disk:
  `3902641_33/l1b/PACE_OCI.20250622T112257.L1B.V3.nc` (1.81 GB),
  `3902641_32/l1b/PACE_OCI.20250621T104744.L1B.V3.nc`, and both
  `nasa/…L2.OC_AOP.V3_2.nc`. Each L1B took under a minute.
- **The par file.** It holds `suite=AOP` (the suite of the NASA file),
  `proc_uncertainty=1`, the `l2prod` of the NASA file plus `l2_flags`, and a
  box of 101 × 101 pixels centred on the fitted pixel (`sline/eline/
  spixl/epixl`, 1-based).
- **The options match NASA's.** I compared the 47 options in our
  `msl12_defaults.par` with the 260 that NASA's L2 records in
  `processing_control/input_parameters`. They differ only in formatting
  (brackets and decimals). The gains file is the same
  (`oci_gains_v3.2_20260501.nc`). NASA's software was
  `l2gen 10.1.0-V2026.2`; ours is `10.3.0-V2026.4`.
- **`l2gen` runs on this Mac.** A box of 101 × 101 pixels takes 12 s
  (14 scans/s). The output grid matches the NASA grid exactly
  (|Δlat|, |Δlon| = 0 over the box), so the fitted pixel is at the same
  place in both files.

**The pair's own offset** (NASA L2, from the cache; cycle 33 minus
cycle 32):

| λ (nm) | 33 − 32 (10⁻⁵ sr⁻¹) | its 1σ (10⁻⁵) | implied Δbb (10⁻⁴ m⁻¹) | sample near − far | sample mid − low |
|---|---|---|---|---|---|
| 413 | 223 | 71 | 12.1 | | |
| 442 | 182 | 50 | 8.4 | 129 | 56 |
| 490 | 121 | 29 | 5.2 | | |
| 555 | 72 | 14 | 7.5 | 31 | 26 |
| 586 | 59 | 12 | 12.3 | | |
| 620 | 42 | 13 | 23.2 | 16 | 10 |
| 672 | 28 | 12 | 26.3 | 6.0 | 5 |
| red continuum | 34 | | | 4–6 | |

| power-law index | this pair | sample near − far | sample mid − low |
|---|---|---|---|
| 413–586 nm | −3.8 ± 0.3 | −6.1 ± 0.1 | −3.4 ± 0.2 |
| 413–672 nm | −4.1 ± 0.2 | −6.5 ± 0.1 | −4.7 ± 0.2 |

- **This pair's offset is 1.4–6 times the sample's.** The factor is 1.4 at
  442 nm, 2.3 at 555 nm and 5–6 in the red continuum. Its index over
  413–586 nm (−3.8) is close to the mid − low sample (−3.4), and flatter
  than the near − far sample (−6.1).
- **Its implied Δbb is not flat.** It is 5–8 × 10⁻⁴ m⁻¹ from 442 to
  555 nm, and rises to 2.3–2.6 × 10⁻³ in the red. Argo bbp(700) here is
  6 × 10⁻⁴ m⁻¹. So in the red the offset is larger than a flat extra
  backscatter would give. This is the excess that made R = 3.63.
- The 1σ above is from the two spectra's uncertainties in the fit
  chains, added in quadrature.

**The problem: `getanc` cannot reach `oceandata.sci.gsfc.nasa.gov`.**

- `getanc` asks
  `https://oceandata.sci.gsfc.nasa.gov/api/anc_data_api/?filename=<L1B>`
  for the ancillary files and times out.
- From this Mac, on 16 December at 00:10 PST, `oceandata.sci.gsfc.nasa.gov`
  and `oceancolor.gsfc.nasa.gov` time out on ports 80 and 443, inside and
  outside the Claude sandbox. The Earthdata hosts
  (`obdaac-tea.earthdatacloud.nasa.gov`, `urs.earthdata.nasa.gov`) and the
  wider internet answer.
- I cannot tell whether this is an outage at GSFC or a block on this
  network.
- **The files NASA used:**
  - OBPG's reformatted MERRA-2 files: `GMAO_MERRA2.<time>.MET.nc`,
    `.PROFILE.nc` and `.AER.nc`;
  - the CMC 0.1° SST and ice file.
- **The cloud catalogue does not have the MERRA-2 files.** I searched CMR
  under the OB.DAAC providers and found none. The CMC SST is in PO.DAAC
  (`CMC0.1deg-CMC-L4-GLOB-v3.0`).
- **A background loop retries `getanc` for both cycles every 10 min, for
  up to 3 h.**

**A test run with climatology (not a baseline).** To check the
processing, I ran `l2gen` without the ancillary par file (run
`clim_test`). It then uses its climatologies for met, ozone and aerosol.

| at the fitted pixel | cycle 33, ours − NASA (10⁻⁵ sr⁻¹) | cycle 32, ours − NASA |
|---|---|---|
| 442 nm | −18.6 | −1.8 |
| 555 nm | −13.6 | −2.0 |
| 620 nm | −10.4 | −1.6 |
| 672 nm | −6.6 | −1.0 |
| `aot_865` | 0.055 (NASA 0.047) | 0.078 (NASA 0.075) |
| `angstrom` | 1.24 (NASA 1.21) | 1.22 (NASA 1.21) |
| `l2_flags` | PRODWARN (NASA: PRODWARN, ABSAER) | PRODWARN (NASA: PRODWARN, ABSAER) |

- As expected, this run does not reproduce the L2. Cycle 33 changes about
  ten times more than cycle 32.
- **The pair's offset survives the change of all the ancillary inputs.**
  With climatology, 33 − 32 is 166, 61, 33 and 22 × 10⁻⁵ sr⁻¹ at 442, 555,
  620 and 672 nm. With NASA's inputs it is 182, 72, 42 and 28. That is
  80–90 % of the offset. This is only a hint, not a test, and the
  baseline must come first.
- **ABSAER disappears without the MERRA-2 aerosol file**, at both pixels.
  The absorbing-aerosol test (`absaer_opt=2`) uses it.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_run.py download 3902641 33     # L1B (CMR lookup) and NASA L2
python l2gen_run.py run 3902641 33 <run>     # writes runs/<run>/l2gen.par
python l2gen_run.py compare 3902641 33 <run>
# or, by hand, in bash:
source papers/bbp/ocssw_env.sh
cd $PAB_DATA_DIR/scrutinize/3902641_33/runs/<run> && l2gen par=l2gen.par
```

**Update, 03:50 PST.** All 18 retries failed (00:11–03:38, every 10 min,
both cycles): each was the same connect timeout on
`oceandata.sci.gsfc.nasa.gov:443`. getanc is no longer needed:

- The NASA L2 records the exact ancillary files it used
  (`processing_control/input_parameters`). The pair needs 14 files: 12
  MERRA-2 (MET, PROFILE and AER, 6 per day) and 2 CMC SST.
- **The 2 CMC SST files are already here.** PO.DAAC
  (`CMC0.1deg-CMC-L4-GLOB-v3.0`) serves them under the same names. They are
  in `$PAB_DATA_DIR/scrutinize/anc_files/`.
- **The 12 MERRA-2 files exist only on oceandata.** The new script
  `papers/bbp/Analysis/py/fetch_anc.sh` fetches them with curl and
  `~/.netrc`.
- **New step `nasaanc`** in `l2gen_run.py`. It writes `anc/l2gen.anc` from
  the NASA list, pointing at `anc_files/`. If a file is missing, it stops
  and lists the missing names.

**Next, once the MERRA-2 files are in `anc_files/`:**

```
cd papers/bbp/Analysis/py
for c in 33 32; do
  python l2gen_run.py nasaanc 3902641 $c
  python l2gen_run.py run 3902641 $c baseline
  python l2gen_run.py compare 3902641 $c baseline
done
```

1. Check the baseline against the 2 × 10⁻⁶ quantization and the 10 % rule.
2. Make the difference spectrum beside the pair's offset.

**Questions for you:**

- L1. **On the CA workstation**, run `bash fetch_anc.sh /some/dir` (it needs
  Earthdata credentials in `~/.netrc`). Then copy the 12 files to `$PAB_DATA_DIR/scrutinize/anc_files/` on this laptop and tell me.
  Or, if the workstation has OCSSW and the data, run prompt 7 there with
  the same commands.
>A. Done (2026-12-16); the 12 files were copied into `anc_files/`.

#### 2. The baseline reproduces the NASA L2 (2026-12-16)

The run used NASA's own ancillary files: the `nasaanc` step, with the 12
MERRA-2 files fetched on the CA workstation and the 2 CMC files from
PO.DAAC. It covered the 101 × 101 box around each fitted pixel, with the
OCI defaults and `suite=AOP`. Each run took 12 s.

**Result: the run reproduces the L2 to within its quantization, so the
first branch of the acceptance rule applies.** The 10 % rule is not needed.

| | cycle 33 (`back` 6°) | cycle 32 (`back` 46°) |
|---|---|---|
| Fitted pixel: largest \|ours − NASA\| | 2.0 × 10⁻⁶ sr⁻¹ (361 and 643 nm only) | 0 at all 172 bands |
| Box: pixels valid in both | 9,874 of 10,201 | 9,280 of 10,201 |
| Box: valid masks identical | yes | yes |
| Box: largest \|ΔRrs\| | 2.0 × 10⁻⁶ (one step) | 2.0 × 10⁻⁶ |
| Box: Rrs values that differ at all | 1.1 % | 0.3 % |
| `aot_865`, `angstrom` | equal at the pixel; ≤ 1 × 10⁻⁴ in the box | the same |
| `l2_flags` | equal at the pixel (PRODWARN, ABSAER) | the same |
| Box: flag differences | 4 pixels, STRAYLIGHT | 7 pixels, STRAYLIGHT |

- **Size of the residual.** A one-step difference (2 × 10⁻⁶) is under 1 %
  of the pair's offset at every band: the smallest of the offsets above is
  28 × 10⁻⁵ at 672 nm. So no difference spectrum is needed beside the
  offset. Our OCSSW V2026.4 (msl12 10.3.0) and NASA's 10.1.0-V2026.2 give
  the same Rrs for these granules.
- **STRAYLIGHT is a box-edge effect.** All 11 pixels lie within one pixel
  of the box border. The flag is set from the cloud mask of a window
  around each pixel, and a subset run does not see clouds beyond its edge.
  NASA sets the flag at these pixels and we do not. It does not touch
  either fitted pixel, which is 50 pixels from every edge.
- **What this says about entry 1's climatology test.** The only difference
  between that run and this one is the ancillary input. So its changes
  (−18.6 × 10⁻⁵ at 442 nm for cycle 33, −1.8 × 10⁻⁵ for cycle 32) come
  entirely from the ancillary data. Cycle 33's Rrs is about ten times more
  sensitive to the meteorology and aerosol inputs than cycle 32's. Prompt
  10's switches may pick this up.
- **The pair's offset is therefore exactly NASA's:** 182, 72, 42 and
  28 × 10⁻⁵ sr⁻¹ at 442, 555, 620 and 672 nm. Prompts 8 and 10 can start
  from `runs/baseline/l2gen.par`.
- **The limit of this pair (from the prompt).** Cycle 32 sits at `back`
  46°, inside the 40–50° range where the far group still carries part of
  the offset. The pair's difference may therefore understate the full
  offset. The second pair (prompt 9) has its reference at 55°.

**Prepared for prompt 9 (second pair, 3902641/41 and /40):**

- Downloaded the two NASA L2 files into `3902641_{41,40}/nasa/`.
- Read their ancillary list: 12 more MERRA-2 files and 2 CMC files.
- Fetched the 2 CMC files into `anc_files/` from PO.DAAC.
- Added the 12 MERRA-2 names to `fetch_anc.sh`. Rerunning it on the
  workstation fetches only those.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_run.py nasaanc 3902641 33       # anc/l2gen.anc from the NASA list
python l2gen_run.py run 3902641 33 baseline
python l2gen_run.py compare 3902641 33 baseline
```

**Questions for you:**

- L2. **Before prompt 9**, can you rerun `bash fetch_anc.sh <same dir>` on
  the workstation and copy the 12 new MERRA-2 files (20250629 and
  20250630) into `anc_files/`? Nothing else needs the workstation;
  prompts 8 and 10 run here.
>A.  I have downloaded those 12 additional files and copied them into `anc_files/`.

#### 3. The atmospheric-correction budget of pair 33/32 (2026-12-16)

All 14 files for pair 41/40 are now in `anc_files/` (your answer to L2),
so prompt 9 can run on this Mac.

**Code and runs.**

- New module `papers/bbp/Analysis/py/l2gen_budget.py`. The pair is an
  argument: `python l2gen_budget.py <wmo> <near> <far> [run|report]`.
  Prompt 9 calls it with `3902641 41 40`.
  - It is a separate module, not part of `fig_atmcorr.py`, because it
    needs `l2gen_run.py`, which already imports `fig_atmcorr`.
- **Three runs per cycle** (`runs/budget_{a,b,c}/`).
  - l2gen refuses more than 1,000 products per file. With 195 visible
    bands per term, the terms had to be split.
  - Each run uses the baseline's par file and ancillary files. The code
    checks that every budget run gives the baseline's Rrs exactly.
- **Product names checked against this OCSSW's `product.xml`.**
  - Per-band terms must be requested with a band suffix, `_vvv` for all
    visible bands. A bare name such as `rhot` fails. (`Rrs` works bare
    because its entry is defined differently.)
  - Your guesses were right except `aer_ratio`, which is `aer_model_ratio`.
  - I used `Lt` instead of `rhot`, so every term is a radiance.
  - Added `tg_sol`, `tg_sen`, `tLf` (whitecaps), `Lw`, `nLw` and `Es`,
    which the conversion needs.
  - `F0` and `fsol` cannot be written by this l2gen. `F0` has an unknown
    catalogue ID, and `fsol` has a netCDF type the writer rejects. Es
    replaces both.

**The conversion to Rrs units, and the check.** The OCSSW source is not
installed, so I found the budget empirically from the products at the
pixel:

```
Lt' = Lt / (tg_sol tg_sen polcor)              gas- and polarization-corrected TOA
Lw  = tg_sol (Lt' − Lr − La − TLg − tLf) / t_sen
nLw = Lw brdf / (t_sol tg_sol μ0 f_sol),   Rrs = nLw / F0,   Es = F0 f_sol μ0 t_sol tg_sol
⇒  X_Rrs = X · tg_sol · brdf / (t_sen · Es)     for every TOA radiance term X
    Rrs  = Lt'_Rrs − Lr_Rrs − La_Rrs − TLg_Rrs − tLf_Rrs
```

- `Lt` already includes the vicarious gain: the gain that closes the Lw
  equation is 1.000.
- The Lw formula matches l2gen's `Lw` (median ratio 1.0000, 5–95 % range
  0.996–1.004).
- **Rrs rebuilt from the terms matches l2gen's Rrs to within
  0.43 × 10⁻⁵ sr⁻¹ over 400–700 nm, for both cycles.** That is 0.2 % of
  the offset at 442 nm. The residual includes l2gen's Raman correction,
  which the rebuild leaves out.
- The pair's offset index comes out at −3.79 ± 0.33 (413–586 nm, 57
  gas-free bands), the same as in prompt 7.

**Figure:** `figs/fig_atmcorr_budget_3902641.png`.

- (a, b): the terms of each cycle in Rrs units, with Rrs, the rebuilt Rrs
  and the |offset|.
- (c): the multiplicative factors.
- (d): cycle 33 − cycle 32 for every term, with the offset and two scaled
  curves. The additive terms are differenced directly. Each factor is
  shown as the ΔRrs its near/far ratio makes on the mean spectrum.

**Each term as a fraction of the corrected TOA radiance Lt′:**

| | 442 | 555 | 670 nm |
|---|---|---|---|
| 33 Rayleigh Lr | 0.772 | 0.714 | 0.642 |
| 33 aerosol La | 0.082 | 0.186 | 0.319 |
| 33 water | 0.146 | 0.101 | 0.040 |
| 32 Rayleigh Lr | 0.770 | 0.708 | 0.631 |
| 32 aerosol La | 0.120 | 0.227 | 0.357 |
| 32 water | 0.110 | 0.065 | 0.012 |

- Glint (`TLg`) and whitecaps (`tLf`) are exactly zero at both pixels.
  `glint_coef` is 4 × 10⁻¹⁴ at the `back` 6° pixel: near-backscatter
  pixels are far from the glint.
- The gas correction (1 − tg_sol·tg_sen) is 0.010, 0.067 and 0.033 for
  cycle 33 at the three bands, and similar for cycle 32. It is small in the
  gas-free bands.
- |polcor − 1| ≤ 2 × 10⁻⁴.

**Aerosol choices:**

| | 33 (`back` 6°) | 32 (`back` 46°) |
|---|---|---|
| models (index in `aermodels`) | 5 r30f10 and 4 r30f20 | 5 r30f10 and 4 r30f20 |
| `aer_model_ratio` | 0.489 | 0.508 |
| relative humidity | 28.7 % | 25.3 % |
| `aot_865` | 0.047 | 0.075 |
| `aot` 442 / 555 / 670 | 0.105 / 0.079 / 0.063 | 0.170 / 0.128 / 0.101 |
| `angstrom` | 1.213 | 1.208 |

Both cycles get the same two models: the lowest humidity family (RH 30 %),
with 10–20 % fine mode. The mixing ratio and α are nearly the same. The
near cycle has 40 % less aerosol, and its aerosol term in Rrs units is
smaller at every band. The model index is read as 0-based into the
`aermodels` list of `msl12_defaults.par`. I did not verify that from the
source, but either reading gives the same family.

**By how much each term of cycle 33 would have to be wrong to make the
offset** (+ means the true value is larger):

| term | 442 | 555 | 670 nm | spread |
|---|---|---|---|---|
| Lt′ (TOA) | −3.0 % | −3.3 % | −2.8 % | ×1.2 |
| Rayleigh Lr | +3.9 % | +4.6 % | +4.3 % | ×1.2 |
| aerosol La | +37 % | +18 % | +8.7 % | ×4.3 |
| t_sen or t_sol | +26 % | +48 % | +230 % | ×8.7 |
| brdf | −21 % | −32 % | −70 % | ×3.3 |
| glint, whitecaps | zero, so cannot be the cause | | | |

**Power-law index over 413–586 nm (gas-free), in Rrs units:**

| | cycle 33 | cycle 32 | \|33 − 32\| |
|---|---|---|---|
| offset | −3.79 ± 0.33 (log-log −3.77) | | |
| Lt′ | −4.37 | −4.40 | −4.96 |
| Lr | −4.76 | −4.80 | −5.78 |
| La | −0.79 | −1.60 | −3.63 |
| Rrs | −5.52 | −6.17 | |

**BRDF factor:**

| | 442 | 555 | 670 nm |
|---|---|---|---|
| brdf, 33 | 0.966 | 0.969 | 0.972 |
| brdf, 32 | 0.991 | 1.000 | 1.004 |
| ratio − 1 | −2.5 % | −3.0 % | −3.2 % |
| ΔRrs it makes (×10⁻⁵) | −19.7 | −5.7 | −0.9 |
| offset (×10⁻⁵) | +182 | +72 | +29 |

The BRDF factor of the near cycle is 2.5–3.2 % lower. That changes Rrs by
−11 %, −8 % and −3 % of the offset, the **opposite sign**. To explain the
offset, the BRDF factor would have to be wrong by 21–70 % (table above).
So a BRDF error is excluded as the cause, but the factor is large enough
to count: without it, the offset would be about 10 % larger in the blue.

**What it means:**

- **Only the Rayleigh term or the TOA radiance as a whole can make the
  offset with one percentage at every band:** about +4 % on Lr, or −3 % on
  Lt′, in the near cycle.
  - Panel (d) shows 4.3 % of Lr(33) and 3.1 % of Lt′(33) lying on the
    offset from 400 to about 650 nm. Both indices, −4.8 and −4.4, are
    close to the offset's −3.8.
  - Above 650 nm the offset falls below both curves.
- **Aerosol, transmittances, BRDF, glint, whitecaps and polarization are
  disfavoured for this pair.**
  - The aerosol term is too flat: its index is −0.8, and the percentage it
    would need changes by ×4 across the bands.
  - The transmittances and BRDF would need errors of 20–230 %.
  - Glint and whitecaps are zero, and polcor is within 2 × 10⁻⁴ of 1.
- **This pair cannot tell Rayleigh from TOA.** Their shapes are nearly the
  same.
- **A calibration (gain) error alone would cancel in the pair.** Lt′ is
  almost the same in both cycles: 0.092 against 0.097 sr⁻¹ at 400 nm in
  Rrs units. So the error would have to apply to one geometry and not the
  other. Two candidates:
  - a Rayleigh error that depends on the scattering angle near
    backscatter;
  - a radiance error that depends on the scan position. Cycle 33 is
    mid-swath (`iy` 779) and cycle 32 is at the low edge (`iy` 236), so
    `back` and scan position change together in this pair.
- **The second pair will not separate them either.** Pair 41/40 has the
  same arrangement (mid-swath against low edge).
- These are the readings of a single pair. They are not yet a result.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_budget.py 3902641 33 32 run       # 3 runs × 2 cycles, 12 s each
python l2gen_budget.py 3902641 33 32 report    # figure + the numbers above
```

**Questions for you:**

- L3. **Rayleigh against TOA.** Should prompt 10 get a run that separates
  them? Two options:
  - Scale the surface pressure by about 4 % for cycle 33 (with
    `pressure=`), which changes Lr alone, and see whether the offset goes.
  - Find a pair with the near and far cycles at the same scan position, so
    that only `back` changes.

  The first takes minutes. The second needs a search of the matchup table.
>A.  Let us do both, but in separate prompts.  Modify our prompts accordingly.

#### 4. The second pair, 41/40, and the two pairs compared (2026-12-16)

**Prompts changed (L3).** Two new prompts after prompt 9:

- **New prompt 10, the Rayleigh test.** The near cycle of each pair is
  run with the surface pressure scaled so that Lr rises by the percentage
  prompt 8 found, and by half that. The far cycle gets the same scaling as
  a control. The budget products are kept, so the knock-on change in the
  aerosol is visible. The prompt states that a closed offset shows only
  that an Lr error of that size would explain it.
- **New prompt 11, a pair at the same scan position.**
  - It searches the matchup table for two matchups of one float with
    `back` < 20° and > 50°, columns within about 50 pixels, and Argo
    bbp(700) within 10 %.
  - It lists the candidates and fetches the CMC files, then stops for you
    to fetch the MERRA-2 files.
  - After that it repeats prompts 7 and 8 and compares all three pairs.
- **Renumbered:** the switches are now prompt 12 (on every pair, the third
  included) and the report is prompt 13.
- **References updated:**
  - the report placeholder now points to prompt 13;
  - "prompts 8 and 10 must explain" now reads 8, 10 and 12;
  - the introduction says "two or three pairs".
  - Older Q&A and log entries keep their original prompt numbers.

**Baseline (as prompt 7).**

- Downloaded the two L1B files (1.84 and 1.85 GB, 1.5 min each).
- `nasaanc` found all 14 ancillary files.
- Each run took 10–12 s.

| | cycle 41 (`back` 18°) | cycle 40 (`back` 55°) |
|---|---|---|
| Fitted pixel: largest \|ours − NASA\| | one step (2.0 × 10⁻⁶; 3 bands) | one step (1 band) |
| `aot_865`, `angstrom`, `l2_flags` at the pixel | equal (0.0463, 1.384, PRODWARN) | equal (0.0340, 1.198, PRODWARN) |
| Box: valid masks identical | yes (9,329 pixels) | yes (7,307 pixels) |
| Box: largest \|ΔRrs\| | one step | 6.6 × 10⁻⁵, at 1 pixel |
| Box: flag differences | 11 pixels, STRAYLIGHT, all at the border | 28 STRAYLIGHT at the border; 2 PRODWARN |

- **Accepted on quantization.** `compare_report` counts "169 of 172 bands
  within 2e-06" only because one stored step is 2.0005 × 10⁻⁶. Every band
  is within one step.
- **Cycle 40 has two pixels with real differences**, 29 and 45 pixels
  from the fitted pixel. The larger, 6.6 × 10⁻⁵, has α 1.030 against
  NASA's 1.058, and NASA sets PRODWARN there but we do not. That is a
  different aerosol retrieval at that one pixel. Something outside our box
  probably affects it there (as with STRAYLIGHT). It does not touch the
  fitted pixel.

**This pair's offset** (Rrs(41) − Rrs(40), the same as NASA's), beside
pair 33/32:

| | 413 | 442 | 490 | 555 | 620 | 672 nm | red cont. | index 413–586 | index 413–672 |
|---|---|---|---|---|---|---|---|---|---|
| 41 − 40 (10⁻⁵ sr⁻¹) | 200 | 149 | 99 | 64 | 38 | 23 | 29 | −3.98 ± 0.40 | −4.15 ± 0.29 |
| 33 − 32 | 223 | 182 | 121 | 72 | 42 | 28 | 34 | −3.79 ± 0.33 | −4.12 ± 0.24 |
| ratio | 0.90 | 0.82 | 0.82 | 0.88 | 0.90 | 0.82 | 0.86 | | |
| σ of one pair (Rrs_unc, added in quadrature) | 72 | 51 | 30 | 14 | 12 | 11 | | | |

- **Implied Δbb** (cycle 40 as the reference, Argo bbp(700)
  6.8 × 10⁻⁴): 11.9, 7.3, 4.5 and 7.7 × 10⁻⁴ m⁻¹ at 413, 442, 490 and
  555 nm. Pair 33/32 gives 12.0, 8.4, 5.1 and 7.5.
  - In the red it is 40 and 58 × 10⁻⁴ at 620 and 672 nm, against 23 and
    26 for pair 33/32.
  - That rise is not physical. Cycle 40's red Rrs is nearly zero
    (4 × 10⁻⁵ at 672 nm, 0 at 698 nm), so the Gordon inversion has almost
    nothing to work from.
- Argo bbp(700) agrees to 1 % (prompt: 1 %).

**Do the two offsets differ as "What we know so far" predicts?** Two
effects pull in opposite directions:

- **The weaker near cycle.** At `back` 18° (bin 10–20°) the sample's
  offset is 1/1.47, 1/1.14 and 1/1.84 of its 0–10° value at 442 nm,
  555 nm and the red continuum. On that alone, pair 41/40 should be about
  0.68, 0.88 and 0.54 of pair 33/32.
- **The cleaner reference.** Pair 33/32's reference at 46° still carries
  about 14 × 10⁻⁵ at 555 nm. Pair 41/40's reference at 55° is clean,
  which makes it relatively larger. At 555 nm the two effects predict a
  ratio of about (72 + 14)/1.14/72 ≈ 1.05.
- **Observed: 0.82 at 442 nm, 0.88 at 555 nm, 0.86 in the red continuum.**
  The blue and green fall within what the sample predicts. The red
  continuum falls less than predicted (0.86 against about 0.6). The shapes
  are the same: the indices agree within 0.2, inside 1σ.
- **A single pair cannot test this sharply.** Its σ is about 30 % of the
  offset at 442 nm, and the sample ratios have wide intervals (0–10°:
  1.25–1.98 at 442 nm). What can be said: **the two pairs have the same
  shape and sizes within 20 %, as expected from a `back` dependence that
  levels off below 20°, but they do not measure that dependence.**

**Budget (as prompt 8):** `figs/fig_atmcorr_budget_3902641_41_40.png`.

- Rrs rebuilt from the terms closes to within 0.42 × 10⁻⁵ sr⁻¹ over
  400–700 nm.

| | 41: 442 | 555 | 670 | 40: 442 | 555 | 670 nm |
|---|---|---|---|---|---|---|
| Lr / Lt′ | 0.773 | 0.720 | 0.650 | 0.833 | 0.814 | 0.785 |
| La / Lt′ | 0.083 | 0.183 | 0.321 | 0.063 | 0.125 | 0.210 |
| water / Lt′ | 0.144 | 0.097 | 0.029 | 0.103 | 0.061 | 0.004 |
| 1 − tg_sol·tg_sen | 0.010 | 0.060 | 0.029 | 0.013 | 0.076 | 0.037 |
| brdf | 0.982 | 0.985 | 0.987 | 0.994 | 1.005 | 1.011 |

- Glint and whitecaps are again zero at both pixels, and |polcor − 1| ≤
  2.5 × 10⁻⁴.

| aerosol | 41 (`back` 18°) | 40 (`back` 55°) |
|---|---|---|
| models | r30f10 / r30f20, ratio 1.000 | r30f10 / r30f20, ratio 0.478 |
| relative humidity | 36.6 % | 29.8 % |
| `aot_865` | 0.046 | 0.034 |
| `aot` 442 / 555 / 670 | 0.117 / 0.086 / 0.066 | 0.076 / 0.058 / 0.046 |
| `angstrom` | 1.384 | 1.198 |
| ABSAER | no | no |

**By how much each term of the near cycle would have to be wrong:**

| term | pair 41/40: 442 | 555 | 670 nm | pair 33/32: 442 | 555 | 670 nm |
|---|---|---|---|---|---|---|
| Lt′ | −2.6 % | −3.0 % | −2.5 % | −3.0 % | −3.3 % | −2.8 % |
| Lr | +3.4 % | +4.2 % | +3.8 % | +3.9 % | +4.6 % | +4.3 % |
| La | +31 % | +17 % | +7.7 % | +37 % | +18 % | +8.7 % |
| t_sen or t_sol | +22 % | +46 % | +560 % | +26 % | +48 % | +230 % |
| brdf | −18 % | −31 % | −85 % | −21 % | −32 % | −70 % |

| power-law index, 413–586 nm | pair 41/40 | pair 33/32 |
|---|---|---|
| offset | −3.98 ± 0.40 | −3.79 ± 0.33 |
| Lt′ (near) | −4.41 | −4.37 |
| Lr (near) | −4.77 | −4.76 |
| La (near) | −0.95 | −0.79 |

- **BRDF factor:** 2.0 % lower for cycle 41 than for cycle 40 (1.3–2.4 %
  across the bands). It changes Rrs by −9.4, −3.4 and −0.4 × 10⁻⁵ at 442,
  555 and 670 nm. That is 6 %, 5 % and 2 % of the offset, with the
  opposite sign. In pair 33/32 it was 11 %, 8 % and 3 %.
- Panel (d) shows 2.7 % of Lt′(41) and 3.7 % of Lr(41) lying on the offset
  from 400 nm out to 720 nm, better than in pair 33/32.

**Which budget terms differ between the cycles in both pairs, and which in
one:**

| | pair 33/32 | pair 41/40 | in both? |
|---|---|---|---|
| Offset size and shape | 182 / 72 / 28; −3.8 | 149 / 64 / 23; −4.0 | **yes, the same within 20 %** |
| % of the near cycle's Lr that makes the offset | +3.9 to +4.6, flat | +3.4 to +4.2, flat | **yes** |
| % of the near cycle's Lt′ that makes the offset | −2.8 to −3.3, flat | −2.5 to −3.0, flat | **yes** |
| Near has the lower BRDF factor | −2.5 to −3.2 % | −1.3 to −2.4 % | yes, against the offset both times |
| Near has the smaller Lr and Lt′ in Rrs units | yes | yes (more so) | yes. Geometry, not error |
| Same aerosol model family (r30f10/f20) | yes | yes | yes. It cannot make a difference |
| Near has less aerosol (`aot_865`) | 0.047 vs 0.075 | **0.046 vs 0.034: more** | **no, opposite** |
| Near minus far La in Rrs units at 442 nm | −259 × 10⁻⁵ | **+65 × 10⁻⁵** | **no, opposite** |
| Near has higher α | no (1.213 vs 1.208) | yes (1.384 vs 1.198) | no |
| ABSAER at the pixel | both cycles | neither | no |
| Near mid-swath, far at the low edge | `iy` 779 / 236 | `iy` 557 / 131 | yes. A confound |

- **The aerosol differences go opposite ways in the two pairs, while the
  offset is the same.** In pair 33/32 the near cycle has 40 % less
  aerosol; in pair 41/40 it has 36 % more. Neither α nor ABSAER is shared.
  So the aerosol retrieved at the pixel cannot be what makes the offset in
  both, unless the error is in the transfer of the NIR aerosol to the
  visible, which these numbers cannot see.
- **What both pairs share** is the same fractional requirement on Lr (or
  Lt′): about +4 % on Lr, flat to within ±10 % from 442 to 670 nm, and the
  scan-position confound. Prompts 10 and 11 test those two.
- **One more observation.** The percentage of Lr needed is about the same
  at `back` 18° (+3.4 to +4.2 %) as at 6° (+3.9 to +4.6 %). A Rayleigh
  error near backscatter would have to stay about as large out to 18°.
  The sample says the offset at 10–20° is 0.7–0.9 of the 0–10° value,
  which fits that.

**Code changes.**

- `l2gen_budget.py` now has `pair_report`: geometry, offset, σ, implied
  Δbb, the red continuum (`fig_offset.RED_CONT_BANDS`) and the indices
  over 413–586 and 413–672 nm. It reproduces the numbers of prompt 7 for
  pair 33/32.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_run.py download 3902641 41        # and 40
python l2gen_run.py nasaanc 3902641 41
python l2gen_run.py run 3902641 41 baseline
python l2gen_run.py compare 3902641 41 baseline
python l2gen_budget.py 3902641 41 40 run
python l2gen_budget.py 3902641 41 40 report
```

#### 5. The Rayleigh test: pressure raised in the near cycle (2026-12-16)

**Setup.**

- **Pressure at the fitted pixels** (written by l2gen in a probe run with
  the baseline par file; the product `pressure`, in hPa):

  | cycle | 33 | 32 | 41 | 40 |
  |---|---|---|---|---|
  | pressure (hPa) | 1018.9 | 1017.7 | 1015.2 | 1016.4 |
  | wind (m s⁻¹) | 1.1 | 2.7 | 2.9 | 2.4 |

  The low winds explain why the whitecap term was zero in prompt 8. Some
  pixels in each box are at 800–880 hPa, which points to high ground
  inside the box. They do not matter, because `pressure=` sets one value
  for the box and only the fitted pixel is used.
- **Runs** (each keeps the budget products; tags `_ray_full` and
  `_ray_half`):
  - near cycle with pressure × (1 + f), f = the Lr percentage of prompt 8
    at 442 nm;
  - near cycle with f/2;
  - far cycle with f (control).
- **The Lr change came out within 4 % of the target**, so f was not
  rescaled. Pressure was raised by 3.94 % for 33 and 3.37 % for 41. Lr
  at 442 nm rose by:

  | | pair 33/32 | pair 41/40 |
  |---|---|---|
  | target | +3.94 % | +3.37 % |
  | near, full | +3.80 % | +3.26 % |
  | near, half | +1.90 % | +1.63 % |
  | far control | +3.70 % | +3.07 % |

- New module `papers/bbp/Analysis/py/l2gen_rayleigh.py` (`run`,
  `report`). The f values are in `$PAB_DATA_DIR/scrutinize/rayleigh_f.json`.
- `l2gen_budget.run_budget` and `read_budget` now take a tag and extra par
  options. `aot_865` and `pressure` were added to the budget products.

**Figure:** `figs/fig_atmcorr_rayleigh_3902641.png`. One panel per pair,
showing:

- the offset ± σ;
- the change of the near cycle's Rrs for each run;
- what remains;
- the control.

**Results (10⁻⁵ sr⁻¹):**

| | 442 | 555 | 620 | 672 nm |
|---|---|---|---|---|
| **pair 33/32**: offset | 182 | 72 | 42 | 28 |
| ΔRrs(33), full (Lr +3.8 %) | −125 | −34 | −15 | −8 |
| fraction of the offset removed | **0.69** | 0.47 | 0.37 | **0.28** |
| remaining | 57 | 39 | 27 | 20 |
| ΔRrs(33), half (Lr +1.9 %) | −52 | −12 | −4 | −1 |
| fraction removed | 0.29 | 0.16 | 0.10 | 0.04 |
| control: ΔRrs(32), full | −117 | −27 | −10 | −4 |
| 33 − 32 with both raised | 174 | 66 | 37 | 24 |
| **pair 41/40**: offset | 149 | 64 | 38 | 23 |
| ΔRrs(41), full (Lr +3.3 %) | −106 | −29 | −13 | −7 |
| fraction removed | **0.71** | 0.45 | 0.35 | **0.31** |
| remaining | 43 | 35 | 24 | 16 |
| ΔRrs(41), half (Lr +1.6 %) | −60 | −18 | −9 | −6 |
| fraction removed | 0.40 | 0.29 | 0.24 | 0.25 |
| control: ΔRrs(40), full | −107 | −25 | −10 | −4 |
| 41 − 40 with both raised | 149 | 60 | 34 | 19 |

**Change of each term in the near cycle, full run (Rrs units,
10⁻⁵ sr⁻¹):**

| | 442 | 555 | 620 | 672 nm |
|---|---|---|---|---|
| 33: ΔLr | +198 | +61 | +36 | +25 |
| 33: ΔLa | −45 | −29 | −23 | −20 |
| 33: ΔLt′ (via the gas and transmittance terms) | +28 | −2 | −3 | −3 |
| 41: ΔLr | +165 | +50 | +30 | +20 |
| 41: ΔLa | −32 | −22 | −18 | −15 |
| 41: ΔLt′ | +27 | −1 | −2 | −2 |

**Aerosol retrieved:**

| run | `aot_865` | α | models, ratio |
|---|---|---|---|
| 33 baseline | 0.0466 | 1.213 | r30f10/r30f20, 0.489 |
| 33 full | 0.0443 | 1.058 | r30f10/r30f20, 0.000 |
| 33 half | 0.0452 | 1.080 | r30f10/r30f20, 0.064 |
| 32 baseline | 0.0754 | 1.208 | r30f10/r30f20, 0.508 |
| 32 full | 0.0762 | 1.099 | r30f10/r30f20, 0.140 |
| 41 baseline | 0.0463 | 1.384 | r30f10/r30f20, 1.000 |
| 41 full | 0.0445 | 1.306 | r30f10/r30f20, 0.804 |
| 41 half | 0.0456 | 1.374 | r30f10/r30f20, NaN |
| 40 baseline | 0.0340 | 1.198 | r30f10/r30f20, 0.478 |
| 40 full | 0.0351 | 0.986 | **r30f05/r30f10**, 0.841 |

(A ratio of NaN probably means a single model was chosen; I did not check
that.)

**Power-law index over 413–586 nm (gas-free):**

| | offset | −ΔRrs, full | −ΔRrs, half | ΔLr, full | −ΔLa, full | remaining, full |
|---|---|---|---|---|---|---|
| 33/32 | −3.77 | −5.74 | −6.54 | −5.28 | −1.92 | −0.66 |
| 41/40 | −3.96 | −5.73 | −5.21 | −5.32 | −1.59 | −1.00 |

**What it shows:**

- **A larger Lr removes most of the blue offset but only a third of the
  red.**
  - Raising Lr by the full percentage removes 69–71 % of the offset at
    442 nm, but 45–47 % at 555 nm and 28–31 % at 672 nm.
  - The change is steeper than the offset (index −5.7 against −3.8 to
    −4.0). It overshoots nowhere, but leaves a positive remainder that is
    much flatter (index −0.7 to −1.0): about 40–55 × 10⁻⁵ from 400 to
    550 nm, falling to about 10 × 10⁻⁵ at 720 nm.
  - In 413–586 nm, the remainder is inside ±σ in only 11 and 20 of 70
    bands.
- **Why it falls short: the aerosol retrieval absorbs part of it.**
  - The pressure raises Lr in the NIR as well. l2gen then retrieves less
    aerosol (`aot_865` −5 %, α lower by 0.08–0.16), and La falls by 15–45
    × 10⁻⁵ across the visible.
  - That fall is flat (index −1.6 to −1.9), so it gives back most in the
    red, where the offset is small.
  - Prompt 8's percentages held La fixed. The real chain does not.
- **It is not linear.**
  - The half run removes 0.29 (33/32) and 0.40 (41/40) at 442 nm, against
    0.34–0.36 for exact linearity.
  - The aerosol mixing ratio jumps between runs (0.489 → 0.064 → 0.000 for
    cycle 33), and cycle 40's control even moves to a coarser model pair.
    The aerosol models are chosen in discrete steps, so the response
    cannot be smooth.
- **The control behaves as expected.**
  - Raising the far cycle's pressure by the same f changes its Rrs almost
    as much: −117 against −125 at 442 nm, and −107 against −106.
  - With both cycles raised, the pair's difference stays at 174 against
    182 and 149 against 149 at 442 nm.
  - A uniform pressure change cannot make or remove a difference between
    the geometries.
- **The two pairs respond in the same way**, by fractions within 0.04 of
  each other in the full run.

**What this does and does not show:**

- An Lr error that is the same fraction at every band, NIR included (as
  a pressure error would be), **cannot by itself explain the offset**. It
  can account for the blue part (about 70 %), but it leaves a flat
  remainder of 30–60 % in the green and red.
- An Lr error confined to the visible would leave the aerosol retrieval
  alone, so prompt 8's fixed-La arithmetic would apply. That would close
  the offset by construction. The same holds for a −3 % error in Lt′
  confined to the visible. A Rayleigh error near backscatter need not be
  the same fraction in the NIR as in the blue, so this test does not
  exclude it.
- The test does **not** show that Lr is wrong. The pressure is only a
  handle on Lr.
- The flat remainder (about 40–55 × 10⁻⁵ in the blue-green) is not
  claimed to mean anything yet. It is what is left after a particular
  perturbation, not a measured quantity.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_rayleigh.py run      # probe, then full/half/control × 3 budget runs, both pairs
python l2gen_rayleigh.py report
```

**Questions for you:**

- L4. **Isolating Lr in the visible.** l2gen cannot change Lr in only
  some bands. A run can, though, raise the pressure *and* hold the aerosol
  at its baseline retrieval: fix the models and ratio, and the `aot` at
  the baseline value. That reproduces a visible-only Lr error.
  - Prompt 8's arithmetic says it should close the offset at every band.
    The run would check that the budget arithmetic matches the full chain.
  - It needs the fixed-aerosol options that prompt 12 uses anyway.
  - Should I add it to prompt 12 as the first switch? Or skip it, since
    the answer is nearly known?
>A. Sure, add it to prompt 12 as the first switch.

**Done:** added to prompt 12 as its first item, ahead of the aerosol
switches.

#### 6. A pair at the same scan position (prompt 11, first half)

**Answer in short:** no pair meets the prompt's limits, and the geometry
says why. Two relaxed pairs have bbp(700) and chlorophyll that agree, and
they point opposite ways on the NASA data alone. I recommend
**1902605/309–221**, and suggest running **5905505/206–236** as well. The
MERRA-2 files of both are now in `fetch_anc.sh`; prompt 11 stops here until
they are fetched.

**Why the strict search is empty:**

| matchups | back < 20° | 20–40° | 40–50° | > 50° |
|---|---|---|---|---|
| iy < 300 (low edge) | 0 | 2 | 168 | 531 |
| 300–500 | 0 | 255 | 147 | 56 |
| 500–800 | 296 | 264 | 44 | 9 |
| 800–1000 | 268 | 159 | 21 | 1 |
| > 1000 (high edge) | 26 | 432 | 43 | 7 |

- Near-backscatter views (back < 20°) occur only at iy > 500.
- At those columns, back > 50° needs θ_s near 70° (median 72.7°, 10
  matchups). Back 40–50° needs θ_s of 53–74°.
- So at a fixed scan position, back changes only through θ_s, which means
  through the season. The far cycle is always a winter, high-sun-zenith
  scene, and the two cycles are 70 days or more apart.

**Tiers searched** (all within one float; `l2gen_samescan.py`):

| tier | back limits | max \|Δiy\| | bbp within | pairs |
|---|---|---|---|---|
| strict | < 20°, > 50° | 50 | 10 % | 0 |
| far > 45 | < 20°, > 45° | 80 | 20 % | 7 |
| far > 40 | < 20°, > 40° | 80 | 20 % | 20 |

- All 20 are mid-swath (iy 556–1111), 70–439 days apart.
- In 18 of 20, the Argo chlorophyll differs by more than 25 %, typically
  0.02–0.07 mg m⁻³ in the near (summer) cycle against 0.1–0.45 in the far
  (winter) one. Their blue offsets (300–560 × 10⁻⁵ at 442 nm) are then
  mostly chlorophyll, not geometry.
- The full table is in `$PAB_DATA_DIR/scrutinize/samescan_candidates.txt`.

**The two pairs whose bbp(700) and chlorophyll agree.** Each cell is
near/far. R is PACE/Argo bbp(700). The offsets are NASA Rrs, near minus
far, in 10⁻⁵ sr⁻¹. The two pairs already run are given for reference.

| float | cycles | dates | days | ix | iy | back | θ_s | θ_v | R | bbp(700) ×10⁴ | chl | Δ442 | Δ555 | Δ672 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1902605 | 309/221 | 2026-03-31 / 2025-01-15 | 439 | 1396/400 | 710/722 | 15.7/40.3 | 38.8/64.0 | 23.3/23.7 | 2.20/0.97 | 13.7/12.7 | 0.52/0.45 | 216 | 76 | 18 |
| 5905505 | 206/236 | 2025-10-14 / 2026-06-02 | 231 | 423/891 | 849/802 | 11.7/42.8 | 39.0/65.6 | 30.4/27.4 | 1.09/1.05 | 12.6/12.1 | 0.39/0.43 | −50 | 26 | −10 |
| 3902641 | 33/32 | 2025-06-22 / 06-21 | 1 | 1221/1374 | 779/236 | 6.3/46.4 | 20.0/18.6 | 26.2/45.4 | 3.63/0.92 | 6.1/5.8 | −0.02/−0.02 | 182 | 72 | 28 |
| 3902641 | 41/40 | 2025-06-30 / 06-29 | 1 | 1316/1473 | 557/131 | 17.9/55.3 | 19.6/19.2 | 23.4/55.6 | 2.60/0.62 | 6.7/6.8 | −0.02/−0.02 | 149 | 64 | 23 |

- **1902605/309–221** (Ligurian Sea, 42.6° N, 5.7–6.9° E) looks like the
  reference pairs: R 2.2 against 1.0, offsets 216/76/18. The red continuum
  is 61 against 41 × 10⁻⁵ (41 after scaling the far cycle by the bbp
  ratio), an excess of 20.
- **5905505/206–236** (Tasman Sea, 38–40° S, 166–167° E) shows no
  offset: R 1.09 against 1.05, Δ442 = −50, red continuum 30 against 43.

**Recommendation: 1902605/309–221.**

- The view geometry is the same: iy 710 and 722, θ_v 23.3° and 23.7°.
  Only back (and with it θ_s) changes.
- bbp(700) agrees within 8 % and chlorophyll within 16 %.
- Its NASA data carry the offset, so l2gen can test whether the budget
  again points to Lr or Lt′ at a fixed scan position.
- Against it: 439 days apart, a far `back` of only 40.3°, and a far
  θ_s of 64° (air mass 3.37 against 2.37). Both cycles look close to the
  principal plane (Δφ of −4.8° and 2.1°).

**Why also run 5905505/206–236:** it is the only other clean candidate,
and it has no offset. Two same-position pairs that disagree say more than
one. Its view angles differ by 3° and its iy by 47.

**A population check:** mid-swath matchups (500 < iy < 900, bbp 4–12 ×
10⁻⁴), by back:

| back | n | median R | median θ_s | median red continuum ×10⁵ |
|---|---|---|---|---|
| < 20° | 315 | 1.86 | 24.6 | 30 |
| 20–30° | 151 | 1.69 | 38.0 | 28 |
| 30–40° | 76 | 1.29 | 54.6 | 26 |
| > 40° | 38 | 1.38 | 65.6 | 32 |
| low edge (iy < 300), > 40° | 489 | 1.01 | 25.2 | — |

- At mid-swath, R falls with back but stays at about 1.3–1.4 even beyond
  40°, where the low edge has 1.0. This hints that scan position (or θ_v)
  matters as well as back.
- It is not controlled for θ_s, season or region: the mid-swath far views
  are all winter scenes at θ_s ≈ 65°. Do not read it as a result yet.

**Done so far:**

- NASA L2s downloaded for all four cycles (all V3.2) to
  `$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/nasa/`. L1Bs downloaded too
  (V3, about 1.9 GB each).
- The four CMC files fetched from PO.DAAC into `anc_files/`
  (`python l2gen_run.py cmc <wmo> <cycle>`).
- 24 MERRA-2 names added to `fetch_anc.sh` (6 per cycle; the first 24
  are already present, so the script skips them).

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_samescan.py                  # the candidate report
python l2gen_run.py nasa 1902605 309      # NASA L2 only (also 221; 5905505 206, 236)
python l2gen_run.py ancnames 1902605 309  # the ancillary list of the NASA L2
python l2gen_run.py cmc 1902605 309       # CMC from PO.DAAC
```

**Questions for you:**

- L5. **Fetch the MERRA-2 files.** On the CA workstation run
  `bash fetch_anc.sh` (it skips the 24 files from before) and copy the
  new files into `$PAB_DATA_DIR/scrutinize/anc_files/`. Then I will run
  the baselines and budgets.
>A. I have copied those ancillary files into `$PAB_DATA_DIR/scrutinize/anc_files/`.
- L6. **Which pairs?** Run the recommended pair 1902605/309–221 only, or
  also 5905505/206–236? Its MERRA-2 files are in `fetch_anc.sh` either
  way (12 of the 24 new names). The l2gen runs themselves take about 10 s
  each.
>A. Do both

**Done (L5):** the new files had landed in a nested folder,
`anc_files/anc_files/`. It held the 24 new MERRA-2 files plus byte-identical
copies of the 24 old ones. I moved the 24 new files up one level (no
overwrites). The 24 duplicates are still in `anc_files/anc_files/`; delete
that folder when convenient.

#### 7. The same-scan-position pairs through l2gen (prompt 11, second half)

**Answer in short:**

- **Scan position is not needed for the offset.** 1902605/309–221 has
  both cycles at the same column (iy 710/722, θ_v 23.3°/23.7°). Its offset
  has the same size and shape as the two 3902641 pairs. Its index is −3.97
  ± 0.43, against −3.79 and −3.98.
- **But `back` alone is not enough either.** 5905505/206–236, also at a
  near-fixed column and with a similar change in `back` (12° → 43°), has no
  offset.
- **The budget of 1902605 again points to the Rayleigh/radiance level,
  but not with a flat percentage.** Lr would need +4.2/+4.3/+2.1 % and Lt′
  −3.6/−3.2/−1.3 % at 442/555/670 nm. So the red needs about half the blue
  percentage, where pair 33/32 needed a flat one.
- **One difference stands out:** the three offset pairs have a dry near
  cycle (RH 29–37 %), and the pair without one has RH 98 %. With one null
  pair that is a lead, not a result.

**Prompt 7 check (baselines).** All four baselines reproduce the NASA L2
at the fitted pixel to one quantization step (2 × 10⁻⁶). Bands within that
step: 172/172 (309), 171/172 (221), 171/172 (206), 172/172 (236). Over the
101 × 101 box, the 95th percentile of |diff| is 0 in every band. `aot_865`
and `l2_flags` match exactly.

**Budget closure.** Rebuilt minus product Rrs is at most 0.67 × 10⁻⁵ over
400–700 nm, for all four cycles.

**The four pairs** (offsets are NASA Rrs, near minus far, in 10⁻⁵ sr⁻¹;
the index is the weighted fit over gas-free 413–586 nm; red continuum over
`fo.RED_CONT_BANDS`):

| pair | back | θ_s | iy | Δ442 | Δ555 | Δ620 | Δ672 | index | red cont. | Δ442 / Rrs(far) |
|---|---|---|---|---|---|---|---|---|---|---|
| 3902641/33–32 | 6.3/46.4 | 20.0/18.6 | 779/236 | 182 | 72 | 42 | 28 | −3.79 ± 0.33 | 33.7 | 0.26 |
| 3902641/41–40 | 17.9/55.3 | 19.5/19.2 | 557/131 | 149 | 64 | 38 | 23 | −3.98 ± 0.40 | 29.0 | 0.22 |
| 1902605/309–221 | 15.7/40.3 | 38.8/63.9 | 710/722 | 216 | 76 | 34 | 18 | −3.97 ± 0.43 | 23.8 | 0.91 |
| 5905505/206–236 | 11.7/42.8 | 39.0/65.6 | 849/802 | −50 | 26 | −9 | −10 | (none) | −10.7 | −0.11 |

![](../figs/fig_atmcorr_pairs.png)

- **In absolute terms, the three offsets nearly coincide** from 450 to
  700 nm (panel a). That holds although the Argo bbp(700) of 1902605
  (13 × 10⁻⁴) is twice that of 3902641 (6 × 10⁻⁴), and the geometry
  differs: the 3902641 pairs change scan position at fixed θ_s, and
  1902605 changes θ_s at fixed scan position.
- **As a fraction of Rrs they differ** (panel b): 0.22–0.26 at 442 nm for
  3902641, against 0.91 for 1902605. An additive term of fixed size fits
  this better than a multiplicative one.
- **Below 450 nm 1902605 rises more steeply.** Its weighted index over
  413–672 nm is −4.67 ± 0.34, against −4.12 ± 0.24 and −4.15 ± 0.29 for
  the 3902641 pairs. Its far cycle (221) has an unusually
  low blue: Rrs(442) = 2.37 × 10⁻³ is below Rrs(490) = 3.23 × 10⁻³, at
  chlorophyll 0.45 mg m⁻³. Part of the blue offset may therefore come from
  the far cycle (θ_s 64°, air mass 3.4), not the near one. Not tested.
- **5905505/206–236:** the "offset" changes sign twice and stays within
  about 1σ (Rrs_unc). Its red continuum is −10.7.

**Budget of 1902605/309–221** (`figs/fig_atmcorr_budget_1902605_309_221.png`):

![](../figs/fig_atmcorr_budget_1902605_309_221.png)

| % change in the near-cycle (309) term that would make the offset | 442 | 555 | 670 |
|---|---|---|---|
| Lt′ | −3.6 | −3.2 | −1.3 |
| Lr | +4.2 | +4.3 | +2.1 |
| La | +62 | +20 | +4.3 |
| tLf (whitecaps) | +431 | +151 | +36 |
| t_sol or t_sen | +91 | +48 | +39 |
| BRDF | −48 | −32 | −28 |

- Lr and Lt′ are again the only terms with a percentage of plausible
  size. Their difference spectra have indices −4.60 (Lr) and −4.47 (Lt′),
  against −3.97 for the offset. In pair 33/32 one flat percentage
  matched all three bands; here the red needs about half.
- **Whitecaps:** cycle 309 has a whitecap term (tLf, 0.8–3.6 % of Lt′, a
  flat 45–50 × 10⁻⁵ in Rrs units); cycle 221 has none. A whitecap error
  would be flat in Rrs units, and the near cycle would have to be
  under-corrected by 150–430 %. So whitecaps are ruled out as the blue
  offset. They could still add a few × 10⁻⁵ to the red.
- **BRDF:** the near cycle's factor is 1.9–2.4 % lower, which moves Rrs by
  −8.5/−3.7/−0.9 × 10⁻⁵. As in pairs 33/32 and 41/40, that is the
  opposite sign to the offset and small.
- **Aerosol:** 309 uses the r30/r50 models at RH 35 %, with α = −0.16
  (coarse) and aot_865 = 0.051. 221 uses r50f02/r50f05 at RH 59 %, with
  α = 0.52 and aot_865 = 0.096. As in pair 33/32 (but not 41/40), the
  near cycle has less aerosol.

**Budget of 5905505/206–236** (`figs/fig_atmcorr_budget_5905505_206_236.png`):

- There is no offset to explain. The table of required changes gives
  Lr −0.9/+1.4/−1.5 % and Lt′ +0.8/−1.0/+1.0 %, which change sign from
  band to band.
- Unlike the other three pairs, the near cycle (206) has **more** La than
  the far one: +224/+135/+95 × 10⁻⁵ in Rrs units. Its aot_865 is 0.089
  against 0.065, and α is 1.20 against 0.23.
- 206 retrieved models r90f10/r90f20 at RH 98 %, with the mixing ratio
  reported as NaN. 236 has r90f01/r90f02 at RH 91 %.
- The near cycle's BRDF factor is 4.4 % lower (−20 × 10⁻⁵ at 442 nm).

**Aerosol and humidity in the near cycles:**

| pair | near RH | near models | near α | near − far aot_865 | offset? |
|---|---|---|---|---|---|
| 3902641/33–32 | 29 % | r30f10/r30f20 | 1.21 | −0.029 | yes |
| 3902641/41–40 | 37 % | r30f10/r30f20 | 1.38 | +0.012 | yes |
| 1902605/309–221 | 35 % | r50f95/r30f00 | −0.16 | −0.045 | yes |
| 5905505/206–236 | 98 % | r90f10/r90f20 | 1.20 | +0.025 | no |

- The sign of Δaot does not separate the pairs; humidity does.
- Prompt 12's humidity switch (the V3.1 change to the humidity used for
  model selection) is the obvious test. A population check of offset
  against the MERRA-2 RH at the fitted pixel would say whether this holds
  beyond four pairs. RH is not in the matchup table; it would have to be
  read from the L2 or MERRA-2 files.

**What the comparison says, against prompt 11's criteria:**

- "If this pair shows the same offset, scan position is not the cause":
  1902605/309–221 does (size, shape and index), so scan position is not
  required. The radiance at a given scan position (for example a
  detector or polarization effect fixed to the swath) is not the
  explanation.
- 5905505/206–236 shows that the offset is not set by `back` alone.
- Both same-position pairs also change θ_s by 25°, and the season. The
  3902641 pairs kept θ_s fixed. Three pairs with an offset now share only
  a change in `back` (and dry air in the near cycle).
- Two floats, four pairs: no cause is claimed.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_run.py nasaanc 1902605 309     # and 221; 5905505 206, 236
python l2gen_run.py run 1902605 309
python l2gen_run.py compare 1902605 309
python l2gen_budget.py 1902605 309 221 run
python l2gen_budget.py 1902605 309 221 report
python l2gen_budget.py 5905505 206 236 run
python l2gen_budget.py 5905505 206 236 report
python l2gen_samescan.py compare            # the four-pair table and figure
```

**Questions for you:**

- L7. **Pairs for prompt 12.** Prompt 12 says to run every switch on
  33/32, 41/40 and the prompt 11 pair. Run it on 1902605/309–221 only, or
  also on 5905505/206–236? The null pair is a useful control for the
  humidity switch: it should stay offset-free if humidity is the key.
>A.  Also on 5905505/206–236.
- L8. **A humidity check on the population.** Read the MERRA-2 relative
  humidity at the fitted pixel for all matchups (from the L2 files'
  ancillary metadata or the MERRA-2 files), and test whether the near
  offset depends on it? That needs remote reads of 2,730 L2 granules or
  MERRA-2 files for every day, so it is slow. A cheaper proxy is the
  retrieved aerosol model (the `aer_model_min/max` products, if the
  earlier extraction kept them). Add it as a prompt?
>A.  Let's not do this yet.

#### 8. The switches (prompt 12)

**Answer in short:**

- **The visible-only Lr check (L4) works as prompt 8 predicted.** Raising
  the near cycle's Lr by f in the visible only, with the aerosol retrieval
  untouched, removes the offset in both 3902641 pairs at every band
  (fractions 0.80–1.00), and meets all four requirements. So the budget
  arithmetic matches the full l2gen chain. In 1902605/309–221 it removes
  the blue and green but over-removes the red (1.3–1.7), because that
  pair's red needs about half the blue percentage (entry 7).
- **No other switch removes the offset.**
  - Near-surface humidity: removes 4–17 % in the 3902641 pairs and adds
    2–4 % in 1902605. The humidity lead of entry 7 is not supported.
  - `absaer_opt = 0`: no change at all (it only sets a flag).
  - `pol_opt = 0`: at most 1.6 × 10⁻⁵.
  - `brdf_opt = 0`: changes Rrs by exactly 1/brdf, as predicted, and
    *raises* the offset by 4–13 %.
- **The aerosol model can move the offset by ±200 × 10⁻⁵ or more**, but
  in a different direction for each pair. No single model removes it
  consistently, and those that remove it in one pair give negative red
  Rrs.
- **In both 3902641 pairs, the near and far cycles retrieved the same
  model pair** (r30f10/r30f20). So their offsets do not come from a
  difference in model choice.

**What this install could and could not run.**

- Only the principal-component aerosol tables are installed for OCI
  (`share/oci/aerosol/aerosol_oci_*.nc`). Every fixed-aerosol mode
  segfaults on the first scan: `aer_opt` −2, −5 (fixed model pair), −8
  (fixed `aot`) and a single fixed model. Only −17 and −18 run. So the
  draft's "fix the model pair and ratio" and "fixed `aot`" could not be
  done as written.
- Also, l2gen computes uncertainties only for `aer_opt` −17/−18
  (`alloc_l2.c`), so `proc_uncertainty=0` is needed with any other mode.
- **Substitutes used:**
  - **Visible-only Lr:** per-band `gain`. A user `gain` replaces the
    calibration file's vicarious gains (`l1_options.c`), so the run uses
    gain = vcal × (1 − f·Lr/Lt′) at the 172 Rrs bands (≤ 719 nm) and vcal
    beyond. This removes f·Lr from Lt′ at the fitted pixel in the visible
    only; the NIR/SWIR bands the aerosol retrieval uses are untouched. A
    check run with gain = vcal reproduces the baseline exactly. f is
    prompt 8's Lr requirement at 442 nm: +3.94 % (33), +3.37 % (41),
    +4.23 % (309) and −0.88 % (206).
  - **Model pair of the other cycle:** an `aermodels` list holding only
    the two models the other cycle retrieved, against a reference list
    holding the cycle's own two. Spectral matching on a two-model list
    does *not* reproduce the cycle's own retrieval: the reference moves
    Rrs(442) by +28 and +47 (33/32), and by −176 and +93 (309/221). So the
    swaps are a rough guide only.
  - **Simple aerosol:** both cycles of a pair with a one-model list
    (r50f80, r50f20 or r50f02), so they share one model; `aot` is still
    retrieved.
  - **Humidity:** `relhumid` set to the near-surface RH at the pixel. Since
    V3.1, l2gen replaces the MET near-surface RH (from T10M, QV10M and PS)
    with the 925 hPa RH from the profile file (`anc_acq.c`, level index 3).
    The near-surface value is written by the `sfc_humidity` product.
- The aerosol model ratio is stored with valid_range 0–1, but l2gen allows
  −0.1 to 1.2. Cycle 206's "NaN" ratio (entries 6–7) is really −0.0066.

**Humidity at the fitted pixel, 925 hPa (used) and near-surface:**

| cycle | 33 | 32 | 41 | 40 | 309 | 221 | 206 | 236 |
|---|---|---|---|---|---|---|---|---|
| 925 hPa RH (%) | 29 | 25 | 37 | 30 | 35 | 59 | 98 | 91 |
| near-surface RH (%) | 49 | 36 | 53 | 43 | 47 | 53 | 84 | 73 |

**Fraction of each pair's offset removed** at 442/555/620/672 nm (negative =
the offset grows), and the requirements met (1 additive, 2 size, 3 steep,
4 acts more on the near cycle). For requirement 2 a switch must remove
50–150 % of the pair's own offset at 442 and 555 nm and in the red
continuum. The figures for the null pair 5905505/206–236 are against an
offset that is about zero, so its fractions mean nothing; its changes are
given in 10⁻⁵ sr⁻¹ instead.

| switch | 33/32 | 41/40 | 309/221 | 206/236: Δ (10⁻⁵) |
|---|---|---|---|---|
| Lr +f, visible only | 1.00/0.87/0.90/0.96, **1234** | 1.00/0.80/0.82/0.96, **1234** | 1.00/0.98/1.32/1.72, 1·34 | +50/+17/+10/+7 |
| near-surface RH | 0.04/0.06/0.05/0.09, 1··4 | 0.10/0.13/0.15/0.17, 1··4 | −0.02/−0.02/−0.04/−0.04, ···4 | +38/+11/+6/+3 |
| absaer_opt=0 | 0 | 0 | 0 | 0 |
| pol_opt=0 | 0.01/0.00/0.00/−0.01 | 0.01/0.01/0.00/0.00 | −0.01/−0.01/0.01/0.00 | +1.6/+0.2/0/0 |
| brdf_opt=0 | −0.13/−0.10/−0.05/−0.04, ···4 | −0.08/−0.06/−0.02/−0.01, ···4 | −0.08/−0.11/−0.08/−0.11, ···4 | +18/+9/+1/+1 |
| both r50f80 | 0.08/−0.15/−0.24/−0.30 | 0.94/1.21/1.41/1.65 | 0.40/0.05/−0.17/−0.21 | −71/−47/−46/−46 |
| both r50f20 | 0.16/0.26/0.30/0.37 | −0.33/−0.42/−0.50/−0.60 | −0.14/−0.44/−0.84/−1.20 | +268/+117/+78/+51 |
| both r50f02 | 1.29/2.09/2.55/2.91 | −0.04/0.01/0.04/0.09 | 0.97/1.57/2.56/3.51 | +175/+47/+25/+11 |
| near takes far's models | 0 (same models) | 0 (same models) | −3.00/−1.21/−0.84/−0.72 † | +238/+128/+89/+63 † |
| far takes near's models | 0 (same models) | 0 (same models) | −10.95/−4.56/−3.01/−2.33 † | +150/+81/+54/+38 † |

† against the two-model reference, which itself does not reproduce the
baseline (see above).

![](../figs/fig_atmcorr_switches.png)

**Notes on each switch:**

- **Lr +f, visible only.**
  - The near cycle's aerosol is unchanged (same models, ratio and
    `aot_865`), so the change is purely the subtracted Rayleigh.
  - The removed part has index −4.75 in every pair, the index of Lr
    itself. The offset's index is −3.8 to −4.0, so a pure visible Lr error
    is slightly too steep. This is visible as a small blue overshoot
    (−50 × 10⁻⁵ at 400 nm in pair 33/32) and a residual of about
    +10 × 10⁻⁵ at 500–560 nm.
  - The remaining implied Δbb at 442/555/620/672 nm is −0.0/1.0/2.4/0.9 ×
    10⁻⁴ m⁻¹ (33/32) and −0.0/1.5/7.3/2.6 (41/40), against
    8.4/7.5/22.9/25.9 before for 33/32.
  - An error of −f·Lr in Lt′ in the visible only is the same run. The
    test does not separate an Lr error from a radiance (calibration)
    error; it shows that one of them, confined to the visible and of
    3.4–4.2 % of Lr, closes the offset.
  - It "acts the same way" on all three offset pairs, with f at 3.4–4.2 %.
    The null pair would need f = −0.9 %, i.e. none.
- **Near-surface RH.**
  - The near-surface RH is 11–20 points higher than the 925 hPa value in
    the five dry cycles (33, 32, 41, 40, 309), 6 points lower in 221, and
    14–18 points lower in the humid null pair.
  - Same sign on the two 3902641 pairs (removes 4–17 %), opposite on
    1902605 (adds 2–4 %).
  - In the null pair it changes the models (r90 → r80/r70) and raises the
    blue by 38 × 10⁻⁵ at 442 nm, within about 1σ, and leaves the red.
  - So humidity is not what separates the null pair from the others.
- **absaer_opt = 0:** no change in any pair, to the last digit. In this
  version option 2 only sets the ABSAER flag; it does not change Rrs. So
  the ABSAER flag in pair 33/32 (Q&A/Aerosol products A9) is not part of
  the offset. Pair 41/40, the control, also shows no change.
- **pol_opt = 0:** at most 1.6 × 10⁻⁵ at 442 nm (polcor − 1 is ≤ 2 × 10⁻⁴,
  entry 4). Ruled out.
- **brdf_opt = 0** (control).
  - Stated beforehand: Rrs should change by the factor 1/brdf, i.e.
    proportionally to Rrs, and since the near cycle's factor is the
    smaller one (by 2–4 %), the offset should *grow*.
  - It did, and the change matches 1/brdf to 0.3 × 10⁻⁵ in every pair:
    predicted +24.1/+7.0/+2.0/+1.1 against actual +24.2/+7.0/+2.2/+1.0
    for 33/32.
  - So the BRDF normalization reduces the offset slightly; it does not
    create it. `BRDF_OPT` is an argument in `l2gen_switches.py`, ready for
    other models (Q&A/Prep P4).
- **One shared model.**
  - The offset moves by up to ±270 × 10⁻⁵, but with no consistent sign:
    r50f80 removes 94 % of 41/40's offset but 8 % of 33/32's; r50f02
    removes 33/32's (and overshoots to −52) but none of 41/40's.
  - The runs that remove an offset make the red Rrs negative in one or
    both cycles (for example r50f80: Rrs(620) = −30 and −82 × 10⁻⁵ for
    33/32). They are not plausible aerosol solutions.
  - The far cycle (larger air mass) usually moves more than the near one.
  - So aerosol choice can move the offset a lot, but no single choice
    reproduces it as an error with the four required properties.
- **Model swaps.** In the 3902641 pairs both cycles retrieved r30f10/r30f20
  (ratios 0.49/0.51 and 1.00/0.48), so swapping changes nothing: the
  offset there is not a model-choice difference. For 1902605 and
  5905505 the swaps move the offset by 150–580 × 10⁻⁵, but the reference
  runs themselves are off by up to 176 × 10⁻⁵, so these numbers cannot be
  trusted.

**Does each switch act the same way on all pairs?** Yes for the Lr check
(f of 3.4–4.2 % in all three offset pairs; same index −4.75), absaer
(nothing), polarization (nothing) and BRDF (always the opposite sign,
4–13 %). No for humidity (small, mixed sign) and the aerosol models (large,
mixed sign).

**What remains standing.**

- Of the l2gen steps that could be switched, only a visible-only error in
  the Rayleigh term (or, equivalently, in Lt′) of 3.4–4.2 % at the near
  cycle reproduces the offset. Aerosol, humidity, absorbing aerosol,
  polarization and BRDF do not.
- 1902605 needs less in the red than a pure Lr error gives, and the null
  pair 5905505/206–236 needs none at back 12°. So the error, if it is in
  the Rayleigh term, is not set by `back` alone.
- Not claimed as a cause: three floats, four pairs, and the substitutes
  above for the fixed-aerosol modes.

**What the next pair should be:**

1. **A second humid near cycle with an offset, or without one.** The null
   pair is the only near cycle with RH ≥ 80 % (r90 models), in the
   Tasman Sea. Another near-backscatter pair with near-cycle RH ≥ 80 %
   would show whether the null result goes with humid scenes or region,
   or is a one-off.
2. **A pair from another region at fixed θ_s,** mid-swath against low
   edge as in 3902641 (both in the Adriatic). If the near cycle again
   needs f ≈ 4 % of Lr at 442 nm, that number is a property of l2gen at
   that geometry, not of the scene.
3. If the classic aerosol tables can be installed for OCI (the
   non-principal-component `aerosol_oci_*` LUTs, if NASA still serves
   them), the fixed model pair and fixed `aot` switches could be run as
   the draft intended.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_switches.py run      # 8 probes + 64 switch runs, ~10 s each
python l2gen_switches.py report   # tables, figs/fig_atmcorr_switches.png
```

The full report is in `$PAB_DATA_DIR/scrutinize/switches_report.txt`.

**Questions for you:**

- L9. **Figure name.** The prompt asked for
  `figs/fig_atmcorr_switches_3902641.png`; the figure now covers three
  floats, so I named it `figs/fig_atmcorr_switches.png`. OK?
>A. This is fine
- L10. **Next step.** Prompt 13 is the report. Before it, do you want
  one more pair (option 1 or 2 above), or an attempt to get the classic
  aerosol tables (option 3)? Option 3 would need the CA workstation if
  the files come from oceandata.
>A.  Yes on all of these.  Modify the prompts accordingly.  And I will run
them on the CA workstation.

**Done:** new section "l2gen on the CA workstation", with a setup checklist
and prompts 13 (classic aerosol tables), 14 (humid near cycle) and 15
(another region at fixed θ_s). The report is now prompt 16.

#### 9. The classic aerosol tables, and the workstation setup (prompt 13) (2026-12-17)

**Answer in short:**

- **Classic aerosol tables for OCI do not exist.** NASA has never served
  any table for OCI other than the principal-component (PCA) ones. So the
  fixed-aerosol modes (`aer_opt` −2, −5, −8, a fixed model) cannot run for
  OCI with any public OCSSW. Following the prompt, I keep the substitutes
  of prompt 12, and prompt 13 needs no l2gen run.
- **The workstation is not set up yet.** It has no OCSSW install and no
  cached matchup table. So I stopped before any l2gen run. Prompt 14
  needs both (questions L11–L12 below).

**Where I looked for the tables.** The OCSSW installer reads per-tag
manifests from `https://oceandata.sci.gsfc.nasa.gov/manifest/tags/<tag>/<bundle>/manifest.json`
(`src/manifest/install_ocssw.py`). I read the `oci` bundle at 12 tags,
from T2022.0 to T2026.13:

| tags | `share/oci/aerosol/` |
|---|---|
| up to T2023.24 (incl. V2022.3, V2023.3) | nothing |
| T2023.25 – T2023.30 | 80 `aerosol_oci_rXXfYY.nc` (35.6 MB each) + `_default` link |
| T2023.31 onward (V2024.0 … V2026.7, T2026.13; V2026.4 included) | the same 80 names, rebuilt (40.0 MB each) + `_default` → r75f01 |

- The current files carry the title "PCA Aerosol Model Data for OCI".
  They come from NASA's `ac-luts` repository (`version` 0.6.0,
  `history: dvc repro pca@oci`, created 2023-11-09). Their dimensions are
  9 `aot` × 45 θ_s × 20 Δφ × 41 θ_v × 30 principal components × 286
  bands, with no phase function or single-scattering tables.
- The T2023.25 versions are no longer served (the URL returns an OB.DAAC
  error page), so I could not read their title. They have the same names
  and nearly the same size, and come from the same pipeline, so they were
  very likely PCA too.
- The `ac-luts` repository it names (`oceandata.sci.gsfc.nasa.gov/rcs/rt/ac-luts.git`)
  returns 502; it is not public.
- The `aerosol` bundle is the dark-target/deep-blue land aerosol data, not
  these tables.
- Classic tables of other sensors cannot stand in. They are tabulated at
  that sensor's bands, and l2gen takes the aerosol table bands as the
  sensor's.

**Why the fixed modes segfault (OCSSW source T2026.12, `src/l2gen/aerosol.c`).**

- `load_aermod` tries `<aermodfile>_<model>.nc`, then `.hdf`. It switches
  to the PCA path when the title contains "pca aerosol model data".
- With a PCA table `alloc_aermodstr` allocates only the PC arrays. The
  phase function, single-scattering albedo and multiple-scattering
  coefficients are never allocated.
- `aer_opt` −17/−18 go through `ahmadaer_pca` and `smaer_pca`. But
  `fixedaer`, `fixedmodpair` (−5) and `fixedaot` (−8) call `model_epsilon`,
  `rhoa_to_rhoas` and `rhoas_to_rhoa`, which read those classic arrays. So
  the crash is in the code path, not in a missing file. A classic file
  would cure it, but none exists for OCI.
- The source tree on this workstation is T2026.12, not V2026.4. The
  structure is the same as the laptop's log showed (only −17/−18 run).

**What this means for the prompt 12 substitutes.** They stay, with their
limits, and the report (prompt 16) should say so:

- Visible-only Lr: the per-band `gain` substitute is exact at the fitted
  pixel (it reproduces the baseline at gain = vcal). The pressure version
  of prompt 13 needs `aer_opt=-8` and cannot run, so the gain version
  stands alone.
- Model pair of the other cycle: only the two-model `aermodels` lists
  are possible. They do not reproduce a cycle's own retrieval (up to
  176 × 10⁻⁵ at 442 nm off). Since both 3902641 pairs retrieved the same
  pair of models in both cycles, the swap is moot there anyway.
- Fixed `aot`: no substitute in l2gen.

  A way round it, not tried: write our own Lr-only correction in Python
  from the budget products (`Lr`, `La`, `t_sol`, `t_sen`), holding La
  fixed. This is what the gain run already does at one pixel, so it adds
  little.

**Workstation setup check:**

| item | needed | found |
|---|---|---|
| code | `l2gen_run.py`, `l2gen_budget.py`, `l2gen_rayleigh.py`, `l2gen_samescan.py`, `l2gen_switches.py`, `fetch_anc.sh` | all present (repo at `a768a38`) |
| OCSSW | `l2gen --version` = `msl12 10.3.0-V2026.4` | **not installed.** `$OS_COLOR/ocssw` does not exist. `/mnt/tank/Oceanography/ocssw/ocssw_src` holds the T2026.12 source only, not built. No `l2gen` on the path |
| python | `ocean14` | present. It imports `pab`, `fig_offset` and `l2gen_run` |
| `pab.db` | `$PAB_DATA_DIR/v2/pab.db` | present |
| cached table | `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` + `_spectra.npz` | **missing.** `scrutinize/` holds only `anc_files/` (48 MERRA-2 files) |

- `PAB_DATA_DIR=/home/xavier/Oceanography/data/Color/PAB` and
  `OS_COLOR=/home/xavier/Oceanography/data/Color` are set.
- If OCSSW is installed at `$OS_COLOR/ocssw`, `ocssw_env.sh` needs no
  change. It sets `OCSSWROOT=$OS_COLOR/ocssw` and sources
  `OCSSW_bash.env`. Its `DYLD_FALLBACK_LIBRARY_PATH` line is macOS-only
  and harmless on Linux.
- Size of a V2026.4 install for OCI on linux_64, from the manifests:
  - `common`: 10.7 GB
  - `oci`: 4.9 GB
  - `opt_linux_64`: 0.9 GB
  - `bin` + `lib` + source: < 0.1 GB
  - about 16.5 GB in all, prebuilt binaries, no compiling
  - free space: 472 GB on `/`, 7.4 TB on `/mnt/tank`

**What I did not do.** No OCSSW install, no l2gen run, no change to
`l2gen_switches.py` and no new figure. `figs/fig_atmcorr_switches.png`
stays as in prompt 12. The manifests I read and the one PCA table I
downloaded are in the session scratchpad only.

**Questions for you:**

- L11. **Install OCSSW V2026.4 on the workstation?** I propose the
  NASA installer with `--tag V2026.4 --oci`, the `linux_64` binaries,
  into `$OS_COLOR/ocssw` (about 16.5 GB), then `update_luts oci`. Run it
  yourself, or shall I? It downloads from oceandata.

>A.

  **Done (2026-12-17, at your request in chat):**
  - Command: `install_ocssw --tag V2026.4 --install_dir=$OS_COLOR/ocssw
    --seadas --oci`. The installer came from
    `oceandata.sci.gsfc.nasa.gov/manifest/install_ocssw` and ran with
    `ocean14`'s python.
  - It exited 0 with no failed downloads, and ran the OCI LUT update.
  - The install takes 15 GB.
  - After `source papers/bbp/ocssw_env.sh` (unchanged), `l2gen --version`
    gives `msl12 10.3.0-V2026.4`, the laptop's version. `getanc` runs, and
    `share/oci/aerosol/` holds the same 80 PCA tables plus the default
    link.

- L12. **The cached table.** Please copy
  `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and
  `red_scan_v2.1_620-680_spectra.npz` from the laptop. Prompts 14–15
  search it. If you would rather I rebuild it here, say so; it is slow.
>A. Copied
- L13. **Prompt 13 is closed** as "tables do not exist, substitutes
  kept". Go straight to prompt 14 once L11–L12 are done?
>A. Yes, go straight to prompt 14.

#### 10. A pair whose near cycle is humid (prompt 14) (2026-12-17, finished 2026-12-18)

**Status:**
- Done on 2026-12-18. The search and humidity table date from 2026-12-17.
- The l2gen part waited overnight: from about 19:00 PT on 2026-12-17,
  NASA's Earthdata cloud archive, Earthdata login and oceandata returned
  502/500 and TLS errors, and no granule could be downloaded. All was
  back on 2026-12-18.
- I ran prompt 7 (baseline and check), prompt 8 (budget) and every switch
  on both 2902882 pairs.
- I re-created the four earlier pairs on this workstation (baselines,
  budgets, switches), so the pair and switch figures now hold all six
  pairs.

**Answer in short (l2gen, 2026-12-18):**

- **The recommended humid pair, 2902882/96–95, has the offset.**
  - Size: 196/47/17/4 × 10⁻⁵ at 442/555/620/672 nm.
  - Index −5.74 ± 0.41 over 413–586 nm.
  - It needs f = **+4.16 % of Lr at 442 nm**, the same as the three
    Mediterranean offset pairs (3.4–4.2 %).
  - Relative to Rrs(far), its offset follows the two 3902641 pairs from
    400 to 560 nm (about 0.25; `figs/fig_atmcorr_pairs.png`, panel b).
  - It is steeper in the red: red continuum 9.9 × 10⁻⁵ against 24–34.
    So the percentage of Lr it needs falls with wavelength (+4.2/+2.9/
    +0.9 % at 442/555/670 nm), like 1902605 and unlike 3902641 (about
    4 % at every band).
- **So a humid near cycle does not prevent the offset.** The null result
  of 5905505/206–236 is not explained by humidity.
- **The companion pair 2902882/113–112 has no offset**, and it is also
  humid.
  - Offset 17/3/−4/−7 × 10⁻⁵; f = +0.38 %.
  - It is the same float, region and season, 17 days later, with near RH
    87 % and the same model contrast as 96–95 (r85 near against r50 far).
- **So in the same water, with the same geometry and the same humidity
  contrast, one pair has the offset and the other does not.** What
  differs between the two:
  - `back` of the near cycle: 6.4° (96) against 12.6° (113);
  - the far cycle's aerosol: 95 has `aot_865` 0.18 (r50f02/f05) against
    0.10 for 112;
  - Rrs(442) of the far cycle: 780 (95) against 1059 (112) × 10⁻⁵, while
    the near cycles agree (976 and 1076; chlorophyll 0.03 and 0.01).

  This pair alone cannot say which cycle carries the error. At equal
  chlorophyll (0.03), 96 and 95 differ by 196 × 10⁻⁵, and 95 has twice
  the aerosol of the other cycles. A high-`aot` far cycle that is too
  low would produce the same offset as a near cycle that is too high.
- **The switches on 96–95:**
  - **Visible-only Lr check:** removes the offset fully at 442 nm (1.00)
    but overshoots beyond (1.44/2.39/7.15 at 555/620/672). The removed
    part has index −4.75, the offset −5.7.
  - **Model choice:** unlike in the 3902641 pairs, the two cycles retrieved
    different models (r90 near, r50 far). The two-model reference
    (`ref_pair`) alone moves the offset by −98 × 10⁻⁵ at 442 nm, so the
    swaps are again only a rough guide.
  - **Near-surface RH:** *raises* the offset by 24 % at 442 nm.
  - **absaer_opt = 0:** no change. **pol_opt = 0:** ≤ 1.6 × 10⁻⁵.
  - **brdf_opt = 0:** exactly 1/brdf (predicted 40.3, got 40.4 at
    442 nm); the offset grows by 21 %.
  - Requirements met: none of the switches meets all four. The Lr check
    meets 1, 3 and 4 but not 2 (size), because it over-removes the red.
- **Reproduction is exact on this workstation.**
  - All twelve baselines (the four new cycles and the eight earlier ones)
    match the NASA L2 to zero at all 172 bands and over the whole box.
    On the laptop they matched to one quantization step.
  - The earlier pairs' budgets, f values (3.94/3.37/4.23/−0.88 %) and
    every switch fraction of prompt 12 are reproduced to the last digit.
- **Not claimed:** two pairs of one float. That humidity does not prevent
  the offset is shown by one counter-example (96–95). That 113–112 lacks
  the offset only shows that the offset is not set by the scene type.

**The six l2gen pairs** (`$PAB_DATA_DIR/scrutinize/pairs_compare.txt`):

| pair | back | θ_s | iy | near RH 925 hPa | offset 442/555/620/672 (10⁻⁵) | index 413–586 | f at 442 nm |
|---|---|---|---|---|---|---|---|
| 3902641/33–32 | 6.3/46.4 | 20.0/18.6 | 779/236 | 29 % | 182/72/42/28 | −3.79 ± 0.33 | +3.94 % |
| 3902641/41–40 | 17.9/55.3 | 19.5/19.2 | 557/131 | 37 % | 149/64/38/23 | −3.98 ± 0.40 | +3.37 % |
| 1902605/309–221 | 15.7/40.3 | 38.8/63.9 | 710/722 | 35 % | 216/76/34/18 | −3.97 ± 0.43 | +4.23 % |
| 5905505/206–236 | 11.7/42.8 | 39.0/65.6 | 849/802 | 98 % | −50/26/−9/−10 | (none) | −0.88 % |
| **2902882/96–95** | 6.4/58.3 | 24.7/23.0 | 727/141 | 91 % | 196/47/17/4 | −5.74 ± 0.41 | **+4.16 %** |
| **2902882/113–112** | 12.6/59.7 | 18.7/15.6 | 704/126 | 87 % | 17/3/−4/−7 | (none) | +0.38 % |

![](../figs/fig_atmcorr_budget_2902882_96_95.png)

![](../figs/fig_atmcorr_pairs.png)

![](../figs/fig_atmcorr_switches.png)

**Commands that worked (workstation):**

```
cd papers/bbp/Analysis/py
python l2gen_humid.py prep 2902882 96 95 113 112   # L1B, NASA L2, MERRA-2, CMC, anc par
python l2gen_run.py run 2902882 96 && python l2gen_run.py compare 2902882 96
python l2gen_budget.py 2902882 96 95 run && python l2gen_budget.py 2902882 96 95 report
python l2gen_switches.py run && python l2gen_switches.py report
python l2gen_samescan.py compare
```

The MERRA-2 names NASA used for 2902882/96 match the pattern of
`l2gen_humid.anc_names` exactly (`l2gen_humid.py check 2902882 96`).

**Questions for you:**

- L14. **Which cycle carries the error?** Pairs cannot tell whether the
  near cycle is too high or the far cycle too low. 96–95 hints at the far
  cycle (high `aot`, low Rrs at equal chlorophyll). A test without a
  reference: compare each cycle's Rrs with a clear-water model at its
  Argo chlorophyll, or use the float's own radiometry where it has it.
  Do you want that before the report?
>A.  We might use Argo's chlorophyll, but let's wait on that for now.  Include it in the report
- L15. **Prompt 15** asked for a pair from another region with the
  3902641 geometry. 2902882/96–95 already is one (NW Pacific, mid-swath
  against low edge, |Δθ_s| 1.6°, 1 day apart, bbp within 3 %). Accept it
  as prompt 15's pair and run only the remaining parts (the all-pair
  table, and the optional 3902641 16/15 and 44/43)? Or search for a third
  region as written?
>A. Yes, let us accept it as prompt 15's pair and run only the remaining parts.

**Answer in short (search, 2026-12-17):**

- **The humid null result is not a one-off, but humidity and region
  cannot be told apart in this table.**
  - Of 19 candidate near cycles with 925 hPa RH ≥ 80 %, 17 are in the
    subtropical and tropical Pacific and Atlantic (|lat| < 35°).
  - 28 of the 34 drier near cycles (RH < 80 %) are in the Mediterranean.
  - The humid near cycles have a smaller NASA offset: median 22/3/−1 ×
    10⁻⁵ sr⁻¹ at 442/555/672 nm, against 74/37/10 for RH < 60 %.
  - Only 7 of the 19 have an offset above 50 × 10⁻⁵ at 442 nm, against
    18 of 27 dry ones.
  - The two humid mid-latitude near cycles split: 4903784/180 (Baltic,
    RH 82 %) has an offset of 221/63/59; 6903825/133 (Adriatic, RH 86 %)
    has none (−38/−26/−6).
- **Recommended pair: 2902882/96–95** (NW Pacific, 24° N 147° E).
  - Humid near cycle (925 hPa RH 91 %, far cycle 69 %), with a clear,
    steep offset of 196/47/4 × 10⁻⁵.
  - One day apart; Argo bbp(700) within 3 %, chlorophyll equal.
  - Near cycle mid-swath, far cycle at the low edge, with θ_s 24.7°/23.1°:
    the 3902641 geometry, so it also serves prompt 15's question in
    another region.
- **Its companion, the humid pair without an offset: 2902882/113–112**,
  the same float 17 days later.
  - Near RH 87 %, offset 17/3/−7, `back` 12.6°/59.7°, one day apart,
    bbp within 4 %.
  - Running both shows what differs in the l2gen budget between a humid
    scene with the offset and one without, with float, region and season
    held fixed.

**How the humidity was found** (`papers/bbp/Analysis/py/l2gen_humid.py`):

- The search covers near/far pairs of one float within this doc's sample.
  - `back` < 20° and > 50° (the > 40° tier was not needed).
  - Argo bbp(700) within 10 %, Argo chlorophyll within 25 %.
  - The four pairs already run are left out.
  - Result: 517 pairs, 202 distinct near cycles, 70 floats. No candidate
    lies in the Tasman Sea.
- RH is l2gen's own.
  - `rh925`: the MERRA-2 PROFILE RH at level index 3.
  - `rh_sfc`: near-surface RH from the MET file's PS, T10M and QV10M,
    with a copy of `met_cvt_q_to_rh`.
  - Both are bilinear in space and linear in time between the two
    bracketing files.
  - Check: for the eight cycles already run, the code gives the RH that
    l2gen wrote in prompt 12 to 0.1 % (e.g. 33: 28.7/49.2 against
    29/49; 206: 97.7/84.1 against 98/84).
- I did not read the file names from each NASA L2, as the prompt asked,
  because the L2 files cannot be downloaded. I used NASA's naming
  pattern, taken from the six cycles whose NASA lists `fetch_anc.sh`
  records:
  - MET at the hour before and after the granule start;
  - PROFILE at the 3-hourly times before and after.
  `l2gen_humid.py check <wmo> <cycle>` compares the pattern with the
  NASA L2 once it is on disk.
- **Deviation from the prompt (more candidates).** The best 20 by time
  apart were mostly Mediterranean summer scenes. So I first screened the
  best 80 near cycles with the near-surface RH (3 MB MET files only), then
  fetched PROFILE files for the best 20 plus the 48 screened near cycles
  with near-surface RH ≥ 75 % (53 candidates).
  - Far cycles got RH for the best 20 and for humid near cycles only.
  - 13 files never arrived during the outage, so some cells are NaN.
- Table: `$PAB_DATA_DIR/scrutinize/humid_candidates.txt` (and `.csv`).
  - Each oceandata request spends ~35 s in the Earthdata redirects, so
    `fetch` runs 6 downloads at once with up to 8 tries each.

**Humid near cycles (925 hPa RH ≥ 80 %)** in the candidate table:

| pair | region | days | back | RH near/far (925 hPa) | NASA offset 442/555/672 (10⁻⁵) |
|---|---|---|---|---|---|
| 2902882/96–95 | 24N 147E | 1 | 6.4/58.3 | 91/69 | 196/47/4 |
| 2902882/113–112 | 23N 146E | 1 | 12.6/59.7 | 87/68 | 17/3/−7 |
| 2902882/116–112 | 23N 146E | 4 | 12.0/59.7 | 89/68 | 23/3/−6 |
| 3902342/249–247 | 21N 174W | 1 | 17.2/58.0 | 94/89 | 38/−5/−1 |
| 2902911/9–6 | 34N 159E | 1 | 7.0/50.7 | 83/82 | −51/−41/−9 |
| 1902347/347–351 | 0S 178W | 2 | 2.6/50.6 | 97/– | −38/−8/−2 |
| 1902347/237–213 | 0N 176W | 12 | 5.8/54.8 | 94/96 | 109/35/9 |
| 1902347/319–351 | 0S 177W | 16 | 4.6/50.6 | 96/– | 6/−2/1 |
| 1902347/315–269 | 0S 177W | 23 | 12.4/50.3 | 96/93 | 1/−15/−8 |
| 1902347/299–235 | 0S 177W | 32 | 16.0/59.0 | 96/95 | 144/24/7 |
| 1902347/181–41 | 0S 175W | 70 | 8.2/59.5 | 83/87 | 62/24/0 |
| 5906302/190–188 | 1N 172W | 20 | 9.9/53.4 | 99/– | 128/28/−2 |
| 1902380/79–82 | 18N 46W | 30 | 2.7/52.6 | 96/86 | 220/65/11 |
| 5906340/146–149 | 29N 50W | 30 | 19.4/50.1 | 86/83 | −152/1/11 |
| 5906512/115–119 | 29N 164E | 41 | 11.7/62.3 | 94/94 | −83/14/−1 |
| 2902913/56–68 | 17N 138E | 60 | 14.7/52.2 | 90/99 | 22/−2/2 |
| 2902914/70–58 | 15N 127E | 60 | 12.5/62.1 | 92/97 | −266/−78/−20 |
| 4903784/180–179 | 55N 14E | 5 | 17.1/60.2 | 82/51 | 221/63/59 |
| 6903825/133–135 | 42N 18E | 10 | 15.5/63.8 | 86/61 | −38/−26/−6 |

The 925 hPa RH of the near cycle is often far below the near-surface
value in the Mediterranean summer (e.g. 6990685/74: 19 % against 90 %).
So the near-surface screen only pre-selects; the 925 hPa value decides.

#### 11. Another region at fixed θ_s, and the 3902641 day-apart pairs (prompt 15) (2026-12-18)

Following L15, 2902882/96–95 (NW Pacific) is prompt 15's other-region pair,
and no new search was made. Following L14, the test of which cycle carries
the error (each cycle's Rrs against Argo chlorophyll) waits and goes into
the report as an open point. This entry runs the remaining parts: the
optional 3902641 pairs 16/15 and 44/43 (prompts 7 and 8 and the Lr check)
and the table of all pairs.

**Answer in short:**

- **The other-region pair (2902882/96–95) again needs f ≈ 4 % of Lr at
  442 nm: +4.16 %.** But the visible-only Lr check does not close its
  offset at every band: it removes 1.00/1.44/2.39/7.15 at
  442/555/620/672 nm, against 0.80–1.00 for the first two 3902641 pairs.
  Its offset is steeper (index −5.7) than Lr (−4.75), so a single
  percentage of Lr fits the blue only.
- **f is not a fixed property of the geometry.** At the same geometry
  (mid-swath against low edge, θ_s 19–20°), within one float in the
  Adriatic:
  - 33–32: +3.94 %
  - 41–40: +3.37 %
  - 16–15: +2.50 %
  - 44–43: +0.87 %

  44–43 has the smallest `back` of the four but one of the smallest
  offsets. Over all eight pairs f runs from −0.9 % to +4.2 %.
- **Where there is an offset, its shape is that of Lr in five of the six
  pairs.**
  - In 3902641/33–32, 41–40 and 16–15 the Lr check closes it at every band
    (0.80–1.00). 16–15 needs a flat 2.5–2.8 % of Lr from 442 to 670 nm.
  - 1902605/309–221 and 2902882/96–95 need less in the red than in the
    blue, so the check over-removes the red.
- **All four new baselines reproduce the NASA L2 exactly**, and so do the
  `gain = vcal` checks.

**All pairs** (`$PAB_DATA_DIR/scrutinize/lr_check_table.txt`; f is prompt
8's Lr requirement at 442 nm; the Lr check is the fraction of the offset
removed by `lr_vis`):

| pair | back | iy | offset 442/555/620/672 (10⁻⁵) | index 413–586 | f (442 nm) | Lr check 442/555/620/672 |
|---|---|---|---|---|---|---|
| 3902641/33–32 | 6.3/46.4 | 779/236 | 182/72/42/28 | −3.79 ± 0.33 | +3.94 % | 1.00/0.87/0.90/0.96 |
| 3902641/41–40 | 17.9/55.3 | 557/131 | 149/64/38/23 | −3.98 ± 0.40 | +3.37 % | 1.00/0.80/0.82/0.96 |
| 3902641/16–15 | 14.1/54.9 | 620/152 | 112/42/25/17 | −3.89 ± 0.55 | +2.50 % | 1.00/0.91/0.93/0.93 |
| 3902641/44–43 (control) | 7.9/50.4 | 679/186 | 39/21/16/9 | −3.24 ± 1.42 | +0.87 % | 1.01/0.63/0.51/0.67 |
| 1902605/309–221 | 15.7/40.3 | 710/722 | 216/76/34/18 | −3.97 ± 0.43 | +4.23 % | 1.00/0.98/1.32/1.72 |
| 5905505/206–236 | 11.7/42.8 | 849/802 | −50/26/−9/−10 | (none) | −0.88 % | (no offset) |
| 2902882/96–95 | 6.4/58.3 | 727/141 | 196/47/17/4 | −5.74 ± 0.41 | +4.16 % | 1.00/1.44/2.39/7.15 |
| 2902882/113–112 | 12.6/59.7 | 704/126 | 17/3/−4/−7 | (none) | +0.38 % | (no offset) |

The fraction at 442 nm is 1.00 by construction (f is chosen there).
For the two pairs without an offset the fractions mean nothing.

**The two new 3902641 pairs:**

| | 16 | 15 | 44 | 43 |
|---|---|---|---|---|
| date | 2025-06-05 | 2025-06-04 | 2025-07-03 | 2025-07-02 |
| `back` | 14.1° | 54.9° | 7.9° | 50.4° |
| θ_s / θ_v | 20.1/22.1 | 19.1/53.5 | 20.1/22.5 | 19.3/50.1 |
| R | 2.67 | 0.96 | 1.57 | 1.05 |
| Argo bbp(700) (10⁻⁴ m⁻¹) | 6.63 | 6.61 | 5.95 | 5.87 |
| models | r30f10/f20 | r30f10/f20 | r30f20/f30 | r30f20/f30 |
| RH 925 hPa | 16 % | 34 % | 21 % | 28 % |
| `aot_865` | 0.064 | 0.043 | 0.037 | 0.049 |
| Lr % needed at 442/555/670 nm | +2.50/+2.76/+2.67 | | +0.87/+1.38/+1.23 | |

- As in the other 3902641 pairs, both cycles of each pair retrieved the
  same models.
- 44–43's offset is within 1σ at 442 nm (39 ± 51 × 10⁻⁵) but above it at
  555 nm (21 ± 14). It is a weak offset, not none: R falls from 1.57 to
  1.05.
- Figures: `figs/fig_atmcorr_budget_3902641_16_15.png` and
  `figs/fig_atmcorr_budget_3902641_44_43.png`.

**What this says about the offset (for the report):**

- Its size varies from pair to pair (f from 0.9 % to 4.2 % at 442 nm)
  at fixed geometry, float and season. So it is not a fixed function of
  `back`, θ_s or scan position in l2gen.
- The near cycles of 33 (back 6.3°) and 44 (back 7.9°) have almost the
  same geometry, scene, models and humidity, yet need +3.9 % and +0.9 %.
- **f does not follow the aerosol difference between the cycles.** I
  checked whether f grows when the far cycle carries more aerosol than
  the near one. It does not:

  | pair | `aot_865` near/far | far − near | f (442 nm) |
  |---|---|---|---|
  | 3902641/33–32 | 0.047/0.075 | +0.029 | +3.94 % |
  | 3902641/41–40 | 0.046/0.034 | −0.012 | +3.37 % |
  | 3902641/16–15 | 0.064/0.043 | −0.021 | +2.50 % |
  | 3902641/44–43 | 0.037/0.049 | +0.012 | +0.87 % |
  | 1902605/309–221 | 0.051/0.096 | +0.045 | +4.23 % |
  | 5905505/206–236 | 0.089/0.065 | −0.025 | −0.88 % |
  | 2902882/96–95 | 0.093/0.181 | +0.088 | +4.16 % |
  | 2902882/113–112 | 0.077/0.098 | +0.021 | +0.38 % |

  41–40 and 16–15 have less aerosol in the far cycle yet need 2.5–3.4 %.
  113–112 has more and needs 0.4 %. So the far cycle's aerosol alone
  does not set the offset. L14 (which cycle carries the error) stays open
  for the report.

**Code:** `l2gen_switches.py` has two new steps:
- `lronly`: probes, `gain_check` and `lr_vis` only, for
  `LR_ONLY_PAIRS` = 3902641/16–15 and 44–43;
- `table`: the all-pair table above, which also checks that every
  `gain_check` reproduces the baseline exactly.

**Commands that worked:**

```
cd papers/bbp/Analysis/py
python l2gen_humid.py prep 3902641 16 15 44 43
python l2gen_run.py run 3902641 16 && python l2gen_run.py compare 3902641 16   # etc.
python l2gen_budget.py 3902641 16 15 run && python l2gen_budget.py 3902641 16 15 report
python l2gen_switches.py lronly
python l2gen_switches.py table
```

**Questions for you:**

None. Prompt 15 is complete.

### Report

#### 1. The `l2gen` results in the report (prompt 16) (2026-12-19)

**Done:** `papers/bbp/Analysis/atmospheric_corrections_report.md` now holds
the `l2gen` work. `additive_offset_report.md` got one dated line under §7.

**What was added:**

| section | content |
|---|---|
| Summary | rewritten: the `l2gen` findings first, then the aerosol products, then what is not established |
| §7 | the eight pairs, the run setup, and the reproduction of the NASA L2 |
| §8 | the offsets of the eight pairs (figure 4), scan position and `back` |
| §9 | the budget: the conversion to Rrs units, the terms, and the percentage each term would need (figure 5) |
| §10 | the Rayleigh test with the pressure (figure 6) |
| §11 | the switches and their substitutes (figure 7) |
| §12 | what separates the pairs with an offset from those without: f, humidity, aerosol, and which cycle carries the error |
| §13 | the aerosol tables |
| §14 | hypotheses, each tested step scored against the four requirements |
| §15 | conclusions and open points |

**What was revised in the "Aerosol products" sections** (each marked with
the date):

- §2: a pointer to where the model pair and humidity now come from.
- §5: ABSAER marks the worst matchups but does not change their Rrs.
- §6: a new block on what the `l2gen` runs do to the two readings. The
  "aerosol step" reading survives only as an error in the spectral
  extrapolation of the aerosol; the "something brightens the scene" reading
  is not supported by the glint and whitecap terms.

**The figures of prompts 14 and 15 were not on this laptop.** The six
workstation figures (four budgets, and the six-pair versions of
`fig_atmcorr_pairs.png` and `fig_atmcorr_switches.png`) were never added
to git, and the caches were not copied back. oceandata answers from here
today, so I re-ran those prompts' runs on the laptop instead of asking
you to copy files:

- Downloaded the L1B, NASA L2 and ancillary files of 2902882/96, 95, 113,
  112 and 3902641/16, 15, 44, 43 (about 17 GB under `scrutinize/`).
- Baselines: 4 of the 8 match the NASA L2 exactly and 4 to one
  quantization step.
- Budgets, all switches, the Lr-only runs, `lr_check_table.txt` and the
  two shared figures.
- **Every number agrees with the workstation's** (Q&A/l2gen entries 10
  and 11): the offsets, indices, f values and the Lr-check fractions of
  all eight pairs.

**Numbers the report corrects or adds, against the Q&A entries:**

- **Glint is not zero at every near pixel.** Cycle 113 has a glint term
  of 0.3–1.8 % of Lt′. It is zero at the other 15 pixels.
- **One aerosol model moves the offset by up to ±430 × 10⁻⁵ sr⁻¹** at
  442 nm (2902882/96–95 with r50f80), not ±270 (the largest of the first
  four pairs).
- **The BRDF factor of the near cycle is 1.3–7.3 % lower** over all
  pairs (entry 8 had 2–4 % for four pairs).
- **R of the 2902882 cycles**, which entry 10 did not give: 4.41 (96),
  1.17 (95), 1.60 (113) and 2.08 (112). So by the Argo bbp, cycle 96 is
  high and cycle 95 agrees with Argo. That is against entry 10's hint
  that the far cycle 95 carries the error. The report gives both hints
  and leaves L14 open, as you asked.

**A point of interpretation you may want to change.** Entries 3 and 4
called the aerosol "too flat" to make the offset. That holds for one
factor on La. It does not exclude an error in the extrapolation of the
aerosol from the near infrared (the ratio ε), which by its nature grows
to the blue. The report lists this under "Not tested" in §14, because
no fixed-aerosol run is possible for OCI.

**Questions for you:**

- R1. **The untracked figures.** `figs/` now holds 8 budget figures and
  the six-pair `fig_atmcorr_pairs.png` and `fig_atmcorr_switches.png`,
  made on this laptop. Only three `l2gen` figures are in git. If you
  also add the workstation's copies there, the two shared figures will
  conflict; they should be identical in content.
>A.
- R2. **Budget figures in the report.** §9 embeds only the budget figure
  of 33–32 and lists the other seven by path. Embed all eight?
>A.
- R3. **The next step.** §15 proposes, in order: the clear-water test of
  which cycle carries the error (L14), what differs between 33–32 and
  44–43, f mapped over tens of pairs, and an independent Rayleigh
  calculation near backscatter. Which should become the next prompt?
>A.

### Next steps

#### 1. Two new prompt docs (prompt 17) (2026-12-25)

**Done:** two prompt docs in `papers/bbp/prompts/`. Nothing was run
beyond counts from the cached matchup table.

| doc | line of investigation | questions for you |
|---|---|---|
| `f_estimates.md` | `f` for many more pairs, and what it depends on | F1–F10 in its Q&A/Prep |
| `bbp_fits_600nm.md` | bbp from BING fits that ignore Rrs beyond 600 nm | B1–B9 in its Q&A/Prep |

Each holds Goals, Context with the three reports, Code, the Matchup
Sample, a Prep prompt for you to run after answering, a draft plan and a
Logs section.

**Points you may want to know before answering:**

- **`f_estimates.md`:**
  - The sample holds 590 near matchups; 420 of them, in 146 floats, have
    a far cycle at `back` > 50° in the same float. The strict limits of
    prompt 14 gave 53 pairs.
  - The cost is the L1B download (1.7–1.9 GB per cycle), not the runs.
  - One pair's offset has a 1σ of about 1.1 % in `f` at 442 nm, from the
    L2 uncertainties. So I ask about control pairs and a spectral fit.
- **`bbp_fits_600nm.md`:**
  - A cut at 600 nm falls in the 588–613 nm gap of the fitted spectrum.
    It keeps 76 bands, all from the blue detector, which stops at
    605.7 nm.
  - The `pab` command has no option for the fit window. A small code
    change is needed, and a new image for Nautilus.
  - The earlier reports find the offset near backscatter at every
    wavelength. That predicts a fit below 600 nm will not by itself
    remove the excess there. The doc states both predictions.

**Still open here:** R1–R3 of Q&A/Report entry 1. `f_estimates.md` takes
up the third open point of R3.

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

### 2026-12-15 (Prompts revised from Q&A/Prep answers, Prep prompt 1)

Read the answers to P1–P7 and revised the prompts. No analysis was run.
Model: Fable 5.2. Details are in Q&A/Prep entry 2.

- **Aerosol products:** split the one prompt into prompts 1–6 (inventory,
  extract, figure against `back`, θ_s control, per-matchup offset, sign and
  write-up). Prompt 1 still ends with a stop for the go-ahead.
- **`l2gen`:** renumbered to prompts 7–10.
  - Prompt 7 has the 10 % acceptance rule (P3). The pair's own offset is
    now measured before the check, because the rule needs it.
  - Prompt 9 is new: baseline and budget for a second pair, cycles 41/40
    (P5).
  - Prompt 10 runs every switch on both pairs.
- **Report:** prompt 11 now completes a new report,
  `atmospheric_corrections_report.md`, started in prompt 6 (P6).
- **Edited `additive_offset_report.md`:** removed the empty §8 and §9;
  replaced the reference to "prompt 5" and "prompts 6–8" in §6 with a
  pointer to the new report; added a row to its Files table.
- **Context and Deferred** updated to match (new report; pair 41/40 moved
  out of Deferred).
- **Learned:** pair 41/40 has `back` 18° / 55° and Argo bbp(700) equal to
  1 %. Its reference is clean but its near cycle is at the edge of
  "near". Pair 16/15 (`back` 14° / 55°) is the next candidate.
- **Not verified:** the same items as in the previous log entry.

### 2026-12-15 (L2 AOP inventory and remote-read cost, Aerosol products prompt 1)

Inventoried one L2 AOP granule by lazy remote read and timed one-pixel
reads on two granules. Model: Opus 5.5 for the measurements, as a
subagent; Fable 5.2 wrote this entry and the Q&A. Details and the
questions A1–A4 are in Q&A/Aerosol products entry 1. Stopped there for
the go-ahead.

- **Done:**
  - Listed every group and variable of
    `PACE_OCI.20250622T112257.L2.OC_AOP.V3_2.nc`.
  - Compared five fsspec cache settings.
  - Repeated the timing three times on each of two granules.
  - Tried direct S3, `pab.pace.cloud.open_s3` and threads.
- **Learned:**
  - Besides Rrs the file has only `aot_865`, `angstrom`, `avw`, `nflh` and
    `l2_flags`. It has no humidity, no aerosol model, no geometry and no
    `chlor_a`.
  - The `l2gen` parameters of the NASA run are stored in
    `processing_control/input_parameters`. NASA used
    `l2gen 10.1.0-V2026.2`, `pol_opt=3` and `absaer_opt=2`. The MERRA-2
    ancillary files are named.
  - A one-pixel read of `aot_865` and `angstrom` costs 2.5–4.5 s and
    2 MiB per granule with a 1 MiB block cache. The request count sets the
    time.
  - Direct S3 is denied from this Mac. Threads do not help with `h5py`.
  - The cycle-33 pixel of float 3902641 has `l2_flags` = 131076, which I
    read as PRODWARN and ABSAER. The bit order is not checked against the
    file.
- **Not done:** no extraction beyond two pixels; nothing cached; no code
  added to `fig_atmcorr.py` yet.
- **Scratch files** (not kept): the scripts and the full inventory dump
  are in the session scratchpad.

### 2026-12-15 (Aerosol products at 1,266 fitted pixels, Aerosol products prompt 2)

Extracted `aot_865`, `angstrom` and `l2_flags` at the fitted pixel of
1,266 matchups. Model: Opus 5.5. Details are in Q&A/Aerosol products
entry 2.

- **Code:** new module `papers/bbp/Analysis/py/fig_atmcorr.py`, with
  `load_table` (adds the granule URL from `pab.db`, read-only),
  `select_subset`, `read_pixel`, `check_flag_bits`, `extract_aerosol` and
  `extraction_report`. Run it with `python fig_atmcorr.py 1`.
- **Cache:** `$PAB_DATA_DIR/scrutinize/atmcorr_aerosol_v2.1.csv`, written
  row by row and keyed by `matchup_id`. A failed granule is retried three
  times and then cached with its error.
- **Subset:** every matchup of the 34 floats with at least 3 near and 3
  far (966), plus 100 per `back` group (< 20°, 20–50°, > 50°) drawn at
  random from the other floats with seed 1 (300).
- **Run:** 84 min serial, 3.9 s median per granule, no failures and no fill
  values.
- **Problem hit:** the flag-bit check stopped on the first read because the
  file names several unused bits "SPARE". The check now skips that name.
- **Learned:**
  - The flag bit order in the files matches `pab.pace.flags`.
  - Of the matchups we call not flagged, ABSAER is set on 27 % at
    `back` < 20° and 14 % beyond 50°, in both parts of the subset.
  - MODGLINT also rises towards small `back`, and HIPOL appears only beyond
    50°.
  - These are flag counts, and `back` is tied to `iy` and θ_v across the
    swath.
- **Not done:** no figure (that is prompt 3).

### 2026-12-15 (Answers A5–A6: ABSAER split added, full sample extraction started)

Read the answers to A5 and A6. Model: Opus 5.5. Prompt 3 was not run.

- **A5 (yes):**
  - Prompt 3 now splits the binned medians by ABSAER and gives the
    fraction of ABSAER matchups per `back` bin.
  - Prompt 5 now repeats the offset correlations with the ABSAER matchups
    dropped, and compares the near offset with and without them.
- **A6 (run now, on this Mac):**
  - Added step 2 to `fig_atmcorr.py` (`python fig_atmcorr.py 2`). It
    extracts every matchup of the sample not yet in the cache; the others
    are labelled `part = rest`.
  - Started the run for the remaining 1,464 matchups (about 1 h 40 min).
    Prompt 3 now uses all 2,730 and first checks that the cache is
    complete.

### 2026-12-15 (Full-sample aerosol extraction finished, after A6)

`python fig_atmcorr.py 2` read the remaining 1,464 matchups in 96 min.
Model: Opus 5.5. Results are under A6 in Q&A/Aerosol products entry 2.
Prompt 3 was not run.

- **Cache:** `$PAB_DATA_DIR/scrutinize/atmcorr_aerosol_v2.1.csv` now holds
  all 2,730 matchups (577 floats), with no failed reads and no fill
  values. Total read time over both runs was 181 min.
- **Learned:**
  - Over the full sample, ABSAER is set on 21.7 % of matchups at
    `back` < 20°, 13.7 % at 20–50° and 10.2 % beyond 50°.
  - MODGLINT falls from 20.3 % to 8.4 % over the same groups, and HIPOL is
    found only beyond 50° (15.4 %).

### 2026-12-15 (aot_865 and angstrom against back, Aerosol products prompt 3)

Made `figs/fig_atmcorr_aerosol.png` and its report. Model: Opus 5.5.
Details are in Q&A/Aerosol products entry 3. Prompt 4 was not run.

- **Code:** added to `fig_atmcorr.py` the functions `load_aerosol` (which
  checks that the cache is complete), `per_float_aer`, `aerosol_analysis`,
  `aerosol_report` and `fig_atmcorr_aerosol`, and step 3
  (`python fig_atmcorr.py 3`). Binning reuses `fig_red_scan.binned_boot`
  and `zone_of`.
- **Figure:** two rows (`aot_865`, `angstrom`) and three columns: the
  scatter with medians per zone; the medians with and without ABSAER,
  plus the ABSAER fraction; and the per-float near − far differences for
  far > 50° and > 40°.
- **Learned:**
  - `aot_865` does not rise near backscatter. The per-float near − (> 50°)
    difference is −0.022, with 5 of 26 floats positive.
  - `angstrom` is higher near backscatter. The per-float difference is
    +0.34, with 23 of 26 floats positive, at a nearly fixed θ_s (median
    Δθ_s −6°). The trend remains without ABSAER (+0.25, 16 of 19
    positive).
  - The step in α at `back` 40° inside the mid-swath and high-edge zones
    coincides with θ_s rising from 30–55° to 59–65°, so prompt 4 matters.
  - 32 matchups sit at the α floor (−0.16), 28 of them at `back` < 20°.
  - The median change in α has the opposite sign from the one the doc
    proposed. The α floor has the proposed sign but covers only 5 % of
    the near matchups.
- **Questions:** A7 (the α floor in prompt 5) and A8 (a θ_s bin ≥ 60° in
  prompt 4).

### 2026-12-15 (Aerosol products at fixed θ_s, Aerosol products prompt 4)

Read the answers to A7 and A8, and made
`figs/fig_atmcorr_aerosol_thetas.png` and its report. Model: Opus 5.5.
Details are in Q&A/Aerosol products entry 4.

- **A7:** prompt 5 now compares the Rrs offset of the near matchups at the
  α floor with the other near matchups.
- **A8:** I read "do ≥ 45 and ≥ 60" as keeping ≥ 45° and adding ≥ 60° as
  an overlapping panel. 45–60° is reported in the text. Prompt 4's text
  was updated to match.
- **Code:** added `THETA_S_BINS`, `thetas_analysis`, `thetas_report`,
  `fig_atmcorr_aerosol_thetas` and step 4 (`python fig_atmcorr.py 4`).
  The curve without ABSAER is now purple in both figures; it was green,
  the same colour as the high-edge zone.
- **Learned:**
  - Near backscatter exists only at θ_s < 45° (7 near matchups above).
  - At θ_s 0–30° and 30–45°, α near minus far (> 50°) is +0.33 and +0.26.
    `aot_865` near minus far is −0.014 and −0.015.
  - α falls with `back` in every θ_s bin and in the low-edge zone at fixed
    θ_s (0.82 to 0.58 over `back` 40–70°).
  - `aot_865` changes with θ_s (latitude and season), but not upwards
    near backscatter.
  - The rise of α near backscatter is not explained by θ_s or air mass. It
    remains tied to `back`, θ_v and the scan position, which this test
    cannot separate.

### 2026-12-15 (Rrs offset against the aerosol products, Aerosol products prompt 5)

Correlated the per-matchup Rrs offset with the aerosol products, at fixed
`back`, with and without ABSAER, and for the α floor. Model: Opus 5.5.
Details are in Q&A/Aerosol products entry 5.

- **Code:** added to `fig_atmcorr.py` the functions `offset_table`,
  `partial_spearman`, `offset_analysis`, `offset_report` and
  `fig_atmcorr_aerosol_offset`, and step 5 (`python fig_atmcorr.py 5`).
- **Figure:** `figs/fig_atmcorr_aerosol_offset.png`, made because it shows
  that the ABSAER matchups carry the largest near offsets, and that the
  near offset stays positive where Δ`aot_865` < 0.
- **Learned:**
  - The retrieved `aot_865` and `angstrom` correlate weakly with the
    offset (|ρ| ≤ 0.18).
  - Relative to the float's far median, Δ`aot_865` correlates with the
    red-continuum offset (ρ = +0.30 at fixed `back`; +0.43 within
    `back` < 20°), and Δα anti-correlates with it (−0.24; −0.32). The
    pattern survives without ABSAER.
  - ABSAER near matchups (33 %) have 1.8–2.8 times the offset of the rest.
    Dropping them lowers the median near offset by 16–24 %. Near R is 2.23
    with ABSAER and 1.56 without, at the same Argo bbp.
  - The α floor has only 9 near matchups in the float-referenced sample,
    which is too few to conclude.
  - Within the near group the sign is the proposed one (greyer aerosol,
    larger offset); across the groups it is the opposite.
- **Question:** A9 (add `absaer_opt = 0` to prompt 10).

### 2026-12-15 (The sign, and the new report, Aerosol products prompt 6)

Read the answer to A9, stated the sign, and started
`papers/bbp/Analysis/atmospheric_corrections_report.md`. Model: Opus 5.5.
Details are in Q&A/Aerosol products entry 6.

- **A9:** added `absaer_opt = 0` to the aerosol switches of prompt 10, with
  pair 41/40 (no ABSAER at the fitted pixel) as its control.
- **Report:** a header, a Summary, and these sections:
  - §1 sample;
  - §2 what the L2 file holds, and the flags;
  - §3 the aerosol products against `back` (figure 1);
  - §4 at fixed θ_s (figure 2);
  - §5 the Rrs offset against the aerosol (figure 3);
  - §6 the sign;
  - §7 an `l2gen` placeholder;
  - a Files table.
- **New number:** the τ_a(443) implied by τ_a(865) and α. Within floats it
  is lower near backscatter by 0.013 (7 of 26 floats positive).
- **Learned:** the median sign is the opposite of the proposed one (α
  higher near backscatter). The proposed sign appears only within the near
  group and at the α floor. The products alone cannot fix the sign,
  because `l2gen` carries the NIR reflectance to the blue with ε(λ, 870),
  which depends on phase functions near backscatter.
- **Edited `additive_offset_report.md`:** removed "(not yet written)" from
  its Files row.

### 2026-12-16 (l2gen on pair 33/32, first session; blocked on getanc, l2gen prompt 7)

Started prompt 7. Model: Opus 5.5. Details are in Q&A/l2gen entry 1. Not
finished: no baseline yet.

- **Code:** new driver `papers/bbp/Analysis/py/l2gen_run.py`, with the
  steps `download`, `getanc`, `run` and `compare`.
- **Downloaded** the L1B and NASA L2 of cycles 33 and 32 into
  `$PAB_DATA_DIR/scrutinize/3902641_{33,32}/`.
- **Checked:** NASA's recorded `l2gen` options against our defaults (they
  match). `l2gen` runs on this Mac at 14 scans/s, and its output grid
  matches the NASA grid exactly.
- **Measured** the pair's own offset from the cached NASA spectra: 182,
  72, 42 and 28 × 10⁻⁵ sr⁻¹ at 442, 555, 620 and 672 nm; red continuum
  34; index −3.8 (413–586 nm). The implied Δbb is 5–8 × 10⁻⁴ m⁻¹ in the
  blue-green and rises to 2.3–2.6 × 10⁻³ in the red.
- **Blocked:** `getanc` times out on `oceandata.sci.gsfc.nasa.gov`. That
  host and `oceancolor.gsfc.nasa.gov` do not answer from this Mac, inside
  or outside the sandbox; the Earthdata hosts do. The reformatted MERRA-2
  files are not in CMR. A background loop retries every 10 min for 3 h.
- **A climatology test run** (not a baseline) keeps 80–90 % of the pair's
  offset, and drops ABSAER at both pixels.
- **Question:** L1 (fetch the ancillary files from another network).
- **Update, 03:50 PST.**
  - All 18 getanc retries failed (connect timeout), so getanc is dropped.
  - New `nasaanc` step: it builds the ancillary par file from the file
    list recorded in the NASA L2.
  - The 2 CMC SST files came from PO.DAAC into
    `$PAB_DATA_DIR/scrutinize/anc_files/`.
  - The 12 MERRA-2 files are left. New `papers/bbp/Analysis/py/fetch_anc.sh`
    fetches them on the CA workstation.
  - L1 is reworded to ask for that.

### 2026-12-16 (l2gen baseline reproduces the NASA L2 for pair 33/32, l2gen prompt 7 done)

Finished prompt 7. Model: Opus 5.5. Details are in Q&A/l2gen entry 2.

- **Ancillary files.** You fetched the 12 MERRA-2 files on the CA
  workstation. The `nasaanc` step wrote both `anc/l2gen.anc` files from the
  NASA L2's own list.
- **Baselines** for cycles 33 and 32 ran in 12 s each, over a 101 × 101
  box.
- **Comparison with the NASA L2:**
  - The fitted pixels agree to within 2 × 10⁻⁶ sr⁻¹: two bands for cycle
    33 and none for cycle 32 differ by one step.
  - Over the box, the largest |ΔRrs| is one step, and the valid masks are
    identical.
  - The aerosol products agree to within 1 × 10⁻⁴.
  - Only 11 box-edge pixels differ in STRAYLIGHT, because a subset run
    cannot see clouds outside the box.
  - **Accepted under the quantization branch.**
- **Learned:**
  - V2026.4 reproduces the V3.2 processing exactly.
  - The climatology test's change is entirely ancillary. Cycle 33 is ten
    times more sensitive to it than cycle 32.
- **Prepared prompt 9:**
  - Downloaded the NASA L2 for 3902641/41 and /40.
  - Fetched their 2 CMC files.
  - Added their 12 MERRA-2 files to `fetch_anc.sh`.
- **Question:** L2 (fetch those MERRA-2 files on the workstation).

### 2026-12-16 (Atmospheric-correction budget of pair 33/32, l2gen prompt 8)

Prompt 8 done. Model: Opus 5.5. Details are in Q&A/l2gen entry 3.

- **Read L2:** the pair-2 MERRA-2 files are in `anc_files/`, so prompt 9
  can run here.
- **Code:**
  - New `papers/bbp/Analysis/py/l2gen_budget.py`, with the pair as an
    argument: run, read, conversion, analysis, report, figure.
  - `l2gen_run.run_l2gen` now accepts a product list.
- **Runs:** three budget runs per cycle, because l2gen allows at most 1,000
  products per file and each term needs the `_vvv` suffix. Each run's Rrs
  equals the baseline's.
- **Learned:**
  - The l2gen budget, found empirically, gives X_Rrs = X·tg_sol·brdf /
    (t_sen·Es). `Lt` already includes the gain.
  - Rrs rebuilt from the terms closes to ≤ 0.43 × 10⁻⁵ sr⁻¹ over
    400–700 nm.
  - `F0` and `fsol` cannot be written as products.
  - `aer_ratio` is `aer_model_ratio`.
- **Figure:** `figs/fig_atmcorr_budget_3902641.png`.
- **Result for this pair:**
  - Only Rayleigh (+4 %) or the whole TOA radiance (−3 %) in the near
    cycle can make the offset with one percentage at every band. Their
    indices are −4.8 and −4.4, against −3.8 for the offset.
  - Aerosol is too flat: it would need +37 % to +9 %, with index −0.8.
  - The transmittances (26–230 %) and BRDF (−21 to −70 %) are excluded.
  - Glint and whitecaps are zero, and polcor ≈ 1.
  - The BRDF factor differs by −2.5 to −3.2 % between the cycles. That
    reduces the offset by about 10 % in the blue.
  - Both cycles have the same aerosol models (r30f10/f20) and α 1.21. The
    near cycle has 40 % less aot.
  - A gain error alone would cancel in the pair. So the candidates are a
    Rayleigh error near backscatter, or a radiance error that depends on
    the scan position (`back` and scan position change together here).
- **Question:** L3 (a pressure-scaling run, or a same-scan-position pair,
  to separate Rayleigh from TOA).

### 2026-12-16 (L3 prompts added; second pair 41/40 run, l2gen prompt 9)

Model: Opus 5.5. Details are in Q&A/l2gen entry 4.

- **L3 (do both, as separate prompts):**
  - Added prompt 10 (Rayleigh test: pressure scaled for the near cycle,
    half-scale, far-cycle control).
  - Added prompt 11 (search for a pair at the same scan position, fetch
    its files, repeat prompts 7–8, compare three pairs).
  - Renumbered the switches to 12 and the report to 13, and updated the
    forward references.
- **Prompt 9:**
  - Downloaded the L1B for cycles 41 and 40. The baselines reproduce NASA
    at the fitted pixels to one quantization step.
  - Cycle 40 has two box pixels, 29 and 45 pixels from the fitted pixel,
    where the aerosol retrieval differs, probably because of what lies
    outside the box. Accepted.
- **Offset 41 − 40:** 149, 64, 38 and 23 × 10⁻⁵ sr⁻¹ at 442, 555, 620 and
  672 nm; index −3.98 ± 0.40. That is 0.82–0.90 of pair 33/32, with the
  same shape. The implied Δbb in the blue-green is the same (4.5–12 × 10⁻⁴).
- **Budget:**
  - Again only Lr (+3.4 to +4.2 %) or Lt′ (−2.5 to −3.0 %) fit with one
    percentage.
  - The aerosol differences are opposite in the two pairs: the near cycle
    has less aot in 33/32 and more in 41/40, while the offset is the same.
  - The BRDF works against the offset in both, at 6–11 % in the blue.
- **Code:**
  - `l2gen_budget.pair_report` (offset, σ, Δbb, red continuum, indices).
  - `fig_atmcorr_budget_3902641_41_40.png`.

### 2026-12-16 (Rayleigh test with the surface pressure, l2gen prompt 10)

Model: Opus 5.5. Details are in Q&A/l2gen entry 5.

- **Code:**
  - New `papers/bbp/Analysis/py/l2gen_rayleigh.py` (probe the pixel
    pressure; full, half and control runs; analysis; report; figure).
  - `l2gen_budget.run_budget`/`read_budget` take a run tag and extra par
    options. `aot_865` and `pressure` were added to the budget products.
- **Runs:** near-cycle pressure raised by 3.94 % (33) and 3.37 % (41), so
  Lr at 442 nm rose by 3.80 % and 3.26 % (targets 3.94 and 3.37); half
  runs; far-cycle controls. Twelve budget runs of 10–12 s each.
- **Result:**
  - The larger Lr removes 69–71 % of the offset at 442 nm, but only
    28–31 % at 672 nm. The change has index −5.7 against −3.8 to −4.0 for
    the offset.
  - It falls short because the higher NIR Lr lowers the retrieved aerosol
    (`aot_865` −5 %, α −0.08 to −0.16). La then falls by a nearly flat
    15–45 × 10⁻⁵, which gives the red back.
  - The response is not linear, because the aerosol models are chosen in
    steps.
  - The controls leave the pair's difference unchanged (174 against 182,
    149 against 149).
  - Both pairs respond the same way.
- **Learned:** an Lr error that is the same fraction at every band,
  including the NIR, cannot explain the offset on its own. An error
  confined to the visible (Lr or Lt′) is not tested by this.
- **Figure:** `figs/fig_atmcorr_rayleigh_3902641.png`.
- **Question:** L4 (pressure plus fixed aerosol, as the first switch of
  prompt 12).

### 2026-12-16 (L4 added to prompt 12; same-scan-position pairs found, l2gen prompt 11 first half)

Model: Opus 5.5. Details are in Q&A/l2gen entry 6.

- **L4:** the visible-only Lr check (higher pressure, aerosol held at the
  baseline) is now the first item of prompt 12.
- **Code:**
  - New `papers/bbp/Analysis/py/l2gen_samescan.py`: a tiered pair search
    over the matchup table, with the Argo mixed-layer chlorophyll from
    `pab.db` (read-only) and the NASA Rrs offsets.
  - `l2gen_run.py`: `download` takes `keys`. New steps `nasa` (L2 only),
    `ancnames` (print the L2's ancillary list) and `cmc` (fetch the CMC
    SST file from PO.DAAC with earthaccess).
  - `fetch_anc.sh`: 24 more MERRA-2 names, for 1902605/309, 221 and
    5905505/206, 236.
- **Result:**
  - No pair meets the strict limits. Near-backscatter views exist only at
    iy > 500, and there back > 50° needs θ_s ≈ 70°.
  - At a fixed scan position, back changes only with θ_s, which means
    with the season. So the candidates are 70–439 days apart and the far
    cycle is a winter scene.
  - Of 20 relaxed pairs (far > 40°, |Δiy| ≤ 80, bbp within 20 %), only
    two also agree in chlorophyll. They disagree on the NASA data:
    - 1902605/309–221 has the offset (R 2.2 against 1.0; 216/76/18 ×
      10⁻⁵ at 442/555/672 nm).
    - 5905505/206–236 has none (R 1.09 against 1.05).
  - Recommended 1902605/309–221 (same iy and θ_v), with 5905505/206–236
    suggested as a second.
  - At mid-swath, the median R stays at 1.3–1.4 beyond back 40°, against
    1.0 at the low edge. This hints at a scan-position term, but it is
    uncontrolled for θ_s and season.
- **Data:** NASA L2s, L1Bs and CMC files for the four cycles;
  candidate table in `$PAB_DATA_DIR/scrutinize/samescan_candidates.txt`.
- **Stopped** for the MERRA-2 fetch on the CA workstation (L5) and the
  choice of pairs (L6).

### 2026-12-16 (Same-scan-position pairs through l2gen, l2gen prompt 11 done)

Model: Opus 5.5. Details are in Q&A/l2gen entry 7.

- **Ancillary files:** the 24 new MERRA-2 files had landed in
  `anc_files/anc_files/`. I moved them up one level; the identical
  duplicates of the old 24 are still in the nested folder.
- **Runs:**
  - Baselines for 1902605/309, 221 and 5905505/206, 236 all reproduce the
    NASA L2 to one quantization step.
  - Three budget runs per cycle; the budgets close to within 0.67 × 10⁻⁵.
- **Code:** `l2gen_samescan.py compare` gives a table of the four pairs and
  `figs/fig_atmcorr_pairs.png`.
- **Figures:** `figs/fig_atmcorr_budget_1902605_309_221.png`,
  `figs/fig_atmcorr_budget_5905505_206_236.png`,
  `figs/fig_atmcorr_pairs.png`.
- **Result:**
  - 1902605/309–221 (same column, θ_s changes instead) has the offset with
    the same size and shape as the 3902641 pairs: 216/76/18 × 10⁻⁵ at
    442/555/672 nm, index −3.97 ± 0.43. So scan position is not required.
  - 5905505/206–236 (same column, similar change in `back`) has none, so
    `back` alone does not set it.
  - The three offsets nearly coincide in absolute terms from 450 to
    700 nm, despite a factor-of-two difference in bbp. That fits an
    additive term better than a multiplicative one.
  - The 1902605 budget again needs Lr (+4.2/+4.3/+2.1 %) or Lt′
    (−3.6/−3.2/−1.3 %), but the red needs about half the blue percentage.
  - Whitecaps, BRDF and the transmittances are ruled out, as before.
  - The three offset pairs have dry near cycles (RH 29–37 %); the null
    pair's near cycle has RH 98 % (r90 models). That is a lead for
    prompt 12's humidity switch, not a result.
- **Learned:** at a fixed scan position, `back` can only change through
  θ_s, which means through the season. Clean same-position pairs are
  therefore months apart and rare: 2 of 20 relaxed candidates also agree
  in chlorophyll.
- **Questions:** L7 (run prompt 12 on the null pair too?) and L8
  (population check of the offset against humidity).

### 2026-12-17 (L7/L8 read; the switches on four pairs, l2gen prompt 12)

Model: Opus 5.5. Details are in Q&A/l2gen entry 8.

- **Answers:** L7, run the switches on 5905505/206–236 as well; L8, no
  population humidity check yet.
- **What this install allows:**
  - Only the principal-component aerosol tables are installed for OCI, so
    every fixed-aerosol mode (`aer_opt` −2, −5, −8, a fixed model)
    segfaults; only −17/−18 run.
  - Non-default `aer_opt` also needs `proc_uncertainty=0`.
  - Substitutes:
    - visible-only Lr: per-band `gain` = vcal × (1 − f·Lr/Lt′), checked
      by a gain = vcal run that reproduces the baseline exactly;
    - model swaps: two-model `aermodels` lists (rough: they do not
      reproduce the cycle's own retrieval);
    - one shared model: one-model lists;
    - humidity: `relhumid` = the `sfc_humidity` product.
- **Code:** new `papers/bbp/Analysis/py/l2gen_switches.py` (probe run per
  cycle, switch runs, analysis, report, figure). f values cached in
  `$PAB_DATA_DIR/scrutinize/switches_f.json`; report in
  `switches_report.txt`.
- **Runs:** 8 probes and 64 switch runs, about 10 s each.
- **Figure:** `figs/fig_atmcorr_switches.png` (4 pairs × aerosol and other
  switches).
- **Result:**
  - A visible-only Lr (or Lt′) error of 3.4–4.2 % in the near cycle
    removes the 3902641 offsets at every band (0.80–1.00) and meets all
    four requirements. Prompt 8's arithmetic holds in the full chain.
    1902605 is over-corrected in the red (1.3–1.7).
  - Near-surface RH: 4–17 % in the 3902641 pairs and −2 to −4 % in 1902605.
  - absaer_opt = 0: exactly nothing (flag only).
  - pol_opt = 0: ≤ 1.6 × 10⁻⁵.
  - brdf_opt = 0: exactly the predicted 1/brdf, and the offset grows by
    4–13 %.
  - One shared aerosol model moves the offset by up to ±270 × 10⁻⁵ with
    pair-dependent sign, and only with negative red Rrs.
  - Both 3902641 pairs retrieved the same model pair in both cycles.
- **Learned:**
  - The aerosol model ratio product has valid_range 0–1 but l2gen allows
    −0.1 to 1.2; cycle 206's "NaN" is −0.0066.
  - Since V3.1, l2gen uses the 925 hPa RH from the profile file instead of
    the near-surface RH from the MET file.
- **Questions:** L9 (figure name) and L10 (one more pair, or the classic
  aerosol tables, before the report).

### 2026-12-17 (L9/L10 read; prompts 13–15 added for the CA workstation)

Model: Opus 5.5.

- **L9:** the figure name `figs/fig_atmcorr_switches.png` is kept.
- **L10:** all three next steps, to be run on the CA workstation. New
  section "l2gen on the CA workstation", which starts with setup checks:
  OCSSW must be V2026.4, plus `ocssw_env.sh` paths, the python
  environment, `pab.db` and the cached table, and NASA's ancillary files
  through `fetch_anc.sh`/`nasaanc`. It is followed by:
  - **Prompt 13:** find and install the classic OCI aerosol tables in a
    separate folder, check `aer_opt=-5` against the baselines, then run
    the fixed model pair, fixed `aot` and pressure-based visible-Lr
    switches on all four pairs.
  - **Prompt 14:** a pair whose near cycle has RH ≥ 80 %, outside the
    Tasman Sea. The RH comes from the MERRA-2 PROFILE (925 hPa) and MET
    files of the candidates. Then prompts 7, 8 and all switches.
  - **Prompt 15:** a pair from another region with the 3902641 geometry
    (mid-swath against low edge, |Δθ_s| ≤ 3°). Then prompts 7, 8, all
    switches, and a table of f and the Lr-check fractions for all pairs.
    Optional: 3902641 pairs 16/15 and 44/43.
- **Renumbered:** the report is now prompt 16 (results of prompts 7–15).
  Its placeholder in prompt 6 and the Deferred list were updated.

### 2026-12-17 (Classic OCI aerosol tables do not exist; workstation not set up, l2gen prompt 13)

Model: Opus 5.5. Run on the CA workstation (`profx`). Details are in
Q&A/l2gen entry 9.

- **Tables:** I read the OCSSW installer manifests on oceandata
  (`/manifest/tags/<tag>/oci/manifest.json`) at 12 tags, T2022.0 to
  T2026.13.
  - OCI aerosol tables first appear at T2023.25 and were rebuilt at
    T2023.31.
  - V2026.4 has the 80 `aerosol_oci_rXXfYY.nc` files only. Their title is
    "PCA Aerosol Model Data for OCI", from NASA's non-public `ac-luts`
    repository.
  - No classic (phase-function) table for OCI was ever served. The
    superseded T2023.25 files are no longer downloadable.
- **Why the fixed modes segfault:** in `aerosol.c`, a PCA table allocates
  only the principal-component arrays. `fixedaer`, `fixedmodpair` and
  `fixedaot` read the classic phase-function and multiple-scattering
  arrays, which are never allocated. Only −17/−18 have PCA versions.
- **Decision (per the prompt):** keep the prompt 12 substitutes. No new
  runs, no change to `l2gen_switches.py`, no new figure. The pressure
  version of the visible-only Lr check needs `aer_opt=-8` and cannot run;
  the gain version stands alone.
- **Workstation setup:**
  - code: up to date
  - `ocean14`: works
  - `pab.db`: present
  - **OCSSW:** not installed. There is only an unbuilt T2026.12 source
    tree in `/mnt/tank/Oceanography/ocssw/ocssw_src`.
  - **cached table:** `red_scan_v2.1_620-680.*` is missing.
  - A V2026.4 OCI install is about 16.5 GB of prebuilt linux_64 binaries
    and data. Installed at `$OS_COLOR/ocssw`, it works with
    `ocssw_env.sh` unchanged.
- **Learned:** l2gen's aerosol code switches to the PCA path from the
  table's title. The classic and PCA modes are separate code, not
  separate data, so a fixed-aerosol run for OCI would need new tables
  from NASA.
- **Questions:** L11 (install OCSSW V2026.4 here), L12 (copy the cached
  table from the laptop), L13 (go straight to prompt 14).
- **Files to copy back to the laptop:** none (only the prompt doc
  changed).
- **Update, same day (L11):** at your request I installed OCSSW V2026.4
  on the workstation. Command: `install_ocssw --tag V2026.4 --seadas --oci`,
  into `$OS_COLOR/ocssw`.
  - The install takes 15 GB, exited 0, and ran the OCI LUT update.
  - `l2gen --version` gives `msl12 10.3.0-V2026.4` through the unchanged
    `ocssw_env.sh`.
  - L12 (the cached table) is still open.

### 2026-12-17 (Humid near cycles found; l2gen part blocked by NASA outage, l2gen prompt 14 in progress)

Model: Opus 5.5. Run on the CA workstation. Details are in Q&A/l2gen
entry 10.

- **Setup:** L12/L13 answered (cached table copied; go to prompt 14).
- **Code:** new `papers/bbp/Analysis/py/l2gen_humid.py`.
  - `candidates`: the pair search.
  - `screen`: near-surface RH of the near cycle, MET files only.
  - `fetch`: parallel oceandata downloads with retries.
  - `rh`: the 925 hPa and near-surface RH, as l2gen computes them.
  - `check`: NASA's ancillary names against the pattern.
- **Validation:** the RH code reproduces l2gen's `humidity` and
  `sfc_humidity` of prompt 12 for all eight cycles to 0.1 %.
- **Result:**
  - Humid near cycles (925 hPa RH ≥ 80 %) carry a smaller offset than dry
    ones: median 22/3/−1 against 74/37/10 × 10⁻⁵ at 442/555/672 nm.
  - But 17 of 19 are subtropical or tropical, so humidity and region are
    confounded.
  - Recommended pair: 2902882/96–95 (NW Pacific; humid, with the offset,
    3902641 geometry). Companion without an offset: 2902882/113–112.
- **Blocked:** from about 19:00 PT, NASA's Earthdata cloud archive,
  Earthdata login and oceandata return 502/500 and TLS errors. No granule
  could be downloaded, and 13 MERRA-2 files are still missing. No l2gen
  run yet.
- **Learned:**
  - Each oceandata `getfile` request spends ~35 s in the Earthdata
    redirects whatever the file size, so parallel downloads matter.
  - In the Mediterranean summer, the 925 hPa RH can be 70 points below
    the near-surface RH.
- **Files to copy back to the laptop:**
  - `$PAB_DATA_DIR/scrutinize/humid_candidates.csv`, `humid_candidates.txt`
    and `humid_screen.csv`;
  - the new MERRA-2 files in `scrutinize/anc_files/` (optional; about
    9 GB).

### 2026-12-18 (Humid pairs through l2gen; six pairs on the workstation, l2gen prompt 14 done)

Model: Opus 5.5. Run on the CA workstation. Details are in Q&A/l2gen
entry 10.

- **NASA back:** the archive answered again on 2026-12-18.
  - Downloaded the L1B and NASA L2 of 2902882/96, 95, 113, 112 and of the
    eight earlier cycles (about 2.2 GB per cycle, under a minute each).
  - NASA's MERRA-2 names for 2902882/96 match the `anc_names` pattern
    exactly.
- **Code:**
  - `l2gen_humid.py prep`: download, MERRA-2 from the NASA list, CMC and
    `nasaanc` in one step.
  - The two pairs are added to `l2gen_switches.PAIRS` and
    `l2gen_samescan.ALL_PAIRS`.
  - Their MERRA-2 names are added to `fetch_anc.sh`.
- **Runs:**
  - 12 baselines: every one matches the NASA L2 exactly (zero difference,
    172 bands, whole box).
  - 6 × 3 budget runs.
  - Switches on all six pairs. The four earlier pairs reproduce prompt
    12's f values and fractions to the last digit.
- **Figures:**
  - `figs/fig_atmcorr_budget_2902882_96_95.png`
  - `figs/fig_atmcorr_budget_2902882_113_112.png`
  - `figs/fig_atmcorr_pairs.png` (6 pairs)
  - `figs/fig_atmcorr_switches.png` (6 pairs)
- **Result:**
  - 2902882/96–95 (humid near cycle, RH 91 %) has the offset, 196/47/17/4
    × 10⁻⁵, index −5.7. It needs f = +4.16 % of Lr at 442 nm, like the
    Mediterranean pairs, but less in the red. The visible-only Lr check
    over-removes the red (1.44–7.15).
  - 2902882/113–112, also humid, has none (f = +0.38 %). So humidity does
    not decide the offset.
  - Same float, region, season and humidity contrast: one pair with the
    offset and one without. The far cycle 95 (`aot_865` 0.18, Rrs(442)
    780 against 976 for 96 at equal chlorophyll) may carry it.
  - No other switch removes the offset.
- **Learned:**
  - The Linux V2026.4 binaries reproduce NASA's V3.2 L2 bit for bit; the
    macOS arm64 build matched to one quantization step.
  - The first pair whose cycles retrieved different aerosol models
    (r90 against r50) still needs the same f at 442 nm.
- **Questions:** L14 (near or far: which cycle carries the error?) and L15
  (take 96–95 as prompt 15's other-region pair?).
- **Files to copy back to the laptop:**
  - `$PAB_DATA_DIR/scrutinize/humid_candidates.csv`, `humid_candidates.txt`,
    `humid_screen.csv`, `switches_f.json`, `switches_report.txt`,
    `pairs_compare.txt`, `budget_2902882_96_95.txt`,
    `budget_2902882_113_112.txt`;
  - optionally the folders `2902882_96`, `_95`, `_113` and `_112` (runs
    and par files, about 9 GB with the L1B).

### 2026-12-18 (Remaining parts of l2gen prompt 15: 3902641 16/15 and 44/43, all-pair table)

Model: Opus 5.5. Run on the CA workstation. Details are in Q&A/l2gen
entry 11.

- **Answers read:**
  - L14: the Argo-chlorophyll test of which cycle carries the error waits
    and goes into the report as an open point.
  - L15: 2902882/96–95 is accepted as prompt 15's other-region pair, so
    no new search was made.
- **Runs:** 3902641/16, 15, 44 and 43.
  - Baselines: all exact against the NASA L2.
  - Budgets; probes; `gain_check` (exact) and `lr_vis`.
- **Code:** `l2gen_switches.py` steps `lronly` and `table`
  (`LR_ONLY_PAIRS`, `lr_table`).
- **Figures:** `figs/fig_atmcorr_budget_3902641_16_15.png` and
  `figs/fig_atmcorr_budget_3902641_44_43.png`.
- **Result:**
  - 96–95 needs f = +4.16 %, but the Lr check over-removes its red.
  - 16–15 needs a flat +2.5 % of Lr; the check closes it at every band
    (0.91–1.00).
  - The control 44–43 has a weak offset (39/21/16/9 × 10⁻⁵) and needs
    +0.87 %.
  - At one geometry and in one float, f ranges from 0.9 % to 3.9 %, so it
    is not fixed by the geometry.
- **Checked:** f does not follow the far − near `aot_865` difference
  across the eight pairs (41–40 and 16–15 have less aerosol in the far
  cycle and need 2.5–3.4 %; 113–112 has more and needs 0.4 %).
- **Files to copy back to the laptop:**
  - `$PAB_DATA_DIR/scrutinize/lr_check_table.txt`, `switches_f.json`,
    `budget_3902641_16_15.txt`, `budget_3902641_44_43.txt`;
  - optionally the folders `3902641_16`, `_15`, `_44` and `_43`.

### 2026-12-19 (l2gen sections, hypotheses and conclusions added to the report, Report prompt 16)

Model: Fable 5.2. Run on the laptop. Details are in Q&A/Report entry 1.

- **Report:** `atmospheric_corrections_report.md` now has §7–§13 (the
  `l2gen` sections), §14 (hypotheses, scored against the four
  requirements) and §15 (conclusions and open points). The Summary is
  rewritten, and §2, §5 and §6 carry dated revisions.
- **Old report:** one dated line under §7 of `additive_offset_report.md`.
- **Runs:** the figures of prompts 14 and 15 existed only on the
  workstation, so I re-ran those prompts here.
  - `l2gen_humid.py prep` for 2902882/96, 95, 113, 112 and 3902641/16,
    15, 44, 43 (about 17 GB under `scrutinize/`; 48 more MERRA-2 and 8
    more CMC files in `anc_files/`).
  - Baselines, budgets, `l2gen_switches.py run`, `lronly`, `report`,
    `table`, and `l2gen_samescan.py compare`.
  - No code was changed.
- **Check:** the laptop reproduces every workstation number of entries
  10 and 11. Four of the eight new baselines match the NASA L2 exactly
  and four to one quantization step.
- **Figures made here:** `fig_atmcorr_budget_2902882_96_95.png`,
  `_2902882_113_112.png`, `_3902641_16_15.png`, `_3902641_44_43.png`, and
  the six-pair `fig_atmcorr_pairs.png` and `fig_atmcorr_switches.png`.
- **Learned:**
  - Cycle 113 has a small glint term (0.3–1.8 % of Lt′); the Q&A had
    glint as zero everywhere.
  - By the Argo bbp, cycle 96 is the high one (R 4.41) and cycle 95
    agrees with Argo (R 1.17). The Rrs at equal chlorophyll hints the
    other way. L14 stays open.
  - "Aerosol too flat" excludes one factor on La, not an error in the
    extrapolation ratio ε. The report now says so.
- **Questions:** R1 (untracked figures), R2 (embed all budget figures),
  R3 (the next prompt).

### 2026-12-25 (Two new prompt docs: f_estimates.md and bbp_fits_600nm.md, Next steps prompt 17)

Model: Fable 5.2. Run on the laptop. Details are in Q&A/Next steps
entry 1.

- **Created** `papers/bbp/prompts/f_estimates.md` (questions F1–F10) and
  `papers/bbp/prompts/bbp_fits_600nm.md` (questions B1–B9). Each has
  Context, the references to the three reports, a first Q&A, a Prep
  prompt and a draft plan.
- **Run:** only counts from `fig_offset.load_table()` (near and far
  matchups per float; bands and Rrs/σ on each side of 600 nm). No
  `l2gen` run, no fit, no code change.
- **Learned:**
  - 420 near cycles in 146 floats have a far cycle at `back` > 50°.
  - The fitted spectrum has 76 bands at 400–588 nm and 60 at 613–699 nm;
    the median Rrs/σ per band is 16.5 and 2.7.
  - `FitConfig.wave_max` exists, but the `pab` command cannot set it.
