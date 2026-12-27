# Consider clouds affecting the PACE Rrs

## Goals

This prompt doc will be used to consider whether clouds are affecting the PACE Rrs.
There have been hits of this in the other analyses, but nothing definitive.

## Context

- `Oceanography/python/bing` holds the Bayesian fitting code for IOP retrievals
- `Oceanography/python/retrieve-or-bust` holds the radiative transfer model code

We have fitted the PACE observations with BING using the ZTT RT model in
retrieve-or-bust.

Outputs for the analysis are in `$PAB_DATA_DIR/v2`

Every prompt of "Prompts/Analysis" is run on the CA workstation,
`profx` (Q&A/Prep K10).

Reports, to read before starting. All are in `papers/bbp/Analysis/`:

- `atmospheric_corrections_report.md`: the `l2gen` runs on eight pairs.
  §8 has the offsets, §9 the budget and the conversion to Rrs units, §11
  the visible-only Rayleigh check, §12 the table of `f`, §15 the open
  points. This doc bears on open point 1 there (which cycle carries
  the error) and on hypothesis §14 (what the two sensors share).
- `additive_offset_report.md`: the measurement of the offset over the
  whole sample, and its dependence on `back`.
- `red_scan_report.md`: the scan dependence of the bbp ratio.
- `f_estimates_report.md`: `f` for 99 pairs and 41 control pairs, and
  what it follows. §6 has the cloud lead, §7 the shape of the offset,
  §10 the open points (5: the excess scatter; 6: the cloud lead).

Prompt docs that produced them, in `papers/bbp/prompts/`:

- `atmospheric_corrections.md`: Q&A/l2gen entries 3 (the budget), 8 (the
  switches), 10 and 11 (the pair searches, and the workstation runs).
  The section "l2gen on the CA workstation" lists what the workstation
  needs.
- `additive_offset.md` and `scan_angle.md`.
- `f_estimates.md`
- `bbp_fits_600nm.md` : Performing fits without the data at >600nm (not finished yet)

### Definitions

These follow `atmospheric_corrections.md`. Only the ones this doc adds or
uses most are repeated.

- `back`: angle between the pixel-to-sensor and pixel-to-sun directions;
  `back` = 0 is exact backscatter.
- **Near** and **far**: `back` < 20° and `back` > 50°.
- **Pair**: two matchups of one float, a near cycle and a far cycle, with
  nearly the same Argo bbp(700).
- **Offset** of a pair: Rrs(near) − Rrs(far), in sr⁻¹.
- **`f`**: 100 × offset(442 nm) / Lr(442 nm) of the near cycle, with the
  Rayleigh radiance Lr in Rrs units (`f_estimates_report.md` §1).
- **Control pair**: two far cycles of one float (both at `back` > 50°),
  within the same limits as a real pair.
- R: PACE bbp(700) / Argo bbp(700).
- **`CLDICE`**, **`STRAYLIGHT`**: bits of the L2 `l2_flags`. Both are in
  the standard mask, so no pixel of the Matchup Sample carries them.

### Decisions (Q&A/Prep entry 1)

- **The main goal** is whether Rrs, R, or the difference PACE − Argo
  bbp(700) of a single matchup changes with cloud. Cloud is measured
  near the matchup and, as a coarse check, over the granule (K1).
- **Cloud measures** (K2, K3):
  - from the L2 `CLDICE` flag, for every matchup: the distance to the
    nearest `CLDICE` pixel; the `CLDICE` fraction within 5, 10, 25 and
    50 pixels; whether the nearest cloud lies along the scan or along
    the track, and on the sun side or not;
  - from the L1B file, for the 222 cycles of the `f` pairs: the
    reflectance around the pixel and the 1378 nm band. Every matchup
    may follow later.
- **Mechanisms** (K4): tell adjacency from thin cloud. Stray light,
  shadow and humid aerosol are set aside.
- **Measured quantities** (K5): pair differences and R.
- **Controls** (K6): pairs of one float; Argo bbp and chlorophyll
  against the cloud difference should show nothing.
- **No `l2gen` runs** in the first prompts (K7).
- **L1B panels** for the extreme pairs (K8).
- **Use of the result** is open. A cut on cloud for the Matchup Sample
  and a statement in the paper are the most likely (K9).
- **Where and who** (K10): everything runs on `profx`. The report is
  `papers/bbp/Analysis/clouds_report.md`. Fable writes the prompts and
  Opus 5.5 runs them.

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

1. Read the context.  Then ask me a series of prompts discussing 
the goals of this doc.
Use Fable.  Log your work.

2.  I have read your comments and answered your first round of questions.
Read those and continue the conversation.
Do not write any prompts yet.
Use Fable.  Log your work.

3.  I have read your comments and answered your next round of questions.
Read those and continue the conversation.
Do not write any prompts yet.
Use Fable.  Log your work.

### Analysis

## Q&A

### Prep

#### 1. Questions before the first prompts (2026-12-26)

I read the four reports and the cloud passages of the prompt docs
(`scrutinize.md`, `build_l1b_galleries.md`, `f_estimates.md`). Nothing
was run. Where I have a preference I give it.

**What we have on clouds so far.**

| source | finding | limit |
|---|---|---|
| `scrutinize.md`, Find examples 1 | Granule cloud cover does not separate the bias: median R is 1.33 below 50 % cloud and 1.34 overall | the granule is a blunt measure (C1 there) |
| `scrutinize.md`, 5906209/224 | The pixel sits in a clear lane; unsaturated cloud (ρt ≈ 0.3) is within 5 pixels | one case |
| `build_l1b_galleries.md` | Of 12 matchups, 4 have cloud within ~10 km, 4 within 50 km, 4 none. The PACE > Argo set had lower granule cloud (64 % against 74 %) | by eye; you declined a tally: "We don't have a way to reliably identify clouds" |
| `atmospheric_corrections_report.md` §6, §14, §15 | "Thin cloud and adjacency" is listed as not tested. Open point 2: what differs between 33–32 and 44–43 | – |
| `f_estimates_report.md` §6 | The cycle with more CLDICE in its 101 × 101 box has the higher Rrs(442): ρ = +0.29 over 140 pairs (p = 0.0005), +0.46 in the control pairs | post hoc, 1 of 20 extra tests; 222 cycles |
| `f_estimates_report.md` §6, §8 | Adjusted for cloud, the median `f` stays (+1.46 against +1.39). White light is excluded as the only cause of the mean offset (p = 10⁻⁸) | the mean offset, not the scatter |

So cloud is not a likely cause of the mean near-backscatter offset. It
is a candidate for the scatter that the Rrs uncertainties do not explain
(two thirds of the variance, in real and control pairs alike), and
perhaps for part of the overall PACE > Argo excess.

**Questions.**

- K1. **Which question is this doc about?** Three are possible:
  - **(a) The scatter.** Does cloud near the pixel explain the excess
    scatter of pair offsets (`f_estimates_report.md` open points 5
    and 6)?
  - **(b) The whole sample.** Does Rrs, or R, of a single matchup rise
    with cloud near the pixel, at any `back`?
  - **(c) The near-backscatter offset.** Is cloud its cause after all?

  I would make (b) the main goal and (a) its first test, and take (c)
  only as a check that the offset survives a cut on cloud. Do you agree?
>A. (b) is the main goal.  I would also like to explore how the offset between bpp from PACE vs. Argo changes with clouds.  Either at the granule level (unlikely to be an issue)
or local to the matchup
- K2. **What counts as "cloud"?** You said in `build_l1b_galleries.md`
  that we cannot identify clouds reliably. The choices I see:
  - **(i) The L2 `CLDICE` flag** around the pixel. It is a threshold on
    the 865 nm reflectance. A remote read of the flag box takes 2 s, so
    all 2,730 matchups take about 1.5 h. It misses thin cloud.
  - **(ii) The L1B reflectance around the pixel** (for example at
    865 nm): a continuous measure of brightness, with no threshold. It
    needs the L1B file (1.7–1.9 GB) or ranged remote reads.
  - **(iii) The 1378 nm band of OCI** for thin cirrus. Also L1B.
  - **(iv) NASA's L2 cloud mask product**, if it exists for every
    granule. I have not checked.

  I would start with (i) for every matchup and test (ii) and (iii) on
  the 222 cycles of the `f` pairs. Is `CLDICE` good enough as a start?
>A. Ok, let's do (i) for every matchup and (ii) and (iii) on the 222 cycles of the `f` pairs.  We may then examine the L1B reflectance for every matchup.
- K3. **At what distance?** The standard mask already drops `CLDICE`
  and `STRAYLIGHT` pixels, so every pixel of the sample is some pixels
  away from flagged cloud. The 101 × 101 box of the `f` work is about
  100 km wide. I would replace the one fraction by:
  - the distance to the nearest `CLDICE` pixel;
  - the `CLDICE` fraction within 5, 10, 25 and 50 pixels;
  - whether the nearest cloud lies along the scan or along the track,
    and on the sun side or not (for shadow).

  Is that the right set, or do you want fewer?
>A. That is a good set
- K4. **Which mechanism do we want to tell apart?** Each predicts
  something different:

  | mechanism | sign | spectrum | range |
  |---|---|---|---|
  | stray light in the instrument | + | follows the cloud spectrum and the detector; may differ beyond 600 nm | a few pixels, along the scan |
  | adjacency (cloud light scattered into the view by air) | + | steep, like Rayleigh; near zero in the near infrared | tens of km |
  | thin or sub-pixel cloud at the pixel | + at the top of the atmosphere; partly removed as aerosol | white | the pixel |
  | cloud shadow | − | – | sun side only |
  | humid aerosol near cloud | either | through the aerosol models | km |

  Adjacency is the one I find interesting. From memory of the 3D
  radiative transfer literature (not checked), its light is blue and
  nearly absent at 865 nm, so the aerosol step would not remove it. That
  is an additive term with a steep spectrum that does not grow with the
  aerosol, as `f_estimates_report.md` §7 found for the offset. It does
  not explain a dependence on `back`. Should the doc try to separate
  these, or only measure whether Rrs follows cloud at all?
>A. Let us try to examine and distinguish `adjacency` and `thin` clouds.
We can ignore the other mechanisms for now.
- K5. **What is the measured quantity?** The sample has no reference
  Rrs. Options:
  - **Pair differences**, as in `f_estimates.md`: the difference of
    Rrs(λ) against the difference of the cloud measure. To be a check
    "on other data" it must use new pairs. I would build pairs of one
    float with matched Argo bbp and chlorophyll and nearly the same
    `back` (within 10°), at any `back`, and leave out the 222 cycles
    already used.
  - **R** = PACE/Argo bbp(700) of single matchups, in bins of `back` and
    Argo bbp.
  - **The red-continuum Rrs at fixed Argo bbp**, as in
    `additive_offset_report.md`.

  I would do the pairs first, since each float is its own reference,
  then R. Do you agree, and are the limits of F2 and F11 (bbp within
  20 %, chlorophyll within 25 %, at most 30 days) the ones to keep? The
  report found that the limit on days does not reduce the noise.
>A. We want to consider Pair difference and `R`
- K6. **Confounds.** Cloud goes with region, season, humidity, wind and
  θ_s, and a cloudy scene may also mean the float's water changed
  (storms). Pairs of one float remove region. I would also test
  whether Argo bbp and chlorophyll differ with the cloud difference, as
  a control that should show nothing. Anything else you want held
  fixed?
>A. That looks sufficient
- K7. **Are `l2gen` runs in scope?** The Context and Code sections are
  those of the `l2gen` docs, and Definitions repeats `f` and the Lr
  check. I see no `l2gen` switch that removes a cloud. The budget could
  show where cloud light goes (into La or into Rrs) for a few cycles
  with cloud close by. I would leave `l2gen` out of the first prompts
  and trim Definitions to what we use. Agreed?
>A.  That is fine
- K8. **Images.** Should a prompt make L1B panels, as in
  `build_l1b_galleries.md`, for the extreme pairs? I mean 6990686/24–20
  (`f` = +9.9 %), the control 1902370/1–17 (−7.9 %), and 3902641/33–32
  against 44–43 (open point 2). It is cheap for a dozen cycles and
  would show whether `CLDICE` sees what the eye sees.
>A. Yes, let us make L1B panels for the extreme pairs.
- K9. **What do we do with the answer?** If Rrs follows cloud, is the
  aim (a) a cut on cloud distance for the Matchup Sample of the paper,
  (b) a statement in the paper that it was tested, or (c) a correction?
  I would aim at (a) and (b), and I would state before the test what
  size of effect matters: for example a change of the median R by more
  than 10 % between the clearest and cloudiest thirds.
>A.  How we use this information is TBD.  But (a) and (b) are the most likely
- K10. **Where it runs, the report, and the model.**
  - The doc says the execution prompts run on `profx` and cites
    "Q&A/Prep M10", which is not in this doc. I am on the laptop now.
    The caches of the `f` work (`$PAB_DATA_DIR/scrutinize/f_estimates/`,
    with `f_clouds.csv` and `f_table.csv`) are on `profx` only. So
    `profx` for everything?
  - A new report `papers/bbp/Analysis/clouds_report.md`?
  - Fable writes the prompts and Opus 5.5 runs them, as in
    `f_estimates.md`?
>A.  Yes, plan on all of those.  We will run on `profx`
 
**Three points in the doc to correct.** I have not changed them.

- Context lists the report `f_estimates.md`. The file is
  `f_estimates_report.md`.
- Definitions has far at `back` > 40°. The `f` work used > 50°
  (decision F2). The control pairs are defined with > 50° in the same
  list.
- "Prompts/Execution" and "Q&A/Prep M10" do not exist here.

>A. Correct these

#### 2. Answers read; follow-up questions (2026-12-26)

I read the answers to K1–K10. I made the three corrections, trimmed
Definitions (K7) and added the section "Decisions" to Context. No
prompts are written. Two counts were made on the laptop from the cached
table of 2,730 matchups, to size the questions below. They wrote no
file.

**Count 1: pairs of one float at nearly the same `back`.** Limits as in
`f_estimates.md`: Argo bbp(700) within 20 %, chlorophyll within 25 %.
The cycles of the 140 `f` pairs are left out. One pair is kept for each
earlier cycle, with the later cycle closest in time.

| days apart | `back` within | pairs | floats | mean `back` < 20° / 20–40° / > 40° |
|---|---|---|---|---|
| ≤ 30 | 5° | 119 | 42 | 10 / 91 / 18 |
| ≤ 30 | 10° | 199 | 51 | 27 / 141 / 31 |
| any | 5° | 290 | 94 | 34 / 200 / 56 |
| any | 10° | 453 | 128 | 70 / 286 / 97 |

**Count 2: granule cloud cover against R** (2,730 matchups; thirds of
cloud cover: 17–54, 54–69 and 69–98 %). Medians, with nothing held
fixed but the group of `back`:

| `back` | n (low/mid/high) | R (low/mid/high) | PACE − Argo bbp(700), 10⁻⁴ m⁻¹ (low/mid/high) |
|---|---|---|---|
| < 20° | 229/213/148 | 1.86/1.65/1.49 | 5.4/4.4/4.9 |
| 20–40° | 378/405/329 | 1.35/1.37/1.29 | 2.2/2.7/3.0 |
| > 40° | 303/292/433 | 0.99/1.10/1.07 | −0.1/0.7/0.8 |

- These are rough. Argo bbp, region and season are not held fixed, and
  no error is given.
- R and the difference do not move together near backscatter. Far from
  it the difference rises by about 0.9 × 10⁻⁴ m⁻¹ from the clearest to
  the cloudiest third. That is small against the 5 × 10⁻⁴ m⁻¹ of the
  near-backscatter offset, but it is not nothing.
- So the granule level is worth one proper figure, and the choice
  between R and the difference matters (K11).

**Questions.**

- K11. **R, the difference, or both?** You wrote "the offset between
  bbp from PACE vs. Argo". `additive_offset_report.md` found the excess
  to be additive: R ≈ 1 + Δbb/bbp. R then depends on the Argo bbp of
  the sample, and a cloudy region with other water would move R with no
  effect of cloud. I would take Δbb = PACE − Argo bbp(700) as the main
  quantity for single matchups, and give R next to it in bins of Argo
  bbp. Both in three groups of `back` (< 20°, 20–40°, > 40°). Agreed?
>A.  Yes, that is good
- K12. **The pairs.** You agreed to pair differences but did not say
  which pairs. Three sets are possible:
  - **(a) The 140 `f` pairs again**, with the new cloud measures. This
    is not new data. It shows which measure carries the lead of
    `f_estimates_report.md` §6.
  - **(b) New pairs at nearly the same `back`** (count 1). No cycle of
    the 140 pairs is in them, so they are the check "on other data".
  - **(c) Both.**

  I would do (c), and for (b) take `back` within 10° and at most 30
  days: 199 pairs of 51 floats. Dropping the limit on days gives 453
  pairs of 128 floats and a wider spread of regions, at the risk that
  the water changed. `f_estimates_report.md` §6 saw no growth of the
  scatter with the days up to 30. Which limit on days?
>A. Yes, do (c).  Use 30 days
- K13. **What "thin cloud" means.** Two kinds need different measures:
  - **high thin cirrus**: the 1378 nm reflectance at the pixel sees it,
    and little else;
  - **low thin or sub-pixel cloud** (small cumulus, cloud edges below
    the `CLDICE` threshold): 1378 nm does not see it. The handles are
    the 865 nm reflectance at the pixel against the clear pixels around
    it, and its scatter in a 5 × 5 box.

  Both, or cirrus only?
>A. Let's try for both
- K14. **How to tell adjacency from thin cloud.** I would use four
  tests. No single one decides.

  | test | adjacency predicts | thin cloud at the pixel predicts |
  |---|---|---|
  | which measure the Rrs change follows | cloud around the pixel: the fraction within 10–50 pixels, weighted by its brightness | the pixel itself: 1378 nm, 865 nm excess, scatter in the 5 × 5 box |
  | spectrum of the Rrs change | steep in the blue, near zero in the red | set by what the aerosol step leaves of a white signal: not known beforehand; the near-infrared runs of `f_estimates_report.md` §8 give the response to one |
  | the retrieved aerosol | `aot_865` and `angstrom` unchanged | `aot_865` higher and `angstrom` lower |
  | distance | falls smoothly over tens of km | none beyond the pixel |

  The second row for adjacency is from memory, as said in K4. Before
  the prompts I would check it in the literature and write the
  expected spectrum and range into Context, with the references. May I
  do that as the next Prep step?
>A. Yes, do that as the next Prep step
- K15. **The L1B data for the 222 cycles.** The `f` work deleted its
  L1B files (F5). Two ways to get the reflectances:
  - **ranged remote reads** of a box at a few bands, as for the flags.
    I do not know if the layout of the L1B file allows it at a
    sensible cost. One prompt would test it on the 16 cycles whose
    files are still on disk;
  - **download and delete**: 222 files of 1.7–1.9 GB, about 12 GB on
    disk at one time, in the background.

  I would try the remote read first and fall back to the download.
  And which bands? I would take 442, 555, 670, 865, 1378 and 1615 nm,
  in a box of 101 × 101 pixels. Agreed?
>A.
- K16. **The distance in km or in pixels.** A pixel is about 1 km at
  nadir and 4–5 km at the swath edge. Near-backscatter matchups sit
  mid-swath and far ones at the edge, so a radius in pixels is a
  different distance in the two groups. I would compute the measures of
  K3 in km (5, 10, 25 and 50 km) and keep the pixel counts as columns.
  Agreed?
>A. Yes, agreed
- K17. **Primary tests, named before the data are seen.** The result of
  `f_estimates_report.md` was post hoc. To avoid that here I would name
  two tests as primary and call the rest exploratory:
  - **P1** (pairs of K12 b): the difference of Rrs(442) against the
    difference of the `CLDICE` fraction within 50 km, by Spearman's ρ
    with floats resampled. The earlier result predicts ρ > 0.
  - **P2** (single matchups): Δbb against the distance to the nearest
    `CLDICE` pixel, within each of the three groups of `back`.

  Are these the right two?
>A.  Yes, those are a good set

Three smaller points I have decided myself. Say so if you disagree.

- **The same read gives more flags.** Each read of the flag box also
  stores the fractions of `STRAYLIGHT`, `HILT` and of any masked pixel,
  and keeps the box itself, so a later measure needs no new read.
- **The L1B panels** (K8) are made for the four pairs named there, and
  for the four pairs with the largest and the four with the smallest
  difference in cloud once the measures exist: 24 cycles.
- **The granule cloud cover** gets one figure with errors and Argo bbp
  held fixed (count 2 done properly), and no more.

## Logs

### 2026-12-26 (Context read, ten questions on the goals, Prep prompt 1)

- **Read:** `atmospheric_corrections_report.md` (§6–§15),
  `f_estimates_report.md` (all), the summaries of
  `additive_offset_report.md` and `red_scan_report.md`, the cloud
  passages of `scrutinize.md`, `build_l1b_galleries.md` and
  `f_estimates.md`, and `f_table.py` (`read_box`, `clouds`).
- **Run:** nothing. On the laptop.
- **Written:** Q&A/Prep entry 1 with questions K1–K10 and three points
  of the doc to correct.
- **Learned:**
  - The one quantitative cloud result is post hoc: more `CLDICE` in the
    101 × 101 box goes with a higher Rrs(442) (ρ = +0.29, 140 pairs).
    It adds scatter and does not change the median `f`.
  - Granule cloud cover does not separate the bias (R 1.33 against
    1.34). No test has used the distance to cloud.
  - The cloud fraction of the `f` work is the `CLDICE` bit only, read
    remotely from the L2 flags in 2 s per matchup. `f_clouds.csv` is on
    `profx`, not on the laptop.
  - The standard mask already drops `CLDICE` and `STRAYLIGHT` pixels, so
    any test is of cloud beyond the masked border.

### 2026-12-26 (Answers K1–K10 read, doc revised, Prep prompt 2)

- **Read:** the answers to K1–K10; `f_pairs.py`, `l2gen_humid.py` and
  `l2gen_samescan.py` (`load`).
- **Changed in the doc:**
  - the three corrections: the report name `f_estimates_report.md`,
    far at `back` > 50°, and "Prompts/Analysis" with K10 in place of
    "Prompts/Execution" and M10;
  - Definitions trimmed to what this doc uses (K7): the Lr check, the
    shortcut, `f_fit` and the Rrs-units formula are gone; the two flags
    are added;
  - the new section "Decisions (Q&A/Prep entry 1)" in Context.
- **Run:** two counts on the laptop from the cached table
  (`ls.load()`, 2,730 matchups). A scratch script; no file written and
  no module added.
- **Written:** Q&A/Prep entry 2 with the counts and questions K11–K17.
  No prompts.
- **Learned:**
  - New pairs at nearly the same `back`, with no cycle of the 140 `f`
    pairs: 199 of 51 floats (`back` within 10°, at most 30 days), or
    453 of 128 floats with no limit on days. Most lie at `back`
    20–40°.
  - `f_pairs.build` rebuilds the 140 pairs on the laptop (99 real, 41
    control), so the list does not depend on `profx`.
  - Granule cloud cover, rough medians: far from backscatter PACE −
    Argo bbp(700) rises from −0.1 to 0.8 × 10⁻⁴ m⁻¹ from the clearest
    to the cloudiest third. Near backscatter R falls (1.86 to 1.49)
    while the difference does not follow. Nothing is held fixed, so
    this is a reason for a proper figure and no result.
  - A radius in pixels is 1 km mid-swath and 4–5 km at the edge, so
    the cloud measures should be in km.