# v0.52: the review's items, and the earlier reviews' deferrals taken up

| item | decision | how / why |
|---|---|---|
| v0.51 X-B1: fact 13's control | taken | `smp_place_skip` bit 2 (set by the gate only) counts other projects' lists as v0.38..v0.49 did; fact 13 now also requires that rule to see the other list's take (room 512 bytes where the new rule has 32.9 MB) |
| v0.50 2K-B4: the trace of `rectrig.c`'s save | taken (trace) | FLEX and REC-trig takes are RAM only, in the DSP's buffer directory (SM.BUF_DIR), never in the pool's directory and never on the +Drive until FUNC + YES saves one into a pool slot below REC_FIRST, which is then an ordinary recording with a LIBID. The slots from REC_FIRST up are the recorder's own; `smp_area_leave` gives them id 0, so they stay as they are and play only while their sum checks. A load and a power-on keep them alike. The manual's line on buffers: a take not saved with FUNC + YES is gone at power-off |
| v0.50 2K-B3 / v0.51: TAKES COMING BACK on the sample pages | taken | the recorder's NO ROOM says TAKES BACK while takes come back |
| RIFT-S-1 (the owner, 2026-12-06) | taken | the slice keys in order when the keyboard is folded in C chromatic (`slc_keynotes`; slicefine 8, 8b, 8c); stock's hidden SLICES trig mode stays hidden (docs/slices-trigmode.md) |
| v0.50 D-B1.1, v0.51 X-B1 "0 at K2 SAFE" | taken | dcrush: a 0.5 P tail beside 0.29 P (ends 320,685 against 291,668 + 41,666), KILLS 0 at K2 SAFE checked |
| v0.50 X-C2 sstress 0.8 P | taken | 0.70 P (measured 0.645), under the deadline's 0.75 |
| (found here) the gate's reuse missed a step's own script | taken | the tracer starts after the interpreter opened its script, so `sharc_waverider_m5.py` was never an input of a SHARC part: a check added to the runner was "reused" without running, whenever the DSP image a part reads was unchanged. Every .py/.json a step's commands name is now hashed into its record; a key marker retires the old records. Earlier releases: a reused part had passed on a byte-identical DSP image, so no build cleared on an untested image; but a check new in that release's runner could have gone unrun |
| v0.50 X-B1: HARD's two formulas | taken | dcrush reads the guard's HARD, LIMIT and TAIL words after every case: HARD is max(LIMIT, P - TAIL - P/16) with a tail (0.29 P, 0.50 P) and max(LIMIT, P - P/4) with none, never under LIMIT |
| v0.50 X-B1: RETRIG_FADE against its control | taken | `test_v052_retrig_fade_against_its_control`: KICK retriggered every 31 ms steps 0.011 with the fade, 0.344 with v0.49's cut (the control); TOM 0.003 against 0.097 |
| v0.50 X-B1: FAST_COEFFS off | taken | `test_v052_fast_coeffs_off_is_bit_exact_too`: the compiler's pass 1 equals the model on two audition patches, as the register pass does. DEADLINE is emit only; its off position is the bit-for-bit SHARC steps' (they run with the check never firing) |
| v0.49/v0.50 H-C3: JUNCTION's numbers | taken (steps) | LEDGER: every type's trigger block and fifth block in run-mode steps on the v0.52 tree; cycles on the runner's `rcost` still owed |
| (found at v0.50's publish) the DSP objects could be stale | taken | v0.50's commit held mverb.asm from before HALF_LEAF; the laptop's gate regenerates every object before building, so the gated file (b6cbc0c7) differed from a plain apply of 54b92236 and v0.50 was published from eb4d803cb (the same tree with its objects regenerated, which builds the gated file byte for byte). code-fresh now runs every generator and fails on a changed object (its first run on this tree failed on mverb: the control); v0.51's rc (e473efa65) and this tree have the fresh objects |
| Q-R-3 HAT page 4 (QA's second option) | taken (manual) | measured in the model: at PROBE 100 page 4 moves HAT by -18 to -56 dB (JUNC, RAIL nothing); at PROBE 127 INJ -2.2 dB, BEHV -4.8, TOPO and QUAL -13.1, PICK -27.9. The manual now says so. Making page 4 drastic on HAT itself waits on the owner (pages 2 and 3 first, as he said) |
| v0.49 2K-B1 TOM's LAYER dead | taken | TOM's LAYER raises the nodes' swing (pv, x 1 at 0 to x 4 at 127; `tables.MODS_V052_TOM`): rms 0.138 -> 0.355, the -40 dB tail 1.49 -> 2.0 s, centroid 317 -> 543 Hz, peak 0.65. LAYER 0 sample for sample as before (test); `test_v049_layer_slew_pol_are_heard` now holds all twelve; runner junction and dstress pass. Render sent to the owner |

## The v0.52 review (`qa/v0.52`, REVIEW-v0.52.md)

| item | decision | how / why |
|---|---|---|
| N-B1 a note-off on a left-out block is lost | taken | `guard.KEPT_OFF` (0x2DE164): `skipped()` keeps the slot's bit of the frame's note-off word, `keep_triggers()` ORs it into the next block's word and clears it, as KEPT does the note-ons. qr12: SILT on track 0 released at block 60 under the others' load rests (K 1, K 2 SAFE and LOOSE, K 3). No step for the off position (it is v0.51) |
| Q-B1 qr12 cannot find a steal; OFF and K 3 not run; no note-off; no control | taken | the other tracks strike for 80 blocks (36..115); K 1 SAFE, K 2 SAFE and LOOSE, K 3 SAFE and OFF; a tapped SILT. Run on v0.51's rule it showed the reporters' symptom at K 2: the held FASCIA pad stolen at 64 and silent for 100 blocks, long after the others stopped. Hence G-Q12 below. The control is that run (its rows in this file's commit message) |
| (found by Q-B1's step) a held walk voice stolen for the rest of its note | taken | `guard.STEAL_AT` 64 -> 1 << 30: a walk voice left out keeps its note and comes back when the frame has room (SHORT_STAMPS keep STEAL_SHORT; the deadline still ends a voice that would overrun). qr12 holds the pad's and STRATA's held notes back by themselves at K 1 and K 2 |
| T-B1 a TOM saved with LAYER up gets louder | taken | the line in the manual and the release notes |
| S-C1 below the middle octave, sixteen dead keys | taken (clamp) | below the middle the keys play slices 1..16; slicefine 8 checks an octave down |
| G-C1 ping not in code-fresh | taken | the generators listed in the laptop workflow's order with ping, held against `scripts/gen_*_asm.py` (less cz, gran, rings) by an assert; the bench's workflow runs ping's too |
| G-C2 no standing control; the tree rewritten | taken in part | the message says the tree now holds the regenerated objects; the standing control deferred (v0.53) |
| S-C2 two NO ROOM strings that cannot appear | taken | HELD[1] and HELD[3] are UNLOAD ONE and FLEX BUFS |
| S-C3 `smp_place_skip` in the fuzz list | deferred (v0.53) | with the fuzz's never-changes list |
| item 6: counters for steals, KEEP_MAX drops, kept note-offs | deferred (v0.53) | steals no longer happen on the walk; KEPT_OFF's count and KEEP_MAX's on the FUNC line next |
| item 8: v0.51's O1, G-B2.2, G-B2.3, C-B1.2 | deferred (v0.53) | O1 the per-sample dl store, TRIG_ROOM per machine, strikes vs STEAL_SHORT, the clip's cost row: each with a measurement on the runner |

## QA's reply on Q-R-12 (2026-12-07, read on `archive/v66b` 4ef9d33e)

| item | decision | how / why |
|---|---|---|
| Finding A: `dead` cleared only at a note-on, so one late block silences a held FASCIA note | taken | confirmed by reading `program.py` (set in `deadline_f`, cleared only in `strike()`); `run_block` now clears it first, so it means "this block" and `dz` counts as written. New runner step `fdead`: a held pad with one block at K 40 plays on from the next block; the control (K 40 from that block on) is silent after it. Behind v0.51's manual line, which said the note comes back |
| Q1 why the fault test fires on a dead block | deferred | v0.52 already zeroes Z without ending the voice on a dead block's fault; with Finding A fixed a dead block is one block, so the capture QA asks for waits for a case that still shows it |
| Q2 a fairness rule for the walk (`starve`) | deferred | QA's own order: Finding A first. qr12's K 2 rows on this tree decide whether it is still needed (v0.53) |
| Q3 are the reporters at overload | asked | of the owner, for the reporters (by id): the FUNC line's WORST and DEADLINE n when the sound goes, and whether GUARD OFF changes it |

## POOL IS FULL in a new project (the owner, 2026-12-07; DN2 mk2's Discord report, the same pools code)

| item | decision | how / why |
|---|---|---|
| every project's samples hold their room for good, so a new project's LOAD TO PROJECT finds none | taken | `pools.c` `smp_pl_soft`: when `pool_room` finds no room, it looks again with another project's library samples (a LIBID, below the recordings' slots, no slice table after the frames, not in the recordings' area) holding none; a LOAD TO PROJECT and a sample coming back may use that room, a preview and a take's move never do. That project's slot fails its sum at its next load (twice: one bad read is read again) and comes back from the library by its LIBID into the pool's own room, as a take does (`ar_sample`), SAMPLES COMING BACK meanwhile; silent until then, never wrong. emu_pools 15a (room only from library samples; LIBID 0 the control) and 15b (7's LIBX back, whole, plays); section 9 is the control with the give-back off (`smp_pl_reload` 0) |

## The v0.52 review's second pass (`qa/v0.52`, on `08b11589`)

| item | decision | how / why |
|---|---|---|
| P-A1 room given on a LIBID alone (a sample or take deleted from +DRIVE since lost for good) | taken | `pools.c` `res_build`: in the soft look an extent gives its room only when the library holds its copy now, found as `ar_next` finds it (the sum its LIBID was mixed from, frames, format), through the library's entries sorted by sum (`lx_build`, `lx_has`, in the list staging). No library read yet: nothing gives room. emu_pools 15a: a LIBID the library lacks keeps its room |
| P-A2 a slot its list holds no sum for gives its room and plays what lies there | taken | the same test needs `LSUM(p)[k]`; 15a: no sum keeps its room |
| G-B1 guardmark cannot finish | taken | the laptop gate's second run met it; guardmark's STEAL is now v0.52's rule (70 blocks, kept, heard) |
| K-B1 a kept note-off shuts the next note | taken | `guard.keep_triggers`: KEPT_OFF is delivered only to slots with no note this block (a note wins). Runner koff: SILT's next note after a kept note-off bows; the control fades |
| D-B1 DEAD_RUN is SILT's too; a dead voice each block | deferred (v0.53) | v0.53's CLICKLESS and DEAD_TAIL change both halves; the neighbour row with them |
| P-B1 which room is taken; the robbed project's wait | deferred (v0.53) | the end-to-end case and smallest-fit choice next |
| P-B2 the notes say more than the code | taken | the manual and the notes now say only samples whose copy the library holds give room, and POOL IS FULL can still appear |
| Q-B2 Q-R-12's second report | taken in v0.53 | runner qwrap (v0.53) |
