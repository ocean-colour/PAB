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

### Execution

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
