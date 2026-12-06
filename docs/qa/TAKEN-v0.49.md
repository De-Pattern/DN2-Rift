# v0.49: the release review's items (qa/v0.49, REVIEW-v0.49.md at 3e220e4e)

| item | decision | what, or why not |
|---|---|---|
| H-B1 a HAT's page 2 and 3 words carry into the next SNARE, CLAP or CYMBAL on the slot (the DSP not its model) | taken | the ten words are cleared at every trig, whatever the type, one copy before the type's own layer. A DSL test runs HAT with the pages moved, then CYMBAL, SNARE and CLAP on the slot, bit for bit; it fails with the reset taken out (its control). The runner's junction step has HAT then CYMBAL |
| H-B2 PULS's repeats lost on a short hat (the voice ends first) | taken | a voice with a layer does not rest while a burst is due (live: `si < ns`; the DSP: `snx` not -1; the plunk's unused burst samples now -1, so its `snx` ends at -1 as the model's count does; the sound unchanged). A DSL test: PULS 40 LEAK 30, 760 blocks, the three repeats heard, bit for bit; it fails without the change |
| R-B1 CONTACT's SRC outside the loop rule | taken | CONTACT writes CS and refuses a source whose block depends on it, as CHORUS does (contact/live.block's `deps`); a DSL test, loop and chain. CHORUS keeps its own copy: its render is not CONTACT's |
| L-B1 RIFT's machines silent until the link's tables, no sign; READY not cleared at the DSP's start | deferred (v0.50) | LOADING / NO LINK on the RIFT pages is ColdFire UI work; READY = 0 sent before the tables by link.c (a stale READY over a warm restart) with it. Bounded meanwhile by sanitize; true of six machines since v0.16..v0.43 |
| R-C1 / O1 the closure runs for every FX user | taken | `deps` ORs CS first; none set: UP = 0 and no closure (`closure()` the same). A source first asked for is read one block before it is refused |
| R-C2 two left-out CHORUS voices can open a ring of four | deferred (v0.50) | CS kept while the track is in PREV; four CHORUS tracks in a ring and two left out together, bounded by sanitize |
| G-C1 no repeat ever rendered on the SHARC | taken | the runner's HAT PULS 127, one trig, 40 blocks (three repeats); the DSL's echo test (H-B2) |
| H-C2 MORPH's range is six octaves in 0.1 s, not 1.3 | taken (text) | the owner approved the render as it is (0.04 an octave a block): the comment and the manual say what it does |
| H-C3 HAT's and CYMBAL's cost with the new tests not measured | deferred (v0.50) | four `rcost` numbers for the ledger with v0.50's JUNCTION work |
| T-C1 809 bytes of the image, 70 of route's room | noted | after these: 791 of the image, 34 of route's room (1,558 B), 370 of fascia.asm's L2 span (QNTY's and LAYER's per-oscillator tests removed: exact at their defaults without them). v0.50 has to make room before it adds code |
| section 6, item 8: v0.48's deferrals | taken | TAKEN-v0.48.md: G-B3, 2-B1, 2-C1 and the O1s to v0.50; O2 declined (measured: 20 bytes, not 1,156) |
| section 6, item 9: docs/routing.md | taken | CONTACT covered, the skipped closure described |

## The second report (v0.49 LEAN, `rc/v0.49` at `a1e5e03e`)

The first report's items above went out with v0.48 METAL (v0.49's work was merged into it). These are the second
report's, decided by the build session, 2026-12-05.

| item | decision | why / where |
|---|---|---|
| 2X-B1 dcrush's least length loosened, no control | taken in part | the first hit's first unbroken run printed and held (at least 4 blocks) beside the count; the controls (`STRIKE_EASE = False`, v0.48's EXPECT) need a second DSP build in the runner: deferred (v0.50) |
| 2Q-B1 Q-R-2 alone unexplained | taken (check, text) | the reporter's case in dcrush (one CLAP, 24 hits, K2: nothing left out); the manual and the release note no longer call it fixed; the pattern asked for |
| 2K-B1 TOM's LAYER dead | taken (test, text) | eleven pairs held by a test; TOM's LAYER named in the manual as doing nothing (its circuit has no breakdown); a target for it with HAT's page 4 work (v0.50) |
| 2S-B1 the ease on trust for SILT | taken | keyed on JUNCTION's stamp alone (`guard.EASE_STAMP`) |
| 2X-B2 the gate drops an unknown step | taken | `gate_sharc.parts` asserts every GROUPS name is a default step |
| 2M-C1 the L2 table copied once | taken in part | the flag cleared on every block the link's tables are out, so tables sent again are copied again; nothing else laid out in its span (test); O2 (the copy before any note) deferred (v0.50) |
| 2M-C2 the harness seeds L2 | declined | tried: sixteen sampler tests read the table at its layout address through their own references, so the harness must hold it there; the copy itself is held word for word on the SHARC by `smpcost` |
| 2J-C1 TRANS in no unit test | taken | JUNC 64 on every type, two hits, bit for bit |
| 2J-C2 the interpreter can't see I0/I3/I5 | taken | FASCIA's Prog refuses a post-modify through them, both modes (`ldpost`, `stpost`, `par`) |
| 2E-C1 expectations 1.21 to 1.39 x | taken | ratios counted again on LEAN (60 panels a type): EXPECT 53/76/99/91/113/61 thousand (1.20 to 1.27 x the heavy panel's strike) |
| 2P-B1 a retrigger clicks | deferred (v0.50) | a one-block crossfade from LASTS on a trigger block: a sound change, for the owner's ear with renders |
| 2P-B2 / O1 a short hit holds 100 ms | deferred (v0.50) | rest after the injection: needs the likeness run on CLAP |
| O3 expectations per worst panel | taken | as 2E-C1 (counted, not rprof'd per panel) |
| section 6, item 8 | taken | TAKEN-v0.48's G-B3 and O1 went into v0.49 (this file) |
| section 6, item 9: the bench's feedback folder | noted | it exists since 2026-12-05 (`feedback/LATEST.md`); a scheduled review cannot add the bench: the owner's to grant |
