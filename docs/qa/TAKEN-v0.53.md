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
