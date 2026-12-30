# Cloud near the matchups: does it change the PACE Rrs and bbp?

*PAB v2.1, PACE OCI L2 OC_AOP V3.2 against BGC-Argo. Report on the work in
`papers/bbp/prompts/clouds.md` (Analysis prompts 1–8, run 26–30 December
2026 on the workstation `profx`). It follows
[`f_estimates_report.md`](f_estimates_report.md), which left a cloud lead
open (§6 and §10 there), and
[`atmospheric_corrections_report.md`](atmospheric_corrections_report.md),
which left thin cloud and adjacency untested. Written 30 December 2026.
Every number comes from the text reports listed under Files or from
Q&A/Analysis entries 1–8 of the prompt doc. Where two sources differ, the
machine-written report is used.*

## Summary

**The question.** In the `f` work the cycle with more cloud around it had
the higher Rrs(442). That was found after the fact, as one of 20 extra
tests. We ask whether cloud near a matchup changes the PACE Rrs and the
difference between PACE and Argo bbp(700), by how much, and by which
mechanism: cloud light scattered into the view by air molecules
(*adjacency*), or thin cloud at the pixel that the mask misses (*thin
cloud*).

**What was measured:**

- **Cloud close to a matchup is common.** 62 % of the 2,730 matchups lie
  within 15 km of a pixel flagged `CLDICE`, and 35 % within 5 km (§3).
- **Rrs(442) is higher in the cycle with more cloud around it** (primary
  test P1, on 199 pairs that are new data): ρ = +0.28 (+0.10 to +0.46).
  One standard deviation of the cloud difference moves Rrs(442) by +39
  (+16 to +62) × 10⁻⁵ sr⁻¹ (§5).
- **PACE − Argo bbp(700) is higher near cloud** (primary test P2), for
  `back` 20–40° and > 40°: ρ = −0.31 and −0.33 with the distance to cloud.
  The nearest third of the matchups lies 4.4 and 3.8 × 10⁻⁴ m⁻¹ above the
  farthest third. For `back` < 20° the test is not decided (§5).
- **Argo sees no change of the water in the pairs** (§5).
- **Clear pixels are brighter near cloud, out to about 15 km.** At 3–5 km
  the excess reflectance is about 0.002. It is nearly the same from 442 to
  865 nm: nearly white light (§8).
- **The retrieved aerosol changes with that light** as `l2gen` predicts
  for white light: `angstrom` falls and `aot_865` rises (§9).
- **The near-backscatter offset stays without cloud.** The median `f` is
  +0.99 to +2.20 % in the clearest thirds of the 99 real pairs, against
  +1.39 % for all (§9).

**What was excluded:**

- **Cloud as the cause of the near-backscatter offset** (§9).
- **Molecular adjacency as the only mechanism.** The added light is not
  Rayleigh light: at 865 nm it is 0.8 of its value at 442 nm, where
  Rayleigh light would have 0.06. The aerosol moves in the wrong
  direction, and the shape of the Rrs change excludes it (p = 0.016) (§9).
- **The granule cloud cover as a useful measure.** Cloud near the pixel
  matters far more (§6).

**What is only suggested:**

- **The effect comes from outside the Mediterranean.** P1 has ρ = +0.52
  for 74 pairs elsewhere and +0.09 for the 125 Mediterranean pairs. This
  was found after the results were seen (§5).
- **Thin cloud or haze around the pixel** is the reading that fits most
  tests. But Rrs(442) follows the cloud around the pixel and not the
  excess light measured at the pixel, and the light is 2 to 4 times too
  small for the Rrs change (§9).
- **The two pairs with the largest |`f`|** (+9.9 and −7.9 %) both have
  cloud or haze next to the pixel (§10).

**What is not established.** The mechanism is not decided. Clear pixels
within about 15 km of cloud carry extra, nearly white light. PACE Rrs(442)
and Δbb are higher in cloudy scenes. Molecular adjacency alone does not
explain this. The associations are not shown to be caused by the light:
anything that comes with cloudy scenes could add to them. No distance from
cloud was shown to be safe. A cut at 15 km from cloud keeps 38 % of the
matchups and lowers the median R from 1.28 to 1.04; it was not applied
(§14).

## 1. The question and the terms

**Terms.** These follow `f_estimates_report.md`.

- **`back`**: the angle between the pixel-to-sensor and pixel-to-sun
  directions. `back` = 0 is exact backscatter. Single matchups are given
  in three groups: < 20°, 20–40° and > 40°.
- **R**: PACE bbp(700) / Argo bbp(700). **Δbb**: PACE − Argo bbp(700).
- **`f` pairs**: the 99 *real* pairs (a near-backscatter and a far cycle
  of one float) and the 41 *control* pairs (two far cycles) of the `f`
  work. **`f`** is 100 × the Rrs(442) difference over the Rayleigh
  radiance of the near cycle.
- **New pairs**: 199 pairs of one float at nearly the same `back`, with no
  cycle of the `f` pairs (§4). **These are the new data of this report.**
- **`CLDICE`**, **`STRAYLIGHT`**: bits of the L2 `l2_flags`. Both are in
  the standard mask, so no pixel of the Matchup Sample carries them.
- **Fraction within 50 km**: the share of the pixels within 50 km of the
  fitted pixel that carry `CLDICE`.
- **Δρ**: added top-of-atmosphere reflectance. **`rhot`**: the L1B
  top-of-atmosphere reflectance.
- **Excess**: `rhot` minus the level of the clear pixels of the same
  scene (§8).

**The two mechanisms.**

| | adjacency | thin cloud |
|---|---|---|
| what it is | cloud light scattered into the view by air molecules next to the cloud | cloud, or haze, at the pixel that is below the limit of the mask |
| spectrum of the added light | that of Rayleigh scattering: steep to the blue | white |
| which measure it follows | the cloud around the pixel | the reflectance at the pixel |

**The primary tests** were named before the data were seen (Q&A/Prep
entry 2):

- **P1**, new pairs: the difference of Rrs(442) against the difference of
  the `CLDICE` fraction within 50 km. Expected: ρ > 0.
- **P2**, single matchups: Δbb against the distance to the nearest
  `CLDICE` pixel, in each of the three groups of `back`.

**Every other test is exploratory.**

**The sample.** 2,730 matchups: dt ≤ 3 hr, dx < 3 km, no flagged pixel,
without float 5907147.

**Statistics.** ρ is Spearman's coefficient. Ranges are 95 %, from
resampling whole floats. p-values use the spread of ρ over the same
resamples, and are corrected by Holm inside each block of tests.

## 2. What the literature says

Details and references are in the Context of the prompt doc. What was
read is stated there for each source.

**The masks.**

- **`CLDICE`** is one threshold: a Rayleigh-corrected reflectance above
  0.027 at 870 nm, after removal of the glint.
- **`STRAYLIGHT`** reaches 2 pixels along the scan and 1 scan along the
  track from a bright pixel.
- So an unflagged pixel can lie 2–4 km from flagged cloud.

**Adjacency** (Marshak et al. 2008; Wen et al. 2008; Várnai and Marshak
2009).

- Sunlight reflected by clouds is scattered upward by the molecules in
  the clear column next to them. Over a dark surface this term dominates.
- Over land next to dense cumulus, Δρ is 0.006 to 0.019 at 0.47 µm.
- In MODIS data it reaches about 15 km from clouds.
- It makes the retrieved aerosol look bluer: the Ångström exponent rises.
  Sub-pixel cloud does the opposite.

**Near-cloud effects in ocean colour** (Feng and Hu 2016, MODIS and
SeaWiFS over clear water).

- Next to a cloud edge the radiance at 869 nm rises by 62 % at the first
  pixel, and that at 443 nm by 7.6 %. In radiance the two are about equal.
  That is closer to white than to Rayleigh light (our reading).
- Rrs(443) rises by a few percent. The optical thickness at 869 nm rises,
  and the Ångström exponent **falls**.
- The study does not separate light scattered in the air from stray light
  in the instrument.
- The scatter between cloud patches is far larger than the mean effect.

**What this meant for the tests.** Both mechanisms can be present. The
sign of the change of `angstrom` separates them. The size over the open
ocean was not known.

## 3. The cloud measures and their dependence on the geometry

**The read** (`cloud_flags.py`). For each of the 2,730 matchups,
`l2_flags`, latitude and longitude in a box of 101 × 101 pixels around
the fitted pixel, read remotely. None failed. No measure was compared
with Rrs, R or Δbb at this step.

**The measures,** all from `CLDICE`, in km:

| measure | median | 16–84 % | zero |
|---|---|---|---|
| distance to the nearest `CLDICE` pixel (km; 2,631 with cloud in the box) | 8.2 | 3.3–33.8 | – |
| fraction within 50 km (the measure of P1) | 0.169 | 0.004–0.484 | 326 |
| ring 0–3 km | 0 | 0–0 | 2,333 |
| ring 3–5 km | 0 | 0–0.154 | 1,785 |
| ring 5–10 km | 0.010 | 0–0.277 | 1,288 |
| ring 10–15 km | 0.044 | 0–0.359 | 1,050 |
| ring 15–25 km | 0.103 | 0–0.436 | 701 |
| ring 25–50 km | 0.188 | 0.004–0.516 | 324 |
| weighted sum for adjacency, scale 5 km | 0.038 | 0–0.249 | 700 |

99 matchups have no cloud in the box.

**Cloud close to the matchup is common.**

| cloud within | all | `back` < 20° | 20–40° | > 40° |
|---|---|---|---|---|
| 3 km | 385 (14 %) | 19 % | 14 % | 11 % |
| 5 km | 962 (35 %) | 40 % | 37 % | 31 % |
| 10 km | 1,451 (53 %) | 57 % | 55 % | 49 % |
| 15 km | 1,698 (62 %) | 65 % | 64 % | 59 % |

**The mask.** The smallest distance to cloud is 2.35 km: two scans along
the track. It is the same in every group of `back`. The ring 0–3 km is
therefore nearly empty by construction.

**Against the geometry** (descriptive).

- Against `back` the measures hardly change: ρ = +0.09 for the distance
  in km and 0.00 for the fraction within 50 km.
- Against the pixel size they change more: +0.20 for the distance in km.
  Inside the groups 20–40° and > 40° it is still +0.24 and +0.21. P2 was
  therefore repeated with the pixel size held fixed (§5).

**The measures are not independent.** The fraction within 50 km has
ρ = 1.00 with the ring 25–50 km, 0.88 with the weighted sum and −0.78
with the distance. **P1 mostly measures cloud beyond 25 km.**

**Three limits of the file.** 47 matchups miss more than a quarter of the
50 km disc. For 60 matchups OCI was changing its tilt, and cloud between
the scans is not seen. For 166 the nearest cloud lies farther than the
edge of the box, so a closer one may exist.

**Checks.** The fraction of the whole box equals the value of the `f`
work for all 227 matchups in common. The flags of the fitted pixel equal
those of the aerosol cache for all 2,730.

![The cloud measures](../figs/fig_cloud_measures.png)

*Figure 1 (`cloud_flags.py`). Top: the distribution of the distance to
the nearest `CLDICE` pixel (a), of the fraction within 50 km (b) and of
the weighted sum (c), over 2,730 matchups. Bottom: the fraction in each
ring (d), and the distance to cloud against `back`, in km (e) and in
pixels (f). Look at the two spikes at the left of (a): the mask ends at
2.4 km. Look at (e) and (f): the medians are nearly flat against
`back`.*

## 4. The pairs

**The new pairs** (`cloud_pairs.py`). Two matchups of one float with
`back` within 10°, Argo bbp within 20 %, chlorophyll within 25 %, at most
30 days apart, and no cycle of the 140 `f` pairs. The limits are those of
the `f` work. Neither Rrs nor R was used.

| | new | real | control |
|---|---|---|---|
| **new data?** | **yes** | no | no |
| pairs, floats | 199, 51 | 99, 33 | 41, 23 |
| days apart, median | 10 | 10 | 17 |
| share of the 5 largest floats | 39 % | 43 % | 41 % |
| pairs that share a later cycle | 31 | 48 | 0 |
| sd of the difference of the fraction within 50 km | 0.23 | 0.20 | 0.21 |

- **Mean `back` of the new pairs:** 27 pairs at < 20°, 141 at 20–40° and
  31 at > 40°.
- **Regions of the new pairs:** Mediterranean 125, Pacific 42, Atlantic
  15, Baltic 12, Indian Ocean 5. So 63 % are Mediterranean, as in the `f`
  pairs.
- **The cloud difference is not small.** 52 % of the new pairs differ by
  more than 0.1 in the fraction within 50 km, and 30 % by more than 0.2.
- **The same `back` is not the same view.** θ_v differs by −15° to +20°
  (16–84 %) inside a new pair.

**The power of P1.** The lead of the `f` work was ρ = +0.29. With 80 %
power P1 finds a ρ of 0.22 or more (pairs that share a cycle allowed
for). So it could find an effect as large as the lead, but not one of
half that size.

![The pairs](../figs/fig_cloud_pairs.png)

*Figure 2 (`cloud_pairs.py`). The new pairs (blue), the real pairs
(orange) and the control pairs (green, dashed): mean `back`, days apart,
latitude and date. Look at the top left panel: the new pairs fill the
range of `back` that the `f` pairs leave out. Look at the bottom left:
all three sets are mostly at 30–50° N.*

## 5. The primary tests and the controls

Code: `cloud_tests.py`. The rules for *holds*, *fails* and *not decided*
were fixed in the module before the run.

**The primary tests.**

| test | sample | new data? | n (floats) | ρ (95 %) | p after Holm | verdict |
|---|---|---|---|---|---|---|
| P1 (one-sided) | new pairs | yes | 199 (51) | +0.28 (+0.10 to +0.46) | 0.002 | **holds** |
| P2, `back` < 20° | matchups | yes | 590 (267) | −0.04 (−0.14 to +0.04) | 0.4 | **not decided** |
| P2, 20–40° | matchups | yes | 1,112 (406) | −0.31 (−0.37 to −0.25) | 10⁻²³ | **holds** |
| P2, > 40° | matchups | yes | 1,028 (408) | −0.33 (−0.39 to −0.27) | 10⁻²⁵ | **holds** |

**The size, P1.**

- The slope is +167 (+69 to +267) × 10⁻⁵ sr⁻¹ per unit of cloud fraction.
- One standard deviation of the cloud difference (0.23) moves Rrs(442) by
  +39 (+16 to +62) × 10⁻⁵ sr⁻¹. The scatter of one pair is about 110.
- **Cloud explains 10 % of the variance of the pair differences.**

**The size, P2.** Median Δbb in 10⁻⁴ m⁻¹:

| `back` | nearest third | farthest third | difference (95 %) |
|---|---|---|---|
| < 20° | +5.9 (< 4.0 km) | +4.6 (> 17 km) | +1.3 (−0.2 to +2.8) |
| 20–40° | +5.1 (< 4.6 km) | +0.7 (> 17 km) | +4.4 (+3.6 to +5.4) |
| > 40° | +2.8 (< 5.6 km) | −1.0 (> 20 km) | +3.8 (+2.9 to +5.4) |

- **Away from backscatter the difference is nearly as large as the
  near-backscatter Δbb of 5 × 10⁻⁴ m⁻¹.** It is a shift of the medians.
  The scatter around them is large.
- **Far from cloud Δbb is still +4.6 at `back` < 20°,** against +0.7 and
  −1.0 in the other groups.

**The same test on the pairs that are not new data.** The real pairs
give ρ = +0.26 (+0.04 to +0.48) and the control pairs +0.51 (+0.22 to
+0.72) with the fraction within 50 km.

![P1](../figs/fig_cloud_p1.png)

*Figure 3 (`cloud_tests.py`). The difference of Rrs(442) against the
difference of the `CLDICE` fraction within 50 km, with a straight-line
fit and its range. Left: the new pairs, the test P1. Middle and right:
the real and the control pairs, which are not new data. Look at the left
panel: the trend is there, and the scatter around it is far larger.*

![P2](../figs/fig_cloud_p2.png)

*Figure 4 (`cloud_tests.py`). Δbb against the distance to the nearest
`CLDICE` pixel, in the three groups of `back`. Grey: single matchups.
Blue: medians with their 95 % ranges. Look at the middle and right
panels: the medians fall over the first 20 km or so and are flat beyond
(by eye). Look at the left panel: the medians stay near +5 at every
distance.*

**The controls.**

- **Pairs: flat.** Against the cloud difference, Argo bbp has ρ = −0.07
  (−0.20 to +0.08) and chlorophyll −0.03 (−0.18 to +0.13).
- **Single matchups: not flat.** Argo bbp rises with the distance to
  cloud (ρ = +0.15 to +0.16). Δbb contains −bbp(Argo), so this pushes P2
  to negative ρ.
- **P2 inside fifths of Argo bbp stands:** ρ = 0.00, −0.28 and −0.30.
- **Inside floats** (three or more matchups) ρ is −0.24 and −0.21 for the
  two groups that hold.

**Other checks.** None changes a verdict: without the cut discs and the
changes of tilt (P1 +0.26; P2 −0.03, −0.30, −0.33); with the pixel size
held fixed (+0.26; −0.04, −0.29, −0.32); with each later cycle used once
(P1 +0.24).

**Exploratory, on the same data** (42 tests, Holm over all).

- **Every cloud measure shows it.** All rings and sums are significant in
  the two groups of P2 above 20°.
- **P1 is strongest for cloud at 5–15 km:** ρ = +0.35 and +0.37. The
  ranges overlap with +0.28.
- **R follows Δbb.** For Argo bbp < 5.8 × 10⁻⁴ m⁻¹, R falls from 2.38 to
  1.62 (20–40°) and from 2.12 to 1.14 (> 40°) between the nearest and the
  farthest third.

**The region. Found after the results were seen,** and not corrected for
the number of looks.

| | Mediterranean | elsewhere |
|---|---|---|
| P1, new pairs | +0.09 (−0.15 to +0.30), 125 pairs | +0.52 (+0.28 to +0.68), 74 pairs |
| the `f` pairs (not new data) | +0.13, 85 pairs | +0.57, 55 pairs |
| P2, `back` < 20° | −0.22 (−0.34 to −0.08) | −0.18 (−0.28 to −0.07) |
| P2, 20–40° | −0.14 (−0.29 to +0.01) | −0.31 (−0.38 to −0.25) |
| P2, > 40° | −0.12 (−0.25 to −0.00) | −0.34 (−0.40 to −0.27) |

- **P1 comes from outside the Mediterranean.** Part of that is power: the
  cloud difference varies less in the Mediterranean (0.18 against 0.31).
- **For P2 at < 20° the region hides a trend.** Mediterranean matchups
  have a high Δbb and little cloud nearby. With region and Argo bbp held
  fixed ρ is −0.15 (−0.24 to −0.07). The verdict stays "not decided",
  since the named test is the one without this step.

## 6. The granule cloud cover

The cloud cover of the whole granule is in the matchup table. It is a
weak measure.

- Over all Argo bbp, Δbb goes from +2.2 to +3.0 × 10⁻⁴ m⁻¹ between the
  lowest and the highest third at 20–40°, and from −0.1 to +0.8 at > 40°.
  The ranges overlap. At < 20° there is no trend.
- It is clearest for high Argo bbp (> 9.6 × 10⁻⁴ m⁻¹): −1.5 to +2.1 at
  20–40° and −3.4 to −0.6 at > 40°.
- R does not follow it in most bins.
- **Cloud near the pixel matters far more than cloud over the granule.**
  A cut on the granule cloud cover would not do the work of a cut on the
  distance.

![The granule cloud cover](../figs/fig_cloud_granule.png)

*Figure 5 (`cloud_tests.py`). Δbb (top) and R (bottom) against the
granule cloud cover, in thirds, for three ranges of Argo bbp and the
three groups of `back`. Look at how flat most lines are, against the
trends of figure 4. The dark lines (high Argo bbp) at 20–40° and > 40°
are the ones that rise.*

## 7. What adjacency and thin cloud predict

Written before the tests of §9 (`cloud_predict.py`, `cloud_white.py`).

**The method.** Added light changes Rrs twice. It enters directly, and
it enters the aerosol bands at 751–870 nm, where `l2gen` reads it as
aerosol and removes more light at every band. The net change is the
difference of the two.

- **Adjacency** was computed from the near-infrared `l2gen` runs of the
  `f` work, for the 16 cycles of the eight earlier pairs. No new run was
  needed.
- **Thin cloud** was first extrapolated from the same runs, then run in
  `l2gen` with white light added at every band (48 runs). The runs
  confirmed the extrapolation: +9 against +7 × 10⁻⁵ sr⁻¹ at 442 nm.
- **Check.** The Rayleigh radiance taken through the conversion to Rrs
  units equals the term of the `l2gen` budget within 0.01 %.

**The predictions,** per Δρ(442) = 0.001, means of the 16 cycles with
the range over the cycles:

| | adjacency | thin cloud (`l2gen`) |
|---|---|---|
| change of Rrs(442), 10⁻⁵ sr⁻¹ | **+31** (+27 to +37) | **+9** (−3 to +34) |
| change of `angstrom` | **+0.04** (+0.01 to +0.07) | **−0.10** (−0.28 to 0.00) |
| change of `aot_865` | **0.000** (−0.000 to +0.001) | **+0.008** (+0.004 to +0.013) |
| Rrs change at 555 nm over that at 442 nm | 0.21 | 0.26 (0.14 to 0.30) |
| at 672 nm over that at 442 nm | 0.03 | 0.08 (0.03 to 0.10) |
| per +100 × 10⁻⁵ sr⁻¹ at 442 nm: `angstrom` | +0.12 | −1.1 (−2.0 to −0.7) |
| per +100 × 10⁻⁵ sr⁻¹ at 442 nm: `aot_865` | +0.001 | +0.09 (+0.05 to +0.20) |

- **Adjacency raises Rrs, steeply toward the blue,** and nearly leaves
  the aerosol alone.
- **Thin white cloud hardly changes Rrs(442).** The aerosol step removes
  most of the added light: +44 direct, −37 from the aerosol step. It
  shows in the aerosol.
- **The aerosol tells the two apart, not the spectrum of Rrs.** Both
  leave a blue change.
- **Size.** For the mean near-backscatter offset of 79 × 10⁻⁵ sr⁻¹,
  adjacency needs Δρ(442) = 0.0025. Thin cloud needs about four times
  that.
- **One pixel can move either way.** At the fitted pixel alone, thin
  cloud gives −2 ± 42 × 10⁻⁵ sr⁻¹ at 442 nm, since the aerosol models
  change in steps. Thin cloud can add scatter with no mean effect.

**A third spectrum, written after the clear-sky profile of §8 was seen.**
16 more runs with Δρ = 0.002 (λ/442)^−0.35. Per 0.001: +8 × 10⁻⁵ sr⁻¹ at
442 nm, `angstrom` −0.043, `aot_865` +0.006. In the aerosol it acts like
thin cloud.

**Limits.** The responses rest on eight pairs picked by hand for a large
bbp ratio. The real aerosol can change near cloud with the humidity, and
that moves `aot_865` and `angstrom` with no added light.

![The predictions](../figs/fig_cloud_predict.png)

*Figure 6 (`cloud_predict.py`). Left: the added reflectance of the two
mechanisms, both 0.001 at 442 nm, with the aerosol bands in grey. Middle
and right: the change of Rrs for adjacency and for thin cloud, split
into the direct term (light blue), the aerosol step (green) and their
sum (black); bands are the range over 16 cycles. Look at the right
panel: two terms of 40–50 nearly cancel, and the range of the sum is
wider than the sum.*

## 8. The L1B data and the measures at the pixel

**The read** (`cloud_l1b.py`). An L1B file is 1.8 GB. Only the pieces
that hold the 101 scans around the fitted pixel are fetched, remotely.

- **Tested first on 150 cycles whose file is on disk:** every array is
  identical, byte for byte, in 150 of 150. One cycle costs 82 MB and 20 s.
- **The reflectance lies on the grid of the L2 file.** `rhot`(865)
  follows the `CLDICE` flag best at zero shift in all 114 boxes with
  enough cloud to tell.
- **All 544 cycles of the pairs were read** (222 of the `f` pairs, 322 of
  the new pairs), 45 GB, with no failure.
- Bands: 442, 555, 670, 865, 1250, 1378 and 1620 nm. 670 nm saturates
  over bright cloud, so the cloud brightness uses 865 nm.

**The clear level** (`cloud_l1b_measures.py`): the median `rhot` of the
unmasked pixels 15–50 km from the fitted pixel and more than 15 km from
any `CLDICE` pixel.

- It exists for 453 of the 544 cycles. **It is missing where cloud is
  common:** the median fraction within 50 km is 0.03 with a level and
  0.42 without.
- So 144 of the 199 new pairs have it in both cycles, 80 of the 99 real
  pairs and 30 of the 41 control pairs.
- A **relaxed level** (more than 15 km from cloud where possible, else
  10, 5 or 0 km) keeps 195, 99 and 41. Each result of §9 is given for
  both.

**Two families of measures.**

- **At the pixel** (for thin cloud): the excess over the clear level at
  865, 1250 and 1620 nm; `rhot`(1378), for high cirrus; the scatter of
  `rhot`(865) in 5 × 5 pixels.
- **Around the pixel** (for adjacency): the weighted sum of §3 with each
  cloud pixel weighted by its brightness, for scales of 2, 5 and 10 km.

**What the measures are worth.**

- **The three excesses are one measure** (ρ = 0.92 to 0.97 among them).
- **The brightness adds nothing to the flag:** the brightness-weighted
  sum and the flag sum have ρ = 0.99.
- **`rhot`(1378) is partly water vapour.** It follows the MERRA-2 column
  (ρ = −0.33).
- **The 5 × 5 scatter partly measures flagged cloud.** In 94 cycles its
  box holds `CLDICE` pixels. A second version leaves them out.
- **The two families overlap, but not fully.** In the new pairs the
  difference of the excess at 865 nm has ρ = +0.49 to +0.51 with that of
  the brightness around the pixel.

**The clear-sky profile.** Over all unmasked pixels of a box, the median
excess of `rhot` against the distance to the nearest `CLDICE` pixel.
A plane through the clear pixels is subtracted, since the change of the
angles over a box alone moves `rhot`(442) by 0.001 to 0.002. Values in
10⁻³:

| km from cloud | 442 | 555 | 670 | 865 nm | cycles |
|---|---|---|---|---|---|
| 0–3 | 3.3 | 2.9 | 2.6 | 2.6 | 348 |
| 3–5 | 2.2 | 2.1 | 1.8 | 1.8 | 396 |
| 5–10 | 1.2 | 1.1 | 0.9 | 0.9 | 407 |
| 10–15 | 0.5 | 0.5 | 0.4 | 0.4 | 407 |
| 15–25 | 0.1 | 0.1 | 0.0 | 0.0 | 408 |

- **Clear pixels are brighter near cloud, out to about 15 km.** The last
  bin is near zero by construction, since the clear level is taken there.
- **The spectrum is nearly flat:** it falls as λ to the power −0.35.
- **What it cannot say.** Thin cloud below the limit of `CLDICE`, small
  cumuli, and aerosol swollen by the humid air near cloud would all look
  like this.
- **The profile rests on the less cloudy cycles,** those with a clear
  level.

![The L1B measures](../figs/fig_cloud_l1b.png)

*Figure 7 (`cloud_l1b_measures.py`). Left and middle: the clear-sky
profile at four bands, relative to the clear level and relative to a
plane through the clear pixels. Right: the difference of the excess at
865 nm against the difference of the cloud brightness around the pixel,
for the 144 new pairs with a clear level. Look at how close the four
bands lie in the two profiles. Look at the spread in the right panel:
the two families are related, not the same.*

## 9. Adjacency against thin cloud

Code: `cloud_mechanism.py`. The rules were written in the module before
the first run. Tested against the table of §7 and nothing else.

**The verdicts.**

| test | adjacency predicts | thin cloud predicts | found | favours | sample | new data? |
|---|---|---|---|---|---|---|
| 1a. ΔRrs(442), pairs | follows cloud around | follows the pixel | around, pixel held: ρ = +0.30 (0.13 to 0.47); pixel, around held: −0.16 (−0.32 to +0.04) | adjacency | 144 new pairs | yes |
| 1b. Δbb and rings | signal to about 15 km | none beyond the nearest ring | `back` > 20°: ρ = 0.21 to 0.37 in every ring, to 50 km | not thin cloud; wider than adjacency | 2,730 matchups | no, seen in §5 |
| 2a. aerosol and the excess at the pixel | `angstrom` up, `aot_865` flat | down, up | `angstrom` ρ = −0.28, `aot_865` +0.42 | thin cloud | 144 new pairs | yes |
| 2b. aerosol and the fraction within 50 km | same | same | `angstrom` −0.07 (−0.21 to +0.10), `aot_865` +0.33 | neither | 199 new pairs | yes |
| 2c. aerosol and the distance, matchups | same | same | `angstrom` lower by 0.28 to 0.43 near cloud, `aot_865` higher by 0.05 | thin cloud, or real aerosol | 2,730 matchups | yes |
| 3a. shape of ΔRrs(λ) | 555/442 = 0.21, 672/442 = 0.03 | 0.26, 0.08 | 0.26, 0.10; adjacency p = 0.016, thin cloud p = 0.47 | thin cloud | 199 new pairs | partly: 555 and 672 nm seen in §5 |
| 3b. shape with the aerosol | – | – | both excluded, p ≤ 10⁻⁴ | neither | 199 new pairs | yes |
| 4. clear-sky profile | 865/442 = 0.06 | 1 | 0.8; gone by 15–25 km | mostly white | 408 cycles | seen in §8 |

**The pairs that are not new data agree in direction.** Real pairs,
relaxed level: around, pixel held, +0.34 (0.15 to 0.51); pixel, around
held, −0.08. `angstrom` with the excess: −0.41.

**Test 1, which measure the change follows.**

- **One at a time,** the measures around the pixel have ρ = +0.23 to
  +0.35 with ΔRrs(442). The best is the flag sum with a scale of 5 km:
  +0.35 (0.18 to 0.52; Holm p = 0.0006).
- **The excess at 865 nm has none:** 0.00 (−0.17 to +0.21). The same
  holds at 1250 and 1620 nm. `rhot`(1378) has −0.12, the wrong sign for
  cirrus.
- The 5 × 5 scatter has +0.28, but only through the flagged cloud in its
  box. Without the flagged pixels it has +0.02.
- **The relaxed level (195 pairs) says the same:** around +0.36 (0.22 to
  0.50), pixel −0.10 (−0.25 to +0.10).
- **Rings.** With the inner rings held fixed, the rings 3–5 and 5–10 km
  still add +0.18 to +0.20 for `back` > 20°. For > 40° so do 10–15 km
  (+0.16) and 15–25 km (+0.11), where the profile has no light left.
  Cloudy regions and seasons may do this, not scattered light.

![Which measure](../figs/fig_cloud_mech_measure.png)

*Figure 8 (`cloud_mechanism.py`). Left: ρ of the change of Rrs(442) with
each measure, new pairs; pixel measures above the dotted line, measures
around the pixel below. Middle: the partial ρ of one family with the
other held fixed. Right: ρ of Δbb with the cloud fraction of each ring,
all matchups. Look at the left panel: the three excesses sit on zero.
Look at the right panel: for `back` > 20° the correlation does not fall
beyond 15 km.*

**Test 2, the retrieved aerosol.**

- **Per 0.001 of excess at 442 nm** (new pairs): `angstrom` −0.051
  (−0.077 to −0.025), `aot_865` +0.009 (0.006 to 0.013). Thin cloud
  predicts −0.099 and +0.008, the third spectrum −0.043 and +0.006,
  adjacency +0.038 and 0.000.
- **Adjacency has the wrong sign.** Feng and Hu (2016) found the lower
  exponent as well.
- **Limit.** A real change of the aerosol in the humid air near cloud
  would give the same sign. It would not have to change Rrs.

![The aerosol](../figs/fig_cloud_mech_aerosol.png)

*Figure 9 (`cloud_mechanism.py`). Left and middle: `angstrom` and
`aot_865` against the distance to cloud, all matchups, by group of
`back`. Right: the change of `angstrom` against the change of Rrs(442)
per standard deviation of three cloud measures, new pairs, with the
lines the mechanisms predict. Look at the middle panel: `aot_865`
doubles toward cloud in every group. Look at the right panel: the excess
at the pixel (square, diamond) lies on the thin-cloud line with almost no
change of Rrs; the fraction within 50 km (circle) has the change of Rrs
and no change of `angstrom`.*

**Test 3, the spectrum of the Rrs change.**

- On the fraction within 50 km, the seven Rrs bands exclude the shape of
  adjacency (p = 0.016, one test, not corrected) and accept thin cloud
  (0.47) and the third spectrum (0.12). On the flag sum: 0.001, 0.31 and
  0.017.
- **The size does not fit thin cloud.** The shape needs Δρ(442) = 0.022
  (0.015 to 0.029) per unit of cloud fraction. The excess of the L1B data
  gives 0.005 (relaxed level) to 0.010 (strict level).
- **With `angstrom` and `aot_865` added, no shape fits** the change with
  the fraction. The two together do not either (p = 4 × 10⁻⁵).
- On the excess at the pixel, thin cloud fits all nine values (p = 0.59)
  and adjacency does not (0.0004). But there the Rrs change itself is not
  different from zero.
- **Added after the first run:** a p-value that includes the error of the
  predicted shape. It changes no verdict (0.018 and 0.61 for test 3a).

![The spectrum](../figs/fig_cloud_mech_spectrum.png)

*Figure 10 (`cloud_mechanism.py`). The change of Rrs per standard
deviation of a cloud measure at every gas-free band (dots, with the 95 %
range in grey), and the best fit of each predicted shape. Left: new
pairs, fraction within 50 km. Middle: new pairs, excess at 865 nm.
Right: the `f` pairs, which are not new data. Look at the left panel:
the dots lie between the two shapes in the blue and on the thin-cloud
shape in the red. Look at the middle panel: the change is small and its
range includes zero.*

**Test 4, the distance.**

- **At 3–5 km** the excess is 2.24, 2.06, 1.78 and 1.77 × 10⁻³ at 442,
  555, 670 and 865 nm. Split into two shapes: white 1.65 (1.48 to 1.80),
  Rayleigh 0.64 (0.33 to 0.87).
- **A Rayleigh part is there, but it is the smaller one.**
- **In Rrs units the two count about equally,** since `l2gen` removes
  most white light: +20 for the Rayleigh part and +15 for the white part
  (10⁻⁵ sr⁻¹).
- **Edge of the swath against the middle:** 2.05 against 1.45 at 865 nm,
  3–5 km. The sun side and the other side are equal (1.76 and 1.80).
- **Against P1.** From the excess at 442 nm, thin cloud predicts a slope
  of +47 (24 to 76; relaxed level) or +87 (64 to 114; strict). Found on
  the same pairs: +137 (47 to 229) and +60 (−103 to +249). The ranges
  are too wide to say more.

![The profile](../figs/fig_cloud_mech_profile.png)

*Figure 11 (`cloud_mechanism.py`). Left: the excess of `rhot` of clear
pixels against the distance to cloud, four bands. Middle: the excess
over that at 442 nm, for three distances, with the Rayleigh and the
white spectrum (dashed). Right: the excess at 865 nm for mid-swath and
edge pixels, and for cloud on the sun side and on the other side. Look
at the middle panel: the points lie at 0.8 to 0.9, far from the Rayleigh
curve.*

**The Mediterranean and elsewhere.**

- **Elsewhere** (32 pairs with the strict level) both families correlate
  with ΔRrs(442): excess +0.52, around +0.60. **In the Mediterranean**
  (112 pairs) neither does: −0.19 and +0.11.
- So "the pixel does not matter" comes from the Mediterranean pairs.
  Elsewhere the two families cannot be told apart with 32 pairs.
- `aot_865` rises with the excess in both.

**Three checks.**

- **The near-backscatter offset stays without cloud.**

  | | all | clearest third, by measure |
  |---|---|---|
  | median `f`, 99 real pairs (%) | +1.39 (1.01 to 1.76) | +0.99 to +2.20 over seven measures |
  | Δbb at `back` < 20° minus > 40°, matchups (10⁻⁴ m⁻¹) | +4.5 (3.5 to 5.4) | +5.6 to +6.1 over three measures |

  **Cloud is not the cause of the offset.** (The range of the median `f`
  differs slightly from that of `f_estimates_report.md`, 1.01 to 1.73:
  another set of resamples.)
- **3902641/33–32 against 44–43** (`f` = +3.9 and +0.9 %): all four
  cycles are clear, with no cloud within 37 km. No cloud measure explains
  the difference.
- **The excess scatter stays.** After a regression on the best cloud
  measure, the spread of `f` of the real pairs goes from 1.99 to 1.78 %
  (change −0.21; −0.54 to +0.09). Expected from the Rrs uncertainties:
  1.11 %. Control pairs: 1.72 to 1.36 %, also not different from zero.

**Which holds? Not decided.**

- The added light is real and nearly white. Molecular scattering gives
  at most a small part of it.
- The retrieved aerosol reacts to it as `l2gen` predicts.
- **The link from that light to the change of Rrs is not shown.** Rrs
  follows the cloud around the pixel, and the light at the pixel is too
  small.
- **A whiter adjacency is possible.** Cloud light scattered by aerosol or
  by the sea surface would come from the surroundings and be whiter than
  Rayleigh light. That would fit tests 1, 2 and 4. We have no prediction
  for it.
- **The excess is noisier than the flag measures.** It can lose test 1
  for that reason alone.

**What had been seen before these tests.** P1 itself, its ρ at 555 and
672 nm and the ring correlations of Δbb (§5); the profile (§8). Many
tests were run. Holm is applied inside each block, not to the shape fits.

## 10. The panels

Code: `cloud_panels.py`. 12 pairs, 24 cycles. They show cases. They test
nothing.

**The pairs.**

- Four named in advance: 6990686/24–20 (`f` = +9.9 %, the largest), the
  control pair 1902370/1–17 (−7.9 %), and 3902641/33–32 and 44–43.
- Among the new pairs, the four with the largest and four with the
  smallest difference of the fraction within 50 km. 17 pairs have a
  difference of exactly zero; four were drawn with a fixed seed, one per
  float. Rrs was not used.

**How they were read.** By eye, once, by one reader. The images were
shuffled and shown under a letter, without float, date or Rrs(442). The
readings were saved before the key was opened. The flags were visible,
so the reading is not blind to them.

**Does `CLDICE` see what the eye sees?** ΔRrs(442) is first minus second
cycle, in 10⁻⁵ sr⁻¹.

| pair | `CLDICE` against the eye | cloudier by eye | cloudier by flag | higher Rrs(442) | ΔRrs(442) |
|---|---|---|---|---|---|
| 6990686/24–20 | 24: mostly; the end of a thin cloud line at the pixel is not flagged. 20: flags too much, a haze along the coast | 24, just | 20 | 24 | +483 |
| 1902370/1–17 | 1: no, many small cumuli are not flagged. 17: yes | 17 | 17 | 17 | −449 |
| 3902641/33–32 | yes, both | 32 | 32 | **33** | +182 |
| 3902641/44–43 | yes, both clean | equal | equal | 44 | +39 |
| 1902347/8–53 | 8: no, cirrus touches the pixel. 53: partly, cirrus covers the whole box | 53 | 53 | 53 | −157 |
| 7901007/428–429 | yes, both | 428 | 428 | 428 | +186 |
| 2902912/20–57 | 20: yes. 57: mostly | 20 | 20 | 20 | +50 |
| 7901124/51–52 | 51: yes. 52: mostly, a thin veil is missed | 51 | 51 | 51 | +95 |
| 3902641/35–38 | yes; 38 has faint streaks | 38, haze only | equal | 35 | +13 |
| 2903797/118–120 | yes | equal | equal | 118 | +11 |
| 6990685/3–6 | mostly; both hazy | 6, haze only | equal | 3 | +11 |
| 2902273/181–183 | yes; 181 has pale streaks | 181, haze only | equal | 181 | +119 |

- **`CLDICE` finds the clear-cut cloud.** It leaves out thin cirrus,
  small pale cumuli and the thin ends of clouds.
- **Where cloud is present, the cloudier cycle by eye has the higher
  Rrs(442) in 6 of 7 pairs,** and in 4 of 4 of the pairs with the largest
  cloud difference. These pairs are part of P1, so this is not new
  evidence.
- **Glint taken for cloud: none seen. Dust: none that can be named.**
- In 6990686, 3902641/33–32 and 44–43 `back` differs by about 40° inside
  the pair, so the near-backscatter offset is in ΔRrs(442) too.

**The two pairs with the largest |`f`|.**

- **6990686/24** has thin cloud at the pixel: an excess of 0.006 at
  865 nm and `angstrom` = −0.16. Cycle 20 is hazy (`aot_865` = 0.20).
- **1902370/17** has thick cloud 4 km from the pixel, on several sides.
- **Neither moves the medians:**

  | | all | without that pair |
  |---|---|---|
  | median `f`, real pairs (%) | +1.39 (1.01 to 1.76), n = 99 | +1.38 (1.00 to 1.73), n = 98 |
  | median `f`, control pairs (%) | −0.13 (−0.81 to +0.36), n = 41 | −0.04 (−0.81 to +0.47), n = 40 |

  The samples are left as they are.

**Two checks on a cut on the distance to `CLDICE`.**

- **`CLDICE` also marks coast.** For 186 of the 2,730 matchups the
  "nearest cloud" is a pixel within 2 pixels of land. It hardly matters:
  1,042 matchups lie more than 15 km from cloud without those pixels,
  1,032 with them.
- **The flag does not see cirrus.** 1902347/8 is 30 km from `CLDICE` and
  has cirrus next to the pixel. Of the 544 cycles with L1B data, 289 lie
  more than 15 km from `CLDICE`, and 6 of those have `rhot`(1378) > 0.003
  at the pixel (2 %).

![Panels, page 1](../figs/fig_cloud_panels_1.png)

*Figure 12 (`cloud_panels.py`). The four pairs named in advance, one row
each, both cycles side by side. For each cycle: `rhot`(865) on the scale
of the earlier galleries, and `rhot`(1378). Orange: the fitted pixel and
circles of 5, 15 and 50 km. Pink: `CLDICE`. Cyan: `STRAYLIGHT`. Look at
1902370/17 (second row, right): cloud closes around the pixel. Look at
the two lower rows: nothing within 50 km but coast. On this scale open
sea is black, so thin cloud cannot be seen; see figures 15–17.*

![Panels, page 2](../figs/fig_cloud_panels_2.png)

*Figure 13. As figure 12, for the four new pairs with the largest
difference of the fraction within 50 km. Look at 1902347/8 (top left):
nothing at 865 nm on this scale, and cirrus at the pixel at 1378 nm.*

![Panels, page 3](../figs/fig_cloud_panels_3.png)

*Figure 14. As figure 12, for four new pairs with no difference of the
fraction within 50 km. Look at how empty every panel is; the corner
marks of the first row are coast.*

![Panels in colour, page 1](../figs/fig_cloud_panels_faint_1.png)

*Figure 15 (`cloud_panels.py`). The pairs of figure 12 in a colour
composite (670, 555 and 442 nm) and at 865 nm on a scale of 0.03 above
the dark end of each box. These pages were not asked for in the prompt;
the reading by eye rests on them. Look at 6990686/24 (top left): a thin
cloud line ends at the pixel. Look at 6990686/20 (top right): the flag
outline in the lower half follows a haze, not a cloud edge. Look at
1902370/1 (second row, left): many small clouds lie outside the pink
outlines.*

![Panels in colour, page 2](../figs/fig_cloud_panels_faint_2.png)

*Figure 16. As figure 15, for the pairs of figure 13.*

![Panels in colour, page 3](../figs/fig_cloud_panels_faint_3.png)

*Figure 17. As figure 15, for the pairs of figure 14. Look at the faint
streaks and bands in several panels: haze, thin cloud or the sea
surface, none of it flagged.*

## 11. Measured, excluded, suggested

**Primary tests, new data.**

| statement | status | sample |
|---|---|---|
| Rrs(442) is higher in the cycle with more cloud within 50 km: ρ = +0.28 (0.10 to 0.46) | measured (P1 holds) | 199 new pairs |
| Δbb falls with the distance to cloud at `back` 20–40° and > 40°: ρ = −0.31, −0.33 | measured (P2 holds) | 2,140 matchups |
| the same at `back` < 20° | not decided | 590 matchups |

**Exploratory tests, new data.**

| statement | status | sample |
|---|---|---|
| Argo bbp and chlorophyll do not change with the cloud difference | measured | 199 new pairs |
| clear pixels are brighter within about 15 km of cloud, by 0.002 at 3–5 km, nearly white | measured | 408 cycles |
| `aot_865` rises and `angstrom` falls with the excess light at the pixel | measured | 144 new pairs |
| the Rrs change follows cloud around the pixel, not the excess at the pixel | measured; comes from the Mediterranean pairs | 144 new pairs |
| molecular adjacency as the only mechanism | excluded (spectrum of the light, sign of `angstrom`, shape of ΔRrs) | 408 cycles; 144 and 199 new pairs |
| thin cloud at the pixel as the only mechanism | not supported: Rrs does not follow the pixel; the light is 2–4 times too small | 144 and 199 new pairs |
| the effect is confined to outside the Mediterranean | suggested; post hoc | 74 and 125 new pairs |
| the granule cloud cover as a measure | weak | 2,730 matchups |
| the cloudier cycle by eye has the higher Rrs(442), 6 of 7 | illustration only | 12 pairs |

**On the `f` pairs, which are not new data.**

| statement | status | sample |
|---|---|---|
| the near-backscatter offset stays in the clearest third | measured | 99 real pairs; 2,730 matchups |
| cloud as the cause of the near-backscatter offset | excluded | the same |
| a regression on cloud does not remove the excess scatter of `f` | measured | 99 real, 41 control |
| ρ = +0.26 (real) and +0.51 (control) with the fraction within 50 km | measured; this is the old lead, with the new measure | 99, 41 |
| the two pairs with the largest \|`f`\| have cloud or haze at the pixel | seen by eye | 2 pairs |

## 12. What is still open

1. **The mechanism.** No prediction exists for cloud light scattered by
   aerosol or by the sea surface. A radiative-transfer calculation would
   give one.
2. **Cause or companion.** The correlation of Δbb with cloud at 15–50 km,
   where no extra light is seen, points to something that comes with
   cloudy scenes: region, season, wind, another aerosol. Holding region
   and Argo bbp fixed does not remove it.
3. **Why not in the Mediterranean?** Less spread of the cloud difference
   explains part. The rest is not understood.
4. **`back` < 20°.** P2 is not decided there. Inside regions a trend
   appears (ρ = −0.15), found after the fact.
5. **A safe distance.** The profile ends at about 15 km and Δbb is flat
   beyond about 20 km by eye. No test of a limit was made.
6. **Stray light in the instrument, cloud shadow and humid aerosol** were
   set aside at the start. The white light near cloud could be any of
   them in part. Feng and Hu (2016) could not separate stray light from
   the atmosphere either.
7. **`l2gen` on cycles with cloud close by,** to see whether the extra
   light ends in the aerosol radiance or in Rrs. Deferred.
8. **The L1B measures for every matchup.** They exist for the 544 cycles
   of the pairs. All 2,730 would take 227 GB of reads and an afternoon.
9. **3902641/33–32 against 44–43.** Cloud does not explain it.
10. **The eye.** One reader, once. A second reading would tell how firm
    §10 is.

## 13. What this changes in the earlier documents

Nothing below has been edited. The changes are listed for JXP.

### (a) `f_estimates_report.md`

| place | it says now | it should say |
|---|---|---|
| Summary | no mention of cloud | Add: the cycle with more cloud has the higher Rrs(442), confirmed on 199 new pairs (ρ = +0.28). It is a source of scatter, not the cause of `f` (`clouds_report.md`) |
| §5, "The largest values are +9.9 % … and −7.9 %" | – | Add: both pairs have cloud or haze next to the pixel. Without them the medians are +1.38 % (98 real) and −0.04 % (40 control) |
| §6, "The difference in cloud fraction … needs a check on other data" | a lead, one of 20 extra tests | Checked and confirmed: P1 holds on 199 new pairs, ρ = +0.28 (0.10 to 0.46), +39 × 10⁻⁵ sr⁻¹ per standard deviation of the cloud difference. It comes from outside the Mediterranean (post hoc) |
| §6, "It is a source of scatter, not the cause of `f`" | adjusted for it, median `f` +1.46 and spread 1.92 | Confirmed. In the clearest thirds the median `f` is +0.99 to +2.20 %. A regression on the best cloud measure takes the spread from 1.99 to 1.78 % (not significant) |
| §8 and §9, "added white light" excluded as the only cause of the offset | – | Stays. Add: nearly white light near cloud is now measured (0.002 at 3–5 km). It goes with cloud, not with `back` |
| §9, row "more cloud in the box, higher Rrs(442)" | suggested; post hoc | measured on new data (P1); the mechanism is not decided |
| §10, point 5, the excess scatter | "Water change or uncertainties that are too small: not separated" | Add: cloud explains little of it (10 % of the variance of the new pairs; 7–9 % for the real pairs). Argo sees no water change with cloud |
| §10, point 6, "The cloud lead needs a test on other data" | open | Done. Replace by the open points of §12 here |

### (b) `atmospheric_corrections_report.md`

| place | it says now | it should say |
|---|---|---|
| §6, reading 2: "Something brightens the scene near backscatter, such as thin cloud, cloud adjacency or residual glint" | one of two readings | Cloud does brighten the scene and raise `aot_865`, but at every `back`. It is not what sets the near-backscatter offset: the offset stays in the clearest third of the data |
| §6, "Thin cloud and adjacency were not tested" | – | Tested in `clouds_report.md`. Not the cause of the offset |
| §14, "Not tested: Thin cloud and adjacency near the pixel" | not tested | Move to the table. Requirement 1 (additive): yes. 2 (size): +39 × 10⁻⁵ sr⁻¹ per standard deviation of cloud, against a mean offset of 79. 3 (steep): about as steep as thin cloud predicts. 4 (near > far): **no**; P2 is not decided at `back` < 20° and holds beyond. Verdict: does not explain the offset; a source of scatter at every `back` |
| §14, row "Glint, whitecaps" | excluded | No change. In the panels no glint was taken for cloud |
| §15, open point 2: "What varies between pairs at one geometry, such as 33–32 against 44–43: thin cloud, adjacency, or the far cycle" | open | Not cloud: all four cycles are clear by the flag, by the L1B measures and by eye. With `f_estimates_report.md`: the difference is within the noise of single pairs |
| §15, result 5: "Humidity, region and the aerosol amount do not explain which" | – | Add: nor does cloud |

### (c) The prompt docs

| place | it should say |
|---|---|
| `f_estimates.md`, "What we know so far" | Add the confirmed cloud result and that it is not the cause of `f` |
| `clouds.md`, Goals: "There have been hints of this … but nothing definitive" | Now measured: P1 and P2 hold. The mechanism is not decided |

## 14. The options for the paper

**What a cut would be.** The distance to the nearest `CLDICE` pixel, more
than 15 km. The limit comes from the clear-sky profile, not from R or
Δbb, and it needs only the L2 flags. A limit of 10 km is given next to
it. **Neither was applied.**

| | all | `back` < 20° | 20–40° | > 40° |
|---|---|---|---|---|
| **no cut:** matchups | 2,730 | 590 | 1,112 | 1,028 |
| median R | 1.28 | 1.67 | 1.33 | 1.06 |
| median Δbb (10⁻⁴ m⁻¹) | +2.31 | +4.93 | +2.63 | +0.48 |
| **> 10 km:** matchups | 1,279 (47 %) | 256 (43 %) | 495 (45 %) | 528 (51 %) |
| median R | 1.09 | 1.58 | 1.09 | 0.93 |
| median Δbb | +0.71 | +4.61 | +0.75 | −0.51 |
| **> 15 km:** matchups | 1,032 (38 %) | 208 (35 %) | 404 (36 %) | 420 (41 %) |
| median R | 1.04 | 1.57 | 1.06 | 0.89 |
| median Δbb | +0.39 | +4.45 | +0.70 | −0.87 |

- **The fall is not only a change of region or of bbp.** Inside classes
  of region and Argo bbp, the kept matchups have a Δbb lower by 2.4 to
  3.1 × 10⁻⁴ m⁻¹ in each group of `back`.
- **An R near 1 does not prove the cut right.** The three groups stay as
  far apart as before. The overall 1.04 is a balance between 1.57 near
  backscatter and 0.89 far from it.

**Option A: apply the cut to the Matchup Sample.**

- For: the association is measured and large. Near cloud Δbb is higher
  by about 4 × 10⁻⁴ m⁻¹, as much as the near-backscatter offset.
- For: the rule is simple, uses the standard flags, and was not tuned on
  R.
- Against: it costs 62 % of the matchups.
- Against: the mechanism is not decided, and part of the association may
  not be caused by cloud light. No limit was tested as safe.
- Against: the flag misses cirrus and thin cloud (2 % of the kept
  cycles), and it does nothing about the near-backscatter offset.

**Option B: keep the sample, and state that cloud was tested.**

- For: no data are lost, and nothing is claimed that is not shown.
- Against: the headline numbers then carry a known dependence on cloud.
  The median R of 1.28 would be 1.04 for matchups far from cloud. A
  reader who learns that later will ask why it was not shown.

**Recommendation: B, with the cut shown next to it.** Keep the Matchup
Sample as it is. Give the main results (R and Δbb, by group of `back`)
twice: for all matchups, and for those more than 15 km from `CLDICE`,
with the table above. State that Rrs(442) and Δbb are higher near cloud,
that the near-backscatter offset is not caused by it, and that the
mechanism is not decided.

- The cut cannot be the main sample while we cannot say what it removes.
- The dependence is too large to leave out.
- If later work decides the mechanism (§12, points 1 and 7), the cut can
  become the sample without new reads.

This is JXP's decision. If one sample must be chosen, the choice is
between a result that is robust to cloud on 38 % of the data and one on
all the data with a caveat.

## Files

| item | path |
|---|---|
| flag boxes and cloud measures (§3) | `papers/bbp/Analysis/py/cloud_flags.py` (`run`, `measures`, `report`, `figure`, `selftest`) |
| new pairs (§4) | `papers/bbp/Analysis/py/cloud_pairs.py` |
| P1, P2, controls, granule cloud cover (§5, §6) | `papers/bbp/Analysis/py/cloud_tests.py` |
| predictions (§7) | `papers/bbp/Analysis/py/cloud_predict.py`; `cloud_white.py` (the 64 `l2gen` runs with added light) |
| remote L1B read (§8) | `papers/bbp/Analysis/py/cloud_l1b.py` (`test`, `plain`, `pairs`, `status`, `report`) |
| L1B measures and the clear-sky profile (§8) | `papers/bbp/Analysis/py/cloud_l1b_measures.py` |
| the four tests, the checks and the cut (§9, §14) | `papers/bbp/Analysis/py/cloud_mechanism.py` |
| panels, the reading by eye, coast and cirrus checks (§10) | `papers/bbp/Analysis/py/cloud_panels.py` (`select`, `blind`, `check`, `figure`, `faint`, `report`) |
| reused code | `l2gen_run.py`, `l2gen_samescan.py`, `l2gen_humid.py`, `f_table.py`, `f_pairs.py`, `f_follow.py`, `f_blue.py`, `f_nir.py`, `fig_offset.py`, `fig_red_scan.py`, `fig_atmcorr.py` in the same folder; `papers/bbp/py/l1b_gallery.py`, `plot_L1B.py` |
| figures | `papers/bbp/figs/fig_cloud_measures.png`, `fig_cloud_pairs.png`, `fig_cloud_p1.png`, `fig_cloud_p2.png`, `fig_cloud_granule.png`, `fig_cloud_predict.png`, `fig_cloud_l1b.png`, `fig_cloud_mech_measure.png`, `fig_cloud_mech_aerosol.png`, `fig_cloud_mech_spectrum.png`, `fig_cloud_mech_profile.png`, `fig_cloud_panels_1.png` to `_3.png`, `fig_cloud_panels_faint_1.png` to `_3.png` |
| tables | `$PAB_DATA_DIR/scrutinize/clouds/cloud_measures.csv` (one row per matchup), `cloud_pairs.csv` (339 pairs, with the L1B measures), `cloud_l1b_measures.csv` (544 cycles), `cloud_tests.csv`, `cloud_mechanism.csv`, `cloud_panels_eye.csv` (the reading by eye) |
| text reports (the numbers of this report) | the same folder: `cloud_flags_report.txt`, `cloud_pairs_report.txt`, `cloud_tests_report.txt`, `cloud_predict_report.txt`, `cloud_white_report.txt`, `cloud_l1b_report.txt`, `cloud_l1b_measures_report.txt`, `cloud_mechanism_report.txt`, `cloud_panels_report.txt` |
| caches | the same folder: `cloud_boxes.h5` (flag boxes of 2,730 matchups), `l1b/<matchup_id>.h5` (L1B boxes), `cloud_pairs_spectra.npz`, `cloud_predict.npz`, `cloud_white.npz`, `cloud_l1b_profiles.npz`, `panels_blind/` (the coded images and their key) |
| run status and logs | the same folder: `cloud_flags_status.csv`, `cloud_l1b_status.csv`, `cloud_l1b_test.csv`, `cloud_white_status.csv`, `*.log` |
| `l2gen` runs with added light | `$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/runs/` |
| the `f` work and the eight earlier pairs | `papers/bbp/Analysis/f_estimates_report.md`, `atmospheric_corrections_report.md` |
| literature | Context of `papers/bbp/prompts/clouds.md`; `papers/bbp/context/feng2016.pdf` |
| discussion and logs | `papers/bbp/prompts/clouds.md` (Q&A/Prep 1–4, Q&A/Analysis 1–9, Logs) |
