# Atmospheric corrections and the additive offset in PACE Rrs

*PAB v2.1, PACE OCI L2 OC_AOP V3.2 against BGC-Argo. Report on the work in
`papers/bbp/prompts/atmospheric_corrections.md`. It follows
[`additive_offset_report.md`](additive_offset_report.md), which found the
offset. §1–§6 (the aerosol products) date from 15 December 2026. Revised
19 December 2026: the `l2gen` sections §7–§13, the hypotheses (§14) and the
conclusions (§15) were added, the Summary was rewritten, and §2, §5 and §6
were revised where the `l2gen` runs change their reading. Each revision
is marked with its date.*

## Summary

**The question.** Near the backscatter direction, the L2 Rrs carries an
additive offset with a steep spectrum (`additive_offset_report.md`). We
ask which step of the atmospheric correction could make it. We test this
in two ways: with the aerosol products NASA retrieved (§2–§6), and with
our own `l2gen` runs on eight pairs of matchups, each a near-backscatter
cycle and a far cycle of one float (§7–§13).

**What the `l2gen` runs found:**

- **Our `l2gen` reproduces the NASA L2** at all 16 fitted pixels, to one
  quantization step (2 × 10⁻⁶ sr⁻¹) or exactly. So the offset is a
  property of the standard processing, and the steps can be switched one
  at a time (§7).
- **Five of the eight pairs carry the offset; three carry little or
  none.** Where it is present it is 112–216 × 10⁻⁵ sr⁻¹ at 442 nm, with a
  power-law index of −3.8 to −5.7 (§8).
- **Only two terms of the correction are large and steep enough.** The
  offset equals 2.5–4.2 % of the near cycle's Rayleigh radiance at
  442 nm, or 1.9–3.6 % of its top-of-atmosphere radiance. The aerosol
  radiance would have to be wrong by 18–62 % at 442 nm and by 2–9 % at
  670 nm. The transmittances and the BRDF factor would need errors of
  14–560 %. Glint is zero or negligible at these pixels (§9).
- **An error of that size confined to the visible closes the offset in
  three pairs.** Removing 2.5–3.9 % of the Rayleigh radiance at the
  visible bands, with the aerosol retrieval untouched, removes 80–100 %
  of the offset at every band in three pairs of float 3902641. In two
  other pairs it fits the blue but removes too much in the red (§11).
- **The same percentage applied at every band, near infrared included,
  does not.** It removes about 70 % of the offset at 442 nm and 30 % at
  672 nm, because the aerosol retrieval absorbs part of it (§10).
- **No other switch removes the offset.** The absorbing-aerosol option
  changes nothing, polarization changes at most 1.6 × 10⁻⁵ sr⁻¹, and the
  humidity used for model selection changes it by −17 % to +24 %. The
  BRDF normalization reduces the offset by 4–21 %; it does not make it.
  A different aerosol model moves the offset by up to ±430 × 10⁻⁵ sr⁻¹,
  but with a different sign in each pair and a spectrum flatter than the
  offset (§11).
- **Scan position is not needed.** A pair at one scan position carries
  the same offset (§8).
- **The size of the offset is not set by the geometry alone.** In one
  float, at one geometry and within a month, the Rayleigh percentage
  needed runs from 0.9 % to 3.9 %. Two pairs with a near cycle at `back`
  12° have no offset. Humidity and the aerosol amount do not separate the
  pairs with an offset from those without (§12).

**What the aerosol products found (15 December, unchanged):**

- **The retrieved Ångström exponent depends on the geometry.** Within the
  same floats, α is higher near backscatter than beyond 50° by 0.34
  (23 of 26 floats). The difference holds at fixed solar zenith and
  without the absorbing-aerosol flag.
- **The retrieved aerosol amount does not rise near backscatter.** Within
  floats, τ_a(865) is lower near backscatter by 0.022.
- **Within the near group, a greyer or larger aerosol goes with a larger
  red offset** (ρ = −0.32 and +0.43 at `back` < 20°).
- **The absorbing-aerosol flag (ABSAER) marks the worst matchups**, but
  it is only a flag: turning its test off leaves Rrs unchanged (§11).

**What is not established.** No cause is claimed. Eight pairs from four
floats were run. A pair cannot say whether its near cycle is too high or
its far cycle too low. The test cannot tell a Rayleigh error from a
radiance error of the same size. And the fixed-aerosol modes of `l2gen`
cannot run for OCI, so the aerosol switches used substitutes (§13).

## 1. Sample and quantities

- **The Matchup Sample** of the prompt doc: |Δt| ≤ 3 h, Δx < 3 km, no
  pixel flagged under PAB's standard ocean mask, and float 5907147
  excluded. That gives 2,730 matchups from 577 floats, with all Argo
  bbp(700) values (`fig_offset.load_table`).
- **`back`** is the angle between the pixel-to-sensor and pixel-to-sun
  directions; `back` = 0 is exact backscatter. **Near** is `back` < 20°.
  The far reference is `back` > 50°, because the far group is not clean at
  40–50° (`additive_offset_report.md` §5). `back` > 40° is shown for
  comparison with that report.
- **The scan zones** are the low edge (`iy` < 300), mid-swath
  (`iy` 500–1000) and high edge (`iy` ≥ 1000).
- **The aerosol products** are read from the NASA L2 AOP granule at the
  fitted pixel:
  - `aot_865`: the aerosol optical thickness τ_a(865);
  - `angstrom`: the Ångström exponent α, 443 to 865 nm;
  - `l2_flags`.
- **Medians** carry bootstrap 16–84 % ranges. A binned median needs at
  least 20 matchups. A per-float difference needs at least 3 matchups
  near and 3 far.

## 2. What the L2 file holds

Besides Rrs and its uncertainty, an L2 AOP granule (V3.2) holds only five
other products:

- `aot_865`;
- `angstrom`;
- `avw`;
- `nflh`;
- `l2_flags`.

It holds no humidity, no choice of aerosol model and no per-pixel geometry.
The aerosol model pair and the humidity used to select it can therefore
only come from our own `l2gen` runs (§9 and §11; added 19 December).

The file does record how it was made, in
`processing_control/input_parameters`:

- **Software:** `l2gen 10.1.0-V2026.2`.
- **Options:** `aer_opt = −18` (80 models; `aer_wave_short` 751,
  `aer_wave_long` 870), `absaer_opt = 2`, `pol_opt = 3`, `brdf_opt = 7`,
  `gas_opt = 495`, `glint_opt = 3`.
- **Inputs:** the calibration file and the MERRA-2 ancillary files, by
  name.

**The read.** We read each granule lazily over https (`earthaccess`, a
1 MiB block cache): about three range requests and 3 MB per granule. All
2,730 matchups took 181 min. No read failed, and no fitted pixel has a fill
value for `aot_865` or `angstrom`.

**Flags on unflagged matchups.** None of the 2,730 matchups carries a bit
of the standard ocean mask, and 56 % carry no bit at all. Four bits follow
`back`:

| flag | `back` < 20° | 20–50° | > 50° |
|---|---|---|---|
| ABSAER (absorbing aerosol) | 21.7 % | 13.7 % | 10.2 % |
| MODGLINT | 20.3 % | 13.9 % | 8.4 % |
| HIPOL | 0 % | 0 % | 15.4 % |
| PRODWARN | 18.8 % | 18.1 % | 24.1 % |

## 3. The aerosol products against `back`

![Aerosol products against back](../figs/fig_atmcorr_aerosol.png)

*Figure 1 (`fig_atmcorr.py`, step 3). τ_a(865) (top) and α (bottom)
against `back`.*

- *Left: every matchup (grey), with the binned medians of all matchups
  (black) and of each scan zone.*
- *Middle: the medians with ABSAER (orange) and without it (purple). The
  bars give the fraction of matchups with ABSAER in each bin.*
- *Right: the per-float differences, near minus `back` > 50° and near
  minus `back` > 40°. The diamonds give the median, and the bars the
  16–84 % spread over floats.*

**Binned medians, all matchups:**

| `back` (°) | n | τ_a(865) | α | ABSAER |
|---|---|---|---|---|
| 0–10 | 148 | 0.069 [0.067, 0.073] | 0.95 [0.90, 0.98] | 27.0 % |
| 10–20 | 442 | 0.076 [0.072, 0.078] | 1.03 [1.00, 1.06] | 19.9 % |
| 20–30 | 551 | 0.073 [0.070, 0.076] | 1.01 [0.97, 1.02] | 12.9 % |
| 30–40 | 561 | 0.065 [0.063, 0.067] | 0.99 [0.97, 1.02] | 15.7 % |
| 40–50 | 423 | 0.077 [0.074, 0.080] | 0.77 [0.75, 0.80] | 12.3 % |
| 50–60 | 385 | 0.079 [0.075, 0.084] | 0.70 [0.68, 0.78] | 11.4 % |
| 60–70 | 186 | 0.076 [0.069, 0.078] | 0.61 [0.59, 0.67] | 8.6 % |

- τ_a(865) stays between 0.065 and 0.079 out to 70° (Spearman ρ against
  `back` = +0.05).
- α is near 1.0 below 40° and falls to 0.61 at 60–70° (ρ = −0.19,
  p = 4 × 10⁻²⁴).

**Per-float differences, near minus far:**

| far reference | sample | floats | Δτ_a(865) | floats Δ > 0 | Δα | floats Δ > 0 |
|---|---|---|---|---|---|---|
| > 50° | all | 26 | −0.022 [−0.026, −0.011] | 5 | **+0.34 [+0.24, +0.46]** | **23** |
| > 40° | all | 34 | −0.017 [−0.029, −0.012] | 8 | +0.27 [+0.22, +0.41] | 29 |
| > 50° | without ABSAER | 19 | −0.023 [−0.026, −0.018] | 3 | +0.25 [+0.24, +0.37] | 16 |
| > 40° | without ABSAER | 28 | −0.018 [−0.026, −0.014] | 7 | +0.25 [+0.22, +0.37] | 23 |

**Why the per-float test matters.** It compares one water body, and one
regional aerosol, with itself over days. In the 26 floats of the first
row, the near matchups lie mid-swath (median `iy` 806) and the far ones at
the low edge (median `iy` 168). Their solar zenith differs little: the
median of near minus far is −6°, with a 16–84 % spread of −19° to +8°. A
change of 0.34 in α between two looks at the same site, repeated in 23 of
26 floats, is not what the true aerosol should do.

**The α floor.** 32 matchups sit at α = −0.16 to −0.15, the lowest
exponent of the aerosol models. 28 of them are at `back` < 20°: 4.7 % of
the near matchups, against 0.2 % elsewhere. They come from many floats,
and their τ_a(865) is ordinary (median 0.069).

## 4. At fixed solar zenith

![Aerosol products at fixed solar zenith](../figs/fig_atmcorr_aerosol_thetas.png)

*Figure 2 (`fig_atmcorr.py`, step 4). As figure 1, left and middle, within
θ_s bins of 0–30°, 30–45°, ≥ 45° and ≥ 60°. The ≥ 60° bin is a subset of
≥ 45°. M is the median air mass.*

Near backscatter needs a high sun. Only 7 near matchups have
θ_s ≥ 45°, so the near-versus-far test exists only below 45°.

| θ_s | matchups | near | far (> 50°) | Δτ_a(865), near − far | Δα, near − far | ρ(α, `back`) |
|---|---|---|---|---|---|---|
| 0–30° | 1,284 | 362 | 252 | −0.014 [−0.022, −0.009] | **+0.33 [+0.27, +0.38]** | −0.16 |
| 30–45° | 749 | 221 | 130 | −0.015 [−0.026, −0.007] | **+0.26 [+0.21, +0.36]** | −0.17 |
| ≥ 45° | 697 | 7 | 223 | – | – | −0.26 |
| ≥ 60° | 219 | 0 | 92 | – | – | −0.18 |

- **In every θ_s bin, α holds near 1.0 out to `back` 40° and is lower
  beyond.** The correlation is the same without ABSAER (ρ = −0.15 to
  −0.27).
- **Inside one zone at fixed θ_s, the trend remains.** At the low edge
  with θ_s 0–30°, α falls from 0.82 at `back` 40–50° to 0.67 at 50–60° and
  0.58 at 60–70°.
- **Inside the mid-swath and high-edge zones, `back` and θ_s go
  together.** A mid-swath pixel far from backscatter needs a low sun. So
  the step in α at `back` 40° inside those zones, seen in figure 1, is
  partly latitude and season. The within-float result of §3 does not
  suffer from this.
- **τ_a(865) changes with θ_s:** about 0.09 at 0–30° and 0.05–0.06 at
  ≥ 45°. This is latitude and season. Within a θ_s bin it is never higher
  near backscatter.

At fixed θ_s, `back` still goes with θ_v and the scan position. These data
cannot separate the three.

## 5. The Rrs offset against the aerosol products

![Rrs offset against the retrieved aerosol](../figs/fig_atmcorr_aerosol_offset.png)

*Figure 3 (`fig_atmcorr.py`, step 5). The per-matchup offset of Rrs(555)
(top) and of the red continuum (bottom), against Δτ_a(865) (left) and Δα
(right). Each Δ is the matchup's value minus its float's median at
`back` > 50°.*

- *Grey: matchups at `back` 20–50°.*
- *Colour: near matchups, without ABSAER (blue) and with it (orange).*
- *Black rings: the α floor.*

**Sample.** 54 floats have at least 3 matchups beyond 50°. The offset of
a matchup is its Rrs minus its float's median at `back` > 50°.
Correlations are Spearman over the 830 matchups at `back` ≤ 50°. "At
fixed `back`" is a partial Spearman ρ, with the ranks regressed on the
rank of `back`.

| offset against | Δτ_a(865), `back` < 50°, fixed `back` | Δτ_a(865), `back` < 20° | Δα, `back` < 50°, fixed `back` | Δα, `back` < 20° |
|---|---|---|---|---|
| red continuum | **+0.30** | **+0.43** | **−0.24** | **−0.32** |
| Rrs(555) | +0.21 | +0.29 | −0.05 | −0.16 |
| Rrs(442) | +0.19 | +0.23 | +0.06 | −0.09 |

- **The retrieved values alone correlate weakly with the offset**
  (|ρ| ≤ 0.18). The near matchups are offset upwards even where their
  Δτ_a(865) is negative (figure 3, left).
- **Relative to its own float, a matchup with more aerosol has a larger
  offset, and a matchup with a greyer aerosol has a larger red offset.**
  Holding `back` fixed does not weaken this. It is strongest near
  backscatter.
- **Without ABSAER the pattern holds.** For the red continuum against
  Δτ_a(865), ρ = +0.26 at fixed `back`; against Δα, ρ = −0.25.

**The near offset with and without ABSAER** (10⁻⁵ sr⁻¹; median and
bootstrap 16–84 %):

| near group | n | Rrs(555) | red continuum | Rrs(442) |
|---|---|---|---|---|
| all | 233 | 32 [29, 34] | 9.4 [8.4, 10.1] | 116 [107, 140] |
| without ABSAER | 157 | 27 [26, 31] | 7.1 [6.5, 8.1] | 93 [75, 108] |
| with ABSAER | 76 | 48 [44, 53] | 20 [17, 23] | 192 [174, 221] |

- Without ABSAER, the median near offset falls by 16–24 %. Most of it
  remains.
- *Revised 19 December:* the flag marks these matchups but does not
  change their Rrs. With `absaer_opt = 0` the Rrs of all 12 cycles tested
  is unchanged to the last digit (§11). So what raises the offset in the
  ABSAER matchups is whatever sets the flag (the MERRA-2 aerosol field
  and the retrieved aerosol), not the test itself.
- The same split shows in the bbp ratio, which needs no float reference.
  Over the full sample, near matchups with ABSAER have R = 2.23, against
  1.56 without, at the same median Argo bbp(700) (7.1 and
  7.0 × 10⁻⁴ m⁻¹).
- Only 9 of the near α-floor matchups belong to floats with a far
  reference, which is too few to conclude. Over all 28, R is the same as
  for the other near matchups (1.65 against 1.67). But their Argo bbp is
  twice as high, which under R ≈ 1 + Δbb/bbp would mean a larger
  additive Δbb.

## 6. The sign

The prompt doc proposed this: an Rrs that is too high near backscatter
means too little aerosol radiance was removed. Because the offset rises
steeply to the blue, the likely fault would be the spectral slope of the
aerosol, with too low an α near backscatter, rather than its amount at
865 nm.

**What the data show:**

1. **The amount at 865 nm.** τ_a(865) is lower near backscatter: −0.022
   within floats, and −0.014 to −0.015 at fixed θ_s.
2. **The slope.** α is higher near backscatter: +0.34 within floats, and
   +0.26 to +0.33 at fixed θ_s. **This is the opposite of the proposed
   sign.** Only the 5 % of near matchups at the α floor show the
   proposed sign.
3. **The optical thickness in the blue.** The τ_a(443) implied by
   τ_a(865) and α is lower near backscatter by 0.013 within floats
   ([−0.027, −0.005]; 7 of 26 floats positive). That is about 9 % of its
   median of 0.14. The deficit relative to the far value is about 30 % at
   865 nm and about 9 % at 443 nm. It is therefore less steep than the
   aerosol itself, not steeper.
4. **Within the near group, the proposed sign appears.** A greyer
   aerosol, relative to the float, goes with a larger red offset
   (ρ = −0.32).

**Why the products cannot settle the sign.**

- `l2gen` does not remove an aerosol radiance computed from τ_a and α. It
  matches the observed aerosol reflectance at the two NIR bands, picks two
  models, and carries the NIR reflectance to shorter wavelengths with the
  models' spectral ratio ε(λ, 870) at the pixel's geometry. τ_a(865) and
  α are by-products of that choice.
- An Rrs excess in the blue therefore means ε(443, 870) was too small for
  the true aerosol at that geometry.
- Across models, a higher α usually goes with a larger ε, which would
  remove more blue radiance and lower Rrs. Read this way, the higher α
  near backscatter points the wrong way to explain the excess.
- But ε near backscatter also depends on the models' phase functions at
  scattering angles of 160–180°. There the models differ most, and α does
  not describe them.
- The quantity to test is therefore ε, or the aerosol reflectance itself,
  at the fitted pixel. The budget runs of §9 provide the aerosol
  reflectance.

**Two readings fit §3–§5:**

1. **The aerosol step depends on the geometry.** It changes the chosen
   models with `back`, and it leaves an additive error that grows with
   the aerosol load and greyness, most of all near backscatter.
2. **Something brightens the scene near backscatter**, such as thin
   cloud, cloud adjacency or residual glint. It would raise τ_a(865) and
   the red Rrs together. MODGLINT is also twice as frequent near
   backscatter (§2).

**These data do not choose between the two readings,** and a correlation
is not a cause. What they do establish is that the retrieved aerosol is
not independent of the viewing geometry, as the true aerosol should be.
This is consistent with NASA's V3.1 note on artifacts near the
backscattering direction.

**What the `l2gen` runs add (19 December).**

- **The offset does not need a change of aerosol model.** In all four
  pairs of float 3902641, the near and the far cycle retrieved the same
  two models, and three of those pairs carry the full offset (§9).
- **The offset does not follow the aerosol amount.** Among the pairs with
  an offset, the near cycle has less aerosol than the far cycle in three
  and more in two (§12).
- **Reading 1 survives only in a narrow form.** A single factor on the
  aerosol radiance cannot make the offset: it would need +18 to +62 % at
  442 nm and +2 to +9 % at 670 nm (§9). An error in the spectral ratio
  ε(λ, 870) that grows towards the blue could. The added aerosol radiance
  would then need a power-law index near −4, while the aerosol radiance
  of the models has −0.6 to −1.6. Changing the model moves the red as
  much as the blue (§11).
- **Reading 2 is not supported at these pixels.** Glint is zero at seven
  of the eight near-backscatter pixels run and under 2 % of the signal at
  the eighth. The whitecap term is zero in all but one (§9). Thin cloud and adjacency were not tested.

## 7. `l2gen`: setup and reproduction of the NASA L2

**The eight pairs.** Each pair is two matchups of one float: a near
cycle (`back` < 20°) and a far cycle (`back` > 40°), with nearly the same
Argo bbp(700). They were chosen for four purposes:

| pair (float/near–far) | region | days apart | why it was run |
|---|---|---|---|
| 3902641/33–32 | Adriatic | 1 | largest R of the float; mid-swath against low edge |
| 3902641/41–40 | Adriatic | 1 | the same, with a clean reference at `back` 55° |
| 3902641/16–15 | Adriatic | 1 | a third day-apart pair of the float |
| 3902641/44–43 | Adriatic | 1 | control: near backscatter but a small R |
| 1902605/309–221 | Ligurian Sea | 439 | both cycles at one scan position |
| 5905505/206–236 | Tasman Sea | 231 | one scan position; no offset in the NASA data |
| 2902882/96–95 | NW Pacific | 1 | humid near cycle; another region |
| 2902882/113–112 | NW Pacific | 1 | humid near cycle without an offset; same float 17 days later |

**The runs.**

- **Software:** OCSSW V2026.4 (`msl12 10.3.0`), on a Mac laptop and on a
  Linux workstation. NASA made the L2 files with `l2gen 10.1.0-V2026.2`.
- **Options:** the OCI defaults with `suite=AOP`. They match the 260
  parameters recorded in the NASA L2 except in formatting. The
  calibration file is the same (`oci_gains_v3.2_20260501.nc`).
- **Ancillary data:** the MERRA-2 and CMC files named in each NASA L2,
  not those `getanc` would choose (`l2gen_run.py nasaanc`).
- **Area:** a box of 101 × 101 pixels centred on the fitted pixel. A run
  takes about 10 s.

**Reproduction.**

| | laptop (macOS arm64) | workstation (linux_64) |
|---|---|---|
| cycles run | 16 | 16 |
| largest \|ours − NASA\| in Rrs at the fitted pixel | 0 or one step (2 × 10⁻⁶ sr⁻¹) | 0 at all 172 bands |
| `aot_865`, `angstrom`, `l2_flags` at the pixel | equal | equal |
| over the box | at most one step, except 2 pixels of cycle 40 | equal |

- A one-step difference is under 1 % of the smallest offset analysed
  (28 × 10⁻⁵ sr⁻¹ at 672 nm). The first branch of the acceptance rule
  applies everywhere.
- In a subset run, the STRAYLIGHT flag differs within one pixel of the
  box border, because the run does not see clouds outside the box. No
  fitted pixel is affected.
- **The ancillary data matter, mostly for the near cycle.** With
  climatology in place of NASA's files, Rrs(442) of cycle 33 changes by
  −18.6 × 10⁻⁵ sr⁻¹ and that of cycle 32 by −1.8. ABSAER disappears at
  both pixels, because its test uses the MERRA-2 aerosol file. The pair's
  offset keeps 80–90 % of its size.

## 8. The offsets of the eight pairs

![Offsets of the l2gen pairs](../figs/fig_atmcorr_pairs.png)

*Figure 4 (`l2gen_samescan.py compare`). The offset of six pairs, near
cycle minus far cycle, from our baseline runs. (a) In sr⁻¹. (b) As a
fraction of the far cycle's Rrs, at the gas-free bands up to 680 nm. The
pairs 3902641/16–15 and 44–43 are in the table but not in the figure.*

The offset of a pair is Rrs(near) − Rrs(far). The index is a weighted
power-law fit over the gas-free bands from 413 to 586 nm. R is the ratio
of PACE to Argo bbp(700).

| pair | `back` near/far (°) | θ_s near/far (°) | `iy` near/far | R near/far | offset at 442/555/620/672 nm (10⁻⁵ sr⁻¹) | index |
|---|---|---|---|---|---|---|
| 3902641/33–32 | 6.3/46.4 | 20.0/18.6 | 779/236 | 3.63/0.92 | 182/72/42/28 | −3.79 ± 0.33 |
| 3902641/41–40 | 17.9/55.3 | 19.5/19.2 | 557/131 | 2.60/0.62 | 149/64/38/23 | −3.98 ± 0.40 |
| 3902641/16–15 | 14.1/54.9 | 20.1/19.1 | 620/152 | 2.67/0.96 | 112/42/25/17 | −3.89 ± 0.55 |
| 3902641/44–43 | 7.9/50.4 | 20.1/19.3 | 679/186 | 1.57/1.05 | 39/21/16/9 | −3.24 ± 1.42 |
| 1902605/309–221 | 15.7/40.3 | 38.8/63.9 | 710/722 | 2.20/0.97 | 216/76/34/18 | −3.97 ± 0.43 |
| 5905505/206–236 | 11.7/42.8 | 39.0/65.6 | 849/802 | 1.09/1.05 | −50/26/−9/−10 | none |
| 2902882/96–95 | 6.4/58.3 | 24.7/23.0 | 727/141 | 4.41/1.17 | 196/47/17/4 | −5.74 ± 0.41 |
| 2902882/113–112 | 12.6/59.7 | 18.7/15.6 | 704/126 | 1.60/2.08 | 17/3/−4/−7 | none |

The 1σ of one pair's offset, from the two Rrs uncertainties, is about 50,
14, 12 and 11 × 10⁻⁵ sr⁻¹ at the four bands.

- **Five pairs carry the offset.** In sr⁻¹ the offsets of 33–32, 41–40
  and 1902605/309–221 nearly coincide from 450 to 700 nm. That holds
  although the Argo bbp(700) of float 1902605 (13 × 10⁻⁴ m⁻¹) is twice
  that of float 3902641 (6 × 10⁻⁴).
- **As a fraction of Rrs they differ:** 0.22–0.26 of the far cycle's
  Rrs(442) for the 3902641 pairs, and 0.91 for 1902605. A term of fixed
  size fits this better than a factor on Rrs, as
  `additive_offset_report.md` found for the whole sample.
- **The offsets are larger than the sample medians.** The 34-float
  near-minus-far median is 129, 31 and 6 × 10⁻⁵ sr⁻¹ at 442, 555 and
  672 nm. Pair 33–32 has 1.4, 2.3 and 5 times that. The pairs were picked
  for a large R, so they are not typical.
- **Scan position is not needed.** Both cycles of 1902605/309–221 are at
  one scan position (`iy` 710 and 722, θ_v 23.3° and 23.7°). Its offset
  has the size and index of the 3902641 pairs. So an instrument effect
  fixed to the scan position is not the explanation. This agrees with
  `additive_offset_report.md` §3.
- **`back` alone is not enough.** Three near cycles at `back` 8–13°
  (cycles 44, 206 and 113) carry a weak offset or none.
- **Limits of the same-position pairs.** At one scan position `back`
  changes only through θ_s, so through the season. No pair of the sample
  meets `back` < 20° and > 50° within 50 pixels. The two pairs used have
  a far cycle at `back` 40–43°, θ_s 64–66° and 231–439 days from the near
  cycle. Below 450 nm the offset of 1902605/309–221 rises more steeply
  than the others, and part of that may come from its far cycle (air
  mass 3.4).

## 9. The budget of the correction

**Method.** For each cycle we rerun the baseline with the intermediate
products written out (`l2gen_budget.py`): the radiances `Lt`, `Lr`
(Rayleigh), `La` (aerosol), `TLg` (glint) and `tLf` (whitecaps), the
transmittances `t_sol`, `t_sen`, `tg_sol` and `tg_sen`, and `polcor`,
`brdf`, `Lw`, `nLw` and `Es`. Every budget run returns the baseline's Rrs
exactly.

**The conversion to Rrs units.** It was found from the products at the
pixel and checked numerically:

```
Lt' = Lt / (tg_sol tg_sen polcor)              gas- and polarization-corrected TOA radiance
Lw  = tg_sol (Lt' − Lr − La − TLg − tLf) / t_sen
nLw = Lw brdf / (t_sol tg_sol μ0 f_sol),   Rrs = nLw / F0,   Es = F0 f_sol μ0 t_sol tg_sol
⇒  X_Rrs = X · tg_sol · brdf / (t_sen · Es)     for every TOA radiance term X
    Rrs  = Lt'_Rrs − Lr_Rrs − La_Rrs − TLg_Rrs − tLf_Rrs
```

- Rrs rebuilt from the terms matches the Rrs of `l2gen` to within
  0.7 × 10⁻⁵ sr⁻¹ over 400–700 nm, for every cycle. The residual includes
  the Raman correction, which the rebuild leaves out.
- `Lt` already holds the vicarious gain.

![Budget of pair 3902641/33–32](../figs/fig_atmcorr_budget_3902641.png)

*Figure 5 (`l2gen_budget.py 3902641 33 32 report`). The budget at the
fitted pixels of cycles 33 and 32.*

- *(a, b): each term in Rrs units, with Rrs, the rebuilt Rrs and the
  size of the pair's offset.*
- *(c): the multiplicative factors.*
- *(d): cycle 33 minus cycle 32 for each term, with the offset and two
  scaled curves: 3.1 % of Lt′(33) and 4.3 % of Lr(33). Each factor is
  shown as the change of Rrs that its near/far ratio makes.*

The same figure exists for every pair:

| pair | figure |
|---|---|
| 3902641/41–40 | `figs/fig_atmcorr_budget_3902641_41_40.png` |
| 3902641/16–15 | `figs/fig_atmcorr_budget_3902641_16_15.png` |
| 3902641/44–43 | `figs/fig_atmcorr_budget_3902641_44_43.png` |
| 1902605/309–221 | `figs/fig_atmcorr_budget_1902605_309_221.png` |
| 5905505/206–236 | `figs/fig_atmcorr_budget_5905505_206_236.png` |
| 2902882/96–95 | `figs/fig_atmcorr_budget_2902882_96_95.png` |
| 2902882/113–112 | `figs/fig_atmcorr_budget_2902882_113_112.png` |

**The water is a small part of the signal.** Fractions of Lt′ for pair
33–32:

| | 442 | 555 | 670 nm |
|---|---|---|---|
| cycle 33: Rayleigh | 0.772 | 0.714 | 0.642 |
| cycle 33: aerosol | 0.082 | 0.186 | 0.319 |
| cycle 33: water | 0.146 | 0.101 | 0.040 |
| cycle 32: Rayleigh | 0.770 | 0.708 | 0.631 |
| cycle 32: aerosol | 0.120 | 0.227 | 0.357 |
| cycle 32: water | 0.110 | 0.065 | 0.012 |

- Glint is zero at every pixel except that of cycle 113 (0.3–1.8 % of
  Lt′). Whitecaps are zero except in cycle 309 (0.8–3.6 % of Lt′).
- |`polcor` − 1| is at most 2.5 × 10⁻⁴.
- The gas correction is 1–8 % at these three bands.

**By how much the near cycle's term would have to be wrong to make the
offset** (in percent, at 442/555/670 nm; + means the true value is
larger):

| pair | Lr | Lt′ | La | t_sol or t_sen | BRDF factor |
|---|---|---|---|---|---|
| 3902641/33–32 | +3.9/+4.6/+4.3 | −3.0/−3.3/−2.8 | +37/+18/+8.7 | +26/+48/+230 | −21/−32/−70 |
| 3902641/41–40 | +3.4/+4.2/+3.8 | −2.6/−3.0/−2.5 | +31/+17/+7.7 | +22/+46/+560 | −18/−31/−85 |
| 3902641/16–15 | +2.5/+2.8/+2.7 | −1.9/−1.9/−1.5 | +18/+8.0/+3.9 | +16/+27/+126 | −14/−21/−56 |
| 3902641/44–43 | +0.9/+1.4/+1.2 | −0.7/−1.0/−0.9 | +8.3/+6.0/+3.0 | +5/+13/+80 | −5/−12/−45 |
| 1902605/309–221 | +4.2/+4.3/+2.1 | −3.6/−3.2/−1.3 | +62/+20/+4.3 | +91/+48/+39 | −48/−32/−28 |
| 2902882/96–95 | +4.2/+2.9/+0.9 | −3.2/−2.1/−0.6 | +39/+11/+1.7 | +25/+39/+30 | −20/−28/−23 |

A term that needs one percentage at every band is a better candidate
than one that needs very different percentages.

- **Only Lr and Lt′ need a small percentage.** In the three 3902641
  pairs with an offset it is also the same at all three bands, within
  about ±10 %. Panel (d) of figure 5 shows 4.3 % of Lr(33) lying on the offset
  from 400 to about 650 nm.
- **In 1902605/309–221 and 2902882/96–95 the red needs less than the
  blue**, by a factor of 2 and of 4.
- **The aerosol radiance is too flat.** Its index over 413–586 nm is −0.6
  to −1.6, against −3.8 to −5.7 for the offset and −4.8 for Lr. The
  percentage it needs changes four-fold or more from 442 to 670 nm.
- **The transmittances and the BRDF factor would need errors of tens to
  hundreds of percent.**
- **The BRDF factor works against the offset.** The near cycle's factor
  is 1.3–7.3 % lower than the far cycle's. In the five pairs with an
  offset that lowers its Rrs by 2–22 % of the offset.
- **A calibration error alone would cancel.** Lt′ is nearly the same in
  the two cycles of a pair (0.092 against 0.097 sr⁻¹ at 400 nm in Rrs
  units for 33–32). An error in Lr or Lt′ would have to apply in one
  geometry and not in the other.

**The aerosol retrieved in each cycle** (models from the 80-model table;
RH is the 925 hPa relative humidity that `l2gen` uses):

| pair | models near | models far | RH near/far (%) | `aot_865` near/far | α near/far |
|---|---|---|---|---|---|
| 3902641/33–32 | r30f10/r30f20 | the same | 29/25 | 0.047/0.075 | 1.21/1.21 |
| 3902641/41–40 | r30f10/r30f20 | the same | 37/30 | 0.046/0.034 | 1.38/1.20 |
| 3902641/16–15 | r30f10/r30f20 | the same | 16/34 | 0.064/0.043 | 1.23/1.15 |
| 3902641/44–43 | r30f20/r30f30 | the same | 21/28 | 0.037/0.049 | 1.77/1.54 |
| 1902605/309–221 | r50f95/r30f00 | r50f02/r50f05 | 35/59 | 0.051/0.096 | −0.16/0.52 |
| 5905505/206–236 | r90f10/r90f20 | r90f01/r90f02 | 98/91 | 0.089/0.065 | 1.20/0.23 |
| 2902882/96–95 | r90f05/r90f10 | r50f02/r50f05 | 91/69 | 0.093/0.181 | 0.99/0.46 |
| 2902882/113–112 | r85f05/r85f10 | r50f01/r50f02 | 87/68 | 0.077/0.098 | 0.91/0.23 |

## 10. The Rayleigh test: a larger Lr at every band

**Method.** The surface pressure sets the Rayleigh optical depth, so it
changes Lr and nothing else directly. For the near cycles 33 and 41 we
raised the pressure by the percentage of §9 at 442 nm (3.94 % and
3.37 %), and by half of it. As a control we raised the far cycle's
pressure by the same percentage (`l2gen_rayleigh.py`). Lr at 442 nm rose
by 3.80 % and 3.26 %, within 4 % of the target.

![Rayleigh test](../figs/fig_atmcorr_rayleigh_3902641.png)

*Figure 6 (`l2gen_rayleigh.py report`). One panel per pair: the offset
± 1σ, the change of the near cycle's Rrs for the full and the half run,
what remains of the offset, and the control with both cycles raised.*

| 10⁻⁵ sr⁻¹ | 442 | 555 | 620 | 672 nm |
|---|---|---|---|---|
| **33–32:** offset | 182 | 72 | 42 | 28 |
| change of Rrs(33), full run | −125 | −34 | −15 | −8 |
| fraction of the offset removed | 0.69 | 0.47 | 0.37 | 0.28 |
| fraction removed, half run | 0.29 | 0.16 | 0.10 | 0.04 |
| 33 − 32 with both cycles raised | 174 | 66 | 37 | 24 |
| **41–40:** offset | 149 | 64 | 38 | 23 |
| change of Rrs(41), full run | −106 | −29 | −13 | −7 |
| fraction of the offset removed | 0.71 | 0.45 | 0.35 | 0.31 |
| fraction removed, half run | 0.40 | 0.29 | 0.24 | 0.25 |
| 41 − 40 with both cycles raised | 149 | 60 | 34 | 19 |

- **A larger Lr at every band removes most of the blue offset and a
  third of the red.** The change has index −5.7, steeper than the offset.
  What remains is flat: 40–55 × 10⁻⁵ sr⁻¹ from 400 to 550 nm.
- **The aerosol retrieval absorbs part of it.** The pressure raises Lr in
  the near infrared too. `l2gen` then retrieves less aerosol (`aot_865`
  −5 %, α lower by 0.08–0.16), and La falls by 15–45 × 10⁻⁵ sr⁻¹ across
  the visible. That fall is flat, so it gives back most in the red.
- **The response is not linear.** The aerosol mixing ratio jumps between
  runs (0.489, 0.064 and 0.000 for cycle 33), because the models are
  chosen in steps.
- **The control behaves as expected.** Raising both cycles leaves the
  offset where it was (174 against 182, and 149 against 149 at 442 nm).
  A uniform change of pressure cannot make or remove a difference
  between two geometries.

**What this shows.** An Lr error of the same percentage at every band,
as a pressure error would be, cannot by itself make the offset. The test
says nothing about an error confined to the visible, which §11 takes up.
The pressure is only a handle on Lr: a real Rayleigh error near
backscatter would depend on the scattering angle.

## 11. The switches

Each switch changes one thing in both cycles of a pair, or in the near
cycle only, and is compared with the baseline (`l2gen_switches.py`). All
switches were run on six pairs. The pairs 3902641/16–15 and 44–43 got
the visible-only Lr check alone.

**What `l2gen` can and cannot switch for OCI.**

- Only the principal-component aerosol tables exist for OCI (§13). With
  them only `aer_opt` −17 and −18 run. The fixed-aerosol modes (a fixed
  model pair, a fixed optical depth, one fixed model) crash.
- So three switches used substitutes:

| intended switch | substitute | how good it is |
|---|---|---|
| Lr raised in the visible only, aerosol held | per-band gains: gain = vcal × (1 − f·Lr/Lt′) at the 172 Rrs bands, vcal beyond 719 nm | exact at the fitted pixel. With gain = vcal the baseline is reproduced exactly, and the retrieved aerosol is unchanged |
| the model pair of the other cycle | an `aermodels` list holding only those two models | rough. A list with the cycle's own two models moves Rrs(442) by up to 176 × 10⁻⁵ sr⁻¹ from the baseline |
| one simple aerosol | a one-model list for both cycles (r50f80, r50f20 or r50f02); `aot` still retrieved | usable as a measure of how far a model choice can move Rrs |
| humidity for model selection | `relhumid` set to the near-surface value | exact. Since V3.1 `l2gen` uses the 925 hPa value instead |

- f is the percentage of Lr that §9 found at 442 nm for each pair.

![Switches](../figs/fig_atmcorr_switches.png)

*Figure 7 (`l2gen_switches.py report`). For each of six pairs, the offset
of the baseline and of each switch. Left: the aerosol-model switches.
Right: the other switches.*

**Fraction of each pair's offset removed** at 442/555/620/672 nm. A
negative value means the offset grows.

| switch | 33–32 | 41–40 | 1902605/309–221 | 2902882/96–95 |
|---|---|---|---|---|
| Lr + f, visible only | 1.00/0.87/0.90/0.96 | 1.00/0.80/0.82/0.96 | 1.00/0.98/1.32/1.72 | 1.00/1.44/2.39/7.15 |
| near-surface humidity | 0.04/0.06/0.05/0.09 | 0.10/0.13/0.15/0.17 | −0.02/−0.02/−0.04/−0.04 | −0.24/−0.13/−0.09/0.00 |
| `absaer_opt = 0` | 0 | 0 | 0 | 0 |
| `pol_opt = 0` | ≤ 0.01 | ≤ 0.01 | ≤ 0.01 | ≤ 0.01 |
| `brdf_opt = 0` | −0.13/−0.10/−0.05/−0.04 | −0.08/−0.06/−0.02/−0.01 | −0.08/−0.11/−0.08/−0.11 | −0.21/−0.18/−0.11/−0.35 |
| both cycles r50f80 | 0.08/−0.15/−0.24/−0.30 | 0.94/1.21/1.41/1.65 | 0.40/0.05/−0.17/−0.21 | −2.21/−5.42/−10.1/−29.1 |
| both cycles r50f20 | 0.16/0.26/0.30/0.37 | −0.33/−0.42/−0.50/−0.60 | −0.14/−0.44/−0.84/−1.20 | −0.42/0.00/1.36/10.7 |
| both cycles r50f02 | 1.29/2.09/2.55/2.91 | −0.04/0.01/0.04/0.09 | 0.97/1.57/2.56/3.51 | 1.38/4.28/8.35/26.8 |

For 3902641/16–15 the Lr check removes 1.00/0.91/0.93/0.93, and for the
control 44–43 it removes 1.01/0.63/0.51/0.67. The fraction at 442 nm is
1.00 by construction, because f is chosen there. The test is in the
other three bands.

- **Lr + f in the visible only.**
  - It closes the offset at every band in 33–32, 41–40 and 16–15
    (0.80–1.00). So the arithmetic of §9 matches the full `l2gen` chain,
    and these three offsets have the spectral shape of Lr.
  - In 1902605/309–221 and 2902882/96–95 it fits the blue and removes too
    much in the red. The removed part has index −4.75, the index of Lr.
    The offset of 96–95 is steeper (−5.7).
  - Removing f·Lr from Lt′ is the same run. The check does not tell an
    Lr error from an error in the measured radiance.
- **Near-surface humidity.** Small and of mixed sign: it removes 4–17 %
  in two pairs, adds 2–4 % in the third and adds 24 % at 442 nm in the
  fourth.
- **`absaer_opt = 0`.** No change in any cycle, to the last digit. In
  this version the option only sets the ABSAER flag.
- **`pol_opt = 0`.** At most 1.6 × 10⁻⁵ sr⁻¹.
- **`brdf_opt = 0`** (a control). Stated beforehand: Rrs should change
  by the factor 1/brdf, and since the near cycle's factor is the lower
  one, the offset should grow. It did, and the change matches 1/brdf to
  0.3 × 10⁻⁵ sr⁻¹ (for 33–32: predicted +24.1/+7.0/+2.0/+1.1, found
  +24.2/+7.0/+2.2/+1.0). The offset grows by 4–21 % at 442 nm.
- **One shared aerosol model.** The offset moves by up to
  ±430 × 10⁻⁵ sr⁻¹, with a different sign from pair to pair. Model
  r50f02 removes the offset of 33–32 and none of 41–40's. The runs that
  remove an offset remove more in the red than in the blue, and they make
  the red Rrs negative (r50f80: Rrs(620) = −30 and −82 × 10⁻⁵ sr⁻¹ for
  33 and 32).
- **The model pair of the other cycle.** Nothing to swap in the 3902641
  pairs, where both cycles have the same models. In the other pairs the
  substitute is not trustworthy, and no number is quoted.

**The pairs without an offset.** For 5905505/206–236 the switches change
the near-minus-far difference by +50 (Lr check, with f = −0.9 %), +38
(humidity), +18 (BRDF) and −71 to +268 (one model) × 10⁻⁵ sr⁻¹ at 442 nm.

## 12. What separates the pairs with an offset from those without

The Rayleigh percentage f that a pair needs at 442 nm measures the size
of its offset against the Rayleigh signal.

| pair | `back` near (°) | f at 442 nm | Lr check at 555/620/672 nm | RH near (%) | `aot_865`, far − near |
|---|---|---|---|---|---|
| 3902641/33–32 | 6.3 | +3.94 % | 0.87/0.90/0.96 | 29 | +0.029 |
| 3902641/41–40 | 17.9 | +3.37 % | 0.80/0.82/0.96 | 37 | −0.012 |
| 3902641/16–15 | 14.1 | +2.50 % | 0.91/0.93/0.93 | 16 | −0.021 |
| 3902641/44–43 | 7.9 | +0.87 % | 0.63/0.51/0.67 | 21 | +0.012 |
| 1902605/309–221 | 15.7 | +4.23 % | 0.98/1.32/1.72 | 35 | +0.045 |
| 5905505/206–236 | 11.7 | −0.88 % | no offset | 98 | −0.025 |
| 2902882/96–95 | 6.4 | +4.16 % | 1.44/2.39/7.15 | 91 | +0.088 |
| 2902882/113–112 | 12.6 | +0.38 % | no offset | 87 | +0.021 |

- **f is not a fixed property of the geometry.** The four pairs of float
  3902641 share one geometry (mid-swath against low edge, θ_s 19–20°),
  one site and one month. They need 3.9, 3.4, 2.5 and 0.9 %. Cycles 33
  and 44 have nearly the same `back` (6.3° and 7.9°), models and
  humidity.
- **It is not the region.** A pair in the NW Pacific needs 4.2 %, like
  the Mediterranean pairs.
- **It is not humidity.** After four pairs, the three with an offset had
  a dry near cycle (RH 29–37 %) and the one without had 98 %. The pair
  2902882/96–95 has a humid near cycle (91 %) and the full offset.
  Its companion 113–112 is as humid and has none.
- **It is not the difference in aerosol amount.** f does not follow the
  far-minus-near `aot_865`.
- **A wider look at humidity** (`l2gen_humid.py`). Among 53 candidate
  pairs with the 925 hPa humidity read from MERRA-2, the near cycles with
  RH ≥ 80 % have a smaller median NASA offset (22/3/−1 × 10⁻⁵ sr⁻¹ at
  442/555/672 nm) than those with RH < 60 % (74/37/10). But 17 of the 19
  humid ones lie in the tropics and subtropics, and 28 of the 34 drier
  ones in the Mediterranean. Humidity and region cannot be told apart in
  this sample.

**Which cycle carries the error?** A pair gives only a difference. A far
cycle that is too low would look the same as a near cycle that is too
high.

- For 2902882/96–95 the Rrs alone hints at the far cycle. At equal Argo
  chlorophyll (0.03 mg m⁻³), Rrs(442) is 780 × 10⁻⁵ sr⁻¹ for cycle 95
  against 976 for cycle 96 and 1,059–1,076 for cycles 112 and 113. Cycle
  95 also has twice the aerosol of the others (`aot_865` 0.18).
- The bbp comparison with Argo points to the near cycle. In the five
  pairs with an offset, R of the far cycle is 0.62–1.17 and R of the near
  cycle is 1.57–4.41 (table of §8). R is set mostly by the red end of the
  fit, so this says little about the blue.
- A test without a reference is to compare each cycle's Rrs with a
  clear-water model at its Argo chlorophyll. It has not been run.

## 13. The aerosol tables

- **Classic aerosol tables do not exist for OCI.** The OCSSW installer
  manifests were read at 12 tags from T2022.0 to T2026.13. The only OCI
  aerosol tables NASA has served are the 80 files
  `aerosol_oci_rXXfYY.nc`, titled "PCA Aerosol Model Data for OCI".
- **Why the fixed-aerosol modes crash** (`aerosol.c`, source T2026.12).
  With a PCA table `l2gen` allocates only the principal-component
  arrays. The fixed-aerosol functions read the classic phase-function
  and multiple-scattering arrays, which are never allocated. Only
  `aer_opt` −17 and −18 have PCA versions.
- **Consequence.** No public OCSSW can run a fixed model pair or a fixed
  aerosol optical depth for OCI. The substitutes of §11 stand. The
  visible-only Lr check with gains is exact and needs no fixed aerosol.

## 14. Hypotheses

`additive_offset_report.md` set four requirements. A step explains the
offset only if switching it changes Rrs by:

1. an additive amount, not a fraction of Rrs;
2. about the size of the offset (here: 50–150 % of the pair's own offset
   at 442 and 555 nm and in the red continuum);
3. a steep fall with wavelength (index −3.4 or steeper);
4. more at `back` < 20° than far from backscatter.

| step | test | 1 additive | 2 size | 3 steep | 4 near > far | verdict |
|---|---|---|---|---|---|---|
| Rayleigh radiance, or the measured radiance, in the visible only | gains, §11 | yes | yes in 3 pairs; too much red in 2 | yes | yes, by construction | reproduces the offset if 2.5–4.2 % at 442 nm; not shown to be wrong |
| Rayleigh radiance at every band | pressure, §10 | yes | blue only (0.7 at 442 nm, 0.3 at 672 nm) | yes, too steep | no: the far cycle responds equally | does not explain it |
| Aerosol amount or one factor on La | budget, §9 | yes | needs 2–62 % | no (index −0.6 to −1.6) | – | disfavoured |
| Aerosol model choice | one-model lists, §11 | yes | up to ±430 × 10⁻⁵, sign varies | no: more in the red | no | disfavoured; fixed-aerosol runs not possible |
| Humidity for model selection (the V3.1 change) | `relhumid`, §11 | yes | no (changes the offset by −17 to +24 %) | – | yes | does not explain it |
| Absorbing-aerosol test | `absaer_opt = 0`, §11 | – | no (0) | – | – | excluded |
| Polarization correction | `pol_opt = 0`, §11 | – | no (≤ 1.6 × 10⁻⁵) | – | – | excluded |
| BRDF normalization | `brdf_opt = 0`, §11 | no (a factor) | no; opposite sign | – | – | excluded; it hides 4–21 % of the offset |
| Diffuse transmittances | budget, §9 | no | needs 16–560 % | – | – | excluded |
| Glint, whitecaps | budget, §9 | yes | zero at these pixels | no | – | excluded |
| Scan position (instrument) | same-position pair, §8 | – | – | – | – | not needed |

**Not tested:**

- **The spectral extrapolation of the aerosol.** An error in ε(λ, 870)
  that grows to the blue is not a single factor on La. It would need
  added aerosol radiance with an index near −4. No fixed-aerosol run can
  be made to test it.
- **Thin cloud and adjacency** near the pixel.
- **The gas corrections**, at low and high air mass.
- **What the Rayleigh tables do near backscatter**, compared with an
  independent Rayleigh calculation.

## 15. What we conclude so far

1. **The offset is made by the standard processing.** `l2gen` with
   NASA's options and inputs returns the NASA Rrs at all 16 pixels.
2. **Its size and spectrum match a few percent of the Rayleigh
   radiance.** In five pairs the offset at 442 nm is 2.5–4.2 % of the
   near cycle's Lr, or 1.9–3.6 % of its top-of-atmosphere radiance. In
   three pairs that one percentage fits every band from 442 to 672 nm.
3. **An error of that size would have to be confined to the visible.**
   The same percentage at every band is partly absorbed by the aerosol
   retrieval, and leaves 30–70 % of the offset.
4. **The other steps that could be switched do not make the offset:**
   the absorbing-aerosol test, the polarization correction, the humidity
   used for model selection, the BRDF normalization, glint and
   whitecaps. The aerosol model can move Rrs by more than the offset,
   but not with its spectrum or a consistent sign.
5. **The offset is not a fixed function of the geometry.** It does not
   need a change of scan position. But at one geometry it varies
   four-fold within a month, and three of eight near-backscatter cycles
   show little or none. Humidity, region and the aerosol amount do not
   explain which.
6. **No cause is established.** Result 2 says what an explanation must
   supply. It does not say that the Rayleigh term is wrong. Eight pairs
   of four floats, chosen for large R, are not a sample.

**Open, in the order we would take them:**

1. **Which cycle carries the error** (§12): each cycle's Rrs against a
   clear-water model at its Argo chlorophyll.
2. **What varies between pairs at one geometry**, such as 33–32 against
   44–43: thin cloud, adjacency, or the far cycle.
3. **f over many pairs.** The budget needs only two 10 s runs per cycle
   once the L1B is on disk, so f could be mapped against `back`, θ_s and
   the scene for tens of pairs.
4. **An independent Rayleigh calculation** at scattering angles of
   160–180°.

## Files

| item | path |
|---|---|
| figure and extraction code | `papers/bbp/Analysis/py/fig_atmcorr.py` (`python fig_atmcorr.py <n>`: 1–2 extract, 3–5 figures 1–3) |
| table, geometry and binning reused from | `papers/bbp/Analysis/py/fig_offset.py`, `fig_red_scan.py` |
| figures | `papers/bbp/figs/fig_atmcorr_aerosol.png`, `fig_atmcorr_aerosol_thetas.png`, `fig_atmcorr_aerosol_offset.png` |
| aerosol products at the fitted pixel (2,730 matchups) | `$PAB_DATA_DIR/scrutinize/atmcorr_aerosol_v2.1.csv` |
| per-matchup table and spectra | `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and `…_spectra.npz` |
| the offset itself | `papers/bbp/Analysis/additive_offset_report.md` |
| `l2gen` driver: download, NASA's ancillary files, run, compare (§7) | `papers/bbp/Analysis/py/l2gen_run.py`, `fetch_anc.sh`; environment `papers/bbp/ocssw_env.sh` |
| budget and its figures (§9) | `papers/bbp/Analysis/py/l2gen_budget.py` (`python l2gen_budget.py <wmo> <near> <far> run\|report`) |
| Rayleigh test (§10) | `papers/bbp/Analysis/py/l2gen_rayleigh.py` |
| pair searches and the pair figure (§8) | `papers/bbp/Analysis/py/l2gen_samescan.py`, `l2gen_humid.py` |
| switches, the Lr check and the all-pair table (§11, §12) | `papers/bbp/Analysis/py/l2gen_switches.py` (`run`, `report`, `lronly`, `table`) |
| `l2gen` figures | `papers/bbp/figs/fig_atmcorr_pairs.png`, `fig_atmcorr_budget_*.png` (8), `fig_atmcorr_rayleigh_3902641.png`, `fig_atmcorr_switches.png` |
| `l2gen` runs, par files and logs | `$PAB_DATA_DIR/scrutinize/<wmo>_<cycle>/runs/<run>/` |
| NASA's ancillary files | `$PAB_DATA_DIR/scrutinize/anc_files/` |
| cached results | `$PAB_DATA_DIR/scrutinize/switches_f.json`, `rayleigh_f.json`, `switches_report.txt`, `lr_check_table.txt`, `samescan_candidates.txt`, `humid_candidates.csv` |
| discussion and logs | `papers/bbp/prompts/atmospheric_corrections.md` (Q&A/Aerosol products 1–6, Q&A/l2gen 1–11) |
