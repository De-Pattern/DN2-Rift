# v0.46: the release review's items (qa/v0.46, REVIEW-v0.46.md at 1c991bf1)

| item | decision | what, or why not |
|---|---|---|
| F-B1 saved SNARE/CLAP over the thresholds change | taken | the announcement and the manual's 0.46 line say it: a pattern saved with WIRE over 96 or REBD over 64 gains the layer (up to about 4 dB); 96 / 64 for the old sound |
| F-B2 CUT reads the room as it was | taken | `rec.c`: `rec_room` found again (`smp_rec_place(next_empty(0))`) where both take paths end; `emu_rectext` draws CUT over a second's room and checks it against the same R.LEN with room (as R.LEN 0) |
| F-B2 REC trigs' takes cut in silence | deferred (v0.47) | REC trigs and BOUNCE have no centre box to say it in; v0.47's recording work (the area, the length test) takes it with the owner's own repro; the release note's Known says it |
| F-B3 / O2 plain SNARE and CLAP budgeted at the layer's cost | deferred (v0.47) | 5,600 cycles of LIMIT on a plain strike (1.4 %), erring safe; the guard's expectation moves with v0.47's measured JUNCTION kernel, not before a gate on one release's numbers |
| F-C1 / O1 every voice copies the layer's words | deferred (v0.47) | ~250 steps a block; goes with the hand-written edge kernel, measured and runner-proven together |
| F-C2 the gate's round trip stops at 9 | taken | `ship_gate.py`: types 6..11 always, so v0.45's 10 (A2 MS20) is loaded in the gate |
| F-C3 / O3 the sanitizer still tests 6..10 and writes the unloaded room | taken | with `glass.coldfire.ON` False, v0.44's test of 6 alone and no a2f tag write; fascia.asm, its object and the build regenerated |
| F-C4 a v0.45 A2 sound comes back with SUS 127, REL 0 | taken | said in the announcement and the manual's 0.46 line |
| the comment at `junction/live.py:83` | taken | over 96 / over 64 |
| the 1 MiB headroom (5,792 B left) | noted | the next DSP feature needs room first: v0.47's plan starts from it |
| the bench not given to the review task | noted for the owner | the scheduled task's repositories are set where it is defined; the build session cannot change them |

## Part 2 (the second commit on qa/v0.46, 2269123c), decided in v0.47's tree

| item | decision | what, or why not |
|---|---|---|
| P-B1 the page promises up to 342 s, the DSP stops at 66 | taken (v0.47) | S FREE and CUT held to min(room, REC_FRAMES); a test ties the page's 66 s to REC_FRAMES |
| P-B2 MAX means two lengths (the RECORDER's room, a FLEX track's pattern, one bar at INF) | deferred (v0.48) | the manual will say both; the FLEX panel's word for it waits on the owner's rule against new labels |
| P-B3 R.LEN on a FLEX track is the track's, in each pattern | declined | by design and shown for the track in view; the manual's FLEX section says it |
| P-B4 the room is the largest hole (best fit proposed) | deferred (v0.48) | v0.47's kept takes leave the area, which removes most of the holes; best fit with its link16 cases next |
| P-C1 a REC trig's take cut by room says nothing | deferred (v0.48) | with P-B4 (a word on the FLEX panel) |
