# Scrutinize PACE Atmospheric Corrections

## Goals

This prompt doc will be used to scrutinize the atmospheric corrections 
for a set of PAB matchups where the PACE and Argo bbp(700) are discrepant

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Here is a tutorial for processing PACE L1B to L2 data with `l2gen`:
`https://nasa.github.io/oceandata-notebooks/notebooks/oci/oci_ocssw_l2gen.html`

The folder `$OS_COLOR/ocssw` contains the OSSSW code.

See the `scrutinize.md` prompt file for a bit of initial exploration on the
atmospheric corrections.

## Code

- Use Python
- Use matplotlib and/or seaborn
- Have a main() function in the script that calls the other functions.
- Put imports at the top of the script.
- Document the code using docstrings and inline comments.
- Reuse existing code where possible.
- Follow the approach in `talks/AWOC2026/fig_argo.py` for how to call the function from main.
- Have any figures generted be placed in the `figs/` folder.

If you need to run python, use the `ocean14` conda environment.

## Prompts

### One matchup

1. We are going to examine the atmospheric corrections for a set of matchups where the PACE and Argo bbp(700) are discrepant.  First, let us select a single matchup to begin our work.
Based on inspection of the PACE L1B data, and the Argo bbp(700) data, I have selected the matchup with the following information: `wmo = 1902602` and `cycle = 95`.
Please examine this yourself and provide input on its selection.
Discuss it with me in the `Q&A/One matchup` section below.
Use Opus 5.5.  Log your work.

## Q&A

### One matchup

#### 1. Is 1902602 / 95 a good first case? (2026-12-13)

Everything below was measured from `$PAB_DATA_DIR/v2/pab.db` (read-only), the
v2.1 chains NPZ and the Argo profile fetched again from the GDAC. **The L1B of
this matchup is not on this disk** (no `scrutinize/1902602_95/`, no
`$PAB_DATA_DIR/L1B/` cache), so I have not seen the scene you inspected.
Nothing was downloaded and `l2gen` was not run.

New figures (made with the existing talk functions, no new module):
`figs/fig_bing_1902602_95.png` (`fig_bing.fig_bing_fit`) and
`figs/fig_argo_1902602_95.png` (`fig_argo.fig_argo_profile`). The map panel in
the Argo figure is wrong: `fig_argo.py` has its extent hard-coded to Honshu.
Use only the profile panel.

**The matchup**

| | |
|---|---|
| date, Argo time | 2024-09-01, 11:26 UTC |
| position | 67.95° N, 4.89° W (Lofoten Basin, Norwegian Sea, ~750 km offshore) |
| granule | `PACE_OCI.20240901T111154.L2.OC_AOP.V3_2.nc` |
| fitted pixel | scan 246, pixel 314 (rank 1), not flagged |
| Δx, Δt | 0.11 km, 0.19 h |
| granule cloud cover | **91.8 %** (96th percentile of the 15,189 v2.1 matchups) |
| geometry at pixel | θ_s = 61.0°, θ_v = 38.6°, Δφ = −72.8° (from L1B V3) |
| pixels | 10 stored within 2.3 km, none flagged, θ_s/θ_v vary by < 0.2°; **only rank 1 is fitted** |

**The discrepancy**

| | bbp(700) (m⁻¹) |
|---|---|
| Argo, mixed-layer mean (MLD 33.4 dbar, 98 points, mode A) | 0.978e-3 ± 0.031e-3 |
| PACE BING v2.1, median (5–95 %) | 1.80e-3 (1.62–1.96e-3) |
| PACE BING v2.0 | 1.56e-3 (1.39–1.73e-3) |
| NASA GIOP, `bbp_442 · (442/700)^S` (S = 1.61) | 0.95e-3 |

- PACE/Argo = **1.84**. That is the 70th percentile of all v2.1 matchups
  (median 1.34) and the 81st among matchups with Argo bbp within ±10 % of
  1e-3 (median 1.20).
- It is rank 21 of `find_examples` with no cloud cut (score 0.087), so it
  sits on page 2 of the "high 1e-3" gallery. With the < 50 % cloud cut it
  drops out.
- **GIOP agrees with Argo** (ratio 0.97) on the same NASA Rrs. The excess
  comes from how BING reads the spectrum, not from the Rrs blue–green level.

**Is the Argo side trustworthy? Yes, as far as I can test.**

- The profile is clean: flat at 0.92–1.0e-3 from 0 to 33 dbar, a sharp drop
  below the MLD to ~0.4e-3 by 60 dbar. Three spikes in the ML (at 0 and
  ~29 dbar, up to 1.7e-3) are removed by the IQR cut; re-computing gives
  0.977e-3 against the stored 0.978e-3. QC in the ML: 86 samples QC 1,
  9 QC 8.
- Neighbouring cycles are steady: cycles 89–98 (2 Aug – 16 Sep) give
  0.85–1.24e-3, all mode A.
- The float is not offset: its 35 v2.1 matchups have median PACE/Argo 1.06
  (1.16 for the 22 with Δt ≤ 3 h; IQR 0.96–1.53). In the spring blooms
  (cycles 72–79, 145–148, 219–221) PACE and Argo agree to within 15 %.
- But the float's late-summer matchups lean high: cycle 93 (1.33), 99 (1.27),
  165 (1.30), 170 (1.53), 177 (1.67). Cycle 95 is the extreme of a seasonal
  pattern, not a one-off.

**The fit**

- χ²_ν = 0.46; no negative Rrs bands; 136 bands, 400–699 nm.
- Residuals by window (obs − model):

| window (nm) | mean resid/σ | mean resid (%) | Rrs/σ |
|---|---|---|---|
| 400–450 | +0.03 | +0.1 | 6.1 |
| 450–500 | +0.22 | +2.5 | 10.7 |
| 500–550 | −0.29 | −2.4 | 11.5 |
| 550–600 | −0.41 | −3.9 | 8.8 |
| 600–650 | **+0.87** | **+37** | 3.3 |
| 650–680 | **+0.95** | **+50** | 2.9 |
| 680–700 | +0.38 | +17 | 2.5 |

- Rrs(699) = 3.0e-4 ± 1.0e-4 sr⁻¹ (S/N 2.9); the model gives 2.0e-4.
- The red excess is a near-flat offset of about **+1.3e-4 sr⁻¹** (≈ +1σ) from
  615 to 685 nm, even with bbp(700) at 1.8e-3. In reflectance that is
  Δρ_w ≈ π · 1.3e-4 ≈ 4e-4.
- There is a dip at ~688–693 nm, then a rise to 699 nm. That is the O₂-B
  band, so it may be a gas-correction residual. That is an atmospheric
  feature in its own right.
- **Two parameters are at their prior floors.** The bbp slope β has median
  0.10 (5–95 %: 0.007–0.43; the minimum sample is 0.0). Sdg has median
  0.0104 (floor 0.010). The fit flattens both spectra to push red Rrs up, and
  bbp(700) is then the blue bbp (1.9e-3) carried flat to 700 nm.

**This is the dominant mode of the bias, not an oddity.** Across v2.1, 30 % of
fits have β ≤ 0.15. Their median PACE/Argo is **2.27**, against 1.09 for
β > 0.15. Near Argo bbp = 1e-3 the medians are 1.90 and 0.96. Your earlier
cases follow the same pattern: 5906209/224 (β = 0.13, GIOP/Argo 1.17),
1902605/231 (0.09, 1.08), 5906303/162 (0.11, 1.29) and 5907088/41 (0.015, 1.13).

**Suitability for an atmospheric-correction test**

*For:*

- The geometry is as good as an in-situ match gets: Δx 0.1 km, Δt 12 min.
- The Argo value is clean, and the float is otherwise unbiased.
- Open, deep Case-1 water far from land, so no adjacency from land.
- Glint should be negligible. The angle from the specular direction is
  ≈ 57° or ≈ 78°, depending on the azimuth convention.
- The signature an AC error would leave (a red Rrs offset of ~1e-4 sr⁻¹ plus
  an O₂-B artefact) is exactly what drives bbp(700) here. An `l2gen`
  perturbation (aerosol model and NIR/SWIR band choice, gas correction) that
  shifts ρ_w(600–700) by a few × 1e-4 should move β and bbp(700) visibly. The
  test is interpretable.

*Against:*

- **The granule is 91.8 % cloud**, more than 5906209/224 (81 %), which we set
  aside for cloud.
- θ_s = 61°, the same high-sun-angle regime (92nd percentile of v2.1), where
  the AC is weakest and plane-parallel assumptions strain.
- Red S/N is only ~3, so the red excess is ~1σ per band. It is coherent
  across ~60 bands but small, and a single-pixel fit cannot separate AC from
  model error (Raman, Chl fluorescence and RT at θ_s = 61° all act in the
  same window).
- The fit uses only one of the 10 stored pixels, so there is no measured
  pixel-to-pixel spread yet.

**Verdict: good, with caveats.** I would keep it, mainly because its bias is
the population's dominant mode (red excess, β at its floor) and the Argo side
is solid. Its weak point is the 92 % cloud cover, which only your L1B
inspection can clear. I could not check it. A cleaner companion is worth
having for a contrast. Among the ones whose L1B is already on disk,
1902605/231 (cloud 38 %, θ_s 48.5°, ratio 1.90, β 0.09, Δt 0.4 h) has the
same signature, but its L1B figure shows cloud wisps a few pixels from the
pixel and land ~60 km south. Lower-cloud candidates with Δt ≤ 1 h,
χ²_ν < 1 and ratio 1.7–2.5 (they need downloads, and their Argo bbp is
0.5–0.7e-3, not 1e-3):

| wmo / cycle | region | cloud % | Argo bbp | ratio | GIOP/Argo | Δt h | χ²_ν | β |
|---|---|---|---|---|---|---|---|---|
| 1902605 / 254 | Ligurian Sea | 20.3 | 5.3e-4 | 2.20 | 1.41 | 0.79 | 0.38 | 0.16 |
| 7902260 / 94 | Ionian Sea | 20.5 | 5.8e-4 | 2.36 | 1.59 | 0.32 | 0.33 | 0.35 |
| 3902641 / 24 | Adriatic | 27.5 | 6.8e-4 | 2.32 | 1.32 | 0.07 | 0.51 | 0.10 |
| 4903847 / 12 | Tyrrhenian | 29.7 | 5.2e-4 | 1.85 | 1.17 | 0.59 | 0.53 | 0.10 |

**Concerns and questions:**

- C1. I could not verify cloud near the pixel. The L1B is not on this
  machine, and the gallery cache `$PAB_DATA_DIR/L1B/` does not exist here.
- C2. The red excess (~1σ) and β at its floor could equally be a
  forward-model problem at θ_s = 61° (v2.1 fits at normalized geometry,
  with Raman and Chl fluorescence on). The AC test should be read against a
  model-side check, or a no-change in bbp from `l2gen` will be ambiguous.
- C3. The float's late-summer matchups all lean high (1.27–1.67). That could
  be a seasonal particle-type effect (the PACE–Argo conversion) rather than
  the atmosphere.
- Q1. What did you see in the L1B: is the pixel in a clear patch, and how far
  is the nearest cloud? Should I download it (1.9 GB) and run
  `plot_L1B.py 1902602 95` with a tight zoom (e.g. 50 km) so the doc records
  it?
>A.
- Q2. Do you want a lower-cloud companion run in parallel (e.g. 3902641/24 or
  7902260/94), so that an AC effect seen in both is less likely to be
  cloud-driven?
>A.
- Q3. Should the AC test target the red (600–700 nm) and the O₂-B band
  explicitly? That means `l2gen` variants that change the aerosol model or
  NIR/SWIR band pair and the gas correction, compared on Rrs(615–685) and
  then on refit β and bbp(700).
>A.
- Q4. Should I first fit the other 9 stored pixels of this matchup (same
  v2.1 setup) to measure the pixel-to-pixel spread in bbp(700), so we know
  what size of `l2gen`-induced change is meaningful?
>A.
- Q5. Should the NASA L2 `l2_flags` for this granule (0.3 GB; stray light,
  cloud, HIGLINT) be checked at the pixel before we commit?
>A.

## Logs

### 2026-12-13 (One matchup prompt 1: assessment of 1902602/95, discussion only)

Assessment in Q&A/One matchup 1. pab.db and the chains were only read. No
module written, no `l2gen` run, no L1B downloaded (it is not on disk).

- **Made:** `figs/fig_bing_1902602_95.png` and `figs/fig_argo_1902602_95.png`
  with the existing `fig_bing_fit` / `fig_argo_profile`. The Argo figure's
  map panel is broken: `fig_argo.MAP_EXTENT` is hard-coded to Honshu.
  Scratch queries are in the session scratchpad, not the repo.
- **Facts:** 2024-09-01, 67.95° N 4.89° W, Δx 0.11 km, Δt 0.19 h, granule
  cloud 91.8 %, θ_s 61.0°, θ_v 38.6°, pixel unflagged; 10 stored pixels,
  only rank 1 fitted.
- **Discrepancy:** Argo 0.978e-3 (MLD 33.4 dbar, 98 points, mode A, clean
  profile) against BING v2.1 1.80e-3 (1.62–1.96e-3); ratio 1.84 (70th
  percentile). NASA GIOP gives 0.95e-3.
- **Argo check:** cycles 89–98 give 0.85–1.24e-3. The float's median
  PACE/Argo is 1.06 over 35 matchups, but its late-summer matchups lean high
  (1.27–1.67).
- **Fit:** χ²_ν 0.46. Red residual +0.9σ (+37–50 %) over 600–680 nm, about
  +1.3e-4 sr⁻¹, with S/N ~3. There is an O₂-B dip at ~690 nm. β (median 0.10)
  and Sdg (0.0104) are at their prior floors.
- **Learned:** β ≤ 0.15 holds for 30 % of v2.1 fits, and those have median
  PACE/Argo 2.27 against 1.09 otherwise. Every scrutinized case so far has
  β ≈ 0.1 or lower and a GIOP/Argo ratio of 0.97–1.3. The bias runs through red Rrs
  and the flattened bbp slope.
- **Verdict:** good with caveats (cloud, θ_s 61°, ~1σ red signal). Suggested
  lower-cloud companions; five questions are open.