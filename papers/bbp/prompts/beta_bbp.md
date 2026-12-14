# Examining beta_bbp and GIOP

## Goals

This prompt doc will be used to examine how the results depend on the power-law
exponent beta_bbp for a set of PAB matchups where the PACE and Argo bbp(700) are discrepant

It will also explore the GIOP fit to the PACE observations.

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Here is a tutorial for processing PACE L1B to L2 data with `l2gen`:
`https://nasa.github.io/oceandata-notebooks/notebooks/oci/oci_ocssw_l2gen.html`

The folder `$OS_COLOR/ocssw` contains the OSSSW code.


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

### beta_bbp

1. I anticipate that there will be a correlation between the fitted power-law
exponent for the backscattering slope and the offset between our BING fits to PACE
and the Argo results.  Let us explore this by creating related figures.
For the first one, let us create a scatter plot of the difference between the PACE and Argo bbp(700) values as a function of the fitted power-law exponent for the backscattering slope.
Define the difference as `delta_bbp = (PACE_bbp(700) - Argo_bbp(700))/Argo_bbp(700)`.
Before creating the figure, discuss it with me in the `Q&A/beta_bbp` section below.
Use Opus 5.5.  Log your work.

2. I have responded to your first round of questions.  Read those and discuss
further with me in the `Q&A/beta_bbp` section below.
Use Opus 5.5.  Log your work.

3. We are ready to create the figures.  Put the code in a new module named `python/PAB/papers/bbp/Analysis/py/fig_beta_bbp.py` and generate the figures in the `figs/` folder.
Name the 2 figures: `fig_beta_delta_bbp.png` and `figs/fig_beta_delta_bbp600.png`. 
Use Opus 5.5.  Log your work.

### Red excess?

1. Let us now explore what is driving the fits with very low beta_bbp.  One suggestion is
the degree of red excess in the PACE observations.  Let us create a scatter plot comparing
the red excess at 620-700nm against the beta_bbp.  Before creating the figure, discuss it with me in the `Q&A/Red excess?` section below.
Note that we will use the sample now defined in the `Matchup Sample` section above.
Use Opus 5.5.  Log your work.

2. I have responded to your first round of questions.  Read those and discuss
further with me in the `Q&A/Red excess?` section below.
Use Opus 5.5.  Log your work.

3. We are ready to create the figure.  Put the code in a new module named `python/PAB/papers/bbp/Analysis/py/fig_red_excess.py` and generate the figure in the `figs/` folder.
Name the figure: `fig_red_excess_beta.png`.
Use Opus 5.5.  Log your work.

4. Thanks for the figure.  Please swap the x and y axes.  
Update the figure and overwrite the original.
Use Opus 5.5.  Log your work.

## Q&A

### Red excess?

#### 1. How to measure the red excess, and a first look (2026-12-13)

No module or figure yet. To give the discussion numbers, I ran a scratch
script over the **Matchup Sample**: v2.1, |Δt| ≤ 3 h, Δx < 3 km, unflagged,
float 5907147 dropped. That leaves **2,757 matchups from 579 floats**.
`pab.db` and the chains were only read.

**What "red excess" can mean.** `pab.db` stores no spectra. The observed
`Rrs` and σ are in each fit's chain NPZ file, and the model `Rrs` must be
rebuilt from the posterior. That takes about 0.03 s per fit (80 s for the
whole sample, using 200 posterior samples each). Two kinds of metric are
possible:

- **(A) Fit residual over 620–700 nm** (57 bands). The observation minus the
  posterior-median BING model, in one of three units: mean residual/σ
  (`z_red`), fractional `Σ(obs − model)/Σ model` (`f_red`), or sr⁻¹
  (`abs_red`).
  - *For:* it is what the fit could not absorb.
  - *Against:* it is partly circular. A low β is the fit already bending
    towards the red, so this measures only what is left over.
- **(B) Data only, no model.** The red level relative to the green,
  `r_red = mean Rrs(620–700) / Rrs(555)`. Because red/green also rises with
  water colour, I take its anomaly: log10 `r_red` minus the median log10
  `r_red` in its quintile of `Rrs(555)/Rrs(490)` (`rr_anom`).
  - *For:* it does not depend on BING.
  - *Against:* the colour correction is crude.

**First results (full sample):**

| metric | ρ with β | ρ with delta_bbp |
|---|---|---|
| `z_red` (residual / σ) | **−0.85** | +0.66 |
| `abs_red` (sr⁻¹) | −0.82 | +0.61 |
| `f_red` (fractional) | −0.68 | +0.50 |
| `r_red` (data, red/green) | −0.76 | +0.43 |
| `rr_anom` (data, colour-corrected) | **−0.75** | +0.52 |
| `z_bg` (residual/σ, 400–600 nm) | +0.65 | −0.46 |

| β | median `z_red` | median `f_red` | median `rr_anom` (dex) |
|---|---|---|---|
| 0–0.1 | +1.04 | +42 % | +0.11 |
| 0.1–0.2 | +0.66 | +28 % | +0.04 |
| 0.2–0.5 | +0.45 | +23 % | 0.00 |
| 0.5–1 | +0.32 | +18 % | −0.04 |
| 1–2 | +0.08 | +3 % | −0.12 |

What this suggests:

- **Your suggestion holds, and not only through circularity.** The
  model-free anomaly gives ρ = −0.75 with β, nearly as strong as the
  residual. The ordinary water-colour ratio `Rrs(555)/Rrs(490)` barely
  correlates with β (ρ = −0.16), so low β is not simply greener water.
- **The fit cannot absorb the red excess even at low β.** All 546 fits with
  β < 0.1 still have a positive red residual, with a median of +1.0σ and
  +42 %. With β at its floor, the fit pays in the blue-green instead: `z_bg`
  turns negative as `z_red` grows.
- **A red excess is common.** 87 % of the whole sample has a positive red
  residual (median +0.42σ, about 4e-5 sr⁻¹), and 13 % exceed +1σ.
- **The red signal is weak.** The mean S/N over 620–700 nm has a median of
  2.6, and 13 spectra have a negative mean red `Rrs`.

**Proposed figure** (`papers/bbp/Analysis/py/fig_red_excess.py`, writing
`papers/bbp/figs/fig_red_excess_beta.png`):

- A plain scatter, matching `fig_beta_bbp.py`. x = β (0–2).
- y = the red-excess metric (Q1).
- Colour = delta_bbp, on the same log10(PACE/Argo) scale as before, so one
  panel links all three quantities.
- Spearman ρ and n in a corner. Same sample and `main(flg)` pattern.

**Questions:**

- Q1. Which metric on the y axis? I recommend the residual in σ units
  (`z_red`): it is the tightest, and it is directly about the fit. The
  alternative is the model-free `rr_anom`, which answers the circularity
  objection. Or two panels, one of each?
>A. Yes, we want to show `z_red`
- Q2. Window: you said 620–700 nm. Should the O₂-B band (~686–695 nm) stay
  in? Earlier single-matchup work saw a dip there that may be a
  gas-correction residual.
>A. Ok, let's avoid the O₂-B band.  Use 620-680nm.
- Q3. Colour: delta_bbp as I propose, or Argo bbp(700) as in the β figures?
>A. Let's use delta_bbp.
- Q4. The Matchup Sample still holds 27 collapsed fits (PACE bbp(700)
  < 1e-5 m⁻¹, β ≈ 1 mid-prior; Q11 in `beta_bbp`). Drop them here?
>A. Yes, drop them here

#### 2. The figure after your answers (2026-12-13)

Still no module or figure; that is prompt 3. I reran the scratch measurement
with your choices so the spec rests on the real numbers. pab.db and the chains
were only read.

**Applied:**

- y = `z_red`, the mean of (obs − model)/σ over **620–680 nm** (41 bands; the
  O₂-B band is out).
- Colour = delta_bbp.
- The 27 collapsed fits (PACE bbp(700) < 1e-5 m⁻¹) are dropped.
- Sample: **2,730 matchups**. The model is the median over 200 posterior
  samples of the stored v2.1 fit.

**What the narrower window changes:** almost nothing, and in the expected
direction.

- ρ(β, `z_red`) = **−0.89** (−0.85 with 620–700 nm).
- ρ(delta_bbp, `z_red`) = +0.70.
- The binned medians rise slightly: `z_red` = +1.09 at β < 0.1, +0.73 at
  0.1–0.2, +0.52 at 0.2–0.5, +0.39 at 0.5–1 and +0.15 at 1–2.
- All 546 fits with β < 0.1 still have `z_red` > 0. Across the sample, 90 %
  have `z_red` > 0 and 14 % exceed +1.

**A new point for the colour coding.** Within narrow β ranges, `z_red` still
tracks delta_bbp: ρ = +0.49 for β < 0.2 and +0.53 for β > 1. So the red excess
carries information about the PACE/Argo offset beyond what β alone carries.
The colour should show this as a vertical gradient at fixed β.

**Spec for prompt 3** (`papers/bbp/Analysis/py/fig_red_excess.py` →
`papers/bbp/figs/fig_red_excess_beta.png`):

- Plain scatter, x = β (0–2), y = `z_red`. A dashed line at `z_red` = 0.
  Spearman ρ and n in a corner.
- Colour = log10(PACE/Argo), labelled in delta_bbp as in the β figures,
  clipped to −1 to +1 (delta_bbp −0.9 to +9). That range holds 98 % of the
  points. I propose a **diverging map centred on 0** (`RdBu_r`: red = PACE
  high, blue = PACE low) rather than `viridis`, because the sign of the offset
  is what matters.
- y limits −1.5 to +3: `z_red` spans −2.8 to +3.7, and the 0.5–99.5 %
  range is −0.9 to +2.4. Points outside are drawn as edge triangles, as in
  the β figures.
- The sample comes from `fig_beta_bbp.load_sample()`, plus the 5907147 and
  collapsed-fit cuts. `z_red` is computed per fit from the chain NPZ files
  (about 80 s for the sample) and cached to a CSV next to the figure
  (`figs/` or the scratch folder; see Q7), so a restyle does not recompute.
- `main(flg)` as in `fig_argo.py`.

**Caveats to keep in mind:**

- The model is the v2.1 fit over 400–700 nm, so it was shaped by the
  680–700 nm bands that the window now excludes. The residual over
  620–680 nm is what that fit leaves there, not what a fit without the O₂-B
  band would leave.
- The red S/N is low (median 2.7 per band), so `z_red` ≈ +1 is a coherent
  offset over about 40 bands, not single-band noise. An uncorrelated
  per-band error would leave the mean at about ±0.16.

**Questions:**

- Q5. Colour map: diverging `RdBu_r` centred on delta_bbp = 0, or `viridis`
  as before?
>A. Yes, diverging `RdBu_r` centred on delta_bbp = 0
- Q6. Y limits −1.5 to +3 with edge triangles for the ~1 % beyond them?
>A.  That should work well
- Q7. Should the per-matchup table (β, `z_red`, delta_bbp, Argo bbp) be saved?
  Options: a CSV under `$PAB_DATA_DIR/scrutinize/`, which keeps data out of
  the repo and is my recommendation; one in `papers/bbp/figs/`; or not saved.
>A. Ok, let's save it in `$PAB_DATA_DIR/scrutinize/` and reuse it if it is exists
- Q8. Should the two Matchup Sample cuts (float 5907147, collapsed fits) move
  into a shared loader, so that `fig_beta_bbp.py` uses them too? Its figures
  were made before the cuts were defined.
>A. Yes, eventually I will define a gold sample that will be used for all figures
  like these.

#### 3. The red-excess figure (2026-12-13)

Module: `papers/bbp/Analysis/py/fig_red_excess.py`. Figure:
`papers/bbp/figs/fig_red_excess_beta.png`. Run it as
`python papers/bbp/Analysis/py/fig_red_excess.py`.

**As built, following your answers:**

- Plain scatter of `z_red` (620–680 nm) against β, colour = delta_bbp.
- `RdBu_r` centred on delta_bbp = 0, on a log10(PACE/Argo) scale clipped
  to −0.9 … +9. The colour bar is labelled in delta_bbp.
- y from −1.5 to +3, with edge triangles for the 9 points beyond.
- Sample: 2,730 matchups, i.e. the Matchup Sample less the 27 collapsed fits.

**The per-matchup table is cached.** It is
`$PAB_DATA_DIR/scrutinize/red_excess_v2.1_620-680.csv`, with columns `wmo,
cycle, matchup_id, beta, bbp700, bbp_argo, delta_bbp, z_red`.

- The first run builds it in about 80 s. Later runs reuse it (tested), and
  `build_table(recompute=True)` rebuilds it.
- The window and version are part of the file name, so changing either
  writes a new table rather than reusing a stale one.
- The model `Rrs` is the median of 200 posterior samples, drawn with a
  fixed seed.

**Code choices:**

- The sample comes from `fig_beta_bbp.load_sample()`, imported from the
  sibling module, plus the two extra cuts (float 5907147, PACE bbp(700)
  < 1e-5 m⁻¹).
- Per Q8, I have not changed `fig_beta_bbp.py`. The cuts live in
  `fig_red_excess.load_sample()` until your gold sample exists.
- The forward model is rebuilt the same way as in
  `pab.plotting.fit_fig.reconstruct_posterior`. The ~15 lines are copied
  rather than imported from `papers/bbp/py/explore_cdom.py`, to avoid a
  cross-folder import.

**What the figure shows:**

- **A steep rise at the β floor.** The median `z_red` is +1.45 for
  β < 0.05 (218 fits) and +0.95 for 0.05–0.1. It then declines slowly: +0.72
  (0.1–0.2), +0.52 (0.2–0.5), +0.39 (0.5–1), +0.27 (1–1.5), +0.12 (1.5–1.8),
  and −0.15 at 1.8–2. ρ = −0.89.
  - The shape is what a prior wall produces. Once β reaches 0 the model
    cannot flatten any further, so the remaining red excess appears as
    residual.
  - Above the wall, the fit absorbs most of it by lowering β.
- **The colour sorts by height at fixed β, as expected.** The low-β branch is
  almost all red (PACE high). From β ≈ 0.5 upward the points above the
  median are pinkish and those below are blue.
- **The high-β end turns negative.** At β > 1.8 the model is above the data
  in the red, and those points are blue (PACE low). This is the mirror case:
  a red deficit pushed β to its upper wall.
- **The dark-blue points scattered at β ≈ 0.5–1.7** are the 55 matchups with
  delta_bbp < −0.9. 39 of them have Argo bbp(700) > 1e-2 m⁻¹, so they are
  probably Argo-side outliers, as in the β figures.

**Concerns and questions:**

- C1. Both prior walls of β are populated, and each carries a residual of
  matching sign. For the low wall, a wider prior (β < 0) would let the fit
  absorb more red, but it would make bbp(700) higher still. The red excess
  itself is the thing to explain (atmospheric correction, stray light, or the
  forward model). This plot cannot say which.
- Q9. Next step: a figure of the mean residual spectrum (obs − model)/σ
  against wavelength, stacked in β bins, would show whether the excess is
  flat across 620–680 nm (an additive offset, as an atmospheric-correction
  error would give) or has spectral structure. It can reuse this module's
  forward pass. Shall I propose it?
>A.

### beta_bbp

#### 1. Proposal for the delta_bbp vs β figure (2026-12-13)

No figure or module yet. The numbers below come from `$PAB_DATA_DIR/v2/pab.db`
(read-only), v2.1 BING fits.

**The data in hand**

- β is stored per fit as `BING_ExpBPow_beta`: the posterior median, with
  5–95 % limits. The model is `bbp(λ) = Bnw · (600/λ)^β`, and the stored
  bbp(700) equals `Bnw · (600/700)^β` to 0.2 %.
- 15,189 matchups (824 floats) have a successful v2.1 fit and positive PACE
  and Argo bbp(700). Of these, 3,336 have Δt ≤ 3 h.
- The fitted β spans 0.005–1.996, which matches a prior of about [0, 2].
  Median 0.43; quartiles 0.12 and 1.27. 8 % are below 0.05 and 2.4 % above
  1.9, so both prior edges are populated.
- β is poorly constrained on a single fit: the median 5–95 % width is 0.89.
- delta_bbp: median +0.34, quartiles −0.11 and +1.02. 25 % exceed +1 (a
  factor of 2), 2.7 % exceed +3, and the maximum is +127. The floor is −1
  by definition.

**Your expectation holds, strongly.** Spearman ρ(β, delta_bbp) = −0.69 for
all matchups and −0.68 for Δt ≤ 3 h.

| β | n | median delta_bbp | 16–84 % |
|---|---|---|---|
| 0–0.1 | 3170 | +1.47 | +0.69 to +2.64 |
| 0.1–0.2 | 2271 | +0.76 | +0.22 to +1.52 |
| 0.2–0.4 | 1998 | +0.44 | −0.01 to +1.17 |
| 0.4–0.6 | 1126 | +0.25 | −0.18 to +0.85 |
| 0.6–0.8 | 888 | +0.15 | −0.32 to +0.78 |
| 0.8–1.0 | 868 | −0.04 | −0.86 to +0.55 |
| 1.0–1.5 | 1907 | −0.09 | −0.58 to +0.39 |
| 1.5–2.0 | 2961 | −0.13 | −0.43 to +0.24 |

- Above β ≈ 0.8 PACE and Argo agree in the median. Below 0.2 PACE is high by
  a factor of 1.8–2.5. The fits with β < 0.2 are 36 % of the sample.
- The trend holds in each third of Argo bbp(700) (ρ = −0.80, −0.81, −0.62),
  so it is not driven by water type through Argo bbp. β is uncorrelated with
  Argo bbp (ρ = 0.02).
- β is correlated with χ²_ν (ρ = −0.52): low-β fits have the larger χ²_ν.

**A caution on reading the figure.** Part of the correlation is built in:
bbp(700) = Bnw · (600/700)^β, so for the same Bnw a lower β gives a higher
bbp(700). Going from β = 2 to β = 0 raises bbp(700) by a factor of 1.36 at
fixed Bnw. That cannot produce a factor of 2.5, and the trend is still there
at the pivot: ρ(β, Bnw / Argo bbp(700)) = −0.59. So the low-β fits are high
at 600 nm too, not only extrapolated high to 700 nm. A second panel (or a
later figure) with bbp(600) would separate the two.

**Proposed figure** (`papers/bbp/py/fig_beta_bbp.py`, writing
`papers/bbp/figs/fig_beta_delta_bbp.png`):

- x: β (posterior median), linear, 0 to 2.
- y: delta_bbp. With a tail to +127, a linear axis is unreadable. I propose
  `log10(PACE/Argo)` on the axis, which is `log10(1 + delta_bbp)`, labelled
  with delta_bbp values (−0.5, 0, +1, +3) at the tick positions. The
  alternative is linear delta_bbp clipped to [−1, 5], with the 1 % of points
  outside marked at the edge.
- Points: 15,189 is too many for a plain scatter. I propose a 2-D density
  (hexbin, log counts) with the binned median and 16–84 % band from the table
  above drawn on top, and a horizontal line at delta_bbp = 0.
- Sample: all successful v2.1 matchups, rank-1 pixel, no cut on Δt, cloud or
  χ²_ν. The Spearman ρ and n in the corner.
- The code reuses the `find_examples.load_matchups` query and adds β; the
  `main(flg)` pattern follows `fig_argo.py`.

**Questions:**

- Q1. Plain scatter as you wrote, or the density plus binned median I propose?
  A scatter of 15k points with small, transparent markers is possible but
  hides where most of the points are.
>A.  Plain scatter.  I will cut down the sample so that it will be more readable.
- Q2. Y axis: `log10(PACE/Argo)` labelled in delta_bbp, or linear delta_bbp
  clipped at +5?
>A. Ok, let's try the log10(PACE/Argo) axis, but I may revert back to linear
- Q3. Sample: all 15,189, or Δt ≤ 3 h (3,336) as in the other prompt docs?
  The correlation is the same in both. Should flagged pixels or χ²_ν > 1 be
  dropped?
>A. Restrict to Δt ≤ 3 h and dx < 3 km.  Drop flagged pixels 
- Q4. Should the points be coloured by something? Candidates: χ²_ν, Argo
  bbp(700), latitude or season. This needs a scatter, not a density.
>A. Yes, color by Argo bbp(700).
- Q5. Should the 5–95 % width of β be shown, e.g. as a second panel with only
  the well-constrained fits (width < 0.5)? With a median width of 0.89, many
  β values are close to the prior.
>A. No, do not show the 5–95 % width of β.
- Q6. Do you want the companion panel with bbp(600) (the Pow pivot, `Bnw`)
  in place of bbp(700), to show how much of the trend is the extrapolation?
>A. Yes, we will generate that as a 2nd figure

#### 2. The figure spec after your answers (2026-12-13)

Still no module or figure, as the prompt asks for discussion only. I applied
your cuts to `pab.db` (read-only) to see what the figure will hold.

**The sample**

| cut | matchups |
|---|---|
| successful v2.1, positive PACE and Argo bbp(700) | 15,189 |
| Δt ≤ 3 h | 3,336 |
| and Δx < 3 km | 2,904 (580 floats) |
| and pixel not flagged | 2,904 |

- **The flag cut removes nothing.** Every one of the 159,760 stored pixels
  has `flagged = 0`: the matchup engine keeps only unflagged pixels
  (`pab/matchup/engine.py`). I will keep the cut in the code as a safeguard.
- The correlation survives the cuts: ρ(β, delta_bbp) = −0.68, and
  ρ(β, bbp(600)/Argo bbp(700)) = −0.59.
- The binned medians barely move: delta_bbp = +1.35 at β < 0.1, +0.66 at
  0.1–0.2, −0.13 at 0.8–1.5, −0.21 at 1.5–2.
- Five floats contribute 430 of the 2,904 points (5907147 alone has 147). A
  plain scatter will show their clusters.

**The figure as I now intend it** (`papers/bbp/py/fig_beta_bbp.py`):

- *Figure 1,* `figs/fig_beta_delta_bbp.png`: plain scatter, x = β
  (posterior median, 0–2), y = log10(PACE/Argo) with tick labels in
  delta_bbp (−0.9, −0.5, 0, +1, +3, +9), and a dashed line at
  delta_bbp = 0. Colour = Argo bbp(700) on a log scale, with a colour bar.
  Spearman ρ and n in a corner.
- *Figure 2,* `figs/fig_beta_delta_bbp600.png`: the same, with PACE
  bbp(600) (`Bnw`) in place of PACE bbp(700) on the y axis. Argo is still
  bbp(700), since the float measures only that.
- `main(flg)` as in `fig_argo.py`: `flg = 1` makes figure 1, `flg = 2`
  makes figure 2. The cuts are module constants (`DTIME_MAX = 3`,
  `DX_MAX = 3`) and function arguments.

**Things the cut sample shows that the figure must handle:**

- **The y range.** log10(PACE/Argo) runs from −4.3 to +1.6. The middle 98 %
  is −2.2 to +0.7, but most points sit within −0.5 to +0.7. The low tail
  (PACE 100–10,000 times below Argo) is about 1 % of the points. Most of
  those have very high Argo bbp(700), up to 0.44 m⁻¹, which looks like
  coastal or spiked Argo data rather than open ocean.
- **The colour range.** Argo bbp(700) runs from 5e-5 to 0.44 m⁻¹. Its 5–95 %
  range is 3.7e-4 to 1.3e-2 m⁻¹, with a median of 7.4e-4.

**Questions:**

- Q7. Y limits: show the full range (−4.3 to +1.6), or set the axis to
  about −1 to +1 (delta_bbp −0.9 to +9) and mark the points beyond it with
  arrows at the edge? I recommend −1 to +1; the full range squeezes the
  trend into a fifth of the panel.
>A.  Let's restrict to -1 to +1.
- Q8. Colour scale: log, clipped to 3e-4–1e-2 m⁻¹ (points beyond take the end
  colours), with a perceptual colour map such as `viridis`? Or a fixed
  range you prefer?
>A.  Yes, log and clipped.  Try `viridis` first.
- Q9. Should matchups with very high Argo bbp(700) (say > 1e-2 m⁻¹, about
  5 % of the sample) be cut? They may be coastal water or Argo spikes, and
  they drive most of the low tail. With the colour map they will be visible
  either way.
>A. No need to cut them 
- Q10. Your answer to Q1 said you will cut down the sample. Beyond Δt and Δx,
  do you plan further cuts (e.g. one point per float, or a random subset)? I
  will expose them as arguments if so.
>A. No further cuts.

#### 3. The two figures (2026-12-13)

Module: `papers/bbp/Analysis/py/fig_beta_bbp.py`. Figures:
`papers/bbp/figs/fig_beta_delta_bbp.png` (`main(1)`) and
`papers/bbp/figs/fig_beta_delta_bbp600.png` (`main(2)`). Run as
`python papers/bbp/Analysis/py/fig_beta_bbp.py [1|2]`.

**As built, following your answers:** plain scatter of 2,904 matchups (580
floats; |Δt| ≤ 3 h, Δx < 3 km, unflagged); y = log10(PACE/Argo) from −1 to +1,
labelled in delta_bbp (−0.9 to +9); colour = Argo bbp(700), log, `viridis`,
clipped to 3e-4–1e-2 m⁻¹; points beyond the y limits drawn as triangles at the
edge; Spearman ρ and n in the corner. The module runs its own query (β, Bnw
and bbp(700) in one pass) rather than importing `find_examples.py`.

**What the figures show:**

- **bbp(700):** ρ = −0.68. Below β ≈ 0.2 almost every point is above zero,
  most of them by +1 to +3. Above β ≈ 1 the cloud is centred just below zero.
- **bbp(600):** ρ = −0.59. The low-β excess is nearly unchanged, but the
  high-β points move up to sit around zero. So the extrapolation from 600 to
  700 nm accounts for the slightly negative offset at high β, and not for the
  excess at low β.
- **Colour:** the low-β excess is mostly in dark points, Argo bbp(700) below
  about 1e-3 m⁻¹. Brighter points (higher Argo bbp) sit nearer zero at all β.

**The 191 points beyond the axis** (bbp(700) figure; 185 in the bbp(600) one):

- 2 above +9: float 3901584, cycles 84 and 101, Argo bbp(700) of 5e-5 and
  1.9e-4 m⁻¹, β < 0.06.
- 144 below −0.9 with Argo bbp(700) > 1e-2 m⁻¹ (the yellow row). **105 of
  them are one float, 5907147**, whose median Argo bbp(700) across its 147
  points is 2.3e-2 m⁻¹ while PACE gives 6.9e-4. That float alone carries most
  of the low tail. It looks like an Argo-side problem (spikes or a sensor
  offset), not a PACE one.
- 45 below −0.9 with ordinary Argo bbp(700) (the dark triangles near
  β = 0.9–1.5). These are **collapsed fits**: PACE bbp(700) has a median of
  7e-6 m⁻¹, near the 1e-6 floor of the `Bnw` prior, and β sits in the middle
  of its prior because the data cannot constrain a slope on a near-zero
  amplitude. They come from 41 floats.

**Concerns and questions:**

- C1. The collapsed fits (45 here) are not failures in the `fits.success`
  sense, but their bbp is meaningless. They add a false cluster at β ≈ 1.
  A cut such as `Bnw > 1e-5` would remove them.
- C2. Float 5907147 supplies 147 of the 2,904 points and 105 of the 144
  high-Argo outliers. Worth a look at its profiles before it enters any
  statistic.
- Q11. Should I drop the collapsed fits (e.g. PACE bbp(700) < 1e-5 m⁻¹) from
  the figures, or keep them visible as now?
>A.
- Q12. Should float 5907147 be excluded, or flagged in the figure?
>A.
- Q13. Next figure: the obvious follow-ups are β against the red residual
  (data − model over 600–700 nm) or against χ²_ν, to see whether low β is
  the fit compensating for excess red Rrs. Which would you like?
>A.

## Logs

### 2026-12-13 (beta_bbp prompt 1: delta_bbp vs β, discussion only)

Proposal and six questions in Q&A/beta_bbp 1. pab.db was only read; no
module or figure yet.

- **Data:** `fit_results.quantity = 'BING_ExpBPow_beta'` holds β (median and
  5–95 %) for all 15,971 v2.1 BING fits. Joined to the `find_examples`
  query: 15,189 usable matchups, 3,336 with Δt ≤ 3 h.
- **Found:** Spearman ρ(β, delta_bbp) = −0.69. The median delta_bbp falls from
  +1.47 at β < 0.1 to −0.13 at β 1.5–2. It holds in each Argo-bbp tercile
  (ρ −0.62 to −0.81); β is uncorrelated with Argo bbp. β is correlated with
  χ²_ν (ρ −0.52).
- **Learned:** stored bbp(700) = `Bnw · (600/700)^β` (checked to 0.2 %), so a
  lower β raises bbp(700) by up to 1.36 at fixed Bnw. That is too small to
  explain the trend, and the correlation persists at 600 nm
  (ρ(β, Bnw/Argo) = −0.59).
- **Noticed:** the fitted β spans 0.005–1.996, so the prior is about [0, 2]
  and both edges are populated (8 % < 0.05). The median 5–95 % width of β is
  0.89, so single-fit β is weakly constrained.
- Scratch queries in the session scratchpad (`beta_probe.py`), not in the repo.
### 2026-12-13 (beta_bbp prompt 2: figure spec after the first answers)

Read the user's answers to Q1–Q6 and applied the cuts to pab.db
(read-only); spec and Q7–Q10 are in Q&A/beta_bbp 2. Still no module or
figure, per the prompt.

- **Decisions recorded:** plain scatter; y = log10(PACE/Argo) labelled in
  delta_bbp; Δt ≤ 3 h, Δx < 3 km, unflagged; colour by Argo bbp(700); no
  β-width panel; a second figure with bbp(600) (`Bnw`).
- **Sample:** 15,189 → 3,336 (Δt ≤ 3 h) → 2,904 (Δx < 3 km, 580 floats).
  ρ(β, delta_bbp) = −0.68; ρ(β, Bnw/Argo) = −0.59.
- **Learned:** `matchup_pixels.flagged` is 0 for all 159,760 pixels; the
  engine stores only unflagged pixels, so the flag cut is a no-op.
- **Noticed:** log10(PACE/Argo) spans −4.3 to +1.6; the low tail comes from
  Argo bbp(700) up to 0.44 m⁻¹. Five floats supply 430 points.
- **Open:** y limits, colour range, a cut on very high Argo bbp, and any
  further thinning of the sample (Q7–Q10).

### 2026-12-13 (beta_bbp prompt 3: the two β figures)

Wrote `papers/bbp/Analysis/py/fig_beta_bbp.py` and made
`papers/bbp/figs/fig_beta_delta_bbp.png` and
`papers/bbp/figs/fig_beta_delta_bbp600.png`. pab.db was only read. Discussion
in Q&A/beta_bbp 3.

- **Built:** `load_sample()` (one query pivoting `BING_ExpBPow_bbp700`,
  `_Bnw` and `_beta` per v2.1 fit, then the |Δt| ≤ 3 h, Δx < 3 km and
  unflagged cuts) and `fig_beta_delta(wave)` with `wave` = 700 or 600.
  `main(flg)` follows `fig_argo.py`.
- **Sample:** 15,189 → 3,336 → 2,904 matchups, 580 floats. ρ = −0.68 (700)
  and −0.59 (600).
- **Learned:** using bbp(600) lifts the high-β points to about zero but
  leaves the low-β excess, so the extrapolation explains the mild negative
  offset at high β, not the excess at low β.
- **Learned:** of the 191 points beyond the axis, 105 are float 5907147
  (Argo bbp(700) median 2.3e-2 m⁻¹, against 6.9e-4 from PACE), and 45 are
  collapsed fits (PACE bbp(700) median 7e-6 m⁻¹, β ≈ 1 sitting mid-prior).
- **Open:** whether to cut collapsed fits or float 5907147, and the next
  figure (Q11–Q13).

### 2026-12-13 (Red excess? prompt 1: red-excess metrics vs β, discussion only)

Discussion and four questions are in Q&A/Red excess? 1. No module or figure
yet. pab.db and the chains were only read.

- **Sample:** the Matchup Sample section (|Δt| ≤ 3 h, Δx < 3 km, unflagged,
  without float 5907147) gives 2,757 matchups from 579 floats. 27 of them
  are collapsed fits.
- **Method (scratch script `red_probe.py` in the session scratchpad):**
  observed `Rrs` and σ from each chain NPZ; model `Rrs` rebuilt from 200
  posterior samples with `explore_cdom._forward`. The whole sample takes
  80 s. Metrics over the 57 bands from 620 to 700 nm: residual/σ (`z_red`),
  fractional and absolute residual, and a model-free red/green ratio with a
  water-colour correction (`rr_anom`).
- **Found:** ρ(β, `z_red`) = −0.85 and ρ(β, `rr_anom`) = −0.75.
  ρ(β, Rrs(555)/Rrs(490)) = −0.16. Every fit with β < 0.1 (546 of them)
  keeps a positive red residual, with a median of +1.0σ (+42 %). 87 % of the
  sample has a positive red residual.
- **Learned:** pab.db stores no spectra, so any red metric needs the chain
  NPZ files and a forward pass. That costs about 0.03 s per fit, so the
  whole sample is cheap.
- **Open:** which metric to plot, whether to keep the O₂-B band in the
  window, what to colour by, and whether to drop the collapsed fits.

### 2026-12-13 (Red excess? prompt 2: figure spec after the first answers)

Read the answers to Q1–Q4 and reran the scratch measurement with them
(`red_probe680.py`, session scratchpad). The spec and Q5–Q8 are in
Q&A/Red excess? 2. No module or figure yet; pab.db and the chains were only
read.

- **Decisions recorded:** y = `z_red`; window 620–680 nm (O₂-B band out);
  colour = delta_bbp; collapsed fits dropped.
- **Sample:** 2,730 matchups (Matchup Sample, without the 27 collapsed fits).
- **Found:** ρ(β, `z_red`) = −0.89 and ρ(delta_bbp, `z_red`) = +0.70. All
  546 fits with β < 0.1 have `z_red` > 0 (median +1.09). Within β < 0.2 and
  within β > 1, ρ(`z_red`, delta_bbp) is about +0.5, so the red excess tracks
  the offset beyond β.
- **Proposed:** a diverging colour map for delta_bbp, y limits −1.5 to +3,
  and a cached per-matchup CSV.
- **Open:** colour map, y limits, where the table goes, and whether to share
  the sample cuts with `fig_beta_bbp.py` (Q5–Q8).

### 2026-12-13 (Red excess? prompt 3: the red-excess figure)

Wrote `papers/bbp/Analysis/py/fig_red_excess.py` and made
`papers/bbp/figs/fig_red_excess_beta.png`. Cached the table to
`$PAB_DATA_DIR/scrutinize/red_excess_v2.1_620-680.csv`, the only file written
under `$PAB_DATA_DIR`. pab.db and the chains were only read. Discussion is in
Q&A/Red excess? 3.

- **Built:** `load_sample()` (`fig_beta_bbp.load_sample` without float
  5907147 and without PACE bbp(700) < 1e-5), `_model_rrs()` (forward pass of
  200 posterior samples, seed 1), `red_excess()` (mean residual/σ over
  620–680 nm), `build_table()` (cached CSV, reused if present) and
  `fig_red_excess_beta()`. `main(flg)` follows `fig_argo.py`.
- **Run:** 2,730 fits in 84 s; no NaN `z_red`. A second run reused the cache.
- **Found:** ρ(β, `z_red`) = −0.89. Median `z_red` is +1.45 at β < 0.05,
  falling to −0.15 at β 1.8–2.
- **Learned:** the steep rise below β ≈ 0.1 is the prior wall, and the
  negative residual above β ≈ 1.8 is its mirror at the upper wall (PACE low).
  At fixed β the colour (delta_bbp) sorts with `z_red`.
- **Not changed:** `fig_beta_bbp.py` keeps its original sample, per Q8 (a
  gold sample is to come).
- **Open:** Q9, a stacked residual spectrum by β bin.

### 2026-12-13 (Red excess? prompt 4: axes swapped)

Swapped the axes of `papers/bbp/figs/fig_red_excess_beta.png` and overwrote
it: `z_red` is now on x (−1.5 to +3) and β on y (0 to 2).

- **Code:** in `papers/bbp/Analysis/py/fig_red_excess.py` the limits are
  renamed `ZLIM` (for `z_red`) and `BETA_LIM` (for β). The zero line is now
  vertical, and the edge markers for the 9 out-of-range points are `<` and
  `>`. The module docstring and the function docstring are updated.
- **Run:** the figure was rebuilt from the cached table
  (`$PAB_DATA_DIR/scrutinize/red_excess_v2.1_620-680.csv`); nothing was
  recomputed. Sample, colours and ρ = −0.89 are unchanged.
- **Noticed:** the 2 points with `z_red` > 3 sit at β ≈ 0. Their `>`
  triangles fall among the dense points in the lower-right corner, so they
  are hard to see. The 7 `<` triangles at the left are clear.
