# The scan dependence of the PACE bbp excess

*PAB v2.1, PACE OCI L2 OC_AOP V3.2 against BGC-Argo. Report on the "Scan
figures" work in `papers/bbp/prompts/red_excess.md` (December 2026).*

## Summary

- **PACE bbp(700) is high mainly in the middle of the swath.** BING
  retrieves PACE bbp(700) from L2 Rrs. For oligotrophic matchups it agrees
  with BGC-Argo at the low swath edge (median ratio 1.10). It is twice
  Argo in the middle of the swath (1.9–2.0 at cross-track pixels 600–1000).
  The same float seen on consecutive days shows the same pattern, so the
  scan position, not the water, sets the ratio.
- **The observed Rrs is higher mid-swath, with no fit involved.** The
  mid-swath median Rrs is higher than the low-edge median at every
  wavelength, by 5 % at 442 nm, 12 % at 555 nm and 26–29 % in the red.
  For the same floats the differences are 7 %, 18 % and 32–41 %.
- **The bbp ratio follows the viewing geometry.** It is set by the angle
  between the view and the anti-solar direction (`back`). It is highest
  within about 20° of exact backscatter, which the OCI scan passes near
  `iy` 750–850, and falls to the edge level beyond about 30°. The observed
  red/555 Rrs ratio is set by scan zone rather than by `back`.
- **Most of the bbp increase is in the amplitude, not the slope.** From
  the low edge to mid-swath the fit raises bbp at 600 nm by ×1.5; flattening
  the spectral slope adds only ×1.13. The flattening is a two-mode response:
  near anti-solar the slope often drops to β ≈ 0.
- **Narrow features in the mid/edge Rrs ratio sit on gas absorption
  bands** (O₂-γ, H₂O, O₂-B). For both O₂ bands the band depth in L2 Rrs
  changes sign with air mass, in every zone.
- **The cause is not established.** The candidates are geometry-dependent
  steps of the L2 processing: the BRDF (f/Q) normalization and the aerosol
  or Rayleigh path radiance near backscatter, plus gas-correction residuals.
  Static vicarious gains cannot by themselves produce a scan dependence.

## 1. Sample and quantities

**Sample.** The Matchup Sample of the prompt doc: PAB v2.1 BING fits with
|Δt| ≤ 3 h, Δx < 3 km, unflagged pixels, without float 5907147, and less the
collapsed fits (PACE bbp(700) < 1e-5 m⁻¹). That is 2,730 matchups from 577
floats, with one fit per matchup. Most figures use the oligotrophic subset
with Argo bbp(700) of 3–8 × 10⁻⁴ m⁻¹: 1,524 matchups from 408 floats.

**The bbp ratio.** BING (ExpBPow model) fits the non-water backscattering
as a power law,

$$
b_{b,\rm nw}(\lambda) = B_{\rm nw}\left(\frac{600}{\lambda}\right)^{\beta},
\qquad 0 \le \beta \le 2 ,
$$

and the quantity compared with Argo is

$$
R \equiv \frac{b_{bp}^{\rm PACE}(700)}{b_{bp}^{\rm Argo}(700)} .
$$

Because $b_{bp}(700) = B_{\rm nw}\,(6/7)^{\beta}$, lowering β from 1.8 to 0
raises bbp(700) by at most a factor of $(7/6)^{1.8} = 1.32$. Larger
increases need a larger $B_{\rm nw}$.

**Observed spectra.** Rrs(λ) and its uncertainty σ(λ) are read from each
fit's chain file. These are the L2 AOP values that were fitted, on 136 bands
over 400–699 nm, with a gap at 588–613 nm. Derived quantities:

$$
\langle R_{rs}\rangle_{\rm red} = \frac{1}{N}\sum_{620 \le \lambda_i \le 680} R_{rs}(\lambda_i),
\qquad
\text{red/555} = \frac{\langle R_{rs}\rangle_{\rm red}}{R_{rs}(555)} .
$$

**Scan zones.** By cross-track pixel `iy` (0–1271): the low edge is
`iy` < 300, mid-swath is 500 ≤ `iy` < 1000, and the high edge is
`iy` ≥ 1000. No matchup lies beyond `iy` ≈ 1200.

## 2. Viewing geometry

![Viewing geometry](../figs/fig_viewing_geometry.png)

*Figure 0 (`py/fig_viewing_geometry.py`). (a) The angles at one pixel.
(b) Every matchup's sensor position in the sky seen from the pixel, with
the sun's azimuth at the top. Southern-hemisphere matchups are mirrored.
(c) Median angles against `iy`. (d) Definitions.*

The angles are those of the L1B geolocation (`pab/pace/l1b.py`):

- θ_s is the solar zenith angle and θ_v the sensor zenith angle.
- Δφ = sensor azimuth − solar azimuth, in (−180°, 180°]. Both azimuths are
  for the directions from the pixel to the sun and to the sensor, so
  Δφ = 0 puts the sensor on the sun's side.

Two derived angles and the air-mass factor:

$$
\cos(\text{back}) = \cos\theta_s\cos\theta_v + \sin\theta_s\sin\theta_v\cos\Delta\phi ,
$$

$$
\cos(\text{glint}) = \cos\theta_s\cos\theta_v - \sin\theta_s\sin\theta_v\cos\Delta\phi ,
$$

$$
M = \frac{1}{\cos\theta_s} + \frac{1}{\cos\theta_v} .
$$

- **back** is the angle between the pixel-to-sensor and pixel-to-sun
  directions. It equals 180° minus the scattering angle, and back = 0 is
  exact backscatter, the "hot spot".
- **glint** is the angle from the specular direction.

What the geometry looks like across the swath:

- **The scan does not pass through nadir.** OCI tilts ±20° fore and aft to
  avoid glint, so θ_v never drops below about 22°, which it reaches at
  `iy` 600–700.
- **The scan sweeps past the backscatter direction.** Along the median
  track:

  | part of scan | |Δφ| | θ_v | back | glint |
  |---|---|---|---|---|
  | low edge | 87° | 60° | 62° | |
  | `iy` 750–850 | 10–18° | | 15° | |
  | high edge | 32° | 56° | 34° | 84° |

  At the low edge the sensor looks across the solar plane. At the high
  edge it sits on the sun's side.
- **The two edges therefore differ.** They share θ_v but not back (55° and
  30°). This explains why the high edge always falls between the low edge
  and mid-swath.
- **The sign of Δφ at a given edge flips between hemispheres.** back and
  glint depend only on cos Δφ, so they are unaffected.

## 3. The ratio, the slope and the red Rrs against scan position

![Scan dependence](../figs/fig_red_scan.png)

*Figure 1 (`Analysis/py/fig_red_scan.py`, figure 1). R, β and red/555
against `iy` for Argo bbp(700) of 3–8 × 10⁻⁴ m⁻¹. Medians and 16–84 % ranges
in 100-pixel bins.*

| `iy` | n | median R | median β |
|---|---|---|---|
| 0–200 | 233 | 1.10 | 1.07 |
| 200–400 | 300 | 1.34 | 0.54 |
| 400–600 | 234 | 1.79 | 0.22 |
| 600–800 | 212 | 1.96 | 0.17 |
| 800–1000 | 251 | 1.92 | 0.20 |
| 1000–1272 | 294 | 1.46 | 0.53 |

red/555 rises from 0.14 at the low edge to 0.18 at `iy` 600–700 and falls
to 0.155 at the high edge.

**Amplitude against slope.** Split the median ratio by zone into the
$B_{\rm nw}$ term and the slope term $(6/7)^{\beta}$:

| zone | R | $B_{\rm nw}$/Argo bbp(700) | $(6/7)^{\beta}$ | β |
|---|---|---|---|---|
| low edge | 1.14 | 1.32 | 0.86 | 0.98 |
| mid-swath | 1.91 | 2.01 | 0.97 | 0.18 |
| high edge | 1.46 | 1.62 | 0.92 | 0.53 |

From the low edge to mid-swath, R rises ×1.67. Of that, ×1.52 comes from
$B_{\rm nw}$ and ×1.13 from the flatter slope. (Medians do not multiply
exactly.) So the fit raises the whole bbp spectrum, not just its red end.

**Same water.** Pair consecutive matchups of one float, at most 12 days
apart, with Argo bbp(700) equal to within 20 %. Going from the low edge to
mid-swath raises R by ×1.64 (126 pairs; 78 % of pairs go up). Pairs within
one zone give ×1.00 (Q&A/Prep 2).

## 4. The observed spectra by zone

![Spectra by zone](../figs/fig_red_scan_spec.png)

*Figure 2 (`fig_red_scan.py`, figure 2). Top: median observed Rrs per zone.
Bottom: medians over the low-edge median, with bootstrap 16–84 % bands. The
dash-dot line is the median over 24 floats of each float's own
mid/low-edge ratio (floats with at least 3 matchups in each zone).*

The quantity plotted is

$$
\rho_{\rm zone}(\lambda) = \frac{\operatorname{median}_{\rm zone} R_{rs}(\lambda)}{\operatorname{median}_{\rm low\,edge} R_{rs}(\lambda)} .
$$

| λ (nm) | mid / low, pooled | high / low, pooled | mid / low, per float |
|---|---|---|---|
| 442 | 1.05 | 1.02 | 1.07 |
| 555 | 1.12 | 1.05 | 1.18 |
| 615 | 1.27 | 1.15 | 1.41 |
| 640 | 1.26 | 1.09 | 1.32 |
| 660 | 1.29 | 1.12 | 1.41 |
| 698 | 1.41 | 1.06 | 1.63 |

- **The excess is larger for the same float than for the pooled sample.**
  So it is not caused by the zones holding different water.
- **It is present at every wavelength.** It grows smoothly from about 5 %
  in the blue to about 20 % at 580 nm, and is larger in the red.
- **The high edge shows the same shape at about a third of the amplitude.**
- **The red ratio is not smooth.** It peaks in narrow bands at 630, 648 and
  689 nm (pooled 1.53, 1.39 and 1.70). Section 5 matches these to gas
  absorption bands.

## 5. Gas absorption bands and air mass

![Gas bands](../figs/fig_red_scan_gas.png)

*Figure 3 (`fig_red_scan.py`, figure 3). Top: the figure 2 ratios with
1 − T of O₂, H₂O, O₄ and O₃ at the median air mass (M = 2.55), from the
`l2gen` OCI gas table `oci_gas_transmittance_v4.3.nc`. Band windows are
shaded in colour and continuum windows in grey. Bottom: the band index D
against M, per zone.*

**Band index.** For each band, the continuum $C(\lambda)$ is a
least-squares straight line through the continuum bands, and

$$
D = \langle R_{rs}\rangle_{\rm band} - C(\bar\lambda_{\rm band}) \quad [\mathrm{sr^{-1}}] .
$$

- **Absolute Rrs, not a ratio.** An error in the gas transmittance scales
  with the radiance at the sensor, which the atmosphere dominates, not
  with the water signal.
- **Band windows** (gas absorbing more than 1 %): O₂-γ 627–632 nm, H₂O
  643–661 nm, O₂-B 684–696 nm.
- **Continuum bands** have less than 0.5 % absorption from O₂, H₂O and O₄.
  O₃ is excluded from this test, because its smooth Chappuis band is
  removed by the straight line.
- **Method check.** The same index on the gas-free BING model spectra
  gives a constant offset with no dependence on M. So the trend with M is
  in the data, not the method.

**Findings:**

- **The narrow peaks of figure 2 coincide with gas bands:**

  | peak | gas | deepest absorption in the table |
  |---|---|---|
  | 630 nm | O₂-γ | 629.9 nm |
  | 648 nm | H₂O | 648.4 nm |
  | 689 nm | O₂-B | 688.1 nm |
  | 690–699 nm (high values) | H₂O | |
  | small bump near 578 nm | O₄ | |

- **Both O₂ band depths change sign with air mass, in every zone.**
  - They run from +2 to +3 × 10⁻⁵ sr⁻¹ at M ≈ 2.1 to −2 to −7 × 10⁻⁵ at
    M ≈ 3.2, against a red Rrs of about 2.5 × 10⁻⁴.
  - Spearman ρ(D, M) is −0.34 to −0.62 within a zone.
  - L2 Rrs is therefore over-filled in the O₂ bands at low air mass and
    under-filled at high air mass.
- **Mid-swath matchups have lower air mass** (median M 2.32, against 2.76
  at both edges). Much of the O₂ peaks in the mid/low-edge ratio follows
  from the zones sampling different M. At fixed M, the low edge has O₂-γ
  deeper by a further 1–2.6 × 10⁻⁵.
- **The H₂O band shows no monotonic trend with M.** The water-vapour column
  is not known per matchup.
- **The smooth part of the ratio does not follow O₃.** It rises with the
  Chappuis band to 580 nm but stays high in the red, where O₃ absorption
  falls.

The gas residuals explain the narrow features. They do not explain the
broad excess.

## 6. Scan pixel or sun–view geometry?

![Geometry](../figs/fig_red_scan_geom.png)

*Figure 4 (`fig_red_scan.py`, figure 4). Left: R and red/555 against back,
one line per zone. Right: the same against θ_s, mid-swath only. Medians
with bootstrap 16–84 %; bins with fewer than 20 matchups are omitted.*

| back | low edge R | mid-swath R | high edge R | low edge red/555 | mid-swath red/555 | high edge red/555 |
|---|---|---|---|---|---|---|
| 0–10° | | 2.28 | | | 0.172 | |
| 10–20° | | 2.00 | | | 0.166 | |
| 20–30° | | 1.88 | 1.53 | | 0.170 | 0.167 |
| 30–40° | | 1.43 | 1.46 | | 0.174 | 0.152 |
| 40–50° | 1.18 | 1.46 (n = 24) | | 0.141 | 0.187 | |
| 50–60° | 1.13 | | | 0.139 | | |
| 60–70° | 1.12 | | | 0.154 | | |

- **R follows back.** Within mid-swath it falls from 2.28 to about 1.45
  as back goes from below 10° to 30–50°. Where mid-swath and the high edge
  share a back of 30–40°, they agree (1.43 and 1.46).
- **The θ_s dependence mid-swath is the same effect.** R is flat at
  2.0–2.15 up to θ_s = 40°, then falls to 1.71 and 1.36. In those bins the
  median back rises to 23° and 34°.
- **red/555 does not follow back or θ_s.** Mid-swath sits above both
  edges at every shared back.
- **Limit of the sample.** The zones overlap little in back: the medians
  are 18° mid-swath, 30° at the high edge and 55° at the low edge.

## 7. One float seen at every scan position

![Float 3902641](../figs/fig_red_3902641.png)

*Figure 5 (`fig_red_scan.py`, figure 5). Float 3902641, southern Adriatic,
37 near-daily matchups from 21 May to 27 Jul 2025, θ_s 19–25°. Left:
observed spectra coloured by back. Right: R and Argo bbp(700) against `iy`.
The day-apart pairs are labelled, and the red bars are the medians per `iy`
range.*

**Median R by `iy`:** 0.99 (< 300), 0.94 (300–500), 1.91 (500–1000),
0.88 (≥ 1000).

- **For this one water body, back correlates with R, red/555 and
  Rrs(555)** (ρ = −0.62, −0.53 and −0.68). The four spectra with the
  highest red Rrs were all seen within 6–14° of anti-solar.
- **R steps between back 20° and 30°.** Below 20° the median is 1.6–2.5;
  above 30° it is about 1.0, the edge level.
- **Three day-apart pairs, plus a control.** Each pair has Argo bbp(700)
  equal to within 5 %:

  | pair (mid / edge) | mid R | edge R |
  |---|---|---|
  | 33 / 32 | 3.63 | 0.92 |
  | 41 / 40 | 2.60 | 0.62 |
  | 16 / 15 | 2.67 | 0.96 |
  | 44 / 43 (control) | 1.57 | 1.05 |

  In the control pair (44/43) β stayed high mid-swath.
- **Small back makes β ≈ 0 more likely but does not decide it.** Cycles 8,
  36 and 44 keep a high β near anti-solar. Cycles 10 and 24 fall to
  β ≈ 0.1 at back > 30°.
- **Caveat:** the Adriatic is semi-enclosed, about 100 km from land.

## 8. What we conclude so far

1. **The PACE bbp excess over Argo depends on viewing geometry.** It is
   largest near the backscatter direction and small at the low swath edge,
   where PACE and Argo agree to within about 10 %. It is not a property of
   the water: the same float on consecutive days and the per-float ratios
   show it.
2. **It starts in the L2 Rrs.** The observed spectra are higher near
   mid-swath at all wavelengths, with the excess growing towards the red.
   The BING fit converts this into a higher $B_{\rm nw}$ (the main term)
   and, often, a slope that drops to β ≈ 0. That two-mode response amplifies
   the effect in R near anti-solar.
3. **The bbp ratio is organized by back; the red/555 Rrs ratio is
   organized by zone.** They need not share one cause. The red window
   contains gas bands whose L2 residuals depend on air mass, which differs
   between zones.
4. **Gas-correction residuals are real but narrow.** The O₂ residuals
   change sign with air mass. They explain the spikes in the mid/edge
   ratio, not the broad excess.
5. **Origin: not yet identified.** The leading candidates:
   - **The BRDF normalization.** The OCI default is `brdf_opt = 7` with the
     Morel f/Q tables. A normalization error near backscatter would grow
     towards anti-solar.
   - **The aerosol and Rayleigh path radiance near backscatter.** These
     depend on the scattering phase function at large scattering angles.
   - **Static vicarious gains are not the driver.** The V3.2 gains are
     about 1.6 % high in the red, but they carry no geometry dependence.

## 9. Next steps (agreed in the prompt doc)

- **Box time series:** median and nearest-pixel L2 Rrs at fixed sites over
  every overpass. Box A at the 3902641 site; box B in the North Pacific
  gyre at the 3902342 site. This tests the geometry dependence in Rrs
  without any fit.
- **`l2gen` runs** on matchup subsets, starting with 1902602/95 and the
  3902641 pairs (cycles 33 and 32):
  - a baseline that reproduces the NASA L2;
  - a run with `brdf_opt = 0`, to test the f/Q normalization;
  - later, the O₂ and gas options (`oxaband_opt`, `gas_opt`) at low and
    high air mass, during the atmospheric-correction work.

## Files

| item | path |
|---|---|
| figure code (figures 1–5) | `papers/bbp/Analysis/py/fig_red_scan.py` (`python fig_red_scan.py <n>`) |
| geometry figure | `papers/bbp/py/fig_viewing_geometry.py` |
| figures | `papers/bbp/figs/` |
| per-matchup table and spectra | `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and `…_spectra.npz` |
| discussion and logs | `papers/bbp/prompts/red_excess.md` (Q&A/Prep, Q&A/Scan figures) |
