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

The analysis may run on the laptop, on the CA workstation or on Nautilus,
depending on the data and compute needed (see Q&A/Prep F4).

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
call for it, and write the prompts as a series of short prompts under
"Prompts/f estimates". I will then execute them one by one.
Use Fable. Log your work.

### f estimates

No prompts yet. A draft plan, to be turned into prompts after Q&A/Prep:

1. Build the list of pairs and control pairs (F1, F2, F7).
2. Check the setup of the machine that will run `l2gen`, and run a
   pilot of about ten pairs end to end (F4, F5).
3. Run the rest in batches, with every baseline checked against the
   NASA L2.
4. Make the table of `f` and its uncertainty, with the control pairs
   (F3, F6).
5. Figures: `f` against `back`, θ_s, scene and date (F8).
6. Report (F10).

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
>A.
- F2. **How strict should a pair be?** Prompt 14 used Argo bbp(700)
  within 10–20 %, chlorophyll within about 25 %, and as few days apart
  as possible. Should I keep those limits, and should the far cycle be
  at `back` > 50° only (the clean reference) or > 40°? I would keep
  them, take > 50°, and say how many pairs each limit removes.
>A.
- F3. **Which wavelengths?** `f` is defined at 442 nm, where one pair's
  noise is about 1.1 % in `f`. A fit of one percentage of Lr to the
  offset over all gas-free bands from 413 to 586 nm would be less noisy,
  and its residual would say whether the offset has the shape of Lr.
  Should the table carry both, and also the Lr check at 555, 620 and
  672 nm (one more 10 s run per pair)?
>A.
- F4. **Where does it run?** The cost is the L1B download (1.7–1.9 GB
  per cycle), not the compute.
  - **Workstation:** OCSSW V2026.4 is installed and reproduced the NASA
    L2 exactly. I would run there.
  - **Laptop:** works, with 939 GB free today. Fine for a pilot.
  - **Nautilus:** no image holds OCSSW. Building one is possible but
    only pays off for many hundreds of cycles.

  Which machine, and how much disk may the L1B files take there?
>A.
- F5. **Keep the L1B files?** I would delete each L1B file after its
  baseline, budget and Lr check have passed, and keep the par files, the
  NASA L2 and our outputs (about 0.4–0.6 GB per cycle). A later switch
  on that cycle would need the download again. Is that acceptable?
>A.
- F6. **Control pairs for the noise.** To know how much of the spread of
  `f` is noise, I would run far–far pairs of one float (both cycles at
  `back` > 50°, same limits on bbp and chlorophyll). Their `f` should
  scatter around zero. I suggest one control pair for every two or three
  real pairs. Agreed?
>A.
- F7. **How many, and how chosen?** The eight pairs were picked for a
  large R. For an unbiased sample I would take every pair that passes
  the limits, without looking at R or at the offset. If that is more
  than about 100 pairs, I would draw a random 100 and say how. Is 100
  the right order, or do you want all of them?
>A.
- F8. **What should `f` be compared with?** My list: `back`, θ_s, θ_v,
  the scan pixel `iy`, the air mass, the date (for a drift in
  calibration), latitude and region, `aot_865`, `angstrom`, the ABSAER
  flag, the humidity at 925 hPa, wind speed, surface pressure, ozone,
  cloud fraction in the 101 × 101 box, and the same quantities of the
  far cycle. Anything to add or drop?
>A.
- F9. **A shortcut without `l2gen`.** The offset is already in the NASA
  L2. Only Lr in Rrs units needs `l2gen`. Lr depends on the geometry,
  the pressure and the wind, so it could be computed from the OCSSW
  Rayleigh tables in Python, with no L1B file. That would give an
  approximate `f` for every pair in minutes. I do not know how close it
  would come; the 16 cycles already run would test it. Should a prompt
  try this first, or should every `f` come from an `l2gen` budget run?
>A.
- F10. **Report and models.** Should the results go into a new report,
  `papers/bbp/Analysis/f_estimates_report.md`, or into a new section of
  `atmospheric_corrections_report.md`? And which model should run the
  prompts: Opus 5.5, as for prompts 13–15 there, or Fable?
>A.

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
