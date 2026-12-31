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
  Opus 5.6 runs them.

### Decisions (Q&A/Prep entry 2)

- **Single matchups** (K11): the main quantity is Δbb = PACE − Argo
  bbp(700). R is given next to it in bins of Argo bbp. Both in three
  groups of `back`: < 20°, 20–40°, > 40°.
- **Pairs** (K12): the 140 `f` pairs again, and new pairs of one float
  at nearly the same `back` (within 10°), at most 30 days apart, with
  the limits of the `f` work on bbp and chlorophyll and no cycle of the
  140 pairs. The count on the laptop gave 199 pairs of 51 floats.
- **Thin cloud** (K13): both high cirrus (1378 nm) and low thin or
  sub-pixel cloud (865 nm at the pixel against its surroundings).
- **Distances in km** (K16), with the pixel counts kept as columns.
- **Primary tests** (K17), named before the data are seen:
  - **P1**, new pairs: the difference of Rrs(442) against the
    difference of the `CLDICE` fraction within 50 km (Spearman's ρ,
    floats resampled). Expected: ρ > 0.
  - **P2**, single matchups: Δbb against the distance to the nearest
    `CLDICE` pixel, in each of the three groups of `back`.

  Every other test is exploratory.
- **Decided by Fable, not objected to:** each flag read also stores
  `STRAYLIGHT`, `HILT` and the box itself; L1B panels for 24 cycles;
  one figure for the granule cloud cover.

### Decisions (Q&A/Prep entry 3)

- **L1B data** (K18): a ranged remote read is tested first, against
  files on disk; download-and-delete is the fallback. Bands: 442, 555,
  670, 865, 1250, 1378 and 1620 nm, for 101 scans and the full swath
  width.
- **Rings** (K19): the `CLDICE` fraction in rings of 0–3, 3–5, 5–10,
  10–15, 15–25 and 25–50 km, and one weighted sum over cloud for
  adjacency. P1 keeps the fraction within 50 km.
- **Predictions first** (K20): what adjacency and thin cloud should do
  to Rrs(λ), `angstrom` and `aot_865` is computed from the
  near-infrared runs of the `f` work, before the tests that separate
  the two.
- **Feng and Hu (2016)** is in `papers/bbp/context/feng2016.pdf` (K21).
- **The order of the prompts** is that of K22.

### Decisions (Q&A/Analysis entry 1)

- **P2** (K24): the 99 matchups with no cloud in the box stay in, all
  ranked as the farthest.
- **Cut discs and changes of tilt** (K25): not left out. P1 and P2 run on
  every matchup. The repeat without them is a check only.
- **P2 and the pixel size** (K26): next to P2 as named, the partial
  correlation with the pixel size held fixed, labelled exploratory.

### Decisions (Q&A/Analysis entries 3 and 4)

- **Region** (K27): each test of prompt 7 is run on all pairs, and next to
  it for the Mediterranean and for elsewhere.
- **`l2gen` runs with white light** (K28): 48 runs (Δρ = 0.0005, 0.001 and
  0.002 at every band, 16 cycles), done before prompt 7. This is the one
  exception to K7.

### Decisions (Q&A/Analysis entry 6)

- **Clear level** (K29): the strict level is the main one in prompt 7. The
  relaxed level is given next to it.
- **A third spectrum** (K30): 16 more `l2gen` runs with Δρ(442) = 0.002 and
  the exponent −0.35 of the clear-sky profile. Its prediction was written
  after the profile was seen, and is marked so.

### Decisions (Q&A/Analysis entry 7)

- **The cut** (K31): the report gives "distance to `CLDICE` > 15 km" as the
  proposed cut, with > 10 km next to it. Neither is applied to the Matchup
  Sample.
- **The wording** (K32): "Clear pixels within about 15 km of cloud carry
  extra, nearly white light. PACE Rrs(442) and Δbb are higher in cloudy
  scenes. Molecular adjacency alone does not explain this; the mechanism is
  not decided."

### Decisions (Q&A/Analysis entry 8)

- **The two pairs with the largest |`f`|** (K33): the report says that
  6990686/24–20 and 1902370/1–17 have cloud or haze at the pixel, and gives
  the median `f` with and without them. The samples stay as they are.

### What is known about cloud near a clear pixel

Written on 2026-12-26 (Q&A/Prep entry 3). What was read is stated for
each source.

**The masks of `l2gen` for OCI** (OCSSW V2026.4 on the laptop,
`share/oci/msl12_defaults.par`, `msl12_filter.dat` and
`share/common/msl12_defaults.par`):

- **`CLDICE`**: `cloud_mask_opt = 0`, `cloud_wave = 870`,
  `albedo = 0.027`. So the flag is one threshold of 0.027 at
  870 nm, on the Rayleigh-corrected reflectance after removal of the
  glint (Feng and Hu 2016, for MODIS and SeaWiFS). The OCI source was
  not read.
- **`STRAYLIGHT`**: `stlight, 10, 5, 3`: a window of 5 pixels along the
  scan and 3 scans. So the flag reaches 2 pixels across the track and 1
  scan along it from a bright pixel. The meaning of the "10" was not
  checked.
- **So an unflagged pixel can be 3 pixels from flagged cloud along the
  scan and 2 scans along the track.** That is 2–4 km mid-swath.
- For MODIS the window was 7 × 5 (Hu et al. 2019).

**Adjacency: cloud light scattered into the view by air.**

- **Mechanism** (Marshak et al. 2008; the NTRS preprint was read in
  full). Sunlight reflected by clouds is scattered upward by molecules
  in the clear column next to them. For a dark surface and aerosol
  below the cloud tops this Rayleigh term dominates. In Wen et al.
  (2008; abstract only) it is about 80 % of the enhancement at 0.47 µm
  and 50 % at 0.66 µm.
- **It does not depend on the aerosol.** "For dark surfaces the
  enhancement is not sensitive to AOT" (Marshak et al. 2008, §2).
- **Size,** as added top-of-atmosphere reflectance Δρ, for two scenes
  of broken cumulus over land in Brazil (cloud fractions 0.4–0.6,
  cloud optical depths 7–14; Marshak et al. 2008, §5):

  | | 0.47 µm | 0.65–0.66 µm |
  |---|---|---|
  | scene 1, mean over the clear pixels | 0.015 | 0.004 |
  | scene 1, thick and thin sub-scenes | 0.019, 0.012 | 0.010, 0.002 |
  | scene 2, at about 3 km from the cloud edges | 0.006 | 0.003 |

  The model gives up to 0.04 at 0.47 µm for 70 % cloud of optical depth
  22 at θ_s = 60°.
- **It depends on** the cloud fraction, the cloud optical depth, the
  distance to the cloud and θ_s.
- **Range** (Várnai and Marshak 2009; abstract only). In MODIS data the
  enhancement of the clear-sky reflectance reaches about 15 km from
  clouds. It is stronger at shorter wavelengths and near thicker
  clouds.
- **Effect on the retrieved aerosol** (Marshak et al. 2008, §5–§6). The
  apparent Ångström exponent rises, and the apparent fine-mode fraction
  with it: a "bluing" of the aerosol. Sub-pixel cloud does the
  opposite: it raises the coarse mode and lowers the Ångström exponent.

**What this means here** (my arithmetic, not from the papers).

- **In Rrs units** Δρ is divided by about π t_sol t_sen ≈ 2.5 at
  442 nm. So Δρ = 0.006 is about 240 × 10⁻⁵ sr⁻¹ before the aerosol
  step. The median Rrs(442) of the sample is 620–780 × 10⁻⁵ sr⁻¹, the
  mean near-backscatter offset is 79, and the scatter of one pair is
  about 110. A Δρ of 0.002–0.003 at 442 nm would be enough for either.
- **The size over the ocean is not known.** The numbers above are for
  dense cumulus over land, with clear pixels a few km from cloud.
- **The spectrum** follows the Rayleigh optical depth times the cloud
  reflectance. Against 442 nm that is about 0.11 at 765 nm and 0.07 at
  867 nm. The added light at 751–779 nm is then 1.6 times that at
  865–870 nm.
- **The aerosol step sees it.** It reads the added near-infrared light
  as a bluer aerosol and removes more in the visible. The net change of
  Rrs is the direct term minus that removal. Its sign and spectrum are
  not in the literature. They can be computed from the near-infrared
  responses of `f_estimates_report.md` §8.
- **Nothing ties it to `back`.**

**Near-cloud effects measured in ocean colour** (Feng and Hu 2016,
read in full on 2026-12-26, `papers/bbp/context/feng2016.pdf`; Hu et
al. 2019).

- **Method.** MODIS-Aqua, MODIS-Terra and SeaWiFS over the clearest
  water of the North Atlantic and South Pacific, more than 100,000
  cloud patches for each sensor. Cloud is the `CLDICE` flag. Each of
  the 20 pixels next to a cloud edge is compared with the pixel 20
  pixels away, in percent. Distances are in pixels. Only single cloud
  patches are used: no other cloud within 41 × 41 pixels.
- **It does not separate the atmosphere from the instrument.** Light
  scattered in the air and stray light in the sensor are measured
  together.
- **`CLDICE`** is set where the Rayleigh-corrected reflectance in the
  near infrared, after removal of the glint, is above 0.027.
- **Top of the atmosphere, MODIS-Aqua,** in the scan direction without
  the memory effect:

  | pixels from the cloud edge | Lt(412) | Lt(443) | Lt(869) |
  |---|---|---|---|
  | 1 | +6.2 % | +7.6 % | +62 % |
  | 2 | – | – | +23.5 % |
  | 20 | – | – | +0.1 % |

  Beyond 6 pixels every ocean band is within 5 %. Lt(869) is about a
  tenth of Lt(443) over clear water, so in radiance the added light at
  the first pixel is roughly the same at both bands. That is closer to
  white than to Rayleigh (my reading, not the paper's).
- **Rrs, MODIS-Aqua.** The three blue bands rise, by less than 5 % at
  every pixel. Rrs(547) and Rrs(667) fall next to the cloud (−20 % at
  the first pixel for 547 nm). The paper quotes mean effects of +3.5 %
  at 443 nm, −3.4 % at 547 nm and −11.8 % at 667 nm, with standard
  deviations of 17, 21 and 45 %. It does not say over which pixels
  these means are taken.
- **The retrieved aerosol, MODIS-Aqua.** The optical thickness at
  869 nm rises: more than 10 % at 5 pixels and more than 5 % at 10
  pixels. The Ångström exponent **falls** by more than 5 % at the first
  two pixels. That is the sign of white light, not of the bluing of
  Marshak et al. (2008).
- **SeaWiFS differs.** Its Rrs rises at every band, more in the red,
  and by more than 5 % within 3 pixels. Its optical thickness at
  865 nm is still 5 % high at 13 pixels. The authors put the difference
  between sensors down to the response of the atmospheric correction.
- **Larger and brighter clouds give larger effects.** The paper also
  finds a memory effect along the scan for MODIS (20–40 % of the total
  in Lt), which is an instrument effect.
- **Several clouds.** The effect comes mainly from the nearest patch.
  Several patches around a pixel "can be stronger" and were not
  measured.
- **For MODIS the total radiance is still affected by more than 1 % at
  10 pixels,** but the aerosol bands are affected with the same sign,
  so in Rrs only the 1–2 pixels next to cloud are contaminated (Hu et
  al. 2019).
- **OCI** has its own stray-light correction
  (`correct_oci_straylight`). Nothing was read on what it leaves.

**What Feng and Hu (2016) mean for this doc.**

- 3.5 % of Rrs(442) is about 25 × 10⁻⁵ sr⁻¹ here. That is a third of
  the mean near-backscatter offset and a quarter of the scatter of one
  pair, and it is a mean over pixels near the cloud edge, most of them
  inside the mask.
- The observed sign of the Ångström exponent near cloud (lower) is
  that of thin cloud or stray light. So the two mechanisms of K4 can
  both be present, with white light dominant within a few pixels and
  the Rayleigh term perhaps further out.
- The scatter between cloud patches is far larger than the mean. A
  mean effect near zero does not exclude a source of scatter.

**References.**

- Marshak, A., Wen, G., Coakley, J. A., Remer, L. A., Loeb, N. G., and
  Cahalan, R. F. (2008). A simple model for the cloud adjacency effect
  and the apparent bluing of aerosols near clouds. *J. Geophys. Res.*
  113, D14S17. Preprint: NTRS 20080045481.
- Wen, G., Marshak, A., and Cahalan, R. F. (2008). Importance of
  molecular Rayleigh scattering in the enhancement of clear sky
  reflectance in the vicinity of boundary layer cumulus clouds.
  *J. Geophys. Res.* 113, D24207.
- Várnai, T., and Marshak, A. (2009). MODIS observations of enhanced
  clear sky reflectance near clouds. *Geophys. Res. Lett.* 36, L06807.
- Feng, L., and Hu, C. (2016). Cloud adjacency effects on
  top-of-atmosphere radiance and ocean color data products: A
  statistical assessment. *Remote Sens. Environ.* 174, 301–313.
  Copy: `papers/bbp/context/feng2016.pdf`.
- Hu, C., Feng, L., Lee, Z., Franz, B. A., Bailey, S. W., Werdell,
  P. J., and Proctor, C. W. (2019). Improving satellite global
  chlorophyll a data products through algorithm refinement and data
  recovery. *J. Geophys. Res. Oceans* 124. doi:10.1029/2019JC014941.

### What adjacency and thin cloud predict

Written on 2026-12-26 (Q&A/Analysis entry 4), from
`cloud_predict.py`, before any look at the spectrum of the Rrs change or
at the aerosol against cloud. **Prompt 7 tests against this table and
nothing else.** The known exception: ρ of P1 at 555 and 672 nm (+0.28,
+0.33) had been seen in prompt 3, but not the size of the change there.

Means of 16 cycles, with the range over the cycles. "Ratios" are ratios of
the means, with a 95 % range (cycles resampled).

| | adjacency (Δρ ∝ Rayleigh) | thin cloud (Δρ white) |
|---|---|---|
| **per Δρ(442) = 0.001** | | |
| change of Rrs(442), 10⁻⁵ sr⁻¹ | **+31** (+27 to +37) | **+7** (−4 to +33), near zero |
| the same, near / far cycles | +29 / +33 | +14 / 0 |
| change of Rrs(351) | +152 | +25 |
| change of Rrs(555), Rrs(672) | +6.4, +1.1 | +1.9, +1.2 |
| change of `angstrom` | **+0.04** (+0.01 to +0.07) | **−0.11** (−0.27 to +0.02) |
| change of `aot_865` | **0.000** (−0.000 to +0.001) | **+0.008** (+0.004 to +0.013) |
| **shape** | | |
| 555 / 442 nm | 0.21 (0.20 to 0.22) | 0.27 (0.07 to 0.37) |
| 672 / 442 nm | 0.03 (0.03 to 0.04) | 0.17 (0.04 to 0.51) |
| log-log slope, 400–500 nm | −6.7 | −5.6 |
| **aerosol per +100 × 10⁻⁵ sr⁻¹ at 442 nm** | | |
| `angstrom` | **+0.12** (+0.10 to +0.14) | **−1.5** (−4.2 to −0.9) |
| `aot_865` | **+0.001** (0.000 to +0.002) | **+0.11** (+0.06 to +0.38) |
| **Δρ(442) needed for +79 and +110 × 10⁻⁵ sr⁻¹** | 0.0025, 0.0035 | 0.011, 0.015 (not reached in 4 of 16 cycles) |

- **The aerosol tells them apart, not the spectrum of Rrs.**
- **The thin-cloud column is an extrapolation** of the near-infrared runs
  by a factor of about 4, and a small rest of two large terms. Trust its
  signs for the aerosol and "small at 442 nm". Do not trust its ratios.
- The adjacency column is inside the runs up to Δρ(442) ≈ 0.002.

**Added on 2026-12-27, before prompt 7: the `l2gen` runs with white light**
(K28, `cloud_white.py`). They replace the extrapolation. The table above is
left as it was written. For thin cloud use these numbers:

| thin cloud, per Δρ = 0.001 | extrapolated | `l2gen` |
|---|---|---|
| change of Rrs(442), 10⁻⁵ sr⁻¹ | +7 (−4 to +33) | **+9** (−3 to +34) |
| the same, near / far cycles | +14 / 0 | +16 / +3 |
| change of Rrs(351), Rrs(555), Rrs(672) | +25, +1.9, +1.2 | +28, +2.3, +0.7 |
| change of `angstrom` | −0.11 (−0.27 to +0.02) | **−0.10** (−0.28 to 0.00) |
| change of `aot_865` | +0.008 (+0.004 to +0.013) | **+0.008** (+0.004 to +0.013) |
| 555 / 442, 672 / 442 | 0.27, 0.17 | 0.26 (0.14 to 0.30), 0.08 (0.03 to 0.10) |
| log-log slope, 400–500 nm | −5.6 | −4.9 |
| per +100 × 10⁻⁵ sr⁻¹ at 442 nm: `angstrom`, `aot_865` | −1.5, +0.11 | −1.1 (−2.0 to −0.7), +0.09 (+0.05 to +0.20) |

The change is linear in Δρ up to 0.002. No sign changed.

**The spectrum of the clear-sky profile** (K30, added 2026-12-27, **written
after the profile was seen**). 16 `l2gen` runs, Δρ = 0.002 (λ/442)^−0.35,
medians of the boxes:

| | value |
|---|---|
| ΔRrs at 400, 413, 442, 490 nm (10⁻⁵ sr⁻¹) | +26.2, +22.2, +15.4, +8.8 |
| ΔRrs at 555, 620, 672 nm | +3.3, +1.5, +1.0 |
| 555/442 and 672/442 | 0.22 and 0.06 |
| `angstrom` | −0.086 |
| `aot_865` | +0.012 |

Halve the changes for Δρ(442) = 0.001. In the aerosol it acts like thin
cloud. In the shape of Rrs it lies between the two mechanisms.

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

4.  I have read your comments and answered your next round of questions.
Read those and then generate te prompts in the `Analysis` section below.
Use Fable.  Log your work.

### Analysis

Run on the CA workstation, `profx`. The prompts follow the three
Decisions sections of Context. New modules go in
`papers/bbp/Analysis/py/` and start with `cloud_`. Caches go under
`$PAB_DATA_DIR/scrutinize/clouds/`. Figures are named
`figs/fig_cloud_*.png`. Each module writes a text report next to its
cache, and every number quoted in the Q&A comes from that report.

**No `l2gen` runs** (K7). **Do not use R, Δbb or any Rrs** when a
sample or a cloud measure is defined. The two primary tests P1 and P2
are run once, as written. Anything found after looking at the data is
called exploratory.

1. The flag boxes of every matchup, and the cloud measures in km (K2 i,
   K3, K16, K19).

   - **Check the setup first** and say what is missing: the repository
     is up to date, the `ocean14` environment, `$PAB_DATA_DIR/v2/pab.db`,
     the cached table that `l2gen_samescan.load()` needs (2,730
     matchups), `atmcorr_aerosol_v2.1.csv`, and the folder
     `$PAB_DATA_DIR/scrutinize/f_estimates/` with `f_clouds.csv`,
     `f_table.csv` and the `f_nir` runs. If data are missing, stop and
     ask me to copy them.
   - **Write `cloud_flags.py`.** Reuse `f_table.read_box` and its
     remote session. For every matchup read, from the NASA L2 file, the
     `l2_flags` and the latitude and longitude in a box of ± 50 scans
     and ± 50 pixels around the fitted pixel. Keep the boxes in one
     cache file, so no later measure needs a new read.
   - **Run it in the background** with `nohup`, a log file and a status
     file with one line per matchup. A re-run skips what is done and
     tries the failures again. The `f` work needed 2 s per matchup.
   - **Distances in km** from the latitude and longitude of the box.
     Also store the pixel size along the scan and along the track at
     the fitted pixel.
   - **Measures,** all from the `CLDICE` bit:
     - the distance to the nearest `CLDICE` pixel, in km and in pixels,
       with a column that says when no cloud lies in the box;
     - the `CLDICE` fraction within 50 km (the measure of P1);
     - the `CLDICE` fraction in rings of 0–3, 3–5, 5–10, 10–15, 15–25
       and 25–50 km;
     - one weighted sum for adjacency: the mean over the pixels within
       25 km of exp(−d / 5 km) on cloud pixels and 0 elsewhere,
       divided by the mean of exp(−d / 5 km) over all those pixels.
       Give it also with scales of 2 and 10 km;
     - whether the nearest cloud lies along the scan or along the
       track, and whether it lies on the sun side of the pixel (from
       the solar azimuth).
   - **Also store** the fractions of `STRAYLIGHT`, `HILT` and of any
     bit of the standard mask in the same rings, and the granule cloud
     cover.
   - **Where the box is cut** by the swath edge or the end of the
     granule, say what part of each ring is missing, and leave a ring
     empty if more than a quarter is missing.
   - **Check** against `f_clouds.csv`: the `CLDICE` fraction of the
     whole 101 × 101 box must equal the old value for the 222 cycles.
   - **Write** `cloud_measures.csv`, one row per matchup.
   - **Report:** how many matchups were read and how many failed; the
     distribution of each measure; how many matchups have cloud within
     3, 5, 10 and 15 km; the smallest distance found, in km and in
     pixels, against the `STRAYLIGHT` window of 5 × 3 pixels; and each
     measure against `back`, θ_v and the pixel size. The last point
     matters: near-backscatter pixels are mid-swath and small, far
     pixels are at the edge and large, so the mask reaches further in
     km for the far group.
   - **Figure** `figs/fig_cloud_measures.png`: the histograms, and the
     distance to cloud against `back`.
   - **Do not** compare any measure with Rrs, R or Δbb here.
   - **Stop** and report.

   Use Opus 5.6. Log your work

2. The new pairs at nearly the same `back` (K5, K12).

   - **Write `cloud_pairs.py`.** Reuse `l2gen_humid.load()` and the
     functions of `f_pairs.py`.
   - **Limits:** two matchups of one float; `back` within 10°; Argo
     bbp(700) within 20 %; Argo mixed-layer chlorophyll within 25 %,
     with the rule of decision F16 for values below zero; at most 30
     days apart. No cycle of the 140 `f` pairs
     (`f_pairs.build`, `cycles_of`). One pair for each earlier cycle,
     with the later cycle closest in time. A later cycle may serve
     more than one pair; flag it.
   - **Do not use** R, Δbb, any Rrs or any cloud measure in the
     selection.
   - **Expected:** 199 pairs of 51 floats (the count on the laptop,
     Q&A/Prep entry 2). If the number differs, say why before going on.
   - **Count what each limit removes,** as `f_pairs.py` does.
   - **Add the 140 `f` pairs** to the same file with a column for the
     set: `new`, `real` or `control`.
   - **For each pair** store the difference, earlier minus later (for
     the `f` pairs near minus far, as before), of: Rrs at every band
     with its 1σ from the two Rrs uncertainties
     (`f_follow.py spectra` shows how); `aot_865` and `angstrom`; every
     cloud measure of prompt 1; Argo bbp(700) and chlorophyll; `back`,
     θ_s, θ_v and the pixel size.
   - **Write** `cloud_pairs.csv` and the spectra cache.
   - **Report:** the number of pairs, floats and distinct cycles; the
     pairs by group of mean `back` (< 20°, 20–40°, > 40°), by region
     and by days apart; how many pairs the largest floats hold; and the
     spread of the difference of the `CLDICE` fraction within 50 km.
     If that spread is small, P1 has little power: say so.
   - **Figure** `figs/fig_cloud_pairs.png`, in the layout of
     `fig_f_pairs.png`.
   - **Stop** and report.

   Use Opus 5.6. Log your work

3. The two primary tests, the controls, and the granule cloud cover
   (K1, K6, K11, K17).

   - **Write `cloud_tests.py`.** Reuse `fig_red_scan.binned_boot` and
     the float resampling of `f_follow.py`. Every range is a 95 % range
     from resampling whole floats.
   - **P1** (the `new` pairs): Spearman's ρ of the difference of
     Rrs(442) against the difference of the `CLDICE` fraction within
     50 km. The earlier result predicts ρ > 0, so the test is
     one-sided. Give ρ, its range, the p-value, and the slope in
     10⁻⁵ sr⁻¹ per unit of cloud fraction.
   - **P2** (single matchups): Spearman's ρ of Δbb = PACE − Argo
     bbp(700) against the distance to the nearest `CLDICE` pixel in km,
     in each of the three groups of `back` (< 20°, 20–40°, > 40°).
     Matchups with no cloud in the box take the largest rank. Give
     also the median Δbb of the nearest and of the farthest third, and
     their difference with its range.
   - **Correct the four p-values** (P1 and the three of P2) by Holm.
   - **State the size, not only the p-value.** Compare each effect with
     the scatter of one pair (about 110 × 10⁻⁵ sr⁻¹ at 442 nm) and with
     the near-backscatter Δbb of 5 × 10⁻⁴ m⁻¹.
   - **Controls** that should show nothing (K6):
     - pairs: the difference of Argo bbp(700) and of chlorophyll
       against the difference of the cloud fraction;
     - single matchups: Argo bbp(700) against the distance to cloud, in
       each group of `back`. If it is not flat, repeat P2 within bins
       of Argo bbp and say which result stands.
   - **The old pairs with the new measures** (not new data): the same
     ρ as P1 for the `real` and the `control` pairs, first with the
     fraction in the whole box, which must give back +0.21 and +0.46,
     then with the fraction within 50 km.
   - **Exploratory, and named so:**
     - P1 with each ring and with the weighted sum in place of the
       fraction within 50 km, and P2 with each of them in place of the
       distance. Give one table and correct for the number of tests;
     - R in bins of Argo bbp against the distance to cloud, next to
       Δbb (K11);
     - P1 at 555 and 672 nm.

     Do not fit or plot the spectrum of the Rrs change, and do not look
     at `aot_865` or `angstrom` against cloud. Those wait for prompt 7,
     after the predictions of prompt 4.
   - **The granule cloud cover** (count 2 of Q&A/Prep entry 2, done
     properly): Δbb and R against the granule cloud cover in the three
     groups of `back`, in bins of Argo bbp, with ranges. One figure,
     `figs/fig_cloud_granule.png`, and no more.
   - **Figures** `figs/fig_cloud_p1.png` (the pairs: Rrs difference
     against cloud difference, `new`, `real` and `control` in three
     panels) and `figs/fig_cloud_p2.png` (Δbb against the distance to
     cloud in the three groups, with binned medians).
   - **Say** for P1 and P2: holds, fails, or not decided, and why.
   - **Stop** and report.

   Use Opus 5.6. Log your work

4. What adjacency and thin cloud should do, computed before the tests
   that separate them (K20).

   - **Write `cloud_predict.py`.** Reuse `f_nir.py` (`read`, `base`,
     the `Response`) and `f_blue.py`. The inputs are the 336
     near-infrared runs and the budgets of the 16 cycles of the eight
     earlier pairs. Run no `l2gen`.
   - **Two added signals** at the top of the atmosphere, as a
     reflectance Δρ(λ):
     - **adjacency:** Δρ proportional to the Rayleigh optical depth
       (take it from the OCSSW Rayleigh tables or a standard formula,
       and say which), scaled to Δρ(442) = 0.001;
     - **thin cloud:** Δρ = 0.001 at every band.
   - **The direct term.** Convert Δρ to a radiance and then to Rrs
     units with the factors of each cycle's budget
     (X · tg_sol · brdf / (t_sen · Es)). Show the conversion and check
     it on one term of the budget.
   - **The aerosol step.** Express Δρ at 751–779 nm and at 865–870 nm
     as a percentage of Lt of each cycle. Apply the responses of the
     `short` and `long` runs to get the change of Rrs(λ), `angstrom`
     and `aot_865`. The responses are linear to ± 2 %; say how large
     Δρ can be before that limit is passed. Check that `short` plus
     `long` gives `all`.
   - **The net change** of Rrs(λ) is the direct term plus the aerosol
     step. Give it for each of the 16 cycles and as a mean, for the
     near and the far cycles apart, at 351, 400, 413, 442, 490, 555,
     620 and 672 nm.
   - **State the predictions** for each mechanism, per 0.001 of
     Δρ(442):
     - the sign and size of the change of Rrs(442);
     - the ratios of the change at 555 and 672 nm to that at 442 nm,
       and the log-log slope from 400 to 500 nm;
     - the sign and size of the change of `angstrom` and of `aot_865`;
     - the Δρ(442) needed for 79 and for 110 × 10⁻⁵ sr⁻¹ at 442 nm,
       against the 0.006–0.019 of Marshak et al. (2008).
   - **Say whether the two mechanisms can be told apart** by the
     spectrum, by `angstrom`, by both or by neither, given the spread
     over the 16 cycles.
   - **Compare** with what Feng and Hu (2016) saw for MODIS-Aqua
     (Context): Rrs(443) up, Rrs(547) and Rrs(667) down, `aot` up,
     `angstrom` down. Which signal gives that pattern? MODIS is another
     sensor with two aerosol bands, so this is a sanity check only.
   - **Limits to state:** the responses rest on eight pairs picked by
     hand; the aerosol models change in steps; a real cloud signal is
     neither exactly Rayleigh nor exactly white.
   - **Figure** `figs/fig_cloud_predict.png`: the two Δρ(λ), the direct
     term, the aerosol step and the net change for each mechanism.
   - **Write the predictions into Context** as a new section "What
     adjacency and thin cloud predict", with one table. Prompt 7 tests
     against that table and nothing else.
   - **Stop** and report.

   Use Opus 5.6. Log your work

5. Test of the remote L1B read (K18).

   - **Write `cloud_l1b.py`.** Find the L1B granule of a matchup with
     `pab.pace.l1b.l1b_source_for_aop`.
   - **The layout** (one file on the laptop, Q&A/Prep entry 3):
     `rhot_blue`, `rhot_red` and `rhot_SWIR` are stored in pieces of
     40 bands × 16 scans × 1,272 pixels (SWIR: 9 bands). Check that on
     `profx` and for a file of another date.
   - **What to read,** for 101 scans centred on the fitted pixel and
     the full swath width: `rhot` at the bands nearest 442, 555, 670,
     865, 1250, 1378 and 1620 nm, with their quality flags; and
     latitude, longitude and the four angles from `geolocation_data`.
     Say which stored bands you took.
   - **Check the grid.** The scan and pixel of the L2 file must be
     those of the L1B file. Verify it with the latitude and longitude
     of the fitted pixel.
   - **Test** on the cycles whose L1B file is on disk on `profx`. If
     none is, download three (`l2gen_run.py download`). The remote read
     must give exactly the arrays read from the file.
   - **Measure** the bytes transferred and the time for each cycle.
   - **Pass** if the arrays agree and one cycle costs less than 200 MB
     and less than 2 minutes. Then give the cost for the 222 cycles of
     the `f` pairs, for the cycles of the `new` pairs, and for all
     2,730 matchups.
   - **If it fails,** say why, and propose the download-and-delete
     driver on the pattern of `f_batch.py`. Do not start it.
   - **Stop** and report.

   Use Opus 5.6. Log your work

6. The L1B measures (K2 ii and iii, K13).

   - **Cycles:** the 222 cycles of the `f` pairs first. Then the
     cycles of the `new` pairs, if prompt 5 passed and their cost is
     below 50 GB. The `new` pairs are the only ones that are new data,
     so the tests of prompt 7 need them.
   - **Run in the background** with `nohup`, a log and a status file. A
     re-run skips what is done. Keep the boxes in a cache, one file
     per cycle.
   - **The clear level.** For each band, the median `rhot` of the
     pixels that carry no bit of the standard mask and lie 15–50 km
     from the fitted pixel and more than 15 km from any `CLDICE`
     pixel. Say how many pixels it rests on. Leave it empty below 50
     pixels.
   - **Measures at the pixel** (thin cloud):
     - `rhot`(1378): high thin cirrus. It also depends on the water
       vapour above the cloud; store the MERRA-2 column water vapour if
       it is at hand, and say so if it is not;
     - the excess of `rhot` at 865, 1250 and 1620 nm over the clear
       level: low thin or sub-pixel cloud;
     - the standard deviation of `rhot`(865) in the 5 × 5 box, and its
       ratio to the clear level.
   - **Measures around the pixel** (adjacency):
     - the weighted sum of prompt 1 with each cloud pixel weighted by
       its `rhot`(865) minus the clear level, for scales of 2, 5 and
       10 km;
     - the mean `rhot`(865) of the `CLDICE` pixels in each ring of
       prompt 1.
   - **The clear-sky profile:** for every unmasked pixel of the box,
     `rhot` minus the clear level at 442, 555, 670 and 865 nm against
     its distance to the nearest `CLDICE` pixel, in bins of 0–3, 3–5,
     5–10, 10–15 and 15–25 km. Store the binned medians for each
     cycle. This is the method of Feng and Hu (2016) at the top of the
     atmosphere. Prompt 7 stacks it.
   - **Write** `cloud_l1b_measures.csv`, and add the differences to
     `cloud_pairs.csv`.
   - **Report:** how many cycles were read and how many failed; the
     distribution of each measure; how the pixel measures and the
     surrounding measures correlate with each other and with the
     `CLDICE` measures of prompt 1. If the two families are strongly
     correlated, say that prompt 7 cannot separate them by the measure
     alone.
   - **Do not** compare any measure with Rrs, R or Δbb here.
   - **Stop** and report.

   Use Opus 5.6. Log your work

7. Adjacency against thin cloud: the four tests (K4, K14, and the
   revised table of Q&A/Prep entry 3).

   - **Write `cloud_mechanism.py`.** Test against the table "What
     adjacency and thin cloud predict" that prompt 4 wrote into
     Context. Every result on the `new` pairs is new data. Every
     result on the `real` and `control` pairs is not, and is given
     apart.
   - **Test 1, which measure the change follows.**
     - pairs: the difference of Rrs(442) against the difference of each
       pixel measure and of each surrounding measure of prompt 6, one
       at a time, and then both families together (partial
       correlations, or a rank regression);
     - single matchups (all 2,730, `CLDICE` measures only): Δbb
       against the rings, in the three groups of `back`. Adjacency
       predicts a signal in the rings out to about 15 km. Thin cloud at
       the pixel predicts none beyond the nearest ring.
   - **Test 2, the retrieved aerosol.** `angstrom` and `aot_865`
     against the cloud measures: for the pairs as differences, and for
     all 2,730 matchups against the distance to cloud and the rings, in
     the three groups of `back`
     (`atmcorr_aerosol_v2.1.csv`). Adjacency predicts a higher
     `angstrom` near cloud, thin cloud a lower one. Feng and Hu (2016)
     found it lower for MODIS and SeaWiFS.
   - **Test 3, the spectrum of the Rrs change.** For the pairs, the
     slope of the Rrs difference on the difference of the best cloud
     measure, at every gas-free band from 400 to 672 nm
     (`fig_offset.gas_free`). Fit the two predicted shapes of prompt 4
     with the full covariance of the bands, as `f_blue.py` does, and
     give the amplitude and the p-value of each.
   - **Test 4, the distance.** Stack the clear-sky profiles of prompt
     6 over the cycles: the excess of `rhot` at 442, 555, 670 and
     865 nm against the distance to cloud, with ranges. Give its size
     at 3–5 km, where the mask ends, its spectrum (Rayleigh, white or
     between), and the distance at which it is gone. Give it apart for
     mid-swath and edge pixels, and for the sun side and the other
     side. Convert the excess at 442 nm to Rrs units with the factor
     of prompt 4, and compare it with the slope of P1.
   - **Three checks:**
     - the near-backscatter offset under a cut on cloud (K1 c): the
       median `f` of the 99 real pairs, and the near-minus-far Δbb of
       single matchups, for the clearest third of each cloud measure.
       It should stay;
     - the eight earlier pairs: the cloud measures of 3902641/33–32
       against 44–43 (open point 2 of
       `atmospheric_corrections_report.md`);
     - the excess scatter: the spread of `f` of the real and of the
       control pairs before and after a regression on the best cloud
       measure, against the 1.11 % expected from the Rrs uncertainties
       (`f_estimates_report.md` §5).
   - **One table of verdicts:** for each test, what adjacency
     predicts, what thin cloud predicts, what was found, on which
     sample, and whether it is new data.
   - **Figures** `figs/fig_cloud_mech_measure.png`,
     `fig_cloud_mech_aerosol.png`, `fig_cloud_mech_spectrum.png` and
     `fig_cloud_mech_profile.png`.
   - **Say** which holds: adjacency, thin cloud, both, neither, or not
     decided. Say what a cut on cloud for the Matchup Sample would be
     (which measure, which limit), how many of the 2,730 matchups it
     keeps in each group of `back`, and what it does to the median R
     and Δbb. Do not apply it.
   - **Stop** and report.

   Use Opus 5.6. Log your work

8. L1B panels of 24 cycles (K8).

   - **Pairs:** 6990686/24–20 (`f` = +9.9 %), the control 1902370/1–17
     (−7.9 %), 3902641/33–32 and 44–43; and, among the `new` pairs, the
     four with the largest and the four with the smallest absolute
     difference of the `CLDICE` fraction within 50 km. Choose the last
     eight by the cloud measure alone.
   - **Reuse `papers/bbp/py/l1b_gallery.py`** (`load_panel`,
     `draw_panel`) and the boxes of prompt 6. Read a box remotely where
     one is missing.
   - **One row for each pair, both cycles side by side,** with for each
     cycle:
     - `rhot`(865) in a box of 100 km, on the scale of the earlier
       galleries, with the fitted pixel, circles of 5, 15 and 50 km,
       and the outline of the `CLDICE` and `STRAYLIGHT` pixels;
     - the same box in `rhot`(1378);
     - a title with the float, the cycle, the date, `back`, the
       distance to cloud, the fraction within 50 km, and Rrs(442).
   - **Write** `figs/fig_cloud_panels_1.png` to `_3.png`, four pairs on
     a page.
   - **Say,** pair by pair, whether `CLDICE` sees what the eye sees:
     thin cloud or haze that the flag misses, glint taken for cloud,
     dust. Say whether the cycle with the higher Rrs(442) is the one
     that looks cloudier.
   - **Stop** and report.

   Use Opus 5.6. Log your work

9. Write the report, `papers/bbp/Analysis/clouds_report.md` (K10).

   - Follow the layout and style of `f_estimates_report.md`: a summary
     with what was measured, what was excluded, what is only suggested
     and what is not established; then the sections; then Files.
   - **Sections:** the question and the terms; what the literature
     says (from Context); the cloud measures and their dependence on
     the geometry (prompt 1); the pairs (prompt 2); the primary tests
     and the controls (prompt 3); the granule cloud cover; the
     predictions (prompt 4); the L1B data and measures (prompts 5 and
     6); adjacency against thin cloud (prompt 7); the panels (prompt
     8); what is still open.
   - **Keep new data and old data apart** in every table: the `new`
     pairs against the 140 `f` pairs. Keep the primary tests and the
     exploratory ones apart.
   - Give every figure of prompts 1–8 with a caption that says what to
     look at.
   - **State what this changes** in `f_estimates_report.md` (§6 the
     cloud lead, §10 open points 5 and 6) and in
     `atmospheric_corrections_report.md` (§6 reading 2, §14 "Thin
     cloud and adjacency", §15 open point 2). Do not edit those
     reports; list the changes for me.
   - **End with the options for the paper** (K9): a cut on cloud for
     the Matchup Sample, with its cost in matchups, or a statement
     that it was tested. Give both and recommend one.

   Use Fable. Log your work

### Deferred

- **Stray light in the instrument, cloud shadow and humid aerosol near
  cloud** (K4). Prompt 1 stores the side of the nearest cloud, so
  shadow and the scan direction can be taken up without a new read.
- **The L1B measures for every matchup** (K2), if prompts 6 and 7 show
  that the `CLDICE` measures are not enough.
- **An `l2gen` budget of cycles with cloud close by** (K7), to see
  whether cloud light ends in La or in Rrs.
- **NASA's L2 cloud mask product** (K2 iv). Not checked.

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
  - Fable writes the prompts and Opus 5.6 runs them, as in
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

#### 3. Answers read; the literature check; follow-up questions (2026-12-26)

I read the answers to K11–K17 and recorded them in "Decisions
(Q&A/Prep entry 2)". K15 has no answer yet; it is asked again as K18
with what I found since. As agreed in K14, I checked the literature on
adjacency and wrote the section "What is known about cloud near a clear
pixel" into Context. No prompts are written.

**What the check changes.**

- **K4 was right on the spectrum and on the aerosol.** The added light
  is Rayleigh-scattered cloud light, steep in the blue, and it does not
  grow with the aerosol (Marshak et al. 2008).
- **K14 was wrong on one row.** I wrote that adjacency leaves `aot_865`
  and `angstrom` unchanged. It does not: it raises the apparent
  Ångström exponent. Thin cloud lowers it. So the two mechanisms
  predict **opposite signs** of `angstrom`, which is a better test than
  the one I gave.
- **The size is not negligible.** Over land, next to dense cumulus, the
  added reflectance at 0.47 µm is 0.006–0.019. In Rrs units 0.002–0.003
  would equal the mean near-backscatter offset or the scatter of one
  pair. The size over the ocean, at our distances, is not known.
- **The range is short.** About 3 km in the model scenes and up to
  about 15 km in MODIS data. The `STRAYLIGHT` window of OCI is only
  5 × 3 pixels, so unflagged pixels at 2–4 km from cloud exist.
- **The net effect on Rrs is not in the literature.** The aerosol step
  reads the added near-infrared light as a bluer aerosol and removes
  more in the visible. The sign of what is left must be computed.
- **A coincidence to keep in mind, and not to build on.** Near
  backscatter the retrieved `angstrom` is higher by 0.19, and the mean
  offset has the shape of an error in the aerosol slope
  (`f_estimates_report.md` §7, §8). Adjacency makes both. But nothing
  in it depends on `back`, and adjusting for cloud did not move the
  median `f`.

**The table of K14, revised.**

| test | adjacency predicts | thin cloud at the pixel predicts |
|---|---|---|
| which measure the change follows | cloud within about 15 km, weighted by its brightness and its distance | the pixel itself: 1378 nm, the 865 nm excess, the scatter in the 5 × 5 box |
| the retrieved aerosol | `angstrom` higher; `aot_865` slightly higher | `angstrom` lower; `aot_865` higher |
| spectrum of the Rrs change | the direct term is steep (0.11 at 765 nm against 442 nm); the net change after the aerosol step is to be computed (K20) | what the aerosol step leaves of a white signal; also to be computed |
| distance | falls within about 15 km | none beyond the pixel |

**What I read and what I did not.** Marshak et al. (2008) and Hu et al.
(2019) in full. Várnai and Marshak (2009), Wen et al. (2008) and Feng
and Hu (2016) as abstracts only; the full texts could not be fetched.
Feng and Hu (2016) is the one paper on ocean colour, and its numbers
for Rrs against the distance to cloud are what we most need.

**The layout of the L1B file** (read from a file on the laptop,
`3902641_33`):

- `rhot_blue` (119 bands), `rhot_red` (163) and `rhot_SWIR` (9) are
  stored in pieces of 40 bands × 16 scans × the full 1,272 pixels
  (SWIR: all 9 bands).
- A piece is about 2 MB (SWIR: 0.5 MB). A box of 101 scans touches 7
  or 8 of them.
- So six bands cost about 60 MB per cycle against 1,800 MB for the
  file, if the bands fall in four pieces. That is an estimate from the
  stored sizes. No remote read was tried.
- The full swath width comes with every piece at no extra cost.
- The SWIR group has 9 channels: 940, 1038, 1250, 1249, 1378, 1620,
  1618, 2131 and 2258 nm. The bands near 1250 and 1620 nm are stored
  twice.

**Questions.**

- K18. **The L1B data (K15 again).** With the layout above a remote
  read looks cheap: about 13 GB for the 222 cycles, and about 160 GB
  for all 2,730 matchups. I would:
  - test the remote read on the cycles whose files are on disk, against
    those files;
  - read 442, 555, 670, 865, 1250, 1378 and 1620 nm, for 101 scans and
    the full swath width;
  - fall back to download-and-delete if the remote read fails.

  Agreed? And are those the bands you want?
>A. Agreed, and yes those bands are fine
- K19. **Rings in place of radii.** The literature puts adjacency
  within about 15 km, and the mask ends at 2–4 km. The radii of K3 (5,
  10, 25, 50 km) are too coarse near the pixel. I would use the
  `CLDICE` fraction in rings of 0–3, 3–5, 5–10, 10–15, 15–25 and
  25–50 km, and one weighted sum over them for adjacency. P1 keeps the
  fraction within 50 km, as named. Agreed?
>A.  Agreed
- K20. **Compute what adjacency should do to Rrs, before the tests.**
  The 336 near-infrared runs of `f_estimates_report.md` §8 give the
  response of Rrs to added light at 751–779 nm and at 865–870 nm, and
  it is linear. With the direct term added, they give the net change
  of Rrs(λ) and of `angstrom` for a Rayleigh-shaped Δρ of a given size,
  with no new `l2gen` run. The same for a white Δρ (thin cloud). Then
  the two spectra are stated before the data are seen. I would make
  this an early prompt. Agreed?
>A.  Sure, that is fine
- K21. **Feng and Hu (2016).** I could not read the full text. If you
  have the PDF, tell me where it is and I will read it before writing
  the prompts. If not, I go on without it.
>A. I have put a copy of the PDF in `context/feng2016.pdf`
- K22. **The order of the prompts.** No prompts yet, only the plan:
  1. the flag boxes of all 2,730 matchups, and the cloud measures in km;
  2. the new pairs at the same `back`;
  3. the primary tests P1 and P2, and the figure of the granule cloud
     cover;
  4. the predicted spectra of adjacency and of thin cloud (K20);
  5. the test of the remote L1B read;
  6. the L1B measures of the 222 cycles;
  7. adjacency against thin cloud: the four tests of the table;
  8. the L1B panels of 24 cycles;
  9. the report.

  Is this the order you want, and is anything missing?
>A.  That looks fine

#### 4. Prompts written (2026-12-26)

I read the answers to K18–K22, recorded them in "Decisions (Q&A/Prep
entry 3)", read Feng and Hu (2016) in full, and wrote nine prompts
under "Prompts/Analysis". Nothing was run.

**What Feng and Hu (2016) add.** The section of Context is rewritten.

- **Near cloud the Ångström exponent falls and the optical thickness
  rises,** for MODIS and for SeaWiFS. That is the sign of white light.
  It is the opposite of the bluing that Marshak et al. (2008) predict
  for adjacency.
- **The mean effect on blue Rrs is small:** +3.5 % at 443 nm for
  MODIS-Aqua near the cloud edge, about 25 × 10⁻⁵ sr⁻¹ here. Green and
  red Rrs fall.
- **The scatter is far larger than the mean** (17 % at 443 nm). So
  cloud can add scatter between pairs with almost no mean effect. That
  is what `f_estimates_report.md` §6 saw.
- **The effect is gone by 20 pixels,** and mostly by 6.
- **The paper cannot tell the atmosphere from the instrument.** We
  cannot either, from Rrs alone. The clear-sky profile of prompt 6
  uses its method on the OCI reflectances, and its spectrum is our
  best handle.
- **Its method uses single cloud patches.** Our matchups sit among
  several, where the paper expects more and measured nothing.

**The prompts.**

| | prompt | new data downloaded | model |
|---|---|---|---|
| 1 | flag boxes of 2,730 matchups; cloud measures in km | L2 flags, remote, about 1.5 h | Opus 5.6 |
| 2 | the `new` pairs at the same `back`; the 140 `f` pairs added | none | Opus 5.6 |
| 3 | P1, P2, the controls, the granule cloud cover | none | Opus 5.6 |
| 4 | what adjacency and thin cloud predict, from the `f_nir` runs | none | Opus 5.6 |
| 5 | test of the remote L1B read | at most three L1B files | Opus 5.6 |
| 6 | L1B measures and the clear-sky profile | about 60 MB per cycle, by estimate | Opus 5.6 |
| 7 | adjacency against thin cloud: four tests, three checks | none | Opus 5.6 |
| 8 | L1B panels of 24 cycles | boxes of a few cycles | Opus 5.6 |
| 9 | the report | none | Fable |

**Choices I made in writing them.** Say so if you disagree.

- **Prompt 3 holds back two things** that K22 would have allowed
  there: the spectrum of the Rrs change, and the retrieved aerosol
  against cloud. They are the tests that separate the mechanisms, so
  they wait for prompt 7, after the predictions of prompt 4 are
  written down.
- **Prompt 6 goes beyond K2.** You agreed to the L1B measures for the
  222 cycles of the `f` pairs. I added the cycles of the `new` pairs,
  under a limit of 50 GB, because only those pairs are new data. With
  the 222 cycles alone, every mechanism test would rest on the pairs
  that gave the lead.
- **The clear-sky profile** (prompts 6 and 7) is new. It measures the
  excess reflectance of clear pixels against their distance to cloud,
  at four bands, directly in the L1B boxes. It gives the size, the
  range and the spectrum of the near-cloud light for OCI over the
  ocean, with no Argo and no Rrs.
- **The weighted sum for adjacency** uses exp(−d / 5 km), with 2 and
  10 km as alternates. The scale is my choice, from the 3–15 km of the
  literature.
- **Three checks in prompt 7** come from K1 (c) and from the open
  points of the two reports: the offset under a cut on cloud, the pair
  33–32 against 44–43, and the excess scatter.
- **A caution for P2.** The mask reaches a fixed number of pixels, and
  a pixel is 1 km mid-swath and 4–5 km at the edge. So the distance to
  cloud in km depends on the scan position, and with it on `back`. P2
  is run within groups of `back` for that reason, and prompt 1 reports
  the dependence.
- **Power.** P1 can only succeed if the cloud difference varies enough
  among 199 pairs. Prompt 2 reports its spread before the test is run.

**One question.**

- K23. **The clear-sky profile needs a clear level.** Prompt 6 takes
  it from unmasked pixels 15–50 km from the fitted pixel and more than
  15 km from any cloud. In a cloudy scene there may be none, and the
  cycle then drops out of the profile and of the 865 nm excess. Those
  are the cycles where cloud matters most. The other choice is a clear
  level from a model (Rayleigh plus the retrieved aerosol), which
  brings `l2gen` back. I kept the first and ask prompt 6 to report how
  many cycles drop out. Is that right?
>A. Yes, that is fine.

### Analysis

#### 1. The flag boxes and the cloud measures (2026-12-26)

Prompt 1 is done. K23 is answered (keep the clear level from the scene);
K18–K22 were answered before. Code:
`papers/bbp/Analysis/py/cloud_flags.py`. In
`$PAB_DATA_DIR/scrutinize/clouds/`: `cloud_boxes.h5` (the boxes, 97 MB),
`cloud_measures.csv` (one row per matchup), `cloud_flags_report.txt` (every
number below, unless stated), `cloud_flags_status.csv` and
`cloud_flags.log`. Figure: `figs/fig_cloud_measures.png`. No measure was
compared with Rrs, R or Δbb.

**Setup.** Nothing is missing on `profx`: `ocean14`, `pab.db`, the table
of 2,730 matchups, `atmcorr_aerosol_v2.1.csv`, `f_clouds.csv`,
`f_table.csv` and the 336 `f_nir` runs.

**The read.** All 2,730 matchups were read, none failed. It used 10
processes, not one, and took 18 minutes.

**Checks.**

- The `CLDICE` fraction of the whole box equals the old value for all 227
  matchups of `f_clouds.csv` (the 222 cycles, and those of the pairs
  picked by hand). The old read left out scan 1710, which some granules
  have. It is left out in this check only (3 boxes).
- The flags of the fitted pixel equal those of the aerosol cache for all
  2,730. None has a bit of the standard mask.
- θ_s computed from the scan time and the position agrees with the table
  within 0.013°, so the solar azimuth can be trusted.

**The distribution of the measures.**

| measure | median | 16–84 % | zero |
|---|---|---|---|
| distance to the nearest `CLDICE` pixel (km; 2,631 with cloud in the box) | 8.2 | 3.3–33.8 | – |
| the same in pixels | 5.8 | 2.2–23.9 | – |
| `CLDICE` fraction within 50 km (P1) | 0.169 | 0.004–0.484 | 326 |
| ring 0–3 km | 0 | 0–0 | 2,333 |
| ring 3–5 km | 0 | 0–0.154 | 1,785 |
| ring 5–10 km | 0.010 | 0–0.277 | 1,288 |
| ring 10–15 km | 0.044 | 0–0.359 | 1,050 |
| ring 15–25 km | 0.103 | 0–0.436 | 701 |
| ring 25–50 km | 0.188 | 0.004–0.516 | 324 |
| weighted sum, 5 km | 0.038 | 0–0.249 | 700 |

99 matchups have no cloud in the box.

**Cloud close to the matchup is common.**

| cloud within | all | `back` < 20° | 20–40° | > 40° |
|---|---|---|---|---|
| 3 km | 385 (14 %) | 19 % | 14 % | 11 % |
| 5 km | 962 (35 %) | 40 % | 37 % | 31 % |
| 10 km | 1,451 (53 %) | 57 % | 55 % | 49 % |
| 15 km | 1,698 (62 %) | 65 % | 64 % | 59 % |

So 62 % of the sample lies within the 15 km where adjacency was seen in
MODIS data.

**The mask.**

- No cloud pixel lies inside the `STRAYLIGHT` window of 5 × 3 pixels, as
  expected. The nearest cloud of 785 matchups (30 % of those with cloud)
  lies just outside it.
- The smallest distance is 2.35 km: 2 scans along the track, on the same
  pixel. The most common offsets are all 2 scans away.
- **The smallest distance is the same in every group of `back`,** 2.35 to
  2.40 km. The mask reaches further in km toward the swath edge only
  along the scan. Along the track it ends at 2 scans, 2.4 km, everywhere.
  The caution of Q&A/Prep entry 4 is therefore half right.

**The measures against the geometry** (Spearman's ρ, descriptive).

- The step along the scan is 1.23, 1.43 and 1.99 km in the three groups
  (medians).
- Against `back` the measures hardly change: +0.09 for the distance in
  km, 0.00 for the fraction within 50 km.
- Against θ_v, or the pixel size, they change more: +0.20 for the
  distance in km, −0.19 and −0.21 for the rings 0–3 and 3–5 km.
- **Groups of `back` do not remove this.** Within 20–40° and > 40° the
  distance in km still has ρ = +0.24 and +0.21 with the pixel size.
  Within < 20° it has −0.02. This matters for P2.

**Direction.** The nearest cloud lies along the scan for 43 % and on the
sun side for 50 %.

**Three things to know when using the file.**

- **Cut discs.** 47 matchups miss more than a quarter of the 50 km disc
  (12, 15 and 20 in the three groups). Their rings are empty where the
  25 % rule applies. The fraction within 50 km is kept, with the missing
  part in `miss_50`. The missing part is counted on the pixel grid of the
  fitted pixel continued past the edge, so it is approximate there.
- **Change of tilt.** For 60 matchups (`tilt_slew`), at latitudes 27° S
  to 32° N, OCI was changing its tilt. The scans lie up to 5 km apart and
  not 1.2 km. Cloud between them is not seen, so the distance to cloud is
  an upper limit.
- **Censored distances.** For 166 matchups the nearest cloud lies farther
  than the nearest unread pixel (`d_censored`), so a closer one may
  exist.

**Choices I made.**

- Fractions are of pixels, not of area.
- A ring that holds only the fitted pixel is left empty: 5 matchups, ring
  0–3 km (counted from the CSV).
- The ring 0–3 km is nearly empty by construction, since the mask ends at
  2.4 km. It carries little information.
- The measures are not independent. The fraction within 50 km has
  ρ = 1.00 with the ring 25–50 km, 0.88 with the weighted sum and −0.78
  with the distance. **P1 mostly measures cloud beyond 25 km,** where
  adjacency should be weak. The weighted sum is the better measure for
  adjacency, as an exploratory test.

**Questions,** to settle before P1 and P2 are run (prompt 3).

- K24. **P2 and the 99 matchups with no cloud in the box.** They have no
  distance. I would keep them and rank them all as the farthest. Agreed?
>A.  Ok
- K25. **Cut discs and changes of tilt.** I would run P1 and P2 on every
  matchup, as written, and repeat both without the 47 cut discs and the
  60 changes of tilt as a check. Or should those be left out from the
  start?
>A. Do not leave them out
- K26. **P2 and the pixel size.** The distance to cloud follows the pixel
  size within two of the three groups. I would run P2 as named, and give
  next to it the partial correlation with the pixel size held fixed,
  labelled exploratory. Agreed?
>A. Yes, that's fine

#### 2. The new pairs (2026-12-26)

I read the answers to K24–K26 and recorded them in "Decisions
(Q&A/Analysis entry 1)". Prompt 2 is done. Code:
`papers/bbp/Analysis/py/cloud_pairs.py`. In
`$PAB_DATA_DIR/scrutinize/clouds/`: `cloud_pairs.csv` (339 pairs),
`cloud_pairs_spectra.npz` (the Rrs differences and their 1σ at every
band) and `cloud_pairs_report.txt` (every number below). Figure:
`figs/fig_cloud_pairs.png`. The Rrs differences are stored. They were not
compared with cloud, and no summary of them was printed.

**The count is the expected one:** 199 new pairs of 51 floats, with 27,
141 and 31 pairs at a mean `back` of < 20°, 20–40° and > 40°. They hold
322 distinct cycles, none of them in the 140 `f` pairs.

**What each limit removes.**

| limit, in sequence | combinations left | earlier cycles left | earlier cycles if only this limit is dropped |
|---|---|---|---|
| same float, no `f` cycle | 16,191 | 1,931 | – |
| `back` within 10° | 5,839 | 1,399 | 392 |
| bbp within 20 % | 2,285 | 885 | 264 |
| chlorophyll within 25 % | 779 | 453 | 331 |
| at most 30 days | 274 | 199 | 453 |

**Check on the `f` pairs.** The 140 pairs are those of `f_table.csv`. Their
offsets equal `f_spectra.npz` exactly, and σ(442) agrees.

**The three sets.**

| | new | real | control |
|---|---|---|---|
| pairs, floats | 199, 51 | 99, 33 | 41, 23 |
| days apart, median | 10 | 10 | 17 |
| pairs of the largest float | 21 | 11 | 4 |
| share of the 5 largest floats | 39 % | 43 % | 41 % |
| pairs that share a later cycle | 31 | 48 | 0 |
| pairs in a chain (a cycle later in one pair, earlier in another) | 108 | 0 | 18 |

- **Regions of the new pairs:** Mediterranean 125 (West 50, Ionian and
  Levant 41, Adriatic 18, Tyrrhenian 16), Pacific 42 (14 of them
  equatorial), Atlantic 15, Baltic 12, Indian Ocean 5. So 63 % are
  Mediterranean, as in the `f` pairs.
- **Days apart, new pairs:** 76 within 7 days, 40 at 7–14, 53 at 14–21
  and 30 at 21–30.
- **The largest floats** are 2903797 (21 pairs), 6990686 (19), 1902347
  (14), 1902605 and 4903847 (12 each). 24 floats have one pair.

**The spread of the cloud difference is not small.** The difference of the
`CLDICE` fraction within 50 km, new pairs:

- Median 0.000; 16–84 % from −0.19 to +0.19; standard deviation 0.23. The
  real pairs have 0.20 and the control pairs 0.21.
- 52 % of the pairs differ by more than 0.1 and 30 % by more than 0.2.
- Two unrelated matchups would differ with 0.32. So the cloud of two
  cycles of one float is only weakly alike.

**Power of P1.** The lead of `f_estimates_report.md` §6 was ρ = +0.29. The
smallest ρ found with 80 % power in a two-sided 5 % test:

| assumption | effective number | smallest ρ |
|---|---|---|
| every pair independent | 199 | 0.20 |
| pairs that share a cycle allowed for | 163 | 0.22 |
| one independent value per float | 51 | 0.38 |

- The cloud difference is almost uncorrelated between the pairs of one
  float (intraclass correlation +0.05). So the second row is the
  realistic one.
- **P1 can find an effect as large as the old lead, but not one of half
  that size.** Leads found after the fact tend to be too large. If P1
  finds nothing, the statement is a limit on ρ and not "no effect".
- Within one group of `back` only 20–40° (141 pairs) has much power.

**Two things to know before prompt 3.**

- **The same `back` is not the same view.** θ_v differs by −15° to +20°
  (16–84 %) within a new pair, since a pair can lie on two sides of the
  swath. The cloud difference has ρ = −0.10 with the difference of θ_v and
  of the pixel size, and −0.01 with that of `back`. The risk for P1 is
  small. I would give the partial ρ with the pixel size next to P1 too, as
  in K26, labelled exploratory.
- **28 new pairs have a side with no cloud in the box.** Their difference
  of the distance to cloud is empty. P1 does not use it. For the
  exploratory tests I would rank such a side as the farthest, as in K24.

No new questions. Say so if you disagree with these two.

#### 3. P1, P2, the controls and the granule cloud cover (2026-12-26)

Entry 2 left no question open, and you did not object to its two choices.
Prompt 3 is done. Code: `papers/bbp/Analysis/py/cloud_tests.py`. In
`$PAB_DATA_DIR/scrutinize/clouds/`: `cloud_tests_report.txt` (every number
below) and `cloud_tests.csv`. Figures: `figs/fig_cloud_p1.png`,
`fig_cloud_p2.png`, `fig_cloud_granule.png`.

**The answer.** Rrs(442) and PACE − Argo bbp(700) are both higher when
cloud is near. **P1 holds. P2 holds for `back` 20–40° and > 40°, and is
not decided for < 20°.** These are associations. They do not say how cloud
does it.

**Fixed before the run** (in the module doc). Ranges are 95 % over whole
floats. The p-value uses the spread of ρ over the same resamples. *Fails*
needs a range that rules out ρ = +0.29 (P1), or a difference of 1 × 10⁻⁴
m⁻¹ between the nearest and the farthest third (P2). On made-up data with
51 floats the test gives 4 % false positives at a level of 5 %.

**The primary tests.**

| test | n (floats) | ρ (95 %) | p after Holm | verdict |
|---|---|---|---|---|
| P1 (one-sided) | 199 (51) | +0.28 (+0.10 to +0.46) | 0.002 | **holds** |
| P2, `back` < 20° | 590 (267) | −0.04 (−0.14 to +0.04) | 0.4 | **not decided** |
| P2, 20–40° | 1,112 (406) | −0.31 (−0.37 to −0.25) | 10⁻²³ | **holds** |
| P2, > 40° | 1,028 (408) | −0.33 (−0.39 to −0.27) | 10⁻²⁵ | **holds** |

**The size, P1.**

- The slope is +167 (+69 to +267) × 10⁻⁵ sr⁻¹ per unit of cloud fraction.
- A typical cloud difference (one standard deviation, 0.23) moves Rrs(442)
  by +39 (+16 to +62) × 10⁻⁵ sr⁻¹, a third of the scatter of one pair
  (110).
- Cloud explains 10 % of the variance of the pair differences. **Most of
  the scatter of the pairs is not explained by this measure.**

**The size, P2.** Median Δbb in 10⁻⁴ m⁻¹:

| `back` | nearest third | farthest third | difference (95 %) |
|---|---|---|---|
| < 20° | +5.9 (< 4.0 km) | +4.6 (> 17 km) | +1.3 (−0.2 to +2.8) |
| 20–40° | +5.1 (< 4.6 km) | +0.7 (> 17 km) | +4.4 (+3.6 to +5.4) |
| > 40° | +2.8 (< 5.6 km) | −1.0 (> 20 km) | +3.8 (+2.9 to +5.4) |

- **Away from backscatter the difference is nearly as large as the
  near-backscatter Δbb of 5 × 10⁻⁴ m⁻¹.** It is a shift of medians. The
  scatter around them is large.
- **Cloud does not explain the near-backscatter offset.** Far from cloud
  Δbb is still +4.6 at `back` < 20°, against +0.7 and −1.0 in the other
  two groups.
- Δbb falls over the first 20 km or so and is flat beyond
  (`fig_cloud_p2.png`; by eye).

**The controls.**

- **Pairs: flat.** Against the cloud difference, Argo bbp has ρ = −0.07
  (−0.20 to +0.08) and chlorophyll −0.03 (−0.18 to +0.13).
- **Single matchups: not flat.** Argo bbp rises with the distance to
  cloud, ρ = +0.15 to +0.16 in every group (p < 0.001). Δbb contains
  −bbp(Argo), so this alone pushes P2 to negative ρ.
- **P2 was therefore repeated within fifths of Argo bbp, and that result
  stands:** ρ = 0.00, −0.28 and −0.30, with differences of +0.1 (−1.4 to
  +2.2), +4.0 (+3.0 to +5.5) and +3.6 (+2.5 to +4.5) × 10⁻⁴ m⁻¹. The two
  groups that hold still hold.
- **Within floats** (3 or more matchups) ρ is −0.24 and −0.21 there. So
  differences between regions do not make the result.

**Other checks.** None changes a verdict.

- Without cut discs and changes of tilt (K25): P1 +0.26, P2 −0.03, −0.30,
  −0.33.
- With the pixel size held fixed (K26): P1 +0.26, P2 −0.04, −0.29, −0.32.
- With each later cycle used once: P1 +0.24.

**The old pairs.** The whole box gives back +0.21 (real) and +0.46
(control). The fraction within 50 km gives +0.26 and +0.51.

**Exploratory: 42 tests, Holm over all.**

- **Every measure shows it.** All rings and sums are significant in both
  groups of P2 above 20°. For P1 all are but the ring 25–50 km (Holm p =
  0.08).
- **P1 is strongest for cloud at 5–15 km:** ρ = +0.35 at 5–10 km, +0.37 at
  10–15 km, +0.35 for the weighted sum. The ranges overlap with +0.28, so
  this is a hint of a short range and no more.
- P1 at 555 and 672 nm: ρ = +0.28 and +0.33. The change is not confined to
  the blue. The spectrum waits for prompt 7.
- **R in bins of Argo bbp** follows Δbb. For Argo bbp < 5.8 × 10⁻⁴ m⁻¹ R
  falls from 2.38 to 1.62 (20–40°) and from 2.12 to 1.14 (> 40°) between
  the nearest and the farthest third.

**The region matters. This I found after seeing the results,** so it is a
lead. It is not corrected for the number of looks.

- **P1 comes from outside the Mediterranean:** ρ = +0.52 (+0.28 to +0.68)
  for 74 pairs, against +0.09 (−0.15 to +0.30) for the 125 Mediterranean
  pairs. The difference is +0.42 (+0.11 to +0.73).
- **The `f` pairs show the same split:** +0.57 (55 pairs) and +0.13 (85).
- Part of it is power: the cloud difference varies less in the
  Mediterranean (0.18 against 0.31).
- **For P2 at < 20° the region hides a trend.** Mediterranean matchups
  have a high Δbb there (7.5 against 4.1) and little cloud nearby (30 km
  against 5.4 km). Inside each region ρ is negative: −0.22 (−0.34 to
  −0.08) and −0.18 (−0.28 to −0.07). With region and Argo bbp held fixed
  it is −0.15 (−0.24 to −0.07). The verdict stays "not decided", since the
  named test is the one without this step.
- In the other two groups holding the region fixed changes little (−0.27
  and −0.27 with Argo bbp held fixed too).

**The granule cloud cover** (thirds: 17–54, 54–69, 69–98 %).

- It is a weak measure, as you expected. Over all Argo bbp, Δbb goes from
  +2.2 to +3.0 at 20–40° and from −0.1 to +0.8 at > 40°, with ranges that
  overlap. At < 20° there is no trend.
- It is clearest for high Argo bbp (> 9.6 × 10⁻⁴ m⁻¹): −1.5 to +2.1 at
  20–40° and −3.4 to −0.6 at > 40°.
- R does not follow it in most bins. The fall of R with cloud at < 20°
  (1.86 to 1.49), seen in Q&A/Prep entry 2, is mostly a change of Argo
  bbp: inside the bins the ranges overlap.
- **Cloud near the pixel matters far more than cloud over the granule.**

**What this does not show.**

- **The cause.** Adjacency, thin cloud and stray light all predict more
  light near cloud. So would anything else that comes with cloud, such as
  wind, whitecaps or another aerosol. Argo sees no change of the water in
  the pairs, which speaks against a real change of bbp.
- **A safe distance.** No cut on cloud was tested. That is prompt 7.

**Question.**

- K27. **The region in prompt 7.** I would run each of its four tests on
  all pairs, as written, and next to it for the Mediterranean and for
  elsewhere. Agreed?
>A. Yes, do that.

#### 4. What adjacency and thin cloud predict (2026-12-26)

K27 has no answer yet. It concerns prompt 7 only, so I went on. Prompt 4
is done, with no `l2gen` run. Code: `papers/bbp/Analysis/py/cloud_predict.py`.
In `$PAB_DATA_DIR/scrutinize/clouds/`: `cloud_predict_report.txt` (every
number below) and `cloud_predict.npz` (the curves of the 16 cycles).
Figure: `figs/fig_cloud_predict.png`. The table is in Context, "What
adjacency and thin cloud predict".

**The answer.**

- **Adjacency raises Rrs, steeply toward the blue,** and nearly leaves the
  retrieved aerosol alone. 0.001 at 442 nm gives +31 × 10⁻⁵ sr⁻¹.
- **Thin white cloud hardly changes Rrs(442).** The aerosol step takes the
  added light for aerosol and removes most of it: +44 direct, −37 from the
  aerosol, +7 ± 11 left. It shows in the aerosol: `aot_865` up and
  `angstrom` down.
- **They can be told apart by the aerosol, not by the spectrum of Rrs.**

**The method.**

- **The added light.** The Rayleigh optical depth is `Tau_r` of the OCSSW
  file `share/oci/msl12_sensor_info.dat`. Adjacency has Δρ = 0.116, 0.101
  and 0.064 × 10⁻³ at 751, 777 and 870 nm. Δρ is taken after the gas
  correction.
- **The direct term.** With Es = F0 f μ0 t_sol tg_sol the conversion of
  the budget becomes Δρ/π · brdf/(t_sol t_sen). At 442 nm brdf/(t_sol
  t_sen) is 1.27–1.52. **Check:** the Rayleigh radiance taken through
  this formula equals the term of the budget within 0.01 %.
- **The aerosol step.** Δρ as a percentage of Lt at the aerosol bands,
  times the *short* and *long* responses of the same cycle (medians over
  the box).
- **`short` + `long` = `all`:** the rms difference at 442 nm is 0.4 (steps
  of 0.5 %) and 0.9 (1 %) against −22 × 10⁻⁵ sr⁻¹.

**How large Δρ can be.** *Short* was run to ± 1 % and *long* to ± 2 %.

| | % of Lt, short / long, for 0.001 | Δρ(442) at the limit |
|---|---|---|
| adjacency | 0.47 / 0.39 | 0.0022 (0.0017 to 0.0033) |
| thin cloud | 4.4 / 6.1 | 0.0002 (0.0002 to 0.0004) |

- **For adjacency the table holds** for the sizes we need, or nearly so.
- **For thin cloud 0.001 is far outside the runs.** Computed another way
  (*all* for the common part, *short* for the rest) it gives the same +7.1
  at 442 nm. That tests the arithmetic, not the linearity at 4–6 %.

**The changes,** 10⁻⁵ sr⁻¹ per Δρ(442) = 0.001, mean of 16 cycles:

| | 351 | 400 | 413 | 442 | 490 | 555 | 620 | 672 nm |
|---|---|---|---|---|---|---|---|---|
| adjacency, direct | +171 | +76 | +64 | +44 | +26 | +14.7 | +8.9 | +6.3 |
| adjacency, aerosol step | −20 | −15 | −15 | −13 | −11 | −8.3 | −6.4 | −5.2 |
| **adjacency, net** | **+152** | **+60** | **+49** | **+31** | **+16** | **+6.4** | **+2.5** | **+1.1** |
| near cycles / far cycles | 135 / 168 | 55 / 66 | 45 / 54 | 29 / 33 | 15 / 17 | 6.0 / 6.8 | 2.3 / 2.7 | 1.0 / 1.2 |
| thin cloud, direct | +66 | +50 | +48 | +44 | +40 | +37 | +36 | +35 |
| thin cloud, aerosol step | −41 | −38 | −38 | −37 | −36 | −35 | −34 | −33 |
| **thin cloud, net** | **+25** | **+13** | **+11** | **+7** | **+4** | **+1.9** | **+1.1** | **+1.2** |
| near cycles / far cycles | 38 / 12 | 22 / 3 | 19 / 2 | 14 / 0 | 9 / −1 | 4.6 / −0.7 | 2.4 / −0.2 | 1.7 / 0.7 |

The numbers of each cycle are in the report.

**The size needed.** Adjacency needs Δρ(442) = 0.0025 for 79 and 0.0035
for 110 × 10⁻⁵ sr⁻¹. Marshak et al. (2008) have 0.006–0.019 over land next
to dense cumulus. So a third to a half of their smallest value is enough.
**Adjacency is large enough to matter.** Thin cloud would need 0.011 and
0.015, and 4 of the 16 cycles never get there.

**Can they be told apart?**

- **By the spectrum of Rrs: no, not in practice.** The aerosol step takes
  away the red of the white light, so both leave a blue change. The ratio
  672/442 is 0.03 against 0.17, but the second runs from 0.04 to 0.51.
- **By `angstrom` for a given Δρ: mostly.** The signs differ, but one
  thin-cloud cycle is above zero and the ranges touch.
- **By `aot_865` for a given Δρ: yes.** The ranges of the 16 cycles do not
  meet.
- **By the aerosol for a given change of Rrs(442): best.** For +100 × 10⁻⁵
  sr⁻¹ adjacency changes `angstrom` by +0.12 and `aot_865` by +0.001. Thin
  cloud needs about −1.5 and +0.11.
- **Mixtures.** `angstrom` stays unchanged if a quarter of Δρ(442) is thin
  cloud. So no change of `angstrom` would not exclude both. `aot_865`
  should then still rise slightly, by 0.002.
- **A caution.** The real aerosol can change near cloud (humidity). That
  moves `aot_865` and `angstrom` with no added light.

**How much depends on "exactly white".** For Δρ ∝ (λ/442)^k:

| k | −4 | −2 | −1 | 0 | +0.5 | +1 |
|---|---|---|---|---|---|---|
| net at 442 nm | +31 | +16 | +8 | +7 | +14 | +29 |
| `angstrom` | +0.04 | +0.05 | +0.02 | −0.11 | −0.24 | −0.46 |
| `aot_865` | 0.000 | +0.002 | +0.004 | +0.008 | +0.012 | +0.018 |

- The change at 442 nm is positive for every colour tried, and smallest for
  light that is nearly white.
- **Slightly red light raises Rrs(442) as much as adjacency does,** and
  lowers `angstrom` strongly. So a rise of Rrs(442) alone says nothing
  about the mechanism.

**Against Feng and Hu (2016)** (MODIS-Aqua: Rrs(443) up, Rrs(547) and
Rrs(667) down, `aot` up, `angstrom` down).

- **Neither signal gives the whole pattern.** Thin cloud gives the aerosol
  part and Rrs(443) up. Green and red do not fall in the mean (+1.5 and
  +1.1), but they fall in 6 of the 16 cycles.
- **Adjacency gives the wrong sign of `angstrom`.**
- So what they saw next to cloud is closer to white light. MODIS uses two
  aerosol bands, so this is a sanity check only.

**Limits.**

- The responses rest on eight pairs picked by hand for a large bbp ratio.
- The aerosol models change in steps. At the fitted pixel alone thin cloud
  gives −2 ± 42 × 10⁻⁵ sr⁻¹ at 442 nm. **One pixel can move either way by
  far more than the mean,** so thin cloud can add scatter with no mean
  effect.
- `brdf` and the transmittances were held at their baseline values.
- A real cloud signal is neither exactly Rayleigh nor exactly white.

**Questions.**

- K27 is still open (the split by region in prompt 7).
>A. See above (answered)
- K28. **Runs for the thin cloud?** Its column is extrapolated by a factor
  of about 4. A few `l2gen` runs with white light added at every band (Δρ
  = 0.0005, 0.001 and 0.002, the 16 cycles: 48 runs on `profx`) would
  replace the extrapolation and test the adjacency column too. K7 excluded
  `l2gen` runs from the first prompts, so I ask. If yes, they should come
  before prompt 7. Prompts 5 and 6 do not wait for them.
>A. Yes, run them before prompt 7.

#### 5. The remote L1B read (2026-12-27)

I read your answers to K27 (yes) and K28 (yes, before prompt 7). They are
in a new Decisions section of Context. Prompt 5 is done. Code:
`papers/bbp/Analysis/py/cloud_l1b.py`. In
`$PAB_DATA_DIR/scrutinize/clouds/`: `cloud_l1b_report.txt` (every number
below), `cloud_l1b_test.csv`, `cloud_l1b_status.csv`, and `l1b/` with one
file per cycle.

**The answer: it passes.** The remote read gives exactly the arrays of the
files on disk, for 82 MB and 20 s per cycle.

**The sample.** 150 matchups have their L1B file (113 granules) on disk on
`profx`, in 30 different months from March 2024 to August 2026. I tested
all of them, so no file was downloaded.

| | found | limit |
|---|---|---|
| cycles read | 150 of 150 | |
| cycles with every array identical, byte for byte | **150 of 150** | all |
| MB per cycle, median (largest) | **82** (96) | 200 |
| seconds per cycle, median (largest, with the search) | **20** (27) | 120 |

**The layout** is the one of the laptop file, in all 150.

**The bands taken.** 442.3, 555.0, 669.5, 864.6, 1250.4, 1378.2 and
1619.6 nm. The nine SWIR channels share one piece, so I keep all of them.
1249 and 1618 nm are the high-gain copies of 1250 and 1620 nm.

**The grid.**

- Latitude and longitude equal those of the L2 file at the same scan and
  pixel numbers, in all 1.5 million pixels of the boxes. θ_s and θ_v at
  the fitted pixel equal those of the matchup table.
- **The reflectance lies on that grid too.** `rhot`(865) follows the
  `CLDICE` flag best at zero shift in all 114 boxes with enough cloud to
  tell (2 to 98 % of the box).
- `rhot`(1250) follows `rhot`(865) best at zero shift in 113 of those 114.
  In boxes with less cloud the scene is too smooth to say.

**How it is read.** A plain `h5py` read gets one block after the other: 121
to 138 MB and 67 to 80 s in three cycles. I look up the addresses of the
stored pieces and fetch them together. `h5py` still decodes them.

**The cost of the sets,** six cycles at a time:

| set | cycles | GB | hours | already read |
|---|---|---|---|---|
| the `f` pairs | 222 | 18 | 0.2 | 24 |
| the `new` pairs | 322 | 27 | 0.3 | 12 |
| all matchups | 2,730 | 227 | 2.5 | 150 |

- **The `new` pairs are below the 50 GB of prompt 6,** so they are read
  there. The 150 test cycles are in the cache in the form prompt 6 needs.
- My estimate in Q&A/Prep entry 3 (60 MB per cycle) was too low. The four
  bands fall in four pieces, plus the SWIR piece, the geolocation and 9 MB
  of metadata.
- All matchups would take an afternoon and 15 GB of disk. That is the
  Deferred item, and I have not started it.

**For prompt 6.**

- **669 nm saturates over bright cloud:** 7 % of the pixels on average, and
  up to 66 % of a swath. 442, 555 and 865 nm never do. So the cloud
  brightness must use 865 nm, as planned, and pixels flagged at 669 nm must
  be left out of the clear-sky profile.
- **The high-gain copies saturate too.** I will use 1250.4 and 1619.6 nm.
- The SWIR channels miss 1 to 13 of the 1,272 pixels of a scan.
- 6 of the 150 boxes have fewer than 101 scans (the end of the granule).

**The `l2gen` runs of K28.** Not started, since they are not part of this
prompt. I will run them in the background together with prompt 6, unless you
say otherwise here.
>A.  Run them in the background

#### 6. The L1B measures, the clear-sky profile, and the white-light runs (2026-12-27)

My last question (when to run K28) has no answer, so I did as I had
proposed. Prompt 6 is done. Code: `cloud_l1b_measures.py`, `cloud_white.py`
and the step `pairs` of `cloud_l1b.py`. In
`$PAB_DATA_DIR/scrutinize/clouds/`: `cloud_l1b_measures_report.txt` and
`cloud_white_report.txt` (every number below), `cloud_l1b_measures.csv`,
`cloud_l1b_profiles.npz`, and the new columns of `cloud_pairs.csv`. Figure:
`figs/fig_cloud_l1b.png`.

**The answer.**

- **All 544 cycles were read** (222 of the `f` pairs, 322 of the `new`
  pairs), 45 GB, no failure.
- **Clear pixels are brighter near cloud, out to about 15 km, and nearly
  equally at every band.** That is almost white light, not Rayleigh light.
- **The two families of measures overlap, but not fully.** Prompt 7 can
  compare them. It must use both together, not only one at a time.

**The clear level.**

- It exists for 453 of 544 cycles, from 1,756 pixels in the median.
- **It is missing where cloud is common:** the median cloud fraction within
  50 km is 0.03 with a level and 0.42 without.
- So 144 of the 199 `new` pairs have it in both cycles, 80 of the 99 `real`
  and 30 of the 41 `control`. The Atlantic (5 of 15) and the Equatorial
  Pacific (3 of 14) lose most.
- I therefore added a **relaxed level** (`*_any` columns): more than 15 km
  from cloud where possible, else 10, 5 or 0 km. It keeps 195 of the 199.

**The measures** (over the cycles):

| | 5 % | median | 95 % |
|---|---|---|---|
| `rhot`(1378) | 0.0005 | 0.0008 | 0.0027 |
| excess at 865 nm | −0.0011 | +0.0003 | +0.0058 |
| excess at 1250 nm | −0.0009 | +0.0002 | +0.0046 |
| excess at 1620 nm | −0.0008 | +0.0001 | +0.0046 |
| sd of `rhot`(865), 5 × 5 | 0.0001 | 0.0004 | 0.012 |
| cloud brightness around, 5 km scale | 0 | 0 | 0.014 |

- **The excess needs care.** A typical fitted pixel has almost none. The
  difference in a pair has a sd of 0.0034 at 865 nm.
- **`rhot`(1378) is partly water vapour.** It follows the MERRA-2 column
  (ρ = −0.33) and the ratio of 940 to 865 nm (+0.46). MERRA-2 is on disk for
  270 of the 544 cycles. The ratio is there for all, so prompt 7 can use it.
- **The 5 × 5 scatter partly measures cloud next to the pixel.** In 94
  cycles that box holds `CLDICE` pixels. I added `sd865_good`, without the
  flagged pixels.
- None of the measures depends much on `back` (|ρ| ≤ 0.10).

**Do the two families separate?** Spearman's ρ of the differences of the
`new` pairs:

| pixel measure | cloud brightness around (2, 5, 10 km) | fraction within 50 km |
|---|---|---|
| `rhot`(1378) | +0.05, +0.04, +0.05 | +0.16 |
| excess at 865 nm | +0.49, +0.51, +0.48 | +0.43 |
| excess at 1250 nm | +0.46, +0.46, +0.44 | +0.38 |
| excess at 1620 nm | +0.45, +0.46, +0.43 | +0.36 |
| sd, 5 × 5 | +0.63, +0.49, +0.44 | +0.51 |
| sd, unmasked pixels only | +0.46, +0.37, +0.32 | +0.32 |

- About a quarter of the variation in rank is shared. That is moderate.
- **The three excesses are one measure** (ρ = 0.92 to 0.97).
- **The brightness adds nothing to the flag:** `bright5` and the `adj5` of
  prompt 1 have ρ = 0.99.
- **But the excess at 865 nm is not a pure sign of thin cloud.** The
  profile below shows that it rises toward cloud in clear pixels as well.

**The clear-sky profile.** Median excess of `rhot`, 10⁻³. The range at
3–5 km is about ± 0.3.

| km from cloud | 442 | 555 | 670 | 865 nm | cycles |
|---|---|---|---|---|---|
| 0–3 | 3.3 | 2.9 | 2.6 | 2.6 | 348 |
| 3–5 | 2.2 | 2.1 | 1.8 | 1.8 | 396 |
| 5–10 | 1.2 | 1.1 | 0.9 | 0.9 | 407 |
| 10–15 | 0.5 | 0.5 | 0.4 | 0.4 | 407 |
| 15–25 | 0.1 | 0.1 | 0.0 | 0.0 | 408 |

- **These are relative to a plane** through the clear pixels. The angles
  change over a box, and this alone moves `rhot`(442) by 0.001 to 0.002. The
  form the prompt asks for (a constant clear level) is stored too. It gives
  3.5, 3.3, 3.1 and 3.0 at 0–3 km, so the same picture.
- **The spectrum is nearly flat:** it falls as λ to the power −0.35 or so.
  Rayleigh light would have 0.06 of the 442 nm value at 865 nm. Found: 0.8.
- The 15–25 km bin is near zero by construction, since the clear level is
  taken there.
- **What it cannot say:** thin or sub-pixel cloud below the limit of
  `CLDICE`, and aerosol swollen by the humid air near cloud, would both look
  like this. A small Rayleigh part may be mixed in.
- **I have not compared this with Rrs, R or Δbb.** That is prompt 7.

**The white-light runs (K28).** 48 of 48 done.

- **They confirm the extrapolation of prompt 4.** 0.001 of white light gives
  +9 ± 11 × 10⁻⁵ sr⁻¹ at 442 nm (extrapolated: +7 ± 11), `angstrom` −0.10
  (−0.11) and `aot_865` +0.008 (+0.008).
- The change is linear up to 0.002.
- The numbers are in Context, below the table of predictions. I added them
  before prompt 7 and left the first table as it was.

**Limits.**

- Cloud outside the box of 101 × 101 pixels is not seen. So "15 km from
  cloud" can be wrong near the edge of the box.
- The profile rests on cycles that have a clear level, so on the less
  cloudy ones.

**Questions.**

- K29. **Which clear level for prompt 7?** I would keep the strict level as
  the main one, as written, and give each result with the relaxed level next
  to it. The strict one loses 55 of the 199 `new` pairs, mostly the cloudy
  ones outside the Mediterranean. Agreed?
>A. Yes, that is fine
- K30. **Nearly white light in the profile.** Prompt 7 fits the Rayleigh and
  the white shape. The profile has a third one: exponent −0.35. I would add
  one `l2gen` series with that spectrum (16 runs, Δρ(442) = 0.002, a few
  minutes), and give its prediction next to the two others, marked as
  written after the profile was seen. Agreed?
>A.  Agreed

#### 7. Adjacency against thin cloud: the four tests (2026-12-27)

K29 and K30 are answered and done (Decisions, in Context). The 16 runs of K30
are finished; their prediction is in Context. Code: `cloud_mechanism.py`.
Every number below is in
`$PAB_DATA_DIR/scrutinize/clouds/cloud_mechanism_report.txt`, unless marked
as my arithmetic. Figures: `figs/fig_cloud_mech_measure.png`, `_aerosol.png`,
`_spectrum.png`, `_profile.png`.

**The answer: not decided. Neither mechanism alone passes all four tests.**

- **The added light near cloud is real and nearly white.** Molecular
  scattering (adjacency as in our table) gives at most a small part of it.
- **The retrieved aerosol reacts to it as `l2gen` predicts for thin cloud:**
  lower `angstrom`, higher `aot_865`.
- **But the change of Rrs(442) follows the cloud around the pixel, not the
  excess measured at the pixel.** That is what adjacency predicts.
- So the link from the added light to the Rrs change is not shown. A mixture
  is possible. Something else that goes with cloudy scenes is possible too.

**Verdicts.**

| test | adjacency predicts | thin cloud predicts | found | favours | sample | new data? |
|---|---|---|---|---|---|---|
| 1a. ΔRrs(442), pairs | follows cloud around | follows the pixel | around, pixel held: ρ = +0.30 (0.13 to 0.47); pixel, around held: −0.16 (−0.32 to +0.04) | adjacency | 144 `new` pairs | yes |
| 1b. Δbb and rings | signal to about 15 km | none beyond the nearest ring | `back` > 20°: ρ = 0.21 to 0.37 in every ring, to 50 km; < 20°: weak | not thin cloud; wider than adjacency | 2,730 matchups | no, seen in prompt 3 |
| 2a. aerosol, pairs, excess at the pixel | `angstrom` up, `aot_865` flat | down, up | `angstrom` ρ = −0.28, `aot_865` +0.42 | thin cloud | 144 `new` pairs | yes |
| 2b. aerosol, pairs, fraction within 50 km | same | same | `angstrom` −0.07 (−0.21 to +0.10), `aot_865` +0.33 | neither | 199 `new` pairs | yes |
| 2c. aerosol, matchups, distance | same | same | `angstrom` lower by 0.28 to 0.43 near cloud, `aot_865` higher by 0.05 | thin cloud, or real aerosol | 2,730 matchups | yes |
| 3a. shape of ΔRrs(λ) | 555/442 = 0.21, 672/442 = 0.03 | 0.26, 0.08 | 0.26, 0.10; adjacency p = 0.016, thin cloud p = 0.47 | thin cloud | 199 `new` pairs | partly: 555 and 672 nm seen |
| 3b. shape with the aerosol | – | – | both excluded, p ≤ 10⁻⁴ | neither | 199 `new` pairs | yes |
| 4. clear-sky profile | Rayleigh: 865/442 = 0.06 | white: 1 | 0.8, gone by 15–25 km | mostly white | 408 cycles | seen in prompt 6 |

**Test 1, which measure.**

- **One at a time,** the measures around the pixel have ρ = +0.23 to +0.35
  with ΔRrs(442). The best is the weighted flag sum `adj5`: +0.35 (0.18 to
  0.52, Holm p = 0.0006).
- **The excess at 865 nm has none:** 0.00 (−0.17 to +0.21). The same holds at
  1250 and 1620 nm. `rhot`(1378) has −0.12, the wrong sign for cirrus.
- The 5 × 5 scatter has +0.28, but only through flagged cloud in its box.
  Without the flagged pixels it has +0.02.
- **The relaxed level (195 pairs) says the same:** around +0.36 (0.22 to
  0.50), pixel −0.10 (−0.25 to +0.10).
- **Rings:** with the inner rings held, the 3–5 and 5–10 km rings still add
  +0.18 to +0.20 for `back` > 20°. For > 40° so do 10–15 km (+0.16) and
  15–25 km (+0.11). The profile has no light left there. Cloudy
  regions and seasons may do this, not scattered light.

**Test 2, the aerosol.**

- **Per 0.001 of excess at 442 nm** (`new` pairs): `angstrom` −0.051 (−0.077
  to −0.025), `aot_865` +0.009 (0.006 to 0.013). Thin cloud predicts −0.099
  and +0.008, the K30 spectrum −0.043 and +0.006, adjacency +0.038 and 0.000.
- **Adjacency has the wrong sign here.** Feng and Hu (2016) found the lower
  exponent as well.
- **Limit.** Air near cloud is humid and its aerosol is larger. A real change
  of the aerosol would give the same sign. It would not have to change Rrs.

**Test 3, the spectrum.**

- On the fraction within 50 km, the seven Rrs bands exclude the adjacency
  shape (p = 0.016, one test, not corrected) and accept thin cloud (0.47) and
  the K30 spectrum (0.12). With `adj5`: 0.001, 0.31 and 0.017.
- **The size does not fit thin cloud.** The shape needs Δρ(442) = 0.022
  (0.015 to 0.029) per unit of cloud fraction. The L1B excess gives 0.005
  (relaxed) to 0.010 (strict).
- **With `angstrom` and `aot_865` added, no shape fits** the change with the
  fraction. The two together do not either (p = 4 × 10⁻⁵).
- On the excess at the pixel, thin cloud fits all nine values (p = 0.59) and
  adjacency does not (0.0004). But there the Rrs change itself is not
  different from zero.
- **Added after the first run:** a p-value that includes the error of the
  predicted shape (16 cycles). It changes no verdict of the table (0.018 and
  0.61 in row 3a).

**Test 4, the distance.**

- **At 3–5 km** the excess is 2.24, 2.06, 1.78 and 1.77 × 10⁻³ at 442, 555,
  670 and 865 nm. Split in two shapes: white 1.65 (1.48 to 1.80), Rayleigh
  0.64 (0.33 to 0.87).
- **So a Rayleigh part is there, but it is the smaller one.**
- **In Rrs units** the small part counts as much as the large one, since
  `l2gen` removes most white light: +20 for the Rayleigh part, +15 for the
  white part (10⁻⁵ sr⁻¹).
- **Edge of the swath** against middle: 2.05 against 1.45 at 865 nm, 3–5 km.
  Sun side and other side are equal (1.76 and 1.80).
- **Against P1.** From the 442 nm excess, thin cloud predicts a slope of +47
  (24 to 76, relaxed) or +87 (64 to 114, strict). Found on the same pairs:
  +137 (47 to 229) and +60 (−103 to +249). The size of the light does not
  exclude thin cloud as the cause of P1. The ranges are too wide to say more.

**The Mediterranean and elsewhere (K27).**

- **Elsewhere** (32 pairs with the strict level) both families correlate with
  ΔRrs(442): excess +0.52, around +0.60. **In the Mediterranean** (112 pairs)
  neither does: −0.19 and +0.11.
- So "the pixel does not matter" comes from the Mediterranean pairs.
  Elsewhere the two cannot be told apart with 32 pairs.
- Elsewhere both shapes fit the Rrs bands (adjacency p = 0.30, thin cloud
  0.87).
- `aot_865` rises with the excess in both.

**The pairs that are not new data** (`real` and `control`) agree in
direction. `real`, relaxed level: around +0.34 (0.15 to 0.51), pixel −0.08.
`angstrom` with the excess: −0.41.

**The three checks.**

- **The near-backscatter offset stays without cloud.** Median `f` is +1.39 %
  (1.01 to 1.76) for all 99 `real` pairs and +0.99 to +2.20 % in the clearest
  thirds. For single matchups, Δbb at < 20° minus > 40° is +4.5 × 10⁻⁴ m⁻¹
  for all and +5.6 to +6.1 for the clearest thirds. **Cloud is not its cause.**
- **3902641/33–32 against 44–43:** all four cycles are clear, with no cloud
  within 37 km. No cloud measure explains 3.9 % against 0.9 %. Open point 2
  stays open.
- **The excess scatter stays.** The spread of `f` of the `real` pairs goes
  from 1.99 to 1.78 % at best (change −0.21, −0.54 to +0.09). Expected from
  the Rrs uncertainties: 1.11 %. The `control` pairs: 1.72 to 1.36 %, also
  not different from zero.

**A cut on cloud (not applied).** I would use the **distance to the nearest
`CLDICE` pixel, > 15 km**. The limit comes from the profile, not from R or
Δbb. It needs only the flags.

| | kept | < 20° | 20–40° | > 40° |
|---|---|---|---|---|
| no cut: matchups | 2,730 | 590 | 1,112 | 1,028 |
| median R | 1.28 | 1.67 | 1.33 | 1.06 |
| median Δbb (10⁻⁴ m⁻¹) | +2.31 | +4.93 | +2.63 | +0.48 |
| > 15 km: matchups | 1,032 (38 %) | 208 (35 %) | 404 (36 %) | 420 (41 %) |
| median R | 1.04 | 1.57 | 1.06 | 0.89 |
| median Δbb | +0.39 | +4.45 | +0.70 | −0.87 |

- **> 10 km** keeps 1,279 (47 %), with R = 1.09 and Δbb = +0.71.
- **The fall is not only a change of region or bbp.** Inside classes of region
  and Argo bbp, the kept matchups have a Δbb lower by 2.4 to 3.1 × 10⁻⁴ in
  each group of `back`.
- **R near 1 does not prove the cut right.** The three groups stay as far
  apart as before, so the mean of about 1 is a balance between them.

**What was seen before this prompt.** P1 itself, its slope at 555 and 672 nm,
and the ring correlations of Δbb (prompt 3); the profile (prompt 6). The rules
were written before the first run, but knowing these. Many tests were run;
Holm is applied inside each block, not to the shape fits.

**Limits.**

- "Adjacency" here is scattering by air molecules only. Cloud light scattered
  by aerosol or by the sea surface would be whiter, and reach the pixel from
  the surroundings. That would fit tests 1, 2 and 4. We have no prediction
  for it.
- The excess is noisier than the flag measures. It can lose test 1 for that
  reason alone.

**Questions.**

- K31. **The cut.** I would carry "distance to `CLDICE` > 15 km" into the
  report as the proposed cut, with > 10 km next to it, and apply neither to
  the Matchup Sample. Agreed?
>A. Agreed
- K32. **The wording for the report.** I would write: "Clear pixels within
  about 15 km of cloud carry extra, nearly white light. PACE Rrs(442) and
  Δbb are higher in cloudy scenes. Molecular adjacency alone does not explain
  this; the mechanism is not decided." Agreed?
>A. Agreed

#### 8. The L1B panels of 24 cycles (2026-12-30)

K31 and K32 are agreed (Decisions, in Context). Code: `cloud_panels.py`.
Every number is in
`$PAB_DATA_DIR/scrutinize/clouds/cloud_panels_report.txt`. Figures:
`figs/fig_cloud_panels_1.png` to `_3.png`.

**The answer.**

- **`CLDICE` finds the clear-cut cloud.** It leaves out high thin cirrus,
  small pale cumuli and the thin ends of clouds.
- **Where cloud is present, the cloudier cycle by eye has the higher
  Rrs(442) in 6 of 7 pairs.** In the four pairs with the largest difference
  of cloud it is 4 of 4. This is an illustration of P1, not new evidence: the
  same pairs are in P1.
- **In the four pairs without cloud** Rrs(442) differs by 11 to 119
  (10⁻⁵ sr⁻¹). In the four with the largest difference: 50 to 186.

**How it was done.**

- **The eight `new` pairs** were chosen by the fraction within 50 km alone.
  17 pairs have a difference of exactly zero. I drew four of them with a
  fixed seed, one pair per float.
- **I read the images blind:** shuffled, under a letter, without float, date
  or Rrs(442). The readings were saved before the key was opened. The flags
  were in the last column, so the reading is not blind to them.
- **One reader, once.** The cover is a rough estimate by eye.
- **The scale of the earlier galleries (0.03 to 1) shows open sea at 865 nm
  as black.** Faint cloud cannot be seen on it. I added three pages that you
  did not ask for, `figs/fig_cloud_panels_faint_1.png` to `_3.png`: a colour
  composite, and 865 nm on a scale of 0.03 above the dark end. Use these to
  check me.

**Pair by pair.** ΔRrs(442) is first minus second cycle, in 10⁻⁵ sr⁻¹.

| pair | does `CLDICE` see what the eye sees? | cloudier by eye | cloudier by flag | higher Rrs(442) | ΔRrs(442) |
|---|---|---|---|---|---|
| 6990686/24–20 | 24: mostly; the end of a thin cloud line at the pixel is not flagged. 20: it flags too much, a haze along the coast | 24, just | 20 | 24 | +483 |
| 1902370/1–17 | 1: no, many small cumuli are not flagged, some within 10 km. 17: yes | 17 | 17 | 17 | −449 |
| 3902641/33–32 | yes, both | 32 | 32 | **33** | +182 |
| 3902641/44–43 | yes, both clean | equal | equal | 44 | +39 |
| 1902347/8–53 | 8: no, cirrus touches the pixel. 53: partly, cirrus covers the whole box, the unflagged gaps too | 53 | 53 | 53 | −157 |
| 7901007/428–429 | yes, both | 428 | 428 | 428 | +186 |
| 2902912/20–57 | 20: yes. 57: mostly, some small cumuli missed | 20 | 20 | 20 | +50 |
| 7901124/51–52 | 51: yes. 52: mostly, a thin veil is missed | 51 | 51 | 51 | +95 |
| 3902641/35–38 | yes; 38 has faint streaks | 38, haze only | equal | 35 | +13 |
| 2903797/118–120 | yes | equal | equal | 118 | +11 |
| 6990685/3–6 | mostly; both hazy, 6 has one faint high band | 6, haze only | equal | 3 | +11 |
| 2902273/181–183 | yes; 181 has pale streaks, haze or the sea surface | 181, haze only | equal | 181 | +119 |

**What stands out.**

- **6990686/24 (`f` = +9.9 %) has thin cloud at the pixel.** The 865 nm
  excess is 0.006 and `angstrom` is −0.16. Cycle 20 has a lot of haze
  (`aot_865` = 0.20). So this pair, the largest `f`, should not be read as
  near-backscatter alone.
- **1902370/1–17 (`f` = −7.9 %):** cycle 17 has thick cloud 4 km from the
  pixel, on several sides, and Rrs(442) = 1,561. Cloud is a likely reason for
  this control pair.
- **3902641/33–32 and 44–43:** clear by eye too. Cloud does not explain the
  first (open point 2). 33 and 44 are the near-backscatter cycles.
- **Glint taken for cloud: none seen.** Four cycles have the glint flags over
  most of the sea (1902347/53, 3902641/38, 2902273/181 and 183). Three have
  no `CLDICE` within 50 km. In the fourth it is real cirrus.
- **Dust: none that I can name.** The haze of 6990686/20 has `angstrom` =
  1.1, so small particles, not dust.

**Two checks on the 15 km cut (K31).**

- **`CLDICE` also marks coast.** In six of the 24 cycles the "nearest cloud"
  is a coast pixel. Over all 2,730 matchups this is so for 186. It hardly
  matters for the cut: 1,042 matchups are kept without the coast pixels,
  1,032 as defined.
- **The cut does not see cirrus.** 1902347/8 is 30 km from `CLDICE` and has
  cirrus next to the pixel. Of the 544 cycles with L1B, 289 pass the cut, and
  6 of those have `rhot`(1378) > 0.003 at the pixel (2 %). So it is rare.

**Limits.** 12 pairs show cases, they do not test anything. The first four were
chosen for their `f`. In 6990686, 3902641/33–32 and 44–43 `back` differs by
about 40°, so the near-backscatter offset is in ΔRrs(442) as well.

**Question.**

- K33. **The two pairs with the largest |`f`|.** The panels show cloud or
  haze in both 6990686/24–20 and 1902370/1–17. I would say so in the report,
  give the median `f` of the 99 real pairs with and without the first, and
  leave the samples as they are. Agreed?
>A. Agreed

#### 9. The report (2026-12-30)

K33 is agreed (Decisions, in Context). The report is
`papers/bbp/Analysis/clouds_report.md`. No analysis was added, with one
exception: the medians of K33, now in `cloud_panels_report.txt`.

**K33.** Without 6990686/24–20 the median `f` of the real pairs is +1.38 %
(1.00 to 1.73; 98 pairs), against +1.39 % (1.01 to 1.76) with it. Without
1902370/1–17 the control pairs give −0.04 % (40 pairs), against −0.13 %.
Neither pair moves the medians.

**What the report says, in short.**

- P1 and P2 hold (P2 not decided at `back` < 20°). The old cloud lead is
  confirmed on new data.
- Cloud is not the cause of the near-backscatter offset.
- Molecular adjacency alone is excluded. The mechanism is not decided
  (wording of K32).
- New data and old data are apart in every table, and so are the primary
  and the exploratory tests (§11).

**Choices I made.**

- **The recommendation for the paper (§14): keep the Matchup Sample, and
  give the main results twice,** for all matchups and for those more than
  15 km from `CLDICE`. The cut costs 62 % of the matchups and we cannot say
  what it removes. But the median R goes from 1.28 to 1.04 with it, which
  is too much to leave out. This is yours to decide.
- **The three extra pages of prompt 8** (`fig_cloud_panels_faint_*.png`)
  are in the report as figures 15–17, since the reading by eye rests on
  them.
- **One small difference between sources.** The range of the median `f` is
  1.01 to 1.76 here and 1.01 to 1.73 in `f_estimates_report.md`. They come
  from different sets of resamples. The report says so.

**The changes to the earlier reports** are listed in §13 and not made:
8 places in `f_estimates_report.md`, 6 in
`atmospheric_corrections_report.md`, 2 in the prompt docs.

**Questions.**

- K34. **The option for the paper.** Is "keep the sample, show the 15 km
  cut next to it" what you want, or should the cut become the Matchup
  Sample?
>A. We will consider this before modifying the paper
- K35. **The earlier reports.** Shall I make the changes of §13 in
  `f_estimates_report.md` and `atmospheric_corrections_report.md`?
>A. Yes, go ahead and make those changes.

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

### 2026-12-26 (Answers K11–K17 read, the literature on adjacency, Prep prompt 3)

- **Read:** the answers to K11–K17 (K15 has none). Marshak et al.
  (2008) and Hu et al. (2019) in full; the abstracts of Várnai and
  Marshak (2009), Wen et al. (2008) and Feng and Hu (2016). The OCSSW
  defaults for OCI on the laptop.
- **Run:** on the laptop, a look at the layout of one L1B file and the
  median Rrs(442) of the sample. No file written.
- **Changed in the doc:** two new sections in Context, "Decisions
  (Q&A/Prep entry 2)" and "What is known about cloud near a clear
  pixel", with the references.
- **Written:** Q&A/Prep entry 3 with the revised table of K14 and
  questions K18–K22. No prompts.
- **Learned:**
  - Adjacency is Rayleigh-scattered cloud light. It does not depend on
    the aerosol, it reaches about 15 km, and it raises the apparent
    Ångström exponent. Sub-pixel cloud lowers it. My row of K14 on the
    aerosol was wrong.
  - Its size over land next to cumulus is 0.006–0.019 in reflectance
    at 0.47 µm. 0.002–0.003 would matter here. The size over the ocean
    is not known.
  - The net change of Rrs after the aerosol step is not in the
    literature. It can be computed from the near-infrared runs of the
    `f` work.
  - `CLDICE` for OCI is a threshold of 0.027 at 870 nm. The
    `STRAYLIGHT` window is 5 × 3 pixels, against 7 × 5 for MODIS.
  - The L1B file is stored in pieces of 40 bands × 16 scans × the full
    swath. Six bands in a box of 101 scans are about 60 MB, by
    estimate.
  - The web fetches of two papers returned no text. `pdftotext` on the
    saved files worked for one; the other was a different paper (Hu et
    al. 2019), which reports the result of Feng and Hu (2016).

### 2026-12-26 (Answers K18–K22 read, Feng and Hu read, nine prompts written, Prep prompt 4)

- **Read:** the answers to K18–K22; Feng and Hu (2016) in full
  (`papers/bbp/context/feng2016.pdf`); the prompts of `f_estimates.md`
  for their form; the function lists of `f_nir.py`,
  `papers/bbp/py/l1b_gallery.py` and `pab/pace/l1b.py`.
- **Run:** nothing.
- **Changed in the doc:**
  - Context: "Decisions (Q&A/Prep entry 3)"; the part on stray light
    replaced by "Near-cloud effects measured in ocean colour" and
    "What Feng and Hu (2016) mean for this doc";
  - Prompts/Analysis: nine prompts and a Deferred list;
  - Q&A/Prep entry 4 with the choices made and question K23.
- **Learned:**
  - Feng and Hu (2016) find a lower Ångström exponent and a higher
    optical thickness near cloud, for MODIS and SeaWiFS: the sign of
    white light, not of the Rayleigh bluing.
  - Their mean effect on Rrs(443) is +3.5 % near the cloud edge with a
    scatter of 17 %. Cloud as a source of scatter with little mean
    effect fits both their result and `f_estimates_report.md` §6.
  - Their method cannot separate the atmosphere from the instrument,
    and it covers single cloud patches only.
  - `CLDICE` is a threshold of 0.027 on the Rayleigh-corrected
    reflectance in the near infrared, after glint removal. This
    settles the point left open in entry 3.
  - The distance to cloud in km is tied to the scan position through
    the mask, so tests on it must stay within groups of `back`.

### 2026-12-26 (The flag boxes and the cloud measures, Analysis prompt 1)

- **Read:** the answer to K23; `f_table.py`, `l2gen_samescan.py`,
  `l2gen_run.py` (`box`), `fig_atmcorr.py` (the remote session).
- **Written:** `cloud_flags.py` with the steps `run`, `status`,
  `measures`, `report`, `figure` and `selftest` (known answers on a
  made-up grid; passes). `figs/fig_cloud_measures.png`. Q&A/Analysis
  entry 1 with questions K24–K26.
- **Run:** on `profx`. The boxes of all 2,730 matchups, 10 processes, 18
  minutes, no failures. Then the measures, the report and the figure.
- **Checked:** the cloud fraction of all 227 matchups of `f_clouds.csv`
  is reproduced; the flags at the fitted pixel agree with the aerosol
  cache; the solar zenith agrees within 0.013°.
- **Learned:**
  - 35 % of the matchups have cloud within 5 km and 62 % within 15 km.
  - The mask ends at 2 scans along the track, 2.4 km, whatever the scan
    position. Only along the scan does it reach further toward the edge.
  - The measures hardly depend on `back` but do depend on the pixel size,
    also within the groups of `back`.
  - The fraction within 50 km (P1) is almost the same measure as the ring
    25–50 km.
  - While OCI changes its tilt the scans lie 2–5 km apart: 60 matchups.
  - Some granules have 1,710 scans. `l2gen_run.box` stops at 1,709.

### 2026-12-26 (The new pairs at the same `back`, Analysis prompt 2)

- **Read:** the answers to K24–K26; `f_pairs.py`, `f_follow.py`
  (`spectra`, `basin`), `l2gen_humid.py` (`load`).
- **Changed in the doc:** "Decisions (Q&A/Analysis entry 1)" in Context;
  Q&A/Analysis entry 2.
- **Written:** `cloud_pairs.py`, `figs/fig_cloud_pairs.png`.
- **Run:** on `profx`, 5 s. No download.
- **Checked:** the count equals that of the laptop (199 pairs, 51 floats);
  the 140 `f` pairs and their spectra equal the old files. The selection
  sees no R, Rrs or cloud column.
- **Learned:**
  - The difference of the cloud fraction within 50 km has a standard
    deviation of 0.23 in the new pairs, as wide as in the `f` pairs.
  - P1 can find |ρ| of about 0.22 or more with 80 % power. The old lead
    was 0.29.
  - 108 of the 199 pairs are chained by a shared cycle. That costs little
    power (199 pairs count as 163).
  - Pairs at the same `back` still differ in θ_v, by up to 20° or so.

### 2026-12-26 (P1, P2, the controls and the granule cloud cover, Analysis prompt 3)

- **Read:** Q&A/Analysis entry 2 (no new answers were due);
  `f_follow.py` (`dependence`, `float_draws`, `corrections`),
  `fig_red_scan.binned_boot`.
- **Written:** `cloud_tests.py`; `figs/fig_cloud_p1.png`,
  `fig_cloud_p2.png`, `fig_cloud_granule.png`; Q&A/Analysis entry 3 with
  question K27.
- **Run:** on `profx`, under a minute. The definitions and the rule for
  the verdicts were written before the first run. The module was then run
  again for labels and to add the split by region. The numbers of the
  first run did not change.
- **Not used:** `binned_boot`. It resamples matchups and gives 16–84 %
  ranges. The prompt asks for 95 % over floats, so the medians have their
  own function (`medians`).
- **Checked:** the statistics on made-up data; the old ρ of +0.21 and
  +0.46 come back.
- **Learned:**
  - P1 holds (ρ = +0.28): the cloud lead of the `f` work is confirmed on
    other pairs. It explains 10 % of the variance.
  - P2 holds at `back` 20–40° and > 40°: Δbb is about 4 × 10⁻⁴ m⁻¹ higher
    in the third nearest to cloud. It is not decided at < 20°.
  - Cloud does not explain the near-backscatter offset. That offset is
    there far from cloud too.
  - Argo bbp is not independent of the distance to cloud. P2 must be read
    within bins of Argo bbp, where it stands.
  - P1 is carried by the pairs outside the Mediterranean, in the new and
    in the old pairs (found after the fact).
  - The granule cloud cover is a poor stand-in for cloud near the pixel.

### 2026-12-26 (What adjacency and thin cloud predict, Analysis prompt 4)

- **Read:** Q&A/Analysis entry 3 (K27 has no answer); `f_nir.py`,
  `f_blue.py` (the *white* shape), `l2gen_budget.py`, `f_shortcut.py`
  (`sensor_info`); §8 of `f_estimates_report.md` and §9 of
  `atmospheric_corrections_report.md`.
- **Changed in the doc:** the new section "What adjacency and thin cloud
  predict" in Context; Q&A/Analysis entry 4 with question K28.
- **Written:** `cloud_predict.py`, `figs/fig_cloud_predict.png`.
- **Run:** on `profx`, 45 s. No `l2gen` run.
- **Checked:** the direct term on the Rayleigh term of the budget (0.01 %);
  `short` + `long` = `all`.
- **Learned:**
  - Adjacency raises Rrs(442) by 31 × 10⁻⁵ sr⁻¹ per 0.001 and hardly
    touches the aerosol. 0.0025–0.0035 would make the offset or the
    scatter of a pair.
  - White light mostly cancels in Rrs(442). It raises `aot_865` and lowers
    `angstrom`.
  - The aerosol, not the Rrs spectrum, separates the two.
  - 0.001 of white light is 4–6 % of Lt at the aerosol bands, outside the
    near-infrared runs.
  - The ratios to 442 nm cannot be taken per cycle for thin cloud, since
    the change there passes through zero. Ratios of the means were used.
  - The shell had the base conda environment active and `bing` was not
    found. The `ocean14` python was called by its path.

### 2026-12-27 (Test of the remote L1B read, Analysis prompt 5)

- **Read:** the answers to K27 and K28; `pab/pace/l1b.py`, `f_table.py`,
  `cloud_flags.py`, `l2gen_run.py`.
- **Changed in the doc:** the section "Decisions (Q&A/Analysis entries 3
  and 4)" in Context; Q&A/Analysis entry 5.
- **Written:** `cloud_l1b.py`.
- **Run:** on `profx`, 12 minutes for 150 cycles, about 12 GB read. No
  `l2gen` run.
- **Checked:** every array against the file on disk; the grid against the
  L2 boxes of prompt 1; the shift between `rhot`(865) and `CLDICE`, and
  between 1250 and 865 nm.
- **Learned:**
  - The remote read is exact and costs 82 MB and 20 s per cycle.
  - Fetching the stored pieces together is 3 to 4 times faster than a plain
    `h5py` read.
  - 669 nm saturates over bright cloud. 442, 555 and 865 nm do not.
  - The first report step stopped on a wrong column name of
    `cloud_pairs.csv`. It was fixed; the reads were not affected.

### 2026-12-27 (The L1B measures and the white-light runs, Analysis prompt 6)

- **Read:** Q&A/Analysis entry 5 (no answer yet); `f_nir.py`, `f_blue.py`,
  `l2gen_humid.py`, `l2gen_switches.py`, `cloud_flags.py`.
- **Changed in the doc:** the `l2gen` numbers for thin cloud in Context;
  Q&A/Analysis entry 6 with questions K29 and K30.
- **Written:** `cloud_l1b_measures.py`, `cloud_white.py`,
  `figs/fig_cloud_l1b.png`; the step `pairs` in `cloud_l1b.py`.
- **Run:** on `profx`. 508 new L1B reads (6, then 10 at a time) and 48
  `l2gen` runs, both in the background. The measures take 20 s.
- **Checked:** a self-test on a made-up box; the L1B and L2 grids are equal
  in every cycle; the old columns of `cloud_pairs.csv` are unchanged (to
  10⁻¹²).
- **Learned:**
  - Clear pixels are brighter near cloud by 0.002 at 3–5 km, almost equally
    from 442 to 865 nm. It is gone by 15–25 km.
  - The clear level is missing in the cloudiest sixth of the cycles.
  - The change of the angles over a box is as large as the signal at
    442 nm. A plane through the clear pixels takes it out.
  - White light in `l2gen` does what the extrapolation of prompt 4 said.
  - `cloud_pairs.py` rewrites `cloud_pairs.csv`. After a re-run of it, run
    `cloud_l1b_measures.py measure` again to add the L1B columns.

### 2026-12-27 (Adjacency against thin cloud, Analysis prompt 7)

- **Read:** the answers to K29 and K30; `cloud_tests.py`, `cloud_predict.py`,
  `f_blue.py`, `fig_offset.py`.
- **Changed in the doc:** the section "Decisions (Q&A/Analysis entry 6)" and
  the K30 prediction in Context; Q&A/Analysis entry 7 with questions K31 and
  K32.
- **Written:** `cloud_mechanism.py`, four figures
  `figs/fig_cloud_mech_*.png`; the runs of K30 in `cloud_white.py`.
- **Run:** on `profx`, 16 `l2gen` runs in the background.
- **Checked:** the first run stopped on a coding error before any result was
  read. After it, only a p-value with the error of the predicted shape was
  added and two legends were moved; the other numbers did not change.
- **Learned:**
  - The light near cloud is mostly white, with a small Rayleigh part.
  - The aerosol follows the excess at the pixel; Rrs(442) follows the cloud
    around it. No single mechanism of our table gives both.
  - The near-backscatter offset stays in the clearest third of the data.
    Cloud is not its cause.
  - A cut at 15 km from cloud keeps 38 % of the matchups and lowers the
    median R from 1.28 to 1.04. It was not applied.

### 2026-12-30 (L1B panels of 24 cycles, Analysis prompt 8)

- **Read:** the answers to K31 and K32; `l1b_gallery.py`, `plot_L1B.py`,
  `cloud_flags.py`, `cloud_l1b.py`, `cloud_l1b_measures.py`.
- **Changed in the doc:** the section "Decisions (Q&A/Analysis entry 7)" in
  Context; Q&A/Analysis entry 8 with question K33.
- **Written:** `cloud_panels.py`; `figs/fig_cloud_panels_1.png` to `_3.png`,
  and `figs/fig_cloud_panels_faint_1.png` to `_3.png`, which were not asked
  for.
- **Run:** on `profx`. All 24 boxes were in the cache, so nothing was
  downloaded. No `l2gen` run.
- **Checked:** the cached panel is equal to that of `load_panel` for three
  other cycles whose L1B file is on disk (none of the 24 is). The images were
  read before Rrs(442) was put next to them.
- **Learned:**
  - `CLDICE` misses thin cirrus, small pale cumuli and thin cloud edges. It
    also marks coast, which hardly matters for a cut at 15 km.
  - The scale of the earlier galleries hides thin cloud at 865 nm.
  - The pairs with the largest `f` of each sign both have cloud or haze near
    the pixel.

### 2026-12-30 (The report, Analysis prompt 9)

- **Read:** the answer to K33; the whole of this doc; the nine text reports
  in `$PAB_DATA_DIR/scrutinize/clouds/`; `f_estimates_report.md` (layout,
  §5, §6, §9, §10) and `atmospheric_corrections_report.md` (§6, §14, §15);
  the seven figures of prompts 1–6 for their captions.
- **Changed in the doc:** the section "Decisions (Q&A/Analysis entry 8)" in
  Context; Q&A/Analysis entry 9 with questions K34 and K35.
- **Written:** `papers/bbp/Analysis/clouds_report.md`; the step for K33 in
  `cloud_panels.py`.
- **Run:** `cloud_panels.py report` only. No read, no `l2gen` run.
- **Checked:** the headline numbers of P1 and P2 against
  `cloud_tests_report.txt`; every figure of the report exists.
- **Learned:**
  - The two pairs with the largest |`f`| do not move the medians of `f`.
  - Written by Fable 5.2; prompts 1–8 were run by Opus 5.6.
