# DSP time and memory, release by release

Kept by the release review (`docs/QA.md`). Cycles a block (32 samples) on the unit's cost model:
instructions + 0.95 x (4 x L2 + 10 x DDR accesses), one voice sounding, less an idle frame
(`scripts/sharc_waverider_m5.py --steps rcost`). The frame is 666,667 cycles; an idle frame is
about 416,000 on the unit. A row is written only from a measurement, with its source.

## One voice, worst block

| release | FASCIA bell (strike) | CONTOUR 1 / 2 / 4 steps | SPALL dense | ORGAN every rank | DIGIDRUM | LIGATURE | SILT | SMEAR GRN | source |
|---|---|---|---|---|---|---|---|---|---|
| v0.27 tree (not released) | 87,800 (112,800) | 25,400 / 44,600 / 82,000 | 27,500 | 26,200 | 27,900 | 39,400 | 15,400 to 35,700 | about 70,000 | the build session's run, 2026-11-25; not re-measured by a review |
| v0.28 (frozen 66bffc8) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.28, 2026-11-26: no bench in its session, so no cell is filled. The build session's own figures for this release are in its commits (the master reverb 43,263 -> 28,581 cycles a block, 86865c2; ONESHOT and GRID 30,800 at worst, SMEAR 21,000 to 27,000, ee7b1e7) and were not measured again |
| v0.29 (frozen 073a80f) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.29, 2026-11-27: no SHARC emulator in its session. The build session's own figures are in its commits (the master reverb 28,581 -> 26,575 cycles a block, cc9107b; DIGIDRUM struck, by type: BD 27,977, SD BASIC 25,046, SD VINTAGE 48,798, CP 39,751, CY 39,711, PC 23,132, 9a19abe) and were not measured again |
| v0.30 (frozen 0dc29eb) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.30, 2026-11-28: no SHARC emulator in its session. The build session gives no new cycle figure for this release in its commits; the mono scan's size in the DSL's steps is in `REVIEW-v0.30.md` |
| v0.32 (frozen decd41a, v0.31 inside it) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.32, 2026-11-28: no SHARC emulator in its session. The build session's figures are in its commits (fstress B: the frame run to 0.96, then 0.56 with EASE_AT, decd41a) and were not measured again |
| v0.33 (frozen 8c9a77f) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.33, 2026-11-29: no SHARC emulator in its session. CHORUS (new): 6,985 of the DSL's steps a block (not the unit's cycles), 19,386 on a track's first block, 933 for a slot with no note (`docs/qa/v0.33/chorus_cases.py`); its cycles on the unit's model are printed by the runner's `chorus` step and are in no commit |
| v0.35 (frozen 1fb1870) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.35, 2026-11-29: no SHARC emulator in its session. CHORUS in the DSL's steps (not the unit's cycles): 6,863 a block, 19,274 on a track's first block, 19,171 on the block after the guard left it out once (the line's clear, 12,306). `rcost` has a CHORUS line from this release: its figure is the build session's |
| v0.35 KEEP (frozen c012075) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.35 KEEP, 2026-11-30: no SHARC emulator in its session. CONTOUR in the DSL's steps a held block at C3 (not the unit's cycles): 12,098 with FDBK 0, 12,551 with FDBK 4 until rescued, 12,486 after; with the rescue's watch switched off 12,024 and 12,027 (`docs/qa/v0.35/keep_contour_steps.py`) |
| v0.36 ROOM (frozen e9fc3a6) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.36, 2026-11-30: no SHARC emulator in its session. No SHARC file differs from `rc/v0.35` at `065ba3a` (`git diff --stat` over `csrc/waverider/sharc` and `sharc_code.json`: empty), so the DSP's costs are that tree's, whatever they are |
| v0.37 SAY (frozen c9b4046) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.37, 2026-11-30: no SHARC emulator in its session. No DSP file differs from `rc/v0.36` at `4929a12` (`git diff --stat` over `csrc/waverider/sharc`, `sharc_code.json`, `src/dnfw/fascia`, `perc`, `sampler`: empty), so each cell is v0.36's by construction |
| v0.38 TELL (frozen 7405e7b) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.38, 2026-11-30: no SHARC emulator in its session. No DSP file differs from `rc/v0.37` at `c9b4046` but a name in a comment (`perc/program.py`, `sampler/program.py`, `sampler/machines.py`); the upload is the same size to the byte, so each cell is v0.36's by construction |
| v0.39 HOLD (frozen 4d11ba4) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.39, 2026-11-30: no SHARC emulator in its session. FASCIA in the DSL's steps (not the unit's cycles), the init patch at C4, `docs/qa/v0.39/fsc_steps.py`: a ringing block 49,127 (v0.38 at `b1b7ed0`: 48,113), the strike's block 60,542 (59,522), a slot with no note 218 (212). No other engine's DSP file differs from `b1b7ed0` |
| v0.41 (`rc/v0.41` at 102a8fc) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the review of v0.41, 2026-12-01: no SHARC emulator in its session. The build session's figures, in its commit `102a8fc` (`rprof`, `RPROF_NOHOOK`: the runner's hooks out, so not comparable with the rows above), not measured again: ORGAN 20,098, CONTOUR 24,712, SPALL 25,873, DIGIDRUM's light types at most 19,831, SD VINTAGE 31,183, CP 23,454, CY 32,398; STRATA (new, no column yet) 93,367 at its heaviest strike. The guard's floors from this release: `LIGHT_FLOOR` 30,000, `DGD_HEAVY` 37,000, STRATA, FASCIA, SILT and LIGATURE on `FLOOR` 60,000 |
| v0.41 (`rc/v0.41` at e34ead9) | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured | the second review of v0.41, 2026-12-01: no SHARC emulator in the run. The strike floors are now FASCIA 108,000, STRATA 108,000, LIGATURE 44,000, SILT 30,000, DIGIDRUM's heavy 38,000 (the build session's rprof x 1.15) |

A slot with no note, same run: FASCIA 900, ORGAN 860, CONTOUR 1,570, SPALL 1,640, LIGATURE
2,560 instructions.

## Bytes to spare

| release | DSP upload (of 1,048,575 unpacked) | 2 MiB image | source |
|---|---|---|---|
| v0.27 tree (not released) | about 181 before FASCIA's walk shared the guard code, which gave about 2 KB back | reported as about 3.2 KB and as about 800 bytes the same day | the build session's notes, 2026-11-25; to be measured at the first review |
| v0.27 (3118908) | 1,951 (1,046,624 unpacked) | not measured | the v0.28 review's addendum, 2026-11-26: `dnfw mods apply` on the stock OS 1.11 gave the released file (sha256 3b987e6c...); `safety.preflight`'s DSP size line |
| v0.28 (frozen 66bffc8) | 5,949 (1,042,626 unpacked) | not measured | the same, on this tree's build (sha256 a69ae35d..., not gated here). MAIN OS unpacks to 3,495,576 bytes, 660 more than v0.27's |
| v0.27 (3118908) | 1,951 | 796 to spare (2,096,356 of 2,097,152) | the review of v0.29, 2026-11-27: the same build again (sha256 3b987e6c..., the released file); `safety.preflight`'s image line |
| v0.28 (9b5e2c3, `rc/v0.28` as gated) | 5,889 (1,042,686 unpacked) | 1,604 to spare (2,095,548) | the same, on this tree's build (sha256 9572904e..., not gated here) |
| v0.29 (frozen 073a80f) | 5,137 (1,043,438 unpacked) | 1,806 to spare (2,095,346) | the same (sha256 7ce19eb6..., not gated here) |
| v0.30 (frozen 0dc29eb) | 5,013 (1,043,562 unpacked) | 1,200 to spare (2,095,952) | the review of v0.30, 2026-11-28: `dnfw mods apply` on the stock OS 1.11 (sha256 c786acf4..., not gated here); `safety.preflight`'s lines |
| v0.32 (frozen decd41a) | 1,967 (1,046,608 unpacked) | 3,220 to spare (2,093,932) | the review of v0.32, 2026-11-28: `dnfw mods apply` on the stock OS 1.11 (sha256 84989e76..., not gated here); `safety.preflight`'s lines |
| v0.33 (frozen 8c9a77f) | 1,191 (1,047,384 unpacked) | 1,301 to spare (2,095,851) | the review of v0.33, 2026-11-29: `dnfw mods apply` on the stock OS 1.11 (sha256 12c0879c..., not gated here); `safety.preflight`'s lines |
| v0.35 (frozen 1fb1870) | 1,135 (1,047,440 unpacked) | 1,301 to spare (2,095,851) | the review of v0.35, 2026-11-29: `dnfw mods apply` on the stock OS 1.11 (sha256 f31d60b5..., not gated here, not kept); `safety.preflight`'s lines. v0.34 was not built by its review |

## Our DSP code as assembled

The bytes of each stage's parcels in `src/dnfw/waverider/sharc_code.json` (`object_parcels_be`), counted from the
committed file. It is the code before packing, not the room left in the upload: it shows which stage grew.

| release | perc | smp | fascia | smear | mverb | every stage | source |
|---|---|---|---|---|---|---|---|
| v0.27 (3118908) | 9,568 | 23,642 | 145,210 | 6,104 | 4,734 | 190,526 | counted by the review of v0.28, 2026-11-26 |
| v0.28 (frozen 66bffc8) | 9,202 | 23,682 | 142,584 | 6,144 | 3,668 | 186,548 | the same count |
| v0.28 (9b5e2c3) | 9,202 | 23,722 | 142,576 | 6,172 | 3,668 | 186,608 | counted by the review of v0.29, 2026-11-27 |
| v0.29 (frozen 073a80f) | 9,202 | 23,746 | 142,708 | 6,724 | 3,712 | 187,360 | the same count |
| v0.30 (frozen 0dc29eb) | 9,202 | 23,746 | 142,708 | 6,848 | 3,712 | 187,484 | counted by the review of v0.30, 2026-11-28 |
| v0.30 (3e8ba58, as tagged) | 9,296 | 24,142 | 142,992 | 6,848 | 3,712 | 188,258 | counted by the review of v0.32, 2026-11-28 (the released tree, after the freeze) |
| v0.32 (frozen decd41a) | 9,296 | 24,210 | 144,940 | 6,848 | 3,712 | 190,274 | the same count (fascia +1,948: CONTACT, the guard's strikes, easing and mark; smp +68) |
| v0.33 (frozen 8c9a77f) | 9,296 | 24,232 | 144,908 | 6,848 | 3,712 | 190,264 | the same count (the room pass -3,844 as its commit says; CHORUS and v0.32's review fixes back in: fascia -32 net; smp +22) |
| v0.34 (frozen 165d333) | 9,434 | 24,246 | 144,984 | 6,848 | 3,712 | 190,492 | the same count, by the review of v0.34, 2026-11-29 (+228: perc +138 the turn loop, fascia +76 and smp +14 `LASTSKIP` in `guard.skipped` and CHORUS's NaN test); the file was not built, so the upload's bytes to spare are not in the table above |
| v0.35 (frozen 1fb1870) | 9,296 | 24,232 | 144,964 | 6,848 | 3,712 | 190,320 | the same count, by the review of v0.35, 2026-11-29 (-172 on v0.34 as frozen: perc and smp v0.33's again with fair turns off; fascia -20: `once_a_block` for CHORUS and CONTACT and the line's clear, less WID's 254 from the mono chorus); the file was not built |
| v0.35 KEEP (frozen c012075) | 4,523 (1,044,052 unpacked) | 1,099 to spare (2,096,053) | the review of v0.35 KEEP, 2026-11-30: `dnfw mods apply` on the stock OS 1.11 (sha256 1d6ec425..., not gated here, not kept); `safety.preflight`'s lines. v0.34 STEADY (b81eee8), by its review on `qa/v0.34`: 4,739 and 1,604 |
| v0.34 (`rc/v0.34` at ac7ad33) | 4,739 (1,043,836 unpacked) | 1,301 to spare (2,095,851) | the review of v0.36, 2026-11-30: `dnfw mods apply` on the stock OS 1.11 (sha256 ac39d179..., not gated here, not kept); `safety.preflight`'s lines |
| v0.35 (`rc/v0.35` at 065ba3a, after the KEEP review's items) | 4,541 (1,044,034 unpacked) | 796 to spare (2,096,356) | the same (sha256 fae31f5e...). MAIN OS 3,496,480 unpacked, 1,273,336 stored |
| v0.36 ROOM (frozen e9fc3a6) | 4,541 (1,044,034 unpacked) | 1,200 to spare (2,095,952) | the same (sha256 f0b2d278...). MAIN OS 3,480,864 unpacked (-15,616: the tables kept once), 1,272,916 stored (-420). The image's count moves in packets of 101 bytes: 11 to spare, v0.34 had 12. At `68901b5` it was 1,402 (its message); `bc1f2bd` took two packets |
| v0.37 SAY (frozen c9b4046) | 4,541 (1,044,034 unpacked) | 998 to spare (2,096,154) | the review of v0.37, 2026-11-30: `dnfw mods apply` on the stock OS 1.11 (sha256 a7d6fa5f..., not gated here, not kept); `safety.preflight`'s lines. DSP upload stored 670,344, as v0.36. Nine packets of 101 bytes to spare (v0.36: eleven) |
| v0.38 TELL (frozen 7405e7b) | 4,541 (1,044,034 unpacked, 670,344 stored) | 897 to spare (2,096,255) | the review of v0.38, 2026-11-30: `dnfw mods apply` on the stock OS 1.11, not gated, not kept. The same run at `65ff1d1` (v0.37 as gated from): 897; at `c9b4046`: 998 |
| v0.38 as taken up (`b1b7ed0`) | 4,541 (1,044,034 unpacked, 670,344 stored) | 695 to spare (2,096,457) | the review of v0.39, 2026-11-30: `dnfw mods apply` and `dnfw preflight` on the stock OS 1.11, not gated, deleted |
| v0.39 HOLD (frozen 4d11ba4) | 3,499 (1,045,076 unpacked, 670,600 stored) | **392 to spare** (2,096,760) | the same run. FASCIA's object 141,420 to 142,442 bytes; the C chunk 202,864 to 202,928 |
| v0.41 (`rc/v0.41` at 102a8fc) | 9,334 | 24,272 | 151,146 | 6,888 | 3,712 | 196,620 | counted by the review of v0.41, 2026-12-01 (`rc/v0.40` at 3898958 by the same count: 9,334 / 24,272 / 142,648 / 6,888 / 3,712, every stage 188,122). fascia +8,498: STRATA, the quiet rest, ORGAN's glide and bound. The file was not built, so the upload's and the image's bytes to spare are not in the table above; by `dsp.py`'s own comment STRATA took the upload past 1 MiB and LIGATURE's patches moved to the link to make room |
| v0.41 (`rc/v0.41` at e34ead9) | 9,494 | 24,282 | 151,498 | 6,888 | 3,712 | 197,142 | the second review of v0.41, 2026-12-01: the row above plus the change in each stage's `object_parcels_be` from 102a8fc to e34ead9 (perc +160: the FX machines' loop in `mnm_ages`; fascia +352: the guard's floor and OFF tests, the quiet rest's word, STRATA's end; smp +10). Not built, no cycle measured. |

The ColdFire's C chunk (`c_chunk` in `src/dnfw/mods/waverider_code.json`): 216,272 bytes at v0.27, 217,152 at
v0.28; the 192-byte glass chunk is gone.
216,416 at v0.29 (RUBBER's page code out).
217,532 at v0.30 (+1,116: the buffers' overviews, the step lag, keys first, TEMPO + YES, the leaner ISR hooks).
218,924 at v0.30 as tagged, 211,964 at v0.32 (the `code` of `c_chunk`, counted by the review of v0.32: RIFT's dead PERC and
Monomachine tables and code out, CONTACT's page in).
215,772 at v0.33 (+3,808: CHORUS's page, formatters and logo; counted by the review of v0.33).

The sample machines' L2 span (24,576 bytes, `dsp.SMP_L2_SPAN`) at v0.29: smp 23,746 and pvmix's room 744, 86 bytes
left (computed from the count above). At v0.30 the same: smp.asm and pvmix did not change.

## Known places to give time back (2026-11-25)

- **CONTOUR**: a step is about 590 cycles (4 or 5 sines, 3 wraps, the surfaces). A table sine,
  or two sines at once on the SHARC's second element set.
- **FASCIA**: coefficients computed every block are about 30 % of a voice, the modes per sample
  about 33 %, the exciters about 16 %.
- **ORGAN, DIGIDRUM**: not yet profiled for this.
- **The master reverb** (2026-11-26, the review of v0.28): 42 line addresses are computed for every sample
  (counted in `mverb.asm`), 38 of them at a delay that does not change within a block. See
  `REVIEW-v0.28.md`, "Optimizations".
- **SMEAR's mono scan** (2026-11-27, the review of v0.29): it runs on every block, 386 steps of its program with
  no SMEAR track (the DSL's steps, not the unit's instructions); one test of the frame's trigger word would skip
  it on every block without a note. See `REVIEW-v0.29.md`, "Optimizations".
- **SMEAR's mono scan, again** (2026-11-28, the review of v0.30): the rule on state compares every pair of voices
  on every block a SMEAR voice is on: 605 steps of its program with one track sounding, 1,666 with four, 8,338
  with sixteen, no note played (v0.29: 387, 390, 402; the DSL's steps, not the unit's instructions). Fades that
  could not run kept in FADE until they do would let the scan run on trigger blocks only. See `REVIEW-v0.30.md`.
- **The voice order** (2026-11-29, the review of v0.34): `perc.program.mnm_ages` runs on every block: 1,717 steps of its
  program with nothing of ours on a track, 6,885 with sixteen (v0.33: 1,566 and 6,734; the DSL's steps, not the unit's
  instructions). v0.34's turn loop is 151 of them on every block; one test of `LASTSKIP` would skip it whenever nothing
  was left out. The sort itself (sixteen keys each compared with sixteen, unrolled) is the rest. See `REVIEW-v0.34.md`.
- **CHORUS's line cleared in one block** (2026-11-29, the review of v0.35): `chorus.program.HG.line_clear` writes the
  line's 4,100 DDR words on the block a track renders again after any gap: 12,306 steps of its program on top of a
  block's 6,863 (first block, with `track_init`: 19,274; the DSL's steps, not the unit's instructions). It also runs
  when the guard left the voice out for one block. Cleared only on a note's block, and then only the span the taps
  reach or spread under the start-up fade, would give most of it back. See `REVIEW-v0.35.md`, B1.
- **The voice order, v0.35**: 1,566 steps with nothing of ours, 6,718 with sixteen held (fair turns off: v0.33's).
- **FASCIA's end test** (2026-11-30, the review of v0.37): the init patch's voice is held to 5.35 s; its output's peak in the half second to 4.5 s is -65.5 dB and to 5.0 s -77.0 dB (`live.py`, C4, velocity 127). The test is on the bodies before the VCA at -100 dB. A voice that feeds itself (any FDBK from 8, XMOD TRADE) never ends and costs its block until the track's next note. See `REVIEW-v0.37.md`, F-B1 and F-C3.
- **CONTOUR's voice has no end** (2026-11-30, the review of v0.38): `contour/program.py` clears `on` only when the guard steals the voice; a slot that has played renders its block (25,400 cycles at one step by the v0.27 tree's figure, not measured since) after the track's envelope has closed. Not measured: one `rcost` run after ten notes on ten slots would say. See `REVIEW-v0.38.md`, N-B3.
- **FASCIA's bound, v0.39** (2026-11-30, the review of v0.39): a second walk of every mode of both bodies on every block of every voice (`fascia/program.py`, after `post`), 1,014 of the DSL's steps a ringing block (+2.1 %), beside the fault walk that reads the same states; `live.py`'s `COST` has no term for it. One walk and both tests on its result would give most of it back. A loop that holds itself under SAT (XMOD TRADE, FDBK 64, COUP 127: state about 650) is still never ended. See `REVIEW-v0.39.md`, H-B1 and H-B2.
- **SPALL's voice has no end** (2026-11-30, the review of v0.39): `spall/program.py` clears `on` only when the guard steals the voice; with DENS 0 the voice is at -150 dB within a quarter second and still renders. Not measured on the unit's model. See `REVIEW-v0.39.md`, S-B3.
- **v0.39 at `5b94816`** (2026-11-30, the review's third firing; the DSL model's steps, not the unit's cycles): FASCIA's bound and fault on one walk, a ringing init block 49,127 to 48,193 (v0.38: 48,113). CONTOUR's init block 12,490 to 11,050 (the surface's tree, no drift sine at DRFT 0, the feedback product once). LIGATURE's DUST with A not connected 19,561 to 18,602; CDIV -105 at a negative RATIO, +23 at a positive one. SILT -2,531 on a block whose pulse runs, +32 on the init patch's (no pulse). All bit-exact to the programs before them, 221 cases. The image: 31,096 bytes under the limit (the start-up animation out; was 392); the DSP upload: 3,619 to spare (was 3,499). See `REVIEW-v0.39.md`, section 8.
- **v0.40 at `ff2fb2d`** (2026-12-01, the review of v0.40; the DSL model's steps and its memory accesses, not the unit's cycles; est. = steps + 4 L2 + 8 DDR, this review's own): a held block, v0.39 (`be66ef3`) to v0.40: FASCIA init 48,209 steps / 2,527 L2 to 43,533 / 1,477 (est. 59,853 to 50,977); ORGAN init 9,955 / 649 to 9,717 / 141 (est. 14,607 to 12,337); DIGIDRUM BD 14,543 / 1,776 to 15,043 / 245 (est. 22,159 to 16,535), SD VINTAGE 23,669 / 3,796 to 24,169 / 245 (est. 39,365 to 25,661); SILT's pulse block est. 29,083 to 28,557; LIGATURE on a wired slot est. 53,738 to 52,777 held, 58,831 to 59,729 on its strike. All bit-exact to v0.39's programs and to `live.py`, 48 cases. The guard's floors (36,000, 60,000, 62,000) were not re-measured for it. The image and the DSP upload: not measured (nothing built). FASCIA's L1 span: 0 words free (the return words end at `REGION`'s end; 25 of 28 used). **An ORGAN voice has no end** (est. 12,300 to 22,200 a block for a track that played once). See `REVIEW-v0.40.md`, V-B1, V-C2, V-C3, O-B3.
- **STRATA ends by the track's silence, not its own** (2026-12-01, the review of v0.41): `strata/live.py` multiplies each partial's `lvl` down for ever and never clears `on`; the voice costs its whole block until the quiet rest ends it (64 blocks under -96 dB after the AMP). Ending it when its own levels are gone (not held, `amax` under about 2^-24) gives the slot back 43 ms and a chain sooner, and closes the model's NaN in the tail (`REVIEW-v0.41.md`, S-C1). Not made.
- **STRATA's own end waits for nothing** (2026-12-01, the second review of v0.41): taken as S-C1, the end reads one block's loudest target, so with SPRD wide and DETH short it ends the voice between two partials' births (DETH 0, SPRD 127: at 0.21 s, with 2.0 s of sound to come). `t > sprd + atk` and `ia` 0 under `END_LEVEL` mend it in the model (`REVIEW-v0.41.md`, 2-S1); the voice then costs its block to `sprd + atk` after the note.
- **v0.42 at `d3926e4`** (2026-12-02, the review of v0.42; read only: the bench, the stock files and the Machinedrum file were not in the session, so nothing was run and no cost was measured). The build session's own figure (commit `63163f49`): the DSP image 1,047,188 B, back under the 1 MiB upload buffer by moving SILT's and CHORUS's tables to the link; that leaves under 1.5 KB, and it is the second release running that had to move tables out to fit. New DSP work each idle packet: a 16-slot loop and four words for units 23..42 (`sampler/program.py`, `tdm_tx`), not measured. See `REVIEW-v0.42.md`.
- **v0.42 at `d3cf624`** (2026-12-02, the third pass: VESSEL in STRATA's place; the models ran, the runner did not, so no cost was measured). The build session's own figures (`fascia/program.py:145`): VESSEL's heaviest strike 51,530 and about 50,300 ringing, `VESSEL_FLOOR` 60,000, against STRATA's 93,367 and 108,000. That panel leaves ATCK and HAMR out (`REVIEW-v0.42.md`, V-B4), so the strike figure is not yet VESSEL's worst. VESSEL's tables (0x6c0 B) and its bank (12,000 B) go over the link, not into the upload.
