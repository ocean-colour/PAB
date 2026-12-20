# An additive, geometry-dependent offset in PACE Rrs

*PAB v2.1, PACE OCI L2 OC_AOP V3.2 against BGC-Argo. Report on the "Offset
figures" work in `papers/bbp/prompts/additive_offset.md` (15 December 2026;
revised the same day after Q10–Q11: the R(bbp) model panel in figure 1, and
the overall scale moved to Deferred).
It builds on, and partly supersedes,
[`red_scan_report.md`](red_scan_report.md).*

## Summary

- **Near the backscatter direction, the L2 Rrs carries an additive offset.**
  Seen within 20° of backscatter, the red-continuum Rrs is higher than seen
  beyond 40° by 4–6 × 10⁻⁵ sr⁻¹. That holds over a four-fold range of Argo
  bbp(700). An offset proportional to bbp is excluded.
- **The bbp ratio R therefore depends on the bbp of the sample.** Near
  backscatter, R falls from 2.25 at Argo bbp(700) = 4 × 10⁻⁴ m⁻¹ to 1.11 at
  2.3 × 10⁻³. It follows R ≈ 1 + Δbb/bbp with Δbb = (4.9 ± 0.2) × 10⁻⁴ m⁻¹.
  A single value of R, such as "twice Argo mid-swath", describes only one
  bbp range.
- **An error proportional to Rrs fails.** Such an error would come from a
  gain or the BRDF normalization, and it would make R tend to a constant
  above 1 at high bbp. It fits the near-backscatter R(bbp) far worse than
  an additive Δbb (χ² 165 against 23, for 4 degrees of freedom each). The
  best fit is an additive Δbb of 7 × 10⁻⁴ m⁻¹ plus an overall scale of 0.81
  (χ² 3.4). That scale does not depend on geometry and is set aside.
- **The offset follows the sun–view geometry, not the scan pixel.** At fixed
  cross-track pixel it falls by a factor of 2–4 as `back` rises from 13° to
  36°. In the red continuum, the mid-swath and high-edge offsets lie on one
  curve in `back`.
- **Its spectrum is steep.** It falls much faster than a constant or λ⁻¹,
  so glint, whitecaps and grey aerosol are excluded. The mid-swath minus
  low-edge offset matches a wavelength-independent extra backscatter of
  2–3 × 10⁻⁴ m⁻¹ from 413 to 672 nm. The near-minus-far offset matches
  3.5–4 × 10⁻⁴ m⁻¹ in the green, plus an excess in the blue.
- **Its origin is not established.** An additive term in the
  atmospheric correction near backscatter, with a steep spectrum, remains
  the leading candidate.

## What this report changes in `red_scan_report.md`

| `red_scan_report.md` said | This report finds |
|---|---|
| PACE bbp(700) is about twice Argo mid-swath and agrees at the low edge to about 10 % (oligotrophic subset). | Those numbers hold only for Argo bbp(700) of 3–8 × 10⁻⁴. The excess is better described as an additive Δbb ≈ 5 × 10⁻⁴ m⁻¹ near backscatter. R depends on the bbp range: near-backscatter R is 1.11 at bbp 2.3 × 10⁻³ (§2). |
| The Rrs excess grows towards the red (5 % at 442 nm, 26–29 % in the red). | That is a ratio. In absolute Rrs the offset falls steeply with wavelength (power-law index −3.4 to −6.5). The ratio grows towards the red because Rrs falls faster still (§4). |
| The red/555 ratio is organized by scan zone, not by `back`. | The absolute red-continuum offset is a single-valued function of `back` across the mid-swath and high-edge zones (§3). |
| The BRDF (f/Q) normalization is a leading candidate. | A multiplicative Rrs error does not reproduce R against bbp (§2). The BRDF normalization is disfavoured as the main cause (§6). |
| The low swath edge is where PACE and Argo agree. | Beyond 40° the far group still carries part of the offset at `back` 40–50° (§5). The low edge (median `back` 53–63°) is the cleaner reference. |

The gas-band findings of `red_scan_report.md` (§5 there) are unchanged.

## 1. Sample and quantities

**Sample.** PAB v2.1 BING fits with |Δt| ≤ 3 h and Δx < 3 km, unflagged
pixels, float 5907147 excluded, and collapsed fits (PACE bbp(700)
< 10⁻⁵ m⁻¹) removed. That is 2,730 matchups from 577 floats. Unlike
`red_scan_report.md`, **all Argo bbp(700) values are used** unless stated,
because the spread in bbp is what separates an additive offset from a
multiplicative one. All quantities come from the cached per-matchup table and
observed L2 spectra (136 bands, 400–699 nm, gap at 588–613 nm). No new fits
or downloads were made.

**Geometry.** θ_s and θ_v are the solar and sensor zenith angles, and Δφ is
the sensor azimuth minus the solar azimuth. Then

$$
\cos(\text{back}) = \cos\theta_s\cos\theta_v + \sin\theta_s\sin\theta_v\cos\Delta\phi .
$$

`back` is the angle between the pixel-to-sensor and pixel-to-sun directions:
180° minus the scattering angle, so `back` = 0 is exact backscatter.

- **Near:** `back` < 20° (590 matchups).
- **Far:** `back` > 40° (1,028 matchups).
- **Scan zones** by cross-track pixel `iy` (0–1271): low edge `iy` < 300,
  mid-swath 500–1000, high edge ≥ 1000.

**Quantities.**

- **The bbp ratio:**
  $R = b_{bp}^{\rm PACE}(700) / b_{bp}^{\rm Argo}(700)$.
- **The red continuum** ⟨Rrs⟩: the mean Rrs over the 12 gas-free bands at
  618, 620, 623, 640, 663, 665, 666, 667, 668, 670, 671 and 672 nm.
- **Offset:** a difference of median Rrs in sr⁻¹, either between near and
  far matchups or between scan zones. Per-float offsets use floats with at
  least 3 matchups in each group.
- **Gas-free bands** (figure 3): 1 − T below 0.5 % for O₂, H₂O and O₄ at the
  sample's median air mass, using the `l2gen` OCI gas table. That gives 84 of
  136 bands.

**Additive Δbb.** A fixed extra backscatter Δbb added to the true bbp gives

$$
R = 1 + \frac{\Delta b_b}{b_{bp}^{\rm Argo}} , \qquad
\Delta b_b = b_{bp}^{\rm PACE}(700) - b_{bp}^{\rm Argo}(700) ,
$$

so the median of PACE − Argo per matchup is a fit-free estimate of Δbb.

**Flat-Δbb model** (figure 3). This uses the Gordon et al. (1988) quadratic
with the Lee et al. (2002) above/below-surface conversion:

$$
r_{rs} = \frac{R_{rs}}{0.52 + 1.7 R_{rs}}, \qquad
r_{rs} = 0.0949\,u + 0.0794\,u^2, \qquad u = \frac{b_b}{a + b_b} .
$$

- **Reference water:** b_b = b_bw(λ) + b_bp(700)(700/λ), with b_bw from
  `ocpy.water.scattering.bbw_from_l23`. Here a is solved from the reference
  spectrum, so it includes phytoplankton and CDOM.
- **Implied Δbb(λ):** the extra b_b, at fixed a, that turns the reference
  Rrs into the reference plus the offset.
- **The test:** a wavelength-independent Δbb(λ) means a flat extra
  backscatter explains the offset.

## 2. The excess against particle load

![Excess against bbp](../figs/fig_offset_bbp.png)

*Figure 1 (`Analysis/py/fig_offset.py`, figure 1). Left: near minus far
Rrs(555) and red continuum against Argo bbp(700). Medians with bootstrap
16–84 % ranges; bins need ≥ 20 matchups in each group. Grey points are the
34 floats with ≥ 3 matchups near and far. The solid line is the additive
(flat) prediction and the dotted line the ∝ bbp prediction, both drawn
through the bin holding the median bbp. Middle: R against Argo bbp(700),
near and far, with R = 1 + Δbb/bbp fitted to each group. Right: the
near-group binned R with the three models of the table below (additive,
multiplicative in Rrs, and both), each labelled with its parameters and χ².*

| Argo bbp(700) (10⁻⁴ m⁻¹) | n near / far | Rrs(555) offset (10⁻⁵ sr⁻¹) | red-continuum offset (10⁻⁵ sr⁻¹) | R near | R far |
|---|---|---|---|---|---|
| 3.0–4.5 | 68 / 122 | 10.7 (6.6, 14.8) | 1.6 (−0.9, 3.5) | 2.25 | 1.78 |
| 4.5–6.5 | 172 / 276 | 22.0 (19.0, 24.7) | 4.5 (3.6, 5.3) | 2.12 | 1.22 |
| 6.5–10 | 170 / 281 | 21.6 (19.6, 25.0) | 5.8 (4.9, 7.2) | 1.71 | 0.98 |
| 10–16 | 82 / 163 | 25.0 (20.6, 30.1) | 4.3 (2.6, 5.9) | 1.34 | 0.94 |
| 16–50 | 70 / 138 | 31.9 (24.6, 41.3) | 3.9 (−0.5, 6.8) | 1.11 | 0.93 |

**Shape of the offset against bbp.** Fit the offset as ∝ bbp^k, where k = 0
is additive and k = 1 is proportional to bbp. Also compare a flat model and
a ∝ bbp model, each with one free amplitude (χ², 4 dof):

| split | quantity | k | χ² flat | χ² ∝ bbp |
|---|---|---|---|---|
| near < 20°, far > 40° | Rrs(555) | 0.40 ± 0.16 | 8.9 | 20.0 |
| | red continuum | 0.15 ± 0.33 | 3.1 | 13.0 |
| near < 15°, far > 50° | Rrs(555) | 0.29 ± 0.16 | 4.6 | 26.5 |
| | red continuum | 0.12 ± 0.33 | 3.1 | 13.8 |

- **An offset proportional to bbp is excluded** in both quantities and both
  splits. In the red continuum, water absorption dominates, so particle
  absorption rising with bbp cannot hide a proportional signal.
- **The stricter split gives larger offsets,** 28–38 × 10⁻⁵ at 555 nm and
  5.5–8.2 × 10⁻⁵ in the red (bins 2–5), as expected if the offset follows
  `back`.
- **Per float** (34 floats), the offset does not correlate significantly
  with bbp: Spearman ρ = +0.07 (p = 0.71) in the red and +0.27 (p = 0.12) at
  555 nm. In the stricter split (20 floats) ρ rises to +0.28 (p = 0.24) and
  +0.43 (p = 0.06). That is not significant, but it is the one statistic that
  leans towards a proportional offset.
- **Caution on k.** The far-group Rrs itself rises only as bbp^0.24 (555 nm)
  and bbp^0.31 (red) over these bins. An error proportional to Rrs would
  therefore also give k ≈ 0.25–0.3. Figure 1's left panels exclude an offset
  proportional to bbp. They do not, on their own, exclude one proportional
  to Rrs. The R(bbp) curve does, as follows.

**Δbb, and an error proportional to Rrs.** Three models fitted to the binned
near-group R (errors from the bootstrap; `fig_offset.r_models`; figure 1,
right panel). A factor g on Rrs scales the total backscatter, so
bbp_PACE = g (b_bw + bbp) − b_bw, with b_bw(700) = 3.1 × 10⁻⁴ m⁻¹:

| model | parameters | χ² (dof) |
|---|---|---|
| additive: R = 1 + Δbb/bbp | Δbb = (4.9 ± 0.2) × 10⁻⁴ m⁻¹ | 23.3 (4) |
| multiplicative in Rrs: R = g + (g − 1) b_bw/bbp | g = 1.31 ± 0.02 | 164.6 (4) |
| both | Δbb = (7.2 ± 0.6) × 10⁻⁴, g = 0.81 ± 0.04 | 3.4 (3) |

- **Additive Δbb, two ways.** For the near group:
  - weighted fit to the binned R: (4.9 ± 0.2) × 10⁻⁴ m⁻¹;
  - median PACE − Argo per matchup: 5.1 (4.7, 5.4) × 10⁻⁴.

  The additive model alone fits only moderately (χ² 23.3 for 4 dof). It
  under-predicts R in the 4.5–6.5 bin (1.90 against 2.12) and
  over-predicts it at the highest bbp (1.21 against 1.11).
- **A multiplicative Rrs error does not fit.** It makes R tend to g > 1 at
  high bbp, while the observed R near falls to 1.11. In the right panel its
  curve (green dashed) is too flat: it misses the two lowest-bbp bins by 0.6–0.7
  and the highest-bbp bin by 0.2.
- **The best fit combines an additive Δbb with a scale below 1.** The scale
  g ≈ 0.8 matches the far group sitting at R ≈ 0.93 above 6.5 × 10⁻⁴. It is
  an overall low bias that does not depend on geometry. It is set aside
  under Deferred in the prompt doc. The candidate causes, none tested, are
  BING's bbp scale, the Argo bbp calibration and the extrapolation of bbp
  to 700 nm.
- **The size of Δbb depends on that scale.** It is 4.9 × 10⁻⁴ m⁻¹ with g
  fixed at 1, and 7.2 × 10⁻⁴ with g free. This report quotes the additive
  value, ≈ 5 × 10⁻⁴, and treats 7 × 10⁻⁴ as the upper end.

## 3. Scan position or sun–view geometry?

![Offset against back and iy](../figs/fig_offset_geom.png)

*Figure 2 (`fig_offset.py`, figure 2). Argo bbp(700) of 4–12 × 10⁻⁴ m⁻¹.
Left and middle: mid-swath and high-edge median Rrs minus the low-edge median
in the same θ_s bin, against the zone's median `back` (left) and median
`iy` (middle). Labels give the θ_s bin, and cells need ≥ 15 matchups per
zone. Right: the far-reference check (§5).*

Zone minus low edge, Rrs in 10⁻⁵ sr⁻¹ (bootstrap 16–84 %):

| θ_s | zone | `back` (zone / low) | `iy` | Argo bbp (10⁻⁴) | Rrs(555) | red continuum |
|---|---|---|---|---|---|---|
| 0–20° | mid-swath | 17 / 53 | 762 | 6.2 | 24.3 (20.4, 29.0) | 8.5 (7.2, 10.9) |
| 20–30° | mid-swath | 13 / 53 | 760 | 6.6 | 23.8 (20.6, 26.6) | 7.9 (7.1, 9.0) |
| 30–40° | mid-swath | 15 / 54 | 752 | 6.2 | 27.2 (22.4, 30.0) | 7.1 (6.1, 9.0) |
| 40–50° | mid-swath | 23 / 60 | 782 | 6.6 | 16.5 (12.9, 21.2) | 3.9 (2.5, 5.1) |
| ≥ 50° | mid-swath | 36 / 63 | 773 | 7.7 | 11.7 (7.7, 16.9) | 2.1 (0.0, 3.5) |
| 0–20° | high edge | 31 / 53 | 1072 | 5.2 | 1.1 (−2.4, 5.6) | 1.9 (0.2, 3.1) |
| 20–30° | high edge | 30 / 53 | 1105 | 6.7 | 8.2 (4.8, 11.0) | 3.7 (2.9, 4.9) |
| 30–40° | high edge | 29 / 54 | 1102 | 6.7 | 20.3 (13.0, 23.8) | 6.5 (5.0, 8.1) |
| 40–50° | high edge | 31 / 60 | 1121 | 5.8 | 7.3 (2.6, 10.6) | 3.5 (−0.3, 5.7) |
| ≥ 50° | high edge | 40 / 63 | 1073 | 8.4 | 0.0 (−7.6, 6.4) | 2.6 (−0.9, 6.6) |

The low-edge Argo bbp is 5.8–6.8 × 10⁻⁴ in every θ_s bin, so the water is
comparable across cells.

- **Scan position does not organize the offset.** The mid-swath zone sits at
  `iy` 752–782 in every θ_s bin. Even so, its offset falls from 27 to
  12 × 10⁻⁵ at 555 nm and from 8.5 to 2.1 × 10⁻⁵ in the red as its `back`
  rises from 13° to 36°.
- **`back` does organize it.** In the red continuum, the four high-edge
  cells (`back` 29–31°) lie within 0.2–1.6σ of the mid-swath curve
  interpolated at the same `back`. At 555 nm the high-edge cells scatter
  from 1 to 20 × 10⁻⁵ at nearly fixed `back`. Three of the four agree with
  the mid-swath curve within 1.1σ; the θ_s 0–20° cell lies 2.1σ low.
- **Taken together:** `back` orders both zones far better than `iy`. At
  555 nm, though, the high edge shows a scatter at fixed `back` that `back`
  alone does not explain.

## 4. The spectrum of the offset

![Offset spectrum](../figs/fig_offset_spec.png)

*Figure 3 (`fig_offset.py`, figure 3).*
- *Top: for each float, its median spectrum in a `back` bin minus its
  median at `back` > 40°; then the median over floats. The 0–20° offset
  has a bootstrap band. Reference curves are scaled to the 0–20° offset at
  442 nm: λ⁻⁴, λ⁻¹, constant, the far-group Rrs (multiplicative), and the
  Rrs change of a flat Δbb. The grey dash-dot curve is the mid-swath minus
  low-edge offset of the 24 oligotrophic floats (Argo bbp(700) of
  3–8 × 10⁻⁴). Gas bands are shaded.*
- *Middle: the Δbb each of the two offsets implies at every band.*
- *Bottom: the offset at 442 nm, 555 nm and in the red continuum per
  `back` bin, normalized to the 10–20° bin.*

There are two offset spectra, which differ in reference and sample:

| | near − far | mid-swath − low edge |
|---|---|---|
| groups | `back` 0–20° against > 40° | zones, any `back` |
| sample | all bbp, 34 floats | Argo bbp 3–8 × 10⁻⁴, 24 floats |
| reference bbp(700) | 7.7 × 10⁻⁴ | 5.3 × 10⁻⁴ |

**Offset (10⁻⁵ sr⁻¹) and the Δbb it implies (10⁻⁴ m⁻¹):**

| λ (nm) | far Rrs | near − far offset | implied Δbb | mid − low offset | implied Δbb |
|---|---|---|---|---|---|
| 413 | 691 | 158 | 9.9 | 54 | 2.2 |
| 442 | 606 | 129 | 7.3 | 56 | 2.1 |
| 490 | 492 | 76 | 3.9 | 34 | 1.3 |
| 530 | 226 | 39 | 3.5 | 27 | 2.0 |
| 555 | 152 | 31 | 3.7 | 26 | 2.6 |
| 586 | 73 | 22 | 4.8 | 15 | 2.8 |
| 620 | 27 | 16 | 7.9 | 10 | 4.3 |
| 640 | 25 | 13 | 6.7 | 8 | 3.4 |
| 672 | 21 | 6.0 | 3.4 | 5 | 2.4 |

**Power-law index** over the gas-free bands (weighted fit in linear space):

| range | near − far, 0–20° | mid − low |
|---|---|---|
| 413–586 nm | −6.1 ± 0.1 | −3.4 ± 0.2 |
| 413–672 nm | −6.5 ± 0.1 | −4.7 ± 0.2 |

The earlier quoted −4.0 and −5.8 for mid − low came from different fitting
recipes on the same spectrum: a fit over 442–586 nm (−4.2) and the two-point
slope from 442 to 672 nm (−5.8).

**Findings:**

- **A constant and λ⁻¹ are excluded at every wavelength.** At 620 nm the
  offset is 0.12 of the scaled constant and 0.17 of λ⁻¹.
- **The mid − low offset matches a flat Δbb.** Its implied Δbb is
  2–3 × 10⁻⁴ m⁻¹ from 413 to 672 nm. The extremes are 1.3 at 490 nm and 4.3
  at 620 nm, with no trend in λ. As a fraction of Rrs it rises from 7 % at
  442 nm to 38 % at 620 nm, so it is not multiplicative.
- **The near − far offset is a flat Δbb plus a blue excess.**
  - Over 490–586 nm its implied Δbb is a flat 3.5–4 × 10⁻⁴. It rises to
    7–10 × 10⁻⁴ below 450 nm and to 8 at 620 nm.
  - In the blue–green it has nearly the shape of the far-group Rrs (about
    20 % of Rrs at 442 and 555 nm).
  - The flat-Δbb curve matched at 442 nm is twice the offset at 490–555 nm.
    It fits at 620–640 nm.
- **The two offsets differ mainly in the blue.** Their implied Δbb differs
  by 1.3–1.7 times at 530–586 nm, but by 3.5–4.5 times at 413–442 nm. The
  near − far comparison includes more productive floats, and the near and
  far matchups of a float are a median of 72 days apart. Per float, θ_s
  (27° against 31°) and Argo bbp (median ratio 0.97) match, but bbp varies
  ±30 % between them, and the blue is where chlorophyll changes Rrs most.
  This figure does not separate a sampling effect from a second spectral
  term.
- **The shape holds from 0° to 30°, then flattens.**

  | `back` | 442 nm | 555 nm | red continuum |
  |---|---|---|---|
  | 0–10° (11 floats) | 1.47 (1.25, 1.98) | 1.14 (1.05, 1.85) | 1.84 (1.16, 2.69) |
  | 10–20° (31 floats) | 1 | 1 | 1 |
  | 20–30° (34 floats) | 0.56 (0.45, 0.74) | 0.65 (0.58, 0.78) | 0.47 (0.35, 0.63) |
  | 30–40° (34 floats) | −0.05 (−0.21, 0.11) | 0.18 (0.07, 0.38) | 0.33 (0.24, 0.48) |

  The three bands shrink together up to 30°. At 30–40° the blue offset has
  gone, while the red keeps a third of its 10–20° value.
- **The O₂-γ (627 nm) and O₂-B (687 nm) bands** show narrow spikes in the
  implied Δbb. They are the gas-band residuals of `red_scan_report.md` §5,
  not backscatter.

**Caveats of the flat-Δbb model.**

- **In the red, the solved a is below pure water:** 0.25–0.29 m⁻¹ at
  620–672 nm, against a_w = 0.28–0.44 m⁻¹ (IOCCG). The red Rrs is higher
  than the Gordon model gives for pure water. Raman scattering,
  chlorophyll fluorescence and this offset all add to it. Using a_w instead
  would raise the red implied Δbb by about 1.1–1.6 times.
- **The absolute level depends on two assumptions:** the bbp spectral slope
  (η = 1) and the Gordon coefficients. The flatness in λ depends on them
  only weakly.

## 5. The limit of the reference

Every offset in this report is relative to a reference that is assumed free
of it:
- **Figures 1 and 3:** the far group, `back` > 40°.
- **Figure 2 and the mid − low spectrum:** the low-edge zone, median
  `back` 53–63°.

The far-reference check (figure 2, right column) tests the far group
directly. It splits the group into `back` bins and subtracts the
`back` ≥ 60° bin:

| Argo bbp (10⁻⁴) | `back` | n | R | Rrs(555) (10⁻⁵) | red continuum (10⁻⁵) |
|---|---|---|---|---|---|
| 4.5–12 | 40–50° | 259 | 1.22 (1.17, 1.28) | 14.0 (11.2, 17.2) | 1.8 (0.6, 2.8) |
| 4.5–12 | 50–60° | 242 | 1.00 (0.96, 1.05) | 6.7 (4.7, 10.2) | −1.1 (−2.3, 0.0) |
| 4.5–12 | ≥ 60° | 130 | 0.93 (0.89, 0.99) | 0 | 0 |
| 3–4.5 | 40–50° | 53 | 1.96 (1.68, 2.31) | 1.6 (−11.8, 12.4) | −3.5 (−7.4, 0.4) |
| 3–4.5 | 50–60° | 36 | 1.54 (1.35, 1.70) | −2.1 (−16.8, 8.6) | −4.1 (−8.1, −0.7) |
| 3–4.5 | ≥ 60° | 33 | 1.80 (1.52, 2.17) | 0 | 0 |

- **The far group is not free of the offset at 40–50°.** For bbp 4.5–12, it
  still carries 14 × 10⁻⁵ at 555 nm, about half the mid-swath offset, and
  R = 1.22. The near-minus-far offsets of figures 1 and 3 are therefore
  lower limits at 555 nm.
- **The far-group Δbb fitted in figure 1 is (0.2 ± 0.2) × 10⁻⁴ m⁻¹;** its
  median PACE − Argo is 0.6 (0.4, 0.75) × 10⁻⁴. The far group does not
  follow 1 + Δbb/bbp well. Its R is 1.78 in the lowest bbp bin and
  0.93–0.98 above 6.5 × 10⁻⁴. The fit is pulled by the high-bbp bins, which
  have small errors. Read it as "R far ≈ 1, except in the clearest water,
  with a ~5 % low bias at high bbp", not as a clean zero.
- **At Argo bbp 3–4.5 × 10⁻⁴, R far is 1.5–2.0 at every `back` from 40° to
  80°,** with no trend. This excess, about 3 × 10⁻⁴ m⁻¹ in PACE − Argo, is
  not geometric. It is set aside (Deferred in the prompt doc). It is why the
  lowest bin of figure 1 shows a smaller near − far offset.

## 6. Hypotheses

**Disfavoured:**

| hypothesis | evidence against |
|---|---|
| An error proportional to the particle load (e.g. a particulate backscatter peak, or a wrong β̃p(180°) in the fit) | The offset does not scale with bbp: k = 0.15 ± 0.33 in the red continuum, and k = 1 is excluded in every test (§2). |
| A multiplicative Rrs error (BRDF f/Q normalization, a gain, any factor on Rrs) | R(bbp) near backscatter: χ² 165 against 23 for additive (§2). The mid − low offset is 7 % of Rrs at 442 nm and 38 % at 620 nm (§4). |
| An instrument response fixed to the scan pixel | At fixed `iy`, the offset changes by a factor of 2–4 with `back` (§3). |
| A spectrally flat or λ⁻¹ additive term (residual glint, whitecaps, grey aerosol) | From 442 to 672 nm the offset falls 11-fold (mid − low) to 21-fold (near − far). A constant stays flat and λ⁻¹ falls 1.5-fold (§4). |

**Still open:**

- **An additive term in the atmospheric correction near backscatter** with a
  steep spectrum (power-law index −3.4 to −6.5). This covers the aerosol
  model selection that NASA's V3.1 notes flag near 170–180° scattering
  angle, the Rayleigh term, and the polarization correction. The aerosol
  products and `l2gen` runs test it. They are reported separately, in
  `atmospheric_corrections_report.md`.
- **A flat extra backscatter**, of 2–3 × 10⁻⁴ m⁻¹ (mid − low) or
  3.5–4 × 10⁻⁴ (near − far, green). Whatever its source, the effect on Rrs is
  the same as a constant Δbb. In the blue–green it is degenerate with an
  additive λ⁻⁴-like term, because clear-water 1/a also falls steeply there.
  The two separate only in the red, where the caveats of §4 apply.
- **The blue excess of the near − far offset.** This may be sampling and
  season, or a second spectral term.
- **The overall scale g ≈ 0.8** of the combined R(bbp) fit. It is not
  geometric, and it is set aside under Deferred in the prompt doc (§2).

## 7. What we conclude so far

1. **Near backscatter, the L2 Rrs carries an additive offset** that does not
   scale with the particle load. In bbp terms it is
   Δbb ≈ 5 × 10⁻⁴ m⁻¹ at 700 nm.
2. **The bbp ratio R is therefore not a fixed property of the excess.** It
   is ≈ 1 + Δbb/bbp and depends on the bbp range sampled: 2.25 at
   4 × 10⁻⁴ and 1.11 at 2.3 × 10⁻³ near backscatter. Where particles are
   abundant, PACE and Argo agree even near backscatter.
3. **The offset is organized by `back`, not by the scan pixel.** At
   20–30° it is about half its 10–20° value, and by 30–40° the blue part is
   gone. The far reference is itself not clean at 40–50°.
4. **Its spectrum is steep and not multiplicative.** The mid − low offset
   is consistent with a flat Δbb of 2–3 × 10⁻⁴ m⁻¹. The near − far offset adds
   a blue excess on top of a flat Δbb of about 4 × 10⁻⁴.
5. **Multiplicative errors are disfavoured as the main cause.** This
   includes the BRDF normalization, which `red_scan_report.md` listed as a
   leading candidate. An additive atmospheric-correction term near
   backscatter is the leading candidate. It is not yet tested.

*Added 19 December 2026:* the tests are in
[`atmospheric_corrections_report.md`](atmospheric_corrections_report.md).
In `l2gen` runs on eight pairs of matchups, the offset has the size and
spectrum of 2.5–4.2 % of the Rayleigh radiance in the visible, no other
step that could be switched reproduces it, and its cause is not
established.

## Files

| item | path |
|---|---|
| figure code (figures 1–3) | `papers/bbp/Analysis/py/fig_offset.py` (`python fig_offset.py <n>`) |
| table, geometry and binning reused from | `papers/bbp/Analysis/py/fig_red_scan.py` |
| figures | `papers/bbp/figs/fig_offset_bbp.png`, `fig_offset_geom.png`, `fig_offset_spec.png` |
| per-matchup table and spectra | `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and `…_spectra.npz` |
| earlier report (scan dependence, gas bands) | `papers/bbp/Analysis/red_scan_report.md` |
| discussion and logs | `papers/bbp/prompts/additive_offset.md` (Q&A/Offset figures 1–5) |
| follow-up: aerosol products and `l2gen` runs | `papers/bbp/Analysis/atmospheric_corrections_report.md`, from `papers/bbp/prompts/atmospheric_corrections.md` |
