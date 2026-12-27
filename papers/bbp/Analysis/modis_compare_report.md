# PACE against Aqua MODIS at the BGC-Argo matchups

*PAB v2.1, PACE OCI L2 OC_AOP V3.2 against Aqua MODIS L2 OC R2022.0.3.
Report on the work in `papers/bbp/prompts/modis_compare.md`, 26 December
2026. It follows [`additive_offset_report.md`](additive_offset_report.md),
which found the offset, and
[`atmospheric_corrections_report.md`](atmospheric_corrections_report.md),
which looked for its cause.*

## Summary

**The question.** Near the backscatter direction, PACE's Rrs carries an
additive offset with a steep blue spectrum. We ask whether Aqua MODIS sees
the same thing at the same matchups:

1. Does MODIS show similar offsets to PACE in the blue?
2. Does MODIS show high Rrs near 650 nm?

We compare the two sensors at 834 matchups. The water is the same for
both, so it cancels in PACE − MODIS. The main number is **ΔD**: the
median of PACE − MODIS near PACE's backscatter (`back` < 20°, 177
matchups) minus that far from it (`back` > 50°, 187 matchups).

**Goal 1, the blue: no, MODIS does not show the same offset.**

- **PACE − MODIS rises near PACE's backscatter at every band:** ΔD = 81,
  55, 36, 24 and 18 × 10⁻⁵ sr⁻¹ at 412, 443, 488, 531 and 547 nm, with a
  power-law index of −5.1 (§3).
- **So at least part of the offset follows PACE's view and is not in the
  water.** That MODIS sees all of it is excluded at 95 % at every band.
- **How much MODIS shares is not settled.** The best estimate is 25–40 %.
  Neither zero nor about two thirds is excluded.
- **ΔD survives the tests we made:** a correction for the MODIS scan, a
  separate level for each quarter, the two full years taken apart, and
  the removal of flagged pixels (§4). Its size is good to about 30 %.
- **One dependence is not explained:** ΔD falls to about half or less
  where MODIS itself looks more than 40° away from backscatter.

**Goal 2, the red: MODIS gives no support for an Rrs that is high at every
geometry.**

- **Near backscatter PACE is higher relative to MODIS,** by ΔD = 4.0 at
  667 nm and 3.1 × 10⁻⁵ sr⁻¹ at 678 nm. This is the size of PACE's own
  offset there (4.7), seen at 2 to 2.5 σ (§5).
- **Far from backscatter** PACE / MODIS is 1.03 at 667 nm and 0.92 at
  678 nm.
- MODIS has no ocean band between 547 and 667 nm, so 650 nm itself is not
  tested.

**What it says about the cause.**

- **The retrieved aerosol does not account for ΔD** (§6).
- **The offset does not come from the way PACE chooses its aerosol
  model.** PACE uses spectral matching and MODIS the multi-scattering
  epsilon. With MODIS's option, `l2gen` keeps 84–100 % of the offset of
  PACE at 442 nm in the four pairs that have one (§7).
- **MODIS shows no such offset near its own backscatter** (§10). This is
  the test that ΔD cannot make: MODIS is mostly not near its backscatter
  when PACE is near its own (53 of 177), so a fault shared by both, acting
  at each sensor's own angle, would give the same ΔD. With the water
  cancelled MODIS is low there, or, with its scan in the fit, consistent
  with zero.
- **This speaks against a fault that the two sensors share,** and for one
  on PACE's side. An offset like PACE's is excluded for MODIS at 95 % at
  412, 531, 667 and 678 nm, also with the scan in the fit. At 443, 488 and
  547 nm that depends on how the scan is treated. It is not proof, because
  `back` and the place in the scan can hardly be separated for MODIS.

**MODIS is degraded in the whole PACE period.** NASA states this from
early 2023 on. An error of MODIS that is the same near and far cancels in
ΔD, so the main result does not rest on the level of MODIS. An error that
changes along the MODIS scan does not cancel fully, and we do see
PACE − MODIS change along that scan. The absolute levels above are
relative to a degraded sensor (§8).

**No `f` for MODIS.** The Rayleigh tables of MODIS are not installed on
`profx`, and only 8 near-far pairs exist (§9, §11).

## 1. Sample and its losses

- **PACE:** the Matchup Sample (|Δt| ≤ 3 h, Δx < 3 km, unflagged, without
  float 5907147) before 1 March 2026: 2,175 matchups. Matchup 2903938/55
  is left out, because the revised float position is 24 km from the PACE
  pixel.
- **MODIS:** Aqua only, L2 OC, all files R2022.0.3. The pixel is the
  unflagged one nearest to the float, within 3 km and 4 h of it, and
  within 3 km of PACE's pixel.

| step | all | near (< 20°) | 20–50° | far (> 50°) |
|---|---|---|---|---|
| sample | 2,174 | 472 | 1,205 | 497 |
| a granule found | 1,953 | 418 | 1,095 | 440 |
| scan line within 4 h | 1,900 | 407 | 1,063 | 430 |
| unflagged pixel within 3 km of the float | 851 | 179 | 482 | 190 |
| and within 3 km of PACE's pixel | **834** | **177** | **470** | **187** |

- **Flags are the main loss,** mostly cloud, high light and glint.
- **The fraction kept is the same in the three groups** (38–39 %), so the
  selection does not favour near or far.
- By year: 354 in 2024, 433 in 2025 and 47 in January–February 2026.
- The 834 matchups come from 293 floats. Only 8 floats have at least 3
  near and 3 far.
- **Typical separation** (medians): Aqua passes 1.6 h after PACE, and the
  two pixels are 0.9 km apart.

## 2. Method

- **Bands:** 412, 443, 488, 531, 547, 667 and 678 nm. PACE is averaged
  over the in-band response of each MODIS band. The land bands (469, 555,
  645 nm) are stored and not used.
- **D** = PACE − MODIS Rrs at one matchup. **ΔD** = median D near − median
  D far.
- **PACE's offset** = PACE's median Rrs near − far, on the same matchups.
  In the pooled sample it holds differences of the water: the Argo
  chlorophyll is 0.06 mg m⁻³ near and 0.10 far. ΔD does not.
- **Three cases per band,** judged on 95 % ranges: PACE only (ΔD equals
  PACE's offset), MODIS sees it (ΔD is zero), or in part.
- **MODIS's own angles** are computed from the scan geometry, since the L2
  file has none. `back` agrees with NASA's geolocation within 0.16° at ten
  test pixels.
- **Ranges** are bootstrap 16–84 % unless stated. All Rrs differences are
  in 10⁻⁵ sr⁻¹.

![Angles of the two sensors](../figs/fig_modis_geom.png)

*Figure 1 (`modis_geom.py`). `back` of MODIS, and against that of PACE.*

The two angles are only weakly linked (Spearman 0.18), which allows the
two sensors to be separated. Of the 177 PACE-near matchups, 53 are near
for MODIS too.

## 3. The blue: PACE − MODIS against PACE's `back`

![PACE − MODIS against back](../figs/fig_modis_back.png)

*Figure 2 (`modis_compare.py back`).*

| band | D near | D far | **ΔD** | PACE's offset | D far, % of MODIS |
|---|---|---|---|---|---|
| 412 | 65 (60, 79) | −16 (−27, −3) | **81 (67, 98)** | 171 (116, 211) | −2.4 |
| 443 | 34 (30, 38) | −22 (−27, −12) | **55 (44, 63)** | 139 (84, 184) | −3.6 |
| 488 | 33 (29, 38) | −3 (−6, −1) | **36 (31, 41)** | 94 (63, 108) | −0.5 |
| 531 | 24 (21, 28) | 0 (−5, 6) | **24 (18, 30)** | 37 (32, 42) | 0.1 |
| 547 | 19 (17, 22) | 0 (−1, 3) | **18 (15, 22)** | 28 (23, 34) | 0.2 |

- **Case 2, MODIS sees the same offset, is excluded at every band,** both
  pooled and per float.
- **Case 1 or 3 cannot be told apart.** Within 135 floats, at equal Argo
  chlorophyll and bbp, MODIS carries this share of PACE's offset:

| band | PACE's offset | PACE − MODIS part | MODIS part | share of MODIS (95 % range) |
|---|---|---|---|---|
| 412 | 101 (75, 124) | 72 (54, 92) | 29 (−1, 55) | 0.28 (−0.44, 0.62) |
| 443 | 80 (61, 95) | 49 (36, 64) | 31 (8, 49) | 0.39 (−0.19, 0.69) |
| 488 | 55 (45, 63) | 37 (28, 47) | 18 (4, 29) | 0.33 (−0.20, 0.63) |
| 531 | 35 (29, 39) | 26 (19, 34) | 9 (−1, 16) | 0.25 (−0.34, 0.67) |
| 547 | 29 (23, 33) | 19 (14, 26) | 9 (1, 16) | 0.33 (−0.22, 0.75) |

- **The level:** far from backscatter the sensors agree within 4 % at 412
  and 443 nm and within 0.5 % at 488–547 nm.
- **The spectrum:** the index of ΔD is −5.1 (−5.6, −4.6), as steep as
  PACE's own offset (−6.6; −7.5, −4.7).
- **One matchup scatters by more than ΔD** (1σ of D far is 113 at 412 nm
  and 32 at 547 nm), so the result rests on medians of many.

## 4. What ΔD depends on

| ΔD | 412 | 443 | 488 | 531 | 547 |
|---|---|---|---|---|---|
| as in §3 | 81 (68, 98) | 55 (44, 63) | 36 (31, 41) | 24 (18, 30) | 18 (15, 22) |
| corrected for the MODIS scan | 72 (55, 85) | 49 (39, 59) | 33 (27, 39) | 23 (18, 27) | 20 (13, 22) |
| scan and quarter together | 77 (59, 86) | 56 (47, 66) | 35 (30, 41) | 23 (19, 28) | 18 (14, 22) |
| no MODGLINT, PRODWARN, HIPOL | 107 (87, 123) | 73 (59, 85) | 46 (41, 55) | 31 (22, 40) | 25 (21, 28) |
| 2024 | 97 (70, 113) | 59 (44, 76) | 35 (26, 41) | 25 (16, 30) | 15 (7, 19) |
| 2025 | 81 (60, 99) | 52 (42, 65) | 41 (29, 49) | 27 (13, 36) | 22 (16, 28) |
| **MODIS `back` > 40°** (58 / 114) | **48 (25, 71)** | **28 (9, 43)** | **18 (7, 26)** | **14 (1, 19)** | **4 (−4, 12)** |

![D against other quantities](../figs/fig_modis_depend.png)

*Figure 3 (`modis_depend.py`). D against six other quantities, near and
far.*

- **MODIS's own geometry is the one dependence seen at all bands.** It
  was expected to work the other way: an offset of MODIS near its own
  backscatter would make ΔD too small, and the cut should have raised it.
- **It goes with the place in the MODIS scan.** D falls along the scan by
  52, 42, 25, 30 and 17 from start to end. The fall is 88 at 412 nm for
  the near matchups and 14 for the far ones, so it is not a plain error
  of the MODIS scan, and correcting for one does not remove the
  dependence.
- **Aqua − PACE in hours** matters at 531 and 547 nm. It is linked to the
  place in the scan (Spearman −0.60) and may be the same effect.
- **No change larger than the ranges** with Argo chlorophyll, the solar
  zenith and the distance between the pixels.
- **Argo bbp(700):** ΔD ∝ bbp^k with k = 0.4 to 0.9 (± 0.3 to 0.4). This
  sample excludes neither an additive nor a proportional difference.

## 5. The red: 667 and 678 nm

![PACE and MODIS in the red](../figs/fig_modis_red.png)

*Figure 4 (`modis_red.py`).*

| | 667 | 678 |
|---|---|---|
| **ΔD** | **4.0 (1.5, 5.5)** | **3.1 (2.1, 4.4)** |
| PACE's offset | 4.7 (3.1, 5.8) | 4.7 (3.0, 5.7) |
| MODIS's offset | 1.4 (−0.6, 1.8) | 0.2 (−0.8, 1.8) |
| D far | 1.1 (0.3, 2.0) | −1.8 (−2.6, −1.2) |
| PACE / MODIS, far | 1.03 | 0.92 |
| 1σ of D, one matchup | 10.3 | 8.5 |

- **The red offset is PACE's in the pooled sample.** Within floats MODIS
  shares 26 % and 38 %, with 95 % ranges that hold zero and more than
  half.
- **It is at the limit of the noise.** A 3σ detection of an offset of 4
  needs 189 and 127 matchups per group; there are 177 and 187. Shuffling
  the labels gives p = 0.006 and 0.02.
- **It does not hold in every subset.** ΔD(667) is 0.7 (−1.1, 5.0) in
  2024 and 5.4 (3.5, 7.8) in 2025, and it is not seen where MODIS `back`
  is above 40°.
- **The fluorescence does not make it:** MODIS `nflh` is 0.070 near and
  0.066 far.

## 6. The aerosol products

![Aerosol products of the two sensors](../figs/fig_modis_aerosol.png)

*Figure 5 (`modis_aerosol.py`).*

- **The exponents are comparable** (443 to 865 nm in both). The two
  sensors use the same 80 model names but choose among them differently
  (`aer_opt` −18 for PACE, −17 for MODIS).
- **PACE's Ångström exponent rises by 0.34 within floats toward its
  backscatter,** as found before. MODIS at the same matchups gives 0.10
  (−0.15, 0.16).
- **MODIS's exponent rises by 0.90 toward its own backscatter,** while
  PACE's at the same matchups stays flat. The aerosol retrieval depends
  on the viewing angle in both sensors.
- **D goes with the difference of the exponents from matchup to matchup**
  (D(443): partial ρ = −0.22 at fixed `back`) and not with that of the
  optical thickness (+0.02).
- **ΔD does not come from it.** With both aerosol differences in the fit,
  ΔD(443) is 51 against 55. Among matchups with similar aerosol it is 69.

## 7. PACE with MODIS's choice of aerosol model

§6 left one way for the aerosol step to make an offset in PACE alone: the
spectral matching (`aer_opt` −18). We ran `l2gen` on both cycles of the
six pairs of `atmospheric_corrections_report.md` §11 with −17, all else as
NASA has it (`modis_aeropt.py`). Two repeats with −18 return the stored
baseline exactly.

Near minus far, at 442 nm and in the red:

| pair | 442 nm, −18 | 442 nm, −17 | removed | 672 nm, −18 | 672 nm, −17 |
|---|---|---|---|---|---|
| 3902641/33–32 | 182 | 160 | 12 % | 28 | 22 |
| 3902641/41–40 | 149 | 125 | 16 % | 23 | 15 |
| 1902605/309–221 | 216 | 210 | 3 % | 18 | 17 |
| 2902882/96–95 | 196 | 196 | 0 % | 4 | 4 |
| 5905505/206–236 (no offset) | −50 | −61 | – | −10 | −13 |
| 2902882/113–112 (no offset) | 17 | 31 | – | −7 | −2 |

- **The offset stays.** MODIS's option takes away 0–16 % at 442 nm and
  0–33 % at 672 nm in the four pairs that have one.
- **The two pairs without an offset change by 12–14,** with either sign.
  That is the size of what the choice of the model does here.
- **So the spectral matching is not the cause.** The aerosol tables of
  OCI are the same in both runs, and are not tested by this.
- These are six pairs of four floats, chosen for a large bbp ratio. They
  are not a sample.

## 8. The degradation of MODIS

**What NASA states.** NASA's pages refused our automated reads. The
points below are from search summaries of them, and the wording should be
checked in a browser before it is quoted.

- MODIS ocean colour products are degraded from early 2023, and worsen
  with time. The cause given is the orbit drift of Aqua, which makes the
  calibration harder to track
  ([notice](https://www.earthdata.nasa.gov/data/alerts-outages/degraded-quality-modis-ocean-color-products)).
- NASA has recalibrated since:
  [R2022.0.1](https://oceancolor.gsfc.nasa.gov/data/reprocessing/r2022.0.1/aqua/),
  [R2022.0.2](https://oceancolor.gsfc.nasa.gov/data/reprocessing/r2022.0.2/aqua/)
  (against NOAA-20 VIIRS) and
  [R2022.0.3](https://www.earthdata.nasa.gov/data/alerts-outages/aqua-modis-mini-reprocessing-r2022.0.3),
  which is the version of every file used here.

**All of the PACE period is inside the degraded period.** A cut to the
first year or two would not avoid it, so none was made.

**What we find against date.**

![Far matchups against date](../figs/fig_modis_date.png)

*Figure 6 (`modis_depend.py`). D of the far matchups.*

- **From year to year the level hardly moves:** D far at 412 nm is −21
  (−33, −4) in 2024 and −6 (−23, 12) in 2025.
- **From quarter to quarter it moves by as much as ΔD,** from −91 (April
  to June 2025) to +32 at 412 nm. Near and far move together, so ΔD does
  not follow.
- **There is no steady trend.** This is a description and not a test. A
  degradation that is constant over these two years would not show, and
  a drift of PACE could not be told from one of MODIS.

**What it means for each conclusion:**

| conclusion | effect of the degradation |
|---|---|
| ΔD in the blue (§3) | an error equal near and far cancels, and so does a drift. An error along the scan does not cancel fully; correcting for it changes ΔD by about 10 % |
| the share of MODIS, 25–40 % | weak: a scan error of MODIS enters directly |
| ΔD in the red (§5) | as in the blue, but the signal is small, so less is needed to change it |
| the level, PACE / MODIS | **relative only:** it says how the two compare, not which is right |
| ΔD falls with MODIS `back` (§4) | could be a scan-dependent error of MODIS; the fall is the same in 2024 and 2025, so it is not growing |
| the aerosol of MODIS (§6) | the calibration of its two NIR bands enters; not tested |
| PACE with `aer_opt` −17 (§7) | none: no MODIS data are used |
| no offset of MODIS near its own backscatter (§10) | **strong:** a scan error of MODIS enters directly, and could hide an offset |

## 9. The count of MODIS pairs

A pair is one near and one far cycle of one float in **MODIS's own**
`back`, with the limits F11 of `f_estimates.md` (`modis_pairs.py`):

| limit, applied in order | combinations | near cycles |
|---|---|---|
| near < 20° and far > 40° | 742 | 110 |
| far > 50° | 568 | 101 |
| Argo bbp(700) within 20 % | 149 | 65 |
| Argo chlorophyll within 25 % | 42 | 30 |
| at most 30 days apart | 9 | **8** |

- **8 pairs from 4 floats,** with 5 distinct far cycles. This is below
  the 15 agreed. §10 therefore uses all matchups and not the pairs.
- **8 floats have at least 3 near and 3 far;** 40 have at least one of
  each.
- **The days apart is the limit that costs most.** Without it there are
  30 pairs. Without any other single limit there are 12 to 14.
- The same limits in PACE's `back` give 35 pairs on these 834 matchups.

## 10. MODIS near its own backscatter

![MODIS near its own backscatter](../figs/fig_modis_offset.png)

*Figure 7 (`modis_offset.py offset`). Left: near minus far within floats,
each sensor in its own `back`, and PACE at the matchups of MODIS (grey).
Middle and right: MODIS − PACE against MODIS's `back` and along its scan.*

MODIS is near its own backscatter in 170 matchups and far in 349. Near
minus far within floats (median over 40 floats with one of each):

| | 412 | 443 | 488 | 531 | 547 | 667 | 678 |
|---|---|---|---|---|---|---|---|
| MODIS | 157 (123, 191) | 130 (90, 143) | 58 (46, 78) | −8 (−17, 2) | −5 (−11, 7) | −1.8 (−5.7, 0.0) | −2.2 (−4.1, 0.1) |
| **PACE at the same matchups** | 133 (95, 166) | 88 (61, 133) | 53 (40, 67) | 25 (10, 31) | 24 (8, 27) | 3.0 (−0.7, 4.0) | 1.2 (−0.9, 3.5) |
| MODIS − PACE | −43 (−52, −35) | −35 (−51, −27) | −11 (−24, −7) | −22 (−34, −16) | −15 (−16, −11) | −5.3 (−5.9, −3.9) | −4.9 (−6.6, −4.5) |

- **MODIS rises in the blue, and so does PACE at the same matchups.** So
  the rise is mostly the water: the near matchups have half the Argo
  chlorophyll of the far ones, and a higher sun.
- **At equal Argo chlorophyll and bbp the rise of MODIS is gone:** 9 (−11,
  29), 8 (−8, 20) and 4 (−7, 11) at 412, 443 and 488 nm, and −18 (−25,
  −13) and −5 (−11, −1) at 531 and 547 nm.

**Both sensors in one fit.** PACE − MODIS within floats, on near and
between of both sensors, so the water cancels. The 95 % range is in square
brackets:

| near its own backscatter | 412 | 443 | 488 | 531 | 547 | 667 | 678 |
|---|---|---|---|---|---|---|---|
| PACE | 68 [31, 107] | 42 [14, 72] | 32 [12, 51] | 21 [6, 36] | 16 [3, 28] | 5.4 [0.9, 9.4] | 3.9 [−0.2, 7.5] |
| **MODIS** | −53 [−88, −16] | −37 [−62, −11] | −18 [−34, −3] | −29 [−39, −17] | −16 [−24, −8] | −4.9 [−7.9, −2.4] | −5.4 [−8.2, −3.2] |
| PACE, MODIS scan in the fit | 71 [35, 111] | 45 [18, 74] | 34 [14, 53] | 22 [7, 36] | 17 [4, 28] | 5.7 [1.1, 9.9] | 4.1 [−0.1, 7.9] |
| **MODIS, scan in the fit** | −18 [−76, 48] | 7 [−33, 52] | 16 [−10, 43] | 2 [−14, 19] | 3 [−11, 17] | −3.7 [−8.1, 0.4] | −4.7 [−8.8, −1.0] |
| MODIS − PACE, scan in the fit | −90 [−145, −25] | −39 [−81, 8] | −18 [−45, 10] | −20 [−38, −1] | −14 [−30, 3] | −9.4 [−15.3, −3.1] | −8.9 [−14.2, −3.3] |

- **PACE's offset is the same with or without the MODIS scan.**
- **Without the scan, MODIS is low near its backscatter at every band.**
  An offset like PACE's is excluded at all seven.
- **With the scan, MODIS's own offset is consistent with zero** at all
  bands but 678 nm, where it is slightly low. An offset like PACE's is
  still excluded at 412, 531, 667 and 678 nm, but not at 443, 488 and
  547 nm.
- **The scan and `back` can hardly be separated for MODIS.** In the first
  third of the scan there are 159 near and 4 far matchups, in the last
  third none and 217. Only the middle third has both (11 and 128), and it
  gives −30 (−50, 26) at 412 nm and +25 (8, 46) at 443 nm. So the lines
  with the scan rest on the smooth curve assumed for it.
- **MODIS carries no offset, so it has no index to quote,** and the bins
  of Argo bbp(700) show none: the near minus far of MODIS changes sign
  from bin to bin (−95, +197 and −110 at 412 nm), which is the water.

**For the 8 floats with at least 3 near and 3 far,** PACE in its own
`back` gives 52 (46, 59) at 531 nm and 47 (40, 50) at 547 nm, where the
water changes little. MODIS in its own gives −19 (−20, 7) and −8 (−14, 8).

## 11. The MODIS pairs, without `f`

`f` needs the Rayleigh radiance of MODIS. The tables are not installed on
`profx`, and we decided not to install them, because the pairs are too few
and too noisy. So no `f_443` or `f_fit` was computed. Only the offsets of the
pairs are given (`modis_offset.py pairs`).

| | pairs | 412 | 443 | 547 | 1σ at 412 |
|---|---|---|---|---|---|
| MODIS, real pairs | 8 | −164 (−252, −86) | −177 (−209, −121) | −54 (−62, −48) | 297 |
| PACE at the same matchups | 8 | 26 (−28, 70) | 23 (13, 50) | 17 (9, 31) | 77 |
| MODIS, control pairs | 33 | 16 (−7, 57) | 17 (13, 44) | 12 (−5, 19) | 145 |

- **The pairs show no positive offset of MODIS,** but they carry little
  weight. Four of the eight share one far cycle (4903847/6), where MODIS
  has an unusually high Rrs and a τ(869) of 0.16 against 0.06 for PACE.
  Without them, two of the four left are positive and two negative at
  412 nm.
- **The noise is too large for `f` to help here.** The control pairs
  scatter by 145 at 412 nm, about the size of PACE's offset in a pair.
- PACE's `f` in the same floats (`f_table.csv`), for its own pairs, has a
  median of 2.3 % in 4903847 (8 pairs), 1.6 % in 6990686 (8 pairs) and
  −1.8 % in 6990528 (1 pair). Float 1902692 has none.

## 12. What is not established

- **The cause of the offset.** §10 speaks against a fault that both
  sensors share, and §7 against the way PACE chooses its aerosol model.
  What is left on PACE's side includes the Rayleigh and aerosol tables of
  OCI, its calibration, and its polarization and tilt. Nothing here
  chooses among them.
- **How much MODIS shares.** 25–40 % is the best estimate, and zero to
  two thirds is allowed.
- **Why ΔD depends on the MODIS geometry.** The scan correction, the
  aerosol products and the date do not explain it. Until it is
  understood, the size of ΔD should be quoted with this caveat.
- **Whether MODIS has a small offset of its own at 443–547 nm.** One up to
  about 50 at 443 nm and 17 at 547 nm is allowed when the MODIS scan is in
  the fit (§10).
- **Which sensor is right in absolute terms.**

**Limits of the data:**

- **Seven bands, with a gap from 547 to 667 nm.** The index rests on five
  bands from 412 to 547 nm. The region of 620–650 nm is not seen.
- **No uncertainty in the MODIS files.** Errors are estimated from the
  scatter of the data and are approximate.
- **Two satellites 1–2 h apart.** The sun moves and the water and sky can
  change in between.
- **Pixels of different size and place:** the MODIS pixel grows from 1 km
  at nadir to several km at the edge of the scan, and the two pixels are
  0.9 km apart in the median.
- **Early 2026 is thin:** 12 near and 10 far.
- **Many tests were made.** In §4 about 4 of 80 changes are expected to
  pass at 95 % by chance, and 7 did.

## Files

| item | path |
|---|---|
| granules and pixels (§1) | `papers/bbp/Analysis/py/modis_match.py` (`search`, `report`, `pilot`, `pixels`, `pixels-report`) |
| MODIS angles (§2, figure 1) | `modis_geom.py` (`check`, `add`, `report`) |
| band averages, the table, ΔD (§2, §3, figure 2) | `modis_compare.py` (`rsr`, `build`, `report`, `back`) |
| dependences, date, flags, scan (§4, §8, figures 3 and 6) | `modis_depend.py` |
| the red (§5, figure 4) | `modis_red.py` |
| aerosol products (§6, figure 5) | `modis_aerosol.py` |
| PACE with `aer_opt` −17 (§7) | `modis_aeropt.py` (`run`, `report`) |
| the pair count (§9) | `modis_pairs.py` |
| MODIS near its own backscatter, and the pair offsets (§10, §11, figure 7) | `modis_offset.py` (`offset`, `pairs`) |
| figures | `papers/bbp/figs/fig_modis_geom.png`, `fig_modis_back.png`, `fig_modis_depend.png`, `fig_modis_red.png`, `fig_modis_aerosol.png`, `fig_modis_date.png`, `fig_modis_offset.png` |
| the comparison table (834 matchups) | `$PAB_DATA_DIR/scrutinize/modis_compare/modis_compare_v2.1.csv` |
| MODIS pixels and granules | `modis_pixels_v2.1.csv`, `modis_granules.csv`, in the same folder |
| MODIS pairs and their offsets | `modis_pairs.csv`, `modis_pair_offsets.csv`, in the same folder |
| text reports | `pixels_report.txt`, `back_report.txt`, `depend_report.txt`, `red_report.txt`, `aerosol_report.txt`, `aeropt_report.txt`, `modis_pairs_report.txt`, `offset_report.txt`, `pair_offsets_report.txt`, in the same folder |
| `l2gen` runs with −17 and −18 | `$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/runs/sw_aer17/`, `sw_aer18/` |
| discussion and logs | `papers/bbp/prompts/modis_compare.md` (Q&A/Execution 1–13) |
