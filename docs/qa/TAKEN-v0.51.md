# TAKEN v0.51 (`REVIEW-v0.51.md`, `rc/v0.51` at `e855ba9d`)

| Item | Decision | Why / where |
|---|---|---|
| Z-B1 ZOOM slides the focus to the left edge | taken (ported by hand from `b21b5bcb`) | the place in 256ths at any size, rounded; slicefine 3b now turns a detent at a time (END, START, END to the deepest view and back), within 2 % of the view |
| Z-C 144..176 detents from whole to deepest | noted | sixteen an octave answers the report; the encoder's own acceleration takes fast turns; the owner's hands decide later |
| G-B1 DEAD_RESUME unbounded | taken | `DEAD_RUN` 4: three faded blocks in a row play on, the fourth ends the note as in v0.50 (FASCIA `dz`, SILT `dz`); render of the every-block case deferred (v0.52) with a dcrush case |
| G-B1 JUNCTION not in DEAD_RESUME | declined | a drum hit is short: ending it is the hit's own fate; a long CYMBAL may follow in v0.52 |
| G-B2.1 two TRIG_ROOMs at two clocks | taken | with `TRIG_KEPT` the guard's test is the rule: JUNCTION's `trig_deadline` is emitted only when `TRIG_KEPT` is off |
| G-B2.2 40,000 for every machine | deferred (v0.52) | rprof per machine for its own room |
| G-B2.3 a waiting strike counts against STEAL_SHORT | deferred (v0.52) | traced with a dcrush case |
| G-B2.4 no step for TRIG_KEPT | deferred (v0.52) | dcrush's kept-strike case with TRIG_KEPT off as the control |
| C-B1.1 past full scale while previewing | taken (text) | the manual says a +DRIVE preview is added after the clip; pvmix's room (188 bytes) does not hold a second clip |
| C-B1.2 the clip's cost | deferred (v0.52) | O1 (a register loop) with its rcost row |
| C-B1.3 USB | deferred | with Q-R-10, on the owner's unit |
| C-B1.4 where stock clips | taken (text) | the manual: it acts on what reaches the outputs; with the volume down it has little to do |
| K-B1 VOICES ENDED counts three things | taken | the line reads DEADLINE n, and the manual says what it sums |
| X-B1 steps missing; v0.50's deferrals | taken (lines) | Z-B1's step added; the rest, each to v0.52: D-B1's kill per machine with DEADLINE off; the switches' off positions; T-C1 EXPECT after the deadline; H-C3 rcost; X-C2 sstress 0.8 P; O1 the per-sample dl store; 2K-B2; 2K-B4's trace; fact 13's control; dcrush 0 at K2 SAFE |
| U-B1 Q-R-10, Q-R-11 | open | Q-R-11's candidate (a poisoned remembered cost) goes to the stability plan's fuzz case |
| H-C1 HIT_CACHE's test narrow | deferred (v0.52) | random panels repeated, and a two-slot case |
| H-C2 the cache's per-block cost | deferred (v0.52) | O2 (MET's cache words left in L2) |
| "about a third" | taken (text) | "up to a third" |
| NO BACK | taken | "UP/DN ROW L/R SET NO BACK" |
| set_draw's spacing | checked | the settings step's screens |
| smp_pl_res_bad per build | taken | |
| TAKES COMING BACK only in the browser | deferred (v0.52) | a word on the sample pages |
| the CPU mark lights more | taken (text) | the note and the manual say why |
| L-B1 three retries a session | taken | `l_retries_left` back to 3 at every chunk the DSP confirms |
| O1, O2 | deferred (v0.52) | with their cost rows |
