# DSP time and memory, release by release

Kept by the release review (`docs/QA.md`). Cycles a block (32 samples) on the unit's cost model:
instructions + 0.95 x (4 x L2 + 10 x DDR accesses), one voice sounding, less an idle frame
(`scripts/sharc_waverider_m5.py --steps rcost`). The frame is 666,667 cycles; an idle frame is
about 416,000 on the unit. A row is written only from a measurement, with its source.

## One voice, worst block

| release | FASCIA bell (strike) | CONTOUR 1 / 2 / 4 steps | SPALL dense | ORGAN every rank | DIGIDRUM | LIGATURE | SILT | SMEAR GRN | source |
|---|---|---|---|---|---|---|---|---|---|
| v0.27 tree (not released) | 87,800 (112,800) | 25,400 / 44,600 / 82,000 | 27,500 | 26,200 | 27,900 | 39,400 | 15,400 to 35,700 | about 70,000 | the build session's run, 2026-11-25; not re-measured by a review |

A slot with no note, same run: FASCIA 900, ORGAN 860, CONTOUR 1,570, SPALL 1,640, LIGATURE
2,560 instructions.

## Bytes to spare

| release | DSP upload (of 1,048,575 unpacked) | 2 MiB image | source |
|---|---|---|---|
| v0.27 tree (not released) | about 181 before FASCIA's walk shared the guard code, which gave about 2 KB back | reported as about 3.2 KB and as about 800 bytes the same day | the build session's notes, 2026-11-25; to be measured at the first review |

## Known places to give time back (2026-11-25)

- **CONTOUR**: a step is about 590 cycles (4 or 5 sines, 3 wraps, the surfaces). A table sine,
  or two sines at once on the SHARC's second element set.
- **FASCIA**: coefficients computed every block are about 30 % of a voice, the modes per sample
  about 33 %, the exciters about 16 %.
- **ORGAN, DIGIDRUM**: not yet profiled for this.

## The filter pass (ANALOG 2's filters, from v0.45), a slot a block

| release | SVF | LADR | OTA | DIOD | MS20 | no slot on a filter | source |
|---|---|---|---|---|---|---|---|
| v0.45 (rc, `cb82a2af`) | 9,041 | 7,425 | 7,638 | 9,697 | 9,062 | not measured in cycles; 956 run-mode steps | cycles: the build session's `rcost` (commit `9ae5219b`), not re-measured by the review; steps: the review's count in the model (`REVIEW-v0.45.md`, section 3) |

## JUNCTION, one voice, run-mode steps a block (from v0.46)

Instructions of the DSL program's run mode (`dnfw.junction.bench.Dsp.steps`), slot 0, note 60: **not cycles**
(no L2 or DDR weighting), so not to be set beside the rows above. Trigger block / the fifth block after it.

| release | KICK | SNARE | SNARE WIRE 127 | HAT | CLAP | CLAP REBD 127 CLMP 127 | CYMBAL | TOM | source |
|---|---|---|---|---|---|---|---|---|---|
| v0.45 (tag) | 39,209 / 23,979 | 57,473 / 40,063 | 57,253 / 38,734 | 72,250 / 51,760 | 62,775 / 44,287 | 63,301 / 44,357 | 87,352 / 69,293 | 47,136 / 29,495 | the review's count, 2026-12-04 (`REVIEW-v0.46.md`, section 3) |
| v0.46 (rc, `6b041c61`) | 39,464 / 24,224 | 57,736 / 40,313 | 61,014 / 42,294 | 73,055 / 51,283 | 63,035 / 43,302 | 67,433 / 46,897 | 87,618 / 67,922 | 47,397 / 29,746 | the same |
| v0.47 (rc, `857b97cc`) | 39,468 / 24,702 | 57,740 / 40,181 | 61,018 / 41,846 | 73,059 / 51,288 | 63,039 / 43,226 | 67,437 / 46,840 | 87,625 / 67,804; RING 97..127 (the plunk): 94,217 / 74,029; RING 127 TUNE 127 DEC 127: 94,606 / 74,081 | 47,401 / 29,746 | the review's count, 2026-12-04 (`REVIEW-v0.47.md`, section 3) |

DSP image, v0.46 (rc): 1,042,784 bytes of the 1 MiB (5,792 to spare), the build session's number (commit
`30b16eee`), not re-measured by the review.

FASCIA's object (`sharc_code.json`, bytes): v0.46 153,824, v0.47 155,064 (+1,240); the other objects unchanged. The upload's spare bytes were not measured by the v0.47 review (v0.46: 5,792, the build session's).

v0.48 (rc, `3a960ee6`), the review's count from `sharc_code.json` against `407ac2a5`, 2026-12-05: `perc`'s object
9,520 -> 10,676 bytes (+1,156: the age loop's two type tests, unrolled sixteen times), `fascia`'s 155,080 ->
155,440 (+360: the fade, the last samples, the stamp tests); the other objects unchanged. DSP image: 1,045,458
of 1,048,575 (3,117 to spare), the build session's number (commit `d994a5a0`), not re-measured by the review.
The leaf after every walk voice (`wr_fs_sub_gafters`, instructions counted in `fascia.asm`, not cycles): 7 for
the strikes before, 27 now for a machine that is not JUNCTION or SILT, 34 for one that is. No cycles and no
JUNCTION steps were measured for v0.48 (its voices' programs did not change).

v0.48 (rc, after its review's items taken, the build session's numbers, 2026-12-05): DSP image 1,045,562 of 1,048,575
(3,013 to spare): +104 for FORGIVE, AT and RUN in `gafters`, the stamp test once (O1), and `ramp`'s test of AT.

v0.49 (rc, `fe4ce2cd`), the review's count, 2026-12-05 (`REVIEW-v0.49.md`): DSP image 1,047,766 of 1,048,575
(**809 to spare**; the build session's number, commit `a0c2be6d`, not re-measured), after FASCIA's, CONTOUR's,
SPALL's and CONTACT's tables went over the link. Objects from `sharc_code.json` against `rc/v0.48` (`1f94db2b`):
`fascia` 155,544 -> 159,404 bytes (+3,860: HAT's pages 2 and 3, four `tables_in`), `route` 1,070 -> 1,530 (+460:
`deps`; 70 bytes of its room left, 79 of its 80 words used); the others unchanged. The route routine (`wr_rz`)
in the DSL's interpreter, executed steps (not cycles), v0.48 -> v0.49: no FX ran 545 -> 599; one FX track, no
routes 545 -> 1,278; one FX track and one route 1,516 -> 2,589; four FX tracks and four routes 2,953 -> 5,043;
sixteen FX tracks in one loop 545 -> 7,111. **No cycles and no JUNCTION steps were measured for v0.49** (HAT's
strike with its pages moved, and CYMBAL's with the new tests, are owed: the review's H-C3).

v0.48 METAL (rc `f94aadfa`, v0.49's work merged in), JUNCTION run-mode steps a block (`dnfw.junction.bench.Dsp.steps`,
slot 0, note 60; trigger block / the fifth after it), the build session's, 2026-12-05 (the v0.49 review's H-C3): HAT at
its defaults 74,248 / 52,356; HAT page 2 moved (AVAL 90, CAP 20, IND 110, BIAS 70, RES 100, CHAOS 80, LEAK 60, PROBE 127)
74,553 / 53,305; HAT page 3 moved (QNTY 30, POL 100, PULS 110, SLEW 60, MORPH 100, LAYER 80, MEM 127, DIFF 70)
74,432 / 52,227; CYMBAL RING 127 (the plunk, with the new tests) 95,278 / 75,172. HAT's EXPECT stays 120,000. Room: DSP
image 791 bytes, fascia.asm's L2 span 370, route.asm's room 34.

v0.49 (rc, the CPU release), cycles a block on the unit's cost model (`rprof`, RPROF_NOHOOK, JUNCTION's heavy panel
JN_PANEL; strike / ringing at block 40), the build session's, 2026-12-05, v0.48 METAL (`f94aadfa`) -> v0.49:

| type | strike | ringing |
|---|---|---|
| KICK | 52,453 -> 43,689 | 32,404 -> 24,570 |
| SNARE | 76,958 -> 63,305 | about 52,000 -> about 42,000 |
| HAT | 99,424 -> 80,463 | about 70,000 -> about 58,000 |
| CLAP | 85,085 -> 71,540 | about 65,000 -> about 53,000 |
| CYMBAL | 115,068 -> 93,622 | about 85,000 -> about 66,000 |
| TOM | 61,182 -> 49,599 | about 43,000 -> about 33,000 |

A JUNCTION slot with no note 4,993 -> 4,403. Bit for bit (the run mode against live.Voice). The network, its
probes, METAL's oscillators, the voice's copy in and out, the knobs and the rows in registers. ONESHOT ringing
20,834 -> 17,188 (the DT2 reader's coefficients from L2; its first block after power-on carries the one copy,
27,007). EXPECT from these (KICK 53,000 .. CYMBAL 126,000); JUNCTION_FLOOR 53,000. DSP image 1,046,942 of 1,048,575
before the knobs' fix (1,633 to spare).

v0.49 LEAN (rc, `a1e5e03e`), the second review's count, 2026-12-05 (`REVIEW-v0.49.md`, its first part): objects from `sharc_code.json` against v0.48 METAL (`f94aadfa`): `fascia` 159,374 -> 158,488 bytes (-886), `smp` 25,062 -> 25,136 (+74), the others unchanged; the image's room not counted (by the objects, near 1,603). **No cycle and no DSL step was measured by the review**; the cycles above are the build session's. Asked against measured on a strike (EXPECT over the row above): KICK 1.21, TOM 1.27, SNARE 1.31, CLAP 1.34, CYMBAL 1.35, HAT 1.39. From the model (`junction/live.py`): a voice is on for 100 ms where a CLAP at DEC 0 is heard for 32 and a closed HAT at DEC 0 for 69.

v0.50 DEADLINE (rc, `3579b93d`), the review's count, 2026-12-06 (`REVIEW-v0.50.md`): objects from `sharc_code.json` against `86091816` (v0.49 as released): `fascia` 158,472 -> 159,328 bytes (+856), `perc` 10,676 -> 10,738 (+62), the others unchanged; the image's room not counted. **No cycle was measured by the review** (no runner in its session), and the branch carries no cycles for v0.50: the deadline's own cost a sample and a mode (JUNCTION, SILT, FASCIA, `DEADLINE` on against off) and EXPECT against the strike are the build session's to add. From the model (`junction/live.py`): the step at a retrigger, KICK, MEM 0, rolls of 8 / 31 / 63 ms: 0.746 / 0.410 / 0.474 (v0.49's cut) -> 0.402 / 0.083 / 0.162 (the fade); a lone hit's largest step 0.027; the largest sample on a roll 0.9 -> 1.198 (CLAP, LAYER 127).

v0.50 DEADLINE (rc, `7531a909`), the review's second count, 2026-12-06 (`REVIEW-v0.50.md`, section 0): objects from `sharc_code.json` against `3579b93d`: `fascia` 159,328 -> 157,874 bytes (-1,454: `HALF_LEAF`, the deadline's shorter form), `smp` 25,146 -> 25,170 (+24), `perc` 10,738 unchanged; the ColdFire chunk and the image's room not counted. **No cycle was measured by the review**: `HALF_LEAF` adds a call and a return to every read of the frame copy in every FASCIA machine, and the branch carries no cost row for it; that row is the build session's to add.

v0.51 CLIP (rc, `e855ba9d`), the review's count, 2026-12-06 (`REVIEW-v0.51.md`): objects from `sharc_code.json` against `rc/v0.50` at `54b92236`: `fascia` 157,870 -> 158,172 bytes (+302), `smp` 25,170 -> 25,190 (+20), `pvmix` 656 -> 916 (+260, in a room of 1,104), `perc` 10,738 unchanged; all objects 213,506 -> 214,088 (+582); the ColdFire chunk and the image's room not counted. **No cycle was measured by the review** (no runner, and the unit tests could not be collected in its session). Counted from `pvmix.asm`, instructions not cycles: MASTER CLIP 20 a sample under the knee, 47 above it, 64 samples a block, 8 a block when off. Rows the build session owes: MASTER CLIP on (quiet, loud) in the stock's tail; a JUNCTION sounding block with MET's 39 more words copied in and out; the strike blocks' again / first are in `931be0d4`'s message (KICK 21,657 / 31,895 ... CYMBAL 47,014 / 61,094, run-mode steps).

v0.52 tree (`archive/v66` c1fd50e72), JUNCTION run-mode steps a block (`dnfw.junction.bench.Dsp.steps`, slot 0, note 60,
a fresh Dsp: the trigger block / the fifth after it), the build session's, 2026-12-07 (the v0.49 and v0.50 reviews'
H-C3), after v0.51's HIT_CACHE loops and v0.52's O2 (MET's cache words in L2): KICK 31,941 / 16,697; SNARE 42,669 /
26,469; SNARE WIRE 127 46,437 / 29,402; HAT 53,991 / 35,803; CLAP 47,952 / 28,683; CLAP REBD 127 CLMP 127 52,530 /
32,690; CYMBAL 61,138 / 43,008; CYMBAL RING 127 (the plunk) 67,305 / 48,814; TOM 36,979 / 19,530. Against v0.48 METAL's
HAT 74,248 / 52,356 and CYMBAL RING 127 95,278 / 75,172: about 27 % and 29 % fewer on the strike. Steps, not cycles.

## FASCIA 2, one voice with FDBK 60 and every colour, cycles a block less an idle frame (from 0.62-t16)

| release | BAR ring / strike | TINE | STRING | TUBE | COUPLED | MODAL, no colour | STRING, no colour | source |
|---|---|---|---|---|---|---|---|---|
| 0.62-t15 | 19,544 / 27,668 | 17,181 / 23,001 | 18,643 / 23,918 | 16,020 / 21,206 | 24,570 / 35,921 | 9,022 / 20,630 | 6,169 / 13,246 | the build session's `rprof` (`docs/stability/fascia2-late-feedback.md`, 2026-12-25); not re-measured by the review |
| 0.62-t16 (rc, `8faca300`), three tube tones | 17,507 / 26,344 | 15,298 / 21,807 | 17,528 / 23,428 | 15,501 / 21,285 | 20,684 / 32,702 | 8,188 / 19,407 | 6,243 / 13,314 | the same |

## SMEAR, one voice, `rcost`'s worst block less an idle frame, cycles

| release | VOC, PLAY | GRN | |
|---|---|---|---|
| 0.62-t15 (`1f3bfcb4`) | 27,838 | 56,941 | no deadline inside its block |
| 0.62-t16 | 28,637 | 58,581 | the deadline read every four samples: 2.9 % |

## Notes lost in the two test patterns, 1,000 blocks each, one run each, the corrected `lsoak` (0.62-t16: trial BL in)

| release | 8 tracks, 48 notes: effects at rest / in use | 12 tracks, 72 notes: at rest / in use |
|---|---|---|
| 0.62-t15 | 0 / 2 | 8 / 15 (5 never heard) |
| 0.62-t16 before STRIKE_TO_HARD | 0 / 5 | 3 / 12 (none never heard) |
| 0.62-t16 | 0 / 3 | 3 / 13 (none never heard) |

Neither pattern has a sample track. The third (2026-12-26, `replay/pat_mix.json.xz` on the bench: the 8-track one with ONESHOT, GRID and SMEAR on tracks 1, 5, 7),
effects in use, 48 notes, one run each:

| build | lost (never heard) | ONESHOT and GRID | SMEAR | worst end (line 318,667) |
|---|---|---|---|---|
| 0.62-t16 | 15 (12) | 0 of 12 heard | 6 of 6, 7 blocks late | 295,711 |
| `wip/smp` 81e7f1e6 (SMP_FIT, SMR_FIT) | 3 (0) | 12 of 12 on their block | 6 of 6, 0 or 1 block late | 294,116 |

FASCIA's MORPH on an LFO (every block, 12 MODAL voices at once): 11,000 cycles a block in all, about 900 a voice; nothing while it stands still.

0.62-t18 (rc, `3cf235f6`), the review's count, 2026-12-27 (`REVIEW-v0.62-t18.md`): objects from `sharc_code.json` against `rc/v0.62-t17` at `3062d49b`: `chrest` new, 396 bytes; `fascia` 126,782 -> 127,282 (+500), `perc` 10,868 -> 10,932 (+64), `smp` 24,034 -> 24,054 (+20), the others unchanged; +980 in all (against the released source `b25b5fe9`: `chrest` +396, `fascia` +350, `perc` +122; +868). The image's room not counted. **No cycle was measured by the review.** Quoted from the tree: stock's track chain at rest 11,100 to 14,500 instructions a block fewer, and its one-pole in one loop 17,200 to 20,500 fewer (`2a3260f0`, `471a2e62`); STRATA's default panel 9,313 -> 7,481 instructions (`c396f392`). Notes lost, the build session's forecast (`TAKEN-v0.62-t18.md`: seed 1, 998 blocks, effects in use, stock's tail set 22,000 less, the emulator only): 8 busy tracks 0 of 48 (0.62-t17: 7), 8 with two sample tracks 3 of 48 (6), 12 busy tracks 15 of 72 (29); worst end 317,508 of 340,667.

0.62-t18 (rc, `94693113`), the review's second count, 2026-12-27: objects from `sharc_code.json` against `3cf235f6`: `smp` 24,054 -> 24,246 (+192), `fascia` 127,282 -> 127,400 (+118), the others unchanged; +310 (against `rc/v0.62-t17` at `3062d49b`: +1,290). The image's room not counted. **No cycle was measured by the review.** Quoted from the tree: JUNCTION held, KICK 11,895 -> 10,759 cycles a block, HAT 19,129 -> 17,993 (`BACK_LEAN`, `COPY_TWO`, `junction2-plan.md` 1g, 1h); SILT's note block 14,382 (22,592 with two clearing steps on it; 0.62-t17 14,222). Notes lost, the build session's (`SCOREBOARD.md`, seed 1, 998 blocks, the emulator only): 12 tracks 14 of 72 with `BACK_LEAN` (15 before), 8 with two sample tracks 3 of 48. Measured by the review, on STRATA's model: EROD's clicks in a slow attack 0.0 dB against 0.62-t17, -9 dB after it at EROD 110 (`docs/qa/data/t18_ero_attack_clicks.txt`).

0.62-t18 (rc, `d2a8e8bd`), the review's third count, 2026-12-28: objects from `sharc_code.json` against `94693113`: `fascia` 127,400 -> 127,318 (-82), the others unchanged (against `rc/v0.62-t17` at `3062d49b`: +1,208). The image's room not counted. **No cycle was measured by the review.** Counted (`docs/qa/data/t18_shift_census.py`): shifts by an immediate, 694 to the right, all with the sign in the upper four bits (0.62-t17: 691 and one without, beside a store: the STRATA stop), 924 to the left. Quoted from the tree: SILT's waiting block 18,439 to 18,464 cycles on `dlall`'s clock (`TAKEN-v0.62-t18.md`).
