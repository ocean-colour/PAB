# The size of the Rrs offset near backscatter: `f` for 99 pairs

*PAB v2.1, PACE OCI L2 OC_AOP V3.2 against BGC-Argo. Report on the work in
`papers/bbp/prompts/f_estimates.md` (prompts 1–7c, run 25–26 December
2026 on the workstation `profx`). It follows
[`atmospheric_corrections_report.md`](atmospheric_corrections_report.md),
which measured `f` for eight hand-picked pairs, and takes up its open
point 3. Written 26 December 2026. Every number comes from the text
reports listed under Files or from Q&A/Prep entries 4–12 of the prompt
doc. Where two sources differ, the machine-written report is used.*

## Summary

**The question.** Near the backscatter direction the L2 Rrs carries an
additive offset. In eight pairs of matchups its size at 442 nm was
2.5–4.2 % of the Rayleigh radiance in five pairs and under 1 % in three.
Those pairs were chosen for a large PACE/Argo bbp ratio. We ask how that
percentage, `f`, is distributed over pairs chosen without looking at the
offset, what it follows, and how much of its spread is noise.

**What was measured:**

- **99 real pairs and 41 control pairs** pass fixed limits (§2). A real
  pair is a near-backscatter cycle and a far cycle of one float. A
  control pair is two far cycles.
- **`f` needs no `l2gen` run.** A Python calculation of the Rayleigh
  radiance gives `f` to 0.006 percentage points on 40 pairs it was not
  built on (§3).
- **The median `f` is +1.39 %** (95 % range 1.01 to 1.73; 99 real pairs).
  For the control pairs it is −0.13 % (−0.81 to +0.48; 41 pairs). The
  difference is +1.52 % (0.76 to 2.37) (§5).
- **The typical offset is about half that of the pairs picked by hand.**
  The mean offset at 442 nm is 79 × 10⁻⁵ sr⁻¹.
- **One pair does not measure `f`.** The spread of `f` is 2.0 % for the
  real pairs, and the control pairs scatter as much. The intrinsic
  spread of the near-backscatter `f` is consistent with zero; at most
  about 1.8 % is allowed (§5).
- **Nothing we tested explains `f` firmly.** Of 30 comparisons none
  survives the correction for 30 tests. `back` of the near cycle is the
  best candidate (ρ = −0.26) (§6).
- **The mean offset does not have the shape of the Rayleigh radiance.**
  It follows `f` · Lr from 555 to 672 nm but falls short of it by 16 % at
  413 nm and 24 % at 400 nm (§7).

**What was excluded as the only cause** (all with p < 10⁻⁵ on the 99
pairs, §7 and §8): the same percentage of the Rayleigh radiance, of the
measured radiance, of the aerosol radiance or of Rrs at every band; a
constant radiance or Rrs; NO₂; a Rayleigh error of one percentage in the
visible, in the near infrared or in both; a calibration error common to all bands; added
white light.

**What is only suggested:**

- **The shape is that of an error in carrying the aerosol from the near
  infrared to the blue**: zero near 750 nm and growing towards the blue
  (p = 0.12). This shape was chosen after the first fits, as the best of
  51 models, and on the 64 pairs without a budget it fits less well
  (p = 0.015) (§7).
- **A radiance error of +1.9 % at 865–870 nm relative to 751–779 nm**
  gives the shape and the size (p = 0.03). It conflicts with the
  retrieved Ångström exponent and with NASA's calibration uncertainty,
  and it cancels if it is common to both cycles (§8).

**What is not established.** No cause is claimed. The size of the offset
equals about 1.4 % of the Rayleigh radiance at 442 nm, but `f` is a
measure of size, not a Rayleigh error. Two thirds of the pairs are in the
Mediterranean, and 11 floats hold 72 of the 99 pairs. A pair gives only a
difference: we still cannot say which cycle carries the offset.

## 1. The question and the terms

**Terms.** These follow `atmospheric_corrections_report.md`.

- **`back`**: the angle between the pixel-to-sensor and pixel-to-sun
  directions. `back` = 0 is exact backscatter.
- **Near** and **far**: `back` < 20° and `back` > 50°.
- **Real pair**: two matchups of one float, a near cycle and a far
  cycle, within the limits of §2.
- **Control pair**: two far cycles of one float within the same limits.
  The earlier cycle takes the place of the near cycle. Its `f` should be
  zero, so the scatter of the control pairs measures the noise.
- **Offset** of a pair: Rrs(near) − Rrs(far), in sr⁻¹, from the NASA L2
  spectra. Offsets are quoted in 10⁻⁵ sr⁻¹.
- **Lr**: the Rayleigh radiance at the top of the atmosphere. **La** is
  the aerosol radiance and **Lt′** the measured radiance after the gas
  and polarization corrections.
- **Rrs units**: a radiance term X becomes
  X · tg_sol · brdf / (t_sen · Es), so that Rrs is Lt′ minus Lr, La,
  glint and whitecaps, all in sr⁻¹. Every term below is in Rrs units.
- **`f`**, or `f_442`: 100 × offset(442 nm) / Lr(442 nm) of the near
  cycle, in %. For a control pair it is the Lr of the earlier cycle.
- **`f_fit`**: the one percentage of Lr that best fits the offset over
  the gas-free bands from 413 to 586 nm. It is used as a check.
- **Shortcut**: `f` with Lr computed in Python from the OCSSW Rayleigh
  tables, with no L1B file and no `l2gen` run.
- **Lr check**: an `l2gen` run of the near cycle with `f` · Lr removed
  at the 172 Rrs bands, the aerosol retrieval untouched. It gives the
  fraction of the offset removed at 555, 620 and 672 nm. The fraction at
  442 nm is 1 by construction.

**Ranges.** Unless noted, a range in brackets is a 95 % range from
resampling whole floats. Pairs of one float are not independent.

**Three goals** (prompt doc): the distribution of `f` over an unbiased
set of pairs; what `f` follows; how much of its spread is noise.

## 2. The pairs and the limits

**The limits** (`f_pairs.py`). The selection uses neither the bbp ratio
nor the offset.

- near cycle at `back` < 20°, far cycle at `back` > 50°;
- Argo bbp(700) of the two cycles within 20 %;
- Argo mixed-layer chlorophyll within 25 %;
- at most 30 days apart;
- one pair for each near cycle, with the far cycle closest in time.

**What each limit removes.** The start is every near/far combination of
one float with the far cycle at `back` > 40°.

| limit | combinations left | near cycles left | near cycles this limit removes on its own | near cycles left if only this limit is dropped |
|---|---|---|---|---|
| start | 3,876 | 472 | – | – |
| far at `back` > 50° | 2,455 | 420 | 52 | 121 |
| bbp within 20 % | 958 | 287 | 121 | 124 |
| chlorophyll within 25 % | 336 | 178 | 170 | 144 |
| at most 30 days | 146 | 99 | 230 | 178 |

The limit on days costs most: without it there would be 178 pairs.

**The sample.**

| | pairs | floats | distinct cycles | bbp within 10 % | days apart, 16/50/84 % |
|---|---|---|---|---|---|
| real | 99 | 33 | 172 | 68 | 3.3 / 10 / 15 |
| control | 41 | 23 | 72 | 24 | 5 / 17 / 24 |
| together | 140 | 42 | 222 | 92 | 4 / 10 / 20 |

![The pairs](../figs/fig_f_pairs.png)

*Figure 1 (`f_pairs.py`). Histograms of the 99 real pairs (blue, filled)
and the 41 control pairs (orange outline).*

- *Top left: `back` of the near cycle (real pairs only).*
- *Top right: days apart. Look at the control pairs: none is under 2.5
  days, and many lie at 20–22 days.*
- *Bottom: latitude and date of the near (or earlier) cycle. Look at
  the peak at 30–50° N and in mid-2025.*

**Limits of the sample.**

- **It is mostly Mediterranean.** 63 of the 99 real pairs lie there. 14
  are south of the equator.
- **Few floats hold most pairs.** 11 floats have three or more pairs and
  hold 72 of the 99. One equatorial Pacific float (1902347) has 11.
- **The pairs share far cycles.** 48 real pairs share their far cycle
  with another pair. The 99 pairs rest on 73 far cycles.
- **The chlorophyll match is weak for one float.** 8 real pairs (7 of
  float 3902641) and 2 control pairs have Argo chlorophyll below zero in
  both cycles. They are kept (decision F16).
- **The control pairs differ from the real pairs.**
  - They are further apart in time (medians 17 and 10 days; KS test
    p = 0.0004). Only 12 can be drawn with the days of the real pairs.
  - Both their cycles are at the swath edge. The earlier cycle has a
    median θ_v of 52°; a near cycle has 26°.
  - Only 41 exist where 50 were wanted, so all are kept.
  - 22 of their cycles are also in a real pair.
- **Three of the eight earlier pairs miss the limits:** 3902641/33–32
  (far cycle at `back` 46°), 1902605/309–221 and 5905505/206–236 (far
  cycle at 40–43°, and 440 and 231 days apart). The other five are among
  the 99.

## 3. The shortcut and its two tests

**The idea.** The offset is already in the NASA L2. Only Lr in Rrs units
needs `l2gen`. Two factors cancel:

```
Lr_Rrs = ρ_R · brdf / (μ0 · t_sol · t_sen)
```

ρ_R is the value of the OCSSW Rayleigh table with its pressure
correction. Neither the solar irradiance, the gas transmittance nor
ozone is needed. The relation for Es behind this holds to 1 part in 10⁴
at every band below 700 nm.

**What is computed** (`f_shortcut.py`, following the OCSSW source):

- **ρ_R** from the OCI Rayleigh tables: θ_s, θ_v, azimuth, wind speed
  and pressure.
- **brdf** from the Fresnel factors and the Morel f/Q table.
- **t_sol and t_sen** from the aerosol tables. The L2 file does not give
  the two aerosol models of the retrieval. The shortcut takes the two
  models that bracket the L2 `angstrom`, at the humidity of the pixel at
  925 hPa.

**First test: the 16 cycles of the eight earlier pairs.** The pass limit
was 2 % at 442 nm on every cycle.

| t_sol and t_sen from | largest error of Lr at 442 nm (%) |
|---|---|
| **the shortcut** | **0.13** |
| the same models at a fixed humidity of 80 % | 1.43 |
| Rayleigh only, no aerosol | 7.46 |

- Over the gas-free bands from 413 to 586 nm the largest error of the
  shortcut is 0.19 %.
- Each factor is within 0.07 % (ρ_R 0.01, brdf 0.07, t_sol 0.05,
  t_sen 0.07).
- The inputs agree with those of `l2gen`: angles to 0.007°, pressure to
  0.04 hPa, wind speed to 0.06 m s⁻¹, humidity to 0.04 %.
- `f` of the eight pairs agrees to 0.002 percentage points.

![First test of the shortcut](../figs/fig_f_shortcut_test.png)

*Figure 2 (`f_shortcut.py test`). The 16 cycles of the eight earlier
pairs.*

- *Left: the error of the shortcut Lr against wavelength, one line per
  cycle. The grey band is the pass limit of ± 2 %, and the dotted line
  is 442 nm. Look at how far inside the band the lines lie.*
- *Middle: the same with Rayleigh-only transmittances. Most lines leave
  the band, so the aerosol cannot be left out.*
- *Right: `f` from the shortcut against `f` from `l2gen` for the eight
  pairs, with the 1:1 line.*

**Second test: 40 pairs the code had not seen** (§4).

| pairs | | median difference, shortcut − `l2gen` | largest |
|---|---|---|---|
| 40 drawn | `f_442` | −0.0002 | −0.006 |
| | `f_fit` | −0.0002 | −0.006 |
| the eight | `f_442` | −0.0005 | −0.002 |
| | `f_fit` | −0.0004 | −0.002 |

Differences are in percentage points of `f`. Lr at 442 nm differs by
0.03 % in the median and at most 0.18 %.

![Second test of the shortcut](../figs/fig_f_shortcut_check.png)

*Figure 3 (`f_collect.py`). Top: `f_442` (left) and `f_fit` (right) from
the shortcut against `l2gen`, with the 1:1 line. Bottom: the difference.
Blue circles are the 30 real pairs drawn, orange squares the 10 control
pairs, black triangles the eight earlier pairs. Look at the scale of the
bottom panels: every difference is below 0.007 percentage points.*

**The shortcut passes both tests.** The 1σ of `f` for one pair is 1.1 %,
so the error of the shortcut does not matter. `f` below is the shortcut
value for every pair.

**A by-product: the aerosol model names.** `l2gen` numbers its aerosol
models from 1. The earlier code read them from 0, so every model name in
`atmospheric_corrections_report.md` §9 is one entry too low, and its
model-swap switch ran with the wrong models. The baselines, budgets,
offsets, `f` and the Lr check are not affected. The code is corrected
and the swap runs are redone (§11 lists the changes).

## 4. The `l2gen` runs and the Lr check

**The runs** (`f_batch.py`). 30 real and 10 control pairs were drawn at
random (seed 20261225), without looking at `f` and without the pairs
already run. That is 76 cycles.

- All 40 pairs finished; none is lost.
- All 76 baselines equal the NASA L2 at the fitted pixel within one
  quantization step, and all budgets close.
- Two Lr checks failed at first, both for pairs with a negative `f`.
  A crash in the power-law fit was fixed and they were run again.
- One Lr check (3902641/33–40) first used the run of the older pair
  33–32. It was found because the check removed 0.91 of the offset at
  442 nm, not 1, and was repeated.

**The Lr check.** "No offset" means less than 2σ at 442 nm.

| | 30 real pairs drawn | the eight earlier pairs |
|---|---|---|
| no offset to check | 19 | 3 |
| **with an offset** | **11** | **5** |
| closes: 0.8–1.2 at 555, 620 and 672 nm | 1 | 3 |
| over-corrects in the red: above 1.2 at 620 and 672 nm | 3 | 2 |
| under-corrects in the red: below 0.8 at both | 1 | 0 |
| mixed | 6 | 0 |

- **The three pairs that closed among the eight were not typical.** Of
  the 11 drawn pairs with an offset, one closes. It is again from float
  3902641.
- **The fractions are mostly noise.** In the red the 1σ of the offset is
  about 14 × 10⁻⁵ sr⁻¹, about as large as the offset itself.
- **What remains, in σ, says more.** With the noise at 442 nm counted
  too, 10 of the 11 pairs are within 2σ at all three bands. The
  exception is 6990685/66–72 (`f` = −3.8 %).
- **No common trend:** the median fraction of the 11 pairs is 1.13, 0.95
  and 1.06 at 555, 620 and 672 nm.
- **So the shape of Lr is allowed in most single pairs, but not shown.**
- **`l2gen` adds nothing to the arithmetic here.** The offset minus
  `f` · Lr equals what the Lr check leaves to 0.5 × 10⁻⁵ sr⁻¹. The shape
  can therefore be tested on all 99 pairs without `l2gen` (§7).

**The budgets.** 35 real pairs from 18 floats now have an `l2gen`
budget: the 30 drawn and the five earlier pairs within the limits. §7
uses them for the terms other than Lr.

## 5. The distribution of `f` and the noise

![Distribution of f](../figs/fig_f_distribution.png)

*Figure 4 (`f_follow.py`). Left and middle: `f_442` and `f_fit` of the 99
real pairs (blue, filled) and the 41 control pairs (orange outline). The
dashed lines are the medians. The grey curve is the scatter expected
from the Rrs uncertainties alone. Look at two things: the real pairs are
shifted to the right, and both histograms are wider than the grey
curve. Right: the mean offset of the real pairs (blue) and of the
control pairs (orange) with their ranges, and the mean of `f` · Lr
(dashed). Below 442 nm the dashed line rises above the blue one (§7).*

**The distribution,** in %:

| | real (99) | control (41) | real − control |
|---|---|---|---|
| median `f_442` | +1.39 (1.01 to 1.73) | −0.13 (−0.81 to +0.48) | +1.52 (0.76 to 2.37) |
| median `f_fit` | +1.76 (1.10 to 1.97) | −0.02 (−0.90 to +0.24) | +1.78 (1.12 to 2.73) |
| 16th, 84th percentile of `f_442` | −0.32, +3.66 | −1.90, +1.54 | |

- **`f` is above zero in 81 of the 99 real pairs** and in 20 of the 41
  control pairs.
- **The pairs picked by hand were not typical.** Those with an offset
  gave 2.5–4.2 %. 21 of the 99 real pairs are in that range.
- **The median is stable:** 1.38 without the near cycles already run
  (93 pairs), 1.39 without the pairs with chlorophyll below zero (91),
  and 1.39 with one pair for each far cycle (73).
- **The Mediterranean** (63 pairs) has a median of +1.56 (1.18 to 2.29),
  and the rest (36 pairs) +1.12 (0.44 to 1.51). The difference is not
  significant (p = 0.12).
- **`f_442` and `f_fit` agree:** r = 0.96, and `f_fit` − `f_442` has a
  median of +0.09.
- **The largest values** are +9.9 % (6990686/24–20) and −7.9 % (control
  1902370/1–17). None was taken out.

**The noise.** The spread is half the 16–84 % width, in %. For this
comparison the control offsets are divided by the Lr of the real pairs.
The Lr of a control pair is larger, which would hide some of its noise.

| | real (99) | control (41) |
|---|---|---|
| spread of `f` | 1.99 (1.67 to 2.32) | 2.30 (1.46 to 2.81) |
| expected from the Rrs uncertainties | 1.11 | 1.25 |
| what is left, in quadrature | 1.65 (1.25 to 2.03) | 1.93 (0.76 to 2.52) |

- **The Rrs uncertainties explain about a third** of the variance of the
  real pairs (1.11² / 1.99²). 42 of the 99 real offsets exceed 2σ at
  442 nm, and so do 8 of the 41 control offsets.
- **The control pairs have the same excess.** So it is not special to
  near-backscatter. It can be a change of the water between the cycles,
  or an Rrs uncertainty that is too small. Neither was tested.
- **The intrinsic spread of the near-backscatter `f` is consistent with
  zero.** Real minus control, in quadrature, is −1.2 (−2.0 to +1.5).
  With the control `f` on its own Lr (spread 1.72) it is +1.0 (−1.2 to
  +1.8). So at most about 1.8 % can be intrinsic.
- **One `f` for all pairs is therefore allowed.** The values from 0.9 to
  3.9 % within float 3902641 need no explanation of their own.

**The mean of the control pairs is zero within its error:** −0.32 (−0.93
to +0.27), Wilcoxon p = 0.41.

- The far cycles do not drift by more than about 1 % in `f` between two
  cycles.
- **It does not say that the far cycles are right.** An error shared by
  all far cycles cancels in a control pair.

## 6. What `f` follows

**The test.** Spearman coefficients of `f_442` against 15 quantities, for
the near and for the far cycle: 30 comparisons on the 99 real pairs. The
first six by p-value:

| quantity | ρ | p | p, floats resampled | p after Holm, pairs / floats |
|---|---|---|---|---|
| surface pressure, near | −0.27 | 0.006 | 0.008 | 0.19 / 0.24 |
| **`back`, near** | **−0.26** | 0.010 | 0.003 | 0.29 / 0.085 |
| latitude, near | +0.20 | 0.05 | 0.03 | 1 / 0.89 |
| latitude, far | +0.18 | 0.07 | 0.06 | 1 / 1 |
| ozone, far | +0.17 | 0.09 | 0.13 | 1 / 1 |
| ozone, near | +0.12 | 0.23 | 0.30 | 1 / 1 |

- **None survives the correction for 30 tests.** Every other |ρ| is
  below 0.13. With 99 noisy pairs, a |ρ| of 0.2 is about the smallest
  that could be seen at all.
- **`back` is the most credible.** It was expected before the test, from
  `additive_offset_report.md`, and `f_fit` agrees (ρ = −0.25).
- **No sign of** the aerosol amount, `angstrom`, the ABSAER flag,
  humidity, wind speed, the date, θ_v or the scan pixel.
- **Region:** no difference between the 7 regions with 5 or more pairs
  (Kruskal-Wallis p = 0.14).

![f against the geometry](../figs/fig_f_vs_geometry.png)

*Figure 5 (`f_follow.py`). `f_442` against `back`, θ_s, θ_v, the scan
pixel `iy` and the air mass, for the near cycle (top) and the far cycle
(bottom). Blue dots are real pairs, orange squares control pairs (bottom
row only), and black diamonds the binned medians with their ranges. Each
title gives ρ and its p-value with floats resampled. Look at the top
left panel: the medians fall from about 2.4 % below 10° to about 1 %
beyond. The other panels are flat.*

![f against the atmosphere](../figs/fig_f_vs_atmosphere.png)

*Figure 6 (`f_follow.py`). As figure 5, against `aot_865`, `angstrom`,
the ABSAER flag, the humidity at 925 hPa, wind speed, surface pressure
and ozone. Look at how flat the medians are against the aerosol
quantities. Surface pressure of the near cycle (top, sixth panel) is the
one panel with a trend.*

![f against the scene](../figs/fig_f_vs_scene.png)

*Figure 7 (`f_follow.py`). As figure 5, against the date, the latitude
and the cloud fraction in the 101 × 101 box. Right: `f_442` of the real
pairs by region, with the number of pairs and the median (diamond). Look
at the overlap of the regions.*

**Leads found after seeing the tables.** Their p-values are optimistic.

- **`back` in two bins.** The median `f` is +2.4 % at `back` < 10° (32
  pairs) and +1.2 % from 10° to 20° (67). The difference is 1.2 (0.4 to
  2.7).
- **θ_s within a float.** `f` falls with θ_s (ρ = −0.38; p = 0.09 after
  the correction, floats resampled). It is absent over all pairs
  (ρ = −0.12).
- **The difference in cloud fraction.** The cycle with more cloud in its
  box has the higher Rrs(442): ρ = +0.21 for the real pairs, +0.46 for
  the control pairs and +0.29 for both together (p = 0.0005, floats
  resampled). It is one of 20 extra tests and needs a check on other
  data. It is a source of scatter, not the cause of `f`: adjusted for
  it, the median `f` is +1.46 and the spread 1.92.

![f against days apart and by float](../figs/fig_f_days_floats.png)

*Figure 8 (`f_follow.py`). Left: `f_442` against the days apart, for the
real pairs (blue) and the control pairs (orange; divided by the Lr of
the real pairs). Look for a widening with the days: there is none.
Right: the 11 floats with three or more real pairs, sorted by their
median (diamond). Look at the scatter inside each float against the
change of the medians.*

- **Days apart:** neither `f` (ρ = −0.10) nor its spread (ρ = +0.11)
  changes with it. A stricter limit on the days would not reduce the
  noise.
- **Floats:** the spread is 2.2 % within a float and 0.9 % between
  floats (p = 0.04; with `f_fit`, p = 0.12). Pairs of one float often
  share a far cycle. With each far cycle used once, nothing is left
  between floats (9 floats, 43 pairs, p = 0.93). So `f` is not shown to
  belong to a float or a place.

## 7. The shape of the offset and the mismatch in the blue

**The mean offset against `f` · Lr** (99 real pairs, 10⁻⁵ sr⁻¹). `f` is
set at 442 nm, so nothing is left there by construction.

| band (nm) | offset | `f` · Lr | left (95 %) | in σ |
|---|---|---|---|---|
| 400 | 99 | 131 | −32 (−39 to −24) | −8.6 |
| 413 | 95 | 113 | −18 (−22 to −12) | −6.8 |
| 442 | 79 | 79 | 0 | – |
| 490 | 56 | 48 | +7 (+3 to +12) | +3.1 |
| 555 | 30 | 27 | +3 (−4 to +10) | +0.8 |
| 620 | 18 | 16 | +2 (−3 to +7) | +0.7 |
| 672 | 9.5 | 11.5 | −2 (−6 to +3) | −0.9 |

- **From 555 to 672 nm the mean offset follows Lr.**
- **Below 442 nm it does not.** The offset flattens where Lr keeps
  rising. The log-log slope from 400 to 500 nm is −3.0 for the offset
  and −5.0 for `f` · Lr; the difference is 2.0 (1.2 to 3.7).
- **A slope over the whole visible hides this:** from 413 to 672 nm both
  are −4.65.
- The bands at 400, 413 and 490 nm were added after seeing the mean
  spectrum. The plan had the three red and green bands only.

**The flattening is in the data** (`f_blue.py`). The shortfall of the
offset against `f` · Lr at 400 nm, in %:

| test | pairs | shortfall at 400 nm |
|---|---|---|
| mean | 99 | 24 (17 to 39) |
| median | 99 | 20 (3 to 48) |
| one vote per float | 99 | 21 (14 to 34) |
| Mediterranean / elsewhere | 63 / 36 | 24 (16 to 53) / 25 (5 to 41) |
| `back` < 10° / 10–20° | 32 / 67 | 23 (14 to 40) / 26 (16 to 44) |
| `f_fit` in place of `f_442` | 99 | 24 (17 to 39) |
| `f` set at 555 nm | 99 | 32 (11 to 57) |
| pairs with a budget / without | 35 / 64 | 21 (10 to 39) / 26 (18 to 44) |

- One weak spot: the median of the 35 pairs alone shows 3 % (−6 to
  +41).
- **It is not in the scatter of the control pairs.** The first principal
  component of their offsets holds 97 % of the variance and follows Lr
  from 400 to 500 nm (slope difference −0.3; −0.8 to +0.5).
- **This weakens an older argument.** Pairs with no change of `back`
  scatter with nearly the shape of Lr. So a single offset that looks
  like Lr is no evidence for a Rayleigh error.

**The fits.** Each shape has one free amplitude and is fitted to the
mean offset of the 99 pairs from 400 to 672 nm. Lr is that of each pair;
the other shapes are means over the 35 pairs with a budget. Two fits are
quoted:

- **the weighted fit** (bands weighted by the error of the mean): its
  amplitude, and what it leaves at 400/413/442/490/555/620/672 nm;
- **the test with the full covariance of the bands:** its amplitude and
  its p-value. A small p means the shape is wrong. The bands are
  strongly correlated, so only this test compares the shapes fairly.

| shape | amplitude, weighted | left, weighted (10⁻⁵ sr⁻¹) | amplitude, full covariance (95 %) | p |
|---|---|---|---|---|
| Lr | +1.6 % | −37/−22/−3/+6/+2/+1/−2 | +0.8 % (0.4 to 1.2) | 2 × 10⁻⁸ |
| Lt′ | +1.2 % | −22/−11/+1/+5/+2/0/−4 | +1.0 % (0.6 to 1.2) | 2 × 10⁻⁷ |
| Rrs | +11 % | −13/−12/−12/−10/+10/+14/+7 | +3.8 % (2.6 to 4.7) | 5 × 10⁻⁷ |
| La | +5.9 % | +66/+62/+49/+28/+4/−5/−12 | +2.0 % (1.1 to 3.0) | 2 × 10⁻⁸ |
| **La and a constant Rrs** | – | +8/+11/+9/+3/−5/−2/−1 (full covariance) | +41 % (32 to 46), −141 (−162 to −110) × 10⁻⁵ sr⁻¹ | 0.04 |
| **La · ln(750/λ)** | +0.26 (0.18 to 0.34) | +7/+10/+9/+4/−4/−1/−1 | +0.28 (0.22 to 0.31) | 0.12 |

- **Excluded as the only cause** (p < 10⁻⁵): the same percentage of Lr,
  of Lt′ (a calibration error), of La or of Rrs at every band; a
  constant radiance; white light; a constant Rrs; and NO₂.
- **Lr with a second term fails too.** Lr with singly scattered Rayleigh
  light is the best of these (p = 3 × 10⁻⁴), with −3.5 % and +5.7 %.
  Opposite signs of that size make no physical sense.
- **Lr, Lt′ and singly scattered Rayleigh light cannot be told apart**
  by shape (likeness 0.998 to 1.000). All three fail.
- **La and a constant:** an amplitude of 41 % is not physical in itself.
  The two terms nearly cancel towards the near infrared. Together they
  describe an error of the *slope* of the aerosol spectrum.
- **La · ln(750/λ)** says that with one number. The aerosol of the near
  cycle would need an Ångström exponent larger by about 0.3, counted
  from 750 nm. Next to it, Lr gets −0.4 % (−0.8 to +0.1), so Lr is not
  needed.
- **It fits the UV, which no fit used.** The `l2gen` runs also hold
  346–400 nm. What is left there (35 pairs, 10⁻⁵ sr⁻¹, 1σ):

| | 351 nm | 371 nm | 390 nm |
|---|---|---|---|
| offset | +125 ± 45 | +108 ± 38 | +106 ± 34 |
| Lr leaves | −176 ± 28 | −114 ± 18 | −61 ± 14 |
| La · ln(750/λ) leaves | −13 ± 28 | −13 ± 22 | 0 ± 19 |

![The shape of the offset in the blue](../figs/fig_f_blue.png)

*Figure 9 (`f_blue.py`). Left: the mean offset of the 99 real pairs
(blue, with its range) and four fitted shapes: Lr (black), Rrs (green),
La and a constant (red), and the aerosol error that is zero at 750 nm
(purple). Middle: the offset minus each model. Look at the black line:
Lr leaves −37 × 10⁻⁵ sr⁻¹ at 400 nm, and the red and purple lines stay
within about 10. Right: the same for the 35 pairs with a budget,
extended to 350 nm. The grey part was not used in the fit. Look at Lr
running far above the offset there, while the red and purple lines stay
on it.*

**Cautions.**

- **The shape was chosen after seeing the first fits,** and it is the
  best of 51 models. So its p-value is optimistic.
- **It fits the two halves of the sample unequally:** p = 0.93 on the 35
  pairs with a budget, but 0.015 on the other 64. That is far better
  than Lr there (4 × 10⁻⁶), but not a good fit.
- **The anchor matters.** With the zero at 870 nm in place of 750 nm the
  fit fails (p = 2 × 10⁻⁴).
- **The offset does not grow with the aerosol** (99 pairs). It is 71 in
  the half with less aerosol and 88 × 10⁻⁵ sr⁻¹ in the half with 2.5
  times as much (`aot_865` 0.037 and 0.094; ρ = +0.10, p = 0.34). A line
  through the pairs gives +74 (40 to 103) at zero aerosol. A wrong slope
  of the aerosol models would give zero there.
- **The retrieved aerosol differs between the cycles.** Near minus far,
  `angstrom` is +0.19 (0.07 to 0.33) and `aot_865` −0.020 (−0.035 to
  −0.005). For the control pairs `angstrom` differs by −0.03 (−0.21 to
  +0.14). So the retrieval depends on the geometry. But a higher
  `angstrom` would lower the near Rrs, not raise it.
- **NO₂.** The runs correct for it from a monthly climatology (median
  5.5 × 10¹⁵ cm⁻², 35 near cycles). An error of 10¹⁵ cm⁻² is worth
  14 × 10⁻⁵ sr⁻¹ at 400 nm and 7 at 442 nm. It could matter for one
  pair, but its shape does not fit the mean.

**So "Rayleigh" is not the right name.** The offset is an additive term
whose size at 442 nm equals about 1.4 % of the Rayleigh radiance. A
Rayleigh error with another spectrum, such as a percentage that falls
towards the UV, is not excluded by these fits.

## 8. The test of a near-infrared error

**The question.** The offset has the shape of an aerosol error but does
not grow with the aerosol. `l2gen` measures the aerosol in the near
infrared and carries it to the visible. Would a small radiance error in
the near infrared give both facts?

**The aerosol bands.** `l2gen` uses eight bands here, not two
(`aer_opt = −18`): 751, 753, 774, 777 and 779 nm (**short**), and 865,
867 and 870 nm (**long**). The long bands set the aerosol amount. The
mean ratio of the short bands to them sets the slope.

**The runs** (`f_nir.py`). The gains of the short bands, the long bands
or all eight were changed by ± 0.5 and ± 1 %, and by ± 2 % for *long*
and *all*. The visible gains were not touched. That is 21 runs for each
of the 16 cycles of the eight earlier pairs, 336 in all. The runs with
unchanged gains give the baseline exactly.

**The eight pairs give the response of `l2gen` only.** They were picked
by hand for a large bbp ratio. The offset itself is taken from the 99
pairs.

**The response,** in 10⁻⁵ sr⁻¹ for +1 % of Lt (mean of the 8 near
cycles, median over the unflagged pixels of the box):

| bands changed | 351 | 400 | 442 | 490 | 555 | 672 nm | `angstrom` |
|---|---|---|---|---|---|---|---|
| short | −99 | −72 | −57 | −44 | −32 | −16 | +0.24 |
| long | +69 | +49 | +38 | +28 | +18 | +6 | −0.20 |
| all | −30 | −23 | −20 | −16 | −13 | −9 | +0.05 |

- **The aerosol step amplifies small errors.** 1 % at the long bands
  moves Rrs(442) by half of the mean offset of 79.
- **The response is close to linear** up to ± 2 %, at the pixel and over
  the box. For *long* at 442 nm the steps of −2, −1, +1 and +2 % give
  −74, −37, +34 and +67 (16 cycles).
- **The aerosol models do change.** At ± 1 % of *short* or *long* the
  fitted pixel keeps its models in 31–44 % of the cycles.
- **The response varies little between the eight near cycles:** 38 ± 6
  for *long* at 442 nm.

**The shape,** by the test of §7 (99 pairs, 400–672 nm, full
covariance; amplitudes in % of Lt):

| model | amplitude (95 %) | p |
|---|---|---|
| La · ln(750/λ), from §7 | 0.28 | 0.12 |
| **short and long, free mix** | +0.5 and +2.7 % | 0.03 |
| **long** | +1.9 % (1.5 to 2.2) | 0.03 |
| short | −1.0 % | 1 × 10⁻⁴ |
| all | −1.2 % | 2 × 10⁻⁷ |

- **An error of the long bands comes close.** In the weighted fit its
  amplitude is +1.8 % (1.3 to 2.3). It leaves at most 12 × 10⁻⁵ sr⁻¹
  from 400 to 672 nm and 10 × 10⁻⁵ sr⁻¹ in the UV, which was not fitted.
- What counts is the long bands *relative* to the short ones.
- **+1.8 % of Lt at 870 nm** is 4.2 % of the Rayleigh radiance or 3.4 %
  of the aerosol radiance at that band.

**Whole sources.** A real source acts on the visible too, not only
through the aerosol. With both parts added (99 pairs):

| source | p |
|---|---|
| Rayleigh error, the same percentage at every band | 8 × 10⁻⁹ |
| Rayleigh error, only in the near infrared | 1 × 10⁻⁶ |
| calibration error, the same percentage at every band | 9 × 10⁻⁹ |
| added white light (glint, foam, thin cloud, stray light) | 1 × 10⁻⁸ |

All four are excluded as the only cause.

![The near-infrared test](../figs/fig_f_nir.png)

*Figure 10 (`f_nir.py report`). Left: the change of Rrs for +1 % of Lt
at 751–779 nm (red), at 865–870 nm (green) and at all eight bands
(purple). The dotted lines are 751 nm and 870 nm alone. Look at the
signs: the two groups act against each other, and most of it cancels
when all eight change. Middle: the mean offset of the 35 pairs with a
budget (blue) and each response scaled to it; Lr is the black line. The
grey part was not used in the fit. Look at the green line, which stays
on the offset into the UV. Right: the change of Rrs(442) at the fitted
size against the aerosol radiance of each cycle (filled: near; open:
far). The blue line is the mean offset. Look for a rise with La: there
is little.*

**Three predictions,** for the long bands at the fitted +1.8 %:

| prediction | result |
|---|---|
| **no growth with the aerosol** | holds: +60 for the 8 cycles with less aerosol and +69 × 10⁻⁵ sr⁻¹ for the 8 with 1.6 times as much (ρ = +0.11) |
| **the retrieved aerosol** | **fails:** `angstrom` falls by 0.36, but the near cycles have it *higher* by 0.19. `aot_865` does not move, but the near cycles have it lower by 0.020 |
| **near against far** | the same error in both cycles cancels: +8 ± 6 × 10⁻⁵ sr⁻¹ is left of 79 |

- **The `angstrom` conflict is serious.** Without the error the near
  cycles would have to be higher by 0.55.
- **An error common to near and far is excluded** by the third test. The
  error would have to differ between the two geometries. The near and
  far cycles do sit at different scan positions (median `iy` 781 and
  144), so an error along the scan is not excluded by this test alone.

**The size is not plausible as a calibration error.**

- NASA's table gives 0.72–0.73 % for each of the eight bands, with a
  correlation of 0.97–0.98 between the short and the long ones. So
  their ratio is known to about 0.2 %. The error needed is 1.9 %.
- That table is for the instrument as a whole. It does not say how the
  error varies along the scan.
- The vicarious gains of these eight bands are exactly 1.

**So a near-infrared error is only allowed, and not likely.**

- **It cannot be** a Rayleigh error of one percentage, white light, a
  calibration error common to all bands, or any error common to near and far.
- **It could be** an error that separates 865–870 nm from 751–779 nm and
  changes with the geometry, such as a scan dependence of the
  calibration, or the gas absorption near 760 nm. Neither was tested,
  and both have the `angstrom` conflict.

## 9. Measured, excluded, suggested

| statement | status | sample |
|---|---|---|
| median `f` +1.39 % (1.01 to 1.73); control −0.13 % | measured | 99 real, 41 control |
| mean offset 79 × 10⁻⁵ sr⁻¹ at 442 nm | measured | 99 |
| spread of `f` 2.0 %; the control pairs scatter as much | measured | 99, 41 |
| intrinsic spread of `f` at most about 1.8 % | measured (upper limit) | 99, 41 |
| the offset falls short of `f` · Lr by 24 % at 400 nm | measured | 99 |
| a fixed percentage of Lr, Lt′, La or Rrs; a constant; NO₂ | excluded as the only cause | 99 |
| Rayleigh in the near infrared; common calibration; white light | excluded as the only cause | 99, response from 8 |
| any near-infrared error common to near and far | excluded | 8 |
| `f` falls with `back` | suggested; expected beforehand, fails the correction | 99 |
| shape of an aerosol error that is zero near 750 nm | suggested; chosen post hoc | 99; UV from 35 |
| +1.9 % at 865–870 nm against 751–779 nm | allowed, not likely | 99, response from 8 |
| more cloud in the box, higher Rrs(442) | suggested; post hoc, 1 of 20 extra tests | 140 |

**The three goals.**

| goal | answer | how firm |
|---|---|---|
| 1. distribution | median +1.4 %, spread 2.0 % | firm that it is above zero; the sample is mostly Mediterranean |
| 2. what it follows | perhaps `back`; nothing else | weak: none of 30 passes the correction |
| 3. noise | the control pairs scatter as much | firm that most of the spread is not special to near-backscatter; an intrinsic part up to 1.8 % is not excluded |

## 10. What is still open

1. **The cause.** No term of the correction is shown to be wrong. The
   offset has the shape of an error in carrying the aerosol to the blue,
   yet it does not grow with the aerosol.
2. **The aerosol models near backscatter.** A wrong phase function at
   scattering angles of 160–180° could pick a wrong model and give a
   wrong slope to the blue. The retrieved `angstrom` could then be too
   high while too little blue light is removed. That would solve the
   `angstrom` conflict of §8. It would not explain why the offset does
   not grow with the aerosol. It is not tested, and no fixed-aerosol run
   can be made for OCI.
3. **An error between 865–870 and 751–779 nm that changes with the
   geometry:** the scan dependence of the calibration, and the gas
   absorption near 760 nm. Not tested.
4. **Which cycle carries the offset.** A pair gives only a difference.
   The control pairs rule out a drift of the far cycles, not an error
   common to them. Prompt 9 of the prompt doc (single cycles against a
   reference Rrs) addresses this and has not been run.
5. **The excess scatter.** The Rrs uncertainties explain a third of the
   variance, for real and control pairs alike. Water change or
   uncertainties that are too small: not separated.
6. **The cloud lead** needs a test on other data.
7. **The sample.** 63 of 99 pairs are Mediterranean, and 11 floats hold
   72 pairs. The limit of 30 days removes 79 near cycles and does not
   reduce the noise (§6), so it could be dropped to widen the sample.
   That has not been done.
8. **A Rayleigh error with another spectrum** (a percentage that falls
   towards the UV) is not excluded. An independent Rayleigh calculation
   near backscatter stays deferred.
9. **The response of `l2gen` to near-infrared errors** rests on eight
   hand-picked pairs.

## 11. What this changes in the earlier documents

Nothing below has been edited. The changes are listed for JXP.

### (a) "What we know so far" of `f_estimates.md`

| it says now | it should say |
|---|---|
| Goals and the table: five pairs need 2.5–4.2 %, three less than 1 % | Keep the table as the eight earlier pairs. Add: over 99 pairs chosen without the offset the median is +1.39 % (1.01 to 1.73); 21 of 99 lie at 2.5–4.2 %; the control pairs give −0.13 % |
| "`f` is not a fixed function of the geometry. Four pairs of one float … need 3.9, 3.4, 2.5 and 0.9 %" | The spread of `f` (2.0 %) is no larger than that of the control pairs. One `f` for all pairs is allowed; at most about 1.8 % is intrinsic. The four values need no explanation of their own |
| "Region, humidity and the aerosol amount do not explain it in these eight pairs" | In 99 pairs none of 30 comparisons survives the correction. `back` of the near cycle is the best candidate (ρ = −0.26) |
| "In three pairs one percentage fits every band from 442 to 672 nm. In two it removes too much in the red" | Of 11 drawn pairs with an offset one closes; 10 of 11 allow the shape of Lr within 2σ. The mean offset follows `f` · Lr from 555 to 672 nm and falls short by 16 % at 413 nm and 24 % at 400 nm. Control pairs also scatter with the shape of Lr, so a match in one pair proves little |
| "The check cannot tell a Rayleigh error from a radiance error of the same size" | Still true for the check. Both are now excluded as the only cause by their shape (p ≤ 2 × 10⁻⁷) |
| "A pair gives only a difference" | Still open. Add: the mean of the control pairs is zero (−0.32; −0.93 to +0.27), which rules out a drift of the far cycles, not an error common to them |
| "One pair's offset is noisy … about 1.1 % in `f` … under 3σ per pair if the L2 uncertainties are right" | The 1.1 % is confirmed (1.11). But the pairs scatter by 2.0 %, also the control pairs. The Rrs uncertainties explain about a third of the variance |
| Title and Goals: "the Rayleigh percentage of the Rrs offset" | `f` is a measure of size. The offset is not a Rayleigh error of one percentage |
| (new) | The shape is that of an aerosol error that is zero near 750 nm; the offset does not grow with the aerosol; a near-infrared error is allowed but not likely; `l2gen` uses eight aerosol bands |

### (b) `atmospheric_corrections_report.md`

**§12, "What separates the pairs with an offset from those without".**

| it says now | it should say |
|---|---|
| "f is not a fixed property of the geometry … They need 3.9, 3.4, 2.5 and 0.9 %" | The 1σ of one pair is 1.1 % from the Rrs uncertainties, and pairs scatter by 2.0 % also without a change of `back`. The four values are consistent with one `f` plus noise |
| "It is not the region", "It is not humidity", "It is not the difference in aerosol amount" (eight pairs) | Confirmed on 99 pairs: no sign of region (p = 0.14), humidity or `aot_865`. Only `back` is a candidate (median `f` +2.4 % below 10°, +1.2 % at 10–20°; post hoc bins) |
| The question of the section: what separates pairs with and without an offset | Largely noise. 42 of 99 real offsets and 8 of 41 control offsets exceed 2σ at 442 nm |
| "Which cycle carries the error?" | Still open. Add the control result: no drift of the far cycles above about 1 % in `f` |
| The table of `f`, column "Lr check" | Keep. Add that these eight are not typical: median `f` of the 99 is +1.39 %, and one of 11 drawn pairs with an offset closes |

**§15, "What we conclude so far".**

| item | it says now | it should say |
|---|---|---|
| 2 | "Its size and spectrum match a few percent of the Rayleigh radiance … In three pairs that one percentage fits every band" | Its size at 442 nm equals about 1.4 % of Lr in the median of 99 pairs (2.5–4.2 % in the five picked pairs). Its spectrum does not match Lr: the mean offset is 24 % below `f` · Lr at 400 nm, and far below it in the UV |
| 3 | "An error of that size would have to be confined to the visible" | A Rayleigh error of one fixed percentage is excluded as the only cause in the visible (p = 2 × 10⁻⁸), in the near infrared (1 × 10⁻⁶) and at every band (8 × 10⁻⁹) |
| 4 | "The aerosol model can move Rrs … but not with its spectrum" | Add: the mean offset has the shape of an error in the aerosol slope, zero near 750 nm (post hoc, p = 0.12). It does not grow with the aerosol |
| 5 | "at one geometry it varies four-fold within a month, and three of eight … show little or none. Humidity, region and the aerosol amount do not explain which" | That variation is within the noise of single pairs. The intrinsic spread of `f` is consistent with zero (at most about 1.8 %) |
| 6 | "Eight pairs of four floats … are not a sample" | Now 99 pairs of 33 floats, chosen without the offset. Still no cause |
| Open 3 | "f over many pairs" | Done: this report |
| Open 1, 2, 4 | which cycle; what varies between pairs; an independent Rayleigh calculation | 1 and 4 stay open. 2 is answered in part: noise, and perhaps the cloud difference. Add the open points of §10 here |

**Other places.**

| place | it says now | it should say | from |
|---|---|---|---|
| Summary, third bullet | "Only two terms of the correction are large and steep enough" (Lr and Lt′) | Both are too steep in the blue for the mean offset of 99 pairs | entries 10, 11 |
| Summary, fourth bullet; §11 "these three offsets have the spectral shape of Lr"; §14 first row | the visible-only Lr check closes three pairs; "reproduces the offset" | A match in single pairs proves little: control pairs scatter with the shape of Lr too. Of 11 drawn pairs one closes | entries 9, 11 |
| Summary, "The size of the offset is not set by the geometry alone" | 0.9 to 3.9 % in one float | Within the noise of single pairs | entry 10 |
| Summary, "What is not established" | "The test cannot tell a Rayleigh error from a radiance error of the same size" | Both are excluded as the only cause by shape. The cause is open | entries 11, 12 |
| §2, options | "`aer_wave_short` 751, `aer_wave_long` 870" | Add: with `aer_opt = −18` the retrieval uses eight bands, 751–779 and 865–870 nm | entry 12 |
| §6, "Why the products cannot settle the sign" | "It matches the observed aerosol reflectance at the two NIR bands" | at eight bands: 870 nm sets the amount, the ratio of the others to it sets the slope | entry 12 |
| §6 (19 December) and §14 "Not tested", first bullet | an error of ε(λ, 870) "would need added aerosol radiance with an index near −4" | The mean offset is flatter in the blue: −3.0 from 400 to 500 nm. An aerosol-slope error that is zero near 750 nm fits it (p = 0.12); one that is zero at 870 nm does not (p = 2 × 10⁻⁴) | entry 11 |
| §6, "The offset does not follow the aerosol amount" (five pairs) | – | Confirmed on 99 pairs: +74 (40 to 103) × 10⁻⁵ sr⁻¹ at zero aerosol | entry 11 |
| §10, "does not explain it" | Lr at every band, two pairs | Confirmed on 99 pairs (p = 8 × 10⁻⁹) | entry 12 |
| §14, row "Aerosol amount or one factor on La" | "disfavoured" | One factor on La is excluded (p = 2 × 10⁻⁸). An error of its slope is the shape that fits | entry 11 |
| §14, new rows | – | Near-infrared radiance error: allowed, not likely (§8 here). NO₂: excluded as the only cause | entries 11, 12 |

**Deferred from entry 6 (the aerosol model names, F19 and F20).**

| place | it says now | it should say |
|---|---|---|
| §9, table of the aerosol models | r30f10/r30f20 for 33–32, 41–40, 16–15; r30f20/r30f30 for 44–43; r50f95/r30f00 and r50f02/r50f05 for 309–221; r90f10/r90f20 and r90f01/r90f02 for 206–236; r90f05/r90f10 and r50f02/r50f05 for 96–95; r85f05/r85f10 and r50f01/r50f02 for 113–112 | r30f20/r30f30; r30f30/r30f50; r30f00/r30f01 and r50f05/r50f10; r90f20/r90f30 and r90f02/r90f05; r90f10/r90f20 and r50f05/r50f10; r85f10/r85f20 and r50f02/r50f05 |
| §11, substitutes, "the model pair of the other cycle" | "rough … up to 176 × 10⁻⁵ sr⁻¹" | good: within 9 × 10⁻⁵ sr⁻¹ in 11 cycles and 16 in the other (5905505/206) |
| §11, "the substitute is not trustworthy, and no number is quoted" | – | Quote the table of entry 6. No swap removes an offset at every band, and the two pairs without an offset get one from either swap |
| Figure 7 | the file is already the new one | its left column matches the text only after the two changes above |

## Files

| item | path |
|---|---|
| pair list (§2) | `papers/bbp/Analysis/py/f_pairs.py` |
| shortcut and its first test (§3) | `papers/bbp/Analysis/py/f_shortcut.py` (`inputs`, `test`) |
| table of `f` for all pairs (§5) | `papers/bbp/Analysis/py/f_table.py` (`fetch`, `clouds`, `status`, `table`) |
| `l2gen` driver (§4) | `papers/bbp/Analysis/py/f_batch.py` (`list`, `pilot`, `run`, `status`, `stop`) |
| `l2gen` results, second test, Lr check (§3, §4) | `papers/bbp/Analysis/py/f_collect.py` |
| distribution, noise, dependences, shape of Lr (§5–§7) | `papers/bbp/Analysis/py/f_follow.py` (`spectra` rebuilds the cache) |
| budget terms against the mean offset (§7) | `papers/bbp/Analysis/py/f_blue.py` (`terms` re-reads the budgets) |
| near-infrared gains (§8) | `papers/bbp/Analysis/py/f_nir.py` (`run`, `status`, `report`) |
| reused code | `l2gen_run.py`, `l2gen_budget.py`, `l2gen_switches.py`, `l2gen_humid.py`, `fig_offset.py`, `fig_red_scan.py` in the same folder |
| figures | `papers/bbp/figs/fig_f_pairs.png`, `fig_f_shortcut_test.png`, `fig_f_shortcut_check.png`, `fig_f_distribution.png`, `fig_f_vs_geometry.png`, `fig_f_vs_atmosphere.png`, `fig_f_vs_scene.png`, `fig_f_days_floats.png`, `fig_f_blue.png`, `fig_f_nir.png` |
| tables | `$PAB_DATA_DIR/scrutinize/f_estimates/f_pairs.csv`, `f_table.csv` (143 rows), `f_l2gen_list.csv`, `f_l2gen.csv`, `f_dependence.csv`, `f_shortcut_test.csv`, `f_clouds.csv` |
| text reports (the numbers of this report) | the same folder: `f_pairs_report.txt`, `f_shortcut_report.txt`, `f_table_report.txt`, `f_l2gen_report.txt`, `f_follow_report.txt`, `f_blue_report.txt`, `f_nir_report.txt` |
| caches | the same folder: `f_spectra.npz`, `f_blue_terms.npz` |
| run status and logs | the same folder: `f_batch_status.csv`, `f_batch.log`, `f_batch_logs/`, `f_nir_status.csv`, `f_nir.log` |
| `l2gen` runs, par files and logs | `$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/runs/<run>/` (near-infrared runs: `nir_*`) |
| the eight earlier pairs | `papers/bbp/Analysis/atmospheric_corrections_report.md` |
| discussion and logs | `papers/bbp/prompts/f_estimates.md` (Q&A/Prep 1–12, Logs) |
