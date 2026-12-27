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

The pilot runs on the laptop. The fits of the Matchup Sample run on
Nautilus, started from the CA workstation, `profx` (Q&A/Prep B5, B13).
Each prompt says where it runs.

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
- **Oligotrophic subset**: Argo bbp(700) of 3–8 × 10⁻⁴ m⁻¹
  (`fig_red_scan.BBP_ARGO_RANGE`). It holds 1,524 matchups of 408
  floats.
- **Red prediction**: the Rrs at 613–699 nm computed from a blue fit's
  posterior. **Red difference**: observed minus predicted red Rrs, in
  sr⁻¹ and as a ratio.

### Decisions (Q&A/Prep entry 1)

- **The cut (B1):** `wave_max = 600`. It keeps the 76 bands at
  400–588 nm. Nothing else changes: same model, priors, forward model
  and geometry, and the same Rrs replayed from the chain files.
- **Comparison with Argo (B2):** bbp(700) from the blue fit's own B_nw
  and β. A comparison at 600 nm is not planned, and not ruled out.
- **Red prediction (B3):** a main product, for every matchup. Plot the
  red difference against `iy`, `back`, the date and the Rrs level.
- **Order (B4):** a pilot on the 16 cycles of the `l2gen` pairs, then
  the Matchup Sample of 2,730. All 15,971 fits wait for the result.
- **Machines (B5):** the pilot on the laptop, the Matchup Sample on
  Nautilus.
- **Store (B6):** a separate store under
  `$PAB_DATA_DIR/scrutinize/blue_fits/`: a copy of the database and its
  own chain folder. The tag was first `v2.2`; it is now `2.1-blue`
  (B11).
- **Fluorescence (B7):** the term stays on. The pilot checks that it
  has no effect below 600 nm.
- **What counts as an answer (B8):** fixed before the fits are looked
  at. The numbers are in "The test, fixed in advance" below.
- **Report (B9):** a new report,
  `papers/bbp/Analysis/bbp_fits_600nm_report.md`.
- **Models (B9):** Fable writes the prompts. Opus 5.5 runs them.

### The test, fixed in advance (B8)

Median R of the standard fits, counted on 25 December from
`fig_offset.load_table()`:

| subset | all: matchups | all: median R | oligotrophic: matchups | oligotrophic: median R |
|---|---|---|---|---|
| near (`back` < 20°) | 590 | 1.67 | 344 | 2.02 |
| far, `back` > 50° | 605 | 1.00 | 330 | 1.13 |
| low edge (`iy` < 300) | 699 | 1.01 | 408 | 1.14 |
| mid-swath (`iy` 500–1000) | 1,061 | 1.56 | 574 | 1.91 |
| mid-swath and near | 564 | 1.69 | 327 | 2.07 |
| mid-swath and not near | 497 | 1.43 | 247 | 1.79 |

- **The statistic:** the median R of the 344 near matchups of the
  oligotrophic subset. It is 2.02 in the standard fits.
- **The red bands drive the excess** if it falls below about 1.3 in the
  blue fits.
- **They do not** if it stays above about 1.7.
- **In between,** both terms are present.
- The same matchups are used for both fits. A matchup whose blue fit
  fails is dropped from both.
- **What is left out (prompt 6, fixed before the test):** a matchup is
  dropped from both fits if χ² per band of its blue fit is above 2.
  That is 12 of 2,730: 1 of the 344 near and none of the 330 far. Fits
  whose chains did not converge stay in (Q&A/Blue fits entry 8). In
  code: `blue_table.keep_in_test`.
- **The second number (B10):** the ratio of the near median to the
  median of the 330 far matchups (`back` > 50°) of the oligotrophic
  subset. It is 2.02 / 1.13 = 1.79 in the standard fits. The red bands
  drive the near excess only if this ratio also falls below about 1.2.

### Decisions (Q&A/Prep entry 2)

- **The test has two numbers (B10),** as above.
- **Tag (B11):** the fits are stamped `2.1-blue`, and their `fit_id`s
  end in `_v2.1-blue`. The package stays at `pab_version = "2.1"`. The
  name 2.2 is kept free for a later release.
- **Changes to `pab/` (B12):** allowed. The `pab` command gets two
  options: the upper end of the fit window and the version stamp. The
  defaults do not change. The user commits.
- **Nautilus (B13):** the image is built and the job is started on
  `profx`. The store on the PVC is a new folder, `/data/blue_fits/`.
  The job reads `/data/v2/fit_chains/` and never writes under
  `/data/v2/`. Whether the v2 database and chains are still on the PVC
  must be checked first.
- **Replay:** the spectrum comes from the v2.0 chain file, as for the
  v2.1 fits.
- **Store:** `$PAB_DATA_DIR/scrutinize/blue_fits/` holds `pab.db` (a
  copy of the v2 database, with the new fits added) and `fit_chains/`.
- **Posterior width:** the 16–84 % interval of log₁₀ bbp(700), of
  log₁₀ B_nw and of β.
- **Models:** Fable writes the prompts. Opus 5.6 runs them (Prep
  prompt 2).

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

- **A blue fit is not faster.** On the laptop, one after the other: 32 s
  for a blue fit and 34 s for a standard fit (Blue fits prompt 2). The
  244 s of the table are for Nautilus with 50 workers.
- The laptop has 18 cores. The workstation's count is not recorded here.

### Code and data already in place

- `pab/fit/models.py`: `FitConfig`, with `wave_min = 400` and
  `wave_max = 700`. `pab/fit/run.py` `prepare_spectrum` applies the
  window.
- `pab/fit/replay.py`: re-fits a spectrum read from an earlier fit's
  chain file, so the blue fit sees exactly the Rrs the standard fit saw.
- **The `pab` command has options for the fit window and the version
  stamp** since Blue fits prompt 1: `--wave-max NM` and
  `--fit-version LABEL`. Without them it runs the default `FitConfig()`,
  as the v2.1 job did. A blue fit on Nautilus still needs a new image.
- **The command for a blue fit** (Q&A/Blue fits entry 1):

  ```
  S=$PAB_DATA_DIR/scrutinize/blue_fits
  PAB_DATA_DIR=$S python -m pab.pipeline --db $S/pab.db --stage fit \
      --matchups-csv <csv> --replay-chains <v2 store>/fit_chains \
      --wave-max 600 --fit-version 2.1-blue --jobs <n>
  ```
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
  `v2/fit_chains`. The blue fits go to
  `$PAB_DATA_DIR/scrutinize/blue_fits/` (Decisions).
- **Do not run `git add`, `commit` or `push`.** When a prompt changes
  `pab/` or `nautilus/`, end with the list of changed files for the
  user to commit.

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
call for it, and continue the conversation with me. Do not yet
write the prompts. Use Fable. Log your work.

2. I have read and answerd the second round of questions.
Read my responses and then 
write the prompts as a series of short prompts under
"Prompts/Blue fits". I will then execute them one by one using
Opus 5.6.
Use Fable to create the prompts. Log your work.

### Blue fits

The prompts follow the two Decisions sections and "The test, fixed in
advance" of Context. New analysis modules go in
`papers/bbp/Analysis/py/` and start with `blue_`.

1. **On the laptop.** Make the fit window and the version stamp options
   of the `pab` command (B11, B12).

   - **Read first** how `pab --stage fit --matchups-csv … --replay-chains …`
     builds a fit: `pab/pipeline.py`, `pab/fit/run.py` (`make_fit_id`,
     `prepare_spectrum`, `build_fits`), `pab/fit/replay.py` and
     `pab/fit/models.py`.
   - **Add two options,** with names of your choice: the upper end of
     the fit window (default 700) and the version stamp (default
     `pab.config.pab_version`). The stamp must reach the `fit_id`, the
     `pab_version` column and the name of the chain file. Without the
     options the command must behave exactly as now.
   - **Check what a non-numeric version does** elsewhere:
     `_version_key`, `resolve_versions` and `overlay_patch` in
     `pab/metrics/compare.py`, and the figure stage. `2.1-blue` must
     not be taken for a patch of 2.1, and must not break a query. Fix
     what needs it, and say what you changed.
   - **Add tests** in `pab/tests/` for both options and for the
     defaults. Run the test suite.
   - **Set up the store:** copy `$PAB_DATA_DIR/v2/pab.db` to
     `$PAB_DATA_DIR/scrutinize/blue_fits/pab.db` and make
     `blue_fits/fit_chains/`. Say how the command is pointed at this
     store while it replays from `v2/fit_chains`. Confirm with the file
     times and sizes that nothing under `v2/` changed.
   - **Check the change:** fit two cycles of the `l2gen` pairs
     (3902641/33 and 5905505/236) with the standard window through the
     new options, stamped `2.1-check`. Compare with their v2.1 fits:
     bbp(700), B_nw, β, each with its 16–84 % interval, and χ². They
     must agree within the Monte Carlo noise. Give the seconds per fit.
   - **End** with the list of changed files for me to commit.

   Use Opus 5.6. Log your work

2. **On the laptop.** Pilot: blue fits of the 16 cycles of the eight
   `l2gen` pairs (B4).

   - **Fit** the 16 cycles with the window cut at 600 nm, stamped
     `2.1-blue`. Check that each fit used the 76 bands at 400–588 nm.
     Give the seconds per fit beside the standard fit's.
   - **Write `blue_table.py`:** for one matchup, the standard and the
     blue fit side by side: bbp(700), R, B_nw, β, their 16–84 %
     intervals, χ² over the bands each fit used, and whether β sits
     within 0.05 of 0 or 2.
   - **Red prediction:** from the blue fit's chain, the forward model
     at the 60 bands at 613–699 nm, as the median and the 16–84 %
     interval of at least 200 posterior draws. Then the red difference
     in sr⁻¹ and as a ratio, on the red continuum (618–672 nm).
   - **Fluorescence (B7):** at the posterior median of each blue fit,
     compute the model Rrs with the fluorescence term on and off. Give
     the largest difference below 600 nm, in sr⁻¹ and in units of σ.
   - **Report** one table of the 16 cycles, ordered as pairs: `back`,
     `iy`, R standard, R blue, β of both, the widths, the red
     difference. Then for each pair the near/far ratio of R in both
     fits.
   - **Figure** `figs/fig_blue_pilot.png`: one panel per cycle with the
     observed Rrs, the standard fit, the blue fit and its red
     prediction with the interval.
   - **Say** what the pilot suggests, and that 16 cycles chosen for a
     large R do not decide the test. Do not compute the test statistic
     on them.
   - **Stop** and report.

   Use Opus 5.6. Log your work

3. **On `profx`.** Prepare Nautilus and run a slice (B5, B13). I will
   have committed the changes of prompt 1 and pulled them on `profx`.

   - **Check the tree:** the two options exist, and the tests pass in
     the workstation's environment.
   - **Check the PVC** with `nautilus/inspect_pod.yaml` or the like:
     does `/data/v2/pab.db` exist, how many 2.0 and 2.1 fits does it
     hold, and are the v2.0 chain files of the Matchup Sample in
     `/data/v2/fit_chains/`? If the database or chain files are
     missing, stop and tell me what must be copied up, and how large
     it is.
   - **Selection:** write `blue_selection.py`, which writes the 2,730
     matchups of `fig_offset.load_table()` in the format of
     `/data/v2/v21/refit_all.csv`, with a sha256. The 16 pilot cycles
     must be in it.
   - **Stage** `/data/blue_fits/` on the PVC: the selection, a copy of
     the workstation's `$PAB_DATA_DIR/v2/pab.db` (give its sha256), and
     an empty `fit_chains/`.
   - **Image:** build and push `pab:2.1.0-blue` with
     `nautilus/build_image.sh`. Do not move the `:latest` or `:2.1.0`
     tags. Say which git commit of each package went in.
   - **Slice:** a job modelled on `nautilus/v21_slice_job.yaml`, on the
     16 pilot cycles and 34 more of the selection. Database on local
     disk, as in the v2.1 jobs. Show me the yaml before `kubectl
     apply`.
   - **Report** the seconds per fit from the `created` stamps, the
     memory, and the 16 pilot cycles against the laptop's blue fits
     (bbp(700), β, within the Monte Carlo noise). Confirm that nothing
     under `/data/v2/` changed.
   - **Stop** and report.

   Use Opus 5.6. Log your work

4. **On `profx`.** The blue fits of the Matchup Sample on Nautilus.

   - **Write `nautilus/blue_fit_job.yaml`,** modelled on
     `nautilus/v21_fit_job.yaml`. Keep its safeguards: the sha checks
     of the selection and of the database, the database on local disk
     with a checkpoint to `/data/blue_fits/` every 2 minutes, the
     resume that skips finished fits, and the log. The replay is from
     `/data/v2/fit_chains`. Mount `/data/v2` read-only, as in
     `nautilus/blue_slice_job.yaml`. The job must refuse to start if
     its database path is under `/data/v2/`.
   - **No overlapping checkpoints.** Take the lock (`flock`) of
     `blue_slice_job.yaml`, not the backup loop of `v21_fit_job.yaml`:
     the slice hung there (Q&A/Blue fits entry 3). The lock has not been
     run yet, so test it on `profx` with a slow copy.
   - **Chain files on the local disk first.** `PAB_DATA_DIR` points at a
     folder on `/scratch`, so a slow CephFS does not hold up the fits.
     Each checkpoint takes a snapshot of the database, then copies the
     new chain files to `/data/blue_fits/fit_chains/`, then the snapshot
     to `/data/blue_fits/pab.db`. In that order, a fit in the PVC
     database always has its chain file there, and a resume loses
     nothing. The 2,730 files take about 3 GB: size `/scratch` for that
     and for the database copies.
   - **Write test at the start:** write 100 MB to `/data/blue_fits/`,
     log the speed and delete the file. Below 1 MB/s, stop with a
     message. The slice saw about 0.07 MB/s.
   - **Time per fit:** measure it inside the worker (`_fit_only` in
     `pab/fit/run.py`) and write it to the log. The `created` stamps
     give the time of the write, not of the fit. Add a test and run the
     suite. This changes `pab/`, so stop for my commit, then build and
     push `pab:2.1.0-blue2` with `LATEST=0`. Say which package versions
     differ from `pab:2.1.0-blue`.
   - **Check the job** with a few matchups of the slice before the full
     run, in a folder of its own on the PVC: the lock, the order of the
     copies, a resume after a deleted pod, and the time per fit.
     Show me its yaml first.
   - **Estimate** the wall time for 50 workers from that check. The slice
     gave no time per fit; the v2.1 run took 244 s.
   - **Show me the yaml and wait** for my go-ahead. Then apply it.
   - **Tell me** the commands to follow the log, to count the finished
     fits, and to stop the job.
   - **Stop.** I will run prompt 5 when the job has finished.

   Use Opus 5.6. Log your work

5. **On `profx`.** Bring the blue fits back.

   - **Check the job:** the number of `2.1-blue` fits against 2,730,
     the failures and their reasons. Retry the failures once. Check
     that the 2.0 and 2.1 rows of the copied database are unchanged,
     and that nothing under `/data/v2/` changed.
   - **Copy** `/data/blue_fits/pab.db` and the 2,730 chain files to
     `$PAB_DATA_DIR/scrutinize/blue_fits/` on `profx`, with sha256 on
     both sides for the database.
   - **Give me** the `rsync` command that copies this folder to the
     laptop, and its size. The laptop's pilot fits can be overwritten:
     say whether the 16 agree first.
   - Prompts 6–10 can run on either machine, with the store in
     `$PAB_DATA_DIR/scrutinize/blue_fits/`.

   Use Opus 5.6. Log your work

6. Build the table of the blue fits. Make no comparison with Argo yet.

   - **Extend `blue_table.py`** to the Matchup Sample: the columns of
     prompt 2 for all 2,730 matchups, joined to
     `fig_offset.load_table()`. Cache it as
     `$PAB_DATA_DIR/scrutinize/blue_fits/blue_table.csv`, with the red
     predictions in an `.npz` beside it.
   - **Take bbp(700) from the chains.** (The `fit_results` values were
     bbp(588) when this was written; corrected since, Q&A/Blue fits
     entry 8.)
   - **Quality:** how many blue fits failed, how many have β within
     0.05 of 0 or of 2 (the standard fits: 20 % below 0.1), how many
     have B_nw at a prior bound, and the distribution of χ² per band
     against the standard fits over the same 76 bands.
   - **Report** these counts by zone (low edge, mid-swath, high edge)
     and for near and far.
   - **Say** whether any group of fits should be left out of the test,
     and fix that rule now, before prompt 7.

   Use Opus 5.6. Log your work

7. The test (B8, B10). Do this before any other figure of R.

   - **Compute the two numbers** of "The test, fixed in advance" for
     the blue fits, on the same matchups as the standard fits, with the
     rule of prompt 6: the median R of the near matchups of the
     oligotrophic subset (2.02 in the standard fits), and its ratio to
     the far median (1.79). Give each with a bootstrap interval,
     resampling floats.
   - **State the outcome** in the words of the test: the red bands
     drive the excess, they do not, or both terms are present.
   - **Redo the table** of "The test, fixed in advance" with a column
     for the blue fits.
   - **Figures:** R blue against R standard
     (`figs/fig_blue_R_vs_R.png`); the median R of both fits against
     `iy`, against `back` and against Argo bbp(700)
     (`figs/fig_blue_R_trends.png`), with `fig_red_scan.binned_boot`.
   - **Near backscatter:** fit R = 1 + Δbb/bbp to the near group for
     both fits, as in `additive_offset_report.md` §2, and give Δbb of
     each.

   Use Opus 5.6. Log your work

8. The red difference (B3, goal 2).

   - **Distribution** of the red difference over the sample, in sr⁻¹
     and as a ratio, and by zone. Compare it with the red residual of
     the standard fits (+0.42σ, about 4 × 10⁻⁵ sr⁻¹).
   - **Against** `iy`, `back`, the date and the red continuum level,
     in `figs/fig_blue_red_difference.png`.
   - **Which does it follow, `back` or the scan pixel?** Compare the
     near and the not-near matchups within mid-swath, and the zones at
     `back` > 40°. Use the rows of the table "What the two readings
     predict" and say which column each result supports.
   - **Its spectrum:** the median observed minus predicted Rrs at each
     of the 60 red bands, for near and far, in
     `figs/fig_blue_red_spectrum.png`. Say whether it looks like a
     scale, a constant, or the near − far offset of
     `additive_offset_report.md` §4 (16 and 6 × 10⁻⁵ sr⁻¹ at 620 and
     672 nm).
   - **Check on the interval:** how often does the observed red
     continuum lie inside the 16–84 % interval of the prediction?

   Use Opus 5.6. Log your work

9. What the blue fit loses (goal 3).

   - **Widths:** the 16–84 % interval of log₁₀ bbp(700), log₁₀ B_nw and
     β, blue against standard, as medians and in
     `figs/fig_blue_widths.png`.
   - **Amplitude or slope?** With bbp(700) = B_nw (6/7)^β, split the
     change of log bbp(700) between the two fits into the part from
     B_nw and the part from β. Give both parts for the near and the far
     group of the oligotrophic subset.
   - **Scatter against Argo:** the 16–84 % spread of log R in both
     fits, for the far group, where no offset is expected.
   - **Say** whether the blue fit's bbp(700) is usable on its own, and
     whether a comparison at 600 nm (B2 b) or a fixed β (B2 c) is worth
     a later prompt.

   Use Opus 5.6. Log your work

10. Write the report, `papers/bbp/Analysis/bbp_fits_600nm_report.md`
    (B9).

    - Follow the layout and style of `red_scan_report.md`.
    - **Sections:** the question and the two readings; the blue fit
      and how it was run; the test and its outcome; the red
      difference; what the blue fit loses; what is still open.
    - Give every figure of prompts 2 and 7–9 with a caption that says
      what to look at.
    - **State** what the result changes in "What we know so far" of
      this doc, and in the statement "R is set mostly by the red end
      of the fit" of `atmospheric_corrections_report.md` §12. Do not
      edit that report; list the changes for me.
    - **Recommend** whether to run the blue fits on all 15,971
      matchups, and whether to adopt the cut as v2.2.

    Use Opus 5.6. Log your work

11. The MODIS test: is the red difference PACE's or the model's? (B15)

    The red Rrs of PACE lie above the blue fit's prediction at every
    geometry (entry 10). Here MODIS is the referee, on the same
    matchups. No new fits and no download. Run on `profx`.

    - **Sample:** the MODIS matchups of `modis_compare_v2.1.csv` (in
      `$PAB_DATA_DIR/scrutinize/modis_compare/`), joined to
      `blue_table.csv` by `matchup_id`, with the rule of
      `blue_table.keep_in_test`. That is 831 matchups: 186 far
      (`back` > 50°, 108 floats) and 177 near (< 20°).
    - **The prediction in the MODIS bands:** average the blue fit's Rrs
      (`blue_med` in `blue_table_spectra.npz`) with
      `modis_compare.band_weights`, as was done for PACE. Check first
      that the same averaging of the observed PACE Rrs gives the
      stored `P_667`.
    - **The number, at 667 nm, far group:** with P, M and F for PACE,
      MODIS and the prediction, the share s = median(M − F) /
      median(P − F). Give it with a 95 % range, resampling floats.
      - s above 0.75: MODIS sees most of the difference, so it is not
        PACE's own.
      - s below 0.25: it is PACE's own.
      - In between, or if the 95 % range crosses a limit: say that it is
        not settled.
      - These limits are fixed here, but not blindly: from entry 12 I
        expect s near 0.9.
    - **Beside it, not the test:** the same at 678 nm (fluorescence is in
      it) and at 645 nm (a land band, noisy); the near group; the
      oligotrophic subset; 2024 and 2025 apart, because MODIS is
      degraded.
    - **Is the prediction itself off?** It rests on PACE's blue bands.
      Compare F with M at 488, 531 and 547 nm, far group. Then scale F
      at 667 nm by M / P at 547 nm and give s again.
    - **The part that follows the scan:** the medians of P − F and M − F
      by PACE's zone. If that part is PACE's, only P − F changes with
      PACE's `iy`. Give the difference mid-swath minus low edge of each,
      with a 95 % range, and say whether the sample is large enough.
    - **What would the model need?** Far group, over 613–699 nm: the
      factor on the total absorption, and the additive Rrs, that would
      close the gap. Compare the factor with the published uncertainty
      of the absorption of pure water, and the additive Rrs with the
      Raman and fluorescence terms of the model (switch each off with
      `include_Raman` and `include_Chl_fl`). Say which remain possible.
      Do not change any model.
    - **State the limit of the test:** MODIS and PACE share NASA's
      processing code (`l2gen`) and are both calibrated against a buoy.
      An error common to both would also give s near 1. So a high s
      clears PACE's red detector. It does not prove that the model is
      wrong.
    - **Figure:** `figs/fig_blue_modis_red.png`: M − F against P − F at
      667 nm for the far group; the medians of P − F and M − F by zone;
      the median spectra of P and F with the MODIS bands, far group.
    - **Code:** `Analysis/py/blue_modis.py`. Reuse `modis_compare.py` and
      `blue_red.py`.
    - **Update the report,** `bbp_fits_600nm_report.md`: the paragraph
      "Detector or model?" of §4, point 1 of "Open" in §7, and the
      recommendation on v2.2. Say plainly if the recommendation changes.

    Use Opus 5.6. Log your work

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
>A. Yes, that is the cut I want.
- B2. **What to compare with Argo.** A blue fit gives bbp(700) only by
  extrapolation with its own β. Options:
  - **(a)** bbp(700) from the blue fit's B_nw and β, as now.
  - **(b)** B_nw, the bbp at 600 nm, against the Argo bbp(700) moved to
    600 nm with a fixed slope (which one?).
  - **(c)** a blue fit with β fixed, for example at 1.

  I would report (a) as the main result and (b) beside it, so that the
  extrapolation can be told from the amplitude. Do you agree, and what
  slope should (b) use?
>A. (a) is fine.  We can always consider (b) later.
- B3. **The red prediction.** Each blue fit predicts the Rrs at
  613–699 nm. The observed minus predicted red Rrs, in sr⁻¹ and as a
  ratio, measures the suspected red error without Argo, for every
  matchup. I would make it a main product and plot it against `iy`,
  `back`, date and the Rrs level. Agreed?
>A. Yes, that is useful
- B4. **Which matchups first?** I would start with a pilot on the 16
  cycles of the `l2gen` pairs (about 1 h on the laptop), then the
  Matchup Sample of 2,730. All 15,971 fits would wait for the result.
  Is that the right order?
>A. Yes, that is the right order.
- B5. **Where does it run?** The 2,730 fits need about 185 core-hours:
  3.7 h on Nautilus with 50 workers, about 10 h on the 18 cores of the
  laptop. How many cores does the workstation have? Nautilus needs a new
  image, since the fit window is not an option of the `pab` command
  today. I would run the pilot on the laptop and the sample on whichever
  of the workstation and Nautilus you prefer.
>A.  The workstation has a similar number of cores as the laptop. Let us run
the pilot on the laptop and the full sample in Nautilus.
- B6. **Where do the blue fits live?** The docs so far forbid writing to
  `pab.db`. Options:
  - **(a)** a separate store, for example a copy of the database and a
    chain folder under `$PAB_DATA_DIR/scrutinize/blue_fits/`, with
    `fit_id`s that end in a new tag;
  - **(b)** a new `pab_version` in the v2 store, as 2.0.1 and 2.1 were
    added.

  I would use (a) until the result is known. Which do you prefer, and
  what tag should the fits carry?
>A. Ok, use (a).  Let us tag this version `v2.2`
- B7. **The fluorescence term.** The standard fit includes chlorophyll
  fluorescence, whose peak near 683 nm a blue fit does not see. I would
  leave the term on, so that only the window changes, and check on the
  pilot that it has no effect below 600 nm. Or should it be turned off?
>A. Leave it on.  It should have no effect
- B8. **What would count as an answer?** My proposal, to be fixed before
  the fits are looked at:
  - the red bands drive the excess if the median R near backscatter in
    the oligotrophic subset (2.0 mid-swath in the standard fits) falls
    below about 1.3 in the blue fits;
  - they do not if it stays above about 1.7;
  - in between, both terms are present.

  Do you want these numbers changed?
>A. That is a reasonable set of criteria
- B9. **Report and models.** Should the results go into a new report,
  `papers/bbp/Analysis/bbp_fits_600nm_report.md`? And which model should
  run the prompts: Opus 5.5 or Fable?
>A. Yes, a new report.  We will use Fable to generate the prompts, but Opus to run them.

#### 2. Answers read; follow-up questions (2026-12-25)

I read the answers to B1–B9 and revised the doc: the new sections
"Decisions" and "The test, fixed in advance" in Context, and three new
definitions. No fit was run. I counted the median R of the standard fits
in the subsets of the test. Four points are still open.

- B10. **The far group in the test.** B8 named one number, and I have
  now pinned it: the median R of the 344 near matchups of the
  oligotrophic subset, 2.02 today. But the far group of that subset
  (`back` > 50°, 330 matchups) is at 1.13, not 1. And a blue fit may
  move the far group too, because its bbp(700) is an extrapolation. If
  both groups fell by the same factor, the near value could pass 1.3
  with no change in the near excess. I would keep your thresholds on
  the near value, and add a second number to be reported with it: the
  ratio of the near to the far median, 1.79 today. The red bands would
  drive the near excess only if that ratio also falls, to below about
  1.2. Do you agree, or should the test stay with the one number?
>A.  I agree
- B11. **What "v2.2" means in the code.** The version of the package is
  one constant, `pab.config.pab_version = "2.1"`. It sets the end of
  every `fit_id` and the `pab_version` column. I would not change it. I
  would let the fit command take the version as an option, so that
  these fits are stamped `2.2` and their ids end in `_v2.2`, while the
  package stays at 2.1. Two things follow:
  - a later release of PAB could not also be called 2.2;
  - if these fits were ever copied into the v2 store, the code would
    take 2.2 as the newest version and report it by default.

  Is `2.2` still the tag you want, or a name that cannot be mistaken
  for a release, such as `2.1-blue`?
>A. Ok, let's use `2.1-blue` for now.  It might be we will adopt a v2.2
- B12. **A change to the `pab` package.** The blue fit needs two new
  options of the `pab` command in `pab/pipeline.py`: the upper end of
  the fit window, and the version stamp of B11. The defaults stay as
  they are, so a run without the options is a v2.1 fit. I would add
  tests for both. The Nautilus image is built from the working tree, so
  the change must be in the tree that builds the image. May the prompts
  edit `pab/`, with you doing the commit?
>A. Yes, the prompts can edit `pab/`, and I will do the commit.
- B13. **Nautilus: where from, and which store.** `nautilus/build_image.sh`
  has the workstation's paths, and the v2.1 job was started from the
  workstation. So I would write the Nautilus prompts for `profx`: build
  an image `pab:2.2.0` there, and start the job there. On the PVC I
  would use a new folder, `/data/blue_fits/`, with a copy of the
  database and its own chain folder, and read the replayed spectra from
  `/data/v2/fit_chains/` without writing there. Two questions:
  - Is `profx` the right machine for the image and for `kubectl`?
  - Are `/data/v2/pab.db` and `/data/v2/fit_chains/` still on the PVC?
    If not, the 2,730 chain files (about 2,730 of 31,993 files) must be
    copied up first.
>A. Yes, use `profx`.  I believe the database and chain folder are still on the PVC but you will need to check.

Points I have decided myself. Say so if you disagree.

- **The replayed spectrum** comes from the v2.0 chain file, as it did
  for the v2.1 fits. So the blue fit and the standard fit saw the same
  Rrs to the last bit.
- **The pilot's store** is `$PAB_DATA_DIR/scrutinize/blue_fits/` on the
  laptop. The fits from Nautilus are pulled into the same folder.
- **The width of the posterior** (goal 3) is measured as the 16–84 %
  interval of log₁₀ bbp(700), of log₁₀ B_nw and of β, blue fit against
  standard fit.
- **The first check of the code change** is a fit with the standard
  window through the new options. It must reproduce a v2.1 fit of the
  pilot to within the Monte Carlo noise.

#### 3. Prompts written (2026-12-25)

I read the answers to B10–B13 and wrote ten prompts under "Prompts/Blue
fits". No fit was run.

| prompt | machine | what it does | stops for you? |
|---|---|---|---|
| 1 | laptop | two options of the `pab` command, tests, the store, a check against v2.1 | yes: you commit |
| 2 | laptop | pilot: blue fits of the 16 cycles, red prediction | yes |
| 3 | `profx` | PVC check, selection, image `pab:2.1.0-blue`, slice of 50 fits | yes |
| 4 | `profx` | the job on 2,730 matchups | yes: before the apply, and while it runs |
| 5 | `profx` | bring the fits back, copy to the laptop | no |
| 6 | either | the table, and the quality of the fits | no |
| 7 | either | the test, and R against `iy`, `back`, Argo bbp | no |
| 8 | either | the red difference | no |
| 9 | either | widths; amplitude or slope | no |
| 10 | either | report | no |

Points where the prompts go beyond your answers:

- **Opus 5.6.** Prep prompt 2 names Opus 5.6, so every prompt says
  that. Your answer to B9 said only "Opus", and the other docs use
  Opus 5.5. Change the lines if 5.6 was a slip.
- **Between prompts 2 and 3 you commit and pull on `profx`.** The image
  is built from the workstation's tree.
- **A non-numeric version.** `2.1-blue` goes through code that sorts
  versions and treats `X.Y.Z` as a patch of `X.Y`. Prompt 1 checks
  that and fixes what needs it. This is the main risk of the new tag.
- **The image is `pab:2.1.0-blue`,** not `2.2.0`, to match the tag.
- **Prompt 6 fixes the rule for leaving fits out before the test is
  computed.** Without it, the choice could be made after seeing R.
- **Prompt 9 splits the change of bbp(700) into B_nw and β.** That
  answers part of B2 (b) without a slope for the Argo value.
- **Prompt 10 ends with a recommendation** on the 15,971 fits and on
  adopting the cut as v2.2, since you said that might happen.

### Blue fits

#### 1. The fit window and the version stamp as options (prompt 1) (2026-12-25)

Run on the laptop. Model: Fable 5.2 (the prompt names Opus 5.6; you
asked me to run it in this session).

**The two options**

- **`--wave-max NM`:** the upper end of the fit window. Default: the
  release window, 700 nm.
- **`--fit-version LABEL`:** the version stamp. Default:
  `pab.config.pab_version`, 2.1.
- **Where the stamp lives:** a new field `FitConfig.fit_version`
  (default `None`), read through the property `FitConfig.version`. It
  sets the end of the `fit_id`, and with it the name of the chain file,
  and the `pab_version` column.
- **A safeguard I added:** `--wave-max` other than 700 is refused
  without `--fit-version`. A fit over another window can then never be
  stamped 2.1.
- **The label is checked:** letters, digits and `._+-` only, since it
  ends up in a file name.
- **Without the options** the command builds `FitConfig()` exactly, and
  the ids end in `_v2.1` as before. A test pins this.

**A version that is not a number**

Before the change, `2.1-blue` did not break a query and was not taken
for a patch of 2.1. But it sorted above 2.1. So in a store that holds
both, every default (the report, the figure stage) would have taken
`2.1-blue` as the newest version. That is the case of the blue store,
which is a copy of the v2 database. I changed `pab/metrics/compare.py`:

- **New: `is_variant_version`.** A version with a `-` in its name is a
  variant: an experiment, not a release.
- **The defaults skip variants** (`newest_bing_version`,
  `version_family`, and so `resolve_versions` and the figure stage). A
  store with only variants still has a default.
- **A variant is never a patch** and is its own base
  (`is_patch_version`, `base_version`). So `2.0.1-test` would not
  supersede 2.0 fits.
- **A variant is reported when named:** `pab_version="2.1-blue"`, or
  `--figure-version 2.1-blue`.

**Tests**

- New file `pab/tests/test_fit_window_version.py`, 18 tests: the
  defaults, the stamp in the `fit_id`, the chain file name and the
  column, the window cut, the refusal without a stamp, and the variant
  rules above.
- **The whole suite passes:** 594 passed, 2 skipped (both skips are old:
  a live L1B read and an SQLite build check).

**The store**

- `$PAB_DATA_DIR/scrutinize/blue_fits/pab.db` is a copy of
  `$PAB_DATA_DIR/v2/pab.db` (sha256 `d0c286bf…8cc5` before any fit), and
  `blue_fits/fit_chains/` holds the new chain files.
- **How the command is pointed at it:** `PAB_DATA_DIR` set to the store
  for that one command (the chain files go to `$PAB_DATA_DIR/fit_chains`),
  `--db` set to the store's `pab.db`, and `--replay-chains` set to the
  v2 chain folder. The full command is in "Code and data already in
  place".
- **Nothing under `v2/` changed.** After all fits `v2/pab.db` has the
  same size, modification time and sha256. `v2/fit_chains` has the same
  31,993 files, the same newest file and the same folder time.

**The check against v2.1**

Two cycles, standard window, through the new options, stamped
`2.1-check`. Both replayed the same v2.0 spectrum as the v2.1 fit.

| cycle | fit | bbp(700) (10⁻³ m⁻¹) | B_nw (10⁻³ m⁻¹) | β | χ² |
|---|---|---|---|---|---|
| 3902641/33 | v2.1 (Nautilus) | 2.212 [2.172, 2.247] | 2.223 [2.184, 2.256] | 0.020 [0.005, 0.055] | 1.735 |
| | `2.1-check` | 2.207 [2.168, 2.243] | 2.216 [2.179, 2.251] | 0.019 [0.005, 0.050] | 1.736 |
| 5905505/236 | v2.1 (Nautilus) | 1.275 [1.186, 1.356] | 1.310 [1.233, 1.383] | 0.140 [0.037, 0.343] | 0.623 |
| | `2.1-check` | 1.259 [1.176, 1.341] | 1.291 [1.225, 1.367] | 0.131 [0.031, 0.338] | 0.616 |

Values are the posterior median and the 16–84 % interval.

- **The medians of bbp(700) differ by −0.26 % and −1.3 %.** That is
  0.15 and 0.20 of the half-width of the posterior.
- **Is that Monte Carlo noise? The first estimate said "barely".** I
  took the error of a median from the scatter of the 16 walkers. By
  that measure the differences were 1.5 to 2.8 errors, all of one
  sign. So I measured the noise directly, with four more fits of each
  cycle on the laptop:
  - two repeats of the check (`2.1-check2`, `2.1-check3`);
  - one fit through the default path, with no options, in a scratch
    store that I then deleted.

| cycle | Nautilus v2.1 | laptop, no options | laptop, three checks |
|---|---|---|---|
| 3902641/33, bbp(700) (10⁻³ m⁻¹) | 2.2124 | 2.2120 | 2.2067, 2.2066, 2.2084 |
| 5905505/236, bbp(700) (10⁻³ m⁻¹) | 1.2751 | 1.2654 | 1.2585, 1.2749, 1.2591 |

- **The fits agree within the run-to-run scatter.** Five fits of one
  spectrum span 0.26 % (cycle 33) and 1.3 % (cycle 236) in bbp(700).
  The fit without options falls inside the range of the fits with
  them. So the options do not change the fit.
- **The Monte Carlo noise of a fit is about 0.1–0.2 of its posterior
  half-width** in bbp(700). The walker-based estimate is too small by a
  factor of about two. Prompt 2 should not read differences of this
  size between a blue and a standard fit as real.
- **χ² agrees** to 0.002 (cycle 33) and 0.008 (cycle 236).

**Time**

- **About 45 s per fit on the laptop,** for two fits in parallel. Of
  that, the start of the worker and the JAX compilation are a large
  part: the first result came after 41.8 s and the second 4 s later.
  The fit itself is therefore much shorter than 45 s. I did not time it
  alone.
- The v2.1 run on Nautilus took 244 s per fit with 50 workers. The
  table "Cost of the fits" rests on that number. The 16 pilot fits will
  take minutes on the laptop, not an hour.

**Two things I noticed**

- **The laptop's retrieve-or-bust is newer than the v2.1 image's**
  (commit `205a5e4` against `78d7de7`). Between them the default ZTT
  variant changed. The `robust_hybrid` model pins the variant its
  emulator was trained on, and the fits above agree, so the fits are
  not affected. But the image of prompt 3 will be built from the
  workstation's tree, which may differ again. Prompt 3's comparison of
  the 16 pilot cycles covers this.
- **The blue store now holds 6 check fits** (`2.1-check`, `-check2`,
  `-check3` of two cycles). They do no harm, since variants are skipped
  by default. Prompt 5 replaces this database with the one from
  Nautilus.

**New module:** `papers/bbp/Analysis/py/blue_check.py` prints the
comparison of two versions of the same pixels (medians, 16–84 %
intervals, χ²).

**Files for you to commit**

- `pab/fit/models.py`: `FitConfig.fit_version`, `FitConfig.version`.
- `pab/fit/run.py`: the `fit_id` takes the config's version.
- `pab/fit/artifacts.py`: the `pab_version` column takes it too.
- `pab/pipeline.py`: `--wave-max`, `--fit-version`,
  `fit_config_from_args`, a log line for a fit that is not the release
  configuration.
- `pab/metrics/compare.py`: the variant rules.
- `pab/tests/test_fit_window_version.py` (new).
- `papers/bbp/Analysis/py/blue_check.py` (new).
- `papers/bbp/prompts/bbp_fits_600nm.md`.

#### 2. Pilot: blue fits of the 16 cycles of the `l2gen` pairs (prompt 2) (2026-12-25)

Run on the laptop. Model: Fable 5.2 (the prompt names Opus 5.6).

**The fits**

- **16 blue fits made,** stamped `2.1-blue`, none failed. Each used the
  76 bands at 400–588 nm, and each replayed the same spectrum as its
  v2.1 fit.
- **Time:** 32 s per blue fit, one after the other. For comparison I
  also made standard-window fits of the same 16 cycles (`2.1-check`):
  34 s per fit. Cutting 60 bands saves nothing.
- **Those 16 standard fits agree with v2.1.** bbp(700) differs by at
  most 0.22 of the posterior half-width, with both signs. This is the
  run-to-run scatter found in entry 1.
- **Nothing under `v2/` changed** (size, time and sha256 of `pab.db`;
  count and newest file of `fit_chains`).

**Checks of `blue_table.py`**

- **The model on the 136-band grid equals the model on the 76-band
  grid** at the blue fit's median: the largest difference is 0. So the
  red prediction is the fitted model, continued.
- **χ² rebuilt here equals `fits.chisq`** for all 32 fits.
- **Fluorescence (B7):** switching the term off changes the model below
  600 nm by at most 3 × 10⁻⁹ sr⁻¹, which is 10⁻⁶ σ. Beyond 600 nm it
  changes it by up to 26 × 10⁻⁵ sr⁻¹, at 686 nm. As you expected, it
  has no effect on the blue fit.

**The 16 cycles**

R is PACE bbp(700) / Argo bbp(700). Intervals are 16–84 %. The width is
that interval of log₁₀ bbp(700), in dex. The red difference is observed
minus predicted on the 618–672 nm continuum, in 10⁻⁵ sr⁻¹; the last
column gives it in units of the combined 1σ of the observation and the
prediction.

| cycle | | `back` (°) | `iy` | R standard | R blue | β standard | β blue | width standard | width blue | red difference | ratio | σ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3902641/33 | near | 6.3 | 779 | 3.63 [3.56, 3.68] | 2.37 [2.23, 2.65] | 0.02 | 1.57 | 0.015 | 0.075 | +21.7 | 1.80 | +8.1 |
| 3902641/32 | far | 46.4 | 236 | 0.92 [0.86, 1.01] | 0.94 [0.87, 1.04] | 1.82 | 1.76 | 0.072 | 0.077 | −1.2 | 0.93 | −0.5 |
| 3902641/41 | near | 17.9 | 557 | 2.60 [2.51, 2.69] | 1.72 [1.63, 1.87] | 0.06 | 1.69 | 0.030 | 0.059 | +12.0 | 1.50 | +4.9 |
| 3902641/40 | far | 55.3 | 131 | 0.61 [0.57, 0.66] | 0.70 [0.64, 0.77] | 1.91 | 1.77 | 0.061 | 0.079 | −8.3 | 0.45 | −3.3 |
| 3902641/16 | near | 14.1 | 620 | 2.67 [2.59, 2.75] | 1.79 [1.69, 1.97] | 0.05 | 1.63 | 0.026 | 0.069 | +13.7 | 1.58 | +5.1 |
| 3902641/15 | far | 54.9 | 152 | 0.96 [0.88, 1.05] | 0.95 [0.86, 1.06] | 1.77 | 1.66 | 0.074 | 0.091 | +0.5 | 1.03 | +0.2 |
| 3902641/44 | near | 7.9 | 679 | 1.57 [1.45, 1.71] | 1.41 [1.32, 1.52] | 1.52 | 1.79 | 0.070 | 0.060 | +3.4 | 1.17 | +1.5 |
| 3902641/43 | far | 50.4 | 186 | 1.05 [0.99, 1.12] | 1.10 [1.02, 1.19] | 1.91 | 1.80 | 0.055 | 0.065 | −3.7 | 0.79 | −1.4 |
| 1902605/309 | near | 15.7 | 710 | 2.20 [2.14, 2.24] | 1.53 [1.42, 1.72] | 0.02 | 1.35 | 0.020 | 0.085 | +24.2 | 1.65 | +7.7 |
| 1902605/221 | far | 40.3 | 722 | 0.97 [0.87, 1.04] | 0.65 [0.58, 0.76] | 0.26 | 1.42 | 0.078 | 0.115 | +18.4 | 1.96 | +4.1 |
| 5905505/206 | near | 11.7 | 849 | 1.09 [0.97, 1.19] | 0.94 [0.87, 1.07] | 0.73 | 1.48 | 0.089 | 0.089 | +2.3 | 1.08 | +0.8 |
| 5905505/236 | far | 42.8 | 802 | 1.05 [0.98, 1.12] | 0.71 [0.63, 0.83] | 0.14 | 1.32 | 0.058 | 0.119 | +19.6 | 1.93 | +4.8 |
| 2902882/96 | near | 6.4 | 727 | 4.41 [4.23, 4.56] | 3.03 [2.68, 3.51] | 0.04 | 1.13 | 0.033 | 0.118 | +12.9 | 1.67 | +4.8 |
| 2902882/95 | far | 58.3 | 141 | 1.17 [0.98, 1.36] | 0.92 [0.79, 1.11] | 0.68 | 1.39 | 0.141 | 0.150 | +9.8 | 1.79 | +2.7 |
| 2902882/113 | near | 12.6 | 704 | 1.60 [1.49, 1.77] | 1.72 [1.60, 1.94] | 1.71 | 1.69 | 0.075 | 0.081 | +0.4 | 1.03 | +0.2 |
| 2902882/112 | far | 59.7 | 126 | 2.08 [1.73, 2.37] | 1.66 [1.51, 1.89] | 0.70 | 1.52 | 0.136 | 0.096 | +6.8 | 1.50 | +2.4 |

The full table, with B_nw, χ² and the continuum values, is in
`$PAB_DATA_DIR/scrutinize/blue_fits/blue_pilot_report.txt` and
`blue_table_pilot.csv`.

**The pairs**

| pair | near/far ratio of R, standard | near/far ratio of R, blue | R near, standard → blue | R far, standard → blue |
|---|---|---|---|---|
| 3902641/33–32 | 3.93 | 2.51 | 3.63 → 2.37 | 0.92 → 0.94 |
| 3902641/41–40 | 4.24 | 2.47 | 2.60 → 1.72 | 0.61 → 0.70 |
| 3902641/16–15 | 2.79 | 1.90 | 2.67 → 1.79 | 0.96 → 0.95 |
| 3902641/44–43 | 1.50 | 1.28 | 1.57 → 1.41 | 1.05 → 1.10 |
| 1902605/309–221 | 2.28 | 2.34 | 2.20 → 1.53 | 0.97 → 0.65 |
| 5905505/206–236 | 1.03 | 1.33 | 1.09 → 0.94 | 1.05 → 0.71 |
| 2902882/96–95 | 3.76 | 3.28 | 4.41 → 3.03 | 1.17 → 0.92 |
| 2902882/113–112 | 0.77 | 1.04 | 1.60 → 1.72 | 2.08 → 1.66 |

**What the pilot shows**

- **Where the standard fit has R > 2, the blue fit lowers R by a third,
  and R stays far above 1.** The five near cycles with R of 2.2–4.4 go
  to 1.5–3.0 (a factor of 0.65–0.70).
- **That drop has two parts of similar size.** In those five cycles
  B_nw, the amplitude at 600 nm, falls by a factor of 0.85. The slope
  gives another 0.79: β moves from its floor (0.02–0.06) to 1.1–1.7,
  and bbp(700) = B_nw (6/7)^β follows.
- **The blue fit takes β off the floor.** Four of the 16 standard fits
  have β within 0.05 of 0. No blue fit does. All 16 blue fits have β
  between 1.1 and 1.8.
- **But the blue fit knows β poorly.** The median width of β is 0.79,
  out of a prior range of 2. I cannot yet tell whether 1.1–1.8 is what
  the data say or where a weakly constrained β settles. Prompt 9
  should test this, and until then the slope part of the drop of R is
  not secure.
- **The red difference is large and mostly positive:** 13 of 16, with a
  median of +8 × 10⁻⁵ sr⁻¹. Seven cycles are above +3σ, with observed
  red Rrs 1.5–2.0 times the prediction.
- **The prediction is tight in spite of β.** In the red, Rrs is set
  mostly by the water absorption and by the amplitude of bb. Its
  16–84 % interval is about ±1 × 10⁻⁵ sr⁻¹.
- **The red difference is not confined to the near cycles.**
  - The five near cycles with a large R have +12 to +24.
  - Two far cycles at mid-swath (1902605/221 and 5905505/236, `iy` 722
    and 802, `back` 40–43°) have +18 and +20, as much as the near ones.
    Their R falls from about 1.0 to 0.65–0.71.
  - The four far cycles of 3902641 at the low edge (`iy` 131–236) have
    −8 to +0.5, and their R does not change.
  - The two far cycles of 2902882, also at the low edge, have +7 and
    +10.
- **In the table "What the two readings predict",** a positive red
  difference in far cycles supports the detector column. A near/far
  ratio of R that stays at 1.9–2.5 in the 3902641 pairs supports the
  additive column. The pilot shows signs of both.
- **The standard fit pays in the blue-green for the red.** Where the
  red difference is large, the standard fit lies above the data at
  560–590 nm and below it beyond 613 nm (figure). Over the 76 blue
  bands its χ² per band is 0.73 and 0.95 for 3902641/33 and
  1902605/309, against 0.33 and 0.30 for the blue fit.
- **The posterior of bbp(700) widens.** The median width goes from
  0.066 to 0.083 dex. In the cycles with β at the floor it goes from
  0.015–0.03 to 0.06–0.12, but there the standard width was narrow
  only because β could not move.
- **Blue fits below Argo.** The two mid-swath far cycles end at R of
  0.65 and 0.71. If that holds over the sample, the blue fit's bbp(700)
  is biased low there, or the standard fit reached R ≈ 1 with the help
  of the red excess.

**What the pilot does not show**

- **It does not decide the test.** The 16 cycles were chosen for a
  large R near backscatter, and four floats are not a sample. I did not
  compute the two numbers of the test on them.
- **The σ of the red difference** takes the 12 bands of the observed
  continuum as independent. If they are correlated, the significances
  are lower.

**Figure:** `papers/bbp/figs/fig_blue_pilot.png`. One panel per cycle,
pairs side by side (near, then far). Look at the red points against the
dashed line beyond 600 nm.

**One thing for prompt 3.** The store now holds 16 `2.1-blue`, 16
`2.1-check`, and 4 `-check2`/`-check3` fits. The selection of prompt 3
must contain these 16 cycles, so that the slice can be compared with
them.

**Files changed**

- `papers/bbp/Analysis/py/blue_table.py` (new): the two fits side by
  side, the red prediction, the fluorescence check, the pilot report
  and figure. Usage: `python blue_table.py pilot`.
- `papers/bbp/figs/fig_blue_pilot.png` (new).
- `papers/bbp/prompts/bbp_fits_600nm.md`.

#### 3. Nautilus prepared, and the slice of 50 (prompt 3) (2026-12-25)

Run on `profx`. Model: Opus 5.6. You saw the yaml and gave the go-ahead
before the slice was started.

**The tree**

- Both options exist. The test suite passes in `ocean14` on `profx`:
  595 passed, 1 skipped (the live L1B read).

**The PVC**

- **Nothing needs to be copied up from v2.** `/data/v2/pab.db` holds
  15,971 fits of version 2.0 and 15,971 of 2.1 (and 51 of 2.0.1).
  `/data/v2/fit_chains/` holds 15,971 chain files of each.
- **The v2.0 chain files of all 2,730 matchups are there.**
- The PVC database (sha256 `aca3d69f…d4e2`) is not the workstation's
  (`d0c286bf…8cc5`). That does not matter here: the job uses a copy of
  the workstation's.

**Selection** (`blue_selection.py`)

| file | matchups | sha256 |
|---|---|---|
| `blue_selection.csv` | 2,730 | `643251b3cf9537e2c4b1a50ff9186a85ccd7bc58256b0d8d28ecf422203aa4b2` |
| `blue_slice_50.csv` | 50 | `091d579d8ca50106b933a5d5a134c3649ce274c16ef0587940dfe0d9cc4cbb02` |

- Both are in `$PAB_DATA_DIR/scrutinize/blue_fits/` on `profx`.
- The 16 pilot cycles are in both. The other 34 of the slice are drawn
  at random with a fixed seed.
- The `fit_id` and pixel of every row equal those of `refit_all.csv`.

**Staged on the PVC,** in `/data/blue_fits/`: both CSV files, an empty
`fit_chains/`, and `pab.db`, with the sha256 of the workstation's:
`d0c286bf992ebba35ad961afda2b8c62436a176b3448d50c39553899349c8cc5`. It
is also the sha that entry 1 gives for the laptop's copy.

**Image** `pab:2.1.0-blue`, pushed (digest `sha256:d45940f6…6492`)

| package | commit | in `:2.1.0` |
|---|---|---|
| PAB | `4142657` | `1f4b770` |
| bing | `9acbe53` | the same |
| ocpy | `5261256` | the same |
| remote_sensing | `2b85c65` | the same |
| retrieve-or-bust | `205a5e4` | `78d7de7` |

- **`:latest` and `:2.1.0` did not move** (same digest as before).
  `build_image.sh` always moved `:latest`, so I gave it a switch:
  `LATEST=0`. The default is as before.
- **retrieve-or-bust** is at the commit the laptop used for the pilot.
- **The third-party packages are newer too.** They are not pinned, and
  the build installed them again: jax 0.12.0.1 → 0.12.2, numpy 2.5.4 →
  2.5.5, pandas 3.1.1 → 3.1.2, among others. The comparison of the 16
  pilot cycles tests all of this together.

**The slice job,** `nautilus/blue_slice_job.yaml` (accepted by the
server in a dry run)

- **Output in `/data/blue_fits/slice/`,** with its own database and
  chain folder. The staged database keeps its sha, so prompt 4 starts
  from a known state.
- **`/data/v2` is mounted read-only.** I tested this in the staging
  pod: a write there is refused.
- **25 workers on 25 CPUs,** not 50. With 50 workers each would make one
  fit, and the time could not be separated from the JAX compilation.
  The CPU per worker is that of the v2.1 job. The load on the node
  is lower, so the estimate for 50 workers could be optimistic.

**The slice: all 50 fits were written, none failed.** Each used the 76
bands at 400–588 nm and replayed its v2.0 spectrum.

**The 16 pilot cycles agree with the laptop.** The laptop's store is not
on `profx`, so I compared with the table of entry 2 (two decimals).

| | mean difference | rms | largest |
|---|---|---|---|
| bbp(700), relative | +0.2 % | 1.7 % | 4.2 % (2902882/112) |
| bbp(700), in posterior half-widths | +0.02 | 0.16 | 0.37 (the same) |
| β, in posterior half-widths | 0.00 | 0.13 | 0.27 (the same) |

- Both signs occur (bbp: 9 of 16 up), so there is no bias.
- Entry 1 put the run-to-run noise at 0.1–0.2 half-widths. The rms
  fits that. One cycle, 2902882/112, is at 0.37.

**Memory:** 13.1 GB at the peak, for 25 workers.

**The seconds per fit could not be measured.**

- The `created` stamp is set when the parent process writes the fit,
  after it has written the chain file to CephFS. The first three stamps
  are at 04:11:21, 04:13:15 and 04:17:53. The other 47 follow about 2 s
  apart, one after the other.
- *Corrected in prompt 4:* I first blamed the long gaps on stalled
  writes. The code explains them better: `build_fits` collected the last
  2 × `jobs` fits in an arbitrary order, so one unfinished fit held back
  the writing of the finished ones. The 2 s per write are the disk.
- So the stamps do not give the time of a fit. The run took
  13.0 min for 50 fits, of which 4.6 min were before the first result.
- For prompt 4 the best number is still the 244 s of the v2.1 run: 3.7 h
  for 2,730 fits with 50 workers. At 2 s per write the writing alone
  takes 1.5 h, in parallel with the fits. Stalls would add to it.

**The job hung after the fits, and I deleted it.**

- **The cause is in my yaml, and a slow disk.** I stopped the checkpoint
  loop without waiting for a checkpoint in progress. That one and the
  final one then wrote the same `pab.db.tmp`. CephFS took about 75 MB in
  the 18 minutes since the first checkpoint began, so no checkpoint was
  ever completed.
- **No fit was lost.** I copied the database from the pod's local disk to
  `$PAB_DATA_DIR/scrutinize/blue_fits/slice/` on `profx`: integrity ok,
  50 blue fits, sha256 `a8564223…0fac` on both sides. The 50 chain files
  are there too, and on the PVC.
- **On the PVC** `/data/blue_fits/slice/` has the chains and the log, and
  a broken `pab.db.tmp`. It has no `pab.db`.
- **Fixed in the yaml, not re-run:** a lock, so that two checkpoints
  cannot overlap. `v21_fit_job.yaml` has the same weakness, so prompt 4
  must not copy it.

**Nothing under `/data/v2/` changed:** `pab.db` has the same size, time
and sha256, and `fit_chains` the same 31,942 files and folder time. The
staged `/data/blue_fits/pab.db` still has its sha, and its `fit_chains/`
is empty. I checked this by hand after the last fit, since the job did
not reach its own check.

**For prompt 4 I suggest**

- the lock on the checkpoints;
- chain files written to the local disk and copied to the PVC by a
  separate process, so that a slow CephFS does not hold up the fits;
- a write test of CephFS at the start, with the speed in the log;
- the fit time measured in the worker and written to the log.

**Files changed**

- `nautilus/build_image.sh`: the `LATEST` switch.
- `nautilus/blue_stage_pod.yaml` (new): the staging pod.
- `nautilus/blue_slice_job.yaml` (new; the lock was added after the run).
- `papers/bbp/Analysis/py/blue_selection.py` (new).
- `papers/bbp/prompts/bbp_fits_600nm.md`.

#### 4. The job for the Matchup Sample is ready to build (prompt 4) (2026-12-25)

Run on `profx`. Model: Opus 5.6. **Stopped for your commit.** No image
was pushed and nothing was started on Nautilus.

**The time per fit** (`pab/fit/run.py`)

- It is measured in the worker and logged once per fit, with the time of
  the write beside it: `fit time: 161.2 s in the worker (its fit no. 1),
  0.1 s to write`. The first fit of a worker includes the JAX compilation.
- **One more change:** finished fits are now written as they finish. Before,
  one unfinished fit could hold back up to 2 × `jobs` finished ones, and a
  stop would have lost them (see the correction in entry 3).
- The fit itself and the stored values do not change.

**The job**

- **`nautilus/blue_fit_run.sh`** does the work. Both yamls run it from the
  image: `blue_check_job.yaml` (the check, 50 matchups of the slice, 25
  workers) and `blue_fit_job.yaml` (2,730 matchups, 50 workers).
- **It refuses to start** if a path of its own is under `/data/v2`, if
  `/data/v2` is writable, on a wrong sha of the selection or the
  database, if a replay file is missing, if a fit of the starting
  database has no chain file, or if the write test is below 1 MB/s. A
  refusal ends the job; a later failure or a preemption is retried.
- **`nautilus/blue_checkpoint.py`** makes the checkpoint under a lock:
  snapshot, then the chain files, then the database. It skips the 300 MB
  copy when no fit was added.
- **The check uses all 50 matchups of the slice,** not a few. Two rounds
  on 25 workers give 25 fits without the compilation. With fewer there
  would be no useful time per fit.

**Tested on `profx`**

- **The suite passes:** 602 passed, 1 skipped, with 7 new tests. One
  starts a second checkpoint during a slow one: it waits, and the
  database is complete.
- **The real script in the image `:2.1.0-blue`,** with the new code mounted
  in, on 8 matchups with 4 workers. I killed it after the checkpoint of
  the first 4 fits. The second start found the 4 fits, made the other 4,
  and passed all its gates. v2 was mounted read-only and is unchanged.
- **Not tested here:** CephFS, and the time per fit after the compilation
  (each worker made one fit).

**The image `pab:2.1.0-blue2`**

- **It is built on top of `:2.1.0-blue`,** with only PAB replaced
  (`nautilus/build_blue2.sh`), not with `build_image.sh`. The reason:
  retrieve-or-bust has moved from `205a5e4` to `90efa0f` and has
  uncommitted changes in `robust/rt`. `build_image.sh` copies the working
  tree, so it would have put those in.
- **No package version differs** from `:2.1.0-blue` (checked on a local
  test build). `:latest` is not touched.
- The script refuses to build with uncommitted changes in `pab/` or
  `nautilus/`.

**Files for you to commit**

- `pab/fit/run.py`
- `pab/tests/test_fit_worker_time.py`, `pab/tests/test_blue_checkpoint.py` (new)
- `nautilus/blue_fit_run.sh`, `nautilus/blue_checkpoint.py` (new)
- `nautilus/blue_check_job.yaml`, `nautilus/blue_fit_job.yaml` (new)
- `nautilus/Dockerfile.blue2`, `nautilus/build_blue2.sh` (new)
- `papers/bbp/prompts/bbp_fits_600nm.md`

#### 5. The check on Nautilus found incomplete fits; fixed (prompt 4) (2026-12-26)

Run on `profx`. Model: Opus 5.6. The image `pab:2.1.0-blue2` was built and
pushed, and `pab-blue-check` ran on the 50 matchups of the slice. **The full
job was not started. The fix waits for your commit.**

**What worked**

- **The resume.** I deleted the pod after 23 logged fits. The second pod
  started from the checkpoint and ended with 50 fits and 50 chain files.
- **The order of the copies.** No fit was without its chain file.
- `/data/v2/` and the staged database did not change.

**What failed: 12 of the 50 fits have no results**

- They have a row in `fits` and none in `fit_results`. The job reported
  success, because my closing gates did not look for this. A resume skips
  every fit with a `fits` row, so they would never have been repaired.
- **The cause, in two steps.** The 300 MB snapshots overloaded the local disk
  of the node: a write took about 10 s, not 0.1 s. During a snapshot the
  database was locked for more than the 5 s that SQLite waits, and the save
  of a fit failed (21 times over both pods). The failed `fits` row stayed
  pending, and the save of the next fit wrote it without its results.
- **The release is not affected.** All 15,971 fits of v2.1 have their 12
  results, as do those of 2.0 and 2.0.1. The log of the v2.1 run has no such
  error.
- The slice of prompt 3 is not affected either: all 50 fits have their 12
  results.

**The fix**

- **PAB:** the rows of a fit are saved in one transaction, whole or not at
  all (`Store.transaction`). A write that fails is undone at once.
- **The job:** `/scratch` is in memory, so the snapshots do not touch the
  node's disk. The live database is in WAL mode, where a snapshot does not
  lock out the process that saves the fits.
- **The gates:** every fit must have its 12 results, at the start of a resume
  and at the end. The number of failed saves is printed.

**Tested on `profx`**

- **The suite passes:** 606 passed, 1 skipped, with 4 new tests. One repeats
  the failure: a locked database, then the save of another fit.
- **The script in the image,** with the fix mounted in, killed and resumed as
  before, with a checkpoint every 10 s: 8 of 8 fits, all with 12 results, no
  failed save, 0.1 s or less per write.

**The time per fit**

- After the JAX compilation: 116 s (median of 9 fits, 65–121 s), with 25
  workers on an AMD EPYC 9375F. With it: 132 s.
- **Estimate for 2,730 fits on 50 workers:** 1.8 h at that rate, 3.7 h at the
  244 s of the v2.1 run on an older processor.
- CephFS took 4.3 and 4.6 MB/s in the write tests. The chain files need about
  0.5 MB/s. One copy of the database takes about 1 min.

**Next, after your commit:** build `pab:2.1.0-blue3` (on `:2.1.0-blue`, as
before) and repeat the check as `pab-blue-check2`, in `/data/blue_fits/check2/`.
Do not use the fits in `/data/blue_fits/check/`.

**Files for you to commit**

- `pab/tests/test_fit_atomic_write.py`
- `nautilus/blue_check_job.yaml`
- `papers/bbp/prompts/bbp_fits_600nm.md`

The rest of the fix is already in your commit `49792c8`.

#### 6. The second check is clean; the full job waits for your go-ahead (prompt 4) (2026-12-26)

Run on `profx`. Model: Opus 5.6. Image `pab:2.1.0-blue3`, with PAB
`dbc587e` and everything else as in `:2.1.0-blue`. Job `pab-blue-check2`.

- **50 of 50 fits, all with their 12 results and their chain file.** No save
  failed. A write took 0.1–0.2 s.
- **The resume works.** I deleted the pod after a checkpoint of 25 fits. The
  second pod, on another node, started from those 25 and made the other 25.
- `/data/v2/` did not change. Memory: 12.7 GB at the peak, for 25 workers.

**The time per fit depends on the node**

| node | after the compilation | first fit of a worker | 2,730 fits, 50 workers |
|---|---|---|---|
| AMD EPYC 9375F (first check) | 116 s (n = 9) | 132 s | 1.8 h |
| AMD EPYC 7713 | 189 s (n = 24) | about 200 s | 2.9 h |
| Intel Xeon Gold 6138 | not measured | up to 452 s | under 7 h |

- **Estimate: 2–3 h on an AMD node, up to 7 h on a slow one.** The rates are
  from 25 workers. 50 on one node may be slower. The job stops after 24 h.
- A checkpoint takes about 1 min, nearly all of it the copy of the database.
  A stop loses at most the last 3 min or so of fits; they are made again.

**The commands**

```
N=sea-meets-the-stars
kubectl apply -f nautilus/blue_fit_job.yaml                  # start
kubectl -n $N logs -f job/pab-blue-fit                       # follow the log
kubectl -n $N logs job/pab-blue-fit | grep checkpoint | tail -1   # fits saved so far
kubectl -n $N delete job pab-blue-fit                        # stop; apply again to resume
```

#### 7. The blue fits are on `profx`; "bbp700" in the database is bbp(588) (prompt 5) (2026-12-26)

Run on `profx`. Model: Opus 5.6. I found no new answers from you in this
doc. No question was open.

**The job**

- **2,730 of 2,730 fits, none failed,** so there was nothing to retry.
- **The old rows are unchanged.** All eight tables of the copied database,
  without the blue fits, equal those of `$PAB_DATA_DIR/v2/pab.db` row by row.
  That includes the 2.0 and 2.1 fits.
- **`/data/v2/` did not change** (size, time and sha256 of `pab.db`; count and
  time of `fit_chains`), nor did `v2/pab.db` on `profx`.

**The copy,** in `$PAB_DATA_DIR/scrutinize/blue_fits/`

- `pab.db`, sha256
  `9c10f4e34e0ba34eb5017adb9ced8b0603acda85441a8b5faa38b71167a85358` on both
  sides, and `fit_chains/` with 2,730 files.
- **The sha256 of every file agrees with the PVC.** The first pass lost 266
  files and cut 19 short, because connections dropped. They were fetched again.
  The list is in `SHA256SUMS`.
- Every chain file has the 76 bands at 400–588 nm, finite values, and the Rrs
  of the v2.1 fit.

**"bbp700" in the database is not bbp(700) for a blue fit**

- `extract_quantities` (`pab/fit/run.py`) takes 700 nm at the nearest
  *fitted* band. For a blue fit that is 588 nm. The database value equals the
  chain's bbp(588) to 5 × 10⁻⁷, and bbp(700) is lower: by 23 % in the median,
  2–29 % over the fits. `anw700` has the same fault.
- **Read from the database, R would be too high,** and the test of prompt 7
  would be wrong. bbp(700) must come from the chains.
- **Nothing done so far is affected.** `blue_table.py` and `blue_check.py`
  compute bbp(700) from B_nw and β. The standard fits have a band at 699 nm:
  their error is below 0.3 %.
- I did not change the database, so that it stays identical to the PVC's.

**Do the fits repeat?**

- **The 16 pilot cycles agree with the laptop:** R differs by +0.01 posterior
  half-widths in the mean, 0.14 rms, 0.25 at most. The laptop's pilot fits can
  be overwritten.
- **49 of the 50 fits of the slice agree** with prompt 3: rms 1.8 %, at most
  6.5 %. The other, 3901583/33, differs by 39 %. Its bbp(700) is barely
  constrained (16–84 % interval of 1.6 dex).

**For prompt 6**

- In 30 blue fits the walkers of the chain disagree by more than a factor of 2
  in bbp(700). In the standard fits of the same matchups there are 23. Such
  chains have not converged. Their number by zone, near and far belongs in the
  quality table.
- In 34 blue fits the first least-squares step did not converge. The MCMC runs
  all the same.

**To copy the folder to the laptop,** run there (3.4 GB; the host name is that
of `profx` as your laptop knows it):

```
rsync -avP --exclude slice/ \
    xavier@profx:/home/xavier/Oceanography/data/Color/PAB/scrutinize/blue_fits/ \
    $PAB_DATA_DIR/scrutinize/blue_fits/
cd $PAB_DATA_DIR/scrutinize/blue_fits && sha256sum -c --quiet SHA256SUMS
```

This replaces the laptop's `pab.db`, and with it the rows of the check fits
(`2.1-check…`). Their chain files, `blue_table_pilot.csv` and the other pilot
files stay.

**Question**

**B14. Shall I correct the 700 nm values in PAB?** The fix: compute `bbp700`
and `anw700` at 700 nm itself when the window does not reach it. The blue
database would then need its values recomputed from the chains (minutes, no new
fits), and would no longer be identical to the PVC's. Prompts 6–10 do not need
it, since they use the chains. I recommend the fix before any wider use of
`--wave-max`, and in particular before a v2.2.

**Your answer:**  Yes, correct the values

**Files for you to commit**

- `papers/bbp/Analysis/py/blue_verify.py` (new): the checks above.
- `papers/bbp/prompts/bbp_fits_600nm.md`

#### 8. The table, the quality of the blue fits, and the rule for the test (prompt 6) (2026-12-26)

Run on `profx`. Model: Opus 5.6. You answered B14 (yes, correct the values), so
I did that first. No comparison with Argo was made: Argo bbp(700) was used only
to count the oligotrophic subset.

**B14: bbp700 and anw700 are now at 700 nm**

- **In PAB:** `extract_quantities` evaluates the model at 700 nm when no fitted
  band lies within 5 nm of it. The standard window ends at 699 nm and keeps its
  values, so nothing in v2.1 changes. The tests pass: 608 and 1 skipped, 2 new.
- **In the blue database:** `blue_fix700.py` recomputed all quantities from the
  chains. The others repeat to 6 × 10⁻⁷. Only `bbp700` and `anw700` were
  replaced, 5,460 values. All older rows still equal `v2/pab.db`.
- **The new sha256 of `pab.db`** is
  `fc192278977d9e4f9dd77cadd3f783f49dd5fef5145aa77c84079cb9f6a7480f`, also in
  `SHA256SUMS`. If you have copied the folder to the laptop, run the `rsync` of
  entry 7 again.
- **Not corrected:** the databases on the PVC and in `slice/`. The image
  `pab:2.1.0-blue3` has the old code, so build a new one before any other fit
  with a cut window.

**The table**

- `blue_table.csv`: 2,730 rows, the columns of prompt 2 joined to
  `load_table()`, plus convergence and pile-up at the priors.
- `blue_table_spectra.npz`: the observed Rrs, both fits, and the red prediction
  with its interval.
- `python blue_table.py full` builds both in 1.5 minutes. χ² computed here
  agrees with the database to 2 × 10⁻⁵.

**The quality,** standard → blue fits of the same matchups. The full table is in
`blue_quality_report.txt`, in the store.

| | all | low edge | mid-swath | high edge | near | far (> 50°) |
|---|---|---|---|---|---|---|
| matchups | 2,730 | 699 | 1,061 | 511 | 590 | 605 |
| blue fits that failed | 0 | 0 | 0 | 0 | 0 | 0 |
| median β < 0.05 | 218 → 0 | 17 → 0 | 162 → 0 | 14 → 0 | 114 → 0 | 11 → 0 |
| median β < 0.1 | 546 → 1 | 50 → 0 | 350 → 1 | 65 → 0 | 219 → 0 | 43 → 0 |
| median β > 1.95 | 12 → 4 | 4 → 1 | 5 → 1 | 1 → 1 | 5 → 2 | 4 → 1 |
| β, median | 0.44 → 1.51 | 0.92 → 1.61 | 0.20 → 1.49 | 0.52 → 1.45 | 0.19 → 1.56 | 0.86 → 1.55 |
| β, median width | 0.56 → 0.92 | 0.68 → 0.81 | 0.39 → 0.94 | 0.71 → 1.03 | 0.36 → 0.83 | 0.70 → 0.91 |
| median B_nw at a bound | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| bbp(700), median width (dex) | 0.067 → 0.096 | 0.081 → 0.093 | 0.052 → 0.093 | 0.080 → 0.106 | 0.047 → 0.086 | 0.084 → 0.099 |
| walkers differ by > 2× | 23 → 30 | 14 → 18 | 5 → 5 | 2 → 2 | 1 → 0 | 12 → 19 |
| χ² per band, median | 0.31 → 0.22 | 0.31 → 0.24 | 0.33 → 0.23 | 0.26 → 0.19 | 0.37 → 0.25 | 0.29 → 0.22 |
| χ² per band > 2 | 17 → 12 | 3 → 3 | 6 → 3 | 6 → 4 | 6 → 3 | 1 → 1 |

χ² per band is over the same 76 bands for both fits. Matchups at `iy` 300–500
are in "all" only.

- **β no longer sits at 0.** In the standard fits 20 % lie below 0.1, and 37 %
  of the near ones. In the blue fits it is one fit.
- **β is only weakly constrained in the blue fits.** Its median width is 0.92.
  A flat prior alone would give 1.36.
- **The blue bands are fitted better,** as expected with 60 bands fewer to
  match. The median χ² per band falls by 0.12 near and by 0.07 far.
- **R-hat is above 1.1 in about half of the fits,** both kinds alike (47 % and
  54 %). The chains are short for a strict convergence test. The medians still
  repeat, to 0.14 half-widths in the 16 pilot cycles.

**The rule for the test, fixed now**

- **Left out of both fits:** a matchup whose blue fit has χ² per band above 2.
  There the model does not describe the spectrum. It is 12 matchups of 2,730.
  In the oligotrophic subset it is 1 of 344 near and 0 of 330 far.
- **Only the blue fit's χ² counts.** In 4 of the 5 matchups where only the
  standard fit is poor, the blue fit is good (0.3). Such cases are part of what
  the test measures.
- **Unconverged chains stay in.** 28 of the 30 are among the lowest 2 % in
  bbp(700), and most are far or at the low edge. The spectrum
  hardly constrains so small a bbp. Leaving them out would raise the far median
  and so lower the near-to-far ratio. A median needs only to know that they are
  low.
- **No zone or group is left out.**
- The threshold of 2 is my choice, made without looking at R. 99 % of the blue
  fits are below 1.23. Prompt 7 should also give both numbers without the rule.

**Files for you to commit**

- `pab/tests/test_ref_wave_quantities.py` (new), `docs/fitting.rst`.
  The fix itself, `pab/fit/run.py`, is already in your commit `78127c3`
  ("modis done").
- `papers/bbp/Analysis/py/blue_table.py`, `blue_verify.py`, `blue_fix700.py`
  (new)
- `papers/bbp/prompts/bbp_fits_600nm.md`

**No question is open.** Next is prompt 7, the test.

#### 9. The test: both terms are present (prompt 7) (2026-12-27)

Run on `profx`. Model: Opus 5.6. I found no new answers from you, and no
question was open. Code: `blue_test.py`.

**Outcome: both terms are present.** Without the red bands the near excess
shrinks, but a good half of it stays.

The two numbers, in the oligotrophic subset. 343 near matchups (178 floats) and
330 far ones (186 floats), the same for both fits, with the rule of prompt 6.
Intervals are 95 % bootstrap ranges, resampling floats.

| | standard | blue | change | "red bands drive it" |
|---|---|---|---|---|
| median R near | 2.03 (1.87, 2.15) | **1.44** (1.37, 1.52) | −0.59 (−0.67, −0.47) | below 1.3 |
| median R far (> 50°) | 1.13 (1.05, 1.20) | 0.95 (0.89, 1.02) | −0.18 (−0.24, −0.12) | |
| near / far | 1.79 (1.59, 2.03) | **1.51** (1.38, 1.67) | −0.28 (−0.41, −0.16) | below 1.2 |

- **The first number** lies between 1.3 and 1.7: both terms.
- **The second** stays well above 1.2: the red bands alone do not make the near
  excess.
- **It is not a close call.** All 10,000 resamples give the same outcome.
- **The rule does not matter.** Without it the numbers are 1.44 and 1.51. With
  the unconverged chains left out they are 1.44 and 1.47.

**The table of the test, with the blue fits** (after the rule, so the counts are
up to 3 lower than in Context)

| subset | all: matchups | standard | blue | oligotrophic: matchups | standard | blue |
|---|---|---|---|---|---|---|
| near (`back` < 20°) | 587 | 1.67 | 1.23 | 343 | 2.03 | 1.44 |
| far, `back` > 50° | 604 | 1.00 | 0.85 | 330 | 1.13 | 0.95 |
| low edge | 696 | 1.01 | 0.88 | 408 | 1.14 | 0.97 |
| mid-swath | 1,058 | 1.57 | 1.15 | 573 | 1.92 | 1.37 |
| mid-swath and near | 562 | 1.69 | 1.25 | 326 | 2.08 | 1.46 |
| mid-swath and not near | 496 | 1.43 | 1.07 | 247 | 1.79 | 1.27 |

**How much of the excess goes**

- **Near minus far** falls from 0.89 to 0.48, so 54 % of it stays.
- **Every pattern survives, weaker** (`figs/fig_blue_R_trends.png`): R still
  rises to mid-swath, still falls with `back`, and still falls with Argo
  bbp(700).
- **R falls everywhere, not only near.** The far group and the low edge end
  slightly below 1. A blue R nearer to 1 is therefore not by itself a better
  fit.
- **The fall follows the size of R, not the geometry**
  (`figs/fig_blue_R_vs_R.png`). At the same standard R, near and far fall by
  nearly the same factor: 0.70 and 0.69 at R of 1.8–2.4, 0.75 and 0.74 at
  1.4–1.8, 0.96 and 0.99 at 0.6–1.0. The near group falls more because its R is
  higher.

**Where the change comes from.** bbp(700) = B_nw (6/7)^β. In the near group
bbp(700) falls by a factor 0.73 (median per matchup). B_nw gives 0.86 of it and
the steeper β 0.84. In the far group it is 0.83, from 0.91 and 0.93.

- So about half of the near change comes through β, which carries the blue fit
  from 588 to 700 nm. The blue fits constrain β weakly (entry 8), so this half
  depends on the power law and the prior more than on data.

**Δbb near backscatter,** R = 1 + Δbb/bbp and its variants, as in
`additive_offset_report.md` §2 (near group, 560 matchups, 4 or 3 degrees of
freedom)

| | standard | blue |
|---|---|---|
| additive: Δbb (10⁻⁴ m⁻¹), χ² | 5.0 ± 0.2, 20.5 | 1.8 ± 0.1, 115.5 |
| median PACE − Argo (10⁻⁴ m⁻¹) | 5.2 (4.7, 5.4) | 1.7 (1.6, 1.8) |
| additive with a scale g: Δbb (10⁻⁴ m⁻¹) | 7.3 ± 0.6 | 4.6 ± 0.3 |
| its g, χ² | 0.81 ± 0.04, 2.8 | 0.75 ± 0.02, 6.0 |

- **The purely additive model fails for the blue fits.** Their R falls below 1
  at high bbp (0.93), which no positive Δbb can give. Its 1.8 × 10⁻⁴ is too low
  to be read as the offset.
- **With a scale it fits,** and Δbb falls from 7.3 to 4.6 × 10⁻⁴ m⁻¹: 63 %
  stays. That agrees with the ratio of medians.

**What this does and does not say**

- The offset near backscatter also acts through the blue and green bands. That
  fits the known near − far offset of Rrs(555).
- It does not say that the red Rrs are wrong. The red bands could also raise
  bbp because the model fails there. Prompt 8 looks at that.

**Files for you to commit**

- `papers/bbp/Analysis/py/blue_test.py` (new)
- `papers/bbp/figs/fig_blue_R_vs_R.png`, `papers/bbp/figs/fig_blue_R_trends.png`
  (new)
- `papers/bbp/prompts/bbp_fits_600nm.md`

`blue_test_report.txt`, with all numbers, is in the store. **No question is
open.** Next is prompt 8, the red difference.

#### 10. The red difference: positive everywhere, and it follows the scan pixel (prompt 8) (2026-12-27)

Run on `profx`. Model: Opus 5.6. I found no new answers from you, and no
question was open. Code: `blue_red.py`. The 2,718 matchups of the test, i.e.
with the rule of prompt 6. Units are 10⁻⁵ sr⁻¹ and intervals 95 %, resampling
floats, unless said otherwise.

**Outcome**

- **The red Rrs are higher than the blue fit predicts in 90 % of the
  matchups,** by 7.5 in the median, or 37 %. This holds in every zone, and near
  and far alike.
- **On top of that level, the difference follows the scan pixel and not
  `back`.** It is about 4–5 higher at `iy` > 500 than at the low edge.
- **Most results support the first column** of "What the two readings predict",
  an error of the red detector. The size of the level does not settle that: a
  model that is too dark in the red would look the same.

**Distribution** on the red continuum (618–672 nm)

| | matchups | red difference, median (16, 84 %) | > 0 | observed / predicted | standard fit's own residual |
|---|---|---|---|---|---|
| all | 2,718 | 7.5 (1.7, 15.1) | 90 % | 1.37 | 5.3 |
| low edge | 696 | 6.1 (0.5, 13.1) | 87 % | 1.32 | 4.8 |
| mid-swath | 1,058 | 8.8 (3.0, 17.7) | 94 % | 1.41 | 5.9 |
| high edge | 507 | 8.1 (2.1, 15.7) | 90 % | 1.41 | 6.3 |
| near | 587 | 8.4 (2.7, 18.2) | 94 % | 1.39 | 5.6 |
| far, `back` > 50° | 604 | 6.8 (0.5, 14.2) | 87 % | 1.34 | 5.2 |
| oligotrophic | 1,522 | 8.0 (2.1, 14.8) | 92 % | 1.45 | 6.2 |

- **Against the standard fits:** over all 60 red bands the mean residual is
  +0.42σ in the standard fits, as in `beta_bbp.md`, and +0.63σ in the blue
  ones. So the standard fit removes only about a third of the red difference by
  raising bbp. The rest stays as its known red residual.

**Against `iy`, `back`, the date and the red level**
(`figs/fig_blue_red_difference.png`)

- **Date:** no trend (ρ = −0.05).
- **Red level:** a strong rise with the observed red Rrs (ρ = +0.74). Part of
  it is built in, since the observed Rrs is in both. Against the predicted level
  ρ is +0.35.
- **R:** the difference correlates with the standard R (ρ = +0.67) and less with
  the blue R (+0.54).

**`back` or the scan pixel?**

| comparison | all matchups | within floats | supports |
|---|---|---|---|
| mid-swath: near − not near | −0.5 (−1.4, +0.6) | −0.1 (−2.6, +3.6) | scan pixel |
| not near: mid-swath − low edge | – | +2.7 (+0.5, +5.5) | scan pixel |
| `back` > 40°: mid-swath − low edge | +6.3 (+4.5, +8.8) | – | scan pixel |
| `back` > 40°: high edge − low edge | +4.4 (+1.6, +9.6) | – | scan pixel |

- **A joint fit in `back` and `iy`, with a constant per float,** gives
  +4.4 (2.7, 6.1), +5.0 (3.3, 6.7) and +3.8 (2.2, 5.3) for `iy` 500–750,
  750–1000 and above 1000, relative to the low edge. For `back` < 20° it gives
  −1.4 (−3.7, +0.6), relative to `back` > 50°.
- **In the oligotrophic subset** the third and fourth rows have the same sign
  but are not significant: +3.4 (−0.8, +8.0) and +1.9 (−0.2, +5.7), with 28 and
  16 matchups.
- **The effect is small against the scatter.** `iy` and `back` together explain
  5 % of the variance within floats.

**The rows of "What the two readings predict"**

| row | result | column it supports |
|---|---|---|
| R of the blue fit near backscatter | 2.03 → 1.44, neither 1 nor unchanged (entry 9) | both |
| observed minus predicted red Rrs | positive in every zone, follows `iy`, not `back`; no trend with the date | red detector |
| R at the low edge | 1.14 → 0.97: it falls | red detector, "if the red error is everywhere" |

**Its spectrum** (`figs/fig_blue_red_spectrum.png`)

| λ (nm) | near | far | near − far, observed Rrs | of that, not predicted |
|---|---|---|---|---|
| 620 | 7.7 | 3.5 | 15.5 | 7.9 |
| 640 | 8.5 | 5.3 | 12.5 | 6.6 |
| 660 | 10.6 | 8.6 | 9.0 | 4.8 |
| 672 | 7.7 | 7.4 | 6.0 | 2.2 |
| 699 | 5.5 | 4.0 | 5.2 | 3.2 |

The last two columns are paired within the 34 floats of
`additive_offset_report.md` §4. The first two compare groups of different
floats.

- **The near group's difference looks like a constant,** 8.3 over the 14
  gas-free bands at 613–672 nm, with 9 % left over. A scale of the prediction
  leaves 35 %, the near − far offset 42 %. Beyond 673 nm it drops to 5–7.
- **The far group fits no shape well.** It rises from 3.5 at 620 nm to 8.6 at
  660 nm. A constant is again the best of the three, with 34 % left.
- **Near − far within floats looks like the offset of §4,** scaled by 0.52,
  with 8 % left. So the blue fit predicts about half of the red offset near
  backscatter, and half is extra. On the continuum the extra half is 4.9
  (1.5, 6.4).
- **Near is always mid-swath and far mostly the low edge,** so by the joint fit
  above that extra half belongs to the scan pixel.
- **The O₂ bands at 630 and 688 nm** stand out with opposite signs near and far:
  the gas-band residuals of `red_scan_report.md` §5.

**The interval of the prediction**

- **The observed continuum lies inside the 16–84 % interval in 4 % of the
  matchups** (68 % expected), and above it in 88 %.
- **That interval holds only the uncertainty of the fit's parameters,** 0.7 in
  the median. Adding the noise of the observed Rrs gives 18 % within 1σ if the
  12 bands are independent (noise 2.9) and 67 % if their errors are the same
  (noise 10.2).
- One matchup alone therefore does not show a difference if the errors are
  shared between bands. The sample does, because it is one-sided.

**What this does not separate**

- **Detector or model.** A forward model too dark in the red (water absorption,
  Raman scattering) could give a positive level everywhere. It would not follow
  the scan pixel. So the scan-dependent part, about 4–5, points to the
  measurement or its atmospheric correction. The common level, about 5–6, could
  be either.
- **View angle.** The low and the high edge have similar view angles and differ
  by 3.8, so view angle alone does not explain it.

**Files for you to commit**

- `papers/bbp/Analysis/py/blue_red.py` (new)
- `papers/bbp/figs/fig_blue_red_difference.png`,
  `papers/bbp/figs/fig_blue_red_spectrum.png` (new)
- `papers/bbp/prompts/bbp_fits_600nm.md`

`blue_red_report.txt`, with all numbers, is in the store. **No question is
open.** Next is prompt 9, what the blue fit loses.

#### 11. What the blue fit loses: precision and the level at 700 nm (prompt 9) (2026-12-27)

Run on `profx`. Model: Opus 5.6. I found no new answers from you, and no
question was open. Code: `blue_loss.py`. The 2,718 matchups with the rule of
prompt 6. Intervals are 95 %, resampling floats.

**Outcome**

- **The blue fit loses precision, mostly in β.** bbp(700) is known to ±12 %
  instead of ±8 %.
- **It does not lose agreement with Argo.** In the far group its scatter is
  smaller than that of the standard fit.
- **The absolute level at 700 nm depends on β, and so partly on the prior.**
- **The near / far ratio of the test does not depend on β.** It is 1.51 to 1.53
  whichever way β is treated.

**Widths** (16–84 % interval, medians, standard → blue;
`figs/fig_blue_widths.png`)

| | log₁₀ bbp(700) (dex) | log₁₀ B_nw (dex) | β |
|---|---|---|---|
| all | 0.067 → 0.096 | 0.046 → 0.056 | 0.56 → 0.92 |
| near | 0.047 → 0.086 | 0.035 → 0.049 | 0.36 → 0.83 |
| far, `back` > 50° | 0.084 → 0.099 | 0.057 → 0.063 | 0.70 → 0.91 |
| oligotrophic, near | 0.050 → 0.089 | 0.037 → 0.050 | 0.33 → 0.79 |
| oligotrophic, far | 0.093 → 0.099 | 0.060 → 0.065 | 0.69 → 0.82 |

- **bbp(700) is wider in 76 % of the matchups,** by 1.4 times in the median.
- **The flat prior of β alone has a width of 1.36.** Many blue fits come close
  to it.
- **bbp is best known near 560 nm in both fits:** 0.044 and 0.051 dex. At
  700 nm the blue fit is twice as uncertain as there.
- **Near, the standard fit is narrow because β sits at its floor,** which is
  not a gain in knowledge.

**Amplitude or slope?** Change of log₁₀ bbp(700), blue minus standard, medians

| | total | from B_nw | from β | share of β |
|---|---|---|---|---|
| oligotrophic, near | −0.138 (−0.144, −0.131) | −0.063 (−0.068, −0.060) | −0.076 (−0.079, −0.069) | 55 % |
| oligotrophic, far | −0.083 (−0.103, −0.064) | −0.042 (−0.051, −0.032) | −0.033 (−0.042, −0.024) | 44 % |
| near minus far | −0.055 (−0.079, −0.031) | −0.021 (−0.034, −0.012) | −0.042 (−0.053, −0.031) | |

- Both parts lower bbp(700) in both groups. The near group's extra fall comes
  mostly from β, which leaves its floor.

**Scatter against Argo** (half of the 16–84 % range of log₁₀ R)

| | matchups | standard | blue | blue − standard |
|---|---|---|---|---|
| far, all bbp | 604 | 0.250 (0.227, 0.278) | 0.196 (0.170, 0.220) | −0.054 (−0.071, −0.040) |
| far, oligotrophic | 330 | 0.276 (0.247, 0.310) | 0.204 (0.180, 0.245) | −0.072 (−0.089, −0.049) |

- **It is not only a compressed range.** The rank correlation with Argo, which
  is blind to that, also rises: 0.49 → 0.56, by +0.07 (0.06, 0.09).
- **So the red bands add scatter to bbp(700)** beyond what the fit's
  uncertainty covers.
- **The posterior is not the limit.** Its half-width is 0.05 dex against a
  scatter of 0.20. The rest is Argo, the match in space and time, and errors of
  Rrs and model.

**600 nm (B2 b) and a fixed β (B2 c), from the chains we have**

- **600 nm:** B_nw over Argo bbp(700). A fixed slope for Argo moves all values
  by one factor, so spread and near / far need no slope.
- **Fixed β:** only the posterior samples with β within 0.1 of 1. That is the
  posterior of a fit with β held there. 96 % of the blue fits have enough
  samples.

| blue fits, oligotrophic | median R near | median R far | near / far | scatter, far |
|---|---|---|---|---|
| bbp(700), own β (the test) | 1.44 | 0.95 | 1.51 (1.39, 1.67) | 0.204 |
| bbp(700), β = 1 | 1.62 | 1.06 | 1.53 (1.39, 1.69) | 0.213 |
| B_nw / Argo bbp(700), at 600 nm | 1.83 | 1.22 | 1.51 (1.37, 1.66) | 0.208 |

- **The second number of the test stands without the extrapolation.** This
  answers the caution of entry 9: the *level* of the blue R depends on β, the
  near excess relative to far does not.
- **The first number does move with β,** from 1.44 to 1.62 at β = 1. Both lie
  between 1.3 and 1.7, so the outcome is the same.
- For the standard fits the ratio is 1.79 at 700 nm and 1.64 at 600 nm. Fixing
  β from their chains does not work: only half of the near fits have samples
  near β = 1.

**Is the blue bbp(700) usable on its own?**

- **Yes, for relative differences:** between places, dates and geometries. It
  follows Argo better than the standard fit does.
- **Not for the absolute level at 700 nm** to better than about 10–15 %. Holding
  β at 1 instead raises it by that much, and nothing in the blue bands decides.
- **It still carries the near-backscatter excess,** about 1.5.

**Later prompts?**

- **600 nm (B2 b): not needed.** The table above answers it.
- **Fixed β (B2 c): no new fits for this question.** It would matter if the cut
  were adopted for a release, where a tighter prior on β would halve the width
  of bbp(700) (0.096 → 0.048 dex) and fix its level by choice. The chains can
  show the effect of any such prior first. This belongs with the v2.2
  recommendation of prompt 10.

**Files for you to commit**

- `papers/bbp/Analysis/py/blue_loss.py` (new)
- `papers/bbp/figs/fig_blue_widths.png` (new)
- `papers/bbp/prompts/bbp_fits_600nm.md`
- from prompt 8, still uncommitted: `blue_red.py`,
  `fig_blue_red_difference.png`, `fig_blue_red_spectrum.png`

`blue_loss.csv` and `blue_loss_report.txt` are in the store. **No question is
open.** Next is prompt 10, the report.

#### 12. The report is written (prompt 10) (2026-12-27)

Run on `profx`. Model: Opus 5.6. I found no new answers from you, and no
question was open.

- **The report:** `papers/bbp/Analysis/bbp_fits_600nm_report.md`, with the six
  figures of prompts 2 and 7–9.
- **The changes to earlier statements** are in its §6: the five statements of
  "What we know so far", and the sentence "R is set mostly by the red end of the
  fit" of `atmospheric_corrections_report.md` §12, with a suggested text. I
  edited neither that report nor "What we know so far".
- **One thing is new against entry 10.** The red difference common to all
  geometries looks more like a model too dark in the red than like an error of
  PACE. At 667 nm, far from backscatter, PACE is 1.52 times the blue fit's
  prediction but only 1.03 times MODIS (`modis_compare_report.md` §5).

**Recommendations** (reasons in §7 of the report)

- **All 15,971 matchups: not now.** The sample has answered the question. The
  rest would take about 24 h on one node.
- **The cut as v2.2: not yet.** Half of the near excess stays, the level of
  bbp(700) would rest on the prior of β, and the red bands may not be at fault.

**Question**

**B15. Shall I run the MODIS test next?** It compares MODIS Rrs(667) with the
blue fit's prediction, far from backscatter, at the MODIS matchups. If MODIS is
as far above the prediction as PACE, the model is too dark in the red, and the
cut is not the remedy. It needs no new fits and no download. I recommend it
before any decision on v2.2. If you agree, I will write it as prompt 11.

**Your answer:**  Yes, create a prompt 11 and I will then ask you to execute it.

**Files for you to commit**

- `papers/bbp/Analysis/bbp_fits_600nm_report.md` (new)
- `papers/bbp/prompts/bbp_fits_600nm.md`
- from prompts 8 and 9, still uncommitted: `blue_red.py` and `blue_loss.py` in
  `papers/bbp/Analysis/py/`; `fig_blue_red_difference.png`,
  `fig_blue_red_spectrum.png` and `fig_blue_widths.png` in `papers/bbp/figs/`

#### 13. The MODIS test: not settled, but PACE alone is excluded (prompt 11) (2026-12-27)

Run on `profx`. Model: Opus 5.6. Code: `blue_modis.py`. The tables are in §4 of
the report. Units are 10⁻⁵ sr⁻¹, ranges 95 %, resampling floats.

**Outcome:** s = 0.71 (0.58, 0.99), far from backscatter at 667 nm. By the limits
of the prompt this is **not settled**, because the range crosses 0.75. It lies
wholly above 0.25, so an error of PACE alone is excluded.

- **I expected 0.9 and was wrong.** I had set the far PACE − prediction of the
  whole sample against the PACE − MODIS of the smaller one, and medians do not
  subtract. On the same matchups P − F is 7.1, M − F 5.0 and P − M 1.1.
- **At 678 nm s is 1.29** (1.03, 1.74). In 2024 it is 0.88 (0.58, 1.25) and in
  2025 0.68 (0.42, 1.03) at 667 nm.
- **MODIS is about 5 above the prediction in every zone.**
- **The part that follows the scan is PACE's.** Mid-swath minus low edge: P − F
  +1.8 (0.7, 3.1), M − F −0.4 (−2.3, 1.1). The sample is just large enough: P − M
  is +2.2 (0.5, 5.4).
- **Near backscatter** MODIS sees less, s = 0.38 (0.16, 0.65).
- **The prediction is not off through the blue:** M / P is 1.00 at 547 nm, and the
  rescaled s is 0.71–0.82.
- **645 nm disagrees** (MODIS 5.3 below the prediction). It is a land band, and I
  have no explanation.
- **What the model would need:** 31 % less water absorption at 667 nm. The
  published uncertainty is about 1 % (IOCCG 2018 protocol, Table 1.1), so that is
  excluded. Raman would need six times its size. Still possible: an error shared by
  both sensors' processing, more backscatter in the red than the power law gives,
  or the forward model in strongly absorbing water.

**Changes to the report:** the summary, "Detector or model?" in §4 with a new
figure 6 (the widths are now figure 7), and §7.

**The recommendation on v2.2 does not change: not yet.** But the reason does, and
so does the next step. A cut is not the best candidate. A fit that keeps the red
bands and allows for the mismatch is better: a free additive term beyond 600 nm,
or a larger red uncertainty.

**Question**

**B16. Shall I write a prompt for such a fit?** A pilot on the 16 cycles, with a
free additive red term, then this sample if it works. It changes the fit code, so
you would have commits to make, and the full sample needs Nautilus (about 5 h).

**Your answer:**

**Files for you to commit**

- `papers/bbp/Analysis/py/blue_modis.py` (new)
- `papers/bbp/figs/fig_blue_modis_red.png` (new)
- `papers/bbp/Analysis/bbp_fits_600nm_report.md`
- `papers/bbp/prompts/bbp_fits_600nm.md`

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

### 2026-12-25 (Answers B1–B9 read, doc revised, Prep prompt 1)

Model: Fable 5.2. No fit was run, and no prompts were written.

- **Revised:** new sections "Decisions" and "The test, fixed in
  advance" in Context; definitions of the oligotrophic subset, the red
  prediction and the red difference; the machine line (pilot on the
  laptop, sample on Nautilus).
- **Counted** from `fig_offset.load_table()`: the median R of the
  standard fits by subset. Near and oligotrophic: 2.02 (344 matchups).
  Far (`back` > 50°) and oligotrophic: 1.13 (330). So the far group is
  not at 1, which led to question B10.
- **Checked in the code:** the version is one constant
  (`pab.config.pab_version`), and `make_fit_id` takes it for the end of
  the `fit_id`. The `pab` command has no option for the version or the
  fit window. `nautilus/build_image.sh` has the workstation's paths.
- **Questions:** Q&A/Prep entry 2, B10–B13 (the far group in the test,
  the meaning of the tag, the change to `pab/`, the Nautilus setup).

### 2026-12-25 (Answers B10–B13 read, ten prompts written, Prep prompt 2)

Model: Fable 5.2. No fit was run.

- **Revised:** a second Decisions section in Context (two numbers in
  the test, the tag `2.1-blue`, changes to `pab/` allowed, Nautilus
  from `profx` with `/data/blue_fits/`). The second number of the test
  is now in "The test, fixed in advance". The Code section names the
  store and repeats that git is the user's.
- **Written:** prompts 1–10 under "Prompts/Blue fits", replacing the
  draft plan. Prompts 1–2 are for the laptop, 3–5 for `profx`, 6–10
  for either.
- **Model line:** "Use Opus 5.6", as Prep prompt 2 says. The other
  docs use Opus 5.5.
- **Noted:** a version that is not a number passes through the
  version sorting and the patch overlay of `pab/metrics/compare.py`.
  Prompt 1 checks it.
- **Details:** Q&A/Prep entry 3.

### 2026-12-25 (Fit window and version stamp as options; check against v2.1, Blue fits prompt 1)

Model: Fable 5.2, on the laptop. Details are in Q&A/Blue fits entry 1.

- **Done:** `pab` has `--wave-max` and `--fit-version`. The stamp is a
  new field, `FitConfig.fit_version`. Another window without a stamp is
  refused.
- **Done:** versions with a `-` are variants in
  `pab/metrics/compare.py`. The defaults skip them, and they are never
  patches.
- **Tests:** 18 new, and the whole suite passes (594 passed, 2 skipped).
- **Store:** `$PAB_DATA_DIR/scrutinize/blue_fits/` set up. `v2/` is
  unchanged (size, time and sha256 of `pab.db`; count and newest file
  of `fit_chains`).
- **Check:** standard-window fits of 3902641/33 and 5905505/236 through
  the options agree with v2.1: bbp(700) within 0.26 % and 1.3 %.
- **Learned:** the run-to-run scatter of bbp(700) is about 0.1–0.2 of
  the posterior half-width. An error taken from the scatter of the 16
  walkers is too small by about a factor of two.
- **Learned:** a fit takes about 45 s on the laptop including the JAX
  compilation, against 244 s on Nautilus with 50 workers.
- **Learned:** the laptop's retrieve-or-bust is newer than the v2.1
  image's. The fits agree all the same.
- **Not done:** no commit. The file list is at the end of the Q&A
  entry.

### 2026-12-25 (Pilot: blue fits of the 16 l2gen cycles, Blue fits prompt 2)

Model: Fable 5.2, on the laptop. Details are in Q&A/Blue fits entry 2.

- **Done:** 16 blue fits (`2.1-blue`, 76 bands, none failed), and 16
  standard-window fits of the same cycles for the timing.
- **Done:** `blue_table.py`, with the red prediction from 400 posterior
  draws, and `figs/fig_blue_pilot.png`.
- **Time:** 32 s per blue fit, 34 s per standard fit, on the laptop.
- **Fluorescence:** no effect below 600 nm (10⁻⁶ σ).
- **Found:** in the five near cycles with R > 2 the blue fit lowers R
  by a factor of 0.65–0.70. R stays at 1.5–3.0. The amplitude B_nw
  gives a factor of 0.85 and the slope β a factor of 0.79.
- **Found:** β leaves the floor in every blue fit (1.1–1.8), but its
  posterior is wide (0.79).
- **Found:** observed red Rrs exceeds the blue fit's prediction in 13
  of 16 cycles, by 1.5–2.0 times in seven. Two far cycles at mid-swath
  have as large a red difference as the near cycles. The low-edge far
  cycles of 3902641 have none.
- **Learned:** the pilot shows signs of both readings. It does not
  decide the test, and the test numbers were not computed on it.
- **Open:** whether β of 1.1–1.8 in the blue fits is measured or is
  where a weakly constrained β settles (for prompt 9).

### 2026-12-25 (Nautilus prepared for the blue fits, Blue fits prompt 3, first part)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 3.

- **Done:** tests pass (595 passed, 1 skipped). The PVC has the v2
  database and all 2,730 v2.0 chain files.
- **Done:** `blue_selection.py`, the selection of 2,730 and the slice
  of 50. Both are staged in `/data/blue_fits/` with a copy of the
  workstation's v2 database (sha256 checked).
- **Done:** image `pab:2.1.0-blue` built and pushed. `:latest` and
  `:2.1.0` did not move.
- **Not done:** the slice. `nautilus/blue_slice_job.yaml` waits for the
  user's go-ahead.
- **Learned:** `build_image.sh` does not pin the third-party packages, so
  a rebuild also changes jax and numpy.
- **Learned:** `kubectl cp` of the 300 MB database ran at 55 kB/s.
  Compressed and in 16 parallel pieces it took 2 s.

### 2026-12-25 (Slice of 50 blue fits on Nautilus, Blue fits prompt 3, second part)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 3.

- **Done:** 50 of 50 blue fits, none failed. Memory peak 13.1 GB with 25
  workers. `/data/v2/` is unchanged.
- **Found:** the 16 pilot cycles agree with the laptop: bbp(700) within
  0.16 posterior half-widths (rms) and no bias.
- **Not measured:** the seconds per fit. The `created` stamps follow the
  writes to CephFS, which stalled.
- **Problem:** the job hung in its final database sync (two overlapping
  checkpoints on a slow CephFS). The database was copied from the pod
  with its sha checked, and the job deleted. The yaml has a lock now;
  that version has not been run.

### 2026-12-25 (Blue fits prompt 4 revised after the slice)

Model: Opus 5.6, on `profx`. Nothing was run.

- **Added to prompt 4:** a lock on the checkpoints, chain files on the
  local disk first, a write test of CephFS, the fit time measured in the
  worker, and a short check of the job before the full run.
- **Consequence:** the fit time needs a change in `pab/`, so prompt 4
  now stops for a commit and builds a new image, `pab:2.1.0-blue2`.

### 2026-12-25 (The job for the Matchup Sample, Blue fits prompt 4, first part)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 4.

- **Done:** the time per fit is measured in the worker, and finished fits
  are written as they finish. Suite: 602 passed, 1 skipped.
- **Done:** the job script, the checkpoint with a lock, the yamls of the
  check and of the full run, and a build script for `pab:2.1.0-blue2`.
- **Tested:** the script in the image on `profx`, killed after 4 of 8 fits
  and resumed.
- **Learned:** the odd `created` stamps of the slice came mostly from the
  order in which `build_fits` collected the fits, not from a stalled disk.
  Entry 3 is corrected.
- **Learned:** `build_image.sh` copies the working trees, uncommitted
  changes included. retrieve-or-bust has some now.
- **Not done:** the image, the check on Nautilus and the full run. They
  wait for the user's commit.

### 2026-12-26 (Check of the blue-fit job on Nautilus, Blue fits prompt 4, second part)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 5.

- **Done:** image `pab:2.1.0-blue2`, and the check on 50 matchups. The resume
  after a deleted pod works.
- **Found:** 12 of the 50 fits had no results. A locked database made a save
  fail halfway, and the next save committed the half. The v2.1 release has no
  such fit.
- **Fixed:** a fit is saved whole or not at all; the job works in memory; the
  gates count the results. Suite: 606 passed, 1 skipped.
- **Time per fit:** 116 s with 25 workers, so 1.8–3.7 h for the full run.
- **Learned:** a job can report success with incomplete fits. The gates must
  check the content of the database, not only the number of fits.
- **Not done:** the new image, the second check and the full run.

### 2026-12-26 (Second check of the blue-fit job, Blue fits prompt 4, third part)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 6.

- **Done:** image `pab:2.1.0-blue3`. The check on 50 matchups is clean: all
  fits complete, no failed save, resume after a deleted pod.
- **Time per fit:** 116–189 s on two AMD nodes with 25 workers. The full run
  should take 2–3 h there, and up to 7 h on a slow node.
- **Not done:** the full run. It waits for the user's go-ahead.

### 2026-12-26 (The full blue-fit job is running, Blue fits prompt 4, last part)

Model: Opus 5.6, on `profx`. You gave the go-ahead.

- **Started:** `pab-blue-fit`, image `pab:2.1.0-blue3`, 2,730 matchups, 50
  workers. The fits began at 17:48 on 26 December (PST).
- **At 17:56:** all startup checks passed. 50 fits written, none failed, 48
  of them saved on the PVC with their chain files. Writes take 0.3 s or less.
- **Time:** the first fits took 319–409 s, compilation included, on an AMD
  EPYC 7713. With 25 workers the same processor took about 200 s, so 50 on
  one node are slower. The run may need 3–5 h, not the 2–3 h of entry 6.
- **Next:** prompt 5, when the log ends with `BLUE_FIT_DONE rc=0 gates=0`.

### 2026-12-26 (The full blue-fit job is done, Blue fits prompt 4 complete)

Model: Opus 5.6, on `profx`.

- **Done:** `pab-blue-fit` ended at 22:56 PST with
  `BLUE_FIT_DONE rc=0 gates=0`. 2,730 of 2,730 blue fits, none failed.
- **Gates:** every fit has its 12 results, the 600 nm window, a replayed
  spectrum and its chain file. The database passes the integrity check.
- **`/data/v2/` did not change** (size, time and sha256 of `pab.db`, count and
  time of `fit_chains`).
- **Time:** 5 h 08 min of fitting. A fit took 329 s (median of 2,680, without
  the compilation) with 50 workers on an AMD EPYC 7713. Memory peak: 34.7 GB.
- **Learned:** with 50 workers a fit took 1.7 times as long as with 25 on the
  same type of processor (189 s). A check with fewer workers underestimates
  the time.
- **On the PVC,** in `/data/blue_fits/`: `pab.db` (316 MB), `fit_chains/`
  (2,730 files) and `blue_fit.log`. Not yet copied down.
- **Next:** prompt 5.

### 2026-12-26 (The blue fits brought back, Blue fits prompt 5)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 7.

- **Done:** the database and 2,730 chain files are on `profx`. The sha256 of
  every file agrees with the PVC. Old rows and `/data/v2/` are unchanged.
- **Done:** `blue_verify.py`. The 16 pilot cycles agree with the laptop.
- **Found:** the `bbp700` of a blue fit in the database is bbp(588), about 23 %
  above bbp(700). The chains are right. A line in prompt 6 warns of it.
  Question B14 asks about a fix in PAB.
- **Learned:** large copies with `kubectl exec` can drop files or cut them
  short. Only a sha256 per file shows it.
- **Next:** prompt 6, on either machine.

### 2026-12-26 (Table and quality of the blue fits, Blue fits prompt 6)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 8.

- **Done (B14):** `bbp700` and `anw700` are at 700 nm for any fit window, in
  PAB and in the blue database. v2.1 values do not change.
- **Done:** `blue_table.py full`, the table and spectra of the 2,730 matchups,
  and the quality report by zone, near and far.
- **Found:** no blue fit failed, none has β below 0.05 (218 standard fits do),
  none has B_nw at a bound.
- **Rule for the test:** leave out a matchup if χ² per band of its blue fit is
  above 2 (12 matchups). Unconverged chains stay in.
- **Learned:** the unconverged fits are nearly all those with the lowest
  bbp(700). Leaving them out would have biased the test.
- **Next:** prompt 7. No R of the blue fits has been looked at beyond the 16
  pilot cycles.

### 2026-12-27 (The test of the blue fits, Blue fits prompt 7)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 9.

- **Outcome: both terms are present.** Oligotrophic subset, standard → blue:
  median R near 2.03 → 1.44, near / far 1.79 → 1.51. The thresholds were 1.3
  and 1.2. All bootstrap resamples agree.
- **Done:** `blue_test.py`, the table with both fits, Δbb of both, and two
  figures.
- **Learned:** R falls everywhere, by a factor that depends on R and not on
  the geometry. About half of the near change comes through β, which the blue
  fits constrain weakly.
- **Learned:** R = 1 + Δbb/bbp alone does not fit the blue fits. With a scale,
  Δbb goes from 7.3 to 4.6 × 10⁻⁴ m⁻¹.
- **Next:** prompt 8, the red difference.

### 2026-12-27 (The red difference, Blue fits prompt 8)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 10.

- **Done:** `blue_red.py`, the distribution, the drivers and the spectrum of
  observed minus predicted red Rrs, and two figures.
- **Found:** the red Rrs are above the prediction in 90 % of the matchups, by
  7.5 × 10⁻⁵ sr⁻¹ (37 %) in the median, in every zone.
- **Found:** the difference follows the scan pixel (+4 to +5 × 10⁻⁵ at
  `iy` > 500 against the low edge) and not `back`.
- **Found:** the blue fit predicts about half of the red near − far offset.
- **Learned:** near and far groups hold different floats. Pairing within floats
  changed near − far from 1.6 to 5.3 × 10⁻⁵ sr⁻¹.
- **Not separated:** a detector error and a model too dark in the red, for the
  part common to all zones.
- **Next:** prompt 9, what the blue fit loses.

### 2026-12-27 (What the blue fit loses, Blue fits prompt 9)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 11.

- **Done:** `blue_loss.py`: widths, the split between B_nw and β, the scatter
  against Argo, and `fig_blue_widths.png`.
- **Found:** bbp(700) is known to ±12 % instead of ±8 %. β is barely
  constrained.
- **Found:** the blue fits scatter less against Argo in the far group, 0.196
  against 0.250 dex, and correlate better.
- **Found:** near / far is 1.51–1.53 with the fit's own β, with β = 1 and at
  600 nm. The test does not hang on the extrapolation.
- **Learned:** a fixed β can be read from the chains by keeping the samples near
  it. No new fits are needed.
- **Next:** prompt 10, the report.

### 2026-12-27 (The report on the blue fits, Blue fits prompt 10)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 12.

- **Done:** `papers/bbp/Analysis/bbp_fits_600nm_report.md`.
- **Conclusion:** the red bands cause part of the near-backscatter excess in
  bbp(700). About half stays without them.
- **Recommended:** no blue fits of all 15,971 matchups now, and no v2.2 with the
  cut yet.
- **Learned:** PACE and MODIS agree at 667 nm far from backscatter, so the red
  difference common to all geometries may be the model's. Question B15 proposes
  a test.
- **Next:** your answer to B15. All ten prompts are done.

### 2026-12-27 (B15 answered, prompt 11 written)

Model: Opus 5.6, on `profx`. Nothing was run beyond counting the sample.

- **You agreed to B15,** so prompt 11 is written under "Prompts/Blue fits": the
  MODIS Rrs(667) against the blue fit's prediction, far from backscatter.
- **Checked:** all 834 MODIS matchups have a blue fit. 831 pass the rule, 186 of
  them far and 177 near. The bands, the band weights and the predicted spectra
  are on `profx`.
- **The limits of the test are written in the prompt.** They were set knowing
  that PACE and MODIS agree at 667 nm in the far group, so the result is partly
  expected.
- **Next:** prompt 11, when you ask for it.

### 2026-12-27 (The MODIS test of the red difference, Blue fits prompt 11)

Model: Opus 5.6, on `profx`. Details are in Q&A/Blue fits entry 13.

- **Outcome: not settled.** MODIS sees 0.71 (0.58, 0.99) of PACE's excess over the
  blue fit's prediction at 667 nm. PACE alone is excluded.
- **Found:** the part that follows the scan is PACE's. The part common to all
  zones, about 5 × 10⁻⁵ sr⁻¹, is seen by MODIS too.
- **Found:** water absorption cannot explain it.
- **Done:** `blue_modis.py`, one figure, and the report updated (§4, §7, summary).
- **Learned:** medians from different samples must not be subtracted. My
  expectation of 0.9 came from that.
- **Next:** your answer to B16.
