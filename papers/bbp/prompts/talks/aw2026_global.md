# Create global figures for AWOC 2026

## Goals

Create one or more figures for my talk at AWOC 2026.
Possibly a slide or two too.

## Context

- The majority of Python scripts to make the figures for this paper are in `pab/matchup`
- There is a master script to make the figures for the paper in `PAB/papers/bbp/make_paper_figures.py`
- There is a script that generates global level figures in `PAB/papers/bbp/plot_global_maps.py`

See the prompt doc `rt_fit_pb24.md` in `Oceanography/python/retrieve-or-bust/claude_prompts/RT`
for pointers to code that ingests the PB24 Hydrolight outputs.

We will define a matchup as having separation dx < 10km and dt < 3 hours.

## Code

- Use Python
- Use matplotlib and/or seaborn
- Have a main() function in the script that calls the other functions.
- Put imports at the top of the script.
- Document the code using docstrings and inline comments.
- Reuse existing code where possible.

## Prompts

### Matchups

1.  Read the Context section above.   We are going to create a global figure
showing where we have matchups between Argo and PACE, using the definition in Context.
We wish to indicate land.  Have the color of the points be the
adjusted Chl value from Argo and show a color bar.
This will be one method in `talks/AWOC2026/fig_global.py`, called by main.
Before creating the figure, confirm you can read the matchup data and that you have the data you need to create the figure.
Discuss this with me in the "Q&A/Matchups" section below before writing code.
Use Opus 5.5.  Log your work.

2. Read the answers to the questions in the "Q&A/Matchups" section below. Also
note the new matchup definition.  Create the script
If you have any additional questions, put them in the "Q&A/Matchups" section below.
Use Opus 5.5.  Log your work.

3. Read the new answers to the questions in the "Q&A/Matchups" section below.
Modify the figure accordingly.
If you have any additional questions, put them in the "Q&A/Matchups" section below.
Use Opus 5.5.  Log your work.

### Differential

1. I wish to create a geographical map of the difference in bbp values between PACE and Argo.  For the differential, use the same metric shown in the `talks/AWOC2026/fig_bbp_differential_adg.png` figure.  Color the points by this differential value.  Make the figure as a new method in the `talks/AWOC2026/fig_global.py` module.
Before doing so, discuss this with me in the "Q&A/Differential" section below.
Use Opus 5.5.  Log your work.

2. I have answered the questions in the "Q&A/Differential" section below.  Create the figure accordingly.
If any issues arise, discuss them with me in the "Q&A/Differential" section below.
Use Opus 5.5.  Log your work.

3. I have answered the questions in the "Q&A/Differential" section below.  
Modify the figure accordingly.
Use Opus 5.5.  Log your work.

### Chl

1. I wish to create a geographical map of the difference in Chl values between PACE and Argo.  For the differential, use the values shown in the `talks/AWOC2026/fig_global_matchups.png` figure.  Color the points by this differential value.  Make the figure as a new method in the `talks/AWOC2026/fig_global.py` module.
Before doing so, discuss this with me in the "Q&A/Chl" section below.
Use Opus 5.5.  Log your work.

2. I have answered the questions in the "Q&A/Chl" section below. Read
my responses and see if you have any additional questions.
Use Opus 5.5.  Log your work.

3. I have answered the questions in the "Q&A/Chl" section below.
Please proceed to create the figure. 
Use Opus 5.5.  Log your work.

## Q&A

### Chl

*Response to Chl prompt 1 (Claude Opus 5.5, 2026-12-08). No code yet.*

#### The two Chl values

- **Argo:** the values on `fig_global_matchups.png`, i.e. the raw
  mixed-layer mean CHLA (`mld_summary.chla`; Matchups Q1). This is *not*
  `chla_adjusted`.
- **PACE:** the only PACE Chl in the v2.1 DB is the BING posterior median,
  `BING_ExpBPow_chl` (one fit per matchup, the rank-1 pixel). This is the
  "PACE Chl" that colours `fig_bbp_h2h_dots.png`. The DB does not hold
  the NASA OCI `chlor_a` product, and neither does `matchup_summary.parquet`
  (its `chl_bing` is the same BING value).

I'd add a loader to `fig_global.py` that extends the matchup map's
`load_matchups()` with a LEFT JOIN on the BING Chl. Then the sample starts
from the same 3,473 matchups as that map.

#### Can I read the data? Yes.

| Cut (dx < 10 km, dt < 3 h) | Matchups |
|---|---:|
| On `fig_global_matchups.png` | 3,473 |
| … with a BING Chl | 3,450 |
| … and an Argo CHLA | 3,369 |
| … and CHLA > 0 (needed for a ratio) | **3,289** |

- The 80 with CHLA ≤ 0 are the dark-offset oligotrophic profiles from the
  matchup map. No BING Chl is ≤ 0.
- Another 69 have 0 < CHLA < 0.01, where a relative difference blows up
  (the maximum is +171,000 %).
- Float **5907147** (Ligurian Sea), which is masked on the b_bp slides
  for its suspect b_bp sensor, has **156** of these matchups. Its Chl
  looks ordinary (median PACE/Argo = 0.67).

#### What the differences look like

Over the 3,289 matchups with both values positive:

| | 1 % | 5 % | 25 % | median | 75 % | 95 % | 99 % |
|---|---:|---:|---:|---:|---:|---:|---:|
| δ = 100 (PACE − Argo)/Argo (%) | −100 | −96 | −33 | +18 | +114 | +404 | +1,327 |
| log10(PACE/Argo) | −2.37 | −1.35 | −0.17 | +0.07 | +0.33 | +0.70 | +1.15 |

- The median PACE/Argo is 1.18. 28 % of the matchups have PACE > 2× Argo,
  and 17 % have PACE < Argo / 2.
- The scatter is much wider than for b_bp, and on *both* sides. b_bp had
  only 8 % below Argo / 2.
- **The low tail comes from BING, not from Argo.** 233 matchups (87
  floats) have a BING Chl below 0.01 mg m⁻³, and 151 are below 0.003.
  For those, the median Argo CHLA is 0.067. These are the δ ≈ −100 %
  points. It looks like BING sometimes drives Chl to the floor of its
  prior; that is worth a look independent of this figure.
- **Raw vs adjusted matters here.** Against `chla_adjusted`, the median
  PACE/Argo would be **2.0**, not 1.18, because adjusted CHLA is a median
  0.62× raw (Matchups prompt 1).
- **There is a clear geographic signal**, stronger than for b_bp. Median
  PACE/Argo by latitude band:

| Latitude | N | median PACE/Argo | median Argo CHLA |
|---|---:|---:|---:|
| < 50°S | 109 | 0.53 | 0.41 |
| 50–30°S | 373 | 0.87 | 0.36 |
| 30–10°S | 318 | 1.41 | 0.08 |
| 10°S–10°N | 413 | 1.18 | 0.27 |
| 10–30°N | 527 | 2.06 | 0.05 |
| 30–50°N | 1,220 | 1.20 | 0.07 |
| > 50°N | 329 | 0.83 | 0.57 |

  PACE is above Argo in the oligotrophic subtropics, about 2× at
  10–30°N, and below it at high latitudes. Some of this pattern may come
  from the Argo fluorometer's known ~2× high bias, which the adjustment
  corrects, and that bias varies by region.

#### Questions for JXP

1. **Q1: Which Argo Chl?** The prompt says to use the values on
   `fig_global_matchups.png`, i.e. raw CHLA. I'll do that unless you say
   otherwise. But should the slide say "raw", given that against adjusted
   CHLA the median ratio doubles (1.18 → 2.0)?

   **A:**  Let us use the Adjusted, even if that reduces the number of matchups 

2. **Q2: The metric.** For b_bp you chose δ = 100 (PACE − Argo)/Argo on a
   −100…+200 % scale. For Chl that is a poor fit:
   - Argo CHLA can be ≤ 0 or tiny (149 matchups), where δ is undefined or
     enormous.
   - Chl spans 3 decades, and the PACE/Argo ratio runs from 1/200 to 14
     (1–99 %), so 14 % of points would saturate the δ = +200 end and the
     whole factor-of-2-to-100 low tail would squash into −50…−100.

   Options:
   - (a) The same δ (%) as the b_bp map, with `TwoSlopeNorm` over
     −100…+200 and the same colour bar. This keeps the two slides
     consistent, but the low side is compressed.
   - (b) log10(PACE/Argo) on a symmetric ±1 dex scale (a factor of 10),
     with colour-bar ticks labelled as ratios (0.1, 0.3, 1, 3, 10). This
     treats "PACE 3× high" and "PACE 3× low" alike.
   - (c) (b), but on ±0.5 dex (a factor of ~3). There is more contrast in
     the bulk, but 24 % of points saturate (vs 9 % at ±1 dex).

   *(My recommendation: (b). Chl is log-distributed and the errors are
   multiplicative; the b_bp map stays as it is.)*

   **A:** Let's try (b)

3. **Q3: Matchups with no valid ratio.** These are the 80 with CHLA ≤ 0,
   the 81 without CHLA and the 23 without a BING fit. Options:
   - (a) Drop them, and say N on the map.
   - (b) Small grey dots underneath, as on the matchup map, with a legend
     entry.
   - (c) For CHLA ≤ 0, floor Argo at 0.01 (the matchup map's lower clip)
     and keep them coloured.

   And the 69 with 0 < CHLA < 0.01: keep them as they are (with (b) or (c)
   of Q2 they just saturate), or apply the same floor?

   *(My recommendation: (a), with no floor. A floor invents an Argo
   value.)*

   **A:** (a0 without a floor)

4. **Q4: Float 5907147.** It was masked from the b_bp figures for its
   b_bp sensor, and its Chl looks normal. Keep it on the Chl map (156
   points in the Ligurian Sea), or mask it so that the sample matches the
   b_bp δ map?

   *(My recommendation: keep it. The mask was about b_bp.)*

   **A:** Keep it

5. **Q5: The BING Chl floor.** Should the 233 matchups with BING Chl
   < 0.01 be drawn normally (they will be the darkest blue), or flagged
   or excluded? I'd draw them, but they will dominate the "PACE low"
   colour in the mid-latitude North Atlantic and North Pacific.

   **A:** Keep them

6. **Q6: Style.** I suggest matching the b_bp δ map:
   - cmocean `balance` (blue = PACE low);
   - a seeded random drawing order;
   - the darker dot edges;
   - Mollweide centred on −155°, 12 × 6 in, 200 dpi, no title;
   - "N = … / median PACE/Argo = …" in the lower left;
   - the file `talks/AWOC2026/fig_global_chl_delta.png`.

   OK?

   **A:** Yes, that is ok

#### Prompt 2: the answers and what they imply

*Response to Chl prompt 2 (Claude Opus 5.5, 2026-12-08). No code yet; the
prompt asked only for follow-up questions.*

**Plan, from your answers:**
- **Argo Chl:** `mld_summary.chla_adjusted` (Q1).
- **Metric:** log10(PACE/Argo), from 0.1× to 10× (±1 dex), with ticks
  labelled as ratios (Q2 b).
- **Dropped:** matchups with no adjusted CHLA, with adjusted CHLA ≤ 0, or
  with no BING fit. There is no floor (Q3 a).
- **Kept:** float 5907147 (Q4) and the low BING Chl points (Q5).
- **Style:** the same as the b_bp δ map. The file is
  `fig_global_chl_delta.png` (Q6).

**The sample with adjusted CHLA:**

| | Matchups |
|---|---:|
| On `fig_global_matchups.png` | 3,473 |
| No adjusted CHLA (120 R-mode, 87 no data mode, 23 A-mode with a missing mean) | −230 |
| Adjusted CHLA ≤ 0 | −73 |
| No BING fit | −(23, partly overlapping) |
| **Drawn** | **3,148** (604 floats; 3,137 A-mode, 11 D-mode) |

**The numbers change a lot with adjusted CHLA.** On the same 3,148
matchups, the median PACE/Argo is **2.02** against adjusted CHLA and 1.19
against raw.

| log10(PACE/Argo) | 1 % | 5 % | 25 % | median | 75 % | 95 % | 99 % |
|---|---:|---:|---:|---:|---:|---:|---:|
| adjusted | −2.23 | −1.24 | −0.03 | +0.30 | +0.62 | +1.13 | +1.65 |

- **51 %** of the matchups have PACE > 2× Argo, and 14 % have PACE < ½.
- On ±1 dex, **14 % saturate**: 7.6 % at the top and 6.2 % at the bottom.
- PACE/Argo by latitude band:

| Latitude | N | median PACE/Argo | median adjusted CHLA |
|---|---:|---:|---:|
| < 50°S | 108 | 1.67 | 0.13 |
| 50–30°S | 370 | 2.17 | 0.14 |
| 30–10°S | 314 | 3.08 | 0.04 |
| 10°S–10°N | 341 | 2.41 | 0.11 |
| 10–30°N | 479 | **3.97** | 0.02 |
| 30–50°N | 1,229 | 1.47 | 0.05 |
| > 50°N | 307 | 0.93 | 0.43 |

  The subtropical PACE excess grows from about 2× to about 3–4×. Only
  north of 50°N do the two agree.

#### Questions for JXP (prompt 2)

7. **Q7: The map will be mostly red.** With the colour bar centred on
   PACE/Argo = 1 and a median of 2, about three-quarters of the dots fall
   on the red side. That is the honest picture, and I'd keep the centre at
   1. The alternative, re-centring on the median, would hide the bias.
   Keep it centred on 1?

   **A:**  Yes, keep it centred on 1

8. **Q8: Raw vs adjusted on the two slides.** `fig_global_matchups.png`
   colours the points by *raw* CHLA (Matchups Q1), but this map will use
   *adjusted* CHLA. The two Chl slides then use different Argo Chl. Options:
   - (a) Leave the matchup map on raw. It only shows where the matchups
     are.
   - (b) Switch the matchup map to adjusted as well. 230 points would
     become grey "no adjusted Chl" dots (with the 73 ≤ 0 at the bottom
     of the scale).
   - (c) Leave it, but label its colour bar "Argo Chl (raw)" and this one
     "… / Argo Chl (adjusted)".

   *(My recommendation: (c). It is one word on each slide, and it heads
   off the obvious question.)*

   **A:** Leave as is

9. **Q9: Very low adjusted CHLA.** 287 of the matchups have
   0 < adjusted CHLA < 0.01 mg m⁻³. Adjusting shrinks the oligotrophic
   values: raw has only 69 in that range. These sit mostly in the
   subtropical gyres and drive the 3–4× ratios there. With no floor
   (Q3), they are drawn as they are and many saturate red. I just want to
   be sure you're aware of it; no action unless you want one.

   **A:**  That is fine

10. **Q10: The labels.** I propose a colour bar labelled
    "PACE / Argo Chl (adjusted)" with ticks 0.1, 0.3, 1, 3, 10, and an
    arrow at both ends. The lower-left note would read "N = 3,148 /
    median PACE/Argo = 2.0". OK?

    **A:** Yes, that is ok

#### Prompt 3: the Chl ratio map

*Response to Chl prompt 3 (Claude Opus 5.5, 2026-12-08).*

**What I added to `talks/AWOC2026/fig_global.py`:**
- `load_chl_ratio(db, dx_max, dt_max)` starts from the matchup map's
  `load_matchups()`, adds the BING Chl (`BING_ExpBPow_chl`, the successful
  v2.1 fit), keeps adjusted CHLA > 0 and BING Chl > 0 with no floor, and
  stores `ratio = chl_pace / chla_adjusted`.
- `fig_global_chl_delta(df, out, ...)` draws the map. `main()` now writes
  all three global maps.
- New constants: `CHL_RATIO_LIM = (0.1, 10)`, `BING_CHL_QUANTITY` and
  `PAB_VERSION`. The map reuses `CMAP_DELTA` (`balance`) and the δ map's
  dot edges.

**Answers applied:**
- Adjusted CHLA (Q1).
- PACE/Argo on a `LogNorm` from 0.1 to 10, centred on 1 (Q2 b, Q7).
- Invalid ratios dropped (Q3); 5907147 and the low BING Chl kept (Q4, Q5).
- The b_bp δ-map style, with no title (Q6).
- The matchup map is unchanged, still raw (Q8).
- The colour bar reads "PACE / Argo Chl (adjusted)", with ticks 0.1, 0.3,
  1, 3, 10 and arrows at both ends. The lower-left note reads
  "N = 3,148 / median PACE/Argo = 2.0" (Q10).

**Result:** `talks/AWOC2026/fig_global_chl_delta.png`. It has 3,148
matchups from 604 floats, with a median ratio of 2.02. 194 matchups are
below 0.1 and 239 above 10, and take the end colours. These match the
prompt 2 numbers.

What the map shows:
- Saturated red covers the North Pacific subtropical gyre, the Arabian
  Sea / northern Indian Ocean and much of the South Pacific.
- Near-neutral and blue points sit at high northern latitudes (Gulf of
  Alaska, Labrador Sea, Nordic Seas) and along the Southern Ocean.

No new questions.

### Differential

*Response to Differential prompt 1 (Claude Opus 5.5, 2026-12-08). No code yet.*

#### The metric

`fig_bbp_differential_adg.png` is made by `fig_bbp_differential_adg()` in
`talks/AWOC2026/fig_bbp_h2h.py`. Its metric is

    δ = 100 (PACE − Argo) / Argo      (percent)

- PACE is the v2.1 BING posterior-median `b_bp(700)` (`BING_ExpBPow_bbp700`).
- Argo is the de-spiked mixed-layer mean `mld_summary.bbp700`.
- δ > 0 means PACE is above Argo. δ = +100 means PACE is 2× Argo, and
  δ = −50 means PACE is Argo / 2. δ cannot go below −100.

I plan to reuse that module's `load_matchups()` and `delta()` directly and
add `latitude`/`longitude` from `profiles`. Then the map and the scatter
plot use exactly the same sample: dx < 10 km, dt < 3 h, a successful BING
fit, `b_bp > 0` on both sides, and float 5907147 masked.

**Two inconsistencies in the existing figure (not fixed; tell me if you
want them fixed):**
- The docstring of `fig_bbp_differential_adg()` says `/ PACE`, but the
  code (and the y-axis label) use `/ Argo`.
- The y axis is in percent, but the annotation says "median δ = 0.32,
  IQR = [-0.11, 0.98]". Those are fractions; in percent they are 32 and
  [−11, 98].

#### Can I read the data? Yes.

| | |
|---|---:|
| Matchups (same sample as the δ figure) | **3,180** |
| Floats | 613 |
| Missing lat/lon | 0 |
| Drawn in the δ figure (δ between −170 and +300 %) | 3,035 |

The distribution of δ (%) is strongly skewed:

| 1 % | 5 % | 25 % | median | 75 % | 95 % | 99 % | max |
|---:|---:|---:|---:|---:|---:|---:|---:|
| −99 | −66 | −11 | +32 | +98 | +246 | +420 | +3,638 |

- 25 % of the matchups have PACE > 2× Argo (δ > 100), and 8 % have
  PACE > 3× Argo. Only 8 % have PACE < Argo / 2 (δ < −50).

#### Is there any geographic signal?

There is some, but it is modest next to the scatter. Here is the median δ
by latitude band:

| Latitude | N | median δ | IQR |
|---|---:|---:|---|
| < 50°S | 109 | +22 | −24 to +61 |
| 50–30°S | 372 | +22 | −13 to +80 |
| 30–10°S | 327 | +54 | −5 to +132 |
| 10°S–10°N | 419 | +41 | −3 to +98 |
| 10–30°N | 528 | +60 | +6 to +135 |
| 30–50°N | 1,111 | +23 | −18 to +89 |
| > 50°N | 314 | +15 | −17 to +51 |

- The subtropics are the most biased: PACE is about 1.5× Argo there.
  This matches the δ figure, where the large δ values sit at low Argo
  `b_bp`.
- Per float, the median δ has a 10–90 % range of −20 to +139. The median
  spread within a float (IQR) is 41. So there is real float-to-float
  structure, but neighbouring dots will often clash.
- Overplotting is mild. Points are spread over 1,830 one-degree cells, and
  only 64 cells hold 5 or more matchups. The median is 3 matchups per
  float (maximum 89).

#### Questions for JXP

1. **Q1: The colour map.** δ is signed, so I suggest a diverging map
   centred on δ = 0, with white or neutral at 0. Options:
   - (a) cmocean `balance` (blue = PACE low, red = PACE high).
   - (b) `RdBu_r`, the same idea in matplotlib.
   - (c) cmocean `curl` or `delta`, or a map of your choice.

   *(My recommendation: (a) `balance`. It matches the use of cmocean
   elsewhere in the talk.)*

   **A:** I agree with (a) `balance`.

2. **Q2: The colour scale and its range.** δ is bounded at −100 but has a
   long positive tail, so a symmetric linear scale wastes half the colour
   bar. Options:
   - (a) Linear, clipped to −100 … +200 %, with `TwoSlopeNorm` centred on
     0. Blue saturates at −100 and red at +200, with an arrow for > 200.
     This keeps the axis units of the δ figure.
   - (b) Linear and symmetric, −100 … +100 %, with an arrow for > 100.
     Simple, but 25 % of the points would be saturated red.
   - (c) Colour by log10(PACE/Argo) on a symmetric scale of ±0.5 dex
     (factor ~3), but label the colour bar ticks in δ % (−68, −50, 0, +100,
     +216). This is symmetric in the factor-of-N sense, and I think it is
     the most honest view of a ratio, but it no longer matches the y axis
     of the δ figure.

   *(My recommendation: (a). It is the same metric and units as the slide
   before it, and it handles the skew.)*

   **A:** Yes, go with (a)

3. **Q3: Drawing order.** Where points overlap, which should sit on top?
   - (a) The largest |δ| on top, so the outliers stand out.
   - (b) A seeded random order, as in the δ figure, so neither sign
     systematically hides the other.
   - (c) The smallest |δ| on top, so the near-agreement points are visible.

   *(My recommendation: (b). With a diverging map, (a) makes the map look
   worse than the median says.)*

   **A:** Ok, use (b)

4. **Q4: Off-scale and masked points.** All 3,180 matchups have positions,
   so I'd draw all of them and clip δ to the colour range, with arrows on
   the colour bar. That includes the 145 the δ figure leaves out because
   they are off its axes. Float 5907147 (Ligurian Sea) stays masked, as in
   the δ figure. OK?

   **A:** Yes, that's ok

5. **Q5: Layout and annotation.**
   - File: `talks/AWOC2026/fig_global_bbp_delta.png`.
   - Projection: the same as `fig_global_matchups.png` (Mollweide,
     centred on −155°, 12 × 6 in, 200 dpi), so the two slides line up.
   - Title: "PACE − Argo b_bp(700): N = 3,180, 613 floats".
   - Colour-bar label: "δ = 100 (PACE − Argo) / Argo".
   - The median δ (+32 %) in a corner, or not.

   Any changes? For example, no title, because the slide carries it (as in
   the h2h figures).

   **A:**  No title.

6. **Q6: Optional extra panel.** Should I add a small side panel with the
   median δ by latitude (the table above as a line with an IQR band)? It
   makes the subtropical bias explicit, which is hard to see in 3,000
   dots. Or keep the map alone?

   **A:**  No extra panel.

#### Prompt 2: the δ map

*Response to Differential prompt 2 (Claude Opus 5.5, 2026-12-08).*

**What I added to `talks/AWOC2026/fig_global.py`:**
- `load_bbp_delta(db, dx_max, dt_max)` calls `fig_bbp_h2h.load_matchups()`,
  adds latitude and longitude from `profiles`, and stores
  `delta_pct = 100 · fig_bbp_h2h.delta()`. The sample is the same as in
  `fig_bbp_differential_adg.png`: 3,180 matchups from 613 floats, with
  5907147 masked.
- `fig_global_bbp_delta(df, out, ...)` draws the map. `main()` now writes
  `fig_global_matchups.png` and `fig_global_bbp_delta.png`.
- Constants: `DELTA_LIM = (-100, 200)` and `CMAP_DELTA = cmocean.cm.balance`.

**Answers applied:**
- **Q1:** the colour map is `balance`.
- **Q2:** the scale is linear and runs from −100 to +200 %. A
  `TwoSlopeNorm` puts the neutral colour at 0.
- **Q3:** the points are drawn in a seeded random order.
- **Q4:** all 3,180 points are drawn. The 258 with δ > 200 % (8 %) take the
  top colour, which the colour bar's upper arrow marks. There is no lower
  arrow, because δ ≥ −100 by construction.
- **Q5:** there is no title. The map is the same as
  `fig_global_matchups.png`: Mollweide centred on −155°, 12 × 6 in,
  200 dpi.
- **Q6:** there is no extra panel.

**Issues for JXP (none of them block the figure):**

7. **Q7: The median annotation.** Q5's answer didn't say whether to
   keep the median δ in a corner, so I kept it: "N = 3,180 / median
   δ = +32%" in the lower left. To remove it, use `show_median=False`.
   Keep it?

   **A:** Keep it

8. **Q8: The colour-bar ticks are unevenly spaced.** With `TwoSlopeNorm`,
   −100…0 fills the lower half of the bar and 0…+200 the upper half, so a
   step of 50 % is twice as tall below 0 as above it. That is what Q2(a)
   asked for. It does mean the colour bar is not linear across zero, which
   someone in the audience may notice. Fine as is?

   **A:**  Fine as is

9. **Q9: Points near δ = 0 are hard to see.** The neutral middle of
   `balance` is near-white, so dots with |δ| < ~15 % nearly vanish against
   the pale-blue ocean. Only their thin dark edge shows them; this is the
   same issue as Matchups Q5. These are the matchups where PACE and Argo
   *agree*, so hiding them matters more here than it did for low Chl.
   Options:
   - (a) A slightly darker grey ocean fill, so the white dots read.
   - (b) A thicker or darker edge on the dots.
   - (c) Leave it.

   *(My recommendation: (b), for this figure only. It doesn't change the
   map style shared with the matchup figure.)*

   **A:** Ok, use (b)

10. **Q10: The two inconsistencies in `fig_bbp_differential_adg.png`
    (prompt 1) are still there:** the docstring says `/ PACE`, and the
    annotation gives fractions on a percent axis. This map gives the
    median as a percent (+32 %), so the two slides currently show "0.32"
    and "+32%" for the same number. Shall I fix the δ figure?

    **A:**  It is fine.

#### Prompt 3: the dot edges

*Response to Differential prompt 3 (Claude Opus 5.5, 2026-12-08).*

- **Q9 (b):** the dots on the δ map now have a darker, thicker edge, set
  by the new constants `DELTA_EDGE = "#333333cc"` and
  `DELTA_EDGE_LW = 0.45` in `fig_global.py`. Before, the edge was 0.2 pt
  at `#33333355`. The dots near δ = 0 now read clearly against the pale
  ocean. The Chl map's dots and the shared `_base_map` are unchanged.
- **Q7, Q8, Q10:** no change. The median annotation stays, the colour-bar
  spacing stays, and `fig_bbp_differential_adg.png` is left as is.

Re-rendered `fig_global_bbp_delta.png`. No new questions.

### Matchups

*Response to Matchups prompt 1 (Claude Opus 5.5, 2026-11-21). No code yet.*

#### Can I read the data? Yes.

Everything comes from the live v2.1 database, `$PAB_DATA_DIR/v2/pab.db`,
with three joins on `profile_id`:
- **Separation and time:** `matchups.distance_km` and `matchups.dtime_hours`.
  `dtime_hours` is stored as |Δt|.
- **Position:** `profiles.latitude` and `profiles.longitude`. These are the
  float positions.
- **Chl:** `mld_summary.chla_adjusted`, the mixed-layer mean of Argo
  `CHLA_ADJUSTED` (mg m⁻³). It is NULL where Argo has not adjusted the
  profile. `mld_summary.chla_data_mode` gives the R/A/D mode.

I can't use `matchup_summary.parquet` here, for two reasons:
- It is not in `v2/` yet; that is Q2 in `analysis.md`. The copy in
  `v2/s3_stage_v21_20261119/` exists.
- Its `chla_argo` column is the *raw* mixed-layer CHLA, not the adjusted
  value. It matches `mld_summary.chla` exactly.

The land mask is available: cartopy 0.25 is in ocean14.
`papers/bbp/plot_global_maps.py` already has a `_base_map()` with land,
ocean and coastlines on a Mollweide projection.

#### What the definition selects

| Cut | Matchups | Floats |
|---|---:|---:|
| All matchups in the DB | 15,976 | — |
| dx < 10 km and dt < 2 h | **2,710** | **555** |
| … with `chla_adjusted` not NULL | 2,529 | |
| … with `chla_adjusted` > 0 (plottable on a log scale) | 2,464 | |

- **The dx < 10 km cut does nothing.** The pipeline only built matchups
  within 5 km (the maximum distance in the DB is 5.00 km), so dt < 2 h is
  the only cut that bites. For the slide, "dx < 5 km, dt < 2 h" is the
  honest description.
- There is one profile per matchup, so each point is one float profile.
  They run from 2024-03-06 to 2026-08-01, at latitudes 76°S to 77°N.
- 2,709 of the 2,710 have a BING 2.1 fit.
- **The 246 matchups without a positive adjusted Chl:**
  - 93 are real-time (R) profiles, which have no adjusted Chl at all.
  - 74 have no CHLA data mode.
  - 14 are A/D-mode profiles where the mixed-layer mean is missing.
  - 65 have `chla_adjusted` ≤ 0. These are oligotrophic profiles, where
    dark-offset noise pushes the mean below zero.
- **Adjusted Chl range:** median 0.059 mg m⁻³, 1–99 % range ≈ 0.004 to
  2.0, maximum 6.9. 241 profiles are below 0.01.
- Adjusted vs raw: adjusted is a median 0.62× raw, with a 5–95 % range of
  0.20–1.64. So the colours will differ noticeably from a map of the
  parquet's `chla_argo`.

#### Questions for JXP

1. **Q1: The 246 matchups with no usable adjusted Chl.**
   - (a) Draw them as small grey markers beneath the coloured ones, so the
     map still shows every matchup, with a legend entry such as "no
     adjusted Chl".
   - (b) Drop them, so the map shows 2,464 points.
   - (c) Fall back to raw CHLA for them. I don't recommend this, because it
     mixes two calibrations on one colour bar.

   *(My recommendation: (a).)*

   **A:** To keep it simple, let's show raw CHLA for all of them

2. **Q2: The colour scale.** I suggest log10 Chl, clipped to 0.01–3 mg m⁻³
   with extension arrows on the colour bar, using `viridis`. Is there
   another colour map you prefer, such as cmocean `algae` (if installed)?

   **A:** I agree with log10.  Let's try `algae`.  You can install it with `pip install cmocean`
   and add to the Repo's requirements.txt file.

3. **Q3: The projection and the reuse of `_base_map()`.**
   - Mollweide, as in the paper's maps, by importing `_base_map` from
     `papers/bbp/plot_global_maps.py`. That file is not inside a package,
     so the import needs a `sys.path` insert.
   - Or a short copy of it in `fig_global.py`, so the talk script stands
     alone.

   *(My recommendation: copy it, about 8 lines. Then the talk figure won't
   change if the paper's map style changes.)*

   **A:** Agreed, copy it.

4. **Q4: The details.**
   - File: `talks/AWOC2026/fig_global_matchups.png`.
   - Size: 12 × 6 in, 200 dpi.
   - Title: "PACE–BGC-Argo matchups (dx < 5 km, dt < 2 h), N = …, … floats".
   - Marker size: about 10 pt², drawn in order of Chl so that the high
     values sit on top.

   Any changes, e.g. no title on a slide, or a dark background?

   **A:** Let's try that, and I will tinker.  Note that I changed the definition of a matchup to
   dx < 10 km and dt < 3 hours.


#### Prompt 2: the script and first draft

*Response to Matchups prompt 2 (Claude Opus 5.5, 2026-11-21).*

**Script:** `papers/bbp/talks/AWOC2026/fig_global.py`.
- Run it with `python papers/bbp/talks/AWOC2026/fig_global.py`. Options:
  `--db`, `--out-dir`, `--dx-max`, `--dt-max`.
- It writes `talks/AWOC2026/fig_global_matchups.png`.
- `main()` calls two functions:
  - `load_matchups(db, dx_max, dt_max)` does a SQL join of `matchups`,
    `profiles` and `mld_summary` on the live v2.1 DB;
  - `fig_global_matchups(df, out, ...)` draws the map.
- The matchup definition (`DX_MAX_KM` = 10, `DT_MAX_H` = 3), the Chl range
  (`CHL_LIM`) and the colour map (`CMAP_CHL`) are constants at the top, so
  they are easy to change.

**Answers applied.**
- **Q1.** The points are coloured by *raw* mixed-layer CHLA
  (`mld_summary.chla`), as in the parquet's `chla_argo`.
- **Q2.** The scale is log10, clipped to 0.01–3 mg m⁻³, with arrows at both
  ends, using cmocean `algae`. cmocean 3.0.3 was already installed in
  ocean14.
- **Q3.** `_base_map()` is copied into the script (Mollweide, grey land,
  coastlines).
- **Q4.** 12 × 6 in, 200 dpi. The title gives the definition and N.
  Points are drawn in order of Chl.

**The new definition (dx < 10 km, dt < 3 h)** selects **3,473 matchups
from 628 floats**, up from 2,710 at dt < 2 h. The dx cut still removes
nothing, because the pipeline only builds matchups within 5 km.

On the colour scale:
- **81 profiles have no CHLA at all.** They are drawn as small grey dots
  underneath, with a legend entry, so every matchup appears.
- **150 sit at the bottom of the scale.** 80 have CHLA ≤ 0 and 70 have
  0 < CHLA < 0.01. The lower arrow covers them all.
- **24 have CHLA > 3** and take the top colour.
- Median CHLA is 0.10 mg m⁻³, and the 99th percentile is 2.5.

**Note:** cartopy downloaded Natural Earth's 110 m ocean shapefile on the
first run (one-time, cached).

#### Questions for JXP (prompt 2)

5. **Q5: Pale low-Chl points.** The lowest end of `algae` is a very pale
   green. Points below about 0.03 mg m⁻³ blend into the pale-blue ocean,
   even with their thin dark edge (subtropical gyres, e.g. the South
   Pacific). Options:
   - (a) A white ocean fill.
   - (b) Start the colour map about 15 % in, so the palest colour is a
     light green, not near-white.
   - (c) Leave it.

   *(My recommendation: (b). It keeps the land/ocean contrast.)*

   **A:** It is fine

6. **Q6: The centre longitude.** The map is centred on 0°. The Pacific is
   split at the edges, and many matchups sit near the dateline (central
   and western Pacific). Would a Pacific-centred map
   (`central_longitude=-160` or 180) suit the talk better?

   **A:** Yes, make it Pacific-centred.

#### Prompt 3: Pacific-centred map

*Response to Matchups prompt 3 (Claude Opus 5.5, 2026-11-21).*

- **Q5:** the colour scale is unchanged (`algae` over its full range).
- **Q6:** the map is now Pacific-centred. It uses
  `Mollweide(central_longitude=CENTRAL_LON)`, with `CENTRAL_LON = -155`
  as a constant and a `central_lon` argument.
  - **Why −155:** I counted the matchups near each candidate seam. A seam
    at 25°E (through the Aegean, Libya and South Africa) has only 4
    matchups within 2° and 11 within 5°.
  - Centring on 180° would put the seam at 0°, through the North Atlantic
    and the western Mediterranean: 36 matchups within 2°, 150 within 5°.
    Centring on −160 puts it at 20°E: 73 within 2°.
  - The western and central Mediterranean now sits at the right edge, and
    the far eastern Mediterranean and the Black Sea at the left.

No new questions.

## Logs

### 2026-11-21 (Matchups prompt 1: matchup and adjusted-Chl data confirmed for the global map; questions raised before coding)

I confirmed that the live v2.1 DB (`$PAB_DATA_DIR/v2/pab.db`) has
everything the map needs, with three joins on `profile_id`:
- `matchups`: `distance_km`, and `dtime_hours` stored as |Δt|;
- `profiles`: latitude and longitude;
- `mld_summary.chla_adjusted`: the mixed-layer mean of `CHLA_ADJUSTED`,
  plus `chla_data_mode`.

Cartopy 0.25 is in ocean14, so the land mask is available, and
`plot_global_maps._base_map()` can be reused.

Findings:
- `matchup_summary.parquet` is not in `v2/` yet; only the copy in
  `s3_stage_v21_20261119/` exists. Its `chla_argo` column is the raw
  mixed-layer CHLA, not the adjusted value.
- dx < 10 km and dt < 2 h selects 2,710 matchups from 555 floats. The dx
  cut is non-binding, because the pipeline caps matchups at 5 km.
- 2,529 of those have adjusted Chl, and 2,464 have adjusted Chl > 0. The
  missing ones are mostly R-mode profiles (93) and profiles with no data
  mode (74).
- Adjusted Chl has a median of 0.059 mg m⁻³ and a 1–99 % range of
  0.004–2.0. It is a median 0.62× the raw value.

Wrote Q1–Q4 in "Q&A/Matchups": how to handle matchups without adjusted
Chl, the colour scale, reusing vs copying `_base_map`, and the file name,
size and title. No code was written yet, as the prompt asked.

### 2026-11-21 (Matchups prompt 2: fig_global.py written; first draft of the global matchup map coloured by raw Argo Chl)

Created `papers/bbp/talks/AWOC2026/fig_global.py`.
- Imports sit at the top, and `main()` calls two functions:
  - `load_matchups()` joins `matchups`, `profiles` and `mld_summary` on the
    live v2.1 DB;
  - `fig_global_matchups()` draws the map.
- Applied the answers:
  - Q1: raw mixed-layer CHLA;
  - Q2: log10 from 0.01 to 3 mg m⁻³, cmocean `algae` (already installed in
    ocean14);
  - Q3: a local copy of `_base_map`;
  - Q4: 12 × 6 in at 200 dpi, a title, points drawn in order of Chl.
- Used the new definition, dx < 10 km and dt < 3 h. It gives 3,473
  matchups from 628 floats. The dx cut is non-binding, because the
  pipeline caps matchups at 5 km.
- Of those, 81 have no CHLA and are drawn as grey dots. 80 have CHLA ≤ 0
  and are clipped to the lower end of the scale.

Rendered `talks/AWOC2026/fig_global_matchups.png` and inspected it.

Added Q5 (pale low-Chl points against the ocean fill) and Q6 (a
Pacific-centred projection).

### 2026-11-21 (Matchups prompt 3: global matchup map made Pacific-centred)

Applied Q5 (keep the colour scale) and Q6 (Pacific-centred) in
`talks/AWOC2026/fig_global.py`. Added a `CENTRAL_LON = -155` constant and a
`central_lon` argument to `fig_global_matchups()`.

I chose the seam by counting matchups within ±2° and ±5° of each candidate
seam longitude. 25°E is the cleanest, with 4 and 11 matchups. The seam at
0° that a 180° centre gives has 36 and 150.

Re-rendered `fig_global_matchups.png` and inspected it. No new questions.

### 2026-12-08 (Differential prompt 1: δ metric identified, data confirmed for a global δ map; questions raised before coding)

The metric in `fig_bbp_differential_adg.png` comes from
`fig_bbp_h2h.fig_bbp_differential_adg()`:
δ = 100 (PACE − Argo) / Argo. PACE is the v2.1 BING `b_bp(700)` posterior
median; Argo is the mixed-layer `mld_summary.bbp700`. I plan to reuse that
module's `load_matchups()` and `delta()`, adding positions from `profiles`,
so the map's sample matches the scatter plot. That sample is 3,180
matchups from 613 floats, all with positions, with float 5907147 masked.

Findings:
- δ is skewed. Its median is +32 % and its 5–95 % range is −66 to +246 %;
  25 % of the matchups have PACE > 2× Argo.
- There is a modest latitudinal signal. The median δ is about +55 % at
  10–30° in both hemispheres and +15 to +22 % poleward of 30–50°. Float
  medians vary from −20 to +139 % (10–90 %), with a within-float IQR of
  about 41 %.
- Overplotting is mild: 1,830 one-degree cells are occupied, and only 64
  hold 5 or more matchups.
- I found two inconsistencies in the existing δ figure and did not change
  them. The docstring says `/ PACE` where the code uses `/ Argo`, and the
  annotation gives the median and IQR as fractions on a percent axis.

Wrote Q1–Q6 in "Q&A/Differential": the colour map, the scale and range
(the skew), the drawing order, off-scale points, the layout, and an
optional latitude panel. No code was written yet, as the prompt asked.

### 2026-12-08 (Differential prompt 2: global map of the b_bp(700) δ, coloured on a diverging scale)

Added `load_bbp_delta()` and `fig_global_bbp_delta()` to
`papers/bbp/talks/AWOC2026/fig_global.py`, and `main()` now writes both
global maps. The loader imports `fig_bbp_h2h`, which sits in the same
directory, and reuses its `load_matchups()` and `delta()`. So the map has
the same sample and metric as `fig_bbp_differential_adg.png`: 3,180
matchups from 613 floats, with 5907147 masked. It adds positions from
`profiles`.

Applied Q1–Q6:
- cmocean `balance`, linear from −100 to +200 % with a `TwoSlopeNorm`
  centred on 0;
- a seeded random drawing order;
- every point drawn, with 258 (δ > 200 %) clipped to the top colour (an
  upper arrow only, since δ ≥ −100);
- the Mollweide map centred on −155°, with no title and no extra panel.

Rendered `talks/AWOC2026/fig_global_bbp_delta.png` and inspected it. The
median δ is +31.5 %.

Raised Q7–Q10:
- whether to keep the median annotation;
- the colour-bar spacing, which is uneven across 0;
- near-zero δ dots that vanish against the pale ocean;
- the fraction-vs-percent mismatch in the δ scatter figure, which is now
  visible next to this map.

### 2026-12-08 (Differential prompt 3: darker dot edges on the δ map)

Applied Q9 (b) in `papers/bbp/talks/AWOC2026/fig_global.py`: the δ-map
dots now have a 0.45 pt edge in `#333333cc`, set by the new constants
`DELTA_EDGE` and `DELTA_EDGE_LW`. Before, the edge was 0.2 pt in
`#33333355`. The near-white dots near δ = 0 (where PACE and Argo agree)
now stand out from the pale ocean. The change applies only to the δ map.

Q7 (keep the median), Q8 (the colour-bar spacing) and Q10 (leave the δ
scatter figure) needed no change. Re-rendered
`fig_global_bbp_delta.png` and inspected it. No new questions.

### 2026-12-08 (Chl prompt 1: PACE vs Argo Chl data confirmed for a global difference map; questions raised before coding)

Argo Chl is the raw mixed-layer CHLA on `fig_global_matchups.png`. PACE Chl
is the BING posterior median `BING_ExpBPow_chl`. That is the only PACE Chl
in the v2.1 DB and in `matchup_summary.parquet`; there is no OCI
`chlor_a`.

Of the 3,473 map matchups, 3,369 have both values, and 3,289 have both
values > 0 (80 have CHLA ≤ 0).

Findings:
- The median PACE/Argo is 1.18. 28 % of the matchups are above 2×, and
  17 % are below ½.
- The relative difference δ is extreme, with a 99th percentile of
  +1,327 %, because Chl spans decades and CHLA can be tiny. I suggested a
  log-ratio colour scale instead of the b_bp map's δ %.
- There is a strong latitudinal pattern. PACE/Argo is about 2 at 10–30°N
  and 1.4 at 10–30°S, but 0.5–0.9 poleward of 30–50° and at high
  latitudes.
- 233 matchups have BING Chl < 0.01 against an Argo median of 0.067. This
  looks like BING sometimes collapsing Chl to its floor.
- Against `chla_adjusted`, the median ratio would be 2.0 instead of 1.18.
- Float 5907147, masked on the b_bp slides, has 156 matchups here, with
  normal-looking Chl.

Wrote Q1–Q6 in "Q&A/Chl": raw vs adjusted, the metric and scale, invalid
ratios, float 5907147, the BING low-Chl tail, and the style. No code was
written yet, as the prompt asked.

### 2026-12-08 (Chl prompt 2: answers reviewed; sample recomputed with adjusted CHLA; follow-up questions)

Read the answers to Q1–Q6: adjusted CHLA, log10(PACE/Argo) on ±1 dex, no
floor (drop invalid ratios), keep 5907147, keep the low BING Chl points,
and match the b_bp δ-map style. As the prompt asked, no code was written.

Recomputed the sample with `chla_adjusted`. It has 3,148 matchups from 604
floats (3,137 A-mode, 11 D-mode). That drops 230 with no adjusted CHLA,
73 with adjusted CHLA ≤ 0, and a few without a BING fit.

Against adjusted CHLA, the median PACE/Argo is 2.02. Against raw, on the
same sample, it is 1.19. 51 % of the matchups have PACE > 2× Argo, and
14 % saturate the ±1 dex scale. The excess is largest in the subtropics:
about 4× at 10–30°N and 3× at 10–30°S. North of 50°N the median is 0.93.

287 matchups have 0 < adjusted CHLA < 0.01 mg m⁻³, against 69 for raw.

Wrote Q7–Q10 in "Q&A/Chl":
- keep the colour scale centred on a ratio of 1, so the map is mostly red;
- raw vs adjusted on the matchup map vs this map;
- the very low adjusted CHLA values;
- the colour-bar label and the annotation.

### 2026-12-08 (Chl prompt 3: global map of the PACE/Argo Chl ratio)

Added `load_chl_ratio()` and `fig_global_chl_delta()` to
`papers/bbp/talks/AWOC2026/fig_global.py`, and `main()` now writes all
three global maps.
- PACE Chl is the BING `BING_ExpBPow_chl` from the successful v2.1 fit.
  Argo Chl is `mld_summary.chla_adjusted`.
- Matchups with no adjusted CHLA, adjusted CHLA ≤ 0 or no BING fit are
  dropped, with no floor. Float 5907147 and the low BING Chl are kept.
- The colours are the ratio on a cmocean `balance` `LogNorm` from 0.1 to
  10, centred on 1. The style is the same as the b_bp δ map: a seeded
  random order, darker edges and no title. The colour bar reads
  "PACE / Argo Chl (adjusted)", and the lower-left note gives N and the
  median.

Rendered `talks/AWOC2026/fig_global_chl_delta.png` and inspected it. It has
3,148 matchups from 604 floats, with a median PACE/Argo of 2.02; 194 are
below 0.1 and 239 above 10. Red dominates the subtropical gyres and the
northern Indian Ocean. Neutral and blue points sit at high northern
latitudes. The matchup map is unchanged (Q8). No new questions.
