# Examining the PACE/Argo bbp(700) ratio as a function of cross-track pixel `iy`

## Goals

This prompt doc will be used to examine an apparent excess in the PACE/Argo bbp(700) 
ratio as a function of cross-track pixel `iy`.

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Here is a tutorial for processing PACE L1B to L2 data with `l2gen`:
`https://nasa.github.io/oceandata-notebooks/notebooks/oci/oci_ocssw_l2gen.html`

The folder `$OS_COLOR/ocssw` contains the OSSSW code.

See the `Red Excess?` section of the `beta_bbp.md` prompt doc for 
initial exploration.

## Code

- Use Python
- Use matplotlib and/or seaborn
- Have a main() function in the script that calls the other functions.
- Put imports at the top of the script.
- Document the code using docstrings and inline comments.
- Reuse existing code where possible.
- Follow the approach in `talks/AWOC2026/fig_argo.py` for how to call the function from main.
- Have any figures generated be placed in the `figs/` folder.

If you need to run python, use the `ocean14` conda environment.

## Matchup Sample

We are going to restrict the sample of matchups to those with dt <= 3hr
and dx < 3km.  We will also drop any flagged pixels.
We will also ignore float `wmo = 5907147`. 

## Prompts


### Prep

1. Based on the higher b_bp values recovered from PACE relative to Argo,
it is possible that the Rrs spectra at wavelengths of ~600-700nm are
systematically too high.  We wish to explore this hypothesis.
Several possibilities come to mind:
   - Incorrect modeling of the atmospheric corrections
   - Incorrect gains applied to the voltages
   - Incorrect BFRD model

    We will examine these possibilities, by examining the cal val results for
    PACE and the adopted atmospheric correction for example PACE spectra.
    Before proceeding, start a conversation with me about this in Q&A/Prep.
    Use Fable.  Log your work

2. Ok, I have read your initial findings and have answered the series of
questions that you posed in the Q&A/Prep conversation.  Please read my
responses and carry on the conversation.  We will then generate prompts
to perform the first steps of the analysis.
Use Fable.  Log your work

3. I have read your second round of comments and answered your questions.  
Please read my responses.  Then create one or more prompts to create the
scan figures as we discussed.  Put them in the "Prompts/Scan figure" section.
I will then execute them with Opus 5.5
Use Fable.  Log your work

### Scan figures

Background for all four prompts: Q&A/Prep entries 1 and 2. All figures use
only what is already in `$PAB_DATA_DIR/v2` (`pab.db` read-only, and the chain
files in `v2/fit_chains`). No downloads, no new fits, no `l2gen`.

1. Create `Analysis/py/fig_red_scan.py` and its per-matchup table. The
question is whether the PACE/Argo bbp(700) ratio, β and the red Rrs depend
on the cross-track pixel `iy` (0–1271) of the matchup.

   - **Sample:** `fig_red_excess.load_sample()` (the Matchup Sample less the
     collapsed fits; 2,730 matchups, 577 floats when I ran it).
   - **Add per matchup:** from the pixel that was fitted (`fits.pixel_id` →
     `matchup_pixels`): `ix, iy, theta_s, theta_v, dphi`; from `granules`:
     `time_start, cloud_cover`. Where a matchup has several v2.1 BING fits,
     take the latest, as `fig_red_excess._model_rrs` does.
   - **Add the observed spectrum:** `wave`, `Rrs` and `sqrt(varRrs)` from the
     chain file, via `pab.fit.artifacts.load_chains(fit_id)`. Call
     `vdata.set_data_dir(db.parent)` first or the chains are not found. No
     forward model is needed. I found one common grid of 136 bands, 400–699
     nm, with a gap between 588 and 613 nm; check that and stop if it fails.
   - **Derived columns:** `ratio` = PACE bbp(700) / Argo bbp(700);
     `rrs442`, `rrs555` (nearest band) and `rrs_red` (mean over 620–680 nm);
     `back` = angle of the view from the anti-solar direction,
     cos = cosθs cosθv + sinθs sinθv cos(dphi); `glint` = angle from the
     specular direction, the same with −cos(dphi). In `pab.db`, `dphi` is
     sensor azimuth minus solar azimuth (`pab/pace/l1b.py`).
   - **Cache:** the table as a CSV and the spectra as an NPZ under
     `$PAB_DATA_DIR/scrutinize/`, reused when present, as `fig_red_excess.py`
     does with its table.
   - **Figure 1, `figs/fig_red_scan.png`:** three stacked panels sharing the
     x axis `iy`, for matchups with Argo bbp(700) of 3–8e-4 m⁻¹: `ratio` (log
     axis, with a line at 1), β, and `rrs_red`/`rrs555`. Show the points
     faintly, and the median with its 16–84 % range in bins of 100 pixels.
     Annotate the number of matchups and floats.
   - **Check against my numbers** (1,524 matchups, 408 floats in that bbp
     range): median `ratio` 1.10, 1.34, 1.79, 1.96, 1.92, 1.46 and median β
     1.07, 0.54, 0.22, 0.17, 0.20, 0.53 for `iy` in [0, 200), [200, 400),
     [400, 600), [600, 800), [800, 1000), [1000, 1272). Report your values in
     Q&A/Scan figure. If they differ by more than a few percent, say so
     there and stop before polishing the figure.

   Use Opus 5.5. Log your work

2. Add figure 2 to `fig_red_scan.py`, `figs/fig_red_scan_spec.png`: how the
observed Rrs spectrum differs between scan zones, with no fit involved. Use
the cached table and spectra, and the same Argo bbp(700) range of 3–8e-4 m⁻¹.
Zones: low edge `iy` < 300, mid-swath 500–1000, high edge ≥ 1000.

   - **Top panel:** the median observed Rrs spectrum of each zone.
   - **Bottom panel:** the ratio of the mid-swath and high-edge medians to
     the low-edge median, with a bootstrap 16–84 % band, and a line at 1.
     Leave the 588–613 nm gap empty.
   - **Same water, different zone:** the zones hold different floats, so add
     to the bottom panel the mid/low-edge ratio from floats with at least 3
     matchups in each of the two zones: the ratio per float, then the median
     over floats. Give the number of floats.
   - **Check:** I found mid/low-edge of 1.05 at 442 nm, 1.12 at 555 nm and
     1.26–1.29 at 615–660 nm for the pooled medians. Report your values, and
     the per-float ones, in Q&A/Scan figure.

   Use Opus 5.5. Log your work

3. Add figure 3 to `fig_red_scan.py`, `figs/fig_red_scan_gas.png`: do the
narrow peaks in the mid/low-edge Rrs ratio of figure 2 (630, 648, 689 nm)
sit on the atmospheric gas absorption bands, and do they scale with the
atmospheric path? Background: Q&A/Scan figures 2 and 3. Use the cached
table and spectra, Argo bbp(700) of 3–8e-4 m⁻¹, and the zones of prompt 2.
Do not run `l2gen` and download nothing.

   - **Gas table:** the one `l2gen` uses for OCI,
     `$OS_COLOR/ocssw/share/oci/oci_gas_transmittance_v4.3.nc`
     (`gas_transmittance_file` in `share/oci/msl12_defaults.par`). It holds
     `oxygen_transmittance` (wavelength × `air_mass_factor_mixed`),
     `water_vapor_transmittance` (6 atmosphere models × wavelength ×
     `air_mass_factor_wv` × water-vapour column in cm), `o4_transmittance`,
     `k_oz` and `k_no2`. Read it with xarray, read-only. Write a small
     loader function for it.
   - **Air-mass factor per matchup:** M = 1/cosθs + 1/cosθv, added to the
     table as `airmass`. Report its median and 16–84 % range per zone.
   - **Top panel:** the pooled and per-float mid/low-edge ratios of figure 2
     (reuse `zone_spectra`), 400–699 nm. On a second y axis, 1 − T for O₂,
     H₂O, O₄ and O₃ at the median M of the sample. For H₂O use the
     `MidLatSummer` model and 2 cm; for O₃ use T = exp(−k_oz × 0.3 atm-cm
     × M). Check the units of `k_oz` in the file and state them. Shade the
     band windows defined below.
   - **Band windows:** from the table at the median M, define for O₂-γ
     (~627–632 nm), H₂O (~644–658 nm) and O₂-B (~684–695 nm) a "band"
     window (bands where 1 − T > 1 %) and two "continuum" windows on
     either side (1 − T < 0.5 % for all four gases). The 699 nm end of the
     grid may leave O₂-B with a continuum on one side only; the 690–699 nm
     H₂O band overlaps it. Say how you handled that. List the windows (the
     OCI band centres) in the Q&A.
   - **Band index per matchup:** D = mean Rrs over the band window minus the
     continuum interpolated linearly to the band centre, in sr⁻¹. It is in
     absolute Rrs because an error in the gas correction scales with the
     radiance at the sensor, not with the water.
   - **Bottom panels (one per band):** D against `airmass`, as binned
     medians with bootstrap 16–84 % ranges, one line per zone in the zone
     colours. Pick the M bins so that each holds at least 20 matchups in
     at least two zones, and skip any bin with fewer than 20. Draw a line
     at 0.
   - **Report in Q&A/Scan figures:**
     - the windows;
     - the median D per zone and per M bin;
     - Spearman ρ of D against M within each zone.
     Say whether, at fixed M, the zones still differ in D, and whether,
     within a zone, D changes with M. Do not claim a cause.
   - **Also note** whether the smooth part of the ratio (500–590 nm and the
     red continuum) follows the O₃ (Chappuis) shape or the small O₄ feature
     at 575–581 nm. Note only; no extra panel.

   Use Opus 5.5. Log your work

4. Add figure 4 to `fig_red_scan.py`, `figs/fig_red_scan_geom.png`: is the
pattern set by the scan pixel or by the sun–view geometry? Mid-swath pixels
view within about 15° of the anti-solar direction, so the two are tangled.
Same table and Argo bbp(700) range.

   - **Left column:** `ratio` (top) and `rrs_red`/`rrs555` (bottom) against
     `back`, with a binned median for each of the three zones of prompt 2 in
     its own colour.
   - **Right column:** the same two quantities against θ_s for the mid-swath
     zone only, binned at 0–20, 20–30, 30–40, 40–50 and above 50°.
   - Put the table of medians and counts behind both columns in Q&A/Scan
     figure, and say whether, at fixed `back`, the zones still differ, and
     whether, at fixed zone, `back` still matters. Do not claim a cause.
   - Skip any bin with fewer than 20 matchups.

   Use Opus 5.5. Log your work

5. Generate a new figure to `fig_viewing_geometry.png` showing the viewing geometry of the OCI sensor.  Put this in its own module named `py/fig_viewing_geometry.py`.
Have it describe the various angles defined and used in this prompt doc and the
`fig_red_scan.py` file.  Use Opus 5.5.  Log your work

6. Add figure 5 to `fig_red_scan.py`, `figs/fig_red_3902641.png`: float
3902641 (southern Adriatic, 37 matchups, 21 May – 27 Jul 2025), where the
same water was seen at every scan position with θ_s of 19–25°.

   - **Left panel:** the 37 observed Rrs spectra, coloured by `back`.
   - **Right panels:** `ratio` (top) and Argo bbp(700) (bottom) against `iy`,
     with the points labelled by cycle for cycles 32, 33, 40, 41, 15, 16, 43
     and 44 (the day-apart pairs of Q&A/Prep 2).
   - **Check:** I found median `ratio` of 0.99, 0.94, 1.91 and 0.88 for `iy`
     < 300, 300–500, 500–1000 and ≥ 1000. Report yours in Q&A/Scan figure.

   Use Opus 5.5. Log your work

7. Now create a report that shows all of the figures we have made in this "Scan figures" section.  Call it `papers/bbp/Analysis/red_scan_report.md`.  
Include equations and include our findings thus far as regards the 
elevated bbp ratio and the origin of its dependence on cross-track pixel `iy`.
Use Opus 5.5.  Log your work

### Next steps

1. Thanks for the report on the work from this prompt doc.
Given what we have found thus far (you should read the report), 
I think we should pause and
discuss the next steps.  We will then create a new prompt doc to
continue the analysis.  Discuss with me the best steps to determine
the origin of the dependence of the bbp excess (PACE/Argo bbp(700) ratio) 
viewing geometry.  Put your comments and questions in the
`Q&A/Next steps` section below.
Use Fable.  Log your work

2. Thanks for your exploration in the Q&A/Next steps section.  I have read
your comments and questions.  And I have provided answers to your first
round of questions.  Let's continue to discuss the next steps.
Read my responses and continue the conversation in the Q&A/Next steps section.
Use Fable.  Log your work

3.  Ok, thanks for the discussion.  We can now proceed to the next step.
Please generate a new prompt doc named `additive_offset.md` which should
be modeled after this one.  Include Context, Goals, etc.
Also, draft the first few prompts.  If there are any lingering questions,
put them in a `Q&A/Prep` section of that new doc.  
Use Fable.  Log your work

## Q&A

### Next steps

#### 1. How to find the origin of the geometry dependence (2026-12-14)

I read `Analysis/red_scan_report.md`. No module, figure or download was
made. For this entry I ran one scratch calculation on the cached table and
read the ZTT code in `retrieve-or-bust/robust/rt/ztt.py`.

**Summary.** The report leaves two families of explanation: something in
the water-leaving signal and how we model it (BRDF), or something in the
atmosphere or instrument. Two new facts sharpen the choice:

- **The excess looks like extra flat backscatter in the water.** In absolute
  Rrs, the mid-swath excess is what about 3–6 × 10⁻⁴ m⁻¹ of added,
  spectrally flat bb would produce. That is the size of Argo bbp(700)
  itself. In the blue–green the same spectrum is also Rayleigh-like (λ⁻⁴),
  so the spectrum alone cannot separate water from atmosphere.
- **The fits assume a phase function that is extrapolated exactly where the
  excess appears.** BING fits at the normalized geometry, which is
  scattering angle ψ = 180°. ZTT takes the particulate backward phase
  function from Sullivan & Twardowski (2009), measured only to 170°.

I recommend three cheap tests on data we already hold before any `l2gen`
run. The first decides between the two families.

**1. The excess in absolute units.** For the 24 floats with at least 3
matchups in both the mid-swath and low-edge zones (median Argo bbp(700)
5.5 × 10⁻⁴ m⁻¹), the median over floats of each float's mid − low-edge Rrs,
at gas-free bands:

| λ (nm) | excess (10⁻⁵ sr⁻¹) | 16–84 % | low-edge Rrs (10⁻⁵ sr⁻¹) | relative |
|---|---|---|---|---|
| 413 | 54 | 44–83 | 957 | 0.06 |
| 442 | 56 | 46–68 | 841 | 0.07 |
| 490 | 34 | 19–48 | 581 | 0.06 |
| 530 | 27 | 25–32 | 231 | 0.12 |
| 555 | 26 | 20–28 | 149 | 0.18 |
| 586 | 15 | 10–20 | 68 | 0.22 |
| 620 | 10 | 8–14 | 27 | 0.38 |
| 640 | 8 | 7–11 | 24 | 0.33 |
| 672 | 5 | 3–7 | 19 | 0.26 |

- **Not a multiplicative error.** The excess falls 11-fold from 442 to
  672 nm while Rrs falls 44-fold. A gain error or a single BRDF factor
  would track Rrs.
- **Not flat, and not aerosol-like.** A residual glint, whitecap or
  λ⁻¹ aerosol term would fall by less than a factor of 2.
- **Rayleigh-like in the blue–green.** The power-law index over 413–586 nm
  is −4.0. In the red the excess falls faster than λ⁻⁴: at 672 nm it is
  half the λ⁻⁴ extrapolation from 442 nm.
- **Or flat extra backscatter.** With Rrs ≈ 0.05 bb/a and clear-water
  absorption (my rough values: a = 0.025, 0.065, 0.28 and 0.44 m⁻¹ at 442,
  555, 620 and 672 nm), the excess corresponds to Δbb of about 2.8, 3.4,
  5.8 and 4.4 × 10⁻⁴ m⁻¹. That is flat to within a factor of 2, and equal
  in size to the Argo bbp. It is why BING answers with a doubled B_nw and
  β → 0.
- **The two readings are degenerate in the blue–green,** because 1/a(λ) of
  clear water also falls like λ⁻⁴ there. They differ only in the red, and
  the data lie between them.

**2. What the fit assumes near backscatter.** From `ztt.py`:

- BING fits at the normalized geometry (sun at zenith, nadir view). In the
  water that is ψ = 180° exactly.
- ZTT uses the Sullivan & Twardowski average particulate backward phase
  function β̃p(ψ) = βp(ψ)/bbp:

  | ψ | β̃p (sr⁻¹) | source |
  |---|---|---|
  | 140° | 0.137 | measured |
  | 160° | 0.141 | measured |
  | 170° | 0.146 | measured |
  | 180° | 0.153 | polynomial extrapolation |

- The L2 Rrs was already normalized by NASA with the Morel f/Q tables
  (`brdf_opt = 7`), which carry their own assumed phase function.

In-water scattering angles of the zones (my hand calculation with Snell's
law from the median angles; approximate):

| zone | in-water ψ | median R |
|---|---|---|
| low edge | ≈ 139° | 1.14 |
| high edge | ≈ 158° | 1.46 |
| mid-swath, near anti-solar | ≈ 167–175° | 2.0–2.3 |

**Hypothesis A: the particulate VSF rises towards 180° more than assumed.**

- *For:*
  - The Rrs excess has the size and spectrum of extra flat bb.
  - R rises monotonically with ψ.
  - The low edge views near 140°, close to the angles the Argo sensors
    measure (124° or 142°), and there PACE and Argo agree.
  - From memory, not checked: ocean-lidar work uses βp(180°)/bbp about
    twice the Sullivan & Twardowski extrapolation. If right, that factor
    matches R ≈ 2.
- *Against:*
  - Sullivan & Twardowski *measured* 0.146 ± 0.008 at 170°, with no rise.
  - Our excess is already at full size at ψ ≈ 167–175° and half size at
    ≈ 158°. A narrow peak at 180° would not do that.
  - For A to hold, either those in situ VSFs miss a broad rise beyond
    about 150°, or the Morel normalization adds to it.
- *Consequence if true:* the "excess" is ocean optics, not a PACE error.
  The fix is in the phase function and the normalization, and PACE + Argo
  would measure β̃p(ψ) from 140° to 175°.

**Hypothesis B: a Rayleigh-scale atmospheric or instrument term.**

- *For:*
  - The λ⁻⁴ shape in the blue–green.
  - The molecular path radiance is 10–50 times the water signal, so a
    sub-percent error is enough.
- *Geometry-dependent candidates:*
  - the polarization correction (`pol_opt = 3`): Rayleigh light is
    unpolarized at backscatter and strongly polarized at the edges;
  - the Rayleigh tables with their sky-glint term;
  - the aerosol phase function near backscatter.
- *Against:* the excess falls faster than λ⁻⁴ in the red.
- *The V3.2 release notes mention a BRDF relative-azimuth fix across the
  scan (Prep 1, from the sub-agent's search, not re-read).* So this part
  of the processing has had a geometry bug before.

**Hypothesis C: instrument response against scan angle.** Already
disfavoured: mid-swath matchups at θ_s > 50°, where `back` is 34°, have
R = 1.36. A fixed function of `iy` would not drop there.

**3. Proposed steps, cheapest and most decisive first.**

1. **Does the Rrs excess scale with particle load?** (Cached table only.)
   - *Prediction of A:* the mid − edge excess in Rrs(555) is proportional
     to Argo bbp(700).
   - *Prediction of B:* it is independent of bbp.
   - *Method:* use the full sample, not only 3–8 × 10⁻⁴ m⁻¹. Argo bbp spans
     more than a decade, so the two predictions differ by a factor of 10.
     Work per float, or as residuals against `back` at fixed bbp.
   - This is the one test that separates the families without new data.
2. **The excess against in-water scattering angle.** (Cached table plus the
   OCSSW f/Q table.)
   - Convert each matchup to ψ with Snell's law.
   - Express R as an effective phase function, β̃p,eff(ψ) ≈ 0.153 × R(ψ)
     to first order, and overlay the Sullivan & Twardowski values.
   - Read `morel_fq_hyperspectral_2026.nc` directly to compute the
     normalization factor NASA applied at each matchup geometry. That
     shows how large the applied BRDF correction is, by wavelength,
     without running `l2gen`.
3. **Literature check.** (A sub-agent search, then I read the sources.)
   - measured particulate VSFs beyond 170°, and the lidar βp(180°)/bbp;
   - the OCI polarization sensitivity and its validation;
   - any reported dependence of OCI Rrs validation on scattering angle,
     including the Ibrahim et al. report if you obtain it.
4. **Box time series** (agreed in Q5 and Q9–Q10 of Prep): the same water
   against ψ with no fit. Under A the excess at a site scales with that
   site's bbp; under B it does not. Box B (gyre, low bbp) against box A
   (Adriatic, higher bbp) is then a second form of test 1.
5. **`l2gen` runs** on the 3902641 pair (cycles 33 and 32):
   - the baseline first;
   - then one switch at a time: `brdf_opt = 0`, `pol_opt = 0`, and the
     Rayleigh, aerosol and glint radiances written out;
   - the O₂ and gas options later (Q14).
   - Under A only `brdf_opt` changes the mid/edge difference, and only
     modestly. Under B one of the atmospheric switches removes it.
6. **A fit-side test, if A survives:** refit a subset with bbp tied to Argo
   and the phase-function amplitude free (the Argo-pinned fit of Q6), or
   refit un-normalized Rrs (`brdf_opt = 0`) at the true geometry.

**Concerns:**

- C7. Step 1 mixes floats from different waters. Rrs(555) also responds to
  absorption, which co-varies with bbp. I would run it at two wavelengths
  (555 and the 665–672 nm continuum) and per float where possible.
- C8. I have not verified the lidar factor or the Morel phase function. The
  "for" list of hypothesis A leans on one unchecked recollection.
- C9. `l2gen` has still never been run on this Mac (C4). Steps 1–3 do not
  depend on it.

**Questions:**

- Q15. Do you agree to run steps 1 and 2 (no new data) before the box time
  series and `l2gen`? They take one session, and their outcome decides
  which `l2gen` switches matter.
> A. Yes, we shall run steps 1 and 2 before the box time series and `l2gen`.
- Q16. Is the 180° extrapolation of the Sullivan & Twardowski shape, with
  the fit at the normalized geometry, what you intend BING to assume? Do
  you know of VSF measurements beyond 170° that you would trust?
> A. For v2.1 of PAB, we should have used a ZTT model for nadir viewing geometry.
I'm not sure I understand the 180° extrapolation of the Sullivan & Twardowski shape
that you are referring to.  
- Q17. For step 1, may I widen the sample to all Argo bbp(700) values? The
  3–8 × 10⁻⁴ m⁻¹ cut was chosen to hold water type fixed; here the spread is
  the point.
> A. Yes, you should widen the sample to all Argo bbp(700) values.
- Q18. May a sub-agent run the literature search of step 3? No personal or
  project details would go into the queries.
> A.  Yes, you can launch a sub-agent to do the literature search as we continue
to discuss the next steps.
- Q19. For the new prompt doc: one doc for the tests on existing data
  (steps 1–3) and a second for the `l2gen` and box work, or a single doc?
  And what name do you want?
> A. I haven't decided yet.  We are still discussing the next steps.

#### 2. After your answers: the excess is an additive offset in Rrs (2026-12-14)

No module, figure or download. I ran three scratch calculations on the
cached table and traced the v2.1 forward model in `pab/fit/models.py` and
`retrieve-or-bust/robust/rt/ztt.py`. The literature search (Q18) is running
in the background; its results will go in a separate entry.

**Your answers, as I read them:**

- Steps 1 and 2 run before the box time series and `l2gen` (Q15).
- v2.1 was meant to fit at the nadir geometry, and you asked what I meant
  by the 180° extrapolation (Q16). Explained in section 1 below.
- Step 1 uses all Argo bbp(700) values (Q17).
- A sub-agent may run the literature search now (Q18).
- The new doc is undecided (Q19).

**Summary.** I ran a preliminary version of step 1, because its answer
decides everything after it. The mid-swath Rrs excess does **not** grow
with Argo bbp. It is an additive offset in Rrs, about the same size over a
six-fold range of bbp. That argues against the in-water phase-function
idea (hypothesis A) and for an atmospheric term (hypothesis B). A second
check shows the offset follows the sun–view geometry at a fixed scan zone,
which argues against a fixed instrument response across the scan
(hypothesis C).

**1. The "180° extrapolation" (Q16).** v2.1 did what you intended:

- All 15,971 v2.1 fits use `rt_backend = robust_hybrid` (the ZTT analytic
  model plus the learned correction) with `geom_mode = normalized`, i.e.
  (θ_s, θ_v, Δφ) = (0, 0, 0).
- In ZTT the particle contribution to Rrs is proportional to βp(ψ)/bbp, the
  particulate phase function at the scattering angle ψ between the sun's
  ray in the water and the view direction. For a zenith sun and a nadir
  view the light is scattered straight back, so ψ = 180°.
- The code takes βp(ψ)/bbp from Sullivan & Twardowski (2009) Table 1, which
  lists nine angles from 90° to 170°. To get a value at 180° the code
  evaluates their fitted polynomial 10° past the last measurement, giving
  0.153 sr⁻¹ (`P_bb_sullivan`). That is the extrapolation I meant.
- The value is an explicit model parameter, `beta_tilde_pi` in
  `P_bb_from_phase`, defaulting to 0.153.
- I have not traced how much the learned correction changes the effective
  value at nadir.

With the result below, this matters less than I thought in entry 1.

**2. Step 1, preliminary: the Rrs excess against Argo bbp.** Full sample
(2,730 matchups). "Near" is `back` < 20° (590 matchups); "far" is
`back` > 40° (1,028). Medians of near minus far, in 10⁻⁵ sr⁻¹, with
bootstrap errors. The red continuum is the mean of 12 gas-free bands over
618–672 nm.

| Argo bbp(700) bin (10⁻⁴ m⁻¹) | n near / far | Rrs(555) excess | red-continuum excess | R near | R far |
|---|---|---|---|---|---|
| 3.0–4.5 | 68 / 122 | 11 ± 5 | 1.6 ± 2.0 | 2.25 | 1.78 |
| 4.5–6.5 | 172 / 276 | 22 ± 3 | 4.5 ± 0.9 | 2.12 | 1.22 |
| 6.5–10 | 170 / 281 | 22 ± 3 | 5.8 ± 1.2 | 1.71 | 0.98 |
| 10–16 | 82 / 163 | 25 ± 5 | 4.3 ± 1.7 | 1.34 | 0.94 |
| 16–50 | 70 / 138 | 32 ± 9 | 3.9 ± 3.6 | 1.11 | 0.93 |

- **The red excess is flat.** From the second bin up, bbp rises four-fold
  (median 5.4 to 23 × 10⁻⁴) and the red excess stays at 4–6 × 10⁻⁵.
  Hypothesis A predicts a four-fold rise.
- **The 555 nm excess rises weakly:** by 1.5 times over that four-fold
  range, with errors that allow a flat trend.
- **Per float** (34 floats with at least 3 matchups near and far): the
  excess does not correlate with the float's bbp (Spearman ρ = 0.07 in the
  red, 0.27 at 555 nm, neither significant).
- **The bbp ratio falls as bbp rises, as an additive offset predicts.** A
  fixed extra Δbb gives R = 1 + Δbb/bbp. With Δbb = 4 × 10⁻⁴ m⁻¹:

  | median Argo bbp (10⁻⁴ m⁻¹) | predicted R near | observed R near |
  |---|---|---|
  | 4.0 | 2.00 | 2.25 |
  | 5.4 | 1.74 | 2.12 |
  | 7.8 | 1.51 | 1.71 |
  | 12 | 1.33 | 1.34 |
  | 23 | 1.17 | 1.11 |

- **Where particles are abundant, PACE and Argo agree** even near
  backscatter (R = 1.11 near, 0.93 far, at bbp > 1.6 × 10⁻³). So the BING
  retrieval scale itself looks sound. The factor of 2 in the oligotrophic
  subset is the offset divided by a small bbp.

**3. Does the offset follow scan position or geometry?** Argo bbp of
4–12 × 10⁻⁴ m⁻¹, split by θ_s. Each cell is the zone median minus the
low-edge median in the same θ_s bin, in 10⁻⁵ sr⁻¹. The low edge stays at
`back` 53–63° throughout.

| θ_s | mid-swath `back` | mid − low, Rrs(555) | mid − low, red continuum |
|---|---|---|---|
| 0–20° | 17° | 24 ± 4 | 8.5 ± 1.8 |
| 20–30° | 13° | 24 ± 3 | 7.9 ± 1.0 |
| 30–40° | 15° | 27 ± 4 | 7.1 ± 1.5 |
| 40–50° | 23° | 17 ± 4 | 3.9 ± 1.4 |
| ≥ 50° | 36° | 12 ± 5 | 2.1 ± 1.9 |

- **At fixed scan zone, the offset shrinks as the view moves away from
  backscatter:** by a factor of 2 at 555 nm and 4 in the red, between
  `back` of 15° and 36°.
- **So a fixed function of `iy` does not explain it.** This is the Rrs-level
  version of the argument I made with the fitted ratio in entry 1, and it
  is the stronger one.
- The Argo bbp medians of the zones agree within each bin (5.2–8.4 × 10⁻⁴),
  so the water is comparable.
- Rrs(442) is too noisy in these bins to say anything (errors of
  30–100 × 10⁻⁵).

**4. Where this leaves the hypotheses.**

- **A, particulate VSF near 180°: demoted.** The excess does not scale with
  the particle load.
- **C, fixed instrument response across the scan: disfavoured.** The offset
  follows geometry at a fixed zone.
- **B, a geometry-dependent atmospheric term: now leading.** What it has to
  explain:
  - additive in Rrs and independent of the water;
  - largest within about 20° of backscatter, halved by about 35°;
  - close to λ⁻⁴ over 413–586 nm, falling faster in the red;
  - size: 5.6 × 10⁻⁴ sr⁻¹ at 442 nm and 2.6 × 10⁻⁴ at 555 nm. By my rough
    estimate that is 1–2 % of the Rayleigh path reflectance. I used
    Rayleigh reflectances from memory (about 0.12 at 442 nm and 0.045 at
    555 nm), so this needs a proper calculation.
- **Candidates inside B**, each with an `l2gen` switch:
  - **Polarization correction (`pol_opt`).** Single-scattering Rayleigh
    light has a degree of polarization of sin²(back) / (1 + cos²(back)):

    | `back` | degree of polarization |
    |---|---|
    | 15° | 0.03 |
    | 30° | 0.14 |
    | 40° | 0.26 |
    | 55° | 0.50 |

    So the correction is near zero mid-swath and large at the low edge,
    and an error in it would be Rayleigh-coloured. It would mean the *low
    edge* is the biased end.
  - **Rayleigh tables and sky glint.**
  - **Aerosol near backscatter.** An aerosol error would normally be less
    steep than λ⁻⁴.
  - **BRDF normalization (`brdf_opt`).** Still worth switching off, but a
    multiplicative correction cannot make an offset independent of the
    water.
- **Which end is right is open.** The offset is measured relative to the
  low edge. Argo favours the low edge (R far = 0.93–0.98 at
  bbp > 6.5 × 10⁻⁴), but the far group still has R = 1.78 in the lowest bbp
  bin, so a smaller offset may remain there too.

**5. Revised plan.**

1. **Make the two tests above into figures,** in absolute Rrs, with
   per-float versions and the full spectrum of the offset in bins of
   `back`. Cached table only.
2. **The offset against `back`, compared with simple predictions.** Scale
   the offset by a computed Rayleigh reflectance for each matchup and
   compare its angular form with the Rayleigh degree of polarization.
   Cached table plus a Rayleigh calculation.
3. **Aerosol products per matchup.** Read `aot_865` and `angstrom` from the
   L2 files of a subset of matchups. If either depends on `back` over the
   open ocean, the aerosol step is implicated. This needs remote reads of
   L2 granules.
4. **`l2gen` on the 3902641 pair (cycles 33 and 32):** the baseline, then
   `pol_opt = 0`, then `brdf_opt = 0`, with the Rayleigh, aerosol and
   glint radiances and the polarization correction factor written out.
   This is now the decisive experiment, so I would move it ahead of the
   box time series.
5. **Box time series.** Still useful as a fit-free check at a gyre site
   with the lowest bbp, where the offset is the largest share of the
   signal.
6. **The Morel f/Q factor** (old step 2): cheap, but lower priority now.
7. **Fit-side tests** (Argo-pinned fit, free `beta_tilde_pi`): set aside
   unless B fails.

**Concerns:**

- C10. The step 1 result is preliminary. The near and far groups hold
  different floats, and absorption co-varies with bbp. That co-variation
  would damp a proportional signal at 555 nm, though much less in the red,
  where water absorption dominates. The per-float version agrees but has
  only 34 floats.
- C11. The "1–2 % of Rayleigh" figure and the idea that polarization fits
  are estimates. I have not looked at how `pol_opt = 3` works or at the
  OCI polarization sensitivity.
- C12. The report (`red_scan_report.md`) describes the excess through the
  ratio R. If the offset is additive, R depends on the bbp range of the
  sample, and section 8 of the report should say so. I have not changed
  the report.

**Questions:**

- Q20. Do you agree to reframe the next doc around an additive Rrs offset
  (in sr⁻¹, or as an equivalent Δbb) rather than the bbp ratio?
> A. Yes, it makes sense to focus on an additive offset in Rrs rather than the bbp ratio.
- Q21. May I read `aot_865` and `angstrom` from the L2 granules of a subset
  of matchups (remote reads through `pab.pace.cloud`, a few hundred
  granules)? Or is that already stored somewhere I have missed?
> A. Yes, you can read these.  But let us wait until we work in the new prompt doc
- Q22. Do you agree to move `l2gen` ahead of the box time series, with
  `pol_opt = 0` as the first switch after the baseline?
> A. Yes, that makes sense
- Q23. Should I amend `red_scan_report.md` with the additive-offset result
  once step 1 exists as a proper figure, or leave the report as a record of
  the Scan figures section?
> A. Yes, please amend the report.

#### 3. Literature search results (2026-12-14)

The sub-agent's search (Q18) finished. I re-read only the PACE V3 release
notes myself (the text it saved); those quotes are verified. Everything else
is as the sub-agent reported it, with its own tags: *(read)* means it read
the number in the source, *(abstract)* means the abstract only, *(snippet)*
a search snippet.

**Summary.** NASA's own release notes describe Rrs artifacts "near the
backscattering direction (170–180 deg scattering angle)", tied to the
aerosol models. That makes the aerosol step the first suspect inside
hypothesis B, ahead of polarization. Separately, the lidar literature does
support a particulate backscatter peak at 180°, but our data limit it to
within a few degrees of 180°.

**1. PACE V3 release notes (verified by me).**

- **V3.1, aerosol models and backscatter.** The relative humidity used to
  restrict the aerosol models now comes from the MERRA-2 profile at 925 mb.
  The notes say this "generally results in larger aerosol particles that
  should yield aerosol models (phase functions) more consistent with
  observations. The impact is to reduce special artifacts in the Rrs
  retrievals near the backscattering direction (170-180deg scattering
  angle)."
  - So NASA has seen artifacts where we see the offset and attributes them
    to the aerosol phase function. The word is "reduce", not remove. Our
    data are V3.2, after that change.
- **V3.2, polarization.** The correction first applied in V3.0 "did not
  properly compute the geometry across scan"; fixing it had "a very small
  impact on cross-track and latitudinal variation of Rrs".
- **V3.2, BRDF.** Before V3.2 the BRDF correction "was not correctly
  accounting for the change in relative azimuth across the scan". The fix
  gave "a significant improvement in accuracy and cross-track stability of
  the Rrs retrievals".
- **Known issue.** "Erroneously elevated reflectance has been observed in
  red wavelengths near scan edge", flagged above 60° view zenith. Our
  offset is mid-swath, so this is a different effect.

**2. Polarization looks too small.** McIntire et al. 2024
(doi:10.3390/rs16111851) *(read)*: the prelaunch OCI polarization
sensitivity is below 0.6 % above 345 nm and usually 0.1–0.2 %. Against a
Rayleigh degree of polarization of 0.5 at the low edge, the uncorrected
effect would be about 0.05–0.3 % of the Rayleigh radiance. My rough
estimate of the offset is 1–2 % of it (C11). So polarization falls short
by a factor of 5 or more, unless my estimate is wrong.

**3. The particulate phase function near 180°.**

- **No direct measurement exists between 170° and 180°.** Sullivan &
  Twardowski 2009 *(read)* measured to 170° only: βp/bbp = 0.146 ± 0.008
  there.
- **Twardowski & Tonizzo 2018** *(read)* say β(180°) is "almost completely
  unknown in the ocean". They note possible enhancement from coherent
  scattering, and that applying the phase function beyond 170° "is
  uncertain" and "may be expected for some viewing geometries for the PACE
  imager".
- **Lidar practice** (Bisson et al. 2021, doi:10.1029/2020GL090909,
  *(read)*): CALIOP studies use β(180°)/bbp of 0.16 (Behrenfeld et al.
  2019) or 0.32 (Lacour et al. 2020, Lu et al. 2020, Bisson et al. 2021).
  Calibrations of CALIOP against BGC-Argo give 0.29–0.41 (Sun et al. 2023,
  *(read)*).
  - So my recollection in entry 1 was right: lidar work uses about twice
    the extrapolated 0.153.
- **What our data add.** At Argo bbp above 1.6 × 10⁻³ m⁻¹ the near-backscatter
  ratio is 1.11 (entry 2). A two-fold peak covering in-water angles of
  165–175° would give about 2 there. So any such peak is confined to
  within a few degrees of 180°. The lidar and our matchups can both be
  right.
- **For BING:** the fit is evaluated at exactly 180°. If the Morel
  normalization and the true phase function differ there, it changes the
  bbp scale for every pixel, not the scan dependence. It is a separate
  question from the offset, to keep for later.

**4. The Morel f/Q normalization.**

- It assumes two particle populations blended by Chl, Case-1 waters only
  (EUMETSAT OLCI BRDF document, *(read)*).
- NASA quotes corrections of −10 % to +5 % in practice *(snippet)*. The
  sub-agent found no figure for red bands or near-backscatter views.
- Xiong et al. 2017 (doi:10.1364/AO.56.006881) *(abstract)*: the
  phase-function shape changes Rrs most "in the direction opposite the
  sun".
- For V3 the table was regenerated on the hyperspectral grid from the one
  made for MERIS (release notes, verified).

**5. Not found.**

- Any validation study that splits OCI Rrs bias by scan angle, view zenith
  or scattering angle.
- Any study of satellite-against-Argo bbp bias as a function of viewing
  geometry. Bisson et al. 2021 raise it only as a possibility.

So the dependence we are measuring appears not to be published.

**6. What changes in the plan of entry 2.**

- **Aerosol first.** In the `l2gen` runs the first switches after the
  baseline should be the aerosol ones: write out `aot`, `angstrom` and the
  selected aerosol models and humidity; then fix the aerosol model, or
  change the humidity source back to the 10 m value. `pol_opt = 0` moves
  to second, as a quick exclusion.
- **Step 3 of entry 2 gains weight.** `aot_865` and `angstrom` against
  `back`, from the L2 files, is the fit-free check of the aerosol idea. If
  the retrieved aerosol changes systematically near backscatter over open
  ocean, that points at the phase functions.
- **A concern with the aerosol reading.** An aerosol error is usually less
  steep than the λ⁻⁴ we see in the blue–green. If the selected model is too
  small-particle near backscatter, though, the extrapolation from the
  near-infrared to the blue could be steeper. `l2gen` will show the actual
  aerosol radiance spectrum.

**Question** (replacing the second half of Q22):

- Q24. Given the release note, do you agree that the first `l2gen`
  switches after the baseline should be the aerosol ones, with
  `pol_opt = 0` second?
> A. Yes, that makes sense

### Scan figures

#### 1. Prompt 1: table and figure 1 (2026-12-14)

`Analysis/py/fig_red_scan.py` writes `figs/fig_red_scan.png`. The table and
spectra are cached as
`$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and `..._spectra.npz`.

**The check numbers reproduce exactly.** Argo bbp(700) of 3–8e-4 m⁻¹: 1,524
matchups, 408 floats.

| `iy` | n | median `ratio` | median β |
|---|---|---|---|
| [0, 200) | 233 | 1.10 | 1.07 |
| [200, 400) | 300 | 1.34 | 0.54 |
| [400, 600) | 234 | 1.79 | 0.22 |
| [600, 800) | 212 | 1.96 | 0.17 |
| [800, 1000) | 251 | 1.92 | 0.20 |
| [1000, 1272) | 294 | 1.46 | 0.53 |

- The full sample is 2,730 matchups from 577 floats, as expected.
- All 2,730 chain files share the expected grid: 136 bands, 400–699 nm,
  gap 588–613 nm.
- `pab.db` has exactly one successful v2.1 BING fit per matchup (15,885 fits,
  15,885 matchups). So joining through `fits.pixel_id` and joining the rank-1
  pixel give the same rows here; "take the latest fit" never had to choose.

**What the figure shows:**

- **Ratio:** the median rises from 1.0 at the low edge to about 2 over
  `iy` 600–1000, then falls to 1.4 at the high edge.
- **β:** falls from 1.2 to 0.15 over the same range, and the 16–84 % band
  is widest at the edges.
- **Red/555 Rrs:** rises from 0.14 to a peak of 0.18 at `iy` 600–700, with
  the same asymmetry. The low edge sits lower than the high edge.

**Two things to know, neither of which changes the result:**

- **No matchups beyond pixel ~1200.** Pixels in `pab.db` span `iy` 58–1212,
  and the sample spans 75–1195. The last 100-pixel bin [1200, 1272) is
  empty, so the figure has 12 binned points, not 13.
- **The scan centre is not nadir.** OCI tilts ±20° away from glint, so θ_v
  in the sample never drops below about 16°. The lowest θ_v is reached at
  `iy` ≈ 600–800. The dotted line in the figure marks pixel 636, the middle
  of the scan; it is labelled as such in the code, not as nadir.

No issues need your decision. Prompt 2 can use the cached table and spectra
as they are.

#### 2. Prompt 2: spectra by scan zone, figure 2 (2026-12-14)

`fig_red_scan.py` figure 2 writes `figs/fig_red_scan_spec.png`, from the
cached table. Argo bbp(700) is 3–8e-4 m⁻¹ throughout. Zone sizes: low edge
408, mid-swath 574, high edge 294 matchups. The per-float ratio uses 24
floats with at least 3 matchups in both the mid-swath and low-edge zones.

**The pooled check reproduces.** Ratios to the low-edge median, with
bootstrap 16–84 % ranges:

| λ (nm) | mid / low, pooled | high / low, pooled | mid / low, per float (24) |
|---|---|---|---|
| 442 | 1.05 (1.01–1.08) | 1.02 (0.99–1.06) | 1.07 (1.06–1.09) |
| 490 | 1.06 (1.04–1.08) | 1.03 (1.01–1.05) | 1.06 (1.04–1.08) |
| 555 | 1.12 (1.11–1.14) | 1.05 (1.04–1.07) | 1.18 (1.13–1.20) |
| 615 | 1.27 (1.24–1.31) | 1.15 (1.11–1.19) | 1.41 (1.37–1.43) |
| 640 | 1.26 (1.22–1.29) | 1.09 (1.06–1.12) | 1.32 (1.30–1.48) |
| 660 | 1.29 (1.24–1.31) | 1.12 (1.06–1.15) | 1.41 (1.37–1.45) |
| 679 | 1.15 (1.12–1.19) | 1.11 (1.08–1.13) | 1.32 (1.25–1.40) |
| 698 | 1.41 (1.37–1.48) | 1.06 (1.02–1.12) | 1.63 (1.55–1.74) |

Averaged over 620–680 nm: 1.28 pooled, 1.41 per float, and 1.11 for high
edge over low edge.

**What the figure shows:**

- **Same water gives a larger effect, not a smaller one.** The ratio rises
  smoothly from about 1.05 at 400–500 nm to 1.2 at 580 nm, and is higher
  again in the red. Per float, the mid/low-edge ratio sits on or above the
  pooled one at every wavelength. So the pooled result is not produced by
  the zones holding different water.
- **High edge vs low edge:** the same shape at about a third of the
  amplitude (C6 of Prep 2).
- **New: the red ratio is not smooth.** On a base of about 1.15–1.3 it
  peaks in narrow bands:

  | peak | pooled | per float |
  |---|---|---|
  | 630 nm | 1.53 | 1.65 |
  | 647–648 nm | 1.39 | 1.59 |
  | 689 nm | 1.70 | 2.07 |

  Its minima are near 640 and 672 nm. The high edge shows smaller peaks at
  the same places.
- **These peaks coincide with atmospheric absorption bands:** O₂-γ near
  628–630 nm, a water-vapour band near 650 nm, and O₂-B at 687–695 nm.
  This is a coincidence of wavelengths only. I have not checked the
  absorption-band positions against the OCI gas tables, nor whether the
  path length (airmass) differs between zones in this sample.
- If it holds, it ties at least part of the red excess to the gas
  transmittance correction (`gas_opt`, `oxaband_opt`), which depends on the
  sun and view path. It also connects to the "residual red gas artifacts"
  noted in the V3 release notes (Prep 1, from the sub-agent's search).
- **Caution for the fits:** the BING red window (620–680 nm) contains the
  630 and 648 nm peaks but not the O₂-B peak.

**One issue I handled myself:** 54 of the roughly 370,000 spectral values
are exactly 0, in 42 spectra, mostly at 625–699 nm. They are genuine: red
Rrs is quantized in 2e-6 sr⁻¹ steps, the neighbouring bands are ±2e-5, and σ
is normal. For one float, the 3-matchup low-edge median landed on 0 at one
band, which made that ratio infinite. The per-float calculation now treats
a non-positive denominator as missing (NaN medians); only the 698 nm value
moved, by 0.002. The pooled medians were never affected.

**Question:**

- Q12. Do you want the absorption-band coincidence followed up before
  prompt 3? A cheap check uses only the cached table: the mid/low-edge
  ratio at 630, 648 and 689 nm against airmass (1/cosθs + 1/cosθv), within
  the mid-swath zone, plus the OCI gas absorption spectrum from OCSSW. I
  have not done it, because prompt 3 (the ratio against `back` and θ_s)
  overlaps with it.

>A. Yes, let us add a new prompt to examine the absorption-bands before
proceeding with the original prompt 3.  Add that to the "Prompts/Scan figures"
section.

#### 3. Reply to Q12: the absorption-band prompt (2026-12-14)

The new prompt is #3 in Prompts/Scan figures, `figs/fig_red_scan_gas.png`.
The original prompt 3 (geometry) is now #4, writing figure 4, and the float
3902641 prompt is now #5, writing figure 5. References to "prompt 3" in Q&A
entry 2 mean the geometry prompt.

**A first look at the gas table, which made the prompt more specific.** I
read the table `l2gen` uses for OCI,
`$OS_COLOR/ocssw/share/oci/oci_gas_transmittance_v4.3.nc`, at an air-mass
factor of 2.5. For H₂O I used the `MidLatSummer` model and 2 cm. Every
narrow feature of figure 2 sits on a gas band:

| figure 2 feature | gas | band in the table | deepest | T at M = 2.5 |
|---|---|---|---|---|
| peak at 630 nm | O₂-γ | 625–632 nm | 629.9 nm | 0.973 |
| peak at 647–648 nm | H₂O | 643–662 nm | 648.4 nm | 0.945 |
| peak at 689 nm | O₂-B | 683–696 nm | 688.1 nm | 0.809 |
| high values at 690–699 nm (1.41 pooled and 1.63 per float at 698 nm) | H₂O | 689–699 nm | 694.4 nm | 0.902 |
| small bump near 578 nm | O₄ | 575–581 nm | 577.9 nm | 0.993 |

The minima of the ratio near 640 and 672 nm fall where none of these gases
absorbs more than about 0.5 %.

- **Caveat:** this is still only a match in wavelength. The prompt asks the
  second question, whether the band depth in absolute Rrs grows with the air
  mass and whether the zones differ at fixed air mass.
- **What a positive result would say:** the scan dependence includes a
  gas-correction term on top of a smooth component. The smooth component
  rises from 1.05 at 442 nm to about 1.2 at 580 nm, and a gas term cannot
  produce it on its own. Both would still need explaining; the
  `l2gen` runs (`gas_opt`, `oxaband_opt`) are where to separate them.

**Two points I designed around, for you to check:**

- **No water-vapour column per matchup.** `pab.db` does not hold it, and
  getting it would mean downloading MERRA-2 ancillary data. So the prompt
  uses a fixed 2 cm for the overlay and tests the dependence on air mass
  only. Any H₂O result will be smeared by the real spread in water vapour.
- **The band index is in absolute Rrs (sr⁻¹), not a ratio.** An error in the
  gas transmittance makes an error proportional to the radiance at the
  sensor, which is dominated by the atmosphere, not by the water. The
  red-band σ is about 1e-4 sr⁻¹ per band, so the results rest on binned
  medians.

#### 4. Prompt 3: gas bands against air mass, figure 3 (2026-12-14)

`fig_red_scan.py` figure 3 writes `figs/fig_red_scan_gas.png`. The new
functions are `air_mass`, `load_gas_table`, `gas_absorption`,
`absorption_on_grid`, `band_windows`, `band_depth`, `gas_analysis`,
`gas_report`, `binned_boot` and `fig_red_scan_gas`. The table gains an
`airmass` column, filled in when an older cache is read. Sample: Argo
bbp(700) of 3–8e-4 m⁻¹, the zones of prompt 2.

**Short answer:**

- **Both O₂ bands change sign with air mass in every zone.** Measured in
  absolute Rrs against the continuum, they are about +2 to +3e-5 sr⁻¹ at
  M ≈ 2.1 and −2 to −7e-5 at M ≈ 3.2, crossing zero near M ≈ 2.3–2.5.
- **Air mass explains much of the peaks.** The mid-swath zone sits at lower
  M than the edges (median 2.32 against 2.76), so much of the O₂ peaks in
  the mid/low-edge ratio comes from the zones sampling different air
  masses.
- **At fixed M, the low edge stands out, not mid-swath:** its O₂-γ band is
  1–2.6e-5 deeper than the other two zones.
- **The H₂O band shows no trend with M.**

Details follow.

**Air-mass factor per zone** (M = 1/cosθs + 1/cosθv; median 2.55 overall):

| zone | n | median M | 16–84 % |
|---|---|---|---|
| low edge | 408 | 2.76 | 2.49–3.11 |
| mid-swath | 574 | 2.32 | 2.17–2.70 |
| high edge | 294 | 2.77 | 2.56–3.10 |

**The gas table.**

- **`k_oz` units:** the file gives none. Its value at 600 nm is 0.137, and
  0.3 atm-cm then gives τ ≈ 0.04, the known Chappuis depth, so the units
  are per atm-cm.
- **O₄:** `o4_transmittance` has no air-mass dimension; I used it as
  stored.

**Band windows** (OCI band centres, at the median M = 2.55; band means
1 − T > 1 % for the band's gas):

| band | band window | continuum | sides |
|---|---|---|---|
| O₂-γ | 627, 630, 632 | 618, 620, 623, 640 | both |
| H₂O | 643–661 (15 bands) | 640; 663–671 | both |
| O₂-B | 684–696 (10 bands) | 663–682 (16 bands) | low only |

- **Continuum rule:** O₂, H₂O and O₄ must each absorb less than 0.5 %, with
  bands within 10 nm of the band window. O₃ is left out of this test: it
  absorbs about 10 % across 500–680 nm at the median M, so no band would
  qualify. Its Chappuis band is smooth, and the straight-line continuum
  removes it.
- **O₂-B continuum, one side only.** There is no clean band above 696 nm,
  because H₂O absorbs at 689–699 nm. So the low-side window was widened to
  25 nm and a line fitted through it, then extrapolated about 6 nm.
- **O₂-B window overlaps H₂O.** Its 691–696 nm bands also contain H₂O
  absorption, and it lies close to the Chl fluorescence peak (683–685 nm).
  I left it as the prompt defines it.
- **Band index:** D = band mean minus a least-squares line through the
  continuum bands, evaluated at the band's mean wavelength.

**Check on the continuum method (my addition).** A straight-line continuum
through a curved spectrum gives D ≠ 0 even with a perfect gas correction. To
measure that bias I applied `band_depth` to the BING model spectra of the
same matchups, which have no gas features. Those spectra were rebuilt in my
Prep scratch work and are not part of the module.

| band | model D (1e-5 sr⁻¹) | trend with M (Spearman ρ, by zone) |
|---|---|---|
| O₂-γ | −0.1 | −0.14 to +0.07 |
| H₂O | −0.2 | −0.05 to −0.01 |
| O₂-B | −1.4 to −2.3 | −0.06 to +0.02 |

So the method bias is a constant offset, largest for O₂-B (the
extrapolation, near fluorescence). It does not produce the trend with M:
observed minus model D has the same ρ against M as observed D. The table
below is observed D without that offset removed. Removing it moves the O₂-B
zero crossing up to M ≈ 2.6.

**Median D (1e-5 sr⁻¹), bootstrap 16–84 % in brackets, n in square brackets;
bins with n < 20 blank.**

O₂-γ:

| zone | M 2.0–2.25 | 2.25–2.5 | 2.5–2.75 | 2.75–3.0 | 3.0–3.5 | all | ρ(D, M) |
|---|---|---|---|---|---|---|---|
| low edge | — [0] | −0.19 (−0.74, +0.10) [71] | −1.62 (−2.13, −1.51) [126] | −3.48 (−3.76, −3.07) [110] | −4.14 (−4.59, −3.84) [68] | −2.73 | −0.62 (p = 3e-45) |
| mid-swath | +2.12 (+1.66, +2.26) [219] | +0.43 (+0.33, +0.59) [200] | −0.82 (−1.23, −0.22) [72] | −0.87 (−1.37, −0.36) [36] | −2.41 (−3.32, −2.20) [32] | +0.55 | −0.49 (p = 6e-36) |
| high edge | — [0] | +0.05 (−0.20, +0.59) [23] | −1.19 (−1.51, −0.85) [109] | −1.44 (−2.05, −1.21) [85] | −2.16 (−2.65, −1.73) [64] | −1.41 | −0.34 (p = 2e-9) |

H₂O:

| zone | M 2.0–2.25 | 2.25–2.5 | 2.5–2.75 | 2.75–3.0 | 3.0–3.5 | all | ρ(D, M) |
|---|---|---|---|---|---|---|---|
| low edge | — [0] | −0.03 (−0.60, +0.36) [71] | −0.79 (−1.50, −0.38) [126] | −2.51 (−2.63, −2.06) [110] | −0.41 (−0.92, −0.07) [68] | −0.68 | +0.01 (p = 0.9) |
| mid-swath | +0.87 (+0.64, +1.22) [219] | −0.11 (−0.22, +0.18) [200] | −0.18 (−1.05, +0.05) [72] | +0.76 (+0.23, +1.25) [36] | +1.24 (+0.88, +1.66) [32] | +0.43 | −0.10 (p = 0.02) |
| high edge | — [0] | −0.05 (−0.37, +0.16) [23] | −1.84 (−2.41, −1.59) [109] | −2.48 (−2.80, −1.91) [85] | −0.74 (−1.55, −0.17) [64] | −1.45 | +0.06 (p = 0.3) |

O₂-B:

| zone | M 2.0–2.25 | 2.25–2.5 | 2.5–2.75 | 2.75–3.0 | 3.0–3.5 | all | ρ(D, M) |
|---|---|---|---|---|---|---|---|
| low edge | — [0] | +0.29 (−0.54, +0.61) [71] | −2.54 (−2.97, −2.10) [126] | −4.56 (−5.24, −4.29) [110] | −7.01 (−7.46, −6.10) [68] | −4.34 | −0.55 (p = 6e-33) |
| mid-swath | +2.86 (+2.38, +3.10) [219] | +0.16 (−0.09, +0.54) [200] | −1.05 (−1.77, −0.54) [72] | −1.81 (−2.88, −1.06) [36] | −5.37 (−5.81, −4.52) [32] | +0.43 | −0.42 (p = 2e-26) |
| high edge | — [0] | +0.95 (−0.73, +3.22) [23] | −2.13 (−2.71, −1.84) [109] | −3.96 (−4.20, −3.64) [85] | −5.43 (−5.89, −4.77) [64] | −3.56 | −0.38 (p = 1e-11) |

**Within a zone, does D change with M?**

- **O₂ bands: yes, in all three zones.** D falls steadily with M (ρ −0.34
  to −0.62) and changes sign. Over M = 2.1–3.2 the swing is about 4–6e-5
  for O₂-γ and 8–10e-5 for O₂-B, against a red Rrs of about 2.5e-4.
- **H₂O band: no.** There is no monotonic dependence (|ρ| ≤ 0.10). The
  edges dip to −2.5e-5 at M 2.75–3.0 and recover at 3.0–3.5, and the
  mid-swath zone is mostly positive. The water-vapour column is not
  controlled (Q&A 3), so this is inconclusive rather than negative.

**At fixed M, do the zones still differ?**

- **O₂-γ: yes, mainly the low edge.** In the three bins all zones share
  (M 2.25–3.5), the low edge is lower than the mid-swath zone by 0.6, 0.8,
  2.6 and 1.7e-5, and lower than the high edge by similar amounts. The
  mid-swath zone and the high edge agree within their ranges except at
  M 2.75–3.0, where mid-swath is higher by 0.6e-5.
- **O₂-B:** the same ordering (low edge lowest, mid-swath highest) at
  M ≥ 2.5, but smaller relative to the scatter. They agree at
  M 2.25–2.5 and 3.0–3.5.
- **H₂O:** the mid-swath zone is higher than both edges at M ≥ 2.5 by 1–3e-5.
- **Putting it together:** a large part of the O₂ peaks in the mid/low-edge
  ratio of figure 2 follows from the zones sampling different M. The
  mid-swath matchups sit mostly at M < 2.5, where D is positive; the
  low-edge ones sit at M > 2.5, where it is negative. There is an extra
  low-edge offset at fixed M on top of that. This is a description, not a
  cause.

**Note on the smooth part of the ratio** (no extra panel):

| λ (nm) | mid / low − 1, pooled | per float | O₃ 1 − T | O₄ 1 − T |
|---|---|---|---|---|
| 442 | +0.045 | +0.067 | 0.004 | 0.0001 |
| 500 | +0.068 | +0.073 | 0.023 | 0 |
| 555 | +0.119 | +0.178 | 0.069 | 0 |
| 570 | +0.185 | +0.201 | 0.090 | 0.0027 |
| 578 | +0.225 | +0.253 | 0.091 | 0.0072 |
| 586 | +0.211 | +0.212 | 0.086 | 0.0017 |
| 615 | +0.273 | +0.408 | 0.084 | 0.0002 |
| 640 | +0.258 | +0.323 | 0.058 | 0.0012 |
| 672 | +0.139 | +0.271 | 0.032 | 0 |

- **O₃:** from 442 to 580 nm the ratio rises as O₃ absorption rises. But it
  stays high in the red, where O₃ falls by a factor of 2.5. The
  ratio-to-O₃ proportion goes from 1.7 at 555 nm to 4.3 at 672 nm, so the
  smooth part does not follow the Chappuis shape.
- **O₄:** the small bump at 578 nm (+0.03 above its neighbours) sits on
  the O₄ feature (1 − T = 0.7 %). It is comparable to other wiggles of the
  ratio, so I would not lean on it.

**Caveats:**

- **M is not a clean variable.** It correlates with θ_v (ρ = 0.67) and θ_s
  (ρ = 0.56). θ_s also tracks latitude and season, and with them water type
  and the water-vapour column. Prompt 4 (θ_s within the mid-swath zone)
  partly addresses this.
- **O₂-B overlaps the Chl fluorescence peak and H₂O,** so O₂-γ is the
  cleaner of the two O₂ bands. It shows the same behaviour.

**Questions:**

- Q13. Given this result, should prompt 4 (geometry) add air mass as a
  third variable alongside `back` and θ_s, for `ratio` and for
  red/555 measured on the continuum bands only? Using the continuum would
  keep the gas bands out of the smooth part.
>A. No, I don't wish to explore airmass any further at the moment.
- Q14. The O₂ result looks like a residual of the O₂ transmittance
  correction that changes sign with path length. The direct test is an
  `l2gen` pair with `oxaband_opt` and `gas_opt` varied on matchups at low
  and high M. Shall I draft that for the `l2gen` section when we get there?
  I would pick a pair of 3902641 cycles with similar `iy` and different θ_s.
  That float has θ_s of 19–25° only, so a different float may be needed.
>A. Yes, let us plan to explore this when we dig in on atmospheric corrections.

#### 5. Prompt 4: scan zone against sun–view geometry, figure 4 (2026-12-14)

Noted from your answers: air mass is set aside (Q13). The `l2gen` O₂ test
waits for the atmospheric-correction work (Q14).

`fig_red_scan.py` figure 4 writes `figs/fig_red_scan_geom.png`. New
functions: `geom_analysis`, `geom_report`, `fig_red_scan_geom`. Sample: Argo
bbp(700) of 3–8e-4 m⁻¹, the zones of prompt 2. `back` is binned in 10° steps.
Medians carry bootstrap 16–84 % ranges, and bins with n < 20 are blank. In
the tables `red/555` is `rrs_red`/`rrs555`.

**Where the zones sit in `back`:**

| zone | median `back` | range |
|---|---|---|
| mid-swath | 18° | 1–56° |
| high edge | 30° | 14–52° |
| low edge | 55° | 39–101° |

The zones overlap only in two places:

- the mid-swath zone and the high edge at `back` 20–40°;
- the mid-swath zone and the low edge at 40–50° (24 mid-swath matchups).

**`ratio` (PACE/Argo bbp(700)) against `back`:**

| zone | 0–10° | 10–20° | 20–30° | 30–40° | 40–50° | 50–60° | 60–70° |
|---|---|---|---|---|---|---|---|
| low edge | | | | | 1.18 (1.12–1.30) [100] | 1.13 (1.09–1.18) [187] | 1.12 (0.99–1.19) [99] |
| mid-swath | 2.28 (2.14–2.43) [94] | 2.00 (1.89–2.11) [233] | 1.88 (1.85–1.92) [161] | 1.43 (1.32–1.54) [58] | 1.46 (1.37–2.09) [24] | | |
| high edge | | | 1.53 (1.45–1.65) [120] | 1.46 (1.36–1.54) [141] | | | |

**`red/555` against `back`:**

| zone | 0–10° | 10–20° | 20–30° | 30–40° | 40–50° | 50–60° | 60–70° |
|---|---|---|---|---|---|---|---|
| low edge | | | | | 0.141 (0.139–0.146) [100] | 0.139 (0.135–0.146) [187] | 0.154 (0.148–0.159) [99] |
| mid-swath | 0.172 (0.163–0.179) [94] | 0.166 (0.164–0.169) [233] | 0.170 (0.168–0.172) [161] | 0.174 (0.167–0.181) [58] | 0.187 (0.182–0.195) [24] | | |
| high edge | | | 0.167 (0.157–0.173) [120] | 0.152 (0.148–0.154) [141] | | | |

**Mid-swath zone against θ_s** (the last two columns are the median `back`
and θ_v of each bin):

| θ_s | n | `ratio` | `red/555` | median `back` | median θ_v |
|---|---|---|---|---|---|
| 0–20° | 124 | 2.15 (2.01–2.21) | 0.174 (0.169–0.176) | 17° | 26° |
| 20–30° | 181 | 2.02 (1.91–2.14) | 0.168 (0.164–0.171) | 13° | 26° |
| 30–40° | 91 | 2.09 (2.02–2.17) | 0.175 (0.167–0.176) | 14° | 25° |
| 40–50° | 90 | 1.71 (1.61–1.85) | 0.160 (0.154–0.163) | 23° | 26° |
| ≥ 50° | 88 | 1.36 (1.25–1.46) | 0.181 (0.175–0.185) | 34° | 25° |

**Within a zone, does `back` matter?**

- **`ratio`, mid-swath zone: yes.** It falls steadily from 2.28 at
  `back` < 10° to 1.43–1.46 at 30–50°.
- **`ratio`, edges: little.** The high edge goes 1.53 → 1.46 over 20–40°,
  and the low edge 1.18 → 1.12 over 40–70°.
- **`ratio` against θ_s (mid-swath):** flat at 2.0–2.15 up to 40°, then
  1.71 and 1.36. The median `back` of those two bins rises to 23° and 34°,
  because a low sun moves the anti-solar point away from the mid-swath
  view. So in the mid-swath zone the θ_s and `back` dependences are the
  same thing seen twice. I cannot separate them with this sample.
- **`red/555`: no.** It is flat in `back` in the mid-swath zone (0.166–0.174
  up to 40°, then 0.187 in the small 40–50° bin), and flat in θ_s
  (0.160–0.181, not monotonic). At the edges it moves by about 0.015 in no
  consistent direction.

**At fixed `back`, do the zones still differ?**

- **`ratio`: only where `back` is small.**
  - At 30–40° the mid-swath zone and the high edge agree: 1.43 (1.32–1.54)
    and 1.46 (1.36–1.54).
  - At 20–30° the mid-swath zone is higher: 1.88 against 1.53.
  - At 40–50° the mid-swath zone (1.46, n = 24, upper range 2.09) is above
    the low edge (1.18), but that mid-swath bin is small and its range is
    wide.
  - Read together: away from the anti-solar point the mid-swath `ratio`
    drops to the high-edge level. Its excess is concentrated within about
    30° of anti-solar.
- **`red/555`: yes, at every shared `back`.** The mid-swath zone is above the
  high edge (0.170 against 0.167 at 20–30°, 0.174 against 0.152 at 30–40°)
  and above the low edge (0.187 against 0.141 at 40–50°).

**So the two quantities behave differently:**

- **The fitted bbp ratio** is organized by `back`: high near the anti-solar
  point, falling away from it. The zones largely merge where they share a
  `back`.
- **The observed red/555 Rrs ratio** is organized by zone. The mid-swath
  zone sits higher than both edges whatever its `back` or θ_s.

This is a description, not a cause. Three things to keep in mind when
reading it:

- **The fit amplifies near anti-solar.** Fits fall into two modes (C5): β
  near 0, or β of 0.6–1.8. Near anti-solar the fit tips to β ≈ 0 more often,
  which raises bbp(700) more than red/555 alone would suggest. That would
  make `ratio` more sensitive to `back` than the Rrs.
- **red/555 contains gas bands.** Its 620–680 nm window includes the O₂-γ
  and H₂O bands (Q&A 4). Their contribution depends on air mass, which is
  lower in the mid-swath zone. Part of the zone offset in red/555 may come
  from there, not from the zone itself.
- **Zone and the scan angle remain tangled.** Zone carries the view
  geometry relative to the instrument (θ_v and the scan-angle side) as well
  as `iy`. Telling a scan-pixel effect from a view-angle effect would need
  matchups at the same θ_v on both sides of the scan. That is the
  low-edge/high-edge asymmetry of C6.

No issues need your decision. Prompt 5 can use the cached table as it is.

(Prompt 5 became the viewing-geometry figure; the float 3902641 figure is now
prompt 6. The sentence above refers to that prompt.)

#### 6. Prompt 5: the viewing-geometry figure (2026-12-14)

New module `papers/bbp/py/fig_viewing_geometry.py` writes
`figs/fig_viewing_geometry.png`.

- **Reuse:** it imports `fig_red_scan` from `Analysis/py`, through a
  `sys.path` entry, for the cached table, the zones and `view_angles`.
- **New query:** it reads the fitted pixel's latitude from `pab.db`,
  read-only.

**Four panels:**

- **(a)** A 3-D sketch at one pixel (θ_s = 35°, θ_v = 30°, Δφ = 45°). It
  shows the zenith, the directions to the sun and the sensor, the specular
  direction, the anti-solar direction (the sun's rays), and the arcs for
  θ_s, θ_v, Δφ, `back` and `glint`.
- **(b)** The sky seen from the pixel, with the sun's azimuth at the top:
  radius θ_v, angle Δφ. Every matchup's sensor position is plotted,
  coloured by zone, with the median track along the scan labelled by `iy`.
  Contours of `back` and `glint` are drawn for the median θ_s of 32°.
- **(c)** Median θ_v, |Δφ|, `back`, `glint` and θ_s against `iy`, with the
  zones and the scan centre marked.
- **(d)** The definitions in words and formulas, as used in this doc,
  `pab/pace/l1b.py` and `fig_red_scan.py`. That covers θ_s, θ_v, Δφ (`dphi`
  and its sign), `back` (= 180° − scattering angle), `glint`, M, `iy`, the
  zones and the ±20° tilt.

**Learned while making it** (three points new to this doc):

- **The sign of `dphi` follows the hemisphere.** At the low edge it is
  negative for 441 of 487 northern matchups and positive for 192 of 212
  southern ones; the high edge is the mirror image. `back` and `glint`
  depend only on cos Δφ, so panel (b) mirrors the southern hemisphere
  (Δφ → −Δφ). Each edge then sits on one side. Any future use of the
  *signed* `dphi` should do the same.
- **The scan sweeps past the backscatter direction, not through nadir.**
  Along the median track:

  | `iy` | |Δφ| | θ_v | `back` | `glint` |
  |---|---|---|---|---|
  | ~100 | 87° | 60° | 62° | 64° |
  | 750–850 | 10–18° | 25–30° | 15° (minimum) | |
  | ~1140 | 32° | 56° | 34° | 84° |

  - **Low edge:** the sensor looks roughly across the sun's plane.
  - **Mid-swath, `iy` 750–850:** the view passes within about 15° of exact
    backscatter (the "hot spot").
  - **High edge:** the sensor sits on the sun's side of the pixel, so
    `back` stays small even at high θ_v, and `glint` is largest there.
- **This accounts for the edge asymmetry (C6).** The two edges share θ_v but
  not Δφ, so they differ in `back` (55° against 30°) and `glint` (60°
  against 80°). That fits the high edge sitting between the low edge and
  the mid-swath zone in `ratio` (prompt 4) and in the paired check
  (Prep 2).
- **Nadir is never viewed.** The minimum θ_v of about 22° falls at `iy`
  600–700, where `back` is still about 19°.

No issues need your decision.

#### 7. Prompt 6: float 3902641, figure 5 (2026-12-14)

`fig_red_scan.py` figure 5 writes `figs/fig_red_3902641.png`. New functions:
`float_table` and `fig_red_float`.

- **Left:** the float's 37 observed spectra, coloured by `back`.
- **Right:** `ratio` and Argo bbp(700) against `iy`, coloured by `back`,
  with the eight cycles of the day-apart pairs labelled. Red bars mark the
  median `ratio` per `iy` range.

**Check: reproduces exactly.**

| `iy` | n | median `ratio` |
|---|---|---|
| < 300 | 10 | 0.99 |
| 300–500 | 8 | 0.94 |
| 500–1000 | 13 | 1.91 |
| ≥ 1000 | 6 | 0.88 |

**What the figure adds:**

- **The spectra separate by `back` at every wavelength, most clearly in the
  red.** Over the float, `back` correlates with Rrs(555) at ρ = −0.68
  (p = 5e-6), with red/555 at ρ = −0.53 (p = 7e-4), and with `ratio` at
  ρ = −0.62 (p = 5e-5).
  - The four spectra with the highest red Rrs (5–7e-4 sr⁻¹ at 615–640 nm)
    are cycles 22, 30, 33 and 16, at `back` 6–14°.
  - At `back` > 40° the red Rrs falls to 1–2e-4 or below.
- **By `back` bin:**

  | `back` | n | β < 0.3 | median `ratio` | median red/555 | median Rrs(555) |
  |---|---|---|---|---|---|
  | 0–10° | 3 | 1 | 1.58 | 0.142 | 1.8e-3 |
  | 10–20° | 8 | 4 | 2.45 | 0.159 | 1.9e-3 |
  | 20–30° | 8 | 1 | 1.00 | 0.119 | 1.6e-3 |
  | 30–45° | 10 | 2 | 1.08 | 0.119 | 1.5e-3 |
  | 45–60° | 8 | 0 | 0.94 | 0.107 | 1.5e-3 |

  The step is between 20° and 30°: above it the float looks like the
  edges, below it the fit often tips to β ≈ 0.
- **Not every near-anti-solar view tips.** Cycles 8 (`back` 8°, β 0.74,
  `ratio` 1.58), 44 (8°, β 1.52, 1.57) and 36 (14°, β 1.79, 1.12) keep a
  high β. Cycles 24 (`iy` 407, `back` 32°, β 0.10, `ratio` 2.32) and 10
  (`back` 36°, β 0.10) tip well away from anti-solar. So small `back`
  raises the chance of tipping but does not decide it (C5).
- **The day-apart pairs behave as expected:**

  | pair (mid / edge) | mid `ratio` | mid `back` | edge `ratio` | edge `back` | Argo bbp(700) difference |
  |---|---|---|---|---|---|
  | 33 / 32 | 3.63 | 6° | 0.92 | 46° | +4.9 % |
  | 41 / 40 | 2.60 | 18° | 0.62 | 55° | −0.9 % |
  | 16 / 15 | 2.67 | 14° | 0.96 | 55° | +0.3 % |
  | 44 / 43 (control) | 1.57 | 8° | 1.05 | 50° | +1.4 % |

- **Argo bbp(700) declines through the series** (ρ = −0.68 with cycle),
  from about 7e-4 in late May to 4–5e-4 in late July. That drift is
  unrelated to `iy`, as the bottom-right panel shows.

**One spectrum to flag.** Cycle 17 (`iy` 1111, `back` 31.5°) has Rrs
depressed at 400–450 nm, to 2.3e-3 at 400 nm against 6–10e-3 for the rest,
with a peak near 480 nm. It looks like a residual of the atmospheric
correction (for example absorbing aerosol or adjacency) rather than water.
It does not affect the red or the zone medians, but it would be a poor
`l2gen` example.

No issues need your decision. This completes the Scan figures prompts.

### Prep

#### 1. Where to look first, and a new clue: the excess depends on scan position (2026-12-14)

No module, no figure, no `l2gen` run and no download. To give the
conversation numbers I did three things:

- Rebuilt the observed and model spectra for the red-excess sample of
  `beta_bbp.md` (2,730 matchups, all V3.2; scratch scripts in the session
  scratchpad; `pab.db` and the chains were only read).
- Read the OCI defaults and gain files in `$OS_COLOR/ocssw/share/oci`.
- Had a sub-agent search the public cal/val record. I have not re-read its
  sources myself, so I mark those items *(search)*.

**Summary.** Your three candidates stay open, but the data add a constraint
that any explanation must meet: the PACE/Argo offset, β and the red level
all vary strongly **across the scan**. A static gain error alone does not
predict that. It points to something that depends on scan position or
sun–view geometry: the BRDF normalization, a geometry-dependent
atmospheric term, or an instrument effect tied to scan pixel.

**1. The excess in physical units.** Over 620–680 nm, obs − model:

| β | n | median residual (sr⁻¹) | median observed Rrs (sr⁻¹) |
|---|---|---|---|
| all | 2,730 | +4.9e-5 | 2.8e-4 |
| < 0.1 | 546 | +1.2e-4 | 4.2e-4 |
| 0.1–0.2 | 407 | +7e-5 | |
| 0.2–1 | 923 | +4e-5 | |
| > 1 | 854 | +1e-5 | |

- The median σ per band is 1.0e-4 sr⁻¹, so the excess is at most ~1σ per
  band, coherent over ~40 bands.
- **The residual changes sign at the focal-plane gap.** Median residual by
  window: −7.6e-5 (560–580), −1.5e-5 (580–600), +3.4e-5 (600–620), then
  +3 to +6e-5 up to 680 nm. The L2 file has no bands from 589 to 612 nm
  (the blue/red spectrograph transition). Pure-water absorption also rises
  steeply there, so a model trade-off would put the sign change at the same
  place. This does not separate instrument from model.
- **No trend with time.** The median residual is +4.7 to +5.3e-5 in every
  half-year from 2024.2 to 2026.9, and PACE/Argo is steady too. That argues
  against calibration drift, not against a static error.
- It is not flat in the fit window in the way a single additive offset
  would be: the low-β fits also sit −1σ low at 540–580 nm and +0.65σ high at
  440–460 nm. But those are fit residuals, so they are shaped by the model.

**2. The scan dependence (new).** `iy` is the cross-track pixel (0–1271).
For matchups with Argo bbp(700) of 3–8e-4 m⁻¹ (n = 1,524; the Argo median is
5.5–5.7e-4 in every bin):

| `iy` | n | PACE/Argo | β | residual 620–680 (sr⁻¹) | Rrs(red)/Rrs(555) |
|---|---|---|---|---|---|
| 0–200 | 233 | 1.10 | 1.07 | +4.0e-5 | 0.144 |
| 200–400 | 300 | 1.34 | 0.54 | +4.6e-5 | 0.152 |
| 400–600 | 234 | 1.79 | 0.22 | +5.8e-5 | 0.165 |
| 600–800 | 212 | 1.96 | 0.17 | +7.4e-5 | 0.176 |
| 800–1000 | 251 | 1.92 | 0.20 | +6.4e-5 | 0.168 |
| 1000–1200 | 294 | 1.46 | 0.53 | +5.0e-5 | 0.155 |

- **It holds float by float.** 44 floats have at least 3 matchups both
  mid-swath (`iy` 500–1000) and at the low edge (`iy` < 300). For 86 % of
  them PACE/Argo is higher mid-swath; the median factor is 1.56. Their
  median β is 0.22 mid-swath and 1.04 at the edge.
- **It is in the data, not only in the fit.** Median observed Rrs, mid-swath
  over low edge, same Argo-bbp range (574 and 408 spectra):

| λ (nm) | 400 | 442 | 490 | 555 | 580 | 615 | 640 | 660 | 698 |
|---|---|---|---|---|---|---|---|---|---|
| mid / edge | 1.06 | 1.05 | 1.06 | 1.12 | 1.20 | 1.27 | 1.26 | 1.29 | 1.41 |
| mid − edge (1e-5 sr⁻¹) | +66 | +37 | +34 | +18 | +17 | +8 | +6 | +6 | +5 |

  The difference is neither a constant offset nor a constant factor: it
  falls in absolute terms and rises in relative terms towards the red. The
  two groups are matched on Argo bbp only, not on Chl, so part of the blue
  difference may be water type.
- **Sun–view geometry or scan pixel?** The two are tied together, and I
  cannot fully separate them. PAB's `dphi` is sensor azimuth minus solar
  azimuth, so `dphi` ≈ 0 means looking from the sun's side. Mid-swath pixels
  view within ~15° of the anti-solar direction (median); the low edge is
  ~55° away. Two partial tests:
  - Mid-swath, the ratio falls as the sun gets lower: 2.1 (θ_s < 40°, about
    15° from anti-solar) to 1.7 (40–50°) and 1.4 (θ_s > 50°, 34° away). At
    the low edge there is no trend with θ_s. This favours geometry over a
    fixed per-pixel instrument effect, but θ_s also tracks latitude and
    season.
  - At fixed `iy` range, the ratio still falls with the angle from
    anti-solar (e.g. `iy` 500–1000: 2.07, 1.86, 1.36 for < 20°, 20–35°,
    35–50°).
- The angle from the specular (glint) direction is the weaker covariate. Its
  median is 62°, and only 211 matchups are within 40°.
- Asymmetry: the high edge (`iy` > 1000) is not as low as the low edge
  (1.46 against 1.10).

**3. What the candidates predict, against this.**

| candidate | predicts | seen? |
|---|---|---|
| Static gain too high in the red | excess ∝ TOA radiance, so larger at the swath edges and at low sun; no time trend | no time trend: yes. Scan pattern: opposite |
| Calibration drift | trend with mission time | no |
| Aerosol / Rayleigh / gas error | depends on air mass, aerosol load and scattering angle; gas errors have band structure | possible; needs AOT and the O₂-B, H₂O bands, which I have not looked at |
| BRDF normalization (f/Q) | depends on (θ_s, θ_v, Δφ); multiplicative, so no flat offset; could differ by wavelength | scan and θ_s pattern: yes. Size in the red: unknown |
| Scan-dependent instrument effect (response versus scan, ghosting, mirror side) | fixed in `iy`, no dependence on θ_s | partly; the θ_s trend mid-swath argues against it being the whole story |

Our own fit matters here too: v2.1 assumes the L2 Rrs is exactly normalized
to (0, 0, 0). Any geometry left in the product goes straight into β and
bbp(700).

**4. What OCSSW on this disk says (I read these).**

- **Gains** (`oci_gains_v3.2_20260501.nc`, the `calfile` default): the
  vicarious gain averages **1.016 over 613–700 nm** (1.011–1.034) against
  1.001 over 400–588 nm. It steps from 1.007 at 598 nm to 1.015 at 601 nm
  and peaks at 1.032–1.034 at 687–691 nm (the O₂-B band). All gains above
  732 nm are set to 1. Offsets are zero.
- File comment: "Gain is calculated by averaging the 4 HyperNav sites; NIR
  (above 732nm) set to unity; required 25 valid pixels; aot <= 0.15; sensor
  and solar zenith <= 60."
- **My rough estimate, not an `l2gen` result:** at a TOA reflectance of
  ~0.03 at 650 nm, a 1.5 % gain is worth about 1.5e-4 sr⁻¹ of Rrs. That is
  half of the median observed red Rrs and as large as the excess. So in
  clear water the red Rrs is set largely by the vicarious gain, which is a
  single number per band fitted at four sites.
- **Atmosphere:** `aer_opt=-18`, aerosol bands 751 and 870 nm (multi-band
  set 751–870), `gas_opt=495`, `oxaband_opt=3`, `glint_opt=3`, `pol_opt=3`,
  water-vapour bands 782/817/857.
- **BRDF:** `brdf_opt=7` with `morel_fq_hyperspectral_2026.nc`.

**5. What the public record says** *(search; quotes as reported to me)*.

- V3 processing notes (April 2026). V3.1: "a mistake in the derivation of
  the V3.0 gains resulted in a slight over-calibration in the red". V3.2:
  "the bidirectional reflectance (BRDF) correction was not correctly
  accounting for the change in relative azimuth across the scan. This has
  been corrected". Known issues in V3.2: "Rrs variability, especially in the
  red, is still likely to contain residual artifacts from water vapor and
  oxygen absorption", and elevated red reflectance near the scan edge.
- A ghosting correction (L1B V3.0.1) for "bands between 650nm and 900nm" at
  scan pixels 680–800, tied to one mirror side. In our data the excess is
  not confined to those pixels: PACE/Argo is 1.90, 1.93 and 1.92 for `iy`
  500–680, 680–800 and 800–1000.
- Validation: Paulino et al. 2026 (V3.1, 895 AERONET-OC matchups) report a
  mean bias of −3.4 % at 620 and 667 nm over all water types, with the
  poorest red performance in oligotrophic open-ocean classes (absolute
  error 38–64 % at 667 nm; no signed bias per class). The NASA validation
  page gives a small negative mean bias at 620 and 665 nm.
- **Not found:** any published statement that red Rrs is high in clear
  open-ocean water; any signed red bias against HyperNAV, MOBY or BOUSSOLE;
  any PACE versus BGC-Argo bbp comparison. The NASA team's validation paper
  (Ibrahim et al., SSRN 7240265) could not be fetched.
- The sources are listed in the log entry below.

**6. What I propose, in order.**

1. **A figure of the scan dependence** from data we already hold: PACE/Argo,
   β and the red level against `iy`, and the mid/edge spectral ratio. Cheap,
   and it defines what the later tests must explain.
2. **Separate geometry from scan pixel.** The cleanest test uses no Argo: at
   one location, Rrs from overlapping orbits on consecutive days, seen at
   different `iy`. Second choice: within the matchup sample, hold `iy` and
   vary θ_s (limited by the latitude–season link).
3. **`l2gen` on one mid-swath, low-β matchup**, written with the
   intermediate terms (TOA, Rayleigh, aerosol and glint radiances,
   transmittances, the BRDF factor). Then one change at a time:
   `brdf_opt=0`; unity red gains; aerosol band choice. This gives the size
   of each term at 620–680 nm, which no public document gives.
4. **Cal/val reading:** get the Ibrahim et al. paper and the HyperNAV
   matchups, and ask whether the vicarious matchups sample the scan evenly.

**Concerns:**

- C1. The fit's red residual understates the excess, because a low β has
  already absorbed part of it. A fit with bbp(700) pinned to the Argo value
  would give the Rrs excess that Argo implies, in sr⁻¹ and against
  wavelength. My linear estimate is a median of ~8e-5 sr⁻¹ over 620–680 nm
  (about 30 % of the observed red Rrs), rising from 4e-5 at the low edge to
  1.2e-4 mid-swath. That estimate is crude.
- C2. The V3.2 notes say the BRDF azimuth handling was fixed. Our sample is
  all V3.2, so either the fix is incomplete, or the f/Q table is wrong near
  the anti-solar direction, or the cause is elsewhere. I cannot tell yet.
- C3. Sun-induced Chl fluorescence and Raman are in the v2.1 model but are
  fitted at θ_s = 0. If their angular behaviour differs from the elastic
  signal, the model side could also contribute a geometry dependence.

**Questions:**

- Q1. Does the scan dependence change your priorities? I would put the BRDF
  normalization and geometry-dependent atmospheric terms ahead of the gains.
>A.  I agree with this.  The gains appear to be a secondary issue for now
- Q2. Shall I make the scan-dependence figure (step 1) next? If so, in a new
  module `Analysis/py/fig_red_scan.py`, or added to `fig_red_excess.py`?
>A.  I will specify this in new prompts.  Wait for those
- Q3. For "example PACE spectra", which matchups? I suggest one mid-swath,
  low-β case and one swath-edge case from the same float, so the pair
  differs mainly in geometry. 1902602/95 (your earlier pick) is `iy` = 314.
  Shall I list candidate pairs?
>A.  We should start with 1902602/95, but also list other candidates, especially
those that repeat from the same float
- Q4. For "cal val results", do you have access to the Ibrahim et al.
  validation paper or contacts in the OCI calibration team? The public
  record has no open-ocean red comparison that I could find.
>A.  I will attempt to obtain that report
- Q5. Is the overlapping-orbit test (step 2) worth its cost? It needs L2
  downloads for a few clear-water boxes on consecutive days.
>A.  Yes, this is a worthwhile test
- Q6. Should the Argo-pinned fit of C1 be run on the sample? It reuses the
  v2.1 setup with one prior changed, and writes nothing to `pab.db`.
>A. Yes, we will do this, but not right away.

#### 2. After your answers: candidates, a paired check, and draft prompts (2026-12-14)

Still no module, figure, download or `l2gen` run. I ran scratch queries on
`pab.db` and reused the spectra rebuilt for entry 1; nothing was written
outside the session scratchpad.

**Your answers, as I read them:**

- BRDF and geometry-dependent atmospheric terms come first; the gains are
  secondary for now (Q1).
- No figure or module until you write the prompts (Q2).
- Start the example work with 1902602/95 and list other candidates,
  favouring repeats from one float (Q3). The list is below.
- You will try to get the Ibrahim et al. report (Q4).
- The overlapping-orbit test is worth doing (Q5). A design is below.
- The Argo-pinned fit comes later (Q6).

**1. A paired check of the scan dependence.** To remove water type, I paired
consecutive matchups of the same float: at most 12 days apart, Argo bbp(700)
equal to within 20 %. Matchup Sample cuts, 587 pairs from 100 floats. Zones:
low edge `iy` < 300, mid 500–1000, high edge ≥ 1000.

| pair | n | PACE/Argo, second over first | second is higher | Δβ |
|---|---|---|---|---|
| low edge → mid | 126 | 1.64 | 78 % | −0.48 |
| mid → high edge | 94 | 0.67 | 20 % | +0.21 |
| low edge → low edge | 20 | 0.95 | 45 % | −0.17 |
| mid → mid | 51 | 1.00 | 49 % | −0.02 |
| low edge → high edge | 95 | 1.18 | 55 % | −0.15 |

- Moving the same water from the edge to mid-swath raises PACE bbp(700) by
  a factor of 1.6. Moving within a zone changes nothing in the median.
- The scatter is large: the 16–84 % range of the edge → mid factor is
  0.8–3.2.
- With the Δt cut relaxed to 24 h (5,107 pairs, 634 floats) the edge → mid
  factor is 1.42 (68 % higher) and the within-zone factors stay at 0.99.

**2. 1902602/95 is not a mid-swath case.** It sits at `iy` = 314, with
θ_s = 61° and the view 57° from anti-solar, yet PACE/Argo is 1.84 and
β = 0.11. Its float (65–68° N, 34 fitted matchups, θ_s always above 40°)
shows the scan pattern only weakly: PACE/Argo is 1.38 mid-swath against 1.03
at the low edge, and its Argo bbp varies by a factor of 15 over the seasons.
So this matchup probes the low-sun regime, where the red excess rises in
absolute terms (entry 1) but the scan pattern is weak. It is a fair first
case for the `l2gen` machinery. It will not by itself test the anti-solar
pattern, so it needs a mid-swath companion.

**3. Candidates that repeat from one float.** 29 floats have at least 4
matchups mid-swath and 4 at the low edge. The best three:

| float | where | matchups | Argo bbp(700) (m⁻¹) | PACE/Argo mid | PACE/Argo edge | median cloud |
|---|---|---|---|---|---|---|
| 3902641 | southern Adriatic, 42.0° N 17.9° E | 37, 21 May – 27 Jul 2025 | 4.1–7.9e-4 | 1.91 (n = 13) | 0.99 (n = 10) | 31 % |
| 1902685 | west of Hawaiʻi, 19.5° N 156.5° W | 33, Mar 2024 – Jun 2026 | 3.4–5.1e-4 | 2.03 (n = 13) | 1.32 (n = 10) | 59 % |
| 1902347 | equatorial Pacific, 0° 176.6° W | 56, Jan – Aug 2025 | median 7.2e-4 | 1.66 (n = 20) | 1.17 (n = 18) | 57 % |

**Float 3902641 is the one I would use.** It profiled almost daily for two
months at one place, under 19–65 % granule cloud, with θ_s fixed at 19–25°,
while PACE saw it at every scan position. All Δt < 1 h, Δx < 1.7 km.

- By zone: PACE/Argo 0.99 (`iy` < 300), 0.94 (300–500), 1.91 (500–1000),
  0.88 (≥ 1000).
- Its observed Rrs is higher mid-swath at every wavelength. Median of the 13
  mid-swath spectra over the 24 others: 1.14 at 442 nm, 1.19 at 555 nm, 1.41
  at 615 nm, 1.63 at 640 nm, 1.41 at 660 nm. Rrs(555) correlates with the
  angle from anti-solar at ρ = −0.68.
- The mid-swath fits are split. 6 of 13 have β < 0.3 with PACE/Argo of
  1.9–3.6. The other 7 have β of 0.6–1.8 with PACE/Argo of 1.1–2.3. The first
  group's red Rrs is 2.3–2.6 times the off-centre level; the second group's
  is 1.25–1.4 times. So the fit turns a graded excess in Rrs into a jump in
  β.
- Caveat: the Adriatic is semi-enclosed. The site is about 100 km from the
  Italian and Albanian coasts by my estimate, so land adjacency and
  continental aerosol cannot be excluded.

Pairs from this float for `l2gen`, one day apart, same water:

| mid-swath cycle | `iy` | from anti-solar | PACE/Argo | β | cloud | edge cycle | `iy` | PACE/Argo | β | cloud |
|---|---|---|---|---|---|---|---|---|---|---|
| 33 (22 Jun 2025) | 779 | 6° | 3.63 | 0.02 | 25 % | 32 (21 Jun) | 236 | 0.92 | 1.82 | 38 % |
| 41 (30 Jun) | 557 | 18° | 2.60 | 0.06 | 31 % | 40 (29 Jun) | 131 | 0.62 | 1.91 | 42 % |
| 16 (5 Jun) | 620 | 14° | 2.67 | 0.05 | 40 % | 15 (4 Jun) | 152 | 0.96 | 1.77 | 33 % |
| 44 (3 Jul) | 679 | 8° | 1.57 | 1.52 | 19 % | 43 (2 Jul) | 186 | 1.05 | 1.91 | 27 % |

The last row is the control: mid-swath, near anti-solar, but β stayed high.

For an open-ocean pair, 1902685 cycles 70 (4 Oct 2024, `iy` 850, 1° from
anti-solar, PACE/Argo 2.36) and 75 (18 Nov 2024, `iy` 192, 0.25) are the
obvious ones, but they are 45 days apart and cycle 75 looks like a failed
fit. That float profiles every 5–10 days, so it has no day-apart pairs.

**4. The overlapping-orbit test: a proposed design.** `pab.db` holds one
granule per profile, so this needs new extractions.

- **What:** for a fixed 0.1° box, the median L2 AOP Rrs spectrum of the
  unflagged pixels in every PACE overpass during a window, with `iy`, θ_s,
  θ_v, Δφ and the number of valid pixels. No fits, no Argo.
- **Where and when:**
  - Box A: the 3902641 site (42.0° N, 17.9° E), 20 May – 31 Jul 2025. Argo
    shows the water was steady, and 37 of the overpasses are already fitted.
  - Box B: an open-ocean gyre site. I suggest the float 3902342 site (22.3° N,
    176.9° W, Dec 2024 – Jun 2025), whose Argo bbp(700) is the steadiest of
    the 29 (scatter 0.02 dex).
- **Measure:** Rrs(λ) against `iy` and against the angle from anti-solar, in
  bands at 442, 555, 620–680 nm; and day-to-day pairs, where the water
  cannot have changed much.
- **What it decides:** whether the mid-swath rise exists in the L2 product
  without any fit, how it varies with wavelength, and (with box B at
  different seasons) whether it follows `iy` or the sun–view geometry.
- **Cost:** roughly 70 granules per box per two months. PAB can open L2
  files remotely (`pab.pace.cloud.open_s3`), so a box can be read without
  keeping the 0.3 GB files. I have not timed that.

**5. Draft prompts for the first steps.** For you to edit; I have not added
them to the Prompts section.

- *Scan figure.* "Create `Analysis/py/fig_red_scan.py`. Using the Matchup
  Sample less the collapsed fits, plot PACE/Argo bbp(700), β and
  Rrs(620–680)/Rrs(555) against cross-track pixel `iy`, with binned medians,
  for Argo bbp(700) of 3–8e-4 m⁻¹. Add a second figure of the median observed
  Rrs spectrum mid-swath (`iy` 500–1000) over low edge (`iy` < 300). Write
  `figs/fig_red_scan.png` and `figs/fig_red_scan_spec.png`."
- *One float.* "For float 3902641, plot the 37 observed Rrs spectra coloured
  by angle from anti-solar, and PACE/Argo against `iy`. Write
  `figs/fig_red_3902641.png`."
- *Box time series.* "Write `Analysis/py/box_rrs.py` to extract the median
  L2 AOP Rrs in a 0.1° box for every overpass in a date range, cached under
  `$PAB_DATA_DIR/scrutinize/box_rrs/`. Run it for box A. Discuss the result
  before making figures."
- *`l2gen` baseline.* "Download the L1B and NASA L2 for 1902602/95 into
  `$PAB_DATA_DIR/scrutinize/1902602_95/`, run `getanc`, and run `l2gen` with
  defaults on a subset around the pixel, adding the Rayleigh, aerosol and
  glint radiances, the transmittances, the BRDF factor, AOT and Ångström
  exponent to the output. Check that Rrs reproduces the NASA L2 at the
  pixel." The same prompt can then be repeated for 3902641 cycles 33 and 32.
- *BRDF off.* "Rerun the baseline with `brdf_opt=0` and compare Rrs(λ) at
  the pixel." For the 3902641 pair this is the direct test: if the mid/edge
  difference shrinks without the normalization, the f/Q factor is adding
  it; if it stays, the cause is upstream of the BRDF step.

**Concerns:**

- C4. No `l2gen` run has been made on this Mac yet. The binary starts, and
  that is all that has been tested (`scrutinize.md`). The baseline prompt
  may take more than one session.
- C5. The fits respond to the excess in two modes (β near 0, or β near 1.5
  and above). Statistics of β or PACE/Argo against geometry therefore mix
  the size of the Rrs excess with the chance of the fit tipping over. The
  Rrs-level tests (box time series, `brdf_opt=0`) avoid this, which is why I
  would run them before more fit-based figures.
- C6. The edges are not equivalent: in the paired check, mid → high edge
  gives 0.67 but low edge → high edge gives 1.18. A pure function of scan
  angle would be symmetric; the sun–view geometry is not.

**Questions:**

- Q7. Order of the first prompts: I suggest the scan figure, then the box
  time series for box A, then the `l2gen` baseline. Or do you want `l2gen`
  first, since it is the slow one?
>A.  That ordering is fine.  I will have us work on these one by one, in separate
sections of the Prompts section.
- Q8. For the mid-swath companion to 1902602/95, is the 3902641 pair of
  cycles 33 and 32 acceptable despite the Adriatic setting? The alternative
  is an open-ocean pair many days apart.
>A.  We may wind up doing both.  Let's start with the Adriatic setting
- Q9. Box B: the 3902342 site, or a site you prefer (e.g. Station ALOHA or
  the South Pacific gyre)?
>A. Yes, that is a fine location for Box B
- Q10. Box size and statistic: the median over a 0.1° box (about 100 pixels),
  or the single nearest pixel as in the matchups?
>A. Let us do both
- Q11. For `l2gen`, a subset around the pixel (about a minute per run) or
  the full granule, as you chose for 5906209/224?
>A. A subset around the pixel is fine. 

## Logs

### 2026-12-14 (Prep prompt 1: red-excess hypotheses, discussion only)

Discussion and six questions are in Q&A/Prep 1. No module, figure, download
or `l2gen` run. `pab.db` and the chains were only read. Model: Fable 5.2.

- **Method:** scratch scripts in the session scratchpad rebuilt obs, σ and
  model Rrs for the 2,730-matchup sample with
  `fig_red_excess._model_rrs` (needs `vdata.set_data_dir(db.parent)` first;
  without it the chains are not found), then joined the rank-1 pixel's
  `ix, iy, theta_s, theta_v, dphi` and the granule time and cloud cover.
- **Found:** median red residual +4.9e-5 sr⁻¹ (σ 1.0e-4 per band); +1.2e-4
  at β < 0.1. No trend with mission time. The residual changes sign across
  the 589–612 nm gap.
- **Found (main result):** a strong dependence on cross-track pixel `iy`.
  At Argo bbp 3–8e-4 m⁻¹, PACE/Argo is 1.10 at `iy` < 200 and 1.9–2.0 at
  `iy` 600–1000, with β 1.07 against 0.17. For 44 floats seen in both
  places, the mid-swath ratio is 1.56 times the edge ratio (86 % of floats).
  Observed Rrs mid/edge is 1.05 at 442 nm, 1.12 at 555 nm and 1.26–1.29 at
  615–660 nm.
- **Learned:** `dphi` in `pab.db` is sensor minus solar azimuth
  (`pab/pace/l1b.py`), so `dphi` = 0 is the anti-solar side and the glint
  angle uses −cos(dphi). Mid-swath pixels view within ~15° of anti-solar.
- **Learned:** the V3.2 vicarious gains average 1.016 over 613–700 nm
  against 1.001 over 400–588 nm, with unity above 732 nm; they come from
  four HyperNAV sites. A 1.5 % gain is roughly 1.5e-4 sr⁻¹ of red Rrs (my
  estimate).
- **Sources from the sub-agent's search (not re-read by me):**
  - PACE OCI V3 processing notes:
    `http://web.archive.org/web/20260721073103/https://oceandata.sci.gsfc.nasa.gov/files/data/reprocessing/V3/PACE_OCI_V3_Release_Notes.pdf`
  - Paulino et al. 2026:
    `https://ntrs.nasa.gov/api/citations/20250011276/downloads/PHOTO-D-25-00329_final_submit.pdf`
  - NASA Rrs validation page: `https://pace.oceansciences.org/pace_rrs.htm`
  - Ibrahim et al., SSRN 7240265 (not fetched).
- **Open:** Q1–Q6: priorities, the scan figure, example matchups, cal/val
  access, the overlapping-orbit test and an Argo-pinned fit.
### 2026-12-14 (Prep prompt 2: candidates, paired check, draft prompts; discussion only)

Read the answers to Q1–Q6 and replied in Q&A/Prep 2 with five more questions
(Q7–Q11). No module, figure, download or `l2gen` run. `pab.db` was only
read; scratch scripts are in the session scratchpad. Model: Fable 5.2.

- **Decisions recorded:** BRDF and geometry-dependent atmosphere first,
  gains secondary; figures wait for prompts; start with 1902602/95;
  overlapping-orbit test approved; Argo-pinned fit later.
- **Found:** consecutive same-float pairs (≤ 12 d, Argo bbp within 20 %; 587
  pairs, 100 floats) give PACE/Argo × 1.64 from low edge to mid-swath (78 %
  higher) and × 1.00 within a zone. With Δt ≤ 24 h: × 1.42 (5,107 pairs).
- **Found:** 1902602/95 is at `iy` 314, 57° from anti-solar, θ_s 61°. It is
  a low-sun case, not an anti-solar one, and its float shows the scan
  pattern only weakly.
- **Found:** float 3902641 (southern Adriatic, 37 near-daily matchups, May –
  Jul 2025, θ_s 19–25°) has PACE/Argo 1.91 mid-swath against 0.88–0.99
  elsewhere. Its observed Rrs mid-swath over off-centre is 1.14 (442 nm),
  1.19 (555 nm) and 1.4–1.6 (615–660 nm).
- **Learned:** `pab.db` has exactly one granule per profile (15,976
  profiles), so a same-water, different-orbit test needs new extractions.
- **Learned:** the mid-swath fits fall into two modes (β < 0.3, or β of
  0.6–1.8), so fit-based statistics mix the size of the Rrs excess with
  the fit tipping to the β floor.
- **Proposed:** a box time-series design (box A at the 3902641 site, box B
  in the North Pacific gyre) and five draft prompts.
- **Open:** Q7–Q11: prompt order, the mid-swath companion, box B, box
  statistic, and subset or full granule for `l2gen`.

### 2026-12-14 (Prep prompt 3: wrote the four Scan figure prompts)

Read the answers to Q7–Q11 and wrote four prompts in Prompts/Scan figure for
Opus 5.5. No module or figure was made. Model: Fable 5.2.

- **Decisions recorded:** order is scan figure, box time series, `l2gen`
  baseline, each in its own Prompts section (Q7); start the mid-swath
  companion with the Adriatic float 3902641 (Q8); box B at the 3902342 site
  (Q9); box median and nearest pixel both (Q10); `l2gen` on a subset (Q11).
- **Prompts:** (1) `Analysis/py/fig_red_scan.py`, a cached table with the
  fitted pixel's geometry and the observed spectra, and the three-panel
  figure against `iy`; (2) spectra by scan zone, pooled and per float; (3)
  scan pixel against sun–view geometry; (4) float 3902641.
- **My additions to what we discussed:** prompt 3 (geometry) was in entry 1
  but not in the draft prompts; the per-float ratio in prompt 2 guards
  against the zones holding different water. Prompt 4 is the "one float"
  draft, which Q7 did not place in the order.
- **Choice made:** the prompts read the observed Rrs from the chain files
  (`artifacts.load_chains`), so no forward model is run; and they join the
  pixel through `fits.pixel_id`, where my scratch work used the rank-1
  pixel. The check numbers in the prompts come from the rank-1 join, so
  small differences are possible.
- **Checked today:** in the Argo bbp(700) range 3–8e-4 m⁻¹ the sample is
  1,524 matchups from 408 floats; the binned medians quoted in prompt 1 are
  from that run.

### 2026-12-14 (Scan figures prompt 1: fig_red_scan.py, table and figure 1)

Created `papers/bbp/Analysis/py/fig_red_scan.py` (figure 1,
`figs/fig_red_scan.png`) with a cached per-matchup table and spectra in
`$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.{csv,_spectra.npz}`.
Results are in Q&A/Scan figures 1. Model: Opus 5.5.

- **Method:** `fig_red_excess.load_sample()` (2,730 matchups, 577 floats),
  joined through `fits.pixel_id` to `matchup_pixels` and `granules`.
  Observed `Rrs` and `sqrt(varRrs)` come from the chain NPZ through
  `artifacts.load_chains`, after `vdata.set_data_dir(db.parent)`. No
  forward model is run. Building the table from scratch takes under a
  minute.
- **Derived columns:** `ratio`, `rrs442`, `rrs555`, `rrs_red` (620–680 nm
  mean), `back` and `glint`, both from `view_angles()`.
- **Check:** the medians of `ratio` and β in the six `iy` bins reproduce the
  numbers in the prompt exactly (1,524 matchups, 408 floats).
- **Learned:** there is one v2.1 BING fit per matchup in `pab.db`, so
  joining through `fits.pixel_id` gives the same pixel as the rank-1 join.
- **Learned:** `pab.db` pixels span `iy` 58–1212, so the top `iy` bin is
  empty.
- **Learned:** θ_v is never below about 16° because of the OCI tilt; its
  minimum is at `iy` ≈ 600–800.

### 2026-12-14 (Scan figures prompt 2: spectra by scan zone, figure 2)

Added figure 2 to `papers/bbp/Analysis/py/fig_red_scan.py`
(`figs/fig_red_scan_spec.png`): new functions `zone_of`, `zone_spectra`,
`zone_report` and `fig_red_scan_spec`. It reuses the cached table and spectra
from prompt 1. Results and Q12 are in Q&A/Scan figures 2. Model: Opus 5.5.

- **Method:** per-band median Rrs per zone (low edge `iy` < 300, mid-swath
  500–1000, high edge ≥ 1000), with Argo bbp(700) 3–8e-4 m⁻¹. Bootstrap:
  1,000 resamples within each zone, seed 1. Per-float ratio: 24 floats with
  at least 3 matchups in both the mid-swath and low-edge zones, then the
  median and a bootstrap over floats.
- **Check:** pooled mid/low-edge ratios of 1.05 (442 nm), 1.12 (555 nm) and
  1.26–1.29 (615–660 nm) reproduce. Per float they are larger: 1.07, 1.18
  and 1.32–1.41.
- **Found:** the red mid/low-edge ratio peaks in narrow bands at 630, 648
  and 689 nm. Pooled peaks are 1.53, 1.39 and 1.70; per float, 1.65, 1.59
  and 2.07. These coincide with the O₂-γ, H₂O and O₂-B absorption bands.
  This is not yet checked against the OCI gas tables or against airmass
  (Q12).
- **Learned:** 54 Rrs values in the sample are exactly 0, all of them genuine
  quantized red values (2e-6 sr⁻¹ steps). Per-float ratios now use NaN
  medians, treating non-positive denominators as missing.

### 2026-12-14 (Scan figures: reply to Q12, new absorption-band prompt)

Added prompt 3, the gas-band figure `figs/fig_red_scan_gas.png`, to
Prompts/Scan figures, and replied in Q&A/Scan figures 3. The geometry prompt
is now #4 (figure 4) and the float 3902641 prompt is #5 (figure 5). No code
or figure was made. Model: Opus 5.5.

- **Read:** `$OS_COLOR/ocssw/share/oci/oci_gas_transmittance_v4.3.nc`, the
  `gas_transmittance_file` of the OCI defaults. It holds O₂ transmittance
  (wavelength × air-mass factor), H₂O transmittance (6 models × wavelength
  × air-mass factor × column), O₄ transmittance, and `k_oz`, `k_no2`.
- **Found:** at an air-mass factor of 2.5 (H₂O: MidLatSummer, 2 cm), the
  deepest absorption is at 629.9 nm (O₂-γ, T 0.973), 648.4 nm (H₂O, 0.945),
  688.1 nm (O₂-B, 0.809), 694.4 nm (H₂O, 0.902) and 577.9 nm (O₄, 0.993).
  These match the narrow features of the figure 2 ratio at 630, 648, 689
  and 690–699 nm, and the small bump near 578 nm.
- **Design choices:** the band index is in absolute Rrs, measured against a
  continuum interpolated across the band. The air-mass factor is
  1/cosθs + 1/cosθv. No water-vapour column per matchup (not in `pab.db`).

### 2026-12-14 (Scan figures prompt 3: gas bands against air mass, figure 3)

Added figure 3 to `papers/bbp/Analysis/py/fig_red_scan.py`
(`figs/fig_red_scan_gas.png`). The table gains an `airmass` column. Results
and Q13–Q14 are in Q&A/Scan figures 4. Model: Opus 5.5.

- **Method:**
  - Gas table `$OS_COLOR/ocssw/share/oci/oci_gas_transmittance_v4.3.nc`
    (read-only), evaluated at the median M = 2.55; H₂O from MidLatSummer at
    2 cm; O₃ at 0.3 atm-cm with `k_oz` per atm-cm (inferred).
  - Band windows where the band's gas has 1 − T > 1 %; continuum where O₂,
    H₂O and O₄ each have 1 − T < 0.5 % (O₃ excluded), within 10 nm.
  - O₂-B has a continuum on the low side only, widened to 25 nm.
  - D = band mean minus a straight-line continuum, in sr⁻¹. Binned medians
    over M bins 2.0–3.5 with a bootstrap; Spearman ρ per zone.
- **Found:** O₂-γ and O₂-B band depths fall with M in every zone (ρ −0.34 to
  −0.62) and change sign near M ≈ 2.3–2.5. They run from about +2 to +3e-5
  at M ≈ 2.1 to −2 to −7e-5 at M ≈ 3.2.
- **Found:** the mid-swath zone has a lower M (median 2.32 against 2.76 at
  the edges). This accounts for much of the O₂ peaks in the mid/low-edge
  ratio. At fixed M the low edge has O₂-γ deeper by 1–2.6e-5.
- **Found:** H₂O shows no monotonic trend with M (water vapour is
  uncontrolled).
- **Found:** the smooth part of the ratio does not follow the O₃ shape in
  the red.
- **Checked:** the continuum method applied to the gas-free BING model
  spectra (from my Prep scratch files) gives a constant offset (−0.1, −0.2
  and about −1.8e-5 for O₂-γ, H₂O and O₂-B) with no M trend. The M
  dependence is in the data.
- **Learned:** `k_oz` has no units attribute; its magnitude implies per
  atm-cm.
- **Learned:** `o4_transmittance` has no air-mass dimension.
- **Learned:** the L2 band centres equal the gas-table centres rounded to
  1 nm.

### 2026-12-14 (Scan figures prompt 4: scan zone against sun–view geometry, figure 4)

Read the answers to Q13 (no more air mass for now) and Q14 (`l2gen` O₂ test
deferred to the atmospheric-correction work). Added figure 4 to
`papers/bbp/Analysis/py/fig_red_scan.py` (`figs/fig_red_scan_geom.png`), with
new functions `geom_analysis`, `geom_report` and `fig_red_scan_geom`.
Results are in Q&A/Scan figures 5. Model: Opus 5.5.

- **Method:** Argo bbp(700) of 3–8e-4 m⁻¹. Binned medians with a bootstrap
  of `ratio` and `rrs_red`/`rrs555` against `back` (10° bins, one line per
  zone), and against θ_s (0–20, 20–30, 30–40, 40–50, ≥ 50°) for the
  mid-swath zone. Bins with n < 20 are skipped.
- **Found:** the zones barely overlap in `back`. The mid-swath zone has a
  median of 18°, the high edge 30° and the low edge 55°.
- **Found:** mid-swath `ratio` falls from 2.28 (`back` < 10°) to about 1.45
  (30–50°). At `back` 30–40° it equals the high-edge value (1.43 against
  1.46). The θ_s dependence in the mid-swath zone (flat to 40°, then 1.71
  and 1.36) follows the rise of `back` with θ_s.
- **Found:** `red/555` does not follow `back` or θ_s. The mid-swath zone
  sits above both edges at every shared `back` (0.17–0.19 against
  0.14–0.17).
- **Learned:** the fitted bbp ratio is organized by `back`; the observed
  red/555 is organized by zone. Possible reasons, not tested: fit tipping
  near anti-solar (C5), and the gas bands inside the red window combined
  with the lower air mass of the mid-swath zone.

### 2026-12-14 (Scan figures prompt 5: viewing-geometry figure)

Created `papers/bbp/py/fig_viewing_geometry.py`, which writes
`figs/fig_viewing_geometry.png`. The four panels are a 3-D sketch of the
angles at one pixel, a sky map of the sensor positions with `back` and
`glint` contours, the median angles against `iy`, and the definitions.
Results are in Q&A/Scan figures 6. No questions to answer from entry 5.
Model: Opus 5.5.

- **Method:** reuses `fig_red_scan` (cached table, `ZONES`, `view_angles`)
  through a `sys.path` entry to `Analysis/py`. Reads the latitude of each
  fitted pixel from `pab.db`, read-only. Southern-hemisphere `dphi` is
  mirrored in the sky map.
- **Learned:** the sign of `dphi` at a given scan edge flips with hemisphere
  (low edge: 441 of 487 northern negative, 192 of 212 southern positive).
  Use |`dphi`|, or mirror the south.
- **Learned:** along the scan the view moves from across the solar plane
  (low edge, |Δφ| ≈ 87°), past the backscatter direction (`iy` 750–850,
  `back` ≈ 15°), to the sun's side (high edge, |Δφ| ≈ 30°, `back` ≈ 34°,
  `glint` ≈ 84°). This explains the low-edge/high-edge asymmetry (C6).
- **Learned:** minimum θ_v is about 22° at `iy` 600–700 (the tilt).

### 2026-12-14 (Scan figures prompt 6: float 3902641, figure 5)

Added figure 5 to `papers/bbp/Analysis/py/fig_red_scan.py`
(`figs/fig_red_3902641.png`), with new functions `float_table` and
`fig_red_float`. Results are in Q&A/Scan figures 7. Model: Opus 5.5.
(This entry and Q&A 7 were rewritten after an accidental overwrite of the
file.)

- **Method:** all 37 matchups of float 3902641 from the cached table (Argo
  bbp(700) 4.1–7.9e-4, all within the 3–8e-4 range). Spectra coloured by
  `back`. `ratio` and Argo bbp against `iy`, with cycles 15, 16, 32, 33,
  40, 41, 43 and 44 labelled.
- **Check:** median `ratio` of 0.99, 0.94, 1.91 and 0.88 by `iy` range
  reproduces exactly.
- **Found:** within this float, `back` correlates with `ratio` (ρ = −0.62),
  red/555 (−0.53) and Rrs(555) (−0.68). The step in `ratio` lies between
  `back` 20° and 30°. Small `back` raises the chance of β tipping to about 0
  but does not decide it (cycles 8, 36 and 44 keep a high β; cycles 10 and
  24 tip at `back` above 30°).
- **Checked:** the Argo bbp(700) values of the four day-apart pairs differ
  by 0.3–4.9 %.
- **Noted:** cycle 17 (`back` 31.5°) has depressed blue Rrs (2.3e-3 at
  400 nm), likely an atmospheric-correction residual.

### 2026-12-14 (Scan figures prompt 7: red_scan_report.md)

Wrote `papers/bbp/Analysis/red_scan_report.md`. It covers all six Scan
figures (figures 1–5 and the viewing-geometry figure), the equations
(power-law bbp, R, red/555, the zone ratio, back, glint, M and the band
index D), the findings so far on the elevated bbp ratio and its `iy`
dependence, and the agreed next steps. The figures are linked from
`../figs/`. Model: Opus 5.5.

- **New in the report:** a split of the median ratio by zone into
  amplitude and slope, using bb_nw(λ) = B_nw (600/λ)^β (confirmed in
  `bing/models/bbnw.py`, `bbNWPow`).
  - From the low edge to mid-swath, R rises ×1.67. B_nw/Argo bbp(700)
    accounts for ×1.52 and the slope term (6/7)^β for ×1.13.
  - So most of the excess is in the amplitude, not in the flattening of
    β.
  - The stored bbp700, B_nw and β are separate posterior medians, so
    log R = log(B_nw/Argo) + β log(6/7) holds only to 0.01 dex.
- **Checked:** all figure files exist under `papers/bbp/figs/`. Numbers
  in the report are copied from Q&A/Prep 2 and Q&A/Scan figures 1–7.

### 2026-12-14 (Next steps prompt 1: how to find the origin; discussion only)

Read `Analysis/red_scan_report.md` and wrote Q&A/Next steps 1, with five
questions (Q15–Q19). No module, figure, download or `l2gen` run. Model:
Fable 5.2.

- **Method:** one scratch script on the cached table: the per-float
  mid − low-edge Rrs difference in absolute units (24 floats), at gas-free
  bands. Read `retrieve-or-bust/robust/rt/ztt.py` for the phase-function
  assumptions.
- **Found:** the excess is 5.6e-4 sr⁻¹ at 442 nm, 2.6e-4 at 555 nm, 1.0e-4
  at 620 nm and 5e-5 at 672 nm. It is neither multiplicative nor flat. Its
  index is −4.0 over 413–586 nm, and it falls faster in the red.
- **Found:** converted with Rrs ≈ 0.05 bb/a and rough clear-water
  absorption, the excess equals a flat Δbb of about 3–6e-4 m⁻¹, the size of
  Argo bbp. The λ⁻⁴ and flat-bb readings are degenerate in the blue–green.
- **Learned:** BING's normalized geometry is ψ = 180° in the water. ZTT
  takes β̃p(ψ) from Sullivan & Twardowski (2009), measured to 170° (0.146)
  and extrapolated to 0.153 at 180°.
- **Learned:** the zones view in-water ψ of about 139° (low edge), 158°
  (high edge) and 167–175° (mid-swath near anti-solar). Hand calculation,
  approximate.
- **Proposed:** test whether the Rrs excess scales with Argo bbp (separates
  an in-water origin from an atmospheric one), then the excess against ψ
  with the applied Morel f/Q factor, a literature check, the box time
  series and `l2gen` switches.
- **Not verified:** the lidar βp(180°)/bbp factor quoted from memory in
  hypothesis A.
- **Open:** Q15–Q19.

### 2026-12-14 (Next steps prompt 2: the excess is an additive Rrs offset; discussion only)

Read the answers to Q15–Q19 and wrote Q&A/Next steps 2 with four more
questions (Q20–Q23). No module, figure or download. A sub-agent literature
search (Q18) was started in the background. Model: Fable 5.2.

- **Decisions recorded:** steps 1–2 before the box time series and `l2gen`;
  all Argo bbp values for step 1; literature search approved; new doc
  undecided.
- **Traced (Q16):** all 15,971 v2.1 fits use `rt_backend = robust_hybrid`
  and `geom_mode = normalized`, i.e. (0, 0, 0), which is ψ = 180° in the
  water. `P_bb_sullivan` evaluates the Sullivan & Twardowski polynomial 10°
  past its last measured angle to get 0.153 sr⁻¹; the parameter is
  `beta_tilde_pi` in `P_bb_from_phase`.
- **Found (preliminary, scratch):** near (`back` < 20°) minus far (> 40°)
  Rrs does not scale with Argo bbp. The red-continuum excess is 4–6e-5
  sr⁻¹ while bbp rises four-fold; per float (34), ρ = 0.07 (red) and 0.27
  (555 nm).
- **Found:** R near backscatter follows 1 + Δbb/bbp with Δbb ≈ 4e-4 m⁻¹
  (2.25 at bbp 4e-4, 1.11 at 2.3e-3). At bbp > 1.6e-3 PACE and Argo agree
  (R 1.11 near, 0.93 far).
- **Found:** at fixed scan zone the mid − low-edge offset shrinks with
  `back`: Rrs(555) 24–27e-5 at `back` 13–17°, 12e-5 at 36°; red continuum
  8e-5 to 2e-5. So it follows geometry, not `iy`.
- **Learned:** the bbp ratio is a sample-dependent way to describe an
  additive offset; the report's R statistics apply to Argo bbp of 3–8e-4.
- **Proposed:** figures of the two tests; the offset against `back` scaled
  by Rayleigh reflectance and compared with the Rayleigh degree of
  polarization; `aot_865` and `angstrom` per matchup; `l2gen` with
  `pol_opt = 0` and `brdf_opt = 0` ahead of the box time series.
- **Not verified:** the Rayleigh reflectances used for the "1–2 % of
  Rayleigh" estimate (from memory).
- **Open:** Q20–Q23; literature results pending.

### 2026-12-14 (Next steps: literature search results)

Wrote Q&A/Next steps 3 from the sub-agent's literature search, with one more
question (Q24). I verified the PACE V3 release-note quotes against the text
the sub-agent saved; the other sources are as it reported them. Model:
Fable 5.2.

- **Found (verified):** V3.1 changed the humidity source for aerosol-model
  selection to "reduce special artifacts in the Rrs retrievals near the
  backscattering direction (170-180deg scattering angle)". V3.2 fixed the
  across-scan geometry of the polarization correction ("very small impact")
  and the relative azimuth in the BRDF correction ("significant
  improvement").
- **Found (sub-agent):** OCI prelaunch polarization sensitivity is below
  0.6 %, usually 0.1–0.2 % (McIntire et al. 2024). That is too small for
  an offset of 1–2 % of the Rayleigh radiance.
- **Found (sub-agent):** no direct VSF measurement between 170° and 180°.
  Lidar studies use β(180°)/bbp of 0.16 or 0.32; CALIOP calibrated against
  Argo gives 0.29–0.41.
- **Learned:** our near-backscatter ratio of 1.11 at high bbp limits any
  particulate backscatter peak to within a few degrees of 180°.
- **Not found:** any published scan-angle or scattering-angle split of OCI
  Rrs validation, or of satellite-against-Argo bbp.
- **Sources:**
  - PACE V3 release notes:
    `https://oceandata.sci.gsfc.nasa.gov/files/reprocessing/PACE_OCI_V3_Release_Notes.pdf`
  - McIntire et al. 2024: doi:10.3390/rs16111851
  - Bisson et al. 2021: doi:10.1029/2020GL090909
  - Sullivan & Twardowski 2009: doi:10.1364/AO.48.006811
  - Twardowski & Tonizzo 2018: doi:10.3390/app8122684
  - Sun et al. 2023: doi:10.3389/fmars.2023.1181268
  - Xiong et al. 2017: doi:10.1364/AO.56.006881
- **Proposed:** aerosol switches first in `l2gen`, `pol_opt = 0` second;
  `aot_865` and `angstrom` against `back` gains priority.
- **Open:** Q20–Q24.

### 2026-12-14 (Next steps prompt 3: created additive_offset.md)

Read the answers to Q20–Q24 and created
`papers/bbp/prompts/additive_offset.md`, modelled on this doc. Nothing was
run. Model: Fable 5.2.

- **Decisions recorded:** frame the work as an additive Rrs offset (Q20);
  read `aot_865` and `angstrom` in the new doc (Q21); `l2gen` ahead of the
  box time series (Q22); amend the report (Q23); aerosol switches first,
  `pol_opt = 0` second (Q24).
- **The new doc holds:** Goals, Context with definitions and a summary of
  what we know, Code, Matchup Sample (all Argo bbp values), eight draft
  prompts (four offset figures including the report amendment, one on
  aerosol products, three on `l2gen`), a Deferred list, and six questions
  in its Q&A/Prep (P1–P6).
- **Work continues there;** this doc is complete apart from any reply to
  its open items.
