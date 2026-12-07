# TAKEN v0.53

## From the feedback and the owner (2026-12-07)

| item | decision | how / why |
|---|---|---|
| YT-1 (a JUNCTION video comment: "errors and clicks") | taken | The runner's dtail showed the click: a voice left out for one block ramped to 0 and came back at full size the next. `guard.CLICKLESS`: every machine of the shared walk fades out from its last sample when left out, and fades in over the block it comes back on (its note not struck then). `junction.program.DEAD_TAIL`: a voice the deadline meets decays over the next blocks (0.97 a sample) instead of 8 samples. dtail with a control |
| Q-R-12, "faded after 64 steps" (QA's plan 1) | taken | runner qwrap: held FASCIA and STRATA across three pattern wraps with a burst past the deadline; the cause itself (QA's Finding A) was fixed in v0.52 (fdead) |
| QA's Q2, a fairness rule for the walk | declined | the owner's decision of 2026-11-28 (v0.35): under a real overload the voice last in the order waits and the rest play whole; no turns. Since v0.52 the waiting voice keeps its note and returns when there is room |
| The owner: "make sure the new filters aren't causing weirdness or CPU issues; remove them if so" | nothing to do | ANALOG 2's five filter types were removed in v0.46 (the owner, 2026-12-04), RUBBER in v0.28; their DSP code is not loaded (v0.46: about 18 KB of the image back) and no filter type past 5 can be chosen |
| Optimization: idle slots | taken | `IDLE_SKIP` in JUNCTION, SILT, LIGATURE, STRATA, SPALL and CONTOUR: a slot with no note and nothing sounding reads no knobs (FASCIA's rule since v0.11). Run-mode steps an idle slot: JUNCTION 1,214 -> 185, SILT 3,273 -> 1,735, LIGATURE 1,784 -> 286, STRATA 1,185 -> 171, SPALL 922 -> 171, CONTOUR 848 -> 171. Bit for bit against each live model |
