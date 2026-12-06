# TAKEN: the v0.50 review (`REVIEW-v0.50.md`, `rc/v0.50` at `3579b93d`)

Decided by the build session, 2026-12-06. Taken into v0.50 before its gate unless marked otherwise.

| item | decision | why / where |
|---|---|---|
| D-B1 the deadline's unit branch run by no step; SILT's and FASCIA's kills asserted by none | taken in part | `dcrush` runs K3 OFF with TAIL poked to 0.29 P each block, so HARD's unit branch (`P - TAIL - P/16`) is held, and K3 OFF must show kills (KILLS). One kill per machine held as a ramp and an ended voice, with `DEADLINE = False` as the control: deferred to v0.51 (it needs a second DSP build in the runner). |
| D-B2 slack 60,000 against a 41,667 margin; late voices pay their prologue | taken | `DEADLINE_SLACK` is P/16 at any K. Before a voice starts, the walk's `gbefore` leaf makes "now" far past every limit once it is past max(HARD, LIMIT), so a late voice is left out by the guard's own path in every GUARD mode, not entered only to die (the review's O2). |
| D-B3 one late frame ends every voice behind it, for the note | taken | as D-B2: a voice late at entry is left out (a faded block, counted, back next frame); only the voice running when the clock passes is ended |
| R-B1 the retrigger still clicks on KICK; worse with MEM | taken | the fade starts from the step itself (`fd = xl - y` at the first sample; no `(1 - mem)`), on KICK, SNARE, CLAP and TOM only; HAT and CYMBAL cut as in v0.49 (their strike is their edge). KICK 125 ms apart: 0.133 -> 0.004 |
| R-B2 the fade passes the output's ceiling | taken | the faded samples are held to ±OUT_CEIL: a CLAP LAYER 127 roll peaks at 0.9 (was 1.20) |
| D-B4 a kill leaves no trace | taken in part | `guard.KILLS` (0x2DE160) counts every deadline kill; the readout line and `dcrush`'s "0 at K2 SAFE" are deferred to v0.51 |
| X-B1 no test moved | deferred (v0.51) | the switches' off positions as tests, with D-B1's per-machine kill cases |
| T-C1 ledger row; EXPECT after the deadline's own cost | taken (row); EXPECT deferred (v0.51) | O1, which removes the per-sample `dl` store, is in v0.51 |
| T-C2 room | taken | fascia.asm is exactly at its L2 limit (the deadline was rewritten in fewer bytes: the check in the `gbefore` leaf, FASCIA's clock check a leaf `fdl`, the dying sample x 0.75 a sample instead of a reciprocal ramp (x 0.5 since the second pass, T-B2)). The DSP image is 1,048,082 of 1,048,575. **v0.51 must make room before it adds code.** |
| X-C1 seven earlier deferrals | deferred, named | L-B1 -> v0.52; R-C2 -> v0.52; H-C3 -> v0.51 (rcost); 2X-B1's controls -> v0.51 (with D-B1); TOM's LAYER and HAT's page 4 -> v0.52 (with the owner); 2P-B2 -> declined (measured 2026-12-05: resting at 20 ms loses CLAP's network bursts, peak diff 0.70; it saves 1.5 % of blocks); 2M-C1 O2 -> v0.52 |
| D-C1 "no more burst" promises more than the code does | taken (text) | the release note says JUNCTION, SILT and FASCIA no longer run the DSP over; the stock's own tail and the other machines are named |
| D-C2 the no-tail comment | noted | the case that occurs is power-on, for under a second; left as is |
| X-C2 sstress allows 0.8 P | deferred (v0.51) | with D-B1's per-machine cases |
| O1 no per-sample `dl` store | deferred (v0.51) | `die` reads the block's last written sample as SILT does |
| O2 the entry test | taken | as D-B2 |
| O3 the fade from the step | taken | as R-B1 |

## Second pass (`rc/v0.50` at `7531a909`)

| Item | Decision | Why / where |
|---|---|---|
| 2K-A1 a load deletes takes with no RECORDED copy | taken | a load empties nothing: a loaded list's takes in the area stay named; each plays only when its frames match its list's sum (`apply` sets the sum's check; a take with no sum is held silent, never played as another project's frames, and kept) |
| 2K-A2 leaving while takes come back drops them | taken | as 2K-A1: the entries are never emptied, so the list written at a switch still names them; the next load queues them again |
| 2K-B1 one project's takes land in another | taken | `smp_area_leave` (its queue restarted, `ar_gen` raised) runs at every `apply`, a NEW's included; a take comes back only into an entry still byte for byte the one queued |
| 2K-B2 a take trimmed after its copy is lost | taken in part | it is no longer lost: it stays where it is, checked by its sum; matching the copy's own frames to put the trim back on top is deferred (v0.51) |
| 2K-B3 nothing on the screen while takes come back | deferred (v0.51) | a word on the page, with D-B4's readout |
| 2K-B4 FLEX/REC-trig buffers' takes differ by load and power-on | taken in part | they are no longer emptied at a load (kept, held silent unless their sum checks); the buffers' own reset at a switch is as before; a trace of `rectrig.c`'s save deferred (v0.51) |
| T-B1 TRIG_ROOM drops the hit the guard would play late | deferred (v0.51) | the kept path at `HARD - TRIG_ROOM`, measured with dcrush; v0.50 keeps the drop (a silent drop over a burst, the owner's preference) |
| T-B2 the kill's fade ends at -20 dB | taken | JUNCTION's and SILT's dying sample x 0.5 a sample: -48 dB in the last check's 8 samples |
| T-B3 a straddling voice ends for its note | deferred (v0.51) | with T-B1 |
| D-B4 (second half) KILLS read by nothing on the unit; two things counted | deferred (v0.51) | the readout line and two counters |
| U-B1 Q-R-10 / RIFT-B-021 unexplained | taken (text) | in the Known list by id |
| C: `smp_rec_held` four passes, 1 and 3 unreachable | taken | two passes, 0 or 2 |
| C: `smp_area_leave` leaves NAME and overview | moot | nothing is emptied now |
| C: `ar_next` scans the library for every missing take in one pass | taken | one take a pass |
| C: `res_build` unbounded | deferred (v0.51) | the earlier H5 |
| C: project-pools.md's line on deleted lists | taken | |
| C: `count_kill` clobbers R12, R13 | checked | the kill paths run in emit only; the runner's bit-for-bit steps and dcrush pass with them (the full gate) |
| C: facts 13 and 14 negative controls | deferred (v0.51) | `skip_pl` 0 and a wrong LIBID |
| C: Q-R-3, Q-R-5 need a release again | taken | HAT page 4 and master tune: v0.52 |
| 0.2 HALF_LEAF's cycles not measured | taken | `rcost` in the full gate, its row in the ledger after |
