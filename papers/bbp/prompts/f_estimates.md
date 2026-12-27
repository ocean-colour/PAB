# More estimates of `f`, the Rayleigh percentage of the Rrs offset

## Goals

This prompt doc will be used to measure `f` for many more matchups than
the eight pairs run so far, and to find what `f` depends on.

`f` is the size of the additive Rrs offset of a near-backscatter matchup,
written as a percentage of its Rayleigh radiance at 442 nm. It was
measured for eight pairs in
`papers/bbp/Analysis/atmospheric_corrections_report.md`. Five of them need
2.5–4.2 %, and three need less than 1 %. Eight pairs from four floats,
chosen for a large PACE/Argo bbp ratio, are not a sample.

We want to know:

1. How `f` is distributed over an unbiased set of near-backscatter
   matchups.
2. What `f` follows: the sun–view geometry, the scene, the atmosphere or
   the date.
3. How much of the spread of `f` is measurement noise.

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in
retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Every prompt of "Prompts/f estimates" is run on the CA workstation,
`profx` (Q&A/Prep F4 and Prep prompt 2).

Reports, to read before starting. All are in `papers/bbp/Analysis/`:

- `atmospheric_corrections_report.md`: the `l2gen` runs on eight pairs.
  §8 has the offsets, §9 the budget and the conversion to Rrs units, §11
  the visible-only Rayleigh check, §12 the table of `f`, §15 the open
  points. This doc takes up open point 3 there.
- `additive_offset_report.md`: the measurement of the offset over the
  whole sample, and its dependence on `back`.
- `red_scan_report.md`: the scan dependence of the bbp ratio.

Prompt docs that produced them, in `papers/bbp/prompts/`:

- `atmospheric_corrections.md`: Q&A/l2gen entries 3 (the budget), 8 (the
  switches), 10 and 11 (the pair searches, and the workstation runs).
  The section "l2gen on the CA workstation" lists what the workstation
  needs.
- `additive_offset.md` and `scan_angle.md`.

### Definitions

These follow `atmospheric_corrections.md`. Only the ones this doc adds or
uses most are repeated.

- `back`: angle between the pixel-to-sensor and pixel-to-sun directions;
  `back` = 0 is exact backscatter.
- **Near** and **far**: `back` < 20° and `back` > 40°.
- **Pair**: two matchups of one float, a near cycle and a far cycle, with
  nearly the same Argo bbp(700).
- **Offset** of a pair: Rrs(near) − Rrs(far), in sr⁻¹.
- **Rrs units**: a top-of-atmosphere radiance term X becomes
  X_Rrs = X · tg_sol · brdf / (t_sen · Es), so that
  Rrs = Lt′ − Lr − La − TLg − tLf, all in Rrs units (report §9).
- **`f`**: 100 × offset(442 nm) / Lr_Rrs(442 nm) of the near cycle.
- **Lr check**: an `l2gen` run of the near cycle with f·Lr removed at the
  172 Rrs bands through per-band gains, the aerosol retrieval untouched.
  It reports the fraction of the offset removed at 442, 555, 620 and
  672 nm. The fraction at 442 nm is 1.00 by construction.
- R: PACE bbp(700) / Argo bbp(700).
- **`f_442`**: `f` as defined above, from the one band at 442 nm.
- **`f_fit`**: the one percentage of Lr that best fits the offset over
  all gas-free bands from 413 to 586 nm. Its residual says whether the
  offset has the shape of Lr.
- **Control pair**: two far cycles of one float (both at `back` > 50°),
  within the same limits as a real pair. Its `f` should be zero, so the
  scatter of the control pairs measures the noise.
- **Shortcut `f`**: `f` with Lr in Rrs units computed in Python from the
  OCSSW Rayleigh tables, with no L1B file and no `l2gen` run.

### Decisions (Q&A/Prep entry 1)

- **Design (F1):** pairs first. An `f` of single cycles against a
  reference Rrs may be added later as a second column. It is not ruled
  out, and not planned in detail.
- **Limits of a pair (F2):** the limits of prompt 14 of
  `atmospheric_corrections.md`, with the far cycle at `back` > 50° only.
  The pair list must say how many pairs each limit removes.
- **Wavelengths (F3):** the table carries `f_442` and `f_fit`, and the
  Lr check at 555, 620 and 672 nm.
- **Machine (F4):** the CA workstation. Long jobs run in the background
  and must survive a logout. They must be resumable, and write a log
  that shows the progress.
- **L1B files (F5):** delete each L1B file after its baseline, budget
  and Lr check have passed. Keep the par files, the NASA L2 and our
  outputs.
- **Control pairs (F6):** one for every two or three real pairs.
- **Number of pairs (F7):** take every pair that passes the limits,
  without looking at R or at the offset. Report the count before any
  download. The user then decides between all of them and a random
  draw.
- **Comparisons (F8):** `back`, θ_s, θ_v, the scan pixel `iy`, the air
  mass, the date, latitude and region, `aot_865`, `angstrom`, the ABSAER
  flag, the humidity at 925 hPa, wind speed, surface pressure, ozone,
  the cloud fraction in the 101 × 101 box, and the same quantities of
  the far cycle.
- **Shortcut first (F9):** try the shortcut `f` before any new download,
  and test it on the 16 cycles already run.
- **Report (F10):** a new report,
  `papers/bbp/Analysis/f_estimates_report.md`.
- **Models (F10):** Fable writes the prompts. Opus 5.5 runs them.

### Decisions (Q&A/Prep entry 2)

- **Limits of a pair (F11):** near cycle at `back` < 20°, far cycle at
  `back` > 50°, Argo bbp(700) within 20 %, Argo mixed-layer chlorophyll
  within 25 %, and **at most 30 days apart**. A column says whether the
  bbp match is also within 10 %.
- **One pair for each near cycle (F12):** its far cycle is the one
  closest in time. A far cycle may serve more than one near cycle, and
  a flag marks it.
- **Shortcut test (F13):** the shortcut passes if its Lr in Rrs units at
  442 nm is within 2 % of `l2gen` on all 16 cycles already run.
  - **If it passes:** the shortcut `f` for every pair and control pair,
    and `l2gen` with the Lr check for a random 30 pairs only.
  - **If it fails:** `l2gen` for every pair.
- **Disk (F14):** up to 150 GB under `$PAB_DATA_DIR/scrutinize/` on
  `profx`.
- **Background jobs:** `nohup`, a log file, and a status file with one
  line per cycle. A re-run skips the cycles already done.
- **A control pair's `f`** is normalised by the Lr of its earlier cycle.

### What we know so far

From `atmospheric_corrections_report.md` §8, §11 and §12.

| pair | region | `back` near (°) | offset at 442 nm (10⁻⁵ sr⁻¹) | `f` | Lr check at 555/620/672 nm |
|---|---|---|---|---|---|
| 3902641/33–32 | Adriatic | 6.3 | 182 | +3.94 % | 0.87/0.90/0.96 |
| 3902641/41–40 | Adriatic | 17.9 | 149 | +3.37 % | 0.80/0.82/0.96 |
| 3902641/16–15 | Adriatic | 14.1 | 112 | +2.50 % | 0.91/0.93/0.93 |
| 3902641/44–43 | Adriatic | 7.9 | 39 | +0.87 % | 0.63/0.51/0.67 |
| 1902605/309–221 | Ligurian Sea | 15.7 | 216 | +4.23 % | 0.98/1.32/1.72 |
| 5905505/206–236 | Tasman Sea | 11.7 | −50 | −0.88 % | no offset |
| 2902882/96–95 | NW Pacific | 6.4 | 196 | +4.16 % | 1.44/2.39/7.15 |
| 2902882/113–112 | NW Pacific | 12.6 | 17 | +0.38 % | no offset |

- **`f` is not a fixed function of the geometry.** Four pairs of one
  float, at one geometry and within a month, need 3.9, 3.4, 2.5 and 0.9 %.
- **Region, humidity and the aerosol amount do not explain it** in these
  eight pairs.
- **In three pairs one percentage fits every band** from 442 to 672 nm.
  In two it removes too much in the red.
- **The check cannot tell a Rayleigh error from a radiance error** of the
  same size.
- **A pair gives only a difference.** A far cycle that is too low looks
  the same as a near cycle that is too high (Q&A/l2gen L14 and Q&A/Report
  R3 of `atmospheric_corrections.md`, both open).
- **One pair's offset is noisy.** From the two Rrs uncertainties, its 1σ
  is about 50 × 10⁻⁵ sr⁻¹ at 442 nm. With 182 × 10⁻⁵ sr⁻¹ equal to 3.94 %,
  that is about 1.1 % in `f`. So the spread from 0.9 to 3.9 % within
  float 3902641 is under 3σ per pair if the L2 uncertainties are right.

### What an `f` estimate costs today

Measured on the laptop (report §7 and the folders under
`$PAB_DATA_DIR/scrutinize/`).

| item | per cycle |
|---|---|
| L1B granule | 1.7–1.9 GB download |
| NASA L2 files | 0.37 GB |
| ancillary files (MERRA-2, CMC) | 6 MERRA-2 and 1 CMC file, shared between cycles of one day |
| baseline run, 101 × 101 box | about 10 s |
| budget run (writes Lr and the factors) | about 10 s |
| Lr check (optional) | about 10 s |
| folder size, all runs kept | 2.1–2.3 GB |

- **The run time is negligible. The download is the cost.** One hundred
  pairs are 200 cycles: about 400 GB if every L1B file is kept, and far
  less if each is deleted after its budget run.
- **oceandata was unreachable from the laptop for some days in
  December.** It answered again on 19 December.

### How many pairs the sample holds

Counted on 25 December from `fig_offset.load_table()` (2,730 matchups,
577 floats):

| | matchups | floats |
|---|---|---|
| near (`back` < 20°) | 590 | 267 |
| far, `back` > 40° | 1,028 | – |
| far, `back` > 50° | 605 | – |
| near cycles whose float also has a far cycle > 50° | 420 | 146 |
| near cycles whose float also has a far cycle > 40° | 472 | 183 |

These counts have no limit on the days apart or on the match of Argo bbp
and chlorophyll. With the limits of prompt 14 of
`atmospheric_corrections.md` the search gave 53 candidate pairs.

The limits of prompt 14, as coded in `l2gen_humid.py` (`TIERS`,
`CHL_TOL`):

- Argo bbp(700) of the two cycles within 10 % (first tier) or within
  20 % (second tier).
- Argo mixed-layer chlorophyll within 25 %.
- **No limit on the days apart.** The pairs were only sorted by it.
- A third tier, far cycle at `back` > 40°, is dropped here (F2).

### Code and data already in place

- `papers/bbp/Analysis/py/l2gen_run.py`: `download`, `nasa`, `ancnames`,
  `cmc`, `nasaanc`, `run`, `compare` for one cycle.
- `l2gen_budget.py <wmo> <near> <far> run|report`: the budget and `f`.
- `l2gen_switches.py`: `PAIRS`, `lronly` (the Lr check), `table`.
- `l2gen_samescan.py`, `l2gen_humid.py`: the pair searches. `l2gen_humid.py
  prep` downloads and prepares a list of cycles.
- `fetch_anc.sh`: fetches NASA's ancillary files by name.
- `papers/bbp/ocssw_env.sh`: the OCSSW environment (laptop paths).
- Caches under `$PAB_DATA_DIR/scrutinize/`: `switches_f.json`,
  `lr_check_table.txt`, `humid_candidates.csv`,
  `samescan_candidates.txt`, `atmcorr_aerosol_v2.1.csv` (aerosol products
  of all 2,730 matchups), and 16 cycle folders `<wmo>_<cycle>/`.

## Code

- Use Python
- Use matplotlib and/or seaborn
- Have a main() function in the script that calls the other functions.
- Put imports at the top of the script.
- Document the code using docstrings and inline comments.
- Reuse existing code where possible: the `l2gen_*.py` modules above,
  `fig_offset.py` (`load_table`, `power_law`, `gas_free`) and
  `fig_red_scan.py` (`view_angles`, `air_mass`, `binned_boot`).
- Have any figures generated be placed in the `figs/` folder.
- Put new analysis modules in `papers/bbp/Analysis/py/`.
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

1. I have read this prompt doc and answered the questions in the
Q&A/Prep section. Please read my responses, revise the doc where they
call for it.  Then continue the conversation with me.  Do not yet
write the prompts.
Use Fable. Log your work.

2. I have answerd the second round of questions in `Q&A/Prep`.
Read those and then  write a series of prompts under
"Prompts/f estimates". I will then execute them one by one on my workstation.
Use Fable. Log your work.

### f estimates

Run on the CA workstation, `profx`. The prompts follow the Decisions
sections of Context. New modules go in `papers/bbp/Analysis/py/` and
start with `f_`. Caches go under `$PAB_DATA_DIR/scrutinize/f_estimates/`.

1. Build the list of pairs and control pairs. Download nothing.

   - **Check the setup first** and say what is missing: the repository
     is up to date, the `ocean14` environment (or the nearest one),
     `$PAB_DATA_DIR/v2/pab.db`, and the cached tables that
     `fig_offset.load_table()` and `l2gen_humid.load()` need. If data
     are missing, stop and ask me to copy them from the laptop.
   - **Write `f_pairs.py`.** Reuse `l2gen_humid.load()` and `search()`.
     Do not leave out the eight pairs already run; mark them in a
     column.
   - **Real pairs:** the limits of Decisions F11, then one pair for each
     near cycle (F12). Do not use R or the offset anywhere in the
     selection.
   - **Count what each limit removes.** Start from every near/far
     combination of one float. Give the number of combinations and of
     near cycles left after each limit, applied in this order: far at
     `back` > 50°, bbp within 20 %, chlorophyll within 25 %, at most 30
     days. Also give what each limit would remove on its own.
   - **Control pairs:** two far cycles of one float (both `back` > 50°)
     within the same limits. The earlier cycle takes the place of the
     near cycle. Keep one pair for each earlier cycle, with the partner
     closest in time. Then draw one control pair for every two real
     pairs, at random with a fixed seed, so that their days apart have
     about the same distribution as the real pairs. Say how you drew
     them, and how many were available.
   - **Write** `f_pairs.csv`: float, both cycles, dates, days apart,
     `back`, θ_s, θ_v, `ix`, `iy` of both cycles, Argo bbp(700) and
     chlorophyll of both, the 10 % column, the far-reuse flag, the
     already-run column, and real or control.
   - **Report** the number of real pairs, control pairs, floats and
     distinct cycles; histograms of `back` (near), days apart, latitude
     and date in `figs/fig_f_pairs.png`; and how the eight pairs already
     run fare under these limits.
   - **Stop** and ask me whether to keep all pairs or a random draw
     (F7).

   Use Opus 5.6. Log your work

2. The shortcut: Lr in Rrs units without an L1B file (F9, F13).

   - **Target:** for one cycle, Lr_Rrs(λ) = Lr · tg_sol · brdf /
     (t_sen · Es) at the Rrs bands, computed in Python. Write
     `f_shortcut.py`.
   - **Truth:** the budget runs of the 16 cycles of the eight pairs
     (`l2gen_budget.read_budget` and `to_rrs_units`). If a cycle folder
     is not on `profx`, re-create it (`l2gen_humid.py prep`, baseline,
     `l2gen_budget.py run`).
   - **Lr:** from the OCSSW Rayleigh tables for OCI under
     `$OCSSWROOT/share/oci/`, read as `l2gen` reads them (see
     `rayleigh.c` in the OCSSW source tree): the geometry, the wind
     speed, and the pressure correction. Say which terms you
     implemented.
   - **Inputs:** the geometry from `fig_red_scan.view_angles`; pressure,
     wind and ozone from the MERRA-2 MET files, interpolated as
     `l2gen_humid.humidity` does. First check each input against what
     `l2gen` wrote in the budget and probe runs of the 16 cycles.
   - **The factors** tg_sol, brdf, t_sen and Es: compute what you can
     from the same inputs. Where one cannot be computed without the
     aerosol retrieval or the L1B file, say so, and test the simplest
     substitute (for example a Rayleigh-only t_sen). Give the error of
     each factor on its own.
   - **Report,** for each of the 16 cycles: the shortcut Lr_Rrs against
     `l2gen` at 442 nm, and the worst band of the gas-free bands from
     413 to 586 nm. Then the shortcut `f` at 442 nm against the `f` of
     the eight pairs.
   - **Say** whether the shortcut passes: within 2 % at 442 nm on all 16
     cycles. If it fails, say which factor is responsible and whether a
     fix is in sight.
   - **Stop** and report. Do not go on to prompt 3.

   Use Opus 5.6. Log your work

3. The table of `f` from the shortcut, for every pair and control pair
   I kept after prompt 1. **Skip this prompt if the shortcut failed.**

   - **Fetch** the MERRA-2 MET and PROFILE files of every cycle
     (`l2gen_humid.fetch`). If this takes more than a few minutes, run
     it in the background as in Decisions, and tell me how to check it.
   - **Offset:** Rrs(near) − Rrs(far) from the NASA L2 spectra already
     in the matchup table, with its uncertainty from the two Rrs
     uncertainties.
   - **`f_442`** and its 1σ.
   - **`f_fit`:** a weighted fit of one percentage of Lr_Rrs to the
     offset over the gas-free bands from 413 to 586 nm. Give its 1σ, the
     reduced χ², and the largest residual as a fraction of the offset.
     The bands of one spectrum are correlated and the L2 files do not
     give the covariance. So also give the error from a fit with one
     free additive constant, and say how much `f_fit` moves.
   - **The quantities of F8** for both cycles of every pair. Take the
     aerosol products from `atmcorr_aerosol_v2.1.csv`. For the cloud
     fraction in the 101 × 101 box, use a remote read of the NASA L2 as
     in Aerosol products prompt 2 of `atmospheric_corrections.md`; if
     that is slow, leave the column empty for prompt 6 and say so.
   - **Write `f_table.csv`** and report: the number of pairs; the
     median, the 16th and 84th percentiles of `f_442` and `f_fit` for
     the real and for the control pairs; and `f_442` against `f_fit`.
   - Make no figures of `f` against other quantities yet (prompt 7).

   Use Opus 5.6. Log your work

4. The `l2gen` driver and a pilot of five pairs (F4, F5).

   - **Check OCSSW:** `l2gen --version` must give
     `msl12 10.3.0-V2026.4`. If not, stop and say so.
   - **Choose the pairs for `l2gen`.** If the shortcut passed: a random
     30 real pairs and 10 control pairs from `f_pairs.csv`, with a fixed
     seed, without looking at `f`. Leave out the eight pairs already
     run; they are added to the table as they are. If the shortcut
     failed: every pair. Write the list to `f_l2gen_list.csv`.
   - **Write `f_batch.py`.** For one cycle: `l2gen_humid.py prep`, the
     baseline, the comparison with the NASA L2 (`l2gen_run.compare`),
     and the budget runs. For one real pair, when both cycles are done:
     the Lr check (`l2gen_switches.run_lr_only`). Control pairs get no
     Lr check.
   - **Delete the L1B file** of a cycle only when its baseline agrees
     with the NASA L2 as in prompt 7 of `atmospheric_corrections.md`,
     its budget closes, and every pair that uses it has finished its Lr
     check. Keep the par files, the NASA L2 and the outputs.
   - **Status:** one line per cycle and step in
     `f_estimates/f_batch_status.csv` (done, failed and why, seconds, GB
     kept). A re-run skips what is done and retries what failed.
     `f_batch.py status` prints a summary.
   - **Pilot:** run four real pairs and one control pair in this
     session. Report the time and disk per pair, each baseline check,
     and anything that had to change.
   - **Stop** and report. Do not start the full run.

   Use Opus 5.6. Log your work

5. The full `l2gen` run, in the background.

   - **Check the disk** free under `$PAB_DATA_DIR/scrutinize/` against
     the pilot's GB per cycle. The limit is 150 GB (F14).
   - **Start** `f_batch.py run` on the rest of `f_l2gen_list.csv` with
     `nohup`, detached from the terminal, with its output in
     `f_estimates/f_batch.log`. At most six downloads at a time.
   - **Confirm** that it survives the end of your shell: start it,
     check the process from a new shell, and report its PID.
   - **Tell me** the commands to check the progress
     (`f_batch.py status`, `tail` of the log), to stop it, and to
     restart it. Give an estimate of when it will finish.
   - **Stop.** I will log off, and run prompt 6 when it has finished.

   Use Opus 5.6. Log your work

6. Collect the `l2gen` results.

   - **Check the run:** `f_batch.py status`. List the cycles that
     failed, with the reason. Retry them once. Say which pairs are lost.
   - **For every pair run:** `f_442` and `f_fit` from the budget
     (`l2gen_budget`), and for the real pairs the Lr check at 555, 620
     and 672 nm (`l2gen_switches.lr_table`). Add the eight pairs already
     run.
   - **If the shortcut passed:** compare the shortcut `f_442` and
     `f_fit` with the `l2gen` values on these pairs, in one figure,
     `figs/fig_f_shortcut_check.png`. Give the median and the largest
     difference. This is the second test of the shortcut, on pairs it
     was not tuned on.
   - **Add** the columns to `f_table.csv`, with a column that says
     where each `f` comes from. Fill the cloud fraction from the box of
     each baseline where prompt 3 left it empty.
   - **Report** how many pairs the Lr check closes at every band
     (fractions of 0.8–1.2, as for the 3902641 pairs), how many it
     over-corrects in the red, and how many have no offset to check.

   Use Opus 5.6. Log your work

7. What does `f` look like, and what does it follow? (Goals 1–3, F6, F8)

   - **Distribution:** histograms of `f_442` and of `f_fit` for the real
     and the control pairs, in `figs/fig_f_distribution.png`.
   - **Noise:** compare the spread of the control pairs with the spread
     expected from the Rrs uncertainties. Then say how much of the
     spread of the real pairs is noise, and how much is left. Give the
     intrinsic spread with a bootstrap interval.
   - **Is the mean of the control pairs zero?** If not, say what that
     implies for the far cycles as a reference.
   - **Dependences:** `f` against each quantity of F8, for the near and
     for the far cycle, in `figs/fig_f_vs_geometry.png`,
     `fig_f_vs_atmosphere.png` and `fig_f_vs_scene.png`. Use
     `fig_red_scan.binned_boot` for the binned medians. Give the
     Spearman coefficient and its p-value in one table, sorted. There
     are about 30 comparisons, so say which survive a correction for
     that.
   - **Days apart:** `f` and its spread against the days apart, for
     real and control pairs.
   - **Floats:** for floats with three or more pairs, compare the spread
     of `f` within a float with the spread between floats.
   - **Say** which of the three goals are answered, and how firmly.

   Use Opus 5.6. Log your work

7b. Which term has the shape of the offset in the blue? (F23) Download
nothing, and make no `l2gen` run.

   - **The question:** the mean offset of the real pairs follows `f` · Lr
     from 555 to 672 nm, but flattens below 442 nm, where Lr keeps rising
     (Q&A/Prep entry 10). Find which term, or which two terms, of the
     budget have the shape of the offset from 400 to 672 nm.
   - **Write `f_blue.py`.** Take the offsets from `f_spectra.npz`
     (`f_follow.spectra`) and the terms from the budgets on disk
     (`l2gen_budget.read_budget` and `to_rrs_units`). Use the gas-free
     bands.
   - **The sample:** the budgets exist only for the pairs that ran in
     `l2gen`. Use the real pairs among them, and say how many there are.
     First check that their mean offset flattens in the blue as that of
     all 99 does. If it does not, stop and say so.
   - **Is it in the data at all?** Before any fit, test whether the
     flattening
     - is there with the mean and with the median, with one vote per
       float, and in and outside the Mediterranean;
     - is there for `back` < 10° and for 10–20°;
     - depends on setting `f` at 442 nm: repeat it with `f_fit`, and with
       `f` set at 555 nm;
     - is also in the scatter of the control pairs (the first principal
       component of their offsets). If it is, it may come from the water
       or from the Rrs noise, and not from backscatter.
   - **Candidate shapes,** each in Rrs units for the near cycle of each
     pair, with one free amplitude:
     - Lr, a Rayleigh error;
     - Lt′, an error of the radiance or its calibration;
     - La, an aerosol error of the same percentage at every band;
     - Rrs itself, an error of a factor such as t_sen or `brdf`, or more
       light from the water;
     - a constant radiance and a constant Rrs, for glint, foam or stray
       light;
     - the NO₂ absorption, which acts below about 500 nm. Say whether
       these runs corrected for NO₂, and how large the effect could be.
   - **Then pairs of terms:** Lr with each of the others. Report both
     amplitudes and their signs, and say if a sign makes no physical
     sense.
   - **Compare the fits fairly.** The bands are correlated, so do not use
     χ² with independent bands. Fit the mean offset, resample whole
     floats, and score each model on floats that were left out. Give what
     remains at 400, 413, 442, 490, 555, 620 and 672 nm with its error. A
     term that is nearly the same shape as another cannot be told from
     it: give the correlation between the shapes.
   - **Figure** `figs/fig_f_blue.png`: the mean offset with the best
     models, what each leaves, and the shapes scaled to 1 at 442 nm.
   - **Say** whether "Rayleigh" is still the right name for the error,
     which terms are excluded and which are not, and what prompt 8 should
     write. If no term fits, say so.
   - **Stop** and report. Do not start prompt 8.

   Use Opus 5.6. Log your work

7c. Can a small error in the near infrared make the offset? (F24) Download
nothing. Use only the 16 cycles of the first eight pairs, whose L1B files
are still on `profx`.

   - **The question:** the mean offset has the shape of an aerosol error
     that is zero near 750 nm and grows towards the blue, but it does not
     grow with the aerosol amount (Q&A/Prep entry 11). `l2gen` measures
     the aerosol at 751 and 870 nm. Would a small radiance error there,
     carried into the visible, give both facts?
   - **Write `f_nir.py`.** Change the gains as `l2gen_switches` does
     (`vcal_gain`, `_gain_str`, `l2gen_run.run_l2gen`), and only those of
     the two aerosol bands. First confirm from the log or the source which
     bands `l2gen` uses for the aerosol, and that nothing else reads them.
     The visible gains stay as they are.
   - **The runs,** for the near and the far cycle of each pair: 751 nm,
     870 nm, and both together, each by −1, −0.5, +0.5 and +1 %. Add ±2 %
     if the offset needs more than 1 %. An unchanged gain must give the
     baseline exactly (`sw_gain_check`; the far cycles have none yet).
     Name the runs `nir_*` and touch no older run.
   - **Time and load:** 12 runs for each of 16 cycles. Time one run first.
     Then run them in the background, at most 8 at a time, with a status
     file, so that a repeat skips what is done.
   - **Read the response at the fitted pixel and over the box.** `l2gen`
     picks the aerosol models in steps, so one pixel can jump. Give the
     change of Rrs from 346 to 672 nm at the pixel, and its median over
     the unflagged pixels of the 101 × 101 box. Say whether it is linear
     in the size of the error, and how often the models change.
   - **The shape:** compare the response with the mean offset, by the test
     of prompt 7b (`f_blue.cov_models`), next to La · ln(750/λ) and Lr.
     Do it for each band alone, for both together, and for a free mix of
     the two. Fit from 400 to 672 nm, and try the result on the UV.
   - **The size:** what error at 751 and at 870 nm makes the mean offset
     (79 × 10⁻⁵ sr⁻¹ at 442 nm)? Give it in % of Lt, and as a % of the
     Rayleigh radiance at that band. Say whether it is plausible next to
     the uncertainty of the vicarious gains and of the calibration.
   - **Three predictions to check,** which a likeness of shapes cannot
     fake:
     - **the aerosol amount:** does the response stay the same between the
       cycles with little and with much aerosol, as the offset does?
     - **the retrieved aerosol:** what does the error do to `angstrom`
       and `aot_865`? The near cycles have `angstrom` higher by 0.19 (0.07
       to 0.33) and `aot_865` lower by 0.020 (0.005 to 0.035) than their
       far cycles. The error must not ask for the opposite sign.
     - **near against far:** apply the same error to both cycles of a
       pair. If the offset stays, a common calibration error can make it.
       If it cancels, the error must depend on the geometry.
   - **The eight pairs are not a sample.** They were chosen for a large
     PACE/Argo ratio. Use them for the response of `l2gen` only, and take
     the offset from the 99 pairs.
   - **Figure** `figs/fig_f_nir.png`: the response to each error, the best
     mix against the mean offset with its UV part, and the response
     against the aerosol amount.
   - **Say** whether a near-infrared error is a mechanism, is excluded, or
     is only allowed. If it is allowed, say which source fits best
     (Rayleigh, glint, stray light, calibration) and which it cannot be.
     Then say what prompt 8 should write.
   - **Stop** and report. Do not start prompt 8.

   Use Opus 5.6. Log your work

8. Write the report, `papers/bbp/Analysis/f_estimates_report.md` (F10).

   - Follow the layout and style of
     `atmospheric_corrections_report.md`.
   - **Sections:** the question; the pairs and the limits (prompt 1);
     the shortcut and its two tests (prompts 2 and 6); the `l2gen` runs
     and the Lr check; the distribution of `f` and the noise; what `f`
     follows; the shape of the offset and the mismatch in the blue
     (prompts 7 and 7b); the test of a near-infrared error (prompt 7c);
     what is still open.
   - Give every figure of prompts 1–7c with a caption that says what to
     look at.
   - State what the larger sample changes in "What we know so far" of
     this doc, and in §12 and §15 of
     `atmospheric_corrections_report.md`. Do not edit that report; list
     the changes for me.

   Use Fable. Log your work

9. Optional, and a draft to be revised after prompt 8: `f` of single
   cycles against a reference Rrs (F1 b).

   - **Reference:** the median Rrs spectrum of the far cycles
     (`back` > 50°) with nearly the same Argo bbp(700) and chlorophyll.
     Say how many far cycles each reference rests on.
   - **`f_single`** for every near cycle and every far cycle, with the
     shortcut Lr_Rrs.
   - **Compare** `f_single`(near) − `f_single`(far) with the pair `f`
     on the pairs of `f_table.csv`.
   - **Say** which cycle of a pair carries the offset, where the
     reference allows it.

   Use Fable. Log your work

### Deferred

- **An independent Rayleigh calculation** at scattering angles of
  160–180° (report §15, open point 4).
- **The spectral extrapolation of the aerosol** (report §14, not tested).

## Q&A

### Prep

#### 1. Questions before the first prompts (2026-12-25)

Nothing has been run for this doc, apart from the counts in "How many
pairs the sample holds". These are the choices that shape the prompts.
Where I have a preference I give it.

- F1. **Pairs, or single cycles?** `f` as defined needs a pair. Two
  designs are possible:
  - **(a) Pairs, as before.** About 50 pairs pass the strict limits of
    prompt 14. Loosening the days apart or the bbp match gives up to a
    few hundred near cycles with a partner.
  - **(b) Single cycles against a reference.** Each cycle's Rrs minus a
    reference Rrs for its water, such as a clear-water model at its Argo
    chlorophyll, or the median far-group spectrum at the same Argo bbp
    and chlorophyll. This gives an `f` for all 590 near cycles, and also
    for far cycles. It answers "which cycle carries the error" at the
    same time. Its weakness is the reference: a model error enters `f`
    directly.

  I would do (a) first and add (b) as a second column of the same table,
  so the two can be compared on the same cycles. Do you agree?
>A. Yes, I agree.  I am not sure we will want to do (b) in the long run, but let us not rule that out yet.
- F2. **How strict should a pair be?** Prompt 14 used Argo bbp(700)
  within 10–20 %, chlorophyll within about 25 %, and as few days apart
  as possible. Should I keep those limits, and should the far cycle be
  at `back` > 50° only (the clean reference) or > 40°? I would keep
  them, take > 50°, and say how many pairs each limit removes.
>A. Yes, keep them, take > 50°, and say how many pairs each limit removes.
- F3. **Which wavelengths?** `f` is defined at 442 nm, where one pair's
  noise is about 1.1 % in `f`. A fit of one percentage of Lr to the
  offset over all gas-free bands from 413 to 586 nm would be less noisy,
  and its residual would say whether the offset has the shape of Lr.
  Should the table carry both, and also the Lr check at 555, 620 and
  672 nm (one more 10 s run per pair)?
>A. Yes, carry both and also the Lr check at 555, 620 and 672 nm.
- F4. **Where does it run?** The cost is the L1B download (1.7–1.9 GB
  per cycle), not the compute.
  - **Workstation:** OCSSW V2026.4 is installed and reproduced the NASA
    L2 exactly. I would run there.
  - **Laptop:** works, with 939 GB free today. Fine for a pilot.
  - **Nautilus:** no image holds OCSSW. Building one is possible but
    only pays off for many hundreds of cycles.

  Which machine, and how much disk may the L1B files take there?
>A.  We will use the workstation.  Make sure the prompt runs the job in the background so that I can log off with it continuing to run.
- F5. **Keep the L1B files?** I would delete each L1B file after its
  baseline, budget and Lr check have passed, and keep the par files, the
  NASA L2 and our outputs (about 0.4–0.6 GB per cycle). A later switch
  on that cycle would need the download again. Is that acceptable?
>A. Yes, that is acceptable.
- F6. **Control pairs for the noise.** To know how much of the spread of
  `f` is noise, I would run far–far pairs of one float (both cycles at
  `back` > 50°, same limits on bbp and chlorophyll). Their `f` should
  scatter around zero. I suggest one control pair for every two or three
  real pairs. Agreed?
>A. Agreed
- F7. **How many, and how chosen?** The eight pairs were picked for a
  large R. For an unbiased sample I would take every pair that passes
  the limits, without looking at R or at the offset. If that is more
  than about 100 pairs, I would draw a random 100 and say how. Is 100
  the right order, or do you want all of them?
>A.  I may want all of them.  Let us see how many we get.
- F8. **What should `f` be compared with?** My list: `back`, θ_s, θ_v,
  the scan pixel `iy`, the air mass, the date (for a drift in
  calibration), latitude and region, `aot_865`, `angstrom`, the ABSAER
  flag, the humidity at 925 hPa, wind speed, surface pressure, ozone,
  cloud fraction in the 101 × 101 box, and the same quantities of the
  far cycle. Anything to add or drop?
>A.  That is exhaustive enough
- F9. **A shortcut without `l2gen`.** The offset is already in the NASA
  L2. Only Lr in Rrs units needs `l2gen`. Lr depends on the geometry,
  the pressure and the wind, so it could be computed from the OCSSW
  Rayleigh tables in Python, with no L1B file. That would give an
  approximate `f` for every pair in minutes. I do not know how close it
  would come; the 16 cycles already run would test it. Should a prompt
  try this first, or should every `f` come from an `l2gen` budget run?
>A.  Yes, try this first.  It might save us a lot of time and data downloads.
- F10. **Report and models.** Should the results go into a new report,
  `papers/bbp/Analysis/f_estimates_report.md`, or into a new section of
  `atmospheric_corrections_report.md`? And which model should run the
  prompts: Opus 5.5, as for prompts 13–15 there, or Fable?
>A. Let us generate a new report.  We will use Opus to run prompts but Fable to generate them.

#### 2. Answers read; follow-up questions (2026-12-25)

I read the answers to F1–F10 and revised the doc: the new section
"Decisions" in Context, four new definitions, the limits of prompt 14 as
they are coded, and the draft plan. Nothing was run. Four points are
still open. Each changes how the prompts are written.

- F11. **The bbp limit and the days apart.** "10–20 %" in F2 was two
  tiers of the old search: within 10 %, then within 20 %. And the old
  search had no limit on the days apart. It only sorted by it. I would
  take one limit of 20 % on bbp, keep the tier as a column, and set no
  limit on the days. The days apart would be a column, the control
  pairs would be drawn with the same spread of days, and a figure would
  show `f` against it. The other choice is a hard limit, such as 30
  days. Which do you want?
>A.  Let us set a hard limit on days apart of 30 days
- F12. **A near cycle with several partners.** One near cycle can pass
  the limits with several far cycles of its float, and one far cycle
  can serve several near cycles. All combinations would inflate the
  count with pairs that are not independent. I would keep one pair for
  each near cycle, with the far cycle closest in time, and allow a far
  cycle to serve more than one near cycle, with a flag. The count of F7
  would then be a count of near cycles. Do you agree?
>A. Yes, that is fine.
- F13. **If the shortcut works, how much `l2gen` is left?** The shortcut
  can give `f_442` and `f_fit` with no download. It cannot give the Lr
  check at 555, 620 and 672 nm, which is an `l2gen` run on the L1B
  file. So F3 and F9 pull in different directions. I would do this:
  - Accept the shortcut if its Lr in Rrs units at 442 nm is within 2 %
    of `l2gen` on all 16 cycles. For `f` = 4 % that is an error of
    0.08 % in `f`, far below the noise of one pair.
  - If it passes: the shortcut `f` for every pair and control pair, and
    `l2gen` with the Lr check for a random 30 pairs only.
  - If it fails: `l2gen` for every pair, as first planned.

  Is the 2 % limit right, and is a subset of 30 enough for the Lr
  check?
>A. Yes, the 2 % limit is right, and a subset of 30 is enough for the Lr check.
- F14. **Disk on the workstation.** F4 gave the machine but not the
  disk. With each L1B file deleted after its runs, a batch of six
  parallel downloads holds about 12 GB of L1B at one time, and each
  finished cycle keeps 0.4–0.6 GB. Two hundred cycles would end near
  100 GB. May the job use up to 150 GB under
  `$PAB_DATA_DIR/scrutinize/` there?
>A. Yes, there is plenty of disk space on `profx`, my workstation.  

Three smaller points I have decided myself. Say so if you disagree.

- **Background jobs** use `nohup`, a log file, and a status file with
  one line per cycle. A re-run skips the cycles already done.
- **A control pair's `f`** is normalised by the Lr of its earlier cycle,
  so its sign is not chosen by me.
- **The shortcut runs on the laptop**, since it needs no L1B file.

#### 3. Prompts written (2026-12-25)

I read the answers to F11–F14 and wrote nine prompts under "Prompts/f
estimates". Nothing was run.

| prompt | what it does | stops for you? |
|---|---|---|
| 1 | list of pairs and control pairs, counts for each limit | yes: all pairs or a draw (F7) |
| 2 | the shortcut, tested on the 16 cycles | yes: pass or fail |
| 3 | table of `f` from the shortcut, all pairs | no |
| 4 | `l2gen` driver, pilot of five pairs | yes |
| 5 | full `l2gen` run in the background | yes: log off, wait |
| 6 | collect the runs, second test of the shortcut, Lr check | no |
| 7 | distribution, noise, dependences | no |
| 8 | report | no |
| 9 | optional: single cycles against a reference | – |

Points where the prompts go beyond your answers:

- **The shortcut now runs on `profx`,** not on the laptop, because Prep
  prompt 2 says every prompt is run there. This replaces my third small
  point of entry 2.
- **Prompt 2 tests each factor of the conversion on its own.** Lr comes
  from the Rayleigh tables, but Lr in Rrs units also needs t_sen, tg_sol,
  brdf and Es. t_sen depends on the aerosol. This is the most likely
  place for the shortcut to fail.
- **Control pairs:** one for every two real pairs in the list. Ten of
  them go through `l2gen`, beside the 30 real pairs.
- **The eight pairs already run** stay in the list if they pass the
  limits, and are marked. They were chosen for a large R, so prompt 7
  should show the results with and without them. I did not write that
  into prompt 7; say if you want it.
- **`f_fit` and correlated bands.** The L2 files give no covariance
  between bands. Prompt 3 therefore reports a second fit with a free
  constant, as a check on the error of `f_fit`.
- **If the shortcut fails,** prompt 3 is skipped and prompt 4 takes
  every pair. Then prompts 4 and 5 should be re-read before they are
  run: the disk and the run time depend on the count from prompt 1.

#### 4. Prompt 1: the list of pairs (2026-12-25)

**Ran:** `papers/bbp/Analysis/py/f_pairs.py` on `profx`. Nothing was
downloaded. R and the offset are not used anywhere in the selection.

**Setup.** Everything prompt 1 needs is here: the repository is level with
`origin/digging_in`, and `ocean14`, `v2/pab.db` and the two cached tables
load (2,730 matchups, 577 floats). `l2gen` V2026.4 runs here too. One file is missing, and only prompt 3
needs it: `atmcorr_aerosol_v2.1.csv` (F18).

**Result:** 91 real pairs and 39 control pairs.

| | pairs | floats | distinct cycles | bbp within 10 % | days apart, 16/50/84 % |
|---|---|---|---|---|---|
| real | 91 | 31 | 160 | 63 | 4 / 10 / 15 |
| control | 39 | 22 | 69 | 22 | 5 / 17 / 25 |
| together | 130 | 40 | 209 | 85 | 4 / 10 / 20 |

Of the 209 cycles, 4 already have `l2gen` runs and 205 do not.

**What each limit removes.** The start is every near/far combination of one
float with the far cycle at `back` > 40°.

| limit | combinations left, in order | near cycles left, in order | combinations removed on its own | near cycles removed on its own | near cycles left if only this limit is dropped |
|---|---|---|---|---|---|
| start | 3,876 | 472 | – | – | – |
| far at `back` > 50° | 2,455 | 420 | 1,421 | 52 | 113 |
| bbp within 20 % | 958 | 287 | 2,340 | 121 | 116 |
| chlorophyll > 0 and within 25 % | 315 | 166 | 2,926 | 183 | 144 |
| at most 30 days | 129 | 91 | 3,204 | 230 | 166 |

- The 129 combinations become 91 pairs, one for each near cycle (F12).
- The 315 pairs before the limit on days are the same ones
  `l2gen_humid.search()` finds.
- 41 of the 91 pairs share their far cycle with another pair. The 91
  pairs rest on 69 far cycles, so they are not 91 independent values.

**The sample is not spread evenly** (`figs/fig_f_pairs.png`).

- 55 of the 91 pairs lie in the Mediterranean (30–47° N, 5° W–42° E).
- 10 floats have three or more pairs, and one equatorial Pacific float
  (1902347) has 11.
- 51 near cycles are from April to September 2025.
- 14 pairs are south of the equator.

**Control pairs.** One for every two real pairs would be 46. Only 39 exist
(1,233 far–far combinations, 44 within the limits, 39 earlier cycles), so
**I kept all 39 and made no random draw**. That is one for every 2.3 real
pairs, inside your range of F6. They differ from the real pairs in ways
that matter for prompt 7:

- **Days apart:** longer than for the real pairs (medians 17 and 10 days;
  KS test p = 0.0004). None is under 2.5 days, where 13 real pairs lie.
- **A matched draw is too small.** I drew within the quartiles of the real
  pairs' days apart, with seed 20261225. Only 8 control pairs can be
  drawn that way. They are marked in the column `days_matched`.
- **Geometry:** the earlier cycle of a control pair is at the swath edge
  (median θ_v 51°, θ_s 35°). A near cycle has medians of 26° and 25°.
- 9 cycles serve in two control pairs, and 20 are also in a real pair.
- So prompt 7 should compare the noise at similar days apart, not the two
  spreads as they are.

**The eight pairs already run.** Two of the eight pass.

| pair | far `back` (°) | days | passes? |
|---|---|---|---|
| 2902882/96–95 | 58.3 | 1 | yes |
| 2902882/113–112 | 59.7 | 1 | yes |
| 3902641/41–40 | 55.3 | 1 | no: chlorophyll below zero |
| 3902641/16–15 | 54.9 | 1 | no: chlorophyll below zero |
| 3902641/44–43 | 50.4 | 1 | no: chlorophyll below zero |
| 3902641/33–32 | 46.4 | 1 | no: far `back`, and chlorophyll below zero |
| 1902605/309–221 | 40.3 | 440 | no: far `back`, and days |
| 5905505/206–236 | 42.8 | 231 | no: far `back`, and days |

- **The Argo chlorophyll of float 3902641 is about −0.02 mg m⁻³** in most
  cycles (34 of 37 are at or below zero). The search of prompt 14 requires
  a positive value, and I kept that rule. The two values of a pair agree
  within 2–17 %, but as a ratio of two small negative numbers. It looks
  like a calibration offset of the fluorometer.
- Allowing two values at or below zero would add 8 near cycles.

**Questions**

- F15. **All pairs, or a random draw (F7)?** I would keep all 91 real and
  39 control pairs. That is below the 100 of F7, and the shortcut costs
  nothing per pair. If the shortcut fails, all of them need `l2gen`: 205
  new cycles, about 350–390 GB of L1B download, and 80–125 GB kept.
  `scrutinize/` already holds 43 GB, so the total would be 125–165 GB,
  close to or over the 150 GB unless the old L1B files are deleted.
>A. Use all of them.  And ~150Gb is fine
- F16. **The pairs with chlorophyll below zero.** Leave them out, or let
  them in with a flag? I would leave them out: the chlorophyll match means
  nothing there. The four pairs of 3902641 stay available as a separate
  group in prompts 6 and 7.
>A. Leave them in.  I do not consider the Chl match to be a strong criterion
- F17. **The limit on days.** It is the costliest one: without it there
  are 166 pairs, not 91. I would keep 30 days. Do you agree?
>A. Yes, keep the 30 days
- F18. **Please copy one file from the laptop** before prompt 3:
  `$PAB_DATA_DIR/scrutinize/atmcorr_aerosol_v2.1.csv`.
>A. Done

#### 5. Prompt 2: the shortcut (2026-12-25)

**The shortcut passes.** Its Lr in Rrs units at 442 nm is within 0.13 % of
`l2gen` on all 16 cycles; the limit is 2 %. Over the gas-free bands from
413 to 586 nm the largest error is 0.19 %. The code is
`papers/bbp/Analysis/py/f_shortcut.py`.

**Two of the factors cancel.** Es is F0·fsol·μ0·t_sol·tg_sol, and Lr is
F0·fsol times a table value. So

    Lr_Rrs = ρ_R · brdf / (μ0 · t_sol · t_sen)

with ρ_R the Rayleigh table value with its pressure correction. Neither
tg_sol nor ozone nor F0 is needed. I checked the relation for Es on the
budget runs: it holds to 1 part in 10⁴ at every band.

**What is implemented**, read from the OCSSW source:

- **Lr** (`rayleigh.c`): Stokes I of the OCI tables, interpolated in
  θ_s, θ_v and wind speed, with the three azimuth terms and Wang's
  pressure correction. Q and U are left out; they only enter the
  polarization correction.
- **brdf** (`brdf.c`): Fresnel factors of the view and sun paths, and the
  Morel f/Q table at the OCI chlorophyll of the L2 Rrs.
- **t_sol and t_sen** (`aerosol.c`): these need the aerosol. The NASA L2
  gives `aot_865` and `angstrom`, but not the two models the retrieval
  chose. I take the two models that bracket `angstrom` at each of the two
  table humidities around the RH at 925 hPa, and mix them as `l2gen` does.

**Inputs against `l2gen`.** The old runs do not hold wind, ozone, azimuth
or chlorophyll. So I made one short run of each of the 16 cycles
(`runs/f_inputs`, about 20 s each, from the L1B files already here).

| input | largest difference |
|---|---|
| angles | 0.007° |
| pressure (sea-level, MET file) | 0.04 hPa |
| wind speed | 0.06 m s⁻¹ |
| ozone (not used) | 0.15 DU |
| RH at 925 hPa | 0.04 % |

**The error of each factor** at 442 nm, largest of the 16 cycles, in %:

| t_sol and t_sen from | ρ_R | brdf | t_sol | t_sen | Lr_Rrs |
|---|---|---|---|---|---|
| **the shortcut** | 0.01 | 0.07 | 0.05 | 0.07 | **0.13** |
| the same models at a fixed RH of 80 % | 0.01 | 0.07 | 0.72 | 0.86 | 1.43 |
| Rayleigh only, no aerosol | 0.01 | 0.07 | 2.95 | 5.00 | 7.46 |

- A Rayleigh-only transmittance would fail the test.
- The fixed RH also passes, and needs no PROFILE file.

**Each cycle.** Lr_Rrs in 10⁻⁵ sr⁻¹ at 442 nm, errors in %:

| cycle | `l2gen` | shortcut | error | worst band (nm) | error, fixed RH | error, no aerosol |
|---|---|---|---|---|---|---|
| 3902641/33 | 4631 | 4632 | +0.02 | +0.02 (413) | -0.79 | -3.20 |
| 3902641/32 | 4820 | 4824 | +0.08 | +0.09 (515) | -1.43 | -5.85 |
| 3902641/41 | 4404 | 4405 | +0.03 | +0.03 (430) | -0.84 | -3.53 |
| 3902641/40 | 5403 | 5408 | +0.09 | +0.15 (563) | -0.66 | -2.33 |
| 1902605/309 | 5105 | 5105 | -0.01 | -0.02 (522) | -0.29 | -1.03 |
| 1902605/221 | 8555 | 8560 | +0.05 | +0.05 (432) | -1.10 | -3.55 |
| 5905505/206 | 5631 | 5632 | +0.03 | +0.03 (413) | +1.17 | -4.16 |
| 5905505/236 | 8677 | 8680 | +0.04 | +0.07 (553) | +0.31 | +0.97 |
| 2902882/96 | 4721 | 4723 | +0.06 | +0.06 (418) | +0.75 | -3.27 |
| 2902882/95 | 5666 | 5673 | +0.13 | +0.18 (527) | -1.34 | -7.46 |
| 2902882/113 | 4425 | 4427 | +0.03 | +0.04 (413) | +0.35 | -2.68 |
| 2902882/112 | 5356 | 5362 | +0.10 | +0.19 (565) | -0.53 | -2.61 |
| 3902641/16 | 4483 | 4485 | +0.05 | +0.05 (415) | -1.05 | -4.26 |
| 3902641/15 | 5193 | 5197 | +0.08 | +0.12 (560) | -0.80 | -3.14 |
| 3902641/44 | 4527 | 4529 | +0.04 | +0.04 (422) | -0.90 | -3.79 |
| 3902641/43 | 5083 | 5089 | +0.12 | +0.13 (517) | -1.19 | -5.10 |

**`f` of the eight pairs**, at 442 nm in %:

| pair | `l2gen` | shortcut |
|---|---|---|
| 3902641/33–32 | 3.939 | 3.938 |
| 3902641/41–40 | 3.374 | 3.373 |
| 3902641/16–15 | 2.503 | 2.502 |
| 3902641/44–43 | 0.870 | 0.870 |
| 1902605/309–221 | 4.227 | 4.228 |
| 5905505/206–236 | −0.884 | −0.884 |
| 2902882/96–95 | 4.156 | 4.154 |
| 2902882/113–112 | 0.380 | 0.379 |

The figure is `figs/fig_f_shortcut_test.png`: the error against wavelength
with and without the aerosol, and `f` against `f`.

**How independent is the test?** My first version used the fixed RH and
passed at 1.43 %. I then added the RH of the pixel after reading the
source, not by fitting to the 16 cycles. Prompt 6 is still the test on
cycles the code has not seen.

**An error in the earlier `l2gen` work.** `l2gen` writes its aerosol model
numbers starting at 1 (`aerosol.c`). `l2gen_budget.AER_MODELS` reads them
as starting at 0, so every model name is one entry too low. With the
corrected names the transmittances agree with `l2gen`; with the old ones
they are off by up to 4 %.

- **The names are wrong** in the model table of
  `atmospheric_corrections_report.md` §9. For 3902641/33 the models are r30f20/r30f30, and for
  1902605/309 they are r30f00/r30f01, not r50f95/r30f00.
- **The model-swap switch ran with the wrong models** (`sw_ref_pair` and
  `sw_swap`). The note in §11 of the report that a cycle's own two models move
  Rrs(442) by up to 176 × 10⁻⁵ sr⁻¹ comes, at least in part, from this.
  The report quotes no swap result, so no conclusion rests on it.
- **Not affected:** the baselines, the budgets, the offsets, `f`, the Lr
  check and the one-model runs.
- I changed neither the old modules nor the report.

**The pair list, after your answer to F16.** I reran `f_pairs.py` with the
pairs with chlorophyll below zero left in. They must still agree within
25 %. This replaces the numbers of entry 4:

| | pairs | floats | distinct cycles | with chlorophyll < 0 |
|---|---|---|---|---|
| real | 99 | 33 | 172 | 8 |
| control | 41 | 23 | 72 | 2 |
| together | 140 | 42 | 222 | 10 |

- Seven of the eight new real pairs are from float 3902641.
- Five of the eight pairs already run are now in the list: 3902641/41–40,
  16–15 and 44–43, and both of 2902882. Cycle 3902641/33 is in too, but
  paired with cycle 40, since cycle 32 is at `back` = 46°.
- Near cycles left after each limit: 472, 420, 287, 178, 99.
- 50 control pairs were wanted and 41 exist, so all are kept.

**For prompt 3:** all 222 cycles have `aot_865` and `angstrom`. 475 files
are missing: 217 MET (3 MB each) and 258 PROFILE (53 MB each), about 14 GB.
At 35 s or more a file and six at a time, that is at least 45 minutes, so
it should run in the background.

**Questions**

- F19. **The aerosol model names.** Shall I correct
  `l2gen_budget.AER_MODELS`, rerun the model-swap switch (its L1B files
  are here), and list the changes for the report? I would do it before the
  report of prompt 8, as a separate prompt. It does not hold up prompt 3.
>A. Yes, let us make that correction

#### 6. Prompt 3: the table of `f` (2026-12-25)

**The real pairs have `f` above zero and the control pairs do not.** The
median `f_442` is +1.4 % for the 99 real pairs and −0.1 % for the 41
control pairs. The code is `papers/bbp/Analysis/py/f_table.py`, and the
table is `$PAB_DATA_DIR/scrutinize/f_estimates/f_table.csv` (140 rows).

`f` in %. The range after the median is its 16–84 % range when whole
floats are resampled:

| | pairs | median | 16th | 84th |
|---|---|---|---|---|
| **real, `f_442`** | 99 | **+1.39** (1.28 to 1.53) | −0.32 | +3.66 |
| **real, `f_fit`** | 99 | **+1.76** (1.48 to 1.87) | −0.27 | +3.47 |
| control, `f_442` | 41 | −0.13 (−0.64 to +0.14) | −1.90 | +1.54 |
| control, `f_fit` | 41 | −0.02 (−0.70 to +0.05) | −1.76 | +1.19 |

- **Real minus control:** +1.5 % in `f_442` (95 % range 0.9 to 2.3) and
  +1.8 % in `f_fit` (1.2 to 2.7), again resampling floats.
- **The typical `f` is below that of the pairs we picked.** Those with the
  offset gave 2.5–4.2 %. 21 of the 99 real pairs are in that range.
  Leaving out the near cycles already run does not move the median (1.38).
- **The sign varies.** `f_442` is below zero in 18 of the 99 real pairs.
- **One pair is not a measurement of `f`.** The 1σ of `f_442` is 1.1 % for
  one pair, and 42 of the 99 real offsets exceed 2σ at 442 nm (8 of 41
  for the control pairs). Half the 16–84 % width is 2.0 % for the real
  pairs and 1.7 % for the control pairs. So most of the spread is also
  there without a change of `back`.
- **Checks on the median `f_442`:** 1.39 without the pairs with
  chlorophyll below zero; 1.39 with one pair per far cycle (73 pairs).
  The 12 control pairs matched in days give −0.65.

**The fit over 413–586 nm** (54–57 bands), medians over the pairs:

| | real | control |
|---|---|---|
| 1σ of `f_fit`, bands independent | 0.14 | 0.13 |
| 1σ of `f_fit`, bands fully correlated | 1.0 | 0.9 |
| reduced χ² | 0.17 | 0.14 |
| largest residual / offset at 442 nm | 0.54 | 0.48 |
| largest residual / offset at the same band | 0.87 | 1.24 |
| how far a free constant moves `f_fit` (absolute) | 0.84 | 0.58 |

- **Use the correlated error.** A reduced χ² far below 1 says that the
  errors are mostly shared between bands. The 0.14 % is far too small.
- **χ² does not test the shape** for the same reason: it is above 2 in 1
  of the 140 pairs. The residuals are not small, about half the offset at
  442 nm. So the shape of Lr is a rough match in the typical pair.
- **With a free constant** the median of the real pairs is +1.30 and of
  the control pairs −0.24. The conclusion stands.
- **`f_442` against `f_fit`:** r = 0.96. `f_fit` − `f_442` has a median of
  +0.09, 16–84 % from −0.57 to +0.74, and at most 1.9.

**The largest values:** 6990686/24–20 (+9.9), control 1902370/1–17 (−7.9),
6990686/7–3 (+6.4) and 6990684/75–73 (+6.4). I took none out.

**The table holds** the pair, `kind`, the offset, `f_442`, `f_fit`,
`f_fit_c` with their errors, and for both cycles the angles, column, air
mass, position, Argo bbp(700), chlorophyll, `aot_865`, `angstrom`, ABSAER,
RH, wind, pressure, ozone and cloud fraction.

- **Cloud fraction:** read for all 222 cycles, 2 s each, so prompt 6 need
  not fill it. It is the CLDICE fraction of the NASA L2 in the 101 × 101
  box. For 3902641/33 it equals the count of `l2gen`, 27 pixels.
- **One value is missing:** the RH of the far cycle 1902685/55, next to
  Hawaii. The 925 hPa level there is probably below the model's ground.
  It is not used in `f`.
- **Downloads:** 475 MERRA-2 files, 14 GB, none failed. It took minutes,
  not the 45 I had estimated.

**Your answer to F19: the model names are corrected.**

- **Code:** `l2gen_budget.model_name` now does the lookup from 1, and
  `l2gen_switches`, `l2gen_rayleigh` and `f_shortcut` use it.
- **Runs:** I reran `sw_ref_pair` and `sw_swap` for the 12 cycles. The old
  runs are kept in `runs/old_0based/`, and the old report in
  `switches_report_0based.txt`. `figs/fig_atmcorr_switches.png` is new.
- **The fix is confirmed.** A list with the cycle's own two models now
  gives the baseline Rrs(442) to within 9 × 10⁻⁵ sr⁻¹ in 11 cycles and 16
  in the other (5905505/206). It was up to 176. In 33 and 32 it is exact.

**Changes for `atmospheric_corrections_report.md`** (not made yet):

1. §9, the table of the aerosol models:

| pair | models near | models far |
|---|---|---|
| 3902641/33–32, 41–40, 16–15 | r30f20/r30f30 | the same |
| 3902641/44–43 | r30f30/r30f50 | the same |
| 1902605/309–221 | r30f00/r30f01 | r50f05/r50f10 |
| 5905505/206–236 | r90f20/r90f30 | r90f02/r90f05 |
| 2902882/96–95 | r90f10/r90f20 | r50f05/r50f10 |
| 2902882/113–112 | r85f10/r85f20 | r50f02/r50f05 |

2. §11, the substitute "the model pair of the other cycle": not "rough"
   but good. The number is 16, not 176.
3. §11, "the substitute is not trustworthy, and no number is quoted": it
   can now be quoted. The offset in 10⁻⁵ sr⁻¹ at 442/555/620/672 nm:

| pair | own models | near takes the far models | far takes the near models |
|---|---|---|---|
| 1902605/309–221 | 216/76/33/18 | 170/53/17/6 | −15/−57/−64/−54 |
| 2902882/96–95 | 194/46/15/3 | 198/20/−1/−11 | 332/127/76/48 |
| 5905505/206–236 | −34/32/−6/−9 | 155/133/65/41 | 204/161/81/53 |
| 2902882/113–112 | 12/2/−5/−8 | 88/29/13/2 | 156/91/61/41 |

   - **No swap removes an offset at every band.** In 309–221, giving the
     far cycle the near models removes it at 442 nm, but overshoots to
     −57 at 555 nm. In 96–95 no swap lowers it at 442 nm.
   - The two pairs without an offset get one from either swap. So the
     model choice matters at the size of the offset.
4. Figure 7: the figure file is already the new one, so its left column no
   longer matches the text of §11 until 2 and 3 are made.

**Questions**

- F20. **When to change the report?**
  (a) I make the four changes now, on your word; or
  (b) they wait for prompt 8. I recommend (a), because Figure 7 has
  already changed.
>A. It can wait for prompt 8.

- F21. **Which `f` should prompt 7 use?**
  (a) `f_442`, with its own 1σ, and `f_fit` as a check; or
  (b) `f_fit`, with the correlated error. I recommend (a): the two agree,
  and `f_442` does not assume that the offset has the shape of Lr.
>A. (a)

#### 7. Prompt 4: the `l2gen` driver and the pilot (2026-12-25)

**The pilot passed.** Four real pairs and one control pair (10 cycles) ran
through every step with no failure. The driver is
`papers/bbp/Analysis/py/f_batch.py`. The full run is not started.

**Your answers:** F20, the report waits for prompt 8. F21, prompt 7 uses
`f_442`. Neither changes this prompt.

**OCSSW** is `msl12 10.3.0-V2026.4`, as required.

**The list, `f_l2gen_list.csv`:** 30 real and 10 control pairs, drawn at
random with seed 20261225 and without looking at `f`. The pairs already
run were left out first. The list has 76 cycles. Three of them are from
the earlier work (3902641/33, 40 and 15), and 63 L1B files remain to be
downloaded after the pilot.

**The pilot pairs** are the first of the draw. `f` at 442 nm in %:

| pair | kind | `f`, `l2gen` | `f`, shortcut | offset at 442/555/620/672 nm (10⁻⁵ sr⁻¹) | Lr check at 555/620/672 nm |
|---|---|---|---|---|---|
| 1902500/28–29 | real | +0.80 | +0.80 | 40/53/9/−4 | 0.26/0.95/−1.45 |
| 6990684/62–60 | real | +4.11 | +4.11 | 207/36/13/5 | 1.98/3.29/6.29 |
| 5907146/12–9 | real | −0.70 | −0.70 | −36/14/13/9 | −0.87/−0.54/−0.57 |
| 1902605/254–252 | real | +2.27 | +2.27 | 116/7/7/−0 | 5.91/3.53/−42.5 |
| 6990686/20–48 | control | −0.88 | −0.88 | −52/−32/−10/−8 | none |

- **The shortcut holds on new cycles.** Its Lr at 442 nm is within 0.18 %
  of `l2gen` in the five normalising cycles. `f` agrees to 0.002 %.
- **The shape of Lr fits the four offsets poorly, but not decisively.**
  After the Lr check, 40, −35, 26 and −33 × 10⁻⁵ sr⁻¹ remain at 555 nm (in
  the order of the table). That is 1.6 to 2.6σ of the Rrs uncertainties.
- **The fraction means nothing where the offset is near zero** (the
  −42.5). In prompt 6 I would give what remains, in σ, next to it.

**The checks:**

- **Baseline:** equal to the NASA L2 at every band of the fitted pixel, in
  all 10 cycles. The 95th percentile over the box is also zero.
- **Budget:** closes to 0.28–0.59 × 10⁻⁵ sr⁻¹ (400–700 nm). I set the limit
  at 1 × 10⁻⁵; the 16 earlier cycles reach 0.25–0.67.
- **Lr check:** the gain check gives the probe exactly in all four pairs.

**Time and disk:**

| | per cycle | per pair |
|---|---|---|
| downloads | 57 s | |
| baseline, comparison, budget, probe | 115 s | |
| Lr check | | 50 s |
| one after the other | 2.9 min | 6.6 min (real) |
| disk kept | 0.30 GB (at most 0.43) | 0.6 GB |

- With four cycles at once the pilot took 8.7 minutes, with one stop and
  restart in it.
- **The full run** has 66 cycles left. I expect about one hour, and 20 GB
  more on disk. The folder holds 67 GB now, so it ends near 90 GB. The
  L1B files in use add 10–20 GB on the way, below the 150 GB limit.

**How it differs from the prompt:**

- **Each step runs in its own process.** The HDF5 library cannot be used
  by several threads at once.
- **The driver does the work of `l2gen_humid.py prep` itself.** It uses
  the same functions, but holds all cycles together to six downloads, and
  cycles of one day do not fetch the same file twice.
- **The probe is a step of the cycle,** since pairs share far cycles.
- **Only L1B files that the driver downloaded are deleted.** Those of the
  16 earlier cycles stay (28 GB).
- **A baseline more than one step (2 × 10⁻⁶) off is marked as failed.** The
  second branch of the old acceptance rule (below 10 % of the offset and
  smooth) needs a look by hand. The cycle still gets its budget, and its
  L1B file is kept. It did not happen in the pilot.
- **A disk guard:** no new cycle starts if the folder would pass 150 GB.

**Tested:**

- **Stop and restart.** I stopped the pilot with `f_batch.py stop` while
  four `l2gen` runs were going. The restart skipped what was done and
  repeated the four cut-off runs.
- **One driver only.** A second one refuses to start.
- **Failures.** A step that fails is written with its reason, and is tried
  again at the next run (tested with a cycle that does not exist).
- **Shared cycles.** 6990686/48 is also used by a real pair outside the
  pilot. Its L1B file was kept, and the other nine were deleted.

**Questions:** none. Prompt 5 can run.

#### 8. Prompt 5: the full run is started (2026-12-25)

**`f_batch.py run` is at work on `profx`, PID 965156,** started at 20:02
PT. It does the 35 pairs (66 cycles) left after the pilot.

- **Disk:** the folder held 67 GB at the start and the volume has 7.3 TB
  free. At 0.30 GB per cycle (pilot) it ends near 90 GB, plus 10–20 GB of
  L1B files on the way. The limit is 150 GB, and the driver enforces it.
- **It should survive a logout.** The process has its own session, no
  terminal, and PID 1 as its parent. I saw it alive from a separate shell,
  and `profx` is set not to kill the processes of a user who logs out
  (`KillUserProcesses` is false). A reboot would stop it.
- **First cycles:** the first four baselines equal the NASA L2 at every
  band.
- **It should finish near 21:00 PT on 2026-12-25,** from the pilot's 2.9
  minutes per cycle with four at once. Slow downloads would delay it.

**Commands.** In a login shell on `profx`, first:

    cd /mnt/tank/Oceanography/python/PAB/papers/bbp/Analysis/py
    PY=/home/xavier/miniconda3/envs/ocean14/bin/python
    D=$PAB_DATA_DIR/scrutinize/f_estimates

| to | command |
|---|---|
| see a summary | `$PY -W ignore f_batch.py status` |
| follow the log | `tail -f $D/f_batch.log` |
| stop it | `$PY -W ignore f_batch.py stop` |
| restart it | `nohup setsid $PY -W ignore f_batch.py run >> $D/f_batch.log 2>&1 < /dev/null &` |

- **When it is done** the log ends with "finished after … min" and the
  summary, and `status` says "not running". All is well if it shows 40 of
  40 pairs complete and no failed steps.
- **If steps failed,** use the restart command: it skips what is done and
  tries the failed ones again. The output of each step is in
  `$D/f_batch_logs/`.

**Questions:** none. Run prompt 6 when it has finished.

#### 9. Prompt 6: the `l2gen` results collected (2026-12-25)

**The shortcut passes its second test, and the Lr check rarely decides.**
The code is `papers/bbp/Analysis/py/f_collect.py`.

**The run:** all 40 pairs and 76 cycles are complete, and no pair is lost.
Two Lr checks failed at first and passed on the retry, after the fix of
`fig_offset.power_law` (see the log).

**A mistake found and corrected.** The first Lr check of 3902641/33–40
was wrong.

- Cycle 33 is also the near cycle of the older pair 33–32. The driver
  found that pair's run and used it, with `f` = 3.94 % in place of 4.36 %.
- It showed because the check at 442 nm removed 0.91 of the offset, not 1,
  and because it was 6.5 × 10⁻⁵ sr⁻¹ off the plain arithmetic.
- Such a run now carries the far cycle in its name (`sw_lr_vis_40`), and
  `f_collect.py` stops if a check does not match its own `f`. I repeated
  the run. The pair closes now. No other near cycle is in two pairs, and
  the old run and the results of 33–32 are as they were.

**The shortcut against `l2gen`,** in percentage points of `f`:

| pairs | | median difference | largest |
|---|---|---|---|
| 40 drawn (not used before) | `f_442` | −0.0002 | −0.006 |
| | `f_fit` | −0.0002 | −0.006 |
| the eight | `f_442` | −0.0005 | −0.002 |
| | `f_fit` | −0.0004 | −0.002 |

- Its Lr at 442 nm differs by 0.03 % in the median and at most 0.18 %. The
  limit was 2 %. The 1σ of `f` for one pair is 1.1 %, so the error of the
  shortcut does not matter. More `l2gen` runs would not improve `f`.
- `figs/fig_f_shortcut_check.png` shows the values (top) and the
  differences (bottom).

**`f_442` from `l2gen`** in %, median (16th, 84th): +1.39 (−0.74, +4.20)
for the 30 real pairs, −0.83 (−1.83, +0.48) for the 10 control pairs. The
10 are few; all 41 give −0.13 with the shortcut.

**The Lr check.** "No offset" means less than 2σ at 442 nm.

| | 30 real pairs | the eight |
|---|---|---|
| no offset to check | 19 | 3 |
| **with an offset** | **11** | **5** |
| closes: fractions of 0.8–1.2 at 555, 620 and 672 nm | 1 | 3 |
| over-corrects in the red: above 1.2 at 620 and 672 nm | 3 | 2 |
| under-corrects in the red: below 0.8 at both | 1 | 0 |
| mixed | 6 | 0 |

- **Above 1.2 in at least one of the two red bands:** 6 of the 11.
- **Three of the six mixed pairs nearly close:** 3902641/22–15 (0.79 at
  555 nm), 6990684/75–73 (0.78) and 6903825/182–184 (0.73, 0.75).
- **The one drawn pair that closes** is again from float 3902641.
- **The fractions are mostly noise.** The offset has a 1σ of about
  14 × 10⁻⁵ sr⁻¹ in the red, about as large as the offset itself there.
- **What remains, in σ,** says more. If I count only the noise of the band
  itself, 6 of the 11 pairs are within 2σ at all three bands. `f` is set
  at 442 nm, so the noise there enters too. If the two are independent,
  10 of the 11 are within 2σ. The exception is 6990685/66–72 (`f` =
  −3.8 %; 2.2σ at 555 nm).
- **So the shape of Lr is allowed in most pairs, but not shown.** The three
  pairs that close among the eight were not typical.
- **No common trend:** the median fraction of the 11 pairs is 1.13, 0.95
  and 1.06 at 555, 620 and 672 nm.
- **`l2gen` adds nothing to the arithmetic here.** The offset minus
  `f` · Lr gives what the Lr check leaves to 0.5 × 10⁻⁵ sr⁻¹. So prompt 7
  could do this test for all 99 real pairs without `l2gen`.

**`f_table.csv`** now has 143 rows and 96 columns:

- **New columns:** `f_442_l2gen`, `f_fit_l2gen` and their errors, and for
  the Lr check `lr_class`, `lr_frac_*`, `lr_left_*`.
- **`f_source`** is `shortcut+l2gen` for 48 pairs and `shortcut` for 95.
  `f_442` and `f_fit` stay those of the shortcut in every row, so each
  column has one definition.
- **New rows:** three of the eight pairs miss a limit (3902641/33–32,
  1902605/309–221 and 5905505/206–236). Their `kind` is `earlier`, so they
  do not enter the numbers of the real pairs. Those of entry 6 are the
  same.
- **Cloud fraction:** complete. Prompt 3 left none empty; I read the five
  cycles of the new rows that were missing.

**Questions**

- F22. **Test the shape of Lr on all 99 real pairs in prompt 7?**
  (a) Yes: offset − `f` · Lr at 555, 620 and 672 nm, as an ensemble
  average with its error; or
  (b) no, keep prompt 7 as it is. I recommend (a). It costs nothing, and
  only an average can beat the noise of single pairs.
>A.  Yes, do (a)

#### 10. Prompt 7: what `f` looks like and what it follows (2026-12-26)

**`f` is above zero, but its spread is no larger than that of the control
pairs, and nothing we tested explains it firmly.** The mean offset follows
Lr from 442 to 672 nm, but not below 442 nm. The code is
`papers/bbp/Analysis/py/f_follow.py`.

**Your answer to F22** is (a), so the shape of Lr is tested on all 99
real pairs, below. `f` means `f_442` (F21). Every range in this entry is
a 95 % range from resampling whole floats, since 11 of the 33 floats hold
72 of the 99 pairs.

**Distribution** (`figs/fig_f_distribution.png`), in %:

| | real (99) | control (41) | real − control |
|---|---|---|---|
| median `f_442` | +1.39 (1.01 to 1.73) | −0.13 (−0.81 to +0.48) | +1.52 (0.76 to 2.37) |
| median `f_fit` | +1.76 (1.10 to 1.97) | −0.02 (−0.90 to +0.24) | +1.78 (1.12 to 2.73) |

- **Two thirds of the real pairs (63) are in the Mediterranean.** Their
  median is +1.56, and +1.12 (0.44 to 1.51) elsewhere. The difference is
  not significant (p = 0.12).

**Noise.** The spread is half the 16–84 % width. For this comparison the
control offsets are divided by the Lr of the real pairs. The Lr of a
control pair is larger, which would hide some of its noise.

| | real | control |
|---|---|---|
| spread of `f` | 1.99 (1.67 to 2.32) | 2.30 (1.46 to 2.81) |
| expected from the Rrs uncertainties | 1.11 | 1.25 |
| what is left | 1.65 (1.25 to 2.03) | 1.93 (0.76 to 2.52) |

- **The Rrs uncertainties explain about a third** of the variance of the
  real pairs (1.11² / 1.99²).
- **The control pairs have the same excess.** So it is not special to
  near-backscatter. It can be a change of the water between the cycles,
  or an Rrs uncertainty that is too small.
- **The intrinsic spread of the near-backscatter `f` is consistent with
  zero.** Real minus control, in quadrature, is below zero (−1.2; range
  −2.0 to +1.5). With the control `f` as defined it is +1.0 (−1.2 to
  +1.8). So at most about 1.8 % can be intrinsic.
- **One `f` for all pairs is therefore allowed.** The values from 0.9 to
  3.9 % within float 3902641 need no explanation of their own.

**The mean of the control pairs is zero within its error:** −0.32 (−0.93
to +0.27), Wilcoxon p = 0.41.

- It says that the far cycles do not drift with time by more than about
  1 % between two cycles.
- **It does not say that the far cycles are right.** An error shared by
  all far cycles cancels in a control pair. So we still cannot tell which
  cycle of a real pair carries the offset.

**The shape of Lr (F22).** Means over the 99 real pairs, in 10⁻⁵ sr⁻¹.
`f` is set at 442 nm, so nothing is left there by construction.

| band (nm) | offset | `f` · Lr | left (95 %) | σ |
|---|---|---|---|---|
| 400 | 99 | 131 | −32 (−39 to −24) | −8.6 |
| 413 | 95 | 113 | −18 (−22 to −12) | −6.8 |
| 490 | 56 | 48 | +7 (+3 to +12) | +3.1 |
| 555 | 30 | 27 | +3 (−4 to +10) | +0.8 |
| 620 | 18 | 16 | +2 (−3 to +7) | +0.7 |
| 672 | 9.5 | 11.5 | −2 (−6 to +3) | −0.9 |

- **At 555, 620 and 672 nm the average offset has the shape of Lr,** to
  about 25, 30 and 50 % of the offset.
- **In the blue it does not.** The offset flattens below 442 nm, where Lr
  keeps rising. Its log-log slope from 400 to 500 nm is −3.0, and that of
  `f` · Lr is −5.0; the difference is 2.0 (1.2 to 3.7).
- **So one percentage of Lr is not the whole story.** At 400 nm it removes
  a third too much. From 413 to 672 nm the slopes agree (−4.65 for both),
  which hides this.
- F22 asked for the three red and green bands only. I added 400, 413 and
  490 nm after I saw the mean spectrum. The control pairs also leave
  −8 × 10⁻⁵ sr⁻¹ at 413 nm (2.1σ).

**What `f` follows.** 30 comparisons: 15 quantities, near and far. The
first six, by p-value (all 30 are in `f_dependence.csv`):

| quantity | ρ | p | p, floats resampled | p after Holm, pairs / floats |
|---|---|---|---|---|
| surface pressure, near | −0.27 | 0.006 | 0.008 | 0.19 / 0.24 |
| **`back`, near** | **−0.26** | 0.010 | 0.003 | 0.29 / 0.085 |
| latitude, near | +0.20 | 0.05 | 0.03 | 1 / 0.89 |
| latitude, far | +0.18 | 0.07 | 0.06 | 1 / 1 |
| ozone, far | +0.17 | 0.09 | 0.13 | 1 / 1 |
| ozone, near | +0.12 | 0.23 | 0.30 | 1 / 1 |

- **None survives the correction for 30 tests.** Every other |ρ| is below
  0.13. With 99 noisy pairs, a |ρ| of 0.2 is about the smallest we could
  see at all.
- **`back` is the most credible.** We expected it before this test, from
  `additive_offset_report.md`, and `f_fit` agrees (−0.25). The median `f`
  is +2.4 at `back` < 10° (32 pairs) and +1.2 from 10° to 20° (67). The
  difference is 1.2 (0.4 to 2.7).
- **No sign of** the aerosol amount, `angstrom`, ABSAER, humidity, wind,
  the date, the view angle or the scan pixel.
- **θ_s within a float:** `f` falls with θ_s (ρ = −0.38, p = 0.09 after
  the correction with floats resampled). It is absent over all pairs
  (−0.12), so I would not build on it.
- **Region:** no difference between the 7 regions with 5 or more pairs
  (p = 0.14).
- Figures: `fig_f_vs_geometry.png`, `fig_f_vs_atmosphere.png`,
  `fig_f_vs_scene.png`.

**A lead outside the list of F8: the difference in cloud fraction.** The
cycle with more cloud in its box has the higher Rrs(442).

- It is in the real pairs (ρ = +0.21) and in the control pairs (+0.46),
  and in both together (+0.29, p = 0.0005 with floats resampled). It is
  one of 20 extra tests, so it needs a check on other data.
- **It is a source of scatter, not the cause of `f`.** Real pairs have the
  same cloud on both sides on average. Adjusted for it, the median `f` is
  +1.46 instead of +1.39, and the spread 1.92 instead of 1.99.

**Days apart** (`figs/fig_f_days_floats.png`): neither `f` (ρ = −0.10) nor
its spread (+0.11) changes with it, and the same holds for the control
pairs. So a stricter limit on the days would not reduce the noise.

**Floats:** 11 floats have 3 or more pairs.

- The spread is 2.2 within a float and 0.9 between floats (p = 0.04;
  `f_fit`: 0.12).
- Pairs of one float often share a far cycle, which makes them alike. With
  each far cycle used once, nothing is left between floats (43 pairs,
  p = 0.93). So `f` is not shown to belong to a float or a place.

**The three goals**

| goal | answer | how firm |
|---|---|---|
| 1. distribution | median +1.4 %, half width 2.0 | firm that it is above zero; the sample is mostly Mediterranean |
| 2. what it follows | perhaps `back`; nothing else | weak: none of 30 passes the correction |
| 3. noise | the control pairs scatter as much | firm that most of the spread is not special to near-backscatter; an intrinsic part up to 1.8 % is not excluded |

**Questions**

- F23. **Follow up the mismatch in the blue before the report?**
  (a) Yes, a short prompt before prompt 8: fit the mean offset with the
  other terms of the `l2gen` budgets already on disk (Lt, La, the water
  signal), to see which one flattens below 442 nm. It needs no download; or
  (b) no, go on to prompt 8 and list it there as an open point. I
  recommend (a), because it bears on whether to call the error "Rayleigh"
  at all.
>A. Yes, let us do this.   Please add it, and I will then ask you to run it.

#### 11. Prompt 7b: the shape of the offset in the blue (2026-12-26)

**The offset does not have the shape of the Rayleigh radiance. It has the
shape of an aerosol error that is zero near 750 nm and grows towards the
blue.** That is a likeness of shapes, not yet a cause: the offset does not
grow with the aerosol amount. The code is
`papers/bbp/Analysis/py/f_blue.py`, and the figure is
`figs/fig_f_blue.png`.

**The sample:** 35 real pairs from 18 floats have a budget. Their mean
offset flattens as that of all 99 does: it falls short of `f` · Lr by 21 %
at 400 nm (24 % for the 99) and 15 % at 413 nm (16 %).

**The flattening is in the data.** The offset at 400 nm falls short of
`f` · Lr by (95 % range over floats, 99 pairs unless noted):

| test | shortfall at 400 nm (%) |
|---|---|
| mean | 24 (17 to 39) |
| median | 20 (3 to 48) |
| one vote per float | 21 (14 to 34) |
| Mediterranean / elsewhere | 24 (16 to 53) / 25 (5 to 41) |
| `back` < 10° / 10–20° | 23 (14 to 40) / 26 (16 to 44) |
| `f_fit` in place of `f_442` | 24 (17 to 39) |
| `f` set at 555 nm | 32 (11 to 57) |
| the 64 pairs without a budget | 26 (18 to 44) |

- One weak spot: the median of the 35 pairs alone shows 3 % (−6 to +41).
- **It is not in the scatter of the control pairs.** Their first principal
  component holds 97 % of the variance and follows Lr from 400 to 500 nm
  (slope difference −0.3, −0.8 to +0.5). For the mean offset the
  difference is +2.0.
- **This also weakens an older argument.** Pairs with no change of `back`
  scatter with nearly the shape of Lr too. So a single offset that looks
  like Lr is no evidence for a Rayleigh error.

**The fits.** One amplitude, fitted to the mean of the 99 pairs from 400
to 672 nm. What is left is in 10⁻⁵ sr⁻¹. The p-value uses the full
covariance of the bands; a small one means the shape is wrong.

| model | amplitude | left at 400/413/442/490/555/620/672 nm | p |
|---|---|---|---|
| Lr | +1.6 % | −37/−22/−3/+6/+2/+1/−2 | 2 × 10⁻⁸ |
| Lt′ | +1.2 % | −22/−11/+1/+5/+2/0/−4 | 2 × 10⁻⁷ |
| Rrs | +11 % | −13/−12/−12/−10/+10/+14/+7 | 5 × 10⁻⁷ |
| La | +5.9 % | +66/+62/+49/+28/+4/−5/−12 | 2 × 10⁻⁸ |
| **La and a constant Rrs** | +43 %, −151 × 10⁻⁵ | +6/+8/+8/+3/−4/0/+1 | 0.04 |
| **La · ln(750/λ)** | +0.26 | +7/+10/+9/+4/−4/−1/−1 | 0.12 |

- **Excluded as the only cause:** the same percentage of Lr, of Lt′ (a
  calibration error), of La or of Rrs at every band; a constant radiance
  or Rrs; and NO₂. All have p < 10⁻⁵.
- **Lr with any second term of the prompt's list fails too** (p ≤ 3 ×
  10⁻⁴). Next to La · ln(750/λ), Lr gets −0.4 % (−0.8 to +0.1), so it is
  not needed. The best of the list is Lr
  with singly scattered Rayleigh light, with −3.5 % and +5.7 %. Opposite
  signs of that size make no physical sense.
- **La and a constant:** an amplitude of 43 % is not physical in itself.
  The two nearly cancel towards the near infrared. So the pair of terms
  describes an error of the *slope* of the aerosol spectrum.
- **La · ln(750/λ)** says that with one number: the aerosol of the near
  cycle would need an Ångström exponent larger by 0.26 (0.18 to 0.32),
  counted from 750 nm. `l2gen` measures the aerosol at 751 and 870 nm and
  extrapolates it to the visible.
- **It predicts the UV.** The `l2gen` runs also hold 346–400 nm, which no
  fit used. What is left there, in 10⁻⁵ sr⁻¹ (35 pairs):

| | 351 nm | 371 nm | 390 nm |
|---|---|---|---|
| offset | +125 ± 45 | +108 ± 38 | +106 ± 34 |
| Lr leaves | −176 ± 28 | −114 ± 18 | −61 ± 14 |
| La · ln(750/λ) leaves | −13 ± 28 | −13 ± 22 | 0 ± 19 |

**Cautions**

- **I chose this shape after seeing the first fits,** and it is the best of
  about 50 models. So its p-value is optimistic. On the 64 pairs without
  a budget it gives p = 0.015: far better than Lr (4 × 10⁻⁶), but not a
  perfect fit.
- **The anchor matters.** With the zero at 870 nm in place of 750 nm the
  fit fails (p = 2 × 10⁻⁴).
- **The offset does not scale with the aerosol.** It is 71 in the lower half
  of `aot_865` and 88 × 10⁻⁵ sr⁻¹ in the upper half, where there is 2.5
  times as much. The line through the pairs gives +74 (40 to 103) at zero
  aerosol. A wrong slope of the aerosol models would give zero there.
- **`angstrom` differs between the cycles:** near minus far is +0.19 (0.07
  to 0.33), and −0.03 (−0.21 to +0.14) for the control pairs. So the
  retrieval does depend on the geometry. But this sign would lower the
  near Rrs, not raise it.
- **Lr, Lt′ and singly scattered light cannot be told apart** by shape
  (likeness 0.998 to 1.000). All three fail.

**What could give both facts?** A small error of the radiance at 751 or
870 nm. The extrapolation would carry it into the blue with this shape,
at a size that does not depend on the aerosol. It could come from Rayleigh,
glint or stray light in the near infrared. I have not tested this.

**NO₂:** the runs do correct for it (`gas_opt = 495`), from a monthly
climatology. The amount removed is 5.5 × 10¹⁵ cm⁻² (3.1 to 6.3) in the 35
near cycles. An error of 10¹⁵ is worth 14 × 10⁻⁵ sr⁻¹ at 400 nm and 7 at
442 nm. So it could matter for one pair, but its shape does not fit the
mean, alone or with Lr.

**Is "Rayleigh" the right name?** No.

- **What prompt 8 should write:** "an additive offset whose size at 442 nm
  equals 1.4 % of the Rayleigh radiance". `f` stays a good measure of
  size, but it is not a Rayleigh error.
- It should add that the shape is that of an error in the aerosol
  extrapolation, and that the cause is open.
- **A Rayleigh error with another spectrum is not excluded,** such as a
  percentage that falls towards the UV, or one confined to the near
  infrared.

**One more change for `atmospheric_corrections_report.md`** (not made): it
says that an error of ε(λ, 870) would need added aerosol radiance with an
index near −4 (§6 and "Not tested"). The mean offset is flatter than that
in the blue: −3.0 from 400 to 500 nm.

**Questions**

- F24. **Test an error in the near infrared before the report?**
  (a) Yes, a short prompt 7c: rerun `l2gen` for the near cycles of the eight
  first pairs with the gain at 751 nm, at 870 nm and at both changed by
  ±1 %. Compare the change of Rrs with the shape of the mean offset, and
  say how large an error it takes. The L1B files of these cycles are still
  on `profx`, so nothing is downloaded, and a run takes seconds; or
  (b) no, write the report now with this as its first open point. I
  recommend (a): it could turn a likeness of shapes into a mechanism, or
  rule it out.
>A. Yes, (a)

#### 12. Prompt 7c: an error in the near infrared (2026-12-26)

**A near-infrared error can copy the shape and the size of the offset, but
it is not a convincing cause.** It must be an error of 1.9 % between two
groups of bands that NASA rates as tied to about 0.2 %. It must also depend
on the geometry, and it moves the retrieved `angstrom` the wrong way. The
code is `papers/bbp/Analysis/py/f_nir.py`, and the figure is
`figs/fig_f_nir.png`.

**A correction to F24 and to entry 11.** `l2gen` does not use two aerosol
bands here but eight (`aer_opt = -18`, spectral matching): 751, 753, 774,
777, 779, 865, 867 and 870 nm. 870 nm sets the amount, and the mean ratio of
the others to it sets the slope. So I changed whole groups: **short**
(751–779 nm), **long** (865–870 nm) and **all** eight. The runs with 751 nm
or 870 nm alone are kept for comparison.

**The runs:** 21 for each of the 16 cycles, 336 in all, none missing. The
gains are changed by ±0.5 and ±1 %, and by ±2 % for *long* and *all*. The
runs with unchanged gains give the baseline exactly.

**The response,** in 10⁻⁵ sr⁻¹ per +1 % of Lt (mean of the 8 near cycles,
median over the box):

| bands changed | 351 | 400 | 442 | 490 | 555 | 672 nm | `angstrom` |
|---|---|---|---|---|---|---|---|
| short | −99 | −72 | −57 | −44 | −32 | −16 | +0.24 |
| long | +69 | +49 | +38 | +28 | +18 | +6 | −0.20 |
| all | −30 | −23 | −20 | −16 | −13 | −9 | +0.05 |

- **The aerosol step amplifies small errors.** 1 % at the long bands moves
  Rrs(442) by half of the mean offset (79).
- **It is close to linear** up to ±2 %, at the pixel and over the box: to
  about 5 % for one sign, and the two signs differ by up to 10 %.
  The models do change (at 1 %, in about 60 % of the cycles for *short* or
  *long*), but without large jumps.

**The shape,** by the test of entry 11 (99 pairs, 400–672 nm):

| model | amplitude | p |
|---|---|---|
| La · ln(750/λ), entry 11 | 0.28 | 0.12 |
| **short and long, free mix** | +0.5 and +2.7 % | 0.03 |
| **long** | +1.9 % (1.5 to 2.2) | 0.03 |
| short | −1.0 % | 1 × 10⁻⁴ |
| all | −1.2 % | 2 × 10⁻⁷ |
| `f` · Lr | +0.8 % | 2 × 10⁻⁸ |

- **An error of the long bands comes close.** It leaves at most 12 × 10⁻⁵
  sr⁻¹ from 400 to 672 nm, and 10 × 10⁻⁵ in the UV, which was not fitted.
- What counts is the long bands *relative* to the short ones: +1.9 % at
  865–870 nm with 751–779 nm correct.

**Whole sources.** A real source acts on the visible too, not only through
the aerosol. I added both parts (99 pairs):

| source | p |
|---|---|
| Rayleigh error, the same percentage at every band | 8 × 10⁻⁹ |
| Rayleigh error, only in the near infrared | 1 × 10⁻⁶ |
| calibration error, the same percentage at every band | 9 × 10⁻⁹ |
| added white light (glint, foam, thin cloud, stray light) | 1 × 10⁻⁸ |

- **All four are excluded as the only cause.** The Rayleigh error at every
  band needs +2.7 % and leaves −75 × 10⁻⁵ sr⁻¹ at 400 nm, worse than the
  Lr of the visible alone.

**The three predictions**, for the long bands at the fitted +1.8 %:

| prediction | result |
|---|---|
| **no growth with the aerosol** | holds: +60 for the 8 cycles with less aerosol, +69 × 10⁻⁵ sr⁻¹ for the 8 with 1.6 times as much (ρ = +0.11) |
| **the retrieved aerosol** | **fails:** `angstrom` falls by 0.36, but the near cycles have it *higher* by 0.19 (0.07 to 0.33). `aot_865` does not move, but the near cycles have it lower by 0.020 |
| **near against far** | the same error in both cycles cancels: +8 ± 6 × 10⁻⁵ sr⁻¹ is left of 79 |

- **The `angstrom` conflict is serious.** Without the error the near cycles
  would have to be higher by 0.55. The control pairs show no such
  difference (−0.03).
- **A calibration error common to all pixels is excluded** by the third
  test. The error would have to differ between near and far. The near and
  far cycles do sit at different scan positions (`iy` about 780 and 140),
  so an error along the scan is not excluded by this test alone.

**The size is not plausible as a calibration error.**

- NASA's table gives 0.72–0.73 % for each of the eight bands, with a
  correlation of 0.97–0.98 between the short and the long ones. So their
  ratio is known to about 0.2 %, and the error needed is 1.9 %.
- That table is for the instrument as a whole. It does not say how the error
  varies along the scan.
- The vicarious gains of these eight bands are exactly 1. Nothing is
  corrected there.
- +1.8 % of Lt at 870 nm is 4.2 % of the Rayleigh radiance or 3.4 % of the
  aerosol radiance at that band.

**So a near-infrared error is only allowed, and not likely.**

- **It cannot be** Rayleigh, white light or a calibration error common to
  all bands, nor any error common to near and far.
- **It could be** an error that separates 865–870 from 751–779 nm and
  changes with geometry, such as the scan dependence of the calibration.
  Gas absorption near 760 nm is another, because the air mass differs. I
  tested neither, and both have the `angstrom` conflict.
- **What is left to test is the aerosol models near backscatter.** A wrong
  phase function there would pick a wrong model and also give a wrong slope
  to the blue. The retrieved `angstrom` could then be too high while too
  little blue light is removed. That would solve the `angstrom` conflict.
  It would not explain why the offset does not grow with the aerosol.

**What prompt 8 should write**

1. The offset at 442 nm equals 1.4 % of the Rayleigh radiance, but it is
   not a Rayleigh error, in the visible, in the near infrared or in both.
2. It has the shape of an error in carrying the aerosol from the near
   infrared to the blue.
3. A radiance error of 1.9 % between 865–870 and 751–779 nm would do it in
   shape and size, but it conflicts with `angstrom` and with NASA's
   uncertainties.
4. The cause is open. The first candidate is the aerosol models near
   backscatter, which also has an argument against it.

**Limits of this test:** the response comes from eight hand-picked near
cycles. It varies little between them (38 ± 6 per % for *long*).

**No new question.** Prompt 8 can be run next.

## Logs

### 2026-12-25 (Doc created, Next steps prompt 17 of atmospheric_corrections.md)

Created this prompt doc. No `l2gen` run was made. Model: Fable 5.2.

- **Sections:** Goals, Context (reports, definitions, what we know, the
  cost of one estimate, the pair counts, code in place), Code, Matchup
  Sample, a Prep prompt, a draft plan, and ten questions in Q&A/Prep
  (F1–F10).
- **Counted** from `fig_offset.load_table()`: 590 near matchups from 267
  floats; 420 near cycles in 146 floats that also have a far cycle at
  `back` > 50°.
- **Measured** on the laptop: a cycle folder holds 1.7 GB of L1B, 0.37 GB
  of NASA L2 and 0.2 GB of runs.
- **Noted:** one pair's offset has a 1σ of about 1.1 % in `f` at 442 nm,
  from the L2 uncertainties. That is why F3 and F6 ask about a spectral
  fit and control pairs.

### 2026-12-25 (Answers F1–F10 read, doc revised, Prep prompt 1)

Model: Fable 5.2. Nothing was run, and no prompts were written.

- **Revised:** a new section "Decisions" in Context with the ten
  answers; definitions of `f_442`, `f_fit`, control pair and shortcut
  `f`; the machine line in Context (workstation for `l2gen`); the draft
  plan, now with the pair count and the shortcut ahead of any download.
- **Learned from `l2gen_humid.py`:** the limits of prompt 14 were two
  tiers on bbp (10 % and 20 %) and 25 % on chlorophyll. There was no
  limit on the days apart.
- **Learned:** F3 and F9 conflict in part. The shortcut gives `f` with
  no download, but the Lr check needs the L1B file.
- **Questions:** Q&A/Prep entry 2, F11–F14 (bbp limit and days,
  several partners, how much `l2gen` after the shortcut, disk).

### 2026-12-25 (Answers F11–F14 read, nine prompts written, Prep prompt 2)

Model: Fable 5.2. Nothing was run.

- **Revised:** a second Decisions section in Context (30-day limit, one
  pair for each near cycle, the 2 % test of the shortcut, 30 pairs
  through `l2gen` if it passes, 150 GB on `profx`). The machine line now
  says every prompt runs on `profx`.
- **Written:** prompts 1–9 under "Prompts/f estimates", replacing the
  draft plan. Each is for Opus 5.5. Prompts 1, 2, 4 and 5 end with a
  stop.
- **Read for the prompts:** the docstrings of `l2gen_run.py`,
  `l2gen_budget.py`, `l2gen_switches.py` and `l2gen_humid.py`, to name
  the functions each prompt should reuse.
- **Noted:** the conversion of Lr to Rrs units needs t_sen, which
  depends on the aerosol. Prompt 2 asks for the error of each factor.
- **Details:** Q&A/Prep entry 3.

### 2026-12-25 (The list of pairs and control pairs, prompt 1)

Model: Opus 5.6. Run on `profx`. Nothing was downloaded. Details are in
Q&A/Prep entry 4.

- **Code:** new `papers/bbp/Analysis/py/f_pairs.py`. `l2gen_humid.search()`
  has a new argument `skip` (default: as before), so that the pairs already
  run can be kept in.
- **Result:** 91 real pairs (31 floats) and 39 control pairs (22 floats),
  209 distinct cycles. All control pairs that exist are kept: 46 were
  wanted.
- **Files:** `f_pairs.csv` and `f_pairs_report.txt` in
  `$PAB_DATA_DIR/scrutinize/f_estimates/`, and `figs/fig_f_pairs.png`.
- **Learned:**
  - Only two of the eight pairs already run pass the limits. The four of
    float 3902641 fail because its Argo chlorophyll is below zero.
  - The limit of 30 days costs most: 166 near cycles become 91.
  - The control pairs are further apart in time than the real pairs, and
    only 8 can be drawn with the same distribution of days.
  - 55 of the 91 real pairs are in the Mediterranean.
- **Open:** F15–F18. Prompt 2 can run before they are answered.

### 2026-12-25 (The shortcut passes, prompt 2)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 5.

- **Code:** new `papers/bbp/Analysis/py/f_shortcut.py` (`inputs`, `test`).
  It needs `OS_COLOR`, for the OCSSW tables.
- **Result:** Lr in Rrs units at 442 nm is within 0.13 % of `l2gen` on all
  16 cycles (limit 2 %), and within 0.19 % at every gas-free band from 413
  to 586 nm. `f` of the eight pairs agrees to 0.002 %.
- **Runs:** one short `l2gen` run (`f_inputs`) of each of the 16 cycles, to
  check wind, ozone, azimuth and chlorophyll. No download.
- **Pair list redone** with the pairs with chlorophyll below zero left in
  (F16): 99 real and 41 control pairs, 222 cycles.
- **Files:** `f_shortcut_test.csv`, `f_shortcut_report.txt`, `f_pairs.csv`
  and `f_pairs_report.txt` in `$PAB_DATA_DIR/scrutinize/f_estimates/`;
  `figs/fig_f_shortcut_test.png` and `figs/fig_f_pairs.png`.
- **Learned:**
  - F0, tg_sol and ozone cancel in Lr_Rrs. Only t_sol and t_sen need the
    aerosol, and `aot_865`, `angstrom` and the RH are enough for them.
  - `l2gen` numbers its aerosol models from 1. `l2gen_budget.AER_MODELS`
    takes them from 0, so the model names in the earlier report and the
    models of its swap switch are wrong. `f` is not affected.
  - The L2 wavelengths are rounded to 1 nm; the tables use the exact band
    centres.
- **Open:** F19. Prompt 3 can run.

### 2026-12-25 (The table of f, prompt 3, and the model names, F19)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 6.

- **Code:** new `papers/bbp/Analysis/py/f_table.py` (`fetch`, `clouds`,
  `status`, `table`). The background steps restart where they stopped.
- **Fetched:** 475 MERRA-2 files (14 GB) and the L2 flag boxes of the 222
  cycles; none failed.
- **Result:** median `f_442` is +1.39 % for the 99 real pairs and −0.13 %
  for the 41 control pairs; `f_fit` gives +1.76 and −0.02. The difference
  is +1.5 % (95 % range 0.9 to 2.3) in `f_442`.
- **F19:** the aerosol model lookup counts from 1 in `l2gen_budget`,
  `l2gen_switches` and `l2gen_rayleigh`. The `sw_ref_pair` and `sw_swap`
  runs are redone, the old ones are in `runs/old_0based/`. The changes for
  the report are listed in entry 6, not made.
- **Files:** `f_table.csv`, `f_table_report.txt`, `f_clouds.csv` in
  `$PAB_DATA_DIR/scrutinize/f_estimates/`; `switches_report.txt`;
  `figs/fig_atmcorr_switches.png`.
- **Learned:**
  - The typical `f` is about half that of the pairs picked by hand.
  - A single pair has a 1σ of 1.1 %, and the control pairs scatter nearly
    as much as the real ones. Only the ensemble shows `f`.
  - The Rrs errors are shared between bands, so a band-by-band χ² says
    little about the shape.
- **Open:** F20, F21.

### 2026-12-25 (The l2gen driver and the pilot, prompt 4)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 7.

- **Code:** new `papers/bbp/Analysis/py/f_batch.py` (`list`, `pilot`,
  `run`, `status`, `stop`).
- **List:** 30 real and 10 control pairs, 76 cycles, in
  `f_l2gen_list.csv` (seed 20261225).
- **Pilot:** 4 real pairs and 1 control pair, 10 cycles, no failure. All 10
  baselines equal the NASA L2, and all budgets close to 0.6 × 10⁻⁵ sr⁻¹ or
  better. It took 8.7 minutes and keeps 0.30 GB per cycle.
- **Shortcut:** `f` agrees with `l2gen` to 0.002 % on the five new pairs.
- **Files:** `f_l2gen_list.csv`, `f_batch_status.csv`, `f_batch_logs/` and
  `f_batch_pilot*.log` in `$PAB_DATA_DIR/scrutinize/f_estimates/`; ten new
  matchup folders; nine L1B files deleted, one kept for a later pair.
- **Learned:**
  - `l2gen` writes its output in place, so a killed run leaves a file that
    looks finished. The driver takes an output as complete only if the
    log is not older.
  - The fraction removed by the Lr check is not useful where the offset is
    near zero.
- **Open:** nothing. The full run is prompt 5.

### 2026-12-25 (The full l2gen run started, prompt 5)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 8.

- **Started** `f_batch.py run` at 20:02 PT, PID 965156, detached, for the
  66 cycles left. The log is `f_estimates/f_batch.log`.
- **Checked:** the disk, the OCSSW version, that the process is free of my
  shell, and the first four baselines (equal to the NASA L2).
- **Expected end:** near 21:00 PT.
- **Open:** the result of the run. Prompt 6 collects it.

### 2026-12-25 (The full l2gen run finished, prompt 5)

Model: Opus 5.6. Run on `profx`.

- **All 40 pairs are complete** (76 cycles), with no failed steps. The main
  run took 49 minutes. All 76 baselines equal the NASA L2 at the fitted
  pixel within one quantization step, and all budgets close.
- **Two Lr checks failed at first:** 1902347/347–351 and 2903797/209–204.
  `fig_offset.power_law` crashed when the offset is negative at every band
  of the fit. It now gives NaN for the log-log slope in that case; other
  results do not change. With JXP's approval I fixed it and ran the two
  again: `f` is −0.82 % and −3.40 %.
- **Disk:** 88 GB. The driver holds no L1B files any more.
- **Learned:** the failure hit only pairs with a negative `f`. Leaving them
  out would have biased the `l2gen` median upwards.
- **Open:** nothing. Prompt 6 can run.

### 2026-12-25 (The l2gen results collected, prompt 6)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 9.

- **Code:** new `papers/bbp/Analysis/py/f_collect.py`; `f_table.py` adds
  its columns and the three older pairs outside the limits.
- **Shortcut:** `f` agrees with `l2gen` to 0.006 percentage points on the
  40 drawn pairs (median 0.0002).
- **Lr check, 30 real pairs:** 19 have no offset above 2σ. Of the other 11,
  1 closes, 3 over-correct in the red, 1 under-corrects and 6 are mixed.
  With the noise at 442 nm counted, 10 of the 11 allow the shape of Lr.
- **Corrected:** the Lr check of 3902641/33–40 had used the run of pair
  33–32. The run is now named by pair, and the check is repeated.
- **Files:** `f_l2gen.csv`, `f_l2gen_report.txt`, `f_table.csv` and
  `f_table_report.txt` in `$PAB_DATA_DIR/scrutinize/f_estimates/`;
  `figs/fig_f_shortcut_check.png`.
- **Learned:**
  - A run that depends on a pair must carry the pair in its name.
  - The Lr check in `l2gen` equals the arithmetic to 0.5 × 10⁻⁵ sr⁻¹.
  - The three 3902641 pairs that close were not typical.
- **Open:** F22.

### 2026-12-26 (The distribution of f and what it follows, prompt 7)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 10.

- **Code:** new `papers/bbp/Analysis/py/f_follow.py` (under a minute).
- **Distribution:** median `f_442` +1.39 % (1.01 to 1.73) for the real and
  −0.13 % (−0.81 to +0.48) for the control pairs.
- **Noise:** the spread of the real pairs (2.0 %) is no larger than that of
  the control pairs. The intrinsic spread is consistent with zero, and at
  most about 1.8 %.
- **Dependences:** none of 30 survives the correction. `back` of the near
  cycle is the best candidate (ρ = −0.26).
- **Shape of Lr (F22):** the mean offset agrees with `f` · Lr at 555, 620
  and 672 nm, but is 16 % below it at 413 nm and 24 % at 400 nm.
- **Files:** `f_follow_report.txt`, `f_dependence.csv` and `f_spectra.npz`
  in `$PAB_DATA_DIR/scrutinize/f_estimates/`; figures
  `fig_f_distribution.png`, `fig_f_vs_geometry.png`,
  `fig_f_vs_atmosphere.png`, `fig_f_vs_scene.png`, `fig_f_days_floats.png`.
- **Learned:**
  - The Rrs uncertainties explain only a third of the variance, also where
    no offset is expected.
  - Pairs that share a far cycle look like a difference between floats.
  - A slope over the whole visible hid the mismatch in the blue.
- **Open:** F23.

### 2026-12-26 (Answer F23 read, prompt 7b written)

Model: Opus 5.6. Nothing was run.

- **F23 is (a).** Prompt 7b asks which term of the budget has the shape of
  the mean offset below 442 nm. It is numbered 7b so that "prompt 8" still
  means the report in the earlier entries.
- **Added to what F23 proposed:** a test that the flattening is in the data
  before any fit, the control pairs as a check, and NO₂ as a candidate.
- **Prompt 8** now includes a section and the figure of prompt 7b.
- **Open:** nothing.

### 2026-12-26 (The shape of the offset in the blue, prompt 7b)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 11.

- **Code:** new `papers/bbp/Analysis/py/f_blue.py` (under a minute).
- **The flattening is real:** it holds for the mean, the median, one vote
  per float, both regions, both ranges of `back` and other anchors. It is
  not in the scatter of the control pairs.
- **Excluded as the only cause:** a fixed percentage of Lr, Lt′, La or Rrs,
  a constant, and NO₂. Lr with any second term fails too.
- **What fits:** La · ln(750/λ), an aerosol error that is zero at 750 nm. It
  leaves at most 10 × 10⁻⁵ sr⁻¹, and predicts 351–390 nm unseen. It was
  chosen after the first fits.
- **Against it:** the offset does not grow with the aerosol amount.
- **Files:** `f_blue_report.txt` and `f_blue_terms.npz` in
  `$PAB_DATA_DIR/scrutinize/f_estimates/`; `figs/fig_f_blue.png`.
- **Learned:**
  - The scatter between pairs has nearly the shape of Lr by itself. A
    match with Lr in one pair proves little.
  - The bands need their full covariance. A fit weighted band by band could
    not tell the models apart.
  - The UV bands of the `l2gen` runs are a strong test.
- **Open:** F24.

### 2026-12-26 (Answer F24 read, prompt 7c written)

Model: Opus 5.6. Nothing was run.

- **F24 is (a).** Prompt 7c changes the gains at 751 and 870 nm in `l2gen`
  and asks whether the response has the shape and the size of the offset.
- **Added to what F24 proposed:** the far cycles, because an error common to
  both cycles may cancel; steps of 0.5 %, and the median over the box,
  because the aerosol models change in steps; and the check against the
  retrieved `angstrom` and `aot_865`.
- **Prompt 8** now includes prompt 7c.
- **Open:** nothing.

### 2026-12-26 (A near-infrared error, prompt 7c)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Prep entry 12.

- **Code:** new `papers/bbp/Analysis/py/f_nir.py` (`run`, `status`,
  `report`). `f_blue.cov_models` now takes a list of models.
- **Runs:** 336 `l2gen` runs, about 20 s each, 8 at a time, all complete.
  They are in `runs/nir_*` of the 16 cycle folders.
- **Corrected:** `l2gen` uses eight aerosol bands here, not two.
- **Result:** +1.9 % at 865–870 nm against 751–779 nm copies the shape and
  the size of the offset (p = 0.03). It conflicts with the retrieved
  `angstrom`, it cancels if common to near and far, and NASA's
  uncertainties allow about 0.2 %.
- **Excluded:** Rayleigh (everywhere or only in the near infrared), a
  calibration error common to all bands, and white light.
- **Files:** `f_nir_report.txt`, `f_nir_status.csv` and the logs in
  `$PAB_DATA_DIR/scrutinize/f_estimates/`; `figs/fig_f_nir.png`.
- **Learned:**
  - The first start failed: netCDF4 must not be read in threads. The driver
    now uses processes.
  - A source must be tested with its effect in the visible and in the near
    infrared together.
- **Open:** nothing.

### 2026-12-26 (The report on f, prompt 8)

Model: Fable wrote the report; Opus 5.6 checked and corrected it. Run on
`profx`.

- **Written:** `papers/bbp/Analysis/f_estimates_report.md`, with all ten
  figures of prompts 1–7c. No other report was edited. The changes for
  `atmospheric_corrections_report.md` and for "What we know so far" are
  listed in its §11.
- **Checked:** the main numbers against the text reports in
  `$PAB_DATA_DIR/scrutinize/f_estimates/`, and the figure links.
- **Added after the check:** the shape La · ln(750/λ) is the best of 51
  models, and on the 64 pairs without a budget it gives p = 0.015 (Lr:
  4 × 10⁻⁶). No report file holds these two p-values. I computed them
  again with `f_blue.cov_models`, and they agree with entry 11.
- **Differences from the entries** (the report has the right values):
  - Entry 11, table of the fits: the amplitudes are from the weighted
    fit and the p-values from the full-covariance test, whose amplitudes
    differ (Lr: +1.6 against +0.8 %). "La and a constant Rrs" is +41 %
    and −141 × 10⁻⁵ in the full-covariance fit, not +43 % and −151.
  - Entry 12: "linear to about 5 %" was too strong; corrected there.
- **Open:** the cause of the offset. Prompt 9 is optional and is a draft
  to be revised first.
