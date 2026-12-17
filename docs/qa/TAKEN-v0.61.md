# v0.61: the release review's items (REVIEW-v0.61 on `qa/v0.61`, `812db2d8`), decided 2026-12-16

| item | decision | why |
|---|---|---|
| J-B1 `JSEED_DOWN` seeds a slot with whatever tag JTYPE last held | **taken** (ported by hand from `20b26cb8`): the seed only on a block that strikes the slot (`JSEED_STRUCK`), placed after skipped()'s own trigger bit so it costs 2 instructions net (fascia.asm at its span); the review's unit test and control (`test/test_guard_jseed.py`) | |
| T-B1 four guard rules, no gate part, no unit test | **taken in part**: `jlumbre` is a gate part (fsingle's 4-of-6 start rule; 185,000 and 199,000; a control that clears every seed: the SNARE starts no hit); J-B1's unit test. **Deferred** to v0.62: unit tests for WHOLE_SLEW and STRUCK_FORGIVE, F74's light rows at 140,000/150,000 (FS_ALL_TO) and a busy-frame row (FS_SPIKE exists, debug) | the image has no room left for more rules; the tests need none, and come with the next release's step runs |
| T-B2 the pair row passes on a vibraphone that never comes back | **taken**: the snare track empties after the strikes and the run goes 24 blocks more; the paused vibraphone must be heard on all of the last 16; the line prints the paused count. The announcement says who yields, and D1 is on the owner's to-do | |
| G-B1 one cut can silence a heavy patch that fits | **run, not reproduced**: snare wires on every strike at 114,000 and 118,700 with one busy frame (262,000, 290,000; `FS_SPIKE`): 7 of 7 start; the busy frame leaves the voice out a block (no kill, so no bump). The mark's clear (the auditor's fix 2) deferred to v0.62 with its bytes | |
| G-B2 (1) the slew caps the strike record | **taken** (0 bytes): the slew moved after struck()'s keep(), so a strike is recorded at its cost | |
| G-B2 (2) a voice back from a long rest admitted under its cost | **watched**: `grest` (K 2.5) run in v0.61's step runs | |
| G-B2 (3) SLEW_MIN a guess | **deferred**: the calibration runs give the lightest FASCIA voice's cost on a unit | |
| G-B2 (4) TIMING reports the capped figure | **taken** (docs): `docs/calibration.md` says so | |
| G-C1 a fingerprint of 0 | **deferred** to v0.62 (2 instructions; none left) | with F74's sign it is the sounding test, mild |
| G-C2 STRUCK_FORGIVE's sound under a slight steady overload | **deferred**: a render with the sample machines, v0.62 | DN2 mk2 chose it after hearing it |
| L-C1 TIMING | **taken** (docs): two pollers spoil each other's maxima; the stock address read is in the link's contract | |
| X-C1 tidiness | **taken** where free: comments (same()'s registers, `<= 2`); the `lsh` on HARD - LIMIT left (the review followed it: off on the first blocks, safe); main's VERSION at the next main commit | |
| T-C1 the clean clock's lines | **deferred** to v0.62, stated in the release notes: `chords`, `cost`, `rcost`, `fcost` not read again on the clean clock | |
