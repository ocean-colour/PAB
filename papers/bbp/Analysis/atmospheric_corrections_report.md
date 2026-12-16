# Atmospheric corrections and the additive offset in PACE Rrs

*PAB v2.1, PACE OCI L2 OC_AOP V3.2 against BGC-Argo. Report on the
"Aerosol products" work in `papers/bbp/prompts/atmospheric_corrections.md`
(15 December 2026). It follows
[`additive_offset_report.md`](additive_offset_report.md), which found the
offset. The `l2gen` sections (§7) are still to come.*

## Summary

- **The question.** Near the backscatter direction, the L2 Rrs carries an
  additive offset with a steep spectrum (`additive_offset_report.md`). The
  leading suspect is the aerosol step of the atmospheric correction. Here
  we ask whether the aerosol products NASA retrieved change with the
  sun–view geometry. Over the open ocean the true aerosol should not.
- **The retrieved Ångström exponent depends on the geometry.** Within the
  same floats, α is higher near backscatter than beyond 50° by 0.34
  (23 of 26 floats). The difference holds at fixed solar zenith (+0.33 at
  θ_s 0–30°, +0.26 at 30–45°) and without the absorbing-aerosol flag
  (+0.25).
- **The retrieved aerosol amount does not rise near backscatter.** Within
  floats, τ_a(865) is lower near backscatter by 0.022, and the τ_a(443)
  implied by τ_a(865) and α is lower by 0.013.
- **The median change in α has the opposite sign to the one proposed.**
  The prompt doc proposed too low an α near backscatter. A higher α usually
  means more aerosol radiance removed in the blue, which would lower Rrs,
  not raise it. Only the aerosol models' own spectral ratios at these
  angles can settle this (§6, §7).
- **Within the near group, the proposed sign does appear.** Relative to
  its own float, a matchup with more aerosol, or a greyer aerosol, has a
  larger red Rrs offset: ρ = +0.43 and −0.32 at `back` < 20°.
- **The absorbing-aerosol flag (ABSAER) marks the worst matchups.** It is
  set on 22 % of near matchups and 10 % beyond 50°. The near matchups that
  carry it have 1.8–2.8 times the Rrs offset of the rest, and a bbp ratio
  R = 2.23 against 1.56 at the same Argo bbp. Without them most of the
  offset remains.
- **None of this is a cause.** The products are outputs of the same
  retrieval that makes Rrs. The `l2gen` runs of §7 switch the aerosol
  steps one at a time.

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
only come from our own `l2gen` runs.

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
  at the fitted pixel. That is what the budget runs in §7 will provide.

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

## 7. `l2gen` runs

*To be added after prompts 7–11 of the prompt doc.* Planned runs:

- Reproduce the NASA L2 for two day-apart pairs of float 3902641: cycles
  33/32 (`back` 6° and 46°) and cycles 41/40 (`back` 18° and 55°).
- Write out the correction budget.
- Switch one step at a time: the aerosol model pair, the humidity used to
  select the models, a fixed aerosol, `absaer_opt = 0`, `pol_opt = 0` and
  `brdf_opt = 0`.
- Both cycles of pair 33/32 carry ABSAER at the fitted pixel; neither
  cycle of pair 41/40 does.

## Files

| item | path |
|---|---|
| figure and extraction code | `papers/bbp/Analysis/py/fig_atmcorr.py` (`python fig_atmcorr.py <n>`: 1–2 extract, 3–5 figures 1–3) |
| table, geometry and binning reused from | `papers/bbp/Analysis/py/fig_offset.py`, `fig_red_scan.py` |
| figures | `papers/bbp/figs/fig_atmcorr_aerosol.png`, `fig_atmcorr_aerosol_thetas.png`, `fig_atmcorr_aerosol_offset.png` |
| aerosol products at the fitted pixel (2,730 matchups) | `$PAB_DATA_DIR/scrutinize/atmcorr_aerosol_v2.1.csv` |
| per-matchup table and spectra | `$PAB_DATA_DIR/scrutinize/red_scan_v2.1_620-680.csv` and `…_spectra.npz` |
| the offset itself | `papers/bbp/Analysis/additive_offset_report.md` |
| discussion and logs | `papers/bbp/prompts/atmospheric_corrections.md` (Q&A/Aerosol products 1–5) |
