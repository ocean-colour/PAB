# bbp from fits that ignore Rrs beyond 600 nm

## Goals

This prompt doc will be used to derive bbp from BING fits restricted to
wavelengths below 600 nm, and to compare the result with BGC-Argo and
with the standard fits over 400–700 nm.

The reason is a suspicion that the Rrs beyond 600 nm often carries a
systematic error that makes it too high. Those bands come from a
separate detector of the OCI instrument. If that is so, the red bands
may be what drives the PACE bbp(700) above the Argo value.

We want to know:

1. Whether the PACE/Argo bbp ratio R falls when the red bands are left
   out, and where: near backscatter, mid-swath, in clear water.
2. What the red Rrs would be if the fit below 600 nm were right, and how
   the observed red Rrs differs from it.
3. How much worse bbp is constrained without the red bands.

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in
retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

The analysis may run on the laptop, on the CA workstation or on Nautilus,
depending on the data and compute needed (see Q&A/Prep B5).

Reports, to read before starting. All are in `papers/bbp/Analysis/`:

- `red_scan_report.md`: the scan dependence of R, the observed spectra
  by scan zone (§4), and the fit model (§1).
- `additive_offset_report.md`: the additive offset near backscatter, R
  against Argo bbp (§2), and the spectrum of the offset (§4).
- `atmospheric_corrections_report.md`: the `l2gen` runs on eight pairs
  (§8 lists R of all 16 cycles).

Prompt docs, in `papers/bbp/prompts/`:

- `beta_bbp.md`, Q&A/"Red excess?" entry 1: the red residual of the
  standard fits and its link to the slope β.
- `scan_angle.md`, `additive_offset.md` and `atmospheric_corrections.md`.
- `scrutinize.md`: notes on the L1B file and the two detectors.

### Definitions

- **Standard fit**: PAB v2.1. BING with the ExpBPow model and the
  `robust_hybrid` forward model at the normalized geometry, over
  400–700 nm (`FitConfig()` in `pab/fit/models.py`).
- **Blue fit**: the same fit with the spectrum cut at 600 nm. This name
  is mine; change it if you prefer another.
- The fit models the non-water backscattering as
  b_bnw(λ) = B_nw (600/λ)^β with 0 ≤ β ≤ 2. So bbp(700) = B_nw (6/7)^β.
- R: PACE bbp(700) / Argo bbp(700).
- `back`: angle between the pixel-to-sensor and pixel-to-sun directions;
  `back` = 0 is exact backscatter. **Near** and **far**: `back` < 20° and
  `back` > 40°.
- `iy`: cross-track pixel, 0–1271. Zones: low edge `iy` < 300, mid-swath
  500–1000, high edge ≥ 1000.
- **Red continuum**: the mean Rrs over the 12 gas-free bands at 618–672 nm
  (`fig_offset.red_continuum`).

### The two detectors and the fitted bands

- **The blue detector of OCI stops at 605.7 nm.** The bands beyond come
  from the red detector (`scrutinize.md`, from the L1B file).
- **The fitted spectrum has 136 bands** over 400–699 nm, with a gap at
  588–613 nm. So 76 bands lie at 400–588 nm and 60 at 613–699 nm.
- **A cut at 600 nm therefore falls in the gap.** It keeps exactly the 76
  bands at or below 588 nm, all from the blue detector.
- **The red bands are weak.** Over the Matchup Sample the median Rrs/σ
  per band is 16.5 below 600 nm and 2.7 above.

### What we know so far

- **The standard fits leave a positive red residual** (`beta_bbp.md`).
  - 87 % of the sample has a positive residual over 620–700 nm, with a
    median of +0.42σ or about 4 × 10⁻⁵ sr⁻¹.
  - The residual correlates with β (ρ = −0.85). Of the fits, 20 % have
    β < 0.1, and all of those still have a positive red residual.
  - With β at its floor the fit pays in the blue-green: the 400–600 nm
    residual turns negative as the red one grows.
- **R is high mid-swath and near backscatter** (`red_scan_report.md`,
  `additive_offset_report.md`). In the oligotrophic subset R is 1.10 at
  the low edge and 1.9–2.0 mid-swath. Near backscatter R follows
  1 + Δbb/bbp with Δbb ≈ 5 × 10⁻⁴ m⁻¹.
- **The Rrs offset near backscatter is not confined to the red**
  (`additive_offset_report.md` §4). Near minus far it is 129, 31, 16 and
  6 × 10⁻⁵ sr⁻¹ at 442, 555, 620 and 672 nm. As a fraction of Rrs it is
  5 % at 442 nm and 26–29 % in the red.
- **In backscatter terms the mid − low offset is flat**: it matches an
  extra bb of 2–3 × 10⁻⁴ m⁻¹ from 413 to 672 nm.
- **R is set mostly by the red end of the fit**
  (`atmospheric_corrections_report.md` §12). This has been stated, not
  tested. A blue fit tests it.

### What the two readings predict

| | if the red detector has its own error | if the offset is one additive term at all wavelengths |
|---|---|---|
| R of the blue fit near backscatter | falls towards 1 | stays high, since a flat extra bb is also present below 600 nm |
| observed red Rrs minus the blue fit's prediction | positive in every zone, and follows the detector (scan pixel, date) more than `back` | positive near backscatter only, and follows `back` |
| R of the blue fit at the low edge | changes little, or falls if the red error is everywhere | changes little |

The two are not exclusive. The red residual of the standard fits is
positive in 87 % of the sample, not only near backscatter.

### What a blue fit loses

- **bbp(700) becomes an extrapolation.** Argo measures bbp at 700 nm. A
  blue fit constrains B_nw and β from 400–588 nm only, so its bbp(700)
  depends on β over a range the data no longer cover.
- **The red is where bbp is best separated from absorption.** There the
  absorption is mostly that of water, which is known. Below 600 nm bbp
  trades against the non-water absorption. The posterior of bbp should
  widen.
- **The chlorophyll fluorescence peak near 683 nm is no longer fitted.**

### Cost of the fits

From the v2.1 run on Nautilus (`nautilus/v21_fit_job.yaml`):

| set | fits | core-hours at 244 s per fit | wall time with 50 workers |
|---|---|---|---|
| the 16 cycles of the `l2gen` pairs | 16 | 1.1 | – (about 1 h serial) |
| the Matchup Sample | 2,730 | 185 | 3.7 h |
| all v2.1 fits | 15,971 | 1,080 | 21.6 h |

- A blue fit has 76 bands in place of 136 and may be faster. Not
  measured.
- The laptop has 18 cores. The workstation's count is not recorded here.

### Code and data already in place

- `pab/fit/models.py`: `FitConfig`, with `wave_min = 400` and
  `wave_max = 700`. `pab/fit/run.py` `prepare_spectrum` applies the
  window.
- `pab/fit/replay.py`: re-fits a spectrum read from an earlier fit's
  chain file, so the blue fit sees exactly the Rrs the standard fit saw.
- **The `pab` command has no option for the fit window.** The v2.1 job
  ran `pab --stage fit --matchups-csv … --replay-chains …` with the
  default `FitConfig()`. A blue fit needs a small code change, and a new
  image if it runs on Nautilus.
- `$PAB_DATA_DIR/v2/pab.db` (read-only) and the chains in
  `v2/fit_chains`.
- `fig_offset.load_table()`: the Matchup Sample with R, β, B_nw, the
  geometry and the observed spectra (2,730 matchups, 577 floats).
- `papers/bbp/Analysis/py/fig_red_excess.py`, `fig_beta_bbp.py`,
  `fig_red_scan.py`, `fig_offset.py`: the figures of the earlier reports.

## Code

- Use Python
- Use matplotlib and/or seaborn
- Have a main() function in the script that calls the other functions.
- Put imports at the top of the script.
- Document the code using docstrings and inline comments.
- Reuse existing code where possible: `pab.fit` for the fits, and
  `fig_offset.py` and `fig_red_scan.py` for the table, the geometry and
  the binning.
- Have any figures generated be placed in the `figs/` folder.
- Put new analysis modules in `papers/bbp/Analysis/py/`.
- Cache anything slow to build under `$PAB_DATA_DIR/scrutinize/`.
- **Do not write to `$PAB_DATA_DIR/v2/pab.db`** or add files to
  `v2/fit_chains`. Where the blue fits are stored is question B6.

If you need to run python, use the `ocean14` conda environment.

## Matchup Sample

We are going to restrict the sample of matchups to those with dt <= 3hr
and dx < 3km.  We will also drop any flagged pixels.
We will also ignore float `wmo = 5907147`.

Use **all Argo bbp(700) values** unless a prompt says otherwise.

## Prompts

### Prep

1. I have read this prompt doc and answered the questions in the
Q&A/Prep section. Please read my responses, revise the doc where they
call for it, and write the prompts as a series of short prompts under
"Prompts/Blue fits". I will then execute them one by one.
Use Fable. Log your work.

### Blue fits

No prompts yet. A draft plan, to be turned into prompts after Q&A/Prep:

1. Make the fit window selectable without changing the standard fit,
   and check that a fit with the standard window reproduces a v2.1 fit
   (B1, B6).
2. Pilot: blue fits of the 16 cycles of the `l2gen` pairs. Compare R,
   β and the posterior widths with the standard fits (B4).
3. Blue fits of the Matchup Sample (B4, B5).
4. Figures: R of the blue fit against R of the standard fit; R against
   `iy`, `back` and Argo bbp; the observed red Rrs minus the blue fit's
   prediction (B2, B3, B7).
5. Report (B9).

### Deferred

- **Blue fits of all 15,971 matchups**, if the sample result warrants it.
- **A fit of the red bands with the blue fit as a prior**, to measure a
  red-detector scale or offset per matchup.

## Q&A

### Prep

#### 1. Questions before the first prompts (2026-12-25)

Nothing has been run for this doc, apart from the band counts and the
median Rrs/σ in "The two detectors and the fitted bands". These are the
choices that shape the prompts. Where I have a preference I give it.

- B1. **The cut.** `wave_max = 600` keeps the 76 bands at 400–588 nm,
  all from the blue detector, because the fitted spectrum has a gap at
  588–613 nm. Is that the cut you want? I would change nothing else in
  the fit: same model, priors, forward model and geometry, and the same
  Rrs replayed from the v2.1 chain files.
>A.
- B2. **What to compare with Argo.** A blue fit gives bbp(700) only by
  extrapolation with its own β. Options:
  - **(a)** bbp(700) from the blue fit's B_nw and β, as now.
  - **(b)** B_nw, the bbp at 600 nm, against the Argo bbp(700) moved to
    600 nm with a fixed slope (which one?).
  - **(c)** a blue fit with β fixed, for example at 1.

  I would report (a) as the main result and (b) beside it, so that the
  extrapolation can be told from the amplitude. Do you agree, and what
  slope should (b) use?
>A.
- B3. **The red prediction.** Each blue fit predicts the Rrs at
  613–699 nm. The observed minus predicted red Rrs, in sr⁻¹ and as a
  ratio, measures the suspected red error without Argo, for every
  matchup. I would make it a main product and plot it against `iy`,
  `back`, date and the Rrs level. Agreed?
>A.
- B4. **Which matchups first?** I would start with a pilot on the 16
  cycles of the `l2gen` pairs (about 1 h on the laptop), then the
  Matchup Sample of 2,730. All 15,971 fits would wait for the result.
  Is that the right order?
>A.
- B5. **Where does it run?** The 2,730 fits need about 185 core-hours:
  3.7 h on Nautilus with 50 workers, about 10 h on the 18 cores of the
  laptop. How many cores does the workstation have? Nautilus needs a new
  image, since the fit window is not an option of the `pab` command
  today. I would run the pilot on the laptop and the sample on whichever
  of the workstation and Nautilus you prefer.
>A.
- B6. **Where do the blue fits live?** The docs so far forbid writing to
  `pab.db`. Options:
  - **(a)** a separate store, for example a copy of the database and a
    chain folder under `$PAB_DATA_DIR/scrutinize/blue_fits/`, with
    `fit_id`s that end in a new tag;
  - **(b)** a new `pab_version` in the v2 store, as 2.0.1 and 2.1 were
    added.

  I would use (a) until the result is known. Which do you prefer, and
  what tag should the fits carry?
>A.
- B7. **The fluorescence term.** The standard fit includes chlorophyll
  fluorescence, whose peak near 683 nm a blue fit does not see. I would
  leave the term on, so that only the window changes, and check on the
  pilot that it has no effect below 600 nm. Or should it be turned off?
>A.
- B8. **What would count as an answer?** My proposal, to be fixed before
  the fits are looked at:
  - the red bands drive the excess if the median R near backscatter in
    the oligotrophic subset (2.0 mid-swath in the standard fits) falls
    below about 1.3 in the blue fits;
  - they do not if it stays above about 1.7;
  - in between, both terms are present.

  Do you want these numbers changed?
>A.
- B9. **Report and models.** Should the results go into a new report,
  `papers/bbp/Analysis/bbp_fits_600nm_report.md`? And which model should
  run the prompts: Opus 5.5 or Fable?
>A.

## Logs

### 2026-12-25 (Doc created, Next steps prompt 17 of atmospheric_corrections.md)

Created this prompt doc. No fit was run. Model: Fable 5.2.

- **Sections:** Goals, Context (reports, definitions, the two detectors,
  what we know, what the two readings predict, what a blue fit loses,
  cost, code in place), Code, Matchup Sample, a Prep prompt, a draft
  plan, and nine questions in Q&A/Prep (B1–B9).
- **Counted** from `fig_offset.load_table()`: 76 of the 136 fitted bands
  lie at 400–588 nm and 60 at 613–699 nm. The median Rrs/σ per band is
  16.5 below 600 nm and 2.7 above.
- **Checked in the code:** `FitConfig` has `wave_min` and `wave_max`, and
  `prepare_spectrum` applies them. The `pab` command has no option for
  them, so a blue fit needs a small code change.
- **Noted:** the earlier reports find the offset near backscatter at
  every wavelength, and flat in backscatter terms. That predicts that a
  blue fit alone will not remove the excess near backscatter. The doc
  states both predictions so the fits can decide.
