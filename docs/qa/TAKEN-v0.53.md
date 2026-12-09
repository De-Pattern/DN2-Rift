# TAKEN v0.53

## From the feedback and the owner (2026-12-07)

| item | decision | how / why |
|---|---|---|
| YT-1 (a JUNCTION video comment: "errors and clicks") | taken | The runner's dtail showed the click: a voice left out for one block ramped to 0 and came back at full size the next. `guard.CLICKLESS`: every machine of the shared walk fades out from its last sample when left out, and fades in over the block it comes back on (its note not struck then). `junction.program.DEAD_TAIL`: a voice the deadline meets decays over the next blocks (0.97 a sample) instead of 8 samples. dtail with a control |
| Q-R-12, "faded after 64 steps" (QA's plan 1) | taken | runner qwrap: held FASCIA and STRATA across three pattern wraps with a burst past the deadline; the cause itself (QA's Finding A) was fixed in v0.52 (fdead) |
| QA's Q2, a fairness rule for the walk | declined | the owner's decision of 2026-11-28 (v0.35): under a real overload the voice last in the order waits and the rest play whole; no turns. Since v0.52 the waiting voice keeps its note and returns when there is room |
| The owner: "make sure the new filters aren't causing weirdness or CPU issues; remove them if so" | nothing to do | ANALOG 2's five filter types were removed in v0.46 (the owner, 2026-12-04), RUBBER in v0.28; their DSP code is not loaded (v0.46: about 18 KB of the image back) and no filter type past 5 can be chosen |
| Optimization: idle slots | taken | `IDLE_SKIP` in JUNCTION, STRATA, SPALL and CONTOUR: a slot with no note and nothing sounding reads no knobs (FASCIA's rule since v0.11). Run-mode steps an idle slot: JUNCTION 1,214 -> 185, STRATA 1,185 -> 171, SPALL 922 -> 171, CONTOUR 848 -> 171. Bit for bit against each live model |
| The owner: the master overdrive "sounds really bad" (2026-12-07); his pick of the references, Airwindows Longhand | taken | MSTR DRIVE is STOCK or LONGHAND (v0.51's CLIP on/off kept, so STOCK is stock bit for bit). On LONGHAND the master OVERDRIVE knob drives it: 0 is v0.51's clip exactly as it was (to 4e-7), 1..127 fades Longhand's sin(x g) in over the first 16 steps, g 1.00 to 1.93, its argument held to pi/2 so it never folds back or passes full scale. The knob's own stock overdrive is held at 0 while LONGHAND is on. Runner pvmix: knobs 0, 8, 64, 127, 300 within 1e-4 of the reference, nothing past full scale; settings: the knob reaches the DSP's word |

## From QA's v0.52 pass (2026-12-07/08), cherry-picked from v0.52's tree

| item | decision | how / why |
|---|---|---|
| P-A1: a slot gave its room though the library no longer held its copy | taken | the soft room look takes a slot only if LSUM is set and the library holds its copy now (lx_build sorts the library's sums, lx_has searches them); pools |
| P-A2: a take moved out of RECORDED could be given away | taken | the same library test |
| K-B1: a note struck right after its note-off on a skipped block started released | taken | keep_triggers: a note wins over a note-off of the same block; runner koff (late block, renote, 120 blocks) |
| D-B1: a voice the deadline meets kept costing as if it ran | taken | DEAD_COST: its cost reads COST_MASK for that block, so the walk does not count it twice |
| P-B1: which room is taken, end to end on the unit | deferred | needs a +Drive with many projects in the emulator; the pool steps cover the choice, the hardware case goes to v0.54 |
| P-B2: POOL IS FULL naming who holds the room | deferred | the string is stock's and its screen is stock's; a new screen is v0.54 work, not a fix |

## From REVIEW-v0.53 (qa/v0.53 at 2ff348b2, 2026-12-08)

| item | decision | how / why |
|---|---|---|
| G-B1: DEAD_COST's COST_MASK read as the cap for good | taken | a met voice keeps its slot's last whole-block cost (held to COST_CAP; what it ran only when there is none), so the next block asks what it asked before the cut. Runner fdead: "busy after it" (180,000 cycles used from the next block: room for the pad, not for 250,000) plays again within four blocks; its control with no room stays silent |
| T-B1: DEAD_TAIL's tail resumes as a bump after the walk left it out | taken | tail() ends the voice silently when the slot did not run the block before (AT + 1 is not BLOCKS); dtail runs its seven-drum case on SAFE and LOOSE too |
| M-B1: the overdrive's frame word never seen to move | taken, and it found a bug | new step `movd` (scripts/emu_movd.py): the overdrive set at the control side's target, stock's ISR run with the instrument's smoother. Word 1320 follows the knob as knob << 8 on STOCK. On LONGHAND it was **not** 0: the builder copies the mirror into the frame after our hook, so the stock overdrive stayed on under Longhand (QA's exact worry). ms_frame now reads and zeroes the mirror's cell (B + 3402; the smoother's state is apart), and the frame word is 0 in every frame; ms_movd follows; Pattern Volume moves 1321 only. (Without the smoother model the emulator's EMAC halves the filter: checked, not taken into the code) |
| M-B1, USB host attached: is MIX_BUF what is heard | deferred | the owner's unit, one line in his report (LONGHAND, knob up, cable in and out) |
| M-B2: the knob reaches the DSP in steps | taken | g and w glide from the last block's to the new over the block's 64 samples (pvdg, pvdw); the first block starts at the target. Stock's own smoother already glides the frame word (about 20 ms), so the steps are small; the glide makes a busy-link jump smooth too. pvmix room 0x500 -> 0x580 |
| M-B2's STOCK -> LONGHAND gap | declined | one frame or two of neither drive on a settings change made by hand on the settings page; no click (the mix passes clean) |
| M-C1: a saved CLIP ON with overdrive up sounds different | taken | the release post says so |
| M-C1's question: should the choice travel with the project | deferred | for the owner |
| M-C2 | nothing to do | measured, holds |
| S-B1: a setting changed before the +Drive is up wiped the other two | taken | the sector is read whatever jmp_dirty says; a setting changed since power-on keeps the player's value, the others come from the sector |
| S-B1's failed read | deferred | v0.54: a read that fails once leaves the defaults; needs a retry rule that cannot loop on a bad card |
| P-C1: lx_build per soft build | deferred | v0.54, with a measurement on a large library |
| L-C1: the settings range first | deferred | the knob moves rarely and the range is one message; matters only if the drive is ever modulated |
| D-C1: the LONGHAND row's screen | checked | the settings step's settings_clip_on.png: the arrow is clear of the word |
| R-C1: the tree's release.yml and FIRMWARE.md | taken | publishing uses main's; the tree's copies brought up to main's at the merge |
| SC_WORDS' comments run together | taken | split back onto their lines |
| The single-sector settings store (Part 2) | deferred | v0.54: two copies or the lists' header |

## Folded in from the v0.54 work (the owner, 2026-12-08: "if you have to fully re-run 53, why not include the 54 work")

| item | decision | how / why |
|---|---|---|
| The 2026-12-08 fade report: JUNCTION HAT and CYMBAL glitch and skip; the owner: "serious optimization ... like an official elektron fw machine" | taken | measured per type in run-mode steps a block: HAT 54k strike / 36k ringing, CYMBAL 61k / 43k (KICK 32k / 16k); over half of it the network's edges, every sample. `junction.live.HALF`: HAT's and CYMBAL's network on every other sample (twice the rotation step, losses squared, the junction's transfer 1 - (1 - tr)^2, the injection doubled), the samples between a four-point half-band (9/16, -1/16), one step late. The owner chose it from the renders (HAT nearly identical: same band levels, difference 23 dB down; CYMBAL the same tone, a different shimmer). HALF False is v0.53's model. The DSP equals its model bit for bit (run mode, every type, CYMBAL's plunk, SNARE's wires, CLAP's hands) |
| The owner: JUNCTION loads with QUAL ECO, every type; NORM by hand | taken | `machines.OPT_DEFAULTS` QUAL 1, `names.defaults` 95. Saved sounds keep their QUAL. At default (with HALF on HAT alone, as shipped): HAT 20.4k steps a block ringing (v0.52 35.8k), CYMBAL 32.1k (42.9k), KICK 15.2k (16.4k); strikes HAT 34.2k (54k), CYMBAL 47.3k (61k) |
| The DSP upload's room | taken, and a warning | HALF took the DSP image 43 bytes past the 1 MiB upload buffer. Back under with no change to any sound: net emitted once, the type index kept for the layers' tests (a dead load removed), the guard's cost-word address computed once, CLICKLESS's loops at two a pass. 27 bytes left: v0.55 must free room before it adds code (candidates: the other unrolled loops that run only on rare blocks; FASCIA's tables over the link) |
| HALF's DC blocker | taken | the pole kept as it is. (Corrected by REVIEW-v0.53-3 3D-B1: at the half rate the same constant is a 12.5 Hz corner, not 50 Hz; part of a half-rate HAT's low-end and first-millisecond difference, see below), which saved room |

## From REVIEW-v0.53-2 (qa/v0.53 at 12a93d38, 2026-12-08)

| item | decision | how / why |
|---|---|---|
| 2E-B1: EXPECT not moved with HALF | taken | HAT 99,000 -> 70,000 (QA's recipe: 99,000 x 46,475 / 66,304). CYMBAL kept at 113,000 (it stays at full rate, below). The QUAL-aware expectation: v0.54, it needs bytes |
| 2H-B1: CYMBAL's edges past 12 kHz fold at the half rate (+6.1 dB an octave up, +8.4 two; a NORM cymbal's 187 Hz band gone) | taken: QA's choice 3 | `HALF_TYPES = ("HAT",)`. HAT measured unchanged in all 13 of QA's cases. CYMBAL at full rate: v0.52's network bit for bit, lighter only through the ECO default (43k -> 32k steps ringing, 61k -> 48k strike). The owner's renders were at the default pitch; the fold was not in them. CYMBAL at half rate comes back only with a fold-free design and QA's likeness run across TUNE and both QUALs |
| 2H-B2: an odd injection length loses charge at half rate | deferred | with HAT alone half rate, the network is 19 dB under METAL (QA: nothing heard); QA's patch goes in with CYMBAL's return |
| 2G-B1: a met voice's kept cost eased, and can be less than it ran | taken in part | the kept cost is now set after STRIKE_EASE (never eased). The MAX with what it ran is declined: a cut runs to the deadline, which measures how full the frame was, not the voice (fdead's busy case would read the late block's whole run as the pad's cost) |
| 2G-B1's (C): the stored word read whatever its stamp | deferred | v0.54, with the room work |
| 2T-C1: dtail's SAFE and LOOSE cases cannot fail for T-B1 | deferred | v0.54: the silent-after-fade check with its control |
| 2M-C1: movd runs a model of stock's smoother; the unit check | taken into the owner's list | his unit: LONGHAND, overdrive 64, hands off ten seconds, the drive stays; then STOCK, the stock overdrive back at once |
| 2S-C1: the start-up merge's default test | deferred | v0.54: three touched bits |
| 2H-C1: the kept network steps not cleared at a trig | deferred | under a strike; needs bytes |
| 2H-C2: every type pays for the per-sample test (+1.3 % on KICK) | deferred | v0.54's room work |
| 2O-1: rest HAT's network once METAL covers it | deferred | v0.54, with likeness by the charter's method |
| 2Y-C1: the symbols regex's blind spots | deferred | v0.54 |
| Q-R-14: the master volume after the clip | deferred | v0.54: a read of where mclip sits against the master volume |

## From REVIEW-v0.53-3 (qa/v0.53 at bbac2186, 2026-12-08, during the gate)

| item | decision | how / why |
|---|---|---|
| 3D-B1: the half-rate HAT's first millisecond and low end are not v0.52's (default: -0.9 dB first ms on NORM, sub-60 Hz +8 dB at 55 dB under the hat; edge panels SLEW high on a high note, PROBE or PNCH at the top: up to +4.6 dB over the first 75 ms) | taken as QA's choice 1 for v0.53, the fix for v0.54 | v0.53 was on its gate. The manual and the announcement now say where a HAT differs (its first milliseconds and its lowest end, on extreme SLEW, PROBE or PNCH settings). v0.54: the matched pole (DC_R^2 on a half-rate hit) with 2H-B2's even injection, measured with QA's unwindowed onset and sub-187 Hz checks (`docs/qa/v0.53-pass3/`); HAT goes back to full rate if those do not bring it within the charter |
| 3E-B1: at the ECO default every strike is asked 1.5 to 2 times its cost | deferred to v0.54 | the slot's own last strike as the expectation (QA's simpler way), with the room work |
| 3E-C1: HAT's 70,000 is arithmetic, not a measured cycle count | deferred to v0.54 | an rprof strike of the heavy HAT panel, and a gate step holding EXPECT to a measured strike for every type |
| 3G-C1: no case fails for the kept cost's new place | deferred to v0.54 | a JUNCTION strike met by its deadline, its cost word unchanged, with the old order as the control |
| The stale comments (live.py "two fifths of CYMBAL's", program.py "HAT and CYMBAL", guard.py MAX(R9, R9)) | v0.54 | comments only; v0.53's source is frozen on its gate |
| Q-R-14 | deferred to v0.54 | the announcement promises no order of clip and master volume |
