# Compare with MODIS

## Goals

This prompt doc will be used to compare PACE observations of our matchups with
MODIS observations of the same matchups.

We want to know:

1. Does MODIS show similar offsets to PACE in the blue?
2. Does MODIS show high Rrs near 650nm?

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in
retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Every prompt of "Prompts/Execution" is run on the CA workstation,
`profx` (Q&A/Prep M10).

Reports, to read before starting. All are in `papers/bbp/Analysis/`:

- `atmospheric_corrections_report.md`: the `l2gen` runs on eight pairs.
  §8 has the offsets, §9 the budget and the conversion to Rrs units, §11
  the visible-only Rayleigh check, §12 the table of `f`, §15 the open
  points. This doc bears on open point 1 there (which cycle carries
  the error) and on hypothesis §14 (what the two sensors share).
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

### MODIS

I have heard that the ocean color product of MODIS has been degrading.
We may need to restrict to first 1 or 2 years of PACE when making comparisons.
But we wish to confirm this before making any decisions.

### Decisions (Q&A/Prep entries 1–3)

- **The main result (M20, M28):** PACE − MODIS Rrs at the same matchup,
  in sr⁻¹, against PACE's `back`. The absolute level is reported and
  interpreted, with the degradation of MODIS acknowledged. The ratio
  PACE / MODIS is given beside it (M33).
- **Secondary (M22, M38):** MODIS near minus far in its own `back`, and
  a MODIS `f`. They come last, and only if at least 15 MODIS pairs
  exist.
- **Sample (M6, M19):** the PACE matchups of the Matchup Sample before
  1 March 2026: 2,175 matchups, 472 near and 498 at `back` > 50°.
  Results are also split by 2024, 2025 and early 2026.
- **Sensor (M7):** Aqua MODIS only, NASA L2 OC (`MODISA_L2_OC`,
  R2022.0.3). No `l2gen` on MODIS except the check of the shortcut
  (M9, M23).
- **The MODIS pixel (M6, M18, M24, M34, M36):** the nearest pixel to
  the float that is unflagged under PAB's standard ocean mask, within
  3 km of the float, within 4 h of the float, and within 3 km of
  PACE's fitted pixel. The 3 × 3 median and scatter, and every flag
  bit, are stored beside it.
- **Time between the satellites (M35):** stored, not limited.
- **Bands (M2, M25, M29):** 412, 443, 488, 531, 547, 667 and 678 nm.
  The land bands 469, 555 and 645 nm are stored and not used.
- **Band matching (M8):** PACE averaged over each MODIS band's spectral
  response.
- **The red (M16):** Rrs at 667 and 678 nm, MODIS against PACE. No
  water model, no MODIS bbp (M17).
- **How "similar" is judged (M30):** in sr⁻¹ against PACE's own near
  minus far offset at the same band and on the same matchups. Percent
  is given beside it.
- **The degradation (M11, M12, M31):** not tested, and no third sensor.
  PACE − MODIS of the far matchups is shown against date, as a
  description.
- **Comparisons (M32):** PACE's `back`, the year, Argo bbp(700), Argo
  chlorophyll, the solar zenith, MODIS's own `back`, and the time
  between the two satellites.
- **MODIS angles (M21):** computed from position, time and the place in
  the scan; checked against about ten geolocation files; all files
  are downloaded only if `back` differs by more than 1°.
- **Aerosol (M37):** `aot_869` and `angstrom` of MODIS are stored and
  compared with PACE's.
- **Errors (M26):** estimated from the data, and stated as approximate.
- **Reading (M27):** lazy reads over https; one small cached table.
- **Machine and models (M10, M15):** `profx`. Fable writes the prompts,
  Opus runs them. The report is
  `papers/bbp/Analysis/modis_compare_report.md`.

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

1. Read the context.  Then ask me a series of prompts discussing 
the goals of this doc.
Use Fable.  Log your work.

2. I have answered the first round of questions in Q&A/Prep.
Please review my answers and ask me another round. 
Do not generate any prompts yet.
Use Fable.  Log your work.

3. I have answered the second round of questions in Q&A/Prep.
Please review my answers and ask me one more round. 
Do not generate any prompts yet.
Use Fable.  Log your work.

4. I have answered the third round of questions in Q&A/Prep.
Please review my answers and write a series of prompts to perform
the work using Opus.  Write them in the `Prompts/Execution` section below.
Use Fable.  Log your work.

### Execution

Run on the CA workstation, `profx`. The prompts follow the Decisions
section of Context. New modules go in `papers/bbp/Analysis/py/` and
start with `modis_`. Caches go under
`$PAB_DATA_DIR/scrutinize/modis_compare/`. Figures are named
`figs/fig_modis_*.png`. Every prompt ends with a short entry in
Q&A/Execution (what was found, with the numbers) and a log entry.

**Main part**

1. Check the setup, then find the Aqua granules. Read no data file.

   - **Check the setup first** and say what is missing: the repository
     is up to date, the `ocean14` environment, the Earthdata login,
     `$PAB_DATA_DIR/v2/pab.db`, and the caches that
     `fig_offset.load_table()`, `l2gen_humid.load()` and
     `fig_atmcorr.load_aerosol()` need. If data are missing, stop and
     ask me to copy them from the laptop.
   - **The sample:** `fig_offset.load_table()`, cut to PACE
     `time_start` before 1 March 2026. Parse `time_start` with
     `format='mixed'`. Confirm 2,175 matchups, 472 near.
   - **Write `modis_match.py`.** For each matchup, search CMR for
     `MODISA_L2_OC` granules that cover the float position within 4 h
     of the float profile. Leave out NRT granules. Keep every
     candidate, ordered by the time from the float.
   - **Write** `modis_granules.csv`: the matchup, the granule name and
     URL, its start time, Aqua − float and Aqua − PACE in hours.
   - **Report** the number of matchups with at least one granule, by
     year and by PACE `back` group (< 20°, 20–50°, > 50°), at limits of
     3 h and 4 h. Compare with the 120-matchup sample of Q&A/Prep
     entry 2.

   Use Opus. Log your work.

2. A pilot read of 40 matchups.

   - **Draw** 40 matchups with a granule, at random with a fixed seed,
     spread over the three years.
   - **Extend `modis_match.py`** with the read of one matchup, lazily
     over https as `fig_atmcorr.read_pixel` does. Read only the lines
     around the float, not the granule.
   - **The pixel:** the rule of Decisions. Take the scan-line time for
     the 4 h limit. Find PACE's fitted pixel position from `pab.db`
     (read only) or the PACE L2 file, and say which. If the first
     granule gives no pixel, try the next candidate.
   - **Check the flag bits** of the MODIS file against
     `pab.pace.flags`, as `fig_atmcorr.check_flag_bits` does for PACE.
   - **Store** for each matchup: the granule, line and pixel, position,
     scan-line time, distances to the float and to PACE's pixel, the
     ten Rrs bands, their 3 × 3 median, scatter and number of
     unflagged pixels, `aot_869`, `angstrom`, `chlor_a`, `l2_flags`,
     `processing_version`, the read time, and why a matchup was
     dropped.
   - **Report** how many of the 40 give a pixel and what removed the
     others, the read time per matchup, and the time the full run will
     take. Show ten rows.
   - **Stop** and ask me before the full run.

   Use Opus. Log your work.

3. The full extraction.

   - **Run** the read of prompt 2 on every matchup with a granule, in
     the background: `nohup`, a log file, and a status file with one
     line per matchup. A re-run skips what is done. Retry a failed read
     three times.
   - **Write** `modis_pixels_v2.1.csv`, keyed by `matchup_id`.
   - **Report,** by year and by PACE `back` group: the matchups left
     after each step (a granule within 4 h, an unflagged pixel within
     3 km of the float, within 3 km of PACE's pixel). Give the
     fractions with MODGLINT and PRODWARN set, and the versions found.
   - **Say** how many near and far matchups (PACE `back`) remain. If
     fewer than 100 near remain, stop and tell me.

   Use Opus. Log your work.

4. The MODIS angles.

   - **Write `modis_geom.py`.** The sun from the pixel position and
     scan-line time. The sensor zenith and azimuth from the pixel's
     place in the scan and the orbit, without a download. Then `back`
     and `glint` with `fig_red_scan.view_angles`, and the air mass.
   - **Check** on ten matchups spread over the scan and the latitudes:
     download the MODIS geolocation file of each granule (find its
     short name in CMR) and compare θ_s, θ_v, Δφ and `back` at the
     pixel. Delete the files afterwards.
   - **Pass** if `back` agrees within 1° on all ten. If not, say what
     is wrong and stop; do not download every file without asking.
   - **Add** the angles to the cached table.
   - **Report** the distribution of MODIS `back`, MODIS `back` against
     PACE `back` (`figs/fig_modis_geom.png`), and the number of
     matchups that are near and far for MODIS.

   Use Opus. Log your work.

5. PACE at the MODIS bands, and the comparison table.

   - **The response functions** of Aqua MODIS: from the OCSSW share
     tree (`$OCSSWROOT/share/modisa/`) or NASA's ocean color site. Say
     which file. Use the in-band part and normalise it.
   - **Write `modis_compare.py`.** Average each PACE spectrum of
     `load_table()` over each of the ten bands. Check that no band
     falls on the 588–613 nm gap or outside 400–699 nm, and say what
     you do at 412 nm, where the response reaches below 400 nm.
   - **The PACE error** of a band: the response-weighted mean of the
     Rrs uncertainty (bands taken as fully correlated).
   - **Compare** with PACE at the nearest wavelength, per band: the
     median difference in sr⁻¹ and in percent.
   - **Build** `modis_compare_v2.1.csv`, one row per matchup: PACE and
     MODIS Rrs at each band, D = PACE − MODIS and PACE / MODIS, and
     the quantities of Decisions (Comparisons), with Argo chlorophyll
     from `l2gen_humid.load()` and PACE's aerosol products from
     `fig_atmcorr.load_aerosol()`.
   - **Report** the median D and ratio per band over all matchups,
     with bootstrap 16–84 % ranges. No interpretation yet.

   Use Opus. Log your work.

6. The main result: PACE − MODIS against PACE's `back`.

   - **Figure** `figs/fig_modis_back.png`: D against PACE `back` for
     the five bands from 412 to 547 nm. Binned medians with bootstrap
     ranges (`fig_red_scan.binned_boot`), at least 20 matchups in a
     bin.
   - **Three numbers per band,** each with its range:
     - D of the near matchups, and D of the far matchups
       (`back` > 50°);
     - ΔD = D(near) − D(far);
     - PACE's own offset on the same matchups: band-averaged PACE Rrs,
       near minus far.

     Give them pooled and per float (floats with at least 3 near and
     3 far), as in `additive_offset_report.md`.
   - **Read them as follows,** and say which case holds at each band:
     - ΔD is consistent with PACE's offset: MODIS does not see the
       offset, so it belongs to PACE;
     - ΔD is consistent with zero while PACE's offset is not: MODIS
       sees the same offset;
     - neither: say what fraction MODIS sees.
   - **The absolute level:** D of the far matchups is the PACE − MODIS
     level away from backscatter. Give it in sr⁻¹ and in percent of
     the MODIS Rrs.
   - **The spectrum:** ΔD and D(far) against wavelength, with a
     power-law index from the five bands (`fig_offset.power_law`),
     beside PACE's offset. Say that five bands limit the index.
   - **A check on MODIS's own geometry:** repeat ΔD with only the
     matchups where MODIS is itself far (MODIS `back` > 40°).
   - **Errors (M26):** the bootstrap ranges; the scatter of D among far
     matchups; the 3 × 3 scatter of MODIS. State them as approximate.

   Use Opus. Log your work.

7. What PACE − MODIS depends on.

   - **Date (M31):** D of the far matchups against date, per band, in
     quarters and by year (`figs/fig_modis_date.png`). Say whether the
     level moves by as much as ΔD of prompt 6. This is a description,
     not a test of the degradation.
   - **By year:** the three numbers of prompt 6 for 2024, 2025 and
     early 2026.
   - **Argo bbp(700):** ΔD and D(far) in bins of bbp, with the flat
     and the proportional models of `fig_offset.excess_bins`. Is the
     difference additive?
   - **The others:** D against Argo chlorophyll, the solar zenith,
     MODIS `back`, Aqua − PACE in hours, and the distance between the
     two pixels (`figs/fig_modis_depend.png`). For each, say whether
     ΔD changes when the sample is cut in two at the median.
   - **The MODIS flags:** repeat ΔD without the matchups that carry
     MODGLINT, PRODWARN or HIPOL (E3), each on its own and together.
   - **Report** which dependences are larger than the ranges, in one
     table.

   Use Opus. Log your work.

8. The red: 667 and 678 nm (goal 2).

   - **The noise first.** From the 3 × 3 scatter and the scatter of D
     among far matchups, give the 1σ of one MODIS Rrs at 667 and
     678 nm. Compare it with PACE's red-continuum offset (4–6 × 10⁻⁵
     sr⁻¹, `additive_offset_report.md`) and say how many matchups a
     detection needs.
   - **Then** the three numbers and the three cases of prompt 6 at 667
     and 678 nm, and D and the ratio against PACE `back`
     (`figs/fig_modis_red.png`).
   - **The level:** is PACE higher than MODIS in the red at every
     geometry? Give D(far) and the ratio.
   - **678 nm** sits on the fluorescence line: give `nflh` of MODIS
     for the near and far groups, to show the two groups hold the same
     water.
   - **645 nm:** do not use it. Say only whether it is there for every
     matchup, and its 3 × 3 scatter.

   Use Opus. Log your work.

9. The aerosol products.

   - **Compare** `aot_869` of MODIS with `aot_865` of PACE, and the two
     `angstrom`, per matchup. Check first that the two exponents are
     defined over the same wavelengths, and say so if not.
   - **Against PACE `back`:** the differences PACE − MODIS, binned, and
     near minus far (`figs/fig_modis_aerosol.png`). The PACE exponent
     is higher near backscatter by 0.34 within floats
     (`atmospheric_corrections_report.md` §3). Does MODIS show that at
     the same matchups?
   - **Against D:** the partial Spearman ρ of D(443) with the
     differences of `aot` and of `angstrom`, at fixed PACE `back`, as
     in §5 of that report.
   - **Say** what this means for M14: does a difference in Rrs go with
     a difference in the retrieved aerosol?

   Use Opus. Log your work.

10. The report, and the count for the secondary part.

    - **Write** `papers/bbp/Analysis/modis_compare_report.md`, in the
      form of `atmospheric_corrections_report.md`: a summary that
      answers the two goals, the sample and its losses, the method,
      the results of prompts 6–9, what is not established, and a table
      of files.
    - **Acknowledge the degradation** in the summary and in its own
      section: what NASA states (Q&A/Prep entry 2, with the sources),
      that all of the PACE period is affected, what prompt 7 found
      against date, and what it means for each conclusion.
    - **State the limits:** seven bands with a gap from 547 to 667 nm;
      no MODIS uncertainty; two satellites 1–2 h apart; pixels of
      different size.
    - **Count the MODIS pairs** for the secondary part: a near and a
      far cycle in MODIS's own `back`, with the limits of Decisions
      F11 of `f_estimates.md` (`f_pairs.py`). Give the number of pairs
      and of floats with at least 3 near and 3 far.
    - **Stop** and tell me the count. The secondary part runs only
      with at least 15 pairs.

    Use Opus. Log your work.

**Secondary part** (only with at least 15 MODIS pairs)

11. MODIS near minus far in its own `back`.

    - **Per float:** the MODIS offset at the seven bands, near minus
      far, for floats with at least 3 matchups in each group, and the
      pooled offset in bins of Argo bbp(700), as in
      `additive_offset_report.md` §2 and §4.
    - **Beside it,** PACE's offset at the same bands for the floats in
      common.
    - **Figure** `figs/fig_modis_offset.png` and a table. Say whether
      MODIS carries an offset near its own backscatter, its size and
      its index.

    Use Opus. Log your work.

12. The shortcut `f` for MODIS, and its check.

    - **Check first** whether OCSSW on `profx` can run `l2gen` on
      Aqua MODIS (the `modisa` share tree, the L1A and geolocation
      steps). If not, stop and tell me what an install needs.
    - **Adapt `f_shortcut.py`** to the MODIS Rayleigh and aerosol
      tables. Say which terms differ from OCI.
    - **Check** on four cycles, two near and two far in MODIS `back`:
      run `l2gen` with the options recorded in the NASA L2, confirm it
      reproduces the NASA Rrs, write the budget, and compare Lr in Rrs
      units at 443 nm. Keep inputs, par files and outputs under
      `$PAB_DATA_DIR/scrutinize/modis_<wmo>_<cycle>/`.
    - **Pass:** within 2 % on all four cycles, as F13. If it fails,
      stop and say which factor is responsible.

    Use Opus. Log your work.

13. The MODIS `f`.

    - **For each MODIS pair** of prompt 10: the offset at the seven
      bands, `f_443`, and `f_fit` over 412–547 nm. Add control pairs
      of two far cycles, one for every two real pairs.
    - **Compare** with the PACE `f` of the same floats
      (`f_table.csv`).
    - **Add** a section to the report, and revise its summary.

    Use Opus. Log your work.

## Q&A

### Prep

#### 1. Questions on the goals (2026-12-26)

I read the three reports, the Prep Q&A of `atmospheric_corrections.md`,
the decisions and last logs of `f_estimates.md`, and
`pab/matchup/modis_matchup.md`. Nothing was run except counts from the
cached matchup table. Answer under each question with `>A.`.

**What I found that bears on the goals:**

- **No MODIS code is in this repo.** `pab/matchup/modis_matchup.md`
  describes a ten-profile test and a module `pab/modis/`, but that
  folder does not exist here.
- **The matchup sample by date** (2,730 matchups, 6 March 2024 to
  1 August 2026):

  | period | matchups | near (`back` < 20°) | far (`back` > 50°) |
  |---|---|---|---|
  | first year (to Feb 2025) | 954 | 216 | 223 |
  | first two years (to Feb 2026) | 2,175 | 472 | 498 |
  | all | 2,730 | 590 | 605 |

- **`back` is PACE's angle.** A MODIS pixel of the same matchup has its
  own θ_s, θ_v and Δφ, so its own `back`. MODIS does not tilt, and Aqua
  crosses later in the day than PACE. From memory, not checked: Aqua's
  crossing time has drifted later since 2022.
- **Two lines of the Context look carried over from `f_estimates.md`:**
  "Every prompt of 'Prompts/f estimates' is run on … `profx`" and "This
  doc takes up open point 3 there". See M10.

**Goal 1: offsets in the blue**

- M1. **Which comparison is goal 1?** I see two, and they answer
  different questions:
  - (a) **MODIS as a reference for PACE.** At each matchup, PACE Rrs
    minus MODIS Rrs at the MODIS bands, against PACE's `back`. If the
    difference rises near PACE's backscatter while MODIS looks from
    elsewhere, the offset belongs to PACE, and this says which cycle of
    a pair carries the error (open point 1 of the report).
  - (b) **MODIS tested for the same effect.** MODIS near minus far in
    MODIS's own `back`, per float, as in `additive_offset_report.md`.
    This says whether the offset comes with the standard processing
    near backscatter on any sensor.

  I would do both, (a) first. Do you agree, or did you mean only one?

>A. I think we should do both.

- M2. **"In the blue."** Is the test at 412 and 443 nm only, or the full
  spectrum of the offset (412 to 678 nm), with its power-law index? The
  MODIS ocean bands give at most ten points.
>A. Let us use as many bands as possible.

- M3. **Should goal 1 end in an `f`?** The shortcut `f` needs only the
  Rayleigh tables, and OCSSW has them for MODIS. So a MODIS `f_442` per
  pair costs no download beyond the L2 files. Is that wanted, or are
  offsets in sr⁻¹ enough?
>A. Yes, let us do both 

**Goal 2: Rrs near 650 nm**

- M4. **High against what?** MODIS has Rrs at 645, 667 and 678 nm; the
  645 nm band is a land band with lower signal-to-noise. Which of these
  do you mean:
  - (a) MODIS Rrs(645) against PACE Rrs at 645 nm, same matchup;
  - (b) MODIS Rrs(645) against a model of the water at the Argo bbp and
    chlorophyll (what the `pb24_rrs_vs_x_650.png` figure of the talk
    seems to show);
  - (c) the geometry dependence of the red Rrs, as in
    `red_scan_report.md`?
>A. If 645nm is a land band, let us ignore it and compare only the other two.

- M5. **Is a MODIS bbp wanted?** Goal 2 could also be put as R for
  MODIS. That needs either NASA's `bbp_443` (GIOP, L2 IOP) carried to
  700 nm, or a BING fit of 8–10 bands, which `docs/context.md` says
  cannot hold more than three parameters. I would stay with Rrs unless
  you want R.
>A. Let us stick with R for now

**The sample and the data**

- M6. **Which matchups?** Options:
  - (a) only the 2,730 PACE matchups, each with a MODIS pixel found for
    the same float cycle;
  - (b) every Argo profile with a MODIS matchup, PACE or not.

  For (a), do the limits of 3 h and 3 km apply to the MODIS pixel
  against the float as well? A MODIS pixel is 1 km at nadir and several
  km at the swath edge, so 3 km removes little at nadir and may be too
  tight at the edge. I would also add a limit on the time between the
  two satellites.
>A. (a) only.  3hr and 3km is good to stick with
- M7. **Aqua only, or Terra too?** Terra crosses in the morning, so it
  is rarely within 3 h of PACE and its calibration is the older worry.
  I would take Aqua only.
>A. Ok.  Only Aqua.
- M8. **How to compare bands.** PACE averaged over each MODIS band's
  spectral response, or PACE at the nearest wavelength? I would use the
  response functions. The difference matters most at 412 and 678 nm.
>A. Yes, we want to use the response functions.
- M9. **L2 files only, or `l2gen` on MODIS too?** The NASA MODIS L2
  (R2022.0) is enough for both goals. `l2gen` on MODIS would add the
  budget, and the fixed-aerosol modes that crash for OCI run with the
  MODIS aerosol tables. I would start with L2 only and decide after the
  first results.
>A. Agreed, L2 only
- M10. **Where it runs.** L2 reads over https took 181 min for all
  matchups on the laptop for PACE. Is the laptop right for this doc,
  with `profx` only if `l2gen` comes in? May I correct the two
  carried-over lines of the Context?
>A. We will run on `profx`.  And, you may correct the two carried-over lines of the Context.

**The degradation of MODIS**

- M11. **What did you hear, and from whom?** A change in calibration
  over time, a loss of bands, or the orbit drift? Each would be tested
  differently. With your leave I would first read NASA's notes on the
  R2022.0 reprocessing and Aqua's status, and report before any
  decision.
>A.  It was briefly discussed at an ocean color workshop.  Do you best to explore NASA notes on the R2022.0 reprocessing and Aqua's status.
- M12. **How do we confirm it ourselves?** My proposal: the median of
  PACE minus MODIS Rrs against date, per band, using far matchups only
  (PACE `back` > 50°), where PACE and Argo agree. A trend there would
  be the degradation, or PACE's own drift; the two cannot be told apart
  without a third sensor. Would you accept VIIRS as that third sensor,
  or is that beyond this doc?
>A.  We will not try to confirm it ourselves.  And, no, let us avoid VIIRs for now
- M13. **If we restrict to the first one or two years,** the table above
  gives the cost: 216 or 472 of the 590 near matchups. Should the
  restriction be decided before the comparison, from M11 and M12, so
  that it does not depend on the answer to goal 1?
>A.  Let us not decide it before the comparison. Let us grab the first 2 years

**The outcome**

- M14. **What result would change what we do?** I read the stakes as:
  if MODIS shows no offset where PACE does, the cause is in OCI or its
  processing (tables, tilt, calibration); if MODIS shows it too, it is
  in what the two share (the Rayleigh and aerosol scheme of `l2gen`).
  Is that the argument you want the doc to support, for the paper or
  for the AWOC talk?
>A. Yes, these are the correct things to explore
- M15. **Report and models.** A new report
  `papers/bbp/Analysis/modis_compare_report.md`? Fable writes the
  prompts and Opus runs them, as in `f_estimates.md`?
>A. Yes, a new report `papers/bbp/Analysis/modis_compare_report.md`? Fable writes the prompts and Opus runs them, as in `f_estimates.md`

#### 2. Answers M1–M15 read; second round (2026-12-26)

I read your answers, corrected the two Context lines (M10), looked up
MODIS as M11 asked, and made two small checks on the laptop. No prompt
is written. Answer under each question with `>A.`.

**How I read your answers:**

| | decision |
|---|---|
| M1 | both comparisons: PACE minus MODIS against PACE's `back`, and MODIS near minus far in its own `back` |
| M2 | every usable MODIS band, with the power-law index |
| M3 | offsets in sr⁻¹ and a MODIS `f` |
| M4 | 645 nm dropped; the red is 667 and 678 nm. What they are compared with is still open (M16) |
| M5 | unclear to me (M17) |
| M6 | only the PACE matchups; 3 h and 3 km for the MODIS pixel against the float |
| M7–M9 | Aqua only; PACE averaged over the MODIS response functions; L2 files only |
| M10 | everything runs on `profx` |
| M12 | no test of the degradation by us; no VIIRS |
| M13 | the first two years of PACE; no cut decided beforehand |
| M15 | report `modis_compare_report.md`; Fable writes, Opus runs |

**What NASA says about MODIS (M11).** I could not open the NASA pages
themselves (they refused the fetch), so this comes from search
summaries of them. Treat the wording as second-hand, and the numbers
as to be checked in a browser:

- **The degradation is confirmed by NASA.** The OB.DAAC notice
  "Degraded Quality of MODIS Ocean Color Products" says the products
  are degraded from early 2023 and worsen with time, for example a
  negative bias in chlorophyll. The cause given is the orbit drift:
  the calibration can no longer be tracked well with the solar
  diffuser and ground targets.
- **So all of the PACE period lies inside the degraded period.**
  Cutting to the first one or two years lowers the effect; it does not
  avoid it.
- **NASA has recalibrated three times since.** R2022.0.1 revised the
  temporal calibration from July 2021. R2022.0.2 cross-calibrated Aqua
  against NOAA-20 VIIRS from January 2022. R2022.0.3 (issued
  25 September 2026) reassessed that and carried it into 2026.
- **The orbit.** Aqua's crossing time drifts later, towards 15:50 by
  August 2026. Science data were planned to end on 26 August 2026. I
  did not confirm that they did.
- Sources:
  [degraded-quality notice](https://www.earthdata.nasa.gov/data/alerts-outages/degraded-quality-modis-ocean-color-products),
  [R2022.0.1](https://oceancolor.gsfc.nasa.gov/data/reprocessing/r2022.0.1/aqua/),
  [R2022.0.2](https://oceancolor.gsfc.nasa.gov/data/reprocessing/r2022.0.2/aqua/),
  [R2022.0.3](https://www.earthdata.nasa.gov/data/alerts-outages/aqua-modis-mini-reprocessing-r2022.0.3),
  [acquisition plan to August 2026](https://www.earthdata.nasa.gov/data/alerts-outages/aqua-modis-acquisition-plan-through-august-2026),
  [MODIS calibration workshop talk, March 2026](https://modis.gsfc.nasa.gov/sci_team/meetings/202603/presentations/Session%201/Twedt%20-%20MDOIS%20RSB%20for%202026%20cal%20workshop.pdf).

**Check 1: one MODIS L2 file** (`AQUA_MODIS.20240618T112001.L2.OC.nc`,
17 MB, opened over https in 12 s):

- **Version:** `processing_version` is R2022.0.3, so the files served
  now carry the latest recalibration.
- **Rrs bands:** 412, 443, 469, 488, 531, 547, 555, 645, 667, 678 nm.
  There is no Rrs uncertainty.
- **Other products:** `aot_869`, `angstrom`, `chlor_a`, `nflh`,
  `l2_flags`.
- **No viewing geometry.** The file has latitude, longitude, the time
  of each scan line and the solar zenith at the line centre. It has no
  sensor zenith and no azimuths. PACE's L2 has none either; we took
  PACE's angles from the L1B.
- **Processing options:** `aer_opt = −17` (PACE: −18), the same family
  of 80 aerosol models, `brdf_opt = 7`, `pol_opt = 3`, `glint_opt = 1`
  (PACE: 3), `absaer_opt = 0` (PACE: 2).

**Check 2: is there an Aqua granule over the float?** A random 120 of
the 2,175 matchups before March 2026, by a CMR search. This is before
clouds and flags, so the true yield is lower:

| year of matchup | Aqua within 3 h of the float | median Aqua − float (h) | median Aqua − PACE (h) |
|---|---|---|---|
| 2024 | 79 % | 1.3 | 0.9 |
| 2025 | 67 % | 2.4 | 1.4 |
| 2026 (Jan–Feb) | 43 % | 3.6 | 2.1 |
| all 120 | 70 % (84) | 1.9 | 1.3 |

- 117 of 120 have a granule within 6 h, and 107 within 4 h.
- The drift of Aqua shows directly: it now passes two hours after
  PACE.

**Questions**

- M16. **The red, against what?** (M4 again.) For Rrs at 667 and
  678 nm, which comparison answers goal 2:
  - (a) MODIS against PACE at the same matchup;
  - (b) MODIS against a model of the water at the Argo bbp and
    chlorophyll;
  - (c) MODIS near minus far in its own `back`?

  (a) and (c) come for free from M1. (b) needs a water model and is the
  only one that says "high" in absolute terms. I would do (a) and (c)
  and leave (b) out. Note that 678 nm sits on the chlorophyll
  fluorescence line, for both sensors.
>A. Yes, (a) and (c) 

- M17. **M5: Rrs or R?** I had proposed to stay with Rrs, and you
  answered "stick with R". If you meant Rrs, nothing more is needed.
  If you meant the bbp ratio R for MODIS, which route: NASA's GIOP
  `bbp_443` from the L2 IOP file carried to 700 nm, or a BING fit of
  the MODIS bands?
>A. Right, I meant Rrs
- M18. **The 3 h limit and the drift.** With 3 h between Aqua and the
  float, about 30 % of matchups are lost before clouds, and the loss
  grows from 21 % in 2024 to 57 % in 2026. Options:
  - (a) keep 3 h against the float, and report the yield by year;
  - (b) allow 4 h against the float (89 % of the sample);
  - (c) limit Aqua against PACE instead, since comparison (a) of M1
    compares the two satellites, not the float.

  I would keep (a), as you answered, and add the Aqua − PACE time as a
  column. Do you agree?
>A. Ok, use (b).  4 hours
- M19. **The period.** I read "grab the first two years" as: PACE
  matchups before 1 March 2026 (2,175, of which 472 near). Is that
  right? And may the results be shown split by year (2024, 2025, early
  2026)? That is not a test of the degradation, but it would show
  whether the answer depends on the period.
>A. Yes, PACE matchups before 1 March 2026 (2,175, of which 472 near). And, yes, split by year (2024, 2025, early 2026)

- M20. **Given that NASA confirms the degradation, what do we lean
  on?** A calibration bias changes slowly and is nearly the same for
  two matchups of one float a few weeks apart. So I would make the
  headline of comparison (a) a difference of differences: PACE − MODIS
  near PACE's backscatter, minus PACE − MODIS far from it. The absolute
  PACE − MODIS level would be reported but not interpreted. Do you
  agree?
>A. I actually care more about the absolute PACE-MODIS level. 
But we will have to acknowledge the degradation 

- M21. **The MODIS angles.** `back` for MODIS needs θ_v and the
  azimuths, which the L2 file lacks. Options:
  - (a) compute them: the sun from position and time, the sensor from
    the pixel's place in the scan and the orbit height. No download. I
    would check it against NASA's geolocation file for about ten
    granules;
  - (b) download the MODIS geolocation file of every granule.

  I would take (a) and fall back on (b) if the check differs by more
  than 1° in `back`. Agreed?
>A. Agreed
- M22. **Near and far for MODIS.** Aqua does not tilt, so its
  backscatter direction falls in a different part of the swath than
  PACE's. How many MODIS matchups are near is unknown until the angles
  exist. Do the same limits apply (near < 20°, far > 50°, at least
  3 matchups each per float)? And for the MODIS `f`, the pair limits
  of `f_estimates.md` (bbp within 20 %, chlorophyll within 25 %, at
  most 30 days)?
>A. This is fine, but the back vs. near is secondary

- M23. **The MODIS `f` without `l2gen`.** For PACE the shortcut `f` was
  accepted because it matched `l2gen` on 16 cycles. With L2 only (M9)
  there is nothing to check the MODIS shortcut against. Options:
  - (a) accept it unchecked;
  - (b) run `l2gen` on a few MODIS cycles, only to check the shortcut;
  - (c) give the offset as a fraction of a Rayleigh radiance computed
    from the tables, and not call it `f`.

  I would take (b), with four cycles. `profx` has OCSSW.
>A. Use (b)
- M24. **Which MODIS pixel?** The nearest unflagged pixel to the float,
  under PAB's standard ocean mask, as for PACE? Or a 3 × 3 median, to
  beat down MODIS noise in the red? I would keep the single pixel for
  the comparison and store the 3 × 3 median and scatter beside it.
>A. Use the nearest unflagged pixel to the float and store the 3 × 3 median and scatter beside it.

- M25. **The land bands.** 469 and 555 nm are land bands as well
  (500 m), like 645 nm (250 m). Do you want them dropped with 645 nm,
  which leaves 412, 443, 488, 531, 547, 667 and 678 nm? I would keep
  469 and 555 and mark them, since you asked for as many bands as
  possible.
>A. Yes, drop all of the land bands
- M26. **Errors.** MODIS has no Rrs uncertainty. I would take the noise
  from the data: bootstrap ranges on medians, and control pairs of two
  far cycles. Is that enough, or do you want a noise figure for MODIS
  from the literature?
>A. Make your own estimate, but we will acknowledge these are at best approxiamte
- M27. **How the files are read on `profx`.** Lazy reads over https, as
  for the PACE aerosol products, or downloads (17 MB each, about 37 GB
  for 2,175 granules)? I would read lazily and cache one small table.
>A. Read lazily and cache one small table.

#### 3. Answers M16–M27 read; last round (2026-12-26)

I read your answers. Nothing was run and no prompt is written. Answer
under each question with `>A.`.

**How I read your answers:**

| | decision |
|---|---|
| M16 | the red: MODIS against PACE at the same matchup, and MODIS near minus far in its own `back`. No water model |
| M17 | Rrs only; no MODIS bbp |
| M18 | the MODIS pixel within 4 h of the float (PACE stays at 3 h) |
| M19 | PACE matchups before 1 March 2026 (2,175; 472 near); results split by 2024, 2025 and early 2026 |
| M20 | **the absolute PACE − MODIS level is the main result**, with the degradation acknowledged |
| M21 | MODIS angles computed, checked on about ten geolocation files; download them all only if `back` differs by more than 1° |
| M22 | the same near and far limits and pair limits, but **the MODIS near-against-far comparison is secondary** |
| M23 | `l2gen` on four MODIS cycles, only to check the shortcut `f` |
| M24 | the nearest unflagged MODIS pixel; the 3 × 3 median and scatter stored beside it |
| M25 | land bands dropped: **412, 443, 488, 531, 547, 667, 678 nm** remain |
| M26 | errors estimated from the data, stated as approximate |
| M27 | lazy reads on `profx`, one small cached table |

**Two consequences of these answers that you should see:**

- **The seven bands leave a gap from 547 to 667 nm.** The PACE offset
  was measured at 555 nm and in the red continuum (618–672 nm). MODIS
  will test it at 412–547 nm and at 667 and 678 nm only. The power-law
  index will rest on five bands from 412 to 547 nm.
- **Goal 2 says "near 650 nm", and the only MODIS band there (645 nm)
  is now dropped.** See M29.

**The main result (M20)**

- M28. **What should the absolute level tell us?** Until now every
  offset in the reports was a difference between two geometries of
  PACE. PACE − MODIS over the whole sample is a different measurement:
  it would show a bias of PACE at every geometry, which the pairs
  cannot see. Is that the hypothesis, that PACE Rrs is high everywhere
  and not only near backscatter? Knowing this tells me which figure
  comes first: PACE − MODIS per band over the whole sample, or
  PACE − MODIS against PACE's `back`.
>A. PACE - MODIS against PACE's `back` will lead
- M29. **645 nm.** May I store Rrs(645) in the cached table without
  using it in the results? It costs nothing, and it is the one band
  inside PACE's red continuum. If the 667 and 678 nm results are
  unclear, it would be there.
>A. Yes, store it
- M30. **How is "similar" decided?** With an absolute level as the
  result, we need a size below which PACE and MODIS agree. Proposals:
  - (a) in sr⁻¹ against the PACE offsets already measured: 129 and
    6 × 10⁻⁵ sr⁻¹ at 442 and 672 nm (near minus far, 34 floats);
  - (b) in percent against the usual accuracy goal of 5 % in the blue
    for clear water.

  I would report both and judge by (a). Which do you want, and is there
  a number from the workshop for the size of the MODIS degradation in
  Rrs? I found only "a negative bias in chlorophyll".
>A. Report both and judge by (a).  I am not aware of a number
- M31. **How to acknowledge the degradation in the results.** You chose
  not to test it. I would still show PACE − MODIS for the far matchups
  (PACE `back` > 50°) by year, in one table, stated as a description
  and not a test. If that level moves with the year by as much as the
  main result, the report says the result cannot be separated from the
  degradation. Is that the acknowledgement you have in mind, or only a
  sentence citing NASA's notice?
>A. Yes, examine the level throughout the year and see if it moves
- M32. **Against what is PACE − MODIS shown?** I would bin it against:
  PACE's `back`, the year, Argo bbp(700) and Argo chlorophyll, the
  solar zenith, MODIS's own `back`, and the time between the two
  satellites. Anything to add or drop? Argo bbp matters because it
  separates an additive difference from a multiplicative one, as in
  `additive_offset_report.md`.
>A. This is a fine liest
- M33. **Difference or ratio?** I would give PACE − MODIS in sr⁻¹ as
  the main quantity, since the PACE offset is additive, and the ratio
  PACE / MODIS beside it. Agreed?
>A. Agreed

**The matchups**

- M34. **Two pixels, two places.** The PACE pixel and the MODIS pixel
  are each within 3 km of the float, so they can be up to 6 km apart.
  Do you want a limit on the distance between them (I would say 3 km),
  or only the distance stored as a column?
>A. Yes, limit the distance to 3 km
- M35. **Time between the satellites.** With MODIS within 4 h of the
  float and PACE within 3 h, the two can be up to 7 h apart, though
  the median is 1 to 2 h. A limit, or only a column? I would store it
  and show that the result does not depend on it (M32).
>A. Do your recommendation
- M36. **MODIS flags.** PAB's standard ocean mask applied to the MODIS
  `l2_flags`, as for PACE? The MODIS files also carry PRODWARN and
  MODGLINT, which the mask does not use. Aqua does not tilt, so
  moderate glint will be more common than for PACE. I would use the
  standard mask and store the other bits, so that a stricter cut can
  be tried without a new read.
>A. Use your suggestion

**The aerosol products**

- M37. **Compare `aot` and `angstrom` too?** The MODIS file has
  `aot_869` and `angstrom`, and we hold PACE's for every matchup
  (`atmcorr_aerosol_v2.1.csv`). Storing them is free. Comparing them
  bears on M14: the two sensors share the aerosol scheme, so a
  PACE − MODIS difference in Rrs with equal aerosol would point away
  from it. Store only, or store and compare?
>A. Let us store and compare

**The secondary part (M22, M23)**

- M38. **When does the MODIS `f` come?** It needs MODIS near and far
  pairs, which may be few, and the `l2gen` check needs MODIS support in
  OCSSW on `profx` (L1A and geolocation files, the MODIS tables). I do
  not know whether that is installed. I would put the MODIS near-far
  comparison, the `f` and the `l2gen` check in a second section, run
  after the main result and only if enough MODIS pairs exist. Do you
  agree, and what is "enough"? I would say 10 pairs.
>A. Yes, I agree.  And 15 pairs is enough

**Deliverables**

- M39. **Who is this for, and by when?** The untracked figures suggest
  the AWOC 2026 talk. Is there a date, and do you want talk-ready
  figures from this doc, or the report first and figures later?
>A. It is for me, and we will work on it together the next day or so

#### 4. Answers M28–M39 read; prompts written (2026-12-26)

I read your answers, added a Decisions section to Context, and wrote
thirteen prompts under Prompts/Execution. Nothing was run.

**How I read your last answers:**

| | decision |
|---|---|
| M28 | PACE − MODIS against PACE's `back` leads |
| M29 | Rrs(645) stored, not used |
| M30 | both sr⁻¹ and percent; judged in sr⁻¹ against PACE's offset |
| M31 | PACE − MODIS of far matchups against date |
| M32, M33 | the list of comparisons stands; difference first, ratio beside it |
| M34 | the two pixels at most 3 km apart |
| M35 | time between the satellites stored, not limited |
| M36 | the standard mask; the other bits stored |
| M37 | aerosol products stored and compared |
| M38 | secondary part last, with at least 15 MODIS pairs |
| M39 | for you; worked on together over the next day or so |

**The prompts:**

| prompt | what it does | stops for you |
|---|---|---|
| 1 | setup check; Aqua granules for 2,175 matchups (CMR only) | if data are missing |
| 2 | pilot read of 40 matchups; timing | yes |
| 3 | full extraction, in the background | if fewer than 100 near remain |
| 4 | MODIS angles, checked on ten geolocation files | if the check fails |
| 5 | PACE at the MODIS bands; the comparison table | |
| 6 | main result: PACE − MODIS against PACE's `back`, 412–547 nm | |
| 7 | dependence on date, year, bbp and the rest | |
| 8 | the red, 667 and 678 nm (goal 2) | |
| 9 | the aerosol products | |
| 10 | the report; count of MODIS pairs | yes |
| 11–13 | secondary: MODIS near minus far, the shortcut check, the MODIS `f` | 12, if `l2gen` cannot run MODIS |

**Choices of mine you may want to change:**

- C1. **How prompt 6 decides.** For each band it compares
  ΔD = D(near) − D(far) with PACE's own near minus far offset on the
  same matchups. The water cancels in D, since both sensors see the
  same float cycle. ΔD equal to PACE's offset means MODIS does not see
  it; ΔD of zero means MODIS sees it too. This is how I turned "judge
  by (a)" of M30 into a rule.
- C2. **The absolute level** is D of the far matchups (`back` > 50°),
  where PACE and Argo agree. D over the whole sample is in prompt 5,
  without interpretation.
- C3. **"Opus" without a version.** Your prompt says Opus; the logs of
  `f_estimates.md` say Opus 5.6. Add the version if it matters.
- C4. **The stop in prompt 3** at fewer than 100 near matchups is my
  number. With 472 near before any loss, and about 70–90 % having a
  granule before clouds, I expect 150–300.
- C5. **The secondary pairs** use the limits of `f_estimates.md` F11
  unchanged, in MODIS's own `back`.
- C6. **Each prompt writes an entry in a new Q&A/Execution section,**
  as the other prompt docs do.

>A. I am fine with these 6 choices

**One thing I could not check from the laptop:** whether OCSSW on
`profx` has the Aqua MODIS tables. Prompt 5 needs only the response
functions and names a second source. Prompt 12 needs the full MODIS
support and checks for it first.

### Execution

#### 1. Setup checked; Aqua granules found for 1,908 of 2,175 matchups (2026-12-26)

No data file was read: CMR searches only. Your answers: C1–C6 of
Q&A/Prep entry 4 have no `>A.` line, so my choices stand as written.

**Setup on `profx`: nothing is missing.**

- The repository equals `origin/digging_in` (b110f76).
- `ocean14` has the stack; `~/.netrc` has the Earthdata login.
- `$PAB_DATA_DIR/v2/pab.db` is there.
- `fig_offset.load_table()`, `l2gen_humid.load()` and
  `fig_atmcorr.load_aerosol()` each return 2,730 rows from the caches.
- `$OCSSWROOT` is not set in the shell. It is not needed before
  prompt 5 (`papers/bbp/ocssw_env.sh` has laptop paths).

**The sample:** 2,175 matchups before 1 March 2026, 472 near and 498 at
`back` > 50°, as expected.

**Code and files:**

- `papers/bbp/Analysis/py/modis_match.py`, with `search` and `report`.
  A re-run searches nothing and writes the same files.
- `$PAB_DATA_DIR/scrutinize/modis_compare/modis_granules.csv`: 2,340
  rows (candidates) for 1,954 matchups.
- `modis_cmr_cache.jsonl` beside it: one line per matchup searched,
  to ±6 h of the float, with the granule polygons.

**Matchups with at least one granule.** The limit is on
|Aqua granule start − float|. The year is that of PACE.

| year | n | ≤ 3 h | ≤ 4 h |
|---|---|---|---|
| 2024 | 790 | 631 (80 %) | 709 (90 %) |
| 2025 | 1,202 | 795 (66 %) | 1,050 (87 %) |
| 2026 Jan–Feb | 183 | 102 (56 %) | 149 (81 %) |
| all | 2,175 | 1,528 (70 %) | 1,908 (88 %) |

| PACE `back` | n | ≤ 3 h | ≤ 4 h |
|---|---|---|---|
| < 20° | 472 | 319 (68 %) | 407 (86 %) |
| 20–50° | 1,205 | 864 (72 %) | 1,069 (89 %) |
| > 50° | 498 | 345 (69 %) | 432 (87 %) |

Within 4 h, by year and `back`:

| year | < 20° | 20–50° | > 50° |
|---|---|---|---|
| 2024 | 160 of 184 | 387 of 420 | 162 of 186 |
| 2025 | 217 of 253 | 600 of 682 | 233 of 267 |
| 2026 | 30 of 35 | 82 of 103 | 37 of 45 |

- **The yield does not depend on PACE's `back`.**
- **407 near and 432 far matchups have a granule within 4 h,** before
  clouds and flags.
- **Early 2026 is thin:** 30 near and 37 far.

**Times** (median, hours, granule nearest to the float, within 4 h):

| year | Aqua − float | Aqua − PACE |
|---|---|---|
| 2024 | 1.35 | 1.12 |
| 2025 | 2.05 | 1.60 |
| 2026 | 2.43 | 2.03 |
| all | 1.85 | 1.44 |

- Aqua's drift shows in the local solar time at the float: 14.1 h in
  2024, 14.6 h in 2025, 15.1 h in 2026. PACE stays at 12.7–12.9 h.
- 1,625 matchups have one candidate within 4 h, and 283 have two to
  five, mostly at high latitude.

**Against the 120-matchup sample of Q&A/Prep entry 2: it agrees.**

| | 120 sample | full sample |
|---|---|---|
| within 3 h, all | 70 % | 70 % |
| within 3 h, 2024 / 2025 / 2026 | 79 / 67 / 43 % | 80 / 66 / 56 % |
| within 4 h | 89 % | 88 % |
| within 6 h | 97.5 % | 95 % |
| median Aqua − PACE (h), within 6 h | 1.3 | 1.50 |

- The 2026 numbers differ because a draw of 120 holds only about ten
  matchups from 2026.
- The median Aqua − PACE of the 120 sample (1.3 h) is a little below
  what random draws of 120 give (1.35–1.67 h). The cause was not
  found; the laptop script is not here. Use the full-sample values.

**Things found on the way:**

- **Every file is listed twice in CMR.** Of 4,833 records within 6 h,
  2,269 are a second record of the same file name and URL, from an
  older production (November 2024 to January 2026). The later record,
  produced in July 2026, is kept. Without this step the candidates
  would be counted twice.
- **No NRT granule appears.** NRT files are in their own collection
  (`MODISA_L2_OC_NRT`). No matchup has only NRT data.
- **R2022.0.3 is not confirmed by CMR,** which gives only the
  collection version 2022.0. Prompt 2 reads `processing_version` from
  each file.
- **The limits are on the granule start,** up to 5 min before the scan
  line. The CSV therefore keeps candidates to 4 h 10 min. 46 matchups
  have a candidate only in that margin; prompt 2 decides them on the
  scan-line time.
- **Low sun:** of the 1,908 nearest granules, 94 have a solar zenith
  above 70° at the float. Expect flag losses there.
- **`profiles.time` in `pab.db`** has no time zone. Read as UTC, it
  reproduces `dtime_hours` of all 2,730 matchups, so it is consistent
  with the table.

**Checks made:** no duplicate rows; the float lies inside the CMR
polygon of every granule kept; three matchups checked by hand (local
solar time 14.0–14.7 h). I recomputed the totals from the CSV myself
(1,528 and 1,908; 407 near and 432 far).

**Not verified:** CMR polygons are approximate at the swath edge. 32 of
the 267 matchups without a granule within 4 h have one within 50 km of
the float, so a few may be real misses. They were not added.

#### 2. Pilot read: 15 of 40 matchups give a MODIS pixel (2026-12-26)

Your answer to C1–C6 of Q&A/Prep entry 4 is read: the six choices stand.
**The full run has not been started. It waits for your answer below.**

**The code.** `modis_match.py pilot` draws 14, 13 and 13 matchups from
2024, 2025 and 2026 (fixed seed), reads them and reports. The rows are
in `modis_pixels_pilot.csv`, beside `modis_granules.csv`.

- **PACE's pixel position** comes from `matchup_pixels` in `pab.db`
  (read only), not from the L2 file.
- **Only the lines near the float are read.** The line is found from the
  end points of each scan line; the file is stored in blocks of 256
  lines, and only the block or two that hold the float are fetched.
- **The flag bits** of all 40 files agree with `pab.pace.flags`.
- **The version** is R2022.0.3 in all 40 files, which CMR could not say.
- **Stored beyond the list of the prompt:** `nflh` (for prompt 8); the
  ends and centre of the scan line and the orbit direction (for the
  angles of prompt 4); the flags of the nearest pixel, also for the
  matchups that are lost.

**What the 40 give:**

| year | drawn | a pixel | all pixels flagged | scan line beyond 4 h |
|---|---|---|---|---|
| 2024 | 14 | 8 | 6 | 0 |
| 2025 | 13 | 3 | 9 | 1 |
| 2026 | 13 | 4 | 9 | 0 |
| all | 40 | 15 | 24 | 1 |

By PACE `back`: 4 of 9 near, 5 of 19 between, 6 of 12 above 50°.

- **Flags are nearly the whole loss.** Of the 24 flagged matchups, the
  pixel nearest to the float has CLDICE in 21, HILT in 13, HIGLINT in
  10, STRAYLIGHT in 4, HISATZEN in 4 and HISOLZEN in 1 (a pixel can
  have several).
- **No matchup was lost by the distance to PACE's pixel,** and no read
  failed.
- Two matchups got their pixel from the second candidate.

**What to expect from the full run.** With the yield of each year
applied to the 1,954 matchups that have a candidate: about 700
matchups, of which about 155 near and 160 far. The pilot is small, so
the near count is uncertain by about ±35 (1σ). It should pass the limit
of 100 in prompt 3, but this is not certain.

**Time:**

- One matchup takes 8.5 s on average (10.4 s median with a pixel, 7.6 s
  flagged), measured with five processes at once.
- The 40 took 78 s with five processes. **The full run should take about
  one hour with five processes.**

**Ten rows:**

| float / cycle | year | PACE `back` | line, pixel | to float (km) | to PACE (km) | Aqua − float (h) | Aqua − PACE (h) | good of 3 × 3 | `aot_869` | `angstrom` | `chlor_a` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1902683 / 369 | 2025 | 35.9 | 748, 213 | 0.59 | 0.58 | 3.81 | 2.64 | 9 | 0.09 | 1.76 | 18.41 |
| 2902273 / 246 | 2026 | 45.2 | 444, 405 | 0.32 | 1.68 | 2.31 | 2.64 | 6 | 0.09 | 1.08 | 0.33 |
| 2903797 / 44 | 2024 | 6.5 | 1175, 516 | 0.65 | 0.78 | 2.19 | 1.09 | 9 | 0.06 | 0.77 | 0.08 |
| 2903862 / 34 | 2024 | 64.6 | 1253, 1184 | 0.23 | 1.62 | 2.31 | 1.33 | 5 | 0.09 | 0.70 | 0.10 |
| 2903902 / 48 | 2024 | 48.2 | 1464, 818 | 0.33 | 0.94 | 2.05 | 1.57 | 9 | 0.09 | 0.78 | 4.20 |
| 2904029 / 6 | 2026 | 16.5 | 1533, 118 | 0.25 | 0.66 | 3.26 | 2.49 | 9 | 0.05 | 1.31 | 2.23 |
| 4903760 / 55 | 2024 | 101.5 | 1784, 1302 | 1.52 | 2.43 | 2.08 | 1.28 | 3 | 0.01 | 2.07 | 0.38 |
| 4903847 / 7 | 2025 | 6.4 | 477, 747 | 0.42 | 0.99 | 2.68 | 1.60 | 9 | 0.06 | 1.43 | 0.07 |
| 5905519 / 180 | 2026 | 61.3 | 109, 745 | 0.56 | 1.91 | 3.62 | 2.77 | 9 | 0.13 | 0.61 | 0.07 |
| 5907088 / 167 | 2026 | 51.7 | 1276, 107 | 0.28 | 0.64 | 2.82 | 3.22 | 9 | 0.01 | 1.88 | 0.23 |

Their Rrs, in 10⁻⁵ sr⁻¹ (same order; 469, 555 and 645 are land bands):

| float / cycle | 412 | 443 | 469 | 488 | 531 | 547 | 555 | 645 | 667 | 678 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1902683 / 369 | −129 | −42 | 15 | 83 | 170 | 184 | 172 | 51 | 64 | 71 |
| 2902273 / 246 | 388 | 347 | 320 | 308 | 203 | 163 | 134 | 15 | 25 | 36 |
| 2903797 / 44 | 944 | 910 | 777 | 661 | 259 | 190 | 163 | 23 | 22 | 24 |
| 2903862 / 34 | 922 | 740 | 639 | 527 | 195 | 150 | 115 | −4 | 15 | 17 |
| 2903902 / 48 | 51 | 112 | 150 | 177 | 248 | 239 | 217 | 72 | 66 | 75 |
| 2904029 / 6 | 296 | 219 | 204 | 260 | 266 | 279 | 253 | 48 | 62 | 117 |
| 4903760 / 55 | 351 | 155 | 107 | 176 | 105 | 86 | 62 | −32 | 30 | 37 |
| 4903847 / 7 | 1073 | 964 | 827 | 670 | 262 | 191 | 158 | 22 | 18 | 19 |
| 5905519 / 180 | 1230 | 914 | 770 | 630 | 248 | 181 | 144 | 30 | 21 | 23 |
| 5907088 / 167 | 504 | 467 | 429 | 414 | 205 | 179 | 176 | −7 | 27 | 33 |

The median 3 × 3 scatter of the 15 pixels, in 10⁻⁵ sr⁻¹, is 11.6, 10.4,
8.7, 5.9, 5.0, 1.9 and 1.7 at the seven ocean bands (412 to 678 nm), and
3.7 at 645 nm.

**Things to know:**

- **Negative Rrs passes the standard mask.** One kept pixel (1902683 /
  369, chlorophyll 18 mg m⁻³) has Rrs below zero at 412 and 443 nm. A
  few such pixels will be in the full table. Differences are not hurt
  by them, but the ratio PACE / MODIS is.
- **PRODFAIL is set on 5 of the 15 kept pixels and is harmless.** The
  only stored product missing at all five is `pic` (one also lacks
  `poc`). Neither is used, and all ten Rrs are there.
- **MODGLINT is set on 5 of the 15,** against 14 % of the PACE
  matchups. Prompt 7 tests it.
- **Six matchups have a float position that no longer fits.** For
  2903938 (cycles 19, 27, 44, 55) and 4903828 (cycles 20, 42), the
  distance from the float position in `profiles` to PACE's pixel is not
  the `distance_km` stored with the matchup. The position was probably
  revised after the matchup was made. Five are still within 3 km; 2903938 / 55 is now
  24 km from its PACE pixel. MODIS uses the present position, so that
  one cannot give a pixel. This affects other rows of these floats in
  `pab.db` outside this sample, and is not a matter for this doc.

**Checks made:** for six granules (four with a pixel, two flagged) I read
the whole granule and applied the rule by brute force, with separate
code. The number of pixels within 3 km, the number unflagged, the line
and pixel chosen and Rrs(443) are the same in all six. A second run
reads nothing and leaves the file unchanged.

**Questions**

- E1. **May I start the full run** (prompt 3): 1,954 matchups, about one
  hour, five processes in the background?
>A. Yes, sgtart the full run
- E2. **2903938 / 55:** leave it out of the sample, as it no longer meets
  dx < 3 km? I would. It changes nothing in the MODIS result.
>A. Ok, leave it out

#### 3. Full extraction: 834 matchups with a MODIS pixel, 177 of them near (2026-12-26)

Your answers are applied: the full run was started (E1), and 2903938 / 55
is left out (E2), so the sample is 2,174 matchups.

**177 near (PACE `back` < 20°) and 187 far (`back` > 50°) remain.** This
is above the limit of 100 near, so the work can go on to prompt 4.

**The run:** 1,953 matchups in 54 min with five processes, median 7.8 s
each. No read failed. All files are R2022.0.3.

**Files,** in `$PAB_DATA_DIR/scrutinize/modis_compare/`:

- `modis_pixels_v2.1.csv`: one row per matchup read, keyed by
  `matchup_id`. The column `stage` is `ok` where there is a pixel, and
  otherwise the step that removed the matchup.
- `modis_pixels_v2.1.status` (one line per matchup), `pixels.log`, and
  `pixels_report.txt` (the full tables).
- Code: `modis_match.py pixels` (a re-run skips what is done) and
  `pixels-report`.

**Matchups left after each step:**

| year | sample | a granule found | scan line within 4 h | unflagged pixel within 3 km of the float | and within 3 km of PACE's pixel | kept |
|---|---|---|---|---|---|---|
| 2024 | 790 | 717 | 708 | 362 | 354 | 45 % |
| 2025 | 1,201 | 1,074 | 1,044 | 442 | 433 | 36 % |
| 2026 Jan–Feb | 183 | 162 | 148 | 47 | 47 | 26 % |
| all | 2,174 | 1,953 | 1,900 | 851 | 834 | 38 % |

| PACE `back` | sample | a granule found | scan line within 4 h | unflagged pixel within 3 km of the float | and within 3 km of PACE's pixel | kept |
|---|---|---|---|---|---|---|
| < 20° | 472 | 418 | 407 | 179 | 177 | 38 % |
| 20–50° | 1,205 | 1,095 | 1,063 | 482 | 470 | 39 % |
| > 50° | 497 | 440 | 430 | 190 | 187 | 38 % |

**Kept, by year and `back`:**

| year | < 20° | 20–50° | > 50° | all |
|---|---|---|---|---|
| 2024 | 72 | 204 | 78 | 354 |
| 2025 | 93 | 241 | 99 | 433 |
| 2026 | 12 | 25 | 10 | 47 |

- **The fraction kept is the same in the three `back` groups** (38, 39,
  38 %), so the selection does not favour near or far.
- **Early 2026 is very thin:** 12 near and 10 far. The split by year of
  prompt 7 will say little for 2026.
- **Per float is thin too:** 293 floats have a pixel, but only 8 have at
  least 3 near and 3 far (11 with far at `back` > 40°). The per-float
  numbers of prompt 6 will rest on these.
- **Flags remove 1,045 matchups.** The pixel nearest to the float has
  CLDICE in 77 % of them, HILT in 42 %, HIGLINT in 32 %, STRAYLIGHT in
  20 %, HISATZEN in 18 % and HISOLZEN in 9 %. HIGLINT is more common
  among the near matchups (45 %) than the far ones (22 %).

**Flags on the pixels kept (%):**

| PACE `back` | n | MODGLINT | PRODWARN | PRODFAIL | HIPOL |
|---|---|---|---|---|---|
| < 20° | 177 | 21 | 1.1 | 17 | 15 |
| 20–50° | 470 | 23 | 3.2 | 25 | 29 |
| > 50° | 187 | 25 | 3.2 | 29 | 31 |
| all | 834 | 23 | 2.8 | 24 | 26 |

- MODGLINT and PRODWARN together will cost prompt 7 about a quarter of
  the sample.
- **HIPOL (high polarization) is twice as common for the far matchups
  as for the near ones.** It is not in the standard mask, and prompt 7
  does not test it. I would add it to the test of the flags there.
- In the pilot, PRODFAIL meant only a missing `pic`. No product we store
  is missing in any of the 834.

**The pixels kept** (median, with the 16–84 % range):

| | median | 16–84 % |
|---|---|---|
| distance to the float (km) | 0.53 | 0.29–1.10 |
| distance to PACE's pixel (km) | 0.93 | 0.43–1.77 |
| Aqua − float (h) | 1.91 | 0.17–3.17 |
| Aqua − PACE (h) | 1.61 | 0.87–2.31 |
| unflagged pixels of the 3 × 3 | 9 | 6–9 |

**Rrs of the 834 pixels:**

| band (nm) | 412 | 443 | 488 | 531 | 547 | 667 | 678 | 645 (land) |
|---|---|---|---|---|---|---|---|---|
| median 3 × 3 scatter (10⁻⁵ sr⁻¹) | 17.0 | 12.5 | 8.8 | 6.5 | 5.9 | 2.3 | 2.2 | 4.0 |
| negative values | 20 | 6 | 0 | 0 | 0 | 19 | 10 | 124 |

- **37 matchups have a negative Rrs in at least one of the seven ocean
  bands.** The 20 that are negative at 412 or 443 nm are chlorophyll-rich
  water (median 5.4 mg m⁻³, against 0.16 for all). The difference
  PACE − MODIS uses them as they are; for the ratio I would give medians
  only, which such values hardly move.
- 645 nm is negative in 15 % of the pixels, one more reason not to use
  it.

**Checks made:**

- 1,953 rows, no duplicate, and exactly the matchups expected.
- Every pixel kept meets the limits (largest: 2.98 km to the float,
  2.99 km to PACE, 3.99 h), and none carries a flag of the standard mask.
- The 40 pilot matchups were read again: outcome, line, pixel, flags and
  all Rrs are identical.
- MODIS Rrs(443) and PACE Rrs(442) rank the matchups alike (Spearman
  0.95), so the pixels are matched to the right matchups.

**Question**

- E3. **HIPOL in prompt 7:** may I add it to the flags tested there,
  beside MODGLINT and PRODWARN?
>A. Yes, add HIPOL to the flags tested in prompt 7

#### 4. The MODIS angles: the check passes; MODIS is near in 170 matchups (2026-12-26)

Your answer to E3 is applied: HIPOL is added to the flag test in the text
of prompt 7.

**The code:** `papers/bbp/Analysis/py/modis_geom.py`, with `check`,
`add` and `report`.

- **Sun:** from the pixel position and the scan-line time (astropy).
- **Sensor:** Aqua is placed above the centre of the scan line. Its
  height comes from the scan angle at which the two ends of the line are
  seen, so no orbit file is needed. The satellite is moved along the
  track by the offset of the detector (up to 4.5 km).
- **Height found:** 688–723 km, median 696 km.

**The check passes: `back` agrees with NASA within 0.16° on all ten
matchups** (limit 1°). Differences are ours − NASA, in degrees:

| float / cycle | latitude | pixel | θ_s | θ_v | NASA `back` | Δθ_s | Δθ_v | ΔΔφ | Δ`back` |
|---|---|---|---|---|---|---|---|---|---|
| 7901006 / 226 (descending) | 69 | 1280 | 69.6 | 56.8 | 103.0 | −0.001 | 0.031 | 0.14 | −0.08 |
| 1902698 / 90 | 69 | 677 | 61.0 | 0.2 | 61.2 | 0.003 | 0.090 | 13.3 | 0.11 |
| 7900693 / 1 | −77 | 1230 | 62.5 | 51.9 | 96.8 | 0.000 | −0.025 | 0.19 | 0.09 |
| 5906207 / 173 | −54 | 120 | 59.1 | 52.1 | 29.4 | 0.005 | 0.017 | 0.00 | 0.00 |
| 2903797 / 125 | 36 | 49 | 52.7 | 59.5 | 16.2 | −0.001 | 0.013 | 0.20 | 0.16 |
| 6990671 / 8 | −16 | 751 | 55.0 | 6.7 | 59.5 | 0.002 | −0.005 | 1.15 | 0.10 |
| 6902907 / 269 | −7 | 1304 | 38.8 | 59.6 | 83.2 | −0.004 | −0.001 | 0.12 | 0.05 |
| 1902347 / 289 | 0 | 355 | 48.5 | 29.2 | 31.2 | 0.003 | −0.008 | 0.14 | −0.06 |
| 5906583 / 66 | −65 | 518 | 61.2 | 14.3 | 50.9 | 0.002 | 0.043 | −0.43 | 0.05 |
| 6903823 / 152 | 34 | 981 | 59.8 | 27.6 | 81.0 | 0.002 | 0.068 | −0.15 | 0.10 |

- The 13° in Δφ is at nadir (θ_v = 0.2°), where the azimuth has no
  meaning; `back` is right to 0.11° there.
- **The product used is `MYD03` version 7** (LAADS, netCDF).
  `MODISA_L1_GEO` of OB.DAAC is HDF4, which `ocean14` cannot read. The
  pixel index is the same in both files for all ten. The files are
  deleted; the comparison is kept in `modis_geom_check.csv`.
- **Two checks on all 834 pixels, without a download:** the solar zenith
  at the line centre agrees with the L2 file within 0.007°; the scan
  angle agrees with the place of the pixel in the line to 0.007° in the
  median and 0.33° at worst (at nadir, from the detector offset).

**The table:** `modis_pixels_v2.1.csv` has six new columns:
`m_theta_s`, `m_theta_v`, `m_dphi`, `m_back`, `m_glint`, `m_airmass`.
All other columns are unchanged.

**MODIS `back`** runs from 1.6° to 107.6°, median 43° (PACE: 33°), as
`figs/fig_modis_geom.png` shows. Matchups by both angles:

| PACE `back` | MODIS < 20° | MODIS 20–50° | MODIS > 50° | all |
|---|---|---|---|---|
| < 20° | 53 | 79 | 45 | 177 |
| 20–50° | 87 | 167 | 216 | 470 |
| > 50° | 30 | 69 | 88 | 187 |
| all | **170** | 315 | **349** | 834 |

**For MODIS, 170 matchups are near and 349 are far.**

- By year, near / far: 52 / 153 in 2024, 107 / 171 in 2025, 11 / 25 in
  early 2026.
- 8 floats have at least 3 MODIS near and 3 MODIS far. The pairs are
  counted in prompt 10.

**What this means for prompt 6: the two sensors are often near
backscatter together.**

- The two `back` angles are weakly linked (Spearman 0.18). MODIS's
  median `back` is 29° for the PACE-near matchups and 47° for the
  PACE-far ones.
- 53 of the 177 PACE-near matchups (30 %) are near for MODIS too. If
  MODIS has an offset of its own near its backscatter, it cancels part
  of PACE's in D, and ΔD comes out too small.
- So the check of prompt 6 with MODIS `back` > 40° matters. It keeps 58
  near and 114 far matchups.

**OCSSW on `profx`, more precisely than in entry 1.** It is installed at
`$OS_COLOR/ocssw`, with `l2gen`, the MODIS programs (`modis_L1A`,
`modis_GEO`, `modis_L1B`) and `hdp`, which reads HDF4. Only the MODIS
tables are missing: `share/` holds `common`, `oci` and `ocrvc`, and no
`modis` or `modisa`.

- Prompt 5 needs only the response functions, and will take them from
  NASA's ocean color site.
- Prompt 12 needs the MODIS tables added to this install. No program is
  missing.

**Question**

- E4. **Prompt 6:** besides the cut at MODIS `back` > 40°, may I add one
  fit of D on both angles at once (near or far for PACE, near or far for
  MODIS)? It uses all 834 matchups, where the cut keeps 58 near, and
  gives each sensor's own part of the offset. It would stand beside the
  three numbers and not replace them.
>A. Yes, that is fine

#### 5. PACE at the MODIS bands, and the comparison table (2026-12-26)

Your answer to E4 is read: prompt 6 gets the fit on both angles beside
its three numbers.

**Files:**

- `papers/bbp/Analysis/py/modis_compare.py`, with `rsr`, `build` and
  `report`.
- `$PAB_DATA_DIR/scrutinize/modis_compare/modis_compare_v2.1.csv`: 834
  matchups, 293 floats, 114 columns. The columns are described at the
  top of the module: for band 443, `P_443` and `Pe_443` are PACE and its
  error, `M_443` is MODIS, `D_443` is PACE − MODIS and `Q_443` is
  PACE / MODIS. Everything for the comparisons is there, with no missing
  value.

**The response functions** are `share/modisa/cal/HMODISA_RSRs.hdf` of
OCSSW, the first source of the prompt.

- The MODIS tables are not in the OCSSW of `profx`, so I took this one
  file from NASA's OCSSW server into `modis_compare/rsr/`. Its checksum
  is that of NASA's manifest. The OCSSW install is unchanged.
- **In-band** is the stretch about the peak where the response is at
  least 1 % of the peak. This choice is mine.
- **It is the right part to use:** the MODIS files are made with
  `outband_opt = 2`, so their Rrs is already corrected for the response
  outside the band.

| band | in-band range (nm) | centre (nm) |
|---|---|---|
| 412 | 402–423 | 412.5 |
| 443 | 431–451 | 442.2 |
| 469 (land) | 452–481 | 466.1 |
| 488 | 476–495 | 487.4 |
| 531 | 520–540 | 530.1 |
| 547 | 536–556 | 547.2 |
| 555 (land) | 539–569 | 553.9 |
| 645 (land) | 614–681 | 645.8 |
| 667 | 656–675 | 666.0 |
| 678 | 666–689 | 677.6 |

- **No band falls on the gap at 588–613 nm or outside 400–699 nm.** The
  land band at 645 nm comes closest, starting at 614 nm.
- **At 412 nm nothing had to be done:** the in-band part starts at
  402 nm. Only the out-of-band response reaches below 400 nm. Using the
  whole response from 400 nm up would lower PACE at 412 nm by 1.8 %, and
  the other ocean bands by at most 0.2 %.

**The PACE error** of a band is the response-weighted mean of the Rrs
uncertainty, as the prompt says.

**Band average against the nearest PACE channel:**

| band | channel (nm) | median difference (10⁻⁵ sr⁻¹) | median (%) |
|---|---|---|---|
| 412 | 413 | 3.3 | 0.4 |
| 443 | 442 | 2.5 | 0.4 |
| 469 (land) | 470 | 5.8 | 1.1 |
| 488 | 487 | −7.0 | −1.3 |
| 531 | 530 | −1.6 | −0.7 |
| 547 | 547 | 1.5 | 0.8 |
| 555 (land) | 555 | 5.3 | 3.0 |
| 645 (land) | 645 | −1.2 | −3.6 |
| 667 | 667 | 0.3 | 0.9 |
| 678 | 678 | −0.5 | −1.7 |

The average matters most at 488 nm, where the difference is more than
half of the median D below.

**PACE − MODIS over all 834 matchups** (10⁻⁵ sr⁻¹; in brackets the
bootstrap 16–84 % range of the median). The last column is the 16–84 %
spread of the single matchups:

| band | PACE | MODIS | D = PACE − MODIS | PACE / MODIS | spread of D |
|---|---|---|---|---|---|
| 412 | 731 | 709 | 8.5 (4.1, 12.3) | 1.010 (1.003, 1.014) | −102 to 136 |
| 443 | 644 | 636 | −1.9 (−3.8, 2.2) | 0.996 (0.991, 1.001) | −74 to 93 |
| 488 | 530 | 519 | 10.9 (7.7, 12.9) | 1.021 (1.017, 1.029) | −38 to 75 |
| 531 | 245 | 233 | 11.2 (9.9, 13.0) | 1.050 (1.040, 1.057) | −28 to 60 |
| 547 | 190 | 181 | 7.5 (5.8, 9.8) | 1.041 (1.030, 1.052) | −21 to 44 |
| 667 | 25.7 | 22.2 | 2.6 (2.2, 2.9) | 1.091 (1.071, 1.107) | −6.4 to 14.1 |
| 678 | 24.9 | 24.6 | −0.6 (−0.9, −0.2) | 0.970 (0.958, 0.987) | −8.8 to 9.0 |

The land bands, stored and not used:

| band | PACE | MODIS | D | PACE / MODIS |
|---|---|---|---|---|
| 469 | 588 | 579 | 5.2 (2.3, 8.4) | 1.009 |
| 555 | 174 | 151 | 20.7 (19.1, 22.5) | 1.128 |
| 645 | 29.4 | 17.6 | 13.6 (13.0, 14.3) | 1.277 |

As the prompt asks, no interpretation. Two notes on reading the table:

- D is the median of the differences, not the difference of the two
  medians, so the columns do not subtract exactly.
- All geometries are pooled here, so an offset near backscatter is mixed
  in. Prompt 6 separates it.

**Checks made:**

- The seven ocean bands were averaged again with separate code and
  NASA's text version of the response (`Aqua_RSRs.txt`). The results
  agree to better than 0.001 × 10⁻⁵ sr⁻¹ for every matchup.
- **PACE's wavelengths are whole numbers in our spectra** (413 stands
  for 412.51 nm). With the true centres of an L1B file, the median of no
  band moves by more than 0.5 × 10⁻⁵ sr⁻¹, and near minus far by no more
  than 0.2 × 10⁻⁵. I kept the whole numbers.

No new question.

#### 6. PACE − MODIS rises near PACE's backscatter (2026-12-26)

**In short:**

- **PACE − MODIS is higher near PACE's backscatter at all five bands,**
  by ΔD = 81, 55, 36, 24 and 18 × 10⁻⁵ sr⁻¹ at 412, 443, 488, 531 and
  547 nm. So MODIS does not see the full offset of PACE, and at least
  part of it belongs to PACE.
- **Away from backscatter the two sensors agree** within 4 % at 412 and
  443 nm and within 0.5 % at 488–547 nm.
- **How much of the offset MODIS shares is not settled.** The best
  estimate is 25–40 %, but zero is not excluded, nor is about two thirds.
- **One check weakens the result:** with MODIS itself far from
  backscatter, ΔD falls to about half or less. The cause seems to lie in the
  MODIS scan and is not explained yet.

**Code and output:** `modis_compare.py back`; the figure
`figs/fig_modis_back.png`; the full tables in `back_report.txt` beside
the cached table.

![PACE − MODIS against back](../figs/fig_modis_back.png)

All values are in 10⁻⁵ sr⁻¹, with bootstrap 16–84 % ranges. Near is
PACE `back` < 20° (177 matchups), far is > 50° (187).

**Pooled:**

| band | D near | D far | ΔD | PACE's offset | case by the rule |
|---|---|---|---|---|---|
| 412 | 65 (60, 79) | −16 (−27, −3) | **81 (67, 98)** | 171 (116, 211) | 1: PACE only |
| 443 | 34 (30, 38) | −22 (−27, −12) | **55 (44, 63)** | 139 (84, 184) | 1: PACE only |
| 488 | 33 (29, 38) | −3 (−6, −1) | **36 (31, 41)** | 94 (63, 108) | 3: in part |
| 531 | 24 (21, 28) | 0 (−5, 6) | **24 (18, 30)** | 37 (32, 42) | 3: in part |
| 547 | 19 (17, 22) | 0 (−1, 3) | **18 (15, 22)** | 28 (23, 34) | 1: PACE only |

**Per float** (at least 3 near and 3 far): only 8 floats.

| band | D near | D far | ΔD | PACE's offset | case by the rule |
|---|---|---|---|---|---|
| 412 | 112 (78, 184) | −1 (−16, 22) | 143 (72, 162) | 98 (74, 160) | 1: PACE only |
| 443 | 65 (34, 116) | 2 (−19, 7) | 82 (70, 105) | 100 (72, 171) | 1: PACE only |
| 488 | 52 (42, 88) | 2 (−9, 12) | 61 (46, 79) | 65 (57, 99) | 1: PACE only |
| 531 | 42 (26, 69) | 11 (−1, 13) | 45 (37, 63) | 32 (26, 40) | 1: PACE only |
| 547 | 28 (19, 51) | 4 (−5, 11) | 31 (19, 48) | 29 (24, 33) | 1: PACE only |

**Reading the cases.** I took "consistent" to mean that the 95 % range
holds the value.

- **Case 2 (MODIS sees the same offset) is excluded at every band** in
  both tables, and also when floats are resampled in place of matchups.
- **Case 1 against case 3 is a weak test here.** PACE's own offset has
  such a wide range that "equal to PACE's offset" is easily met, even
  where the central values differ by a factor of two. I would not read
  "PACE only" as established.

**PACE's pooled offset holds real differences of the water.** The Argo
chlorophyll is 0.06 mg m⁻³ in the near group and 0.10 in the far one.
ΔD does not suffer from this, because the water cancels in it. The
fraction seen by MODIS does. So I added a fit within floats (676
matchups, 135 floats), at equal Argo chlorophyll and bbp, in which
PACE's offset is exactly the sum of a PACE − MODIS and a MODIS part:

| band | PACE's offset | PACE − MODIS part | MODIS part | seen by MODIS | 95 % range |
|---|---|---|---|---|---|
| 412 | 101 (75, 124) | 72 (54, 92) | 29 (−1, 55) | 0.28 | −0.44 to 0.62 |
| 443 | 80 (61, 95) | 49 (36, 64) | 31 (8, 49) | 0.39 | −0.19 to 0.69 |
| 488 | 55 (45, 63) | 37 (28, 47) | 18 (4, 29) | 0.33 | −0.20 to 0.63 |
| 531 | 35 (29, 39) | 26 (19, 34) | 9 (−1, 16) | 0.25 | −0.34 to 0.67 |
| 547 | 29 (23, 33) | 19 (14, 26) | 9 (1, 16) | 0.33 | −0.22 to 0.75 |

- The PACE − MODIS part agrees with the pooled ΔD at every band.
- Without the chlorophyll and bbp terms the fraction rises to 0.35–0.60.
  It depends on how the water is treated; ΔD does not.

**The check on MODIS's own geometry** (MODIS `back` > 40°; 58 near, 114
far):

| band | ΔD, all | ΔD, MODIS `back` > 40° | ΔD, MODIS `back` 20–40° | ΔD, MODIS `back` < 20° |
|---|---|---|---|---|
| 412 | 81 (67, 98) | **48 (25, 71)** | 100 (83, 124) | 80 (54, 123) |
| 443 | 55 (44, 63) | **28 (9, 43)** | 64 (51, 86) | 73 (43, 95) |
| 488 | 36 (31, 41) | **18 (7, 26)** | 48 (40, 62) | 51 (38, 61) |
| 531 | 24 (18, 30) | **14 (1, 19)** | 25 (14, 37) | 42 (25, 58) |
| 547 | 18 (15, 22) | **4 (−4, 12)** | 26 (21, 32) | 26 (21, 34) |

- **ΔD with MODIS far is about half the value for all matchups at
  412–531 nm, and near zero at 547 nm.** On the 95 % range it differs
  from zero only at 412 nm.
- **I expected the opposite.** An offset of MODIS near its own
  backscatter would make ΔD too small in the full sample, so the cut
  should have raised it.
- **It is not because these matchups are less close to PACE's
  backscatter.** With PACE `back` held to 10–20°, ΔD(412) is still 85
  with MODIS below 40° and 45 above.
- **It follows the place in the MODIS scan.** ΔD(412) is 88 and 101 in
  the first two thirds of the line and 14 (−18, 39) in the last third.
  Over all matchups, D(412) itself falls from +51 at the start of the
  line to about −20 at the end. That is a dependence of MODIS on its
  scan angle, of the same size as ΔD.
- Such a scan-dependent error would fit the degradation NASA describes,
  but I have not tested that.

**Both angles at once** (E4; median regression on all 834 matchups):

| band | both far | PACE near its backscatter | MODIS near its backscatter |
|---|---|---|---|
| 412 | −37 (−45, −33) | **+75 (62, 84)** | −40 (−50, −32) |
| 443 | −39 (−44, −23) | **+54 (39, 62)** | −19 (−26, −9) |
| 488 | −12 (−17, −6) | **+36 (29, 41)** | −6 (−10, −1) |
| 531 | −11 (−15, −9) | **+20 (15, 25)** | −25 (−29, −20) |
| 547 | −10 (−14, −6) | **+20 (17, 23)** | −13 (−17, −9) |

- The last two columns are the change of each sensor's own Rrs.
- **PACE's part stays close to ΔD** when MODIS's geometry is included.
- **MODIS is not high near its own backscatter; it is low there,** the
  opposite of PACE. MODIS is near backscatter only in the first part of
  its scan, so this may be the scan dependence again.
- The fit assumes that the two parts add. The table above shows they do
  not quite, so I trust the 75 less than its range suggests.

**The absolute level** (D of the far matchups):

| band | D far | in % of MODIS | D near, in % of MODIS |
|---|---|---|---|
| 412 | −16 (−27, −3) | −2.4 | 8.7 |
| 443 | −22 (−27, −12) | −3.6 | 4.9 |
| 488 | −3 (−6, −1) | −0.5 | 6.2 |
| 531 | 0 (−5, 6) | 0.1 | 10.3 |
| 547 | 0 (−1, 3) | 0.2 | 9.9 |

- **PACE is not high everywhere.** Away from backscatter it is equal to
  MODIS at 488–547 nm and slightly lower at 412 and 443 nm.
- MODIS is degraded in this whole period, so this says the two agree,
  not that either is right.

**The spectrum** (power-law index over 412–547 nm):

| | index | 16–84 % |
|---|---|---|
| ΔD, pooled | −5.1 | −5.6 to −4.6 |
| PACE's offset, pooled | −6.6 | −7.5 to −4.7 |
| ΔD, within floats (37 floats) | −5.0 | −7.4 to −4.1 |
| PACE's offset, within floats (37 floats) | −5.3 | −6.3 to −4.1 |

- ΔD has the same steep, blue shape as PACE's offset.
- Five bands from 412 to 547 nm limit the index. It cannot tell −5 from
  −6, nor say anything about the red.
- D far has no useful index: it is near zero at three of the five bands.

**Errors** (approximate, M26):

| band | scatter of D, far matchups (1σ) | 3 × 3 scatter of MODIS | PACE error |
|---|---|---|---|
| 412 | 113 | 17 | 60 |
| 443 | 84 | 13 | 42 |
| 488 | 59 | 10 | 24 |
| 531 | 41 | 7 | 16 |
| 547 | 32 | 6 | 13 |

- One matchup scatters by more than ΔD itself, so the result rests on
  the medians of many.
- The scatter is much larger than the pixel noise of MODIS. Most of it
  comes from elsewhere: time between the satellites, distance, and the
  corrections of each sensor.

**What this means for goal 1.** MODIS does not show the same offset as
PACE at the same matchups. That puts most of it on PACE's side, though
the MODIS scan dependence is as large as ΔD and has to be understood
before the size is quoted.

**Question**

- E5. **Prompt 7:** may I add the place in the MODIS scan (the pixel
  number) to the quantities tested there, and repeat ΔD with D corrected
  for it? It is the one dependence found here that could change the main
  result.
>A. Yes, that is fine

#### 7. What PACE − MODIS depends on: ΔD survives the corrections (2026-12-26)

Your answer to E5 is applied: the place in the MODIS scan is tested, and
ΔD is repeated with D corrected for it.

**In short:**

- **ΔD hardly moves when D is corrected** for the MODIS scan, for a
  separate level in every quarter, or for both.
- **It is the same in 2024 and 2025,** and leaving out the flagged
  matchups makes it larger, not smaller.
- **The level of PACE − MODIS wanders from quarter to quarter by as much
  as ΔD,** but not from year to year.
- **One dependence stays unexplained:** ΔD is weak or absent where MODIS
  looks far from its own backscatter, at the end of its scan.
- **Whether the difference is additive in bbp cannot be told** with this
  sample.

**Code and output:** `papers/bbp/Analysis/py/modis_depend.py`; the full
tables in `depend_report.txt` beside the cached table. Values are in
10⁻⁵ sr⁻¹ with bootstrap 16–84 % ranges.

**ΔD, corrected:**

| | 412 | 443 | 488 | 531 | 547 |
|---|---|---|---|---|---|
| as in prompt 6 | 81 (68, 98) | 55 (44, 63) | 36 (31, 41) | 24 (18, 30) | 18 (15, 22) |
| corrected for the MODIS scan | **72 (55, 85)** | **49 (39, 59)** | **33 (27, 39)** | **23 (18, 27)** | **20 (13, 22)** |
| one level for each quarter | 81 (69, 96) | 58 (46, 64) | 37 (31, 43) | 24 (19, 32) | 18 (13, 22) |
| both | 77 (59, 86) | 56 (47, 66) | 35 (30, 41) | 23 (19, 28) | 18 (14, 22) |

- All of these leave out zero on the 95 % range.
- The scan correction is a cubic in the pixel number, fitted only to the
  matchups with PACE `back` of 20–50°. Those do not enter ΔD, so the
  correction cannot absorb it. The last two rows are one fit to all
  matchups.

**Date** (`figs/fig_modis_date.png`)

![Far matchups against date](../figs/fig_modis_date.png)

D of the far matchups by year:

| year | n | 412 | 443 | 488 | 531 | 547 |
|---|---|---|---|---|---|---|
| 2024 | 78 | −21 (−33, −4) | −32 (−38, −19) | −4 (−6, −1) | −6 (−9, 0) | 0 (−3, 1) |
| 2025 | 99 | −6 (−23, 12) | −15 (−23, −3) | −1 (−8, 4) | 6 (−1, 15) | 2 (−2, 8) |
| early 2026 | 10 | −32 (−84, 31) | −12 (−61, 17) | −6 (−9, 11) | 5 (−5, 28) | 4 (−3, 24) |

- **By year the level moves by much less than ΔD:** 14 and 17 at 412 and
  443 nm from 2024 to 2025, against 81 and 55. At 531 nm it moves by 13,
  about half of ΔD. None of the changes is certain at 95 %.
- **By quarter it moves by as much as ΔD.** The far median at 412 nm
  runs from −91 to +32. The lowest is April–June 2025: −91, −65, −40,
  −14 and −21 at the five bands (21 matchups).
- **That does not carry into ΔD,** because the near matchups move with
  the far ones. In April–June 2025 ΔD(412) is 101 (84, 133), and without
  that quarter 83 (66, 93).
- **There is no steady trend** in these two years. This is a description
  and not a test: a degradation that is the same throughout would not
  show here.

**By year, the three numbers of prompt 6:**

| year | near / far | | 412 | 443 | 488 | 531 | 547 |
|---|---|---|---|---|---|---|---|
| 2024 | 72 / 78 | ΔD | 97 (70, 113) | 59 (44, 76) | 35 (26, 41) | 25 (16, 30) | 15 (7, 19) |
| | | PACE's offset | 274 (184, 385) | 243 (126, 312) | 128 (86, 166) | 39 (32, 47) | 31 (23, 39) |
| 2025 | 93 / 99 | ΔD | 81 (60, 99) | 52 (42, 65) | 41 (29, 49) | 27 (13, 36) | 22 (16, 28) |
| | | PACE's offset | 109 (56, 162) | 85 (28, 142) | 57 (34, 87) | 35 (28, 42) | 28 (20, 34) |
| early 2026 | 12 / 10 | ΔD | 77 (13, 119) | 28 (−1, 70) | 37 (16, 45) | 24 (−3, 44) | 13 (−3, 23) |

- D of the far matchups is in the table above; D of the near ones is the
  sum of the two.
- **ΔD agrees between 2024 and 2025 at every band.** PACE's own pooled
  offset does not, by a factor of 2.5 at 412 nm. That is the water of the
  two groups again, and the reason to rely on ΔD.
- Early 2026 is too thin to say anything.

**Argo bbp(700):** is the difference additive?

| bbp (10⁻⁴ m⁻¹) | near / far | 412 | 443 | 488 | 531 | 547 | D far, 412 |
|---|---|---|---|---|---|---|---|
| 4.5–6.5 | 45 / 51 | 60 | 33 | 32 | 11 | 11 | 2 |
| 6.5–10 | 50 / 52 | 70 | 46 | 32 | 26 | 21 | −17 |
| 10–16 | 26 / 23 | 89 | 71 | 37 | 15 | 15 | 12 |
| 16–50 | 30 / 31 | 117 | 84 | 63 | 50 | 28 | −33 |

| | 412 | 443 | 488 | 531 | 547 |
|---|---|---|---|---|---|
| χ² flat (3 dof) | 2.1 | 3.1 | 2.8 | 5.2 | 2.1 |
| χ² ∝ bbp (3 dof) | 3.0 | 2.2 | 3.2 | 1.2 | 2.9 |
| k of ΔD ∝ bbp^k | 0.42 ± 0.29 | 0.51 ± 0.31 | 0.51 ± 0.27 | 0.87 ± 0.41 | 0.43 ± 0.35 |

- **Neither model is excluded.** ΔD grows with bbp in the central
  values, by a factor of two over a factor of four or so in bbp.
- `additive_offset_report.md` found k = 0.40 ± 0.16 for PACE's
  Rrs(555), which these values agree with. It excluded the proportional
  model with the larger sample; this sample cannot.
- The bin below 4.5 × 10⁻⁴ has fewer than 20 matchups in each group.

**The others** (`figs/fig_modis_depend.png`)

![D against the other quantities](../figs/fig_modis_depend.png)

The near and far matchups are cut in two at their common median. The
table gives the change of ΔD, high half minus low half. A star marks
those whose 95 % range leaves out zero.

| cut at the median of | 412 | 443 | 488 | 531 | 547 | larger than the ranges? |
|---|---|---|---|---|---|---|
| MODIS `back` (38°) | −37 | −32 | −24* | −21* | −24* | **yes, all bands the same way** |
| Aqua − PACE (1.9 h) | 17 | 14 | 14 | 33* | 17* | **yes, 531 and 547 nm** |
| date (start of 2025) | 10 | 25 | 19 | 22 | 14* | only 547 nm |
| Argo bbp (7.5 × 10⁻⁴) | 35 | 19 | 14 | 22 | 14 | no, but all rise |
| pixel in the MODIS scan (504) | −13 | −22 | −15 | −11 | −14 | no, but all fall |
| Argo chlorophyll (0.075) | −16 | −9 | −9 | 10 | −3 | no |
| solar zenith (33°) | 36 | −9 | −11 | −15 | −6 | no |
| distance of the pixels (0.9 km) | 42 | 7 | 0 | 3 | 5 | no |

- For the far D, only one of the 40 changes is starred: 531 nm against
  the MODIS pixel, −19.
- **Some stars are expected by chance:** about 4 of the 80 changes at
  this level, and 7 are found. The bands also move together, so a row
  counts as one result and not as five.
- **In every half, ΔD keeps its sign at all bands.**
- **MODIS `back`, the pixel and Aqua − PACE are one dependence more than
  three.** MODIS `back` and the pixel go together (Spearman 0.87), and
  the time goes with the pixel (−0.60).

**The place in the MODIS scan** (E5):

- **D falls along the MODIS scan.** Start (pixel < 450) minus end
  (≥ 900) is 52, 42, 25, 30 and 17 at the five bands, all certain at
  95 %.
- **It is the same in 2024 and 2025** (51 and 51 at 412 nm). So it is not
  growing over these two years, which a progressing degradation of the
  scan would do.
- **It differs between the groups:** 88 at 412 nm for the near matchups
  and 14 (−24, 31) for the far ones. A plain error of the MODIS scan
  would be the same in both, so it is not only that.
- **This is why the correction does not remove the dependence on MODIS
  `back`.** With D corrected, ΔD(412) is still 92 (74, 119) below 38° and
  53 (34, 71) above, and near zero in the last third of the scan (34
  near matchups from 27 floats).
- I have no explanation to offer. The aerosol products of prompt 9 are
  the next place to look, since both sensors choose their aerosol by
  geometry.

**The MODIS flags:** ΔD without the matchups that carry them.

| | near / far | 412 | 443 | 488 | 531 | 547 |
|---|---|---|---|---|---|---|
| all | 177 / 187 | 81 (68, 98) | 55 (44, 63) | 36 (31, 41) | 24 (18, 30) | 18 (15, 22) |
| no MODGLINT | 140 / 141 | 97 (76, 112) | 57 (48, 72) | 42 (37, 48) | 26 (21, 37) | 22 (19, 26) |
| no PRODWARN | 175 / 181 | 84 (69, 98) | 56 (45, 63) | 36 (31, 42) | 24 (18, 30) | 18 (15, 22) |
| no HIPOL | 151 / 129 | 98 (80, 112) | 69 (51, 76) | 42 (36, 49) | 28 (20, 34) | 22 (19, 25) |
| none of the three | 130 / 103 | **107 (87, 123)** | **73 (59, 85)** | **46 (41, 55)** | **31 (22, 40)** | **25 (21, 28)** |

- **The cleaner the sample, the larger ΔD,** by about 30 % with all
  three flags out. Glint and polarization do not make the result.
- D of the far matchups stays where it was: −23, −25, −5, 4 and 0.

**What this means for the main result.** MODIS does not show all of
PACE's offset, and none of the quantities tested accounts for that. How
much MODIS shares is as open as after prompt 6. The size of ΔD is good
to about 30 %: 72–107 at 412 nm and 18–25 at 547 nm, depending
on the corrections and the flags.

No new question.

#### 8. The red, 667 and 678 nm: PACE's offset is not seen by MODIS in the pooled sample, at the limit of the noise (2026-12-26)

There was no open question from entry 7.

**In short:**

- **PACE − MODIS rises toward PACE's backscatter in the red too:** ΔD is
  4.0 at 667 nm and 3.1 at 678 nm. That is the size of PACE's own offset
  (4.7 at both) and of the 4–6 of `additive_offset_report.md`.
- **On the pooled sample both bands are case 1, PACE only.** It is a
  detection of 2 to 2.5 σ, and the sample is only just large enough.
- **PACE is not higher than MODIS at every geometry.** Far from
  backscatter the two agree at 667 nm, and PACE is lower by 8 % at 678 nm.
- **The red has the same unexplained dependence as the blue:** ΔD is gone
  where MODIS `back` is above 40°.

**Code and output:** `papers/bbp/Analysis/py/modis_red.py`; the tables in
`red_report.txt` beside the cached table. Values are in 10⁻⁵ sr⁻¹ with
bootstrap 16–84 % ranges.

**The noise**

| | 667 | 678 |
|---|---|---|
| 3 × 3 scatter of MODIS (median) | 2.3 | 2.2 |
| 1σ of D, far matchups | **10.3** | **8.5** |
| error PACE gives for its own Rrs (median) | 10.1 | 9.8 |
| matchups needed per group, offset of 4 | 189 | 127 |
| matchups needed per group, offset of 6 | 84 | 57 |

- **The 1σ of one MODIS Rrs lies between the first two rows.** The 3 × 3
  scatter misses errors shared by neighbouring pixels. The scatter of D
  also holds PACE's noise and the change between the two looks.
- One matchup is therefore about twice as noisy as the offset is large.
- "Needed" means 3σ on the difference of two medians, with that many
  matchups both near and far. We have 177 and 187.

**The three numbers and the cases**

| | 667 | 678 |
|---|---|---|
| D near | 5.1 (2.8, 6.5) | 1.3 (0.4, 2.0) |
| D far | 1.1 (0.3, 2.0) | −1.8 (−2.6, −1.2) |
| **ΔD** | **4.0 (1.5, 5.5)** | **3.1 (2.1, 4.4)** |
| PACE's offset | 4.7 (3.1, 5.8) | 4.7 (3.0, 5.7) |
| MODIS's offset | 1.4 (−0.6, 1.8) | 0.2 (−0.8, 1.8) |
| share seen by MODIS | 0.14 (−0.30, 0.64) | 0.35 (−0.12, 0.54) |
| case | 1, PACE only | 1, PACE only |

Other ways to the same numbers:

| | ΔD 667 | ΔD 678 |
|---|---|---|
| per float, ≥ 3 near and far (8 floats) | 10.4 (4.9, 16.5) | 8.6 (4.8, 13.6) |
| per float, ≥ 1 near and far (37 floats) | 1.8 (0.0, 5.7) | 1.5 (−1.1, 3.0) |
| within floats, equal chl and bbp (135 floats) | 7 (5, 9) | 5 (3, 7) |
| corrected for the MODIS scan | 3.1 (1.7, 5.3) | 2.9 (2.1, 4.4) |
| scan and quarter together | 4.0 (2.2, 5.4) | 3.4 (1.9, 4.5) |
| no MODGLINT, PRODWARN, HIPOL (130 / 103) | 6.0 (4.7, 7.5) | 4.3 (3.2, 5.9) |
| 2024 | 0.7 (−1.1, 5.0) | 2.6 (0.9, 5.0) |
| 2025 | 5.4 (3.5, 7.8) | 4.6 (2.6, 6.0) |
| MODIS `back` ≤ 40° (119 / 73) | 7.3 (5.6, 9.3) | 5.3 (3.2, 6.3) |
| MODIS `back` > 40° (58 / 114) | **−1.4 (−3.8, −0.2)** | **−2.4 (−4.7, −0.2)** |

- **"PACE only" is what the test allows, not a proof.** Within floats
  MODIS shares 26 % (−16, 62 at 95 %) at 667 nm and 38 % (−8, 78) at
  678 nm. As in the blue, a part seen by MODIS is not excluded.
- With 37 floats the test cannot decide, and 2024 alone does not show
  ΔD at 667 nm.
- **Shuffling the near and far labels** gives a ΔD this large in 0.6 % of
  trials at 667 nm and 2 % at 678 nm.
- **With MODIS `back` > 40° ΔD is not seen.** At 95 % it is consistent
  with zero, and so is PACE's own offset in this subset (0.5 and −0.8).
  The latter is not clean: its far group has three times the chlorophyll
  of its near group (0.21 against 0.07) and more bbp, which raises the
  far Rrs. ΔD does not suffer from that, so the lack of it is the
  dependence on the MODIS geometry of entry 7.

**The level** (`figs/fig_modis_red.png`)

![PACE and MODIS in the red](../figs/fig_modis_red.png)

| PACE `back` | n | D 667 | ratio 667 | D 678 | ratio 678 |
|---|---|---|---|---|---|
| 0–10° | 44 | 7.2 (3.0, 10.1) | 1.25 | 0.8 (−0.4, 2.7) | 1.04 |
| 10–20° | 133 | 4.1 (2.4, 6.3) | 1.13 | 1.5 (0.5, 2.8) | 1.05 |
| 20–30° | 178 | 2.9 (2.5, 4.6) | 1.11 | 0.2 (−0.6, 1.4) | 1.00 |
| 30–40° | 185 | 2.2 (1.4, 2.9) | 1.09 | −0.9 (−1.7, −0.2) | 0.96 |
| 40–50° | 107 | 1.7 (0.7, 3.3) | 1.04 | −0.9 (−2.1, −0.1) | 0.95 |
| 50–60° | 111 | 1.0 (−0.1, 1.6) | 1.02 | −2.1 (−2.6, −1.2) | 0.92 |
| > 60° | 76 | 1.8 (0.4, 3.4) | 1.03 | −1.7 (−2.9, −0.9) | 0.92 |
| all | 834 | 2.6 (2.2, 2.9) | 1.09 | −0.6 (−0.9, −0.3) | 0.97 |

- **667 nm:** the median of PACE is above MODIS in every bin, but in the
  far group only by 1.1 (ratio 1.03), which is not certain at 95 %. PACE
  is higher in 62 % of the single matchups.
- **678 nm:** PACE is lower beyond 30°, and the far value, −1.8 (ratio
  0.92), is certain at 95 %.
- **So a red excess of PACE at every geometry is not supported by MODIS.**
  This is relative to MODIS, which has its own calibration error in the
  red.

**678 nm and the fluorescence**

| | near | far |
|---|---|---|
| `nflh` of MODIS (W m⁻² µm⁻¹ sr⁻¹) | 0.070 (0.062, 0.075) | 0.066 (0.060, 0.078) |
| chlorophyll of MODIS (mg m⁻³) | 0.145 (0.136, 0.149) | 0.170 (0.154, 0.194) |
| chlorophyll of Argo (mg m⁻³) | 0.059 (0.053, 0.074) | 0.099 (0.075, 0.113) |
| bbp(700) of Argo (10⁻⁴ m⁻¹) | 7.4 (7.2, 7.7) | 7.6 (7.4, 7.9) |

- **The fluorescence is the same in the two groups, and so is bbp.** It
  cannot make ΔD at 678 nm.
- **The water is not the same in all:** the far group has more
  chlorophyll. That matters for PACE's offset and not for ΔD.
- D at 678 nm is lower than at 667 nm by 3.3, and more so where `nflh` is
  high (Spearman −0.60). Part of that is built in, since `nflh` is made
  from the same MODIS radiances. I did not follow it further.

**645 nm:** it is there for all 834 matchups, with a 3 × 3 scatter of
4.0, nearly twice that of 667 and 678 nm. It is negative in 124 of them.
Not used.

No new question.

#### 9. The aerosol products: ΔD is not accounted for by the retrieved aerosol, but both aerosol retrievals depend on the viewing angle (2026-12-26)

There was no open question from entry 8. One new question, E6, is at the
end.

**In short:**

- **Matchup by matchup, a difference in Rrs does go with a difference in
  the aerosol,** weakly: the partial ρ of D(443) is −0.22 with the
  exponent and +0.02 with τ(865).
- **ΔD does not.** With the aerosol differences in the fit, ΔD(443) is 51
  against 55. Where the two sensors agree on the aerosol it is 69.
- **MODIS does not clearly show PACE's rise of the exponent** at the same
  matchups: within floats it is 0.10 (−0.15, 0.16) against PACE's 0.34.
- **MODIS has a rise of its own, toward its own backscatter,** of 0.90,
  while PACE's exponent at the same matchups does not change.
- **The two sensors do not choose the aerosol model in the same way.**
  That weakens the argument of M14 as we wrote it.

**Code and output:** `papers/bbp/Analysis/py/modis_aerosol.py`; the
tables in `aerosol_report.txt` beside the cached table. α is the Ångström
exponent. Ranges are bootstrap 16–84 %; a star marks a 95 % range that
leaves out zero.

**Are the products the same thing?** From one file of each sensor and
the `l2gen` tables on `profx`:

| | PACE V3.2 | MODIS R2022 |
|---|---|---|
| exponent, label in the file | 443 to 865 nm | 443 to 865 nm |
| thickness | 865 nm | 869 nm |
| NIR bands (`aer_wave_short`, `_long`) | 751, 870 | 748, 869 |
| models | 80, by name | the same 80 names |
| **choice of the model** (`aer_opt`) | **−18, spectral matching** | **−17, multi-scattering epsilon** |
| `absaer_opt` | 2 | 0 |
| `glint_opt` | 3 | 1 |

- **The exponents have the same definition.** The bands used are each
  sensor's nearest to those wavelengths.
- I moved MODIS's thickness to 865 nm with its own exponent, a change
  below 1 %.
- **M37 says that the two share the aerosol scheme. That is true of the
  models and not of how one is chosen.**

**All 834 matchups:**

| | PACE | MODIS | PACE − MODIS | 16–84 % of the difference | ρ |
|---|---|---|---|---|---|
| τ(865) | 0.058 | 0.067 | −0.005 (−0.006, −0.004)* | −0.058 to 0.027 | 0.53 |
| α | 1.02 | 1.01 | −0.07 (−0.10, −0.04)* | −0.58 to 0.54 | 0.47 |
| τ(443), from the two | 0.113 | 0.133 | −0.017 (−0.019, −0.015)* | −0.078 to 0.029 | 0.67 |

The medians are close, but single matchups differ by as much as the
values themselves.

**Against PACE `back`** (`figs/fig_modis_aerosol.png`)

![Aerosol products of the two sensors](../figs/fig_modis_aerosol.png)

*Left: the two sensors. Middle: PACE − MODIS. Right: D(443) against the
difference in the aerosol, in five equal groups.*

Near minus far:

| | sample | PACE | MODIS | PACE − MODIS |
|---|---|---|---|---|
| α | pooled (177 / 187) | 0.30 (0.23, 0.38)* | 0.29 (0.12, 0.36) | 0.01 (−0.04, 0.11) |
| α | floats, ≥ 1 near and far (37) | **0.34 (0.26, 0.37)*** | **0.10 (−0.15, 0.16)** | 0.35 (0.12, 0.42)* |
| α | floats, ≥ 3 near and far (8) | 0.21 (0.10, 0.31)* | −0.03 (−0.22, 0.16) | 0.05 (−0.09, 0.21) |
| α | within floats, least squares (135) | 0.18 (0.12, 0.24) | 0.06 (0.00, 0.12) | 0.12 (0.03, 0.20) |
| τ(865) | pooled | −0.010 (−0.015, −0.003) | 0.011 (0.007, 0.018)* | −0.014 (−0.019, −0.011)* |
| τ(865) | floats, ≥ 1 (37) | −0.018 (−0.025, −0.015)* | 0.014 (0.011, 0.023) | −0.035 (−0.045, −0.025)* |

- **PACE's rise of 0.34 within floats is found again** in this smaller
  sample (`atmospheric_corrections_report.md` §3 gave +0.34 from 26
  floats).
- **MODIS rises pooled and not within floats.** The pooled rise is then
  at least partly the place and season of the two groups, or MODIS's own
  geometry (below).
- **PACE finds less aerosol than MODIS near its backscatter** and as much
  far from it. This holds in every test.
- The ranges of the PACE − MODIS exponent do not agree between the tests,
  from 0.01 to 0.35. I would not quote one value.

**Against MODIS's own `back`** (not asked for):

| near minus far of MODIS `back` | PACE | MODIS |
|---|---|---|
| α, pooled | −0.01 (−0.08, 0.05) | **0.90 (0.85, 0.94)*** |
| α, within floats (40) | 0.03 | **0.66** (positive in 36) |
| τ(865), pooled | 0.023 (0.017, 0.029)* | −0.023 (−0.028, −0.020)* |

- **This is the same sky seen about two hours apart,** so the rise is in
  the retrieval of MODIS and not in the aerosol.
- **Glint adds to it but does not make it.** Without MODGLINT the median
  α of MODIS is 1.63 at `back` 10–20° and 0.92 beyond 60°, against 1.60
  and 0.62 with it.
- **So each sensor's exponent rises toward its own backscatter.** The
  aerosol step depends on the geometry in both.

**D(Rrs) against the aerosol differences:** the partial Spearman ρ at
fixed PACE `back`.

| sample | with the difference of | D(412) | D(443) | D(547) | D(667) |
|---|---|---|---|---|---|
| all (834) | τ(865) | −0.03 | **+0.02** | +0.10 | +0.13 |
| | α | −0.17 | **−0.22** | −0.30 | −0.34 |
| near (177) | τ(865) | −0.20 | −0.13 | +0.06 | +0.05 |
| | α | −0.32 | **−0.37** | −0.49 | −0.46 |
| far (187) | τ(865) | −0.12 | −0.05 | +0.06 | +0.24 |
| | α | −0.08 | −0.15 | −0.23 | −0.32 |

- D(443) with α has p = 3 × 10⁻¹⁰ over all matchups. With τ(865) there
  is nothing (p = 0.5).
- **The sign is the expected one:** where PACE takes a steeper aerosol
  than MODIS, it removes more blue light and its Rrs is lower. It is also
  the sign of §5 of that report for the red.
- The link is strongest near backscatter, and the same without the
  matchups with MODGLINT, PRODWARN or HIPOL (−0.23).

**Does this make ΔD?**

| ΔD (10⁻⁵ sr⁻¹) | 412 | 443 | 547 | 667 |
|---|---|---|---|---|
| no aerosol term | 81 (65, 93) | 55 (47, 62) | 18 (15, 23) | 4.0 (1.7, 5.6) |
| with τ(865) and α in the fit | **72 (60, 91)** | **51 (37, 59)** | **22 (17, 23)** | **4.1 (3.4, 5.7)** |
| equal aerosol (44 / 47) | 91 (73, 111) | 69 (47, 74) | 20 (14, 26) | 2.7 (0.0, 5.3) |

- **No.** The aerosol terms change ΔD by about 10 % in the blue. That is
  inside the ranges.
- "Equal aerosol" means that both |Δτ(865)| < 0.022 and |Δα| < 0.39, the
  medians over all matchups.
- The sign is also against it. Within floats PACE's exponent is higher
  than MODIS's near backscatter, which would lower D there.
- **It does not explain the dependence on the MODIS geometry** (entry 7)
  either. The near minus far of the aerosol differences is nearly the
  same at MODIS `back` below and above 38° (α: 0.29 and 0.37), while
  ΔD(443) is 71 and 36.

**What this means for M14:**

1. **A difference in Rrs goes with a difference in the retrieved
   exponent from matchup to matchup, but the offset does not come from
   it.** ΔD is there at equal aerosol.
2. **That does not clear the aerosol step.** τ(865) and α are by-products
   of the model choice. What is removed in the blue is set by the models
   at angles near 180°, which α does not describe (§6 of that report).
3. **"PACE only" does not mean "not the aerosol scheme".** The two
   choose the model differently, so an offset seen by PACE alone could
   still come from its spectral matching. Our `l2gen` runs point to the
   Rayleigh step, but none of them changed `aer_opt`.
4. Both exponents depend on the viewing angle, so an aerosol error that
   follows the geometry is likely in both sensors.

**Question for JXP:**

- E6. **Run PACE with MODIS's way of choosing the aerosol?** `l2gen` can
  run OCI with `aer_opt = −17`, and this was not among the switches of
  `atmospheric_corrections_report.md` §11. On the six pairs of that
  section it would tell directly whether the offset comes from the
  spectral matching. The set-up exists (`l2gen_switches.py`). I propose
  to add it to prompt 12, or as its own prompt before the report of
  prompt 10. Yes, and which?
>A. Sure, let us try that on this limited set

#### 10. The report is written; 8 MODIS pairs, so the secondary part stops (2026-12-26)

Your answer to E6 is applied first, because it bears on the report.

**In short:**

- **Report:** `papers/bbp/Analysis/modis_compare_report.md`.
- **E6: the offset of PACE stays** when PACE chooses its aerosol model as
  MODIS does. The spectral matching is not the cause.
- **8 MODIS pairs from 4 floats,** below the 15 agreed. Prompts 11–13 do
  not run.
- **One correction to the argument of M14** (below).

**E6: PACE with `aer_opt = −17`.** `modis_aeropt.py`; both cycles of the
six pairs, 12 runs of about half a minute. Two repeats with −18 return
the stored baseline exactly. Near minus far, in 10⁻⁵ sr⁻¹:

| pair | 442 nm, −18 → −17 | removed | 555 nm | 672 nm |
|---|---|---|---|---|
| 3902641/33–32 | 182 → 160 | 12 % | 72 → 61 | 28 → 22 |
| 3902641/41–40 | 149 → 125 | 16 % | 64 → 49 | 23 → 15 |
| 1902605/309–221 | 216 → 210 | 3 % | 76 → 74 | 18 → 17 |
| 2902882/96–95 | 196 → 196 | 0 % | 47 → 47 | 4 → 4 |
| 5905505/206–236 (no offset) | −50 → −61 | – | 26 → 20 | −10 → −13 |
| 2902882/113–112 (no offset) | 17 → 31 | – | 3 → 12 | −7 → −2 |

- It answers point 3 of entry 9: an offset in PACE alone does not come
  from its way of choosing the model. The aerosol tables of OCI are the
  same in both runs and are not tested.
- `atmospheric_corrections_report.md` §11 does not have this switch. I
  did not change that report.

**The count** (`modis_pairs.py`, `modis_pairs.csv`), in MODIS's own
`back`, limits F11:

| limit, applied in order | combinations | near cycles |
|---|---|---|
| near < 20° and far > 40° | 742 | 110 |
| far > 50° | 568 | 101 |
| Argo bbp(700) within 20 % | 149 | 65 |
| Argo chlorophyll within 25 % | 42 | 30 |
| at most 30 days apart | 9 | **8** |

- A separate brute-force count gives the same 9 and 8.
- **8 floats have at least 3 near and 3 far;** 40 have at least one of
  each.
- Without the limit on days there are 30 pairs. Without any other single
  limit there are 12 to 14.
- These come only from the matchups of PACE. Aqua over the floats on
  other days was never searched, and could give more.

**The correction to M14.** We wrote: if MODIS shows no offset where PACE
does, the cause is in OCI. That does not follow from ΔD alone. When PACE
is near its backscatter, MODIS is near its own in only 53 of 177
matchups. A fault that both share, and that follows each sensor's own
angle, would then show in PACE and not in MODIS at the same matchup.

- **What ΔD does show:** at least part of the offset is not in the water,
  and follows PACE's view.
- **What would separate the two:** MODIS near its own backscatter. The
  fit on both angles of entry 6 finds MODIS low there (−40 at 412 nm)
  and not high, which speaks against a shared fault. The MODIS scan may
  imitate it.
- The report says this in its summary and in §10.

**NASA's statements on the degradation** in the report are second-hand
(search summaries, Q&A/Prep entry 2). Please check the wording in a
browser before it is quoted.

**Question for JXP:**

- E7. **Run the per-float part of prompt 11 all the same?** With 8 pairs
  the `f` of prompts 12 and 13 is not worth its cost. But prompt 11
  needs no pairs. It asks whether MODIS has an offset near its own
  backscatter, which is the test that M14 needs, and 170 near and 349
  far matchups are at hand. I would run it within floats (40 floats with
  one of each), at equal Argo chlorophyll and bbp, and look at near and
  far inside one part of the MODIS scan where that is possible. It
  downloads nothing. The other way is to stop here. Which?
>A. Sure, do that.

#### 11. MODIS shows no offset near its own backscatter (2026-12-26)

E7 is answered (yes), and you asked for prompts 11–13 by number, so the
limit of 15 pairs does not hold them back.

**In short:**

- **At equal water MODIS is not high near its own backscatter.** PACE is.
- **This speaks against a fault that both sensors share,** the open point
  of entry 10. It is not proof: at 443, 488 and 547 nm it depends on how
  the MODIS scan is treated.

**Code and output:** `modis_offset.py offset`, `offset_report.txt`,
`figs/fig_modis_offset.png`, and §10 of the report. Values in 10⁻⁵ sr⁻¹.

![MODIS near its own backscatter](../figs/fig_modis_offset.png)

**Per float, at least 3 near and 3 far** (8 floats, all in common). PACE
is in its own `back`, from its whole sample:

| | 412 | 443 | 488 | 531 | 547 | 667 | 678 |
|---|---|---|---|---|---|---|---|
| MODIS | 182 (145, 197) | 150 (130, 178) | 83 (52, 98) | −19 (−20, 7) | −8 (−14, 8) | −3.3 (−5.9, 0.5) | −1.1 (−4.2, −0.3) |
| PACE | 217 (215, 343) | 228 (200, 284) | 145 (116, 166) | 52 (46, 59) | 47 (40, 50) | 10.3 (8.7, 11.2) | 8.9 (7.3, 9.6) |

- **The blue of MODIS looks like an offset and is not one.** In the 40
  floats with one of each, MODIS gives 157 at 412 nm, and PACE at the
  same matchups gives 133, whatever PACE's own angle. The near matchups
  have half the chlorophyll of the far ones and a higher sun.
- **At equal Argo chlorophyll and bbp** MODIS is left with 9 (−11, 29) at
  412 nm, 8 (−8, 20) at 443 nm and −5 (−11, −1) at 547 nm.

**Each sensor near its own backscatter, from one fit** of PACE − MODIS
within floats (676 matchups, 135 floats; 95 % ranges):

| | 412 | 443 | 488 | 531 | 547 | 667 | 678 |
|---|---|---|---|---|---|---|---|
| PACE | 68 [31, 107] | 42 [14, 72] | 32 [12, 51] | 21 [6, 36] | 16 [3, 28] | 5.4 [0.9, 9.4] | 3.9 [−0.2, 7.5] |
| MODIS | −53 [−88, −16] | −37 [−62, −11] | −18 [−34, −3] | −29 [−39, −17] | −16 [−24, −8] | −4.9 [−7.9, −2.4] | −5.4 [−8.2, −3.2] |
| MODIS, scan in the fit | −18 [−76, 48] | 7 [−33, 52] | 16 [−10, 43] | 2 [−14, 19] | 3 [−11, 17] | −3.7 [−8.1, 0.4] | −4.7 [−8.8, −1.0] |
| MODIS − PACE, scan in the fit | −90 [−145, −25] | −39 [−81, 8] | −18 [−45, 10] | −20 [−38, −1] | −14 [−30, 3] | −9.4 [−15.3, −3.1] | −8.9 [−14.2, −3.3] |

- **An offset like PACE's is excluded at every band without the scan, and
  at 412, 531, 667 and 678 nm with it.**
- **The weak point is the scan.** Near and far of MODIS hardly occur at
  the same place in it: 159 and 4 in the first third, 0 and 217 in the
  last. Inside the middle third (11 and 128) the result is mixed: −30
  (−50, 26) at 412 nm, +25 (8, 46) at 443 nm.
- **No index is quoted,** since there is no offset.
- **Bins of Argo bbp(700):** only three bins have 20 matchups in each
  group. Near minus far of MODIS at 412 nm is −95, +197 and −110 there.
  That is the water, not an offset.

No new question.

#### 12. Stopped at the first check: the MODIS tables are not installed (2026-12-26)

The prompt says to stop here and tell you what an install needs. I
installed nothing. No shortcut was adapted and no `l2gen` was run.

**What is there:** `l2gen`, `modis_GEO` and `modis_L1B` of V2026.4. The
two MODIS programs start.

**What is missing:** `share/modis`, `share/modis/aqua` and `var/modis`.

**What an install needs:**

1. **The tables**, about 1.6 GB, in the tag already installed: bundle
   `modis` (0.72 GB) and bundle `modisa` (0.91 GB: 81 aerosol files, 18
   Rayleigh files, calibration). They go to `share/modis/` and
   `share/modis/aqua/`. (The prompt says `share/modisa`; the installer
   uses the other path.) `profx` can read them on NASA's server without a
   login. The command would be:

   `install_ocssw --tag V2026.4 -i $OCSSWROOT --modisa`

   I read this from the installer and did not run it. It changes the
   shared OCSSW tree that the PACE runs use, though it only adds MODIS
   folders as far as I can tell.
2. **The calibration tables** that change with time, by
   `update_luts aqua`, into `var/modis/`. I could not test that `profx`
   reaches their server; the preview stops because the folder does not
   exist.
3. **For the four cycles:** the L1A (about 210 MB each) and the
   geolocation (about 90 MB each). Both are in CMR (`MODISA_L1`,
   `MODISA_L1_GEO`), found for the one granule I tried. With the
   geolocation file, the attitude and orbit files are not needed.
4. **NASA's ancillary files** by name, as for PACE (`fetch_anc.sh`).
   `profx` could not reach that server before, and they came by another
   machine.

**Is it worth it?** For `f`, I think not: see entry 13. §10 of the
report already answers the question that `f` was for.

**Question for JXP:**

- E8. **Install the MODIS tables on `profx`?** I advise against it for
  now. If you want it, say so and I will run the command above, or run it
  yourself.
>A. No, do not bother with the MODIS tables (answered in chat, 2026-12-26)

#### 13. The MODIS pairs: offsets only, no `f` (2026-12-26)

`f` needs Lr of MODIS, and so the tables and the check of prompt 12.
Without them I computed no `f_443` and no `f_fit`. I did not use the OCI
tables in their place, since nothing would check the result. The rest of
the prompt is done.

**Offsets** (`modis_offset.py pairs`; `modis_pair_offsets.csv` has all
seven bands), near minus far:

| pair | days | MODIS 412 | 443 | 547 | PACE, same matchups, 412 | 443 | 547 |
|---|---|---|---|---|---|---|---|
| 1902692/44–39 | 26 | 321 | 193 | 42 | 96 | 50 | 11 |
| 4903847/3–6 | 3 | −332 | −314 | −136 | 44 | 32 | 24 |
| 4903847/5–6 | 1 | −86 | −121 | −62 | 75 | 72 | 39 |
| 4903847/18–6 | 12 | −121 | −156 | −48 | 8 | 13 | 39 |
| 4903847/26–6 | 20 | −591 | −463 | −134 | −64 | −22 | 47 |
| 6990528/115–118 | 30 | −298 | −209 | −51 | −29 | 14 | 9 |
| 6990686/9–23 | 14 | −206 | −199 | −58 | −91 | −42 | −18 |
| 6990686/30–44 | 14 | 315 | 176 | −8 | 182 | 86 | −7 |
| **median** | | **−164** | **−177** | **−54** | 26 | 23 | 17 |

- **No positive offset of MODIS,** but the eight pairs carry little
  weight. Four share the far cycle 4903847/6, where MODIS is unusually
  bright. Without them two are positive and two negative at 412 nm.
- **Control pairs** (two far cycles): 33 exist. Four were drawn, one for
  every two real pairs, but I quote all 33. They give 16 (−7, 57) at
  412 nm with a 1σ of 145.
- **That noise is as large as PACE's offset in a pair** (112–216 at
  442 nm). Even with the tables, eight pairs would not measure an `f` of
  MODIS.
- **PACE's `f` in the same floats** (`f_table.csv`, its own pairs):
  median 2.3 % in 4903847 (8 pairs), 1.6 % in 6990686 (8 pairs), −1.8 %
  in 6990528 (1 pair); none for 1902692. There is no MODIS `f` to set
  beside it.

**The report** has two new sections, §10 (MODIS near its own
backscatter) and §11 (the pairs). The summary and "What is not
established" (now §12) are revised. The summary now says that the
evidence speaks against a fault shared by the two sensors.

## Logs

### 2026-12-26 (Context read, questions M1–M15 asked, Prep prompt 1)

Model: Fable 5.2. Run on the laptop. Details are in Q&A/Prep entry 1.

- **Read:** `atmospheric_corrections_report.md`,
  `additive_offset_report.md`, `red_scan_report.md`, Q&A/Prep of
  `atmospheric_corrections.md`, the decisions and last logs of
  `f_estimates.md`, and `pab/matchup/modis_matchup.md`.
- **Run:** only counts by date from
  `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv`. No download, no
  code change.
- **Learned:**
  - `pab/modis/` does not exist in this repo; the MODIS reader has to
    be written or brought in.
  - The sample runs from 6 March 2024 to 1 August 2026. The first year
    holds 954 matchups (216 near), the first two years 2,175 (472 near).
  - `time_start` in the cached table has mixed formats; parse it with
    `format='mixed'`, or a quarter of the rows become NaT.
  - PACE's `back` does not apply to the MODIS pixel; MODIS needs its
    own geometry.
- **Open:** M1–M15.

### 2026-12-26 (Answers M1–M15 read, MODIS status looked up, questions M16–M27 asked, Prep prompt 2)

Model: Fable 5.2. Run on the laptop. Details are in Q&A/Prep entry 2.

- **Changed in the doc:** the two carried-over Context lines (the
  machine, and the open point this doc takes up). No prompt written.
- **Looked up:** NASA's notices on MODIS ocean color. The pages
  refused a direct fetch, so the content is from search summaries.
- **Run:** one MODIS L2 file opened over https; a CMR search for
  `MODISA_L2_OC` over a random 120 matchups before March 2026. Scratch
  script only, nothing added to the repo, no write to `pab.db`.
- **Learned:**
  - NASA states the MODIS ocean color products are degraded from early
    2023, so the whole PACE period is affected. Three recalibrations
    followed; the files served now are R2022.0.3.
  - The MODIS L2 file has ten Rrs bands, no Rrs uncertainty and no
    viewing angles.
  - MODIS is processed with `aer_opt = −17` and `glint_opt = 1`; PACE
    with −18 and 3.
  - 70 % of the sampled matchups have an Aqua granule within 3 h of the
    float, before clouds: 79 % in 2024, 67 % in 2025, 43 % in early
    2026. Aqua now passes about 2 h after PACE.
- **Open:** M16–M27.

### 2026-12-26 (Answers M16–M27 read, questions M28–M39 asked, Prep prompt 3)

Model: Fable 5.2. Run on the laptop. Details are in Q&A/Prep entry 3.

- **Read:** the answers to M16–M27; `talks/AWOC2026/fig_rrs_bbp.py` and
  its prompt doc, to see what the 650 nm figure of the talk shows (a
  Hydrolight figure, not a PACE comparison).
- **Run:** nothing. No prompt written, no code change.
- **Learned:**
  - The main result is now the absolute PACE − MODIS level; the MODIS
    near-against-far comparison and the MODIS `f` are secondary.
  - With the land bands dropped, seven bands remain, with a gap from
    547 to 667 nm and no band inside PACE's red continuum.
  - The MODIS pixel may be 4 h from the float; PACE stays at 3 h.
- **Open:** M28–M39.

### 2026-12-26 (Answers M28–M39 read, Decisions and thirteen prompts written, Prep prompt 4)

Model: Fable 5.2. Run on the laptop. Details are in Q&A/Prep entry 4.

- **Changed in the doc:** a Decisions section in Context; prompts 1–13
  under Prompts/Execution (1–10 the main part, 11–13 the secondary
  part); an empty Q&A/Execution section.
- **Read:** the answers to M28–M39; the prompts of `f_estimates.md`
  for their form; the headers of `f_shortcut.py`, `f_pairs.py`,
  `f_table.py` and `fig_atmcorr.py` for what can be reused.
- **Run:** nothing. No code change.
- **Learned:**
  - The water cancels in PACE − MODIS at one matchup, so
    D(near) − D(far) can be set directly against PACE's own offset.
  - The lazy pixel read and the flag-bit check already exist for PACE
    in `fig_atmcorr.py`; the pair limits are in `f_pairs.py`.
- **Open:** C1–C6 of Q&A/Prep entry 4; whether `profx` has the MODIS
  tables of OCSSW.

### 2026-12-26 (Setup checked on profx, Aqua granules found by CMR, Execution prompt 1)

Models: Fable 5.2 checked the setup and the results; an Opus agent wrote
and ran the code. Run on `profx`. Details are in Q&A/Execution entry 1.

- **Written:** `papers/bbp/Analysis/py/modis_match.py` (`search`,
  `report`); `modis_granules.csv` and `modis_cmr_cache.jsonl` under
  `$PAB_DATA_DIR/scrutinize/modis_compare/`.
- **Run:** a CMR search for `MODISA_L2_OC` at each of the 2,175
  matchups, to ±6 h of the float. No data file read, no write to
  `pab.db`.
- **Learned:**
  - The setup on `profx` is complete; only `$OCSSWROOT` is not set.
  - 1,908 matchups (88 %) have an Aqua granule within 4 h of the float,
    and 1,528 (70 %) within 3 h. Of the 1,908, 407 are near and 432 at
    `back` > 50°. The yield is the same in the three `back` groups.
  - The full sample agrees with the 120-matchup sample.
  - CMR lists each `MODISA_L2_OC` file twice (two productions); keep
    the later record.
  - CMR does not give the processing version; NRT is a separate
    collection.
  - Aqua passes 1.1 h after PACE in 2024 and 2.0 h after in early 2026.
- **Open:** C1–C6 of Q&A/Prep entry 4, unanswered; the yield after
  clouds and flags (prompt 2).

### 2026-12-26 (Pilot read of 40 MODIS matchups, Execution prompt 2)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 2.

- **Read:** the answer to C1–C6 of Q&A/Prep entry 4 (all six stand).
- **Changed:** `modis_match.py` now reads the MODIS pixel of a matchup
  (`pilot`; cache `modis_pixels_pilot.csv`, log `pilot.log`). No write
  to `pab.db`.
- **Run:** 40 matchups, five processes, 78 s, no failed read.
- **Learned:**
  - 15 of 40 give a pixel; 24 are lost to flags (clouds first, then
    HILT and glint) and one to the 4 h limit on the scan line.
  - Expected from the full run: about 700 matchups, about 155 ± 35 near,
    in about one hour.
  - The files are R2022.0.3; their flag bits agree with `pab.pace.flags`.
  - PRODFAIL on MODIS means a missing `pic` here, not a bad Rrs.
    Negative blue Rrs can pass the standard mask.
  - Six matchups of floats 2903938 and 4903828 have a float position in
    `profiles` that differs from the one they were matched with.
- **Open:** E1 (start the full run) and E2 (2903938 / 55).

### 2026-12-26 (Full MODIS extraction, Execution prompt 3)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 3.

- **Read:** the answers to E1 (start) and E2 (leave out 2903938 / 55).
- **Changed:** `modis_match.py` has `pixels` and `pixels-report`, and a
  status file beside each cache. No write to `pab.db`.
- **Run:** 1,953 matchups in 54 min, five processes, no failed read.
  Written: `modis_pixels_v2.1.csv`.
- **Learned:**
  - 834 matchups have a MODIS pixel: 177 near, 470 between, 187 far.
    The fraction kept (38 %) does not depend on PACE's `back`.
  - By year: 354 in 2024, 433 in 2025, 47 in early 2026.
  - Only 8 floats have at least 3 near and 3 far.
  - MODGLINT is set on 23 % and PRODWARN on 3 % of the pixels kept.
    HIPOL is on 31 % of the far and 15 % of the near.
  - 37 matchups have a negative Rrs in at least one ocean band.
- **Open:** E3 (HIPOL in prompt 7).

### 2026-12-26 (MODIS viewing angles, Execution prompt 4)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 4.

- **Read:** the answer to E3; HIPOL added to the text of prompt 7.
- **Changed:** new `papers/bbp/Analysis/py/modis_geom.py`;
  `modis_match.py` knows the six angle columns. Added to
  `modis_pixels_v2.1.csv`; `figs/fig_modis_geom.png` drawn. No write to
  `pab.db`.
- **Run:** ten `MYD03` version 7 files downloaded, compared and deleted.
- **Learned:**
  - `back` computed without an orbit file agrees with NASA within 0.16°.
  - For MODIS, 170 matchups are near and 349 far.
  - 30 % of the PACE-near matchups are near for MODIS as well, so an
    offset of MODIS would hide part of PACE's in the difference.
  - Aqua flies at about 696 km now, below its nominal 705 km. The height
    has to be fitted, not assumed.
  - OCSSW on `profx` is at `$OS_COLOR/ocssw`, with `l2gen` and the MODIS
    programs but without the MODIS tables (`share/modis`, `modisa`).
- **Open:** E4 (a fit on both angles in prompt 6); the MODIS tables of
  OCSSW before prompt 12.

### 2026-12-26 (PACE at the MODIS bands, comparison table, Execution prompt 5)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 5.

- **Read:** the answer to E4 (the fit on both angles goes into prompt 6).
- **Changed:** new `papers/bbp/Analysis/py/modis_compare.py`. Written:
  `modis_compare_v2.1.csv` and `rsr/`. No write to `pab.db`, no change
  to the OCSSW install.
- **Learned:**
  - The OCSSW server gives single files without a login, at
    `manifest/tags/<tag>/<bundle>/<file>`. The tag of each file is in
    the manifest of the bundle. This is a way to get the MODIS tables
    for prompt 12.
  - All ten bands lie inside our PACE spectra once the response is cut
    at 1 % of its peak, 412 nm included.
  - Over all matchups and geometries, PACE − MODIS is between −2 and
    11 × 10⁻⁵ sr⁻¹ in the median at 412–547 nm, and 2.6 and −0.6 at 667
    and 678 nm.
  - The band average differs from the nearest channel by up to 1.7 % at
    the ocean bands.
- **Open:** nothing new.

### 2026-12-26 (PACE − MODIS against PACE's back, Execution prompt 6)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 6.

- **Read:** no new answer was due; E4 (the fit on both angles) is done.
- **Changed:** `modis_compare.py` has `back`. Written:
  `figs/fig_modis_back.png`, and `back_report.txt` beside the cached
  table. No write to `pab.db`.
- **Learned:**
  - ΔD = 81, 55, 36, 24 and 18 × 10⁻⁵ sr⁻¹ at 412, 443, 488, 531 and
    547 nm: MODIS does not see the full offset of PACE.
  - Far from backscatter PACE and MODIS agree within 4 %.
  - The fraction MODIS shares is about 25–40 % at equal chlorophyll and
    bbp, with a 95 % range that holds zero.
  - PACE's pooled offset is inflated by the water: the near group has
    less chlorophyll. ΔD is not.
  - With MODIS `back` > 40°, ΔD falls to about half or less. D depends
    on the pixel in the MODIS scan by as much as ΔD.
- **Open:** E5 (the MODIS scan in prompt 7).

### 2026-12-26 (What PACE − MODIS depends on, Execution prompt 7)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 7.

- **Read:** the answer to E5 (the MODIS scan is tested, and D corrected
  for it).
- **Changed:** new `papers/bbp/Analysis/py/modis_depend.py`. Written:
  `figs/fig_modis_date.png`, `figs/fig_modis_depend.png`, and
  `depend_report.txt` beside the cached table. No write to `pab.db`.
- **Learned:**
  - Corrected for the MODIS scan, ΔD is 72, 49, 33, 23 and
    20 × 10⁻⁵ sr⁻¹ at 412–547 nm, close to the 81, 55, 36, 24 and 18 of
    prompt 6. A separate level per quarter changes nothing.
  - ΔD agrees between 2024 and 2025. It grows by about 30 % without the
    matchups with MODGLINT, PRODWARN or HIPOL.
  - The far level moves by as much as ΔD between quarters, not between
    years, and shows no steady trend.
  - ΔD is smaller where MODIS `back` is above 38°. The scan correction
    does not remove this, and the cause is not known.
  - Neither a flat nor a proportional model in bbp is excluded.
- **Open:** the dependence of ΔD on the MODIS geometry; see the aerosol
  products in prompt 9.

### 2026-12-26 (The red, 667 and 678 nm, Execution prompt 8)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 8.

- **Changed:** new `papers/bbp/Analysis/py/modis_red.py`. The helpers of
  `modis_depend.py` now take the bands as an argument; its report comes
  out identical. Written: `figs/fig_modis_red.png`, and `red_report.txt`
  beside the cached table. No write to `pab.db`.
- **Checks:** ΔD recomputed from the table without the modules, the same;
  a label shuffle gives p = 0.006 (667 nm) and 0.02 (678 nm).
- **Learned:**
  - One matchup has a 1σ of 10.3 and 8.5 × 10⁻⁵ sr⁻¹, about twice the
    offset. A 3σ detection of an offset of 4 needs 189 and 127 matchups
    per group; we have 177 and 187.
  - ΔD is 4.0 and 3.1, against PACE's offset of 4.7 at both: case 1 on
    the pooled sample. A part seen by MODIS is not excluded.
  - PACE is not higher than MODIS at every geometry: far from
    backscatter the ratio is 1.03 at 667 nm and 0.92 at 678 nm.
  - `nflh` is the same near and far.
- **Open:** ΔD is not seen where MODIS `back` is above 40°, as in the
  blue.

### 2026-12-26 (The aerosol products, Execution prompt 9)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 9.

- **Changed:** new `papers/bbp/Analysis/py/modis_aerosol.py`. Written:
  `figs/fig_modis_aerosol.png`, and `aerosol_report.txt` beside the
  cached table. No write to `pab.db`. Two granules were opened remotely
  for their metadata.
- **Checks:** the four products in the table equal the two source caches;
  the pooled near minus far and ρ recomputed outside the module agree.
- **Learned:**
  - Both exponents are defined over 443 to 865 nm. The sensors use the
    same 80 model names but choose among them differently (`aer_opt` −18
    for PACE, −17 for MODIS).
  - Within floats PACE's exponent rises by 0.34 toward its backscatter;
    MODIS's at the same matchups by 0.10 (−0.15, 0.16).
  - MODIS's exponent rises by 0.90 toward its own backscatter, where
    PACE's does not change.
  - D(443) goes with the difference of the exponents (partial ρ −0.22)
    and not with that of τ(865) (+0.02).
  - ΔD stays at equal aerosol, and with the aerosol in the fit. The
    aerosol does not explain the dependence on the MODIS geometry.
- **Open:** E6, a run of PACE with `aer_opt = −17`.

### 2026-12-26 (The report, the pair count, and PACE with `aer_opt = −17`, Execution prompt 10)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entry 10.

- **Read:** the answer to E6 (run PACE with MODIS's aerosol option on the
  six pairs).
- **Changed:** new `papers/bbp/Analysis/modis_compare_report.md`,
  `py/modis_aeropt.py` and `py/modis_pairs.py`. Written beside the cached
  table: `modis_pairs.csv`, `modis_pairs_report.txt`,
  `aeropt_report.txt`, `aeropt.log`. 14 `l2gen` runs in
  `scrutinize/<wmo>_<cycle>/runs/sw_aer17/` (12) and `sw_aer18/` (2). No
  write to `pab.db`.
- **Checks:** the −18 repeats equal the baseline to the last digit; the
  pair count is the same by brute force.
- **Learned:**
  - With `aer_opt = −17` PACE keeps 84–100 % of the offset at 442 nm in
    the four pairs that have one.
  - 8 MODIS pairs from 4 floats, below 15: the secondary part stops.
  - ΔD alone does not show that the fault is in OCI, because MODIS is
    mostly not near its own backscatter when PACE is.
- **Open:** E7, the per-float part of prompt 11 without the pairs.

### 2026-12-26 (MODIS near its own backscatter; the MODIS pairs without `f`, Execution prompts 11–13)

Model: Opus 5.6. Run on `profx`. Details are in Q&A/Execution entries
11, 12 and 13.

- **Read:** the answer to E7 (yes).
- **Changed:** new `papers/bbp/Analysis/py/modis_offset.py`;
  `modis_compare_report.md` has new §10 and §11 and a revised summary.
  Written: `figs/fig_modis_offset.png`, and beside the cached table
  `offset_report.txt`, `pair_offsets_report.txt` and
  `modis_pair_offsets.csv`. No write to `pab.db`. Nothing installed.
- **Prompt 11, learned:**
  - Within floats MODIS rises in the blue near its own backscatter, but
    PACE at the same matchups rises too: it is the water.
  - In one fit on both angles PACE is high near its backscatter (68 at
    412 nm) and MODIS is not (−53, or −18 [−76, 48] with the scan in the
    fit). This speaks against a shared fault.
  - `back` and the place in the scan can hardly be separated for MODIS.
- **Prompt 12:** stopped at its first check. `share/modis` and
  `share/modis/aqua` (1.6 GB) are not installed; entry 12 lists the needs.
- **Prompt 13:** offsets of the 8 pairs and 33 control pairs. No `f`,
  since prompt 12 stopped. The noise of a pair (145 at 412 nm) is as
  large as PACE's offset.
- **Closed:** E8, the MODIS tables are not installed (JXP). Prompt 12 and
  the `f` of prompt 13 are dropped.
