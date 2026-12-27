# bbp from fits that leave out the red bands

*PAB v2.1 and its "blue fits" (stamp `2.1-blue`), PACE OCI L2 OC_AOP V3.2
against BGC-Argo. Report on `papers/bbp/prompts/bbp_fits_600nm.md`
(December 2026).*

## Summary

- **The question.** PACE bbp(700) is twice the BGC-Argo value near the
  backscatter direction in clear water. The bands beyond 600 nm come from a
  separate detector of OCI. Do they cause the excess? We refitted 2,730
  matchups without them (400–588 nm).
- **The answer: in part.** By a test fixed in advance, both terms are present.
  In the oligotrophic subset the median ratio R near backscatter falls from
  2.03 to 1.44. The near/far ratio of R falls from 1.79 to 1.51. About half of
  the near-minus-far excess stays without any red band.
- **This does not depend on the extrapolation to 700 nm.** The near/far ratio
  of the blue fits is 1.51–1.53 with the fitted slope, with the slope held at 1,
  and at 600 nm.
- **The red Rrs is higher than the blue fit predicts almost everywhere,** by
  7.5 × 10⁻⁵ sr⁻¹ (37 %) in the median and in 90 % of the matchups. A part of
  4–5 × 10⁻⁵ follows the position in the scan, not the angle to backscatter.
- **PACE alone does not explain the red difference.** On the same matchups, far
  from backscatter at 667 nm, Aqua MODIS sees 0.71 (0.58, 0.99) of it. By limits
  fixed in advance this does not settle how much is PACE's own. The part that
  follows the scan is seen by PACE and not by MODIS. The absorption of water
  cannot make up the rest.
- **The blue fit knows bbp(700) less well** (±12 % against ±8 %) and barely
  constrains the slope. Yet far from backscatter it scatters less against Argo
  than the standard fit, 0.20 against 0.25 dex.
- **Recommendation:** do not run the blue fits on all 15,971 matchups now, and
  do not adopt the cut as v2.2 yet (§7).

## 1. The question and the two readings

**R and the fit.** As in `red_scan_report.md` §1,

$$
b_{b,\rm nw}(\lambda) = B_{\rm nw}\left(\frac{600}{\lambda}\right)^{\beta},
\qquad 0 \le \beta \le 2 ,
\qquad
R \equiv \frac{b_{bp}^{\rm PACE}(700)}{b_{bp}^{\rm Argo}(700)} .
$$

**What was known.**

- R is high mid-swath and near backscatter, and follows the angle `back`
  between the pixel-to-sensor and pixel-to-sun directions (`red_scan_report.md`,
  `additive_offset_report.md`).
- The standard fits leave a positive red residual in 87 % of the sample. In
  20 % of them β sits near its floor of 0.
- The blue detector of OCI ends at 605.7 nm. The fitted spectrum has 76 bands at
  400–588 nm and 60 at 613–699 nm, all of the latter from the red detector.

**Two readings of the excess, and what each predicts for a fit without the red
bands:**

| | the red detector has its own error | one additive offset at all wavelengths |
|---|---|---|
| R near backscatter | falls towards 1 | stays high |
| observed red Rrs minus the prediction | positive in every zone, follows the scan pixel or the date | positive near backscatter only, follows `back` |
| R at the low edge | little change, or falls if the red error is everywhere | little change |

**Groups.** Near is `back` < 20°. Far is `back` > 50° in the test and in the
tables, unless said otherwise. Zones by cross-track pixel `iy`: low edge < 300,
mid-swath 500–1000, high edge ≥ 1000. The oligotrophic subset has Argo bbp(700)
of 3–8 × 10⁻⁴ m⁻¹.

## 2. The blue fit and how it was run

- **Standard fit:** PAB v2.1, 136 bands over 400–699 nm. **Blue fit:** the same
  model, priors, forward model and geometry, with the spectrum cut at 600 nm.
  Both see the same Rrs to the last bit, replayed from the v2.0 chain files.
- **Sample:** the Matchup Sample of `red_scan_report.md` §1, 2,730 matchups of
  577 floats.
- **The run:** Nautilus, 26 December 2026, 5.0 h with 50 workers. No fit failed.
  The fits are in a store of their own. The v2 database did not change.
- **They repeat.** 16 cycles fitted on two machines agree in R to 0.14 posterior
  half-widths (rms).
- **bbp(700) comes from the chains.** The database first held bbp at the last
  fitted band, 588 nm, under the name `bbp700`. PAB and the blue database are
  corrected. v2.1 values were not affected.

**The red prediction.** The posterior of a blue fit gives the model Rrs at the
60 red bands. The red difference is

$$
\Delta_{\rm red} = \langle R_{rs}^{\rm obs} - R_{rs}^{\rm pred}\rangle_{618-672\,\rm nm} ,
$$

over the 12 gas-free bands of the red continuum.

![Pilot](../figs/fig_blue_pilot.png)

*Figure 1 (`Analysis/py/blue_table.py pilot`). The 16 cycles of the eight
`l2gen` pairs, near cycle left of its far cycle. Look at the grey points
(observed) against the dashed red line (predicted by the blue fit) beyond
600 nm. In the near cycles with large R, and in the two mid-swath far cycles
1902605/221 and 5905505/236, the points lie above it. In the low-edge cycles of
3902641 they do not.*

**Quality of the fits,** standard → blue

| | all | near | far |
|---|---|---|---|
| matchups | 2,730 | 590 | 605 |
| median β below 0.1 | 546 → 1 | 219 → 0 | 43 → 0 |
| median β | 0.44 → 1.51 | 0.19 → 1.56 | 0.86 → 1.55 |
| χ² per band over the 76 blue bands, median | 0.31 → 0.22 | 0.37 → 0.25 | 0.29 → 0.22 |

- **β leaves its floor when the red bands go.** So it is the red bands that push
  the standard fit there.
- **12 matchups are left out of both fits,** because χ² per band of the blue fit
  is above 2. The rule was fixed before R was looked at. 2,718 remain, among them
  343 near and 330 far in the oligotrophic subset.

## 3. The test and its outcome

**Fixed before the fits:** the red bands drive the excess if the median R near
falls below about 1.3 *and* the near/far ratio below about 1.2. They do not if R
stays above about 1.7. In between, both terms are present.

| oligotrophic subset | standard | blue | change |
|---|---|---|---|
| median R near | 2.03 (1.87, 2.15) | **1.44** (1.37, 1.52) | −0.59 (−0.67, −0.47) |
| median R far | 1.13 (1.05, 1.20) | 0.95 (0.89, 1.02) | −0.18 (−0.24, −0.12) |
| near / far | 1.79 (1.59, 2.03) | **1.51** (1.38, 1.67) | −0.28 (−0.41, −0.16) |

*95 % ranges, resampling floats.*

**Both terms are present.** All 10,000 resamples give this outcome. So do the
data without the exclusion rule.

| median R | all: n | standard | blue | oligotrophic: n | standard | blue |
|---|---|---|---|---|---|---|
| near | 587 | 1.67 | 1.23 | 343 | 2.03 | 1.44 |
| far | 604 | 1.00 | 0.85 | 330 | 1.13 | 0.95 |
| low edge | 696 | 1.01 | 0.88 | 408 | 1.14 | 0.97 |
| mid-swath | 1,058 | 1.57 | 1.15 | 573 | 1.92 | 1.37 |
| mid-swath and near | 562 | 1.69 | 1.25 | 326 | 2.08 | 1.46 |
| mid-swath and not near | 496 | 1.43 | 1.07 | 247 | 1.79 | 1.27 |

![R against R](../figs/fig_blue_R_vs_R.png)

*Figure 2 (`blue_test.py`). R of the blue fit against R of the standard fit.
Diamonds are the medians. Look at the red and the blue points at the same
abscissa: near and far lie on one curve, which drops further below the diagonal
as R grows.*

![Trends of R](../figs/fig_blue_R_trends.png)

*Figure 3 (`blue_test.py`). Median R of both fits against the cross-track pixel,
`back` and Argo bbp(700), with bootstrap 16–84 % ranges. Look at the shapes: the
blue fits (red curves) keep every trend of the standard fits, with a smaller
amplitude and a lower level.*

- **Near minus far falls from 0.89 to 0.48,** so 54 % of it stays.
- **R falls everywhere,** and ends slightly below 1 far from backscatter. A blue
  R nearer to 1 is therefore not by itself a better value.
- **The fall follows the size of R, not the geometry.** At a standard R of
  1.8–2.4, near and far fall by 0.70 and 0.69. At 0.6–1.0 they fall by 0.96 and
  0.99.

**Δbb near backscatter** (R = 1 + Δbb/bbp, as in `additive_offset_report.md` §2)

| model | standard | blue |
|---|---|---|
| additive: Δbb (10⁻⁴ m⁻¹), χ² (4 dof) | 5.0 ± 0.2, 20.5 | 1.8 ± 0.1, 115.5 |
| additive with a scale g: Δbb (10⁻⁴ m⁻¹) | 7.3 ± 0.6 | 4.6 ± 0.3 |
| its g, χ² (3 dof) | 0.81 ± 0.04, 2.8 | 0.75 ± 0.02, 6.0 |

The additive model alone fails for the blue fits, whose R goes below 1 at high
bbp. With a scale, 63 % of Δbb stays.

## 4. The red difference

![Red difference](../figs/fig_blue_red_difference.png)

*Figure 4 (`blue_red.py`). Observed minus predicted red Rrs per matchup, with
medians. Look at how far the whole curve lies above zero, at the step near
`iy` 400–500 (top left), and at the near and far curves, which agree where they
share a pixel range or a level. Part of the rise with the red level (bottom
right) is built in, because the observed Rrs is on both axes.*

| 10⁻⁵ sr⁻¹ | median (16, 84 %) | above zero | observed / predicted | residual of the standard fit |
|---|---|---|---|---|
| all | 7.5 (1.7, 15.1) | 90 % | 1.37 | 5.3 |
| low edge | 6.1 (0.5, 13.1) | 87 % | 1.32 | 4.8 |
| mid-swath | 8.8 (3.0, 17.7) | 94 % | 1.41 | 5.9 |
| high edge | 8.1 (2.1, 15.7) | 90 % | 1.41 | 6.3 |
| near | 8.4 (2.7, 18.2) | 94 % | 1.39 | 5.6 |
| far | 6.8 (0.5, 14.2) | 87 % | 1.34 | 5.2 |

- **The standard fit removes about a third of it** by raising bbp. The rest is
  its known red residual, +0.42σ over 613–699 nm. In the blue fits it is
  +0.63σ.
- **There is no trend with the date** (ρ = −0.05).

**It follows the scan pixel, not `back`** (95 % ranges)

| comparison, 10⁻⁵ sr⁻¹ | all matchups | within floats |
|---|---|---|
| mid-swath: near − not near | −0.5 (−1.4, +0.6) | −0.1 (−2.6, +3.6) |
| not near: mid-swath − low edge | – | +2.7 (+0.5, +5.5) |
| `back` > 40°: mid-swath − low edge | +6.3 (+4.5, +8.8) | – |
| `back` > 40°: high edge − low edge | +4.4 (+1.6, +9.6) | – |

- A joint fit within floats gives +4 to +5 for `iy` > 500 against the low edge,
  and −1.4 (−3.7, +0.6) for `back` < 20° against > 50°.
- The two edges have the same view angle (about 50°), so view angle alone does
  not explain it.
- The effect is small against the scatter: `iy` and `back` explain 5 % of the
  variance within floats. In the oligotrophic subset alone the last two rows of
  the table are not significant.

![Red spectrum](../figs/fig_blue_red_spectrum.png)

*Figure 5 (`blue_red.py`). Left: the red difference per band, near and far.
Middle: near minus far within 34 floats, of the observed Rrs (black) and of the
part the blue fit does not predict (green). Right: three shapes fitted to the
near group over the 14 gas-free bands at 613–672 nm. Grey bands are left out.
Look at how flat the near curve is, and at the green curve, which has the shape
of the black one at half its size.*

- **Near backscatter it is close to a constant,** 8.3 × 10⁻⁵ sr⁻¹ up to 672 nm,
  with 9 % left over. A scale of the prediction leaves 35 %.
- **Far from backscatter** it rises from 3.5 at 620 nm to 8.6 at 660 nm, and no
  simple shape fits well.
- **The blue fit predicts about half of the red offset near backscatter.** The
  other half, 4.9 (1.5, 6.4) on the continuum, is extra. Near is always
  mid-swath, so by the comparisons above this half belongs to the scan.
- **The O₂ bands at 630 and 688 nm** show the gas residuals of
  `red_scan_report.md` §5.

**The interval of the prediction is not a full error.** The observed continuum
lies inside it in 4 % of the matchups. It holds only the uncertainty of the fit
parameters, 0.7 × 10⁻⁵ sr⁻¹. The noise of the observed continuum is 2.9 if the
bands are independent and 10.2 if they share one error. The red difference is a
result of the sample, not of one matchup.

**Detector or model? MODIS as the referee**

![PACE, MODIS and the prediction](../figs/fig_blue_modis_red.png)

*Figure 6 (`blue_modis.py`). Left: MODIS minus the prediction against PACE minus
the prediction at 667 nm, far group. Look at the diamond: on the solid line MODIS
would see all of the difference, on the dashed line none. Middle: the medians by
PACE's scan zone. Look at the blue points, which stay level while the red ones
rise. Right: median spectra of the far group. The MODIS points lie on PACE and on
the blue fit below 550 nm. At 667 and 678 nm they lie well above the prediction.*

The test uses the 831 matchups of `modis_compare_report.md` that pass our rule.
P, M and F are PACE, MODIS and the prediction in the MODIS bands. The number is
the share s = median(M − F) / median(P − F), far from backscatter at 667 nm. Set
in advance: above 0.75 the difference is not PACE's own, below 0.25 it is, and it
is not settled if the 95 % range crosses a limit.

| 10⁻⁵ sr⁻¹ | matchups | P − F | M − F | s |
|---|---|---|---|---|
| **far, 667 nm (the test)** | 186 | 7.1 (6.0, 8.0) | 5.0 (4.2, 6.6) | **0.71 (0.58, 0.99)** |
| far, 678 nm | 186 | 5.3 (4.3, 6.0) | 6.8 (5.6, 8.4) | 1.29 (1.03, 1.74) |
| near, 667 nm | 177 | 8.1 (7.1, 9.0) | 3.1 (1.3, 5.2) | 0.38 (0.16, 0.65) |
| low edge, 667 nm | 196 | 6.6 (5.6, 7.3) | 5.1 (4.2, 6.7) | 0.77 (0.60, 1.00) |
| mid-swath, 667 nm | 327 | 8.4 (7.9, 9.4) | 4.7 (3.0, 6.0) | 0.56 (0.35, 0.72) |
| high edge, 667 nm | 176 | 9.3 (7.9, 10.9) | 5.7 (4.3, 6.7) | 0.62 (0.46, 0.79) |

- **The outcome is "not settled".** The range crosses 0.75. But it lies wholly
  above 0.25, so PACE's own error alone is excluded.
- **MODIS lies about 5 × 10⁻⁵ sr⁻¹ above the prediction in every zone.** That is
  the part common to all geometries.
- **The part that follows the scan is PACE's.** From the low edge to mid-swath
  P − F rises by 1.8 (0.7, 3.1) and M − F does not, −0.4 (−2.3, 1.1). P − M rises
  by 2.2 (0.5, 5.4).
- **The prediction is not off through the blue.** In the far group MODIS, PACE and
  the blue fit agree at 531 and 547 nm within the ranges (M / P is 1.00 at
  547 nm). Rescaling the prediction by M / P at 547 nm gives s of 0.71–0.82.
- **The land band at 645 nm disagrees:** MODIS is 5.3 below the prediction there.
  It is not an ocean band, and `modis_compare_report.md` does not use it. We do
  not either, but it is not explained.

**What the model would need,** far group

| λ (nm) | observed − predicted | factor on a_w that closes it | Raman term of the model | fluorescence term |
|---|---|---|---|---|
| 620 | 2.1 | 0.93 | 2.7 | 0.0 |
| 640 | 3.7 | 0.86 | 2.1 | 0.0 |
| 667 | 6.8 | 0.69 | 1.4 | 0.7 |
| 683 | 4.2 | 0.78 | 1.2 | 2.8 |
| 699 | 2.3 | 0.88 | 0.9 | 1.1 |

- **Water absorption: excluded.** The published uncertainty is about 1 % in the
  red (0.410 ± 0.004 m⁻¹ at 660 nm) and the change with temperature is of the
  same order for 10 °C (IOCCG 2018, Table 1.1). The model would need 31 % less at
  667 nm.
- **Raman scattering: unlikely.** Its term would have to be about six times larger
  at 667 nm, but only twice at 620 nm.
- **Fluorescence: not by itself.** Its term peaks at 683 nm and is zero below
  650 nm. The gap peaks near 660–667 nm.
- **Still possible:**
  - an additive error of about 5 × 10⁻⁵ sr⁻¹ that both sensors share, for
    example from the common atmospheric correction;
  - a backscatter in the red higher than the power law continues from the blue;
  - an error of the forward model in strongly absorbing water.

**The limit of this test.** PACE and MODIS share NASA's processing code and are
both calibrated against a buoy, and MODIS is degraded in this period. So the
part both see is not PACE's detector, but it need not be the model either.

## 5. What the blue fit loses

![Widths](../figs/fig_blue_widths.png)

*Figure 7 (`blue_loss.py`). Widths (16–84 %) of the posteriors of both fits.
Look at β (third panel), whose width in many blue fits comes close to that of
the flat prior alone, and at the last panel: bbp is best known near 560 nm, and
the blue fit loses most at 700 nm.*

| median width, standard → blue | log₁₀ bbp(700) (dex) | log₁₀ B_nw (dex) | β |
|---|---|---|---|
| all | 0.067 → 0.096 | 0.046 → 0.056 | 0.56 → 0.92 |
| oligotrophic, near | 0.050 → 0.089 | 0.037 → 0.050 | 0.33 → 0.79 |
| oligotrophic, far | 0.093 → 0.099 | 0.060 → 0.065 | 0.69 → 0.82 |

**Amplitude or slope?** Because log bbp(700) = log B_nw + β log(6/7), the change
between the fits has two parts:

| change of log₁₀ bbp(700) | total | from B_nw | from β |
|---|---|---|---|
| oligotrophic, near | −0.138 | −0.063 | −0.076 |
| oligotrophic, far | −0.083 | −0.042 | −0.033 |

**The scatter against Argo gets smaller.** Half of the 16–84 % range of log₁₀ R
in the far group goes from 0.250 (0.227, 0.278) to 0.196 (0.170, 0.220) dex. The
rank correlation with Argo rises from 0.49 to 0.56, so this is not only a
narrower range. The red bands add scatter to bbp(700).

**The level depends on β, the near excess does not:**

| blue fits, oligotrophic | median R near | median R far | near / far |
|---|---|---|---|
| fitted β (the test) | 1.44 | 0.95 | 1.51 (1.39, 1.67) |
| β held at 1 (from the same chains) | 1.62 | 1.06 | 1.53 (1.39, 1.69) |
| B_nw at 600 nm / Argo bbp(700) | 1.83 | 1.22 | 1.51 (1.37, 1.66) |

**So the blue bbp(700) is usable for relative differences,** between places and
dates. Its absolute level is not known to better than 10–15 %. It still carries
the near-backscatter excess.

## 6. What this changes in earlier statements

**In "What we know so far" of `bbp_fits_600nm.md`**

| statement there | after this work |
|---|---|
| The standard fits leave a positive red residual, which correlates with β | Holds. The residual is what is left of a larger difference, 7.5 × 10⁻⁵ sr⁻¹. The red bands are what pushes β to its floor: 20 % of the standard fits have β < 0.1, and one blue fit |
| R is high mid-swath and near backscatter; Δbb ≈ 5 × 10⁻⁴ m⁻¹ | Holds without the red bands, weaker: 1.37 mid-swath, 0.97 at the low edge. With a scale, Δbb is 7.3 with the red bands and 4.6 × 10⁻⁴ without |
| The Rrs offset near backscatter is not confined to the red | Confirmed through the fit: the bands below 600 nm alone give a near excess. They predict half of the red offset |
| The mid − low offset matches a flat extra bb | Holds roughly. In the red there is an extra part that follows the scan |
| R is set mostly by the red end of the fit; not tested | Tested, and not supported as it stands. See below |

**In `atmospheric_corrections_report.md` §12** (not edited; for you to change)

- **The statement:** "R is set mostly by the red end of the fit, so this says
  little about the blue."
- **What the blue fits show:** the red bands raise R near backscatter by about
  1.4 times (2.03 against 1.44), but about half of the near-minus-far excess
  comes from the bands below 600 nm.
- **For the pairs of that section:** the near cycles 33, 41, 16 and 44 of
  3902641, 1902605/309 and 2902882/96 have a blue R of 1.41–3.03, and their far
  cycles 0.65–1.10. The near cycles stay high without any red band.
- **Suggested text:** "The red end of the fit raises R, but a fit of 400–588 nm
  alone still gives near cycles of 1.4–3.0 and far cycles of 0.65–1.1
  (`bbp_fits_600nm_report.md`). So the comparison points to the near cycle in the
  blue as well."

**In `red_scan_report.md` §8, point 2** (optional): the drop of β to 0, which
amplifies R near anti-solar, comes from the red bands.

## 7. What is still open, and the recommendation

**Open**

1. **What makes the 5 × 10⁻⁵ sr⁻¹ that both PACE and MODIS show?** Not PACE's
   detector and not the absorption of water (§4). An error shared by the two
   processings, or the model. In-situ red Rrs in clear water, from a radiometer
   that needs no atmospheric correction, would tell them apart. We have none here.
2. **What makes the part that follows the scan?** It is PACE's, since MODIS does
   not show it. The detector or the atmospheric correction: not told apart.
3. **What causes the half of the excess that needs no red band?** It is the
   additive offset near backscatter. `modis_compare_report.md` and
   `f_estimates_report.md` treat its cause.
4. **The absolute level of bbp(700)** in a fit without the red bands. It rests on
   the prior of β.

**Blue fits of all 15,971 matchups: not now.**

- The sample has answered the question: the outcome is the same in all
  resamples. More matchups would narrow the numbers and not change them.
- The rest of the matchups fail the limits of the Matchup Sample in time,
  distance or flags, so they would add noisier comparisons with Argo.
- The cost would be about 24 h on one Nautilus node with 50 workers, for the
  13,241 matchups not yet fitted, and 14 GB of chains. It is affordable if a
  later question needs them.

**Adopting the cut as v2.2: not yet.**

- **For it:** β leaves its floor, the scatter against Argo falls by a fifth, and
  half of the near excess goes.
- **Against it:**
  - half of the near excess stays, so the cut does not solve the problem;
  - R falls to 0.85 far from backscatter over all bbp, below Argo;
  - the level of bbp(700) would rest on a prior;
  - PACE's red detector is not the only cause of the misfit, so the cut would hide
    a mismatch that MODIS shows too (§4).
- **The MODIS test does not change this recommendation,** but it changes the next
  step. Whatever its cause, the red Rrs and the model disagree by about
  5 × 10⁻⁵ sr⁻¹ at every geometry, and the standard fit turns that into bbp. A
  better candidate for v2.2 than a cut is a fit that keeps the red bands and
  allows for the mismatch: a free additive term beyond 600 nm, or a larger red
  uncertainty. It could be tried on the 16 pilot cycles, then on this sample.
- **Any fit with a weak red** needs a tighter prior on β. With β held at 1 the
  width of bbp(700) falls from 0.096 to 0.048 dex. The existing chains can show
  the effect of such a prior before any new fit.
- **Until then** the blue fits serve as a check beside v2.1.

## Files

| item | path |
|---|---|
| table and quality; pilot and figure 1 | `papers/bbp/Analysis/py/blue_table.py` |
| the test; figures 2 and 3 | `papers/bbp/Analysis/py/blue_test.py` |
| the red difference; figures 4 and 5 | `papers/bbp/Analysis/py/blue_red.py` |
| what is lost; figure 7 | `papers/bbp/Analysis/py/blue_loss.py` |
| MODIS as the referee; figure 6 | `papers/bbp/Analysis/py/blue_modis.py` |
| checks of the copied store; correction of the 700 nm values | `papers/bbp/Analysis/py/blue_verify.py`, `blue_fix700.py` |
| database, chains, tables and text reports | `$PAB_DATA_DIR/scrutinize/blue_fits/` |
| discussion and logs | `papers/bbp/prompts/bbp_fits_600nm.md` (Q&A/Prep, Q&A/Blue fits) |
