# Review of v0.49 (METAL: HAT's pages 2 and 3; CHORUS chains; four machines' tables over the link)

`rc/v0.49` at `fe4ce2cd`. No message came with the firing (2026-12-05, 10:22 UTC); `rc/v0.49` is the newest
`rc/*` with no review. The last released tag is `v0.47`; v0.48 was reviewed (`REVIEW-v0.48.md`, decisions in
`TAKEN-v0.48.md`), so Part 1 reads the four commits from `1f94db2b` (`rc/v0.48`'s tip) to `fe4ce2cd`:
`route/program.py`, `chorus/`, `junction/live.py` and `program.py`, `fascia/program.py`, `waverider/dsp.py`,
the runner's chorus and junction steps, five tests, the manual.

**How it was done: by reading, and by running what runs here.** This scheduled run was given `DN2-Rift` only
(`DN2-Rift-bench` refused: a run cannot add a repository), so the users' reports could not be read. No SHARC
runner, no emulator, no stock firmware, no Machinedrum file (so `test_junction_program`, `test_chorus_program`
and CHORUS's model do not start here). Run here:

- JUNCTION's model (`junction/live.py`), rendering HAT with PULS, LEAK, OPEN and MORPH moved;
- the route routine in the DSL's own interpreter (`perc.dsl`, `Prog("run")`), its executed steps counted on
  `rc/v0.48` and on `rc/v0.49`; `route.program.closure`; `test_route_program` (7 pass, 2 need the MD file);
- the objects' sizes in `sharc_code.json` against `rc/v0.48`.

**No cycle was measured.** "Steps" below are the DSL interpreter's (one emitted statement each), not cycles on
the unit's cost model. Every finding says "read" or "run", and each "read" names the run that would settle it.

## 1. Headline

Nothing found that could harm a unit or lose data: the change is DSP code, the DSP's tables chunk and tests;
no saved format moved; a loop that does open (R-B1) is bounded by `sanitize` (a block at 64 or over is zeroed).

Four things a player would meet, the first two new in this release:

- **H-B1. A HAT hit leaves its page 2 and 3 words in the slot, and the next SNARE, CLAP or CYMBAL on that
  track plays through them.** The ten new words (crush, low-pass, ring, sweep, the unfiltered layer, QNTY's
  gain) are reset only by HAT's own trig. A track whose TYPE goes from a HAT with AVAL, SLEW, CHAOS, MORPH,
  LAYER or QNTY moved to SNARE (WIRE over 96), CLAP (REBD over 64) or CYMBAL (RING over 96) keeps the hat's
  crush, low-pass, sweep and ring on the new sound until the machine itself is changed. What it sounds like
  depends on what the track played before. The model resets them at every hit, so **here the DSP is not its
  model**, and no test goes from one type to another.
- **H-B2. PULS's repeats never sound on a short hat (run).** A voice ends 100 ms after its trig once a block
  is under -72 dB, whether a repeat is still due or not. Echo on a closed hat (OPEN 0), or with LEAK under
  about 60: 0 of 3 repeats. 15 of 36 panels tried lose at least one. The lost repeats are not quiet ones: with
  the voice kept on they come at 0.24, 0.13 and 0.07 of full scale.
- **R-B1. CONTACT is outside the loop rule, so a loop v0.47 and v0.48 refused is open again.** CONTACT has
  SRC T1..T16 too and writes no CS. CONTACT on T1 taking T2 and CHORUS on T2 taking T1: v0.47's rule made
  CHORUS read nothing (T1's FX ran); v0.49's UP does not know CONTACT reads T2, so CHORUS reads T1. CONTACT
  is x 1.0 at its defaults and x 5.06 at GAIN 127, LEV 127. The manual's new line says no route and SRC can
  feed back.
- **L-B1. FASCIA, CONTOUR, SPALL and CONTACT are now silent until the link's tables are in, and for good if
  the link is dead, with nothing on their pages.** Until v0.48 these four played with no link at all. From
  v0.49 every RIFT walk machine waits on one word, and the only place that says NO LINK is the recorder's box.

And one carried: v0.48's G-B3 (CLAP and TOM a block and a fade under K2), 2-B1, 2-C1 and O2 were deferred "to
v0.49" in `TAKEN-v0.48.md`; none is in `rc/v0.49` (no change under `perc/`). They need a new line.

**Part 2** (the sampler's pages, lists and naming, the next in the charter's turn after v0.48's guard) is still
to come in a second commit on this branch; this first commit holds Part 1.

## 2. Findings

### H-B1 (B; read). The hat's page 2 and 3 words outlive the hat: the next layer on the slot plays through them

- `junction/program.py:61`: ten new words in the slot's METAL block: `slw sly msw dw rmx crush chc chx qa qg`.
- They are set in one place, `hat_pages` (`program.py:730`), called only from `metal_hit` (`:727`), HAT's trig.
- They are read by every layer, not only HAT's: `dw`, `slw`, `crush` in the layer's sample code (`:957-976`,
  shared by SNARE's noise, CLAP's hands, CYMBAL's plunk and HAT); `qg` and `rmx` in the oscillators (`:921-925`:
  HAT and the plunk, `mosc` 1); `msw` at the head of every block while a layer is on (`:1402-1405`).
- The other three trigs go through `layer_words` (`:841`), which resets `hold hc si snx fenv fk sfin` and the
  filter words and none of the ten. The trig itself clears only `mnq` and `mon` (`:642-643`). `fresh` (`:428`)
  zeroes them, but runs only when the slot's magic is gone (a machine change).
- The model is clean: `live.py:308` gives every `Hit`, of every type, `slw msw dw rmx = 0`, `crush = 1`,
  `qa qg = 0`, and `Voice.trig` clears `chc chx sly` (`:478-480`).

So after one HAT hit with AVAL 127 on a track, a CLAP (REBD over 64) struck on the same track without a
machine change has its hands sampled at a fortieth of the rate; with SLEW it is low-passed at the hat's
cut-off; with MORPH a CYMBAL plunk's partials sweep six octaves in 0.1 s (H-C2); with QNTY under 64 or CHAOS
the plunk's oscillators are scaled and ring-modulated. How a player gets there: TYPE turned on a JUNCTION
track; a pattern change where the track stays JUNCTION and its TYPE differs (the usual drum kit); a sound or
parameter lock on TYPE. It does not clear by itself: only a HAT hit with the knobs back at their defaults, or
another machine on the track, puts it right.

Not run (the DSL bench needs the MD file here). The case: `B.compare` with the knobs HAT (AVAL 127, SLEW 100,
CHAOS 127, MORPH 0, LAYER 127, QNTY 0) for the trig at block 1 and CYMBAL RING 127 (then SNARE WIRE 127,
CLAP REBD 127) for the trig at block 20, 40 blocks: bit for bit `live.Voice`. As the tree stands it should
fail from block 20: that is its negative control. The same panel pair belongs in the runner's junction step.

The fix is a move, not new code: the reset at the top of `hat_pages` (`:734-737`: the eight `fz`, `crush = 1`,
`chc = 0`) into `layer_words`, which `metal_hit` already calls just before `hat_pages`.

### H-B2 (B; run: the model). PULS's repeats are lost when the hit has gone quiet: the voice ends first

`live.py:634` (`program.py:1465`): `if self.n > 4800 and peak < IDLE: self.on = False`. PULS's repeats are
due at up to 250, 500 and 750 ms (`live.py:372-386`). A hat that has decayed under -72 dB by 100 ms is ended
and its repeats never fire. Run here, `live.Voice`, one trig, 1.2 s, the rest of the panel at its defaults:

| panel | repeats due (ms) | fired | voice ended |
|---|---|---|---|
| PULS 0 (echo) | 250, 500, 750 | 3 of 3 | (rings on) |
| PULS 0, OPEN 0 (a closed hat) | 250, 500, 750 | **0 of 3** | 149 ms |
| PULS 0, LEAK 40 | 250, 500, 750 | **0 of 3** | 125 ms |
| PULS 0, LEAK 0 | 250, 500, 750 | **0 of 3** | 101 ms |
| PULS 63 (echo), LEAK 0 | 83, 165, 248 | **1 of 3** | 117 ms |
| PULS 65 (roll), LEAK 0 | 58, 116, 174 | **1 of 3** | 101 ms |
| PULS 80, 100, 127 (roll), LEAK 0 | within 100 ms | 3 of 3 | 101..135 ms |
| PULS 0, LEAK 80; PULS 0, DEC 0; PULS 63, OPEN 0 | | 3 of 3 | |

Over PULS (0, 30, 63, 65, 90, 127) x LEAK (0, 64, 127) x OPEN (0, 64): **15 of 36 panels never fire a repeat
that is due.** Echo on a tight hat is the first thing a player tries with this knob, and LEAK (new beside it)
is the knob that makes the hat tight.

With the one condition added in a copy of the model (`and not (self.mon and self.si < h.ns)`), run here: PULS 0
LEAK 0 fires 3 of 3 at peaks 0.237, 0.132, 0.070 and the voice ends at 778 ms; PULS 0 OPEN 0: 0.249, 0.141,
0.073, ends at 857 ms; PULS 65 LEAK 0: 0.434, 0.328, 0.289, ends at 209 ms; a hat with no repeats ends when it
did (905 ms). In the program the same test is `snx` not -1 (`burst` keeps the next one's sample there). The
price: a voice waiting for an echo runs its blocks while silent, up to 750 ms; the network's own rest (`mnq`)
already takes most of that block's cost off. For the build session to weigh; as it is, the manual's line for
PULS ("an echo, 80 to 250 ms apart") is true only for a hat that is still ringing.

### R-B1 (B; read, and `closure` run). CONTACT's SRC is not in UP: CONTACT and CHORUS on each other loop again

- `contact/program.py:306-316`: CONTACT's SRC T1..T16 reads that track's block; the only source it refuses is
  its own track. No `cs`, no `up` anywhere in `contact/` (grep: 0).
- `chorus/program.py:268-283`: CS[mine] is written by CHORUS's render only; `route.deps` builds UP from
  routes (SRC) and CS.
- v0.47 and v0.48: CHORUS refused every source track whose FX machine ran (SINK | PREV). CONTACT is an FX
  machine, so CHORUS on T2 never read a CONTACT track: no CONTACT / CHORUS loop.
- v0.49, run here: `closure([0] * 16, cs, 0b11)` with CS[T2] = T1 (CHORUS on T2 asks for T1) and nothing for
  CONTACT on T1 taking T2: UP[T1] = 0, so "T2 in UP[T1]" is false and CHORUS on T2 **reads T1**. With T2
  routed into T1 instead, the same call refuses, as the manual says. The route is seen, CONTACT's SRC is not.
- Gain round the loop: CONTACT `level` run here: x 1.000 at GAIN 96 LEV 100 (its defaults), x 1.866 at GAIN
  110, x 5.056 at GAIN 127 LEV 127; CHORUS's own GAIN goes to the same +12 dB. One trip is one block (0.67 ms).
  CHORUS's test says of two choruses: "inf within 100 blocks at GAIN 127".

`sanitize` zeroes a slot's block at 64 or over, so it ends as a burst and a reset, not as harm to the unit; it
is still full scale in the phones. Two CONTACTs on each other loop the same way and always have (v0.32 on):
at their defaults x 1.0, a track routed into either one never dies away. That part is not new; the CHORUS half
is, and `gen_rift_manual.py`'s new **Loops** line ("no route and SRC can feed back") is untrue for both.

Not run (CHORUS's model needs the MD file). The case, for the runner's chorus step: slot 0 CONTACT SRC T2,
slot 1 CHORUS SRC T1, both GAIN 127: read on the first block, nothing from the next on; its control, the tree
as it is: track 1's block is not zero at block 3.

The fix: CONTACT's `track()` writes CS[mine] = 1 << s and refuses when mine is in UP[s], the same eleven
statements CHORUS's override has. `HG` is `CNP.CG`'s subclass, so the rule can sit once in CONTACT's `track()`
and CHORUS's copy goes: fewer bytes than now, not more. `contact/live.block` takes `deps` as CHORUS's does.

### L-B1 (B; read). Every RIFT machine now waits for the link's tables, FASCIA included, and no page says so

`fascia/program.py:4113, 4158, 4166, 4182`: `tables_in(p, notready)` for FASCIA, CONTOUR, SPALL and CONTACT.
`notready` (`:4203`) writes 32 zeros and turns the voice off. The word is `LINK_READY_DDR`, written by the
ColdFire after the last table chunk checks out (`link.c:1069-1082`, `:1416-1419`).

Before v0.49 the first sound of a FASCIA-first firmware did not depend on the sample link. Now:

- a note struck before READY is lost whole (the voice is turned off, so a held note does not come in late);
- with the link dead (the gate's `link16-dead` case: four seconds, then seven tries three seconds apart, then
  the loader stops) all ten RIFT machines are silent until the next power-on, and stock's machines play;
- the screen: `smp_tables` is read nowhere outside `link.c`. The one sign is the recorder's box
  (`smp_page.c:3562`, NO LINK / TO DSP). A FASCIA page over a silent track shows a normal page.

This is the charter's "what can never be seen". It was already so for ORGAN, SILT, LIGATURE, STRATA, JUNCTION
and CHORUS; v0.49 makes it the whole instrument. Not measured here and worth one number in the ledger: the
time from power-on to READY on the unit (the tables are 86.5 KB, 2.3 KB more than v0.48). Cheap and in the
owner's rules (a value only where it is needed): while `smp_tables` is not 2, the RIFT machine pages draw
LOADING (then NO LINK once the loader has given up) where the machine's name is. A question for the dead-link
step: does it assert what a FASCIA track does (silence, no fault) and what its page shows?

A second question, read only: nothing found that clears READY when the DSP starts (`ddr_spans` has no span on
it; the DSP only reads it). If the DDR keeps its contents over the restart that follows an update, a unit
coming from v0.48 has READY set over v0.48's area, where +0x14940 (FASCIA's tables now) was never written,
until the ColdFire has sent the new tables. FASCIA would play from an empty `note` table for that moment
(`sanitize` bounds the result). The same was true of every earlier move over the link; FASCIA is the first
machine likely to be sounding. One store of 0 to READY in the DSP's init, or the ColdFire sending READY = 0
first, closes it.

### R-C1 (C; run: steps). `deps` runs for every player with an FX track, every block, loop or not

`route/program.py:193`: `deps` is called on every pass of `wr_rz`. With no FX run it zeroes UP (54 steps). With
any FX run it does the whole closure, CHORUS SRC or not. Steps of `zero` in the DSL's interpreter, both trees:

| case | v0.48 | v0.49 |
|---|---|---|
| no FX ran, no routes | 545 | 599 |
| one FX track (CONTACT, or CHORUS on IN), no routes | 545 | **1,278** |
| one FX track, one track routed to it | 1,516 | **2,589** |
| four FX tracks, four routes | 2,953 | **5,043** |
| two CHORUS on each other | 545 | 1,966 |
| a chain of fifteen, or all sixteen in one loop | 545 | 6,678 / 7,111 |

UP is read by one thing: an FX machine whose SRC is a track, which sets CS that block. When every CS is 0
nothing reads UP next block, so the closure can be skipped (O1 below): the common cases go back to v0.48's
count plus the zeroing. Not on the unit's cost model: one `rcost` of `wr_rz` with one CONTACT track settles
what 733 steps are in cycles, and the ledger has no row for the routine.

### R-C2 (C; read). CS is the block's, not the patch's: two left-out CHORUS voices can open a ring of four

CS[t] is set when CHORUS t renders and cleared every block. A CHORUS the guard leaves out sets nothing, so the
next block's UP lacks its edge. One missing edge is safe (worked through for rings of two and three: the voice
that was out is still refused, the path through the others names it). Two missing, not next to each other, in
a ring of four CHORUS tracks: no path is left whole, and all four read each other on the next block. It needs
four CHORUS tracks in a ring and the guard leaving two out on the same block, so it is graded C; `sanitize`
bounds it. Keeping CS[t] while t is in PREV (cleared when its FX has not run for two blocks, as SINK | PREV
already means) removes it. No case in `test_route_program` leaves a CS out.

### G-C1 (C; read, arithmetic). No test lets an echo fire, and the SHARC runner lets no repeat fire at all

- The runner's three new HAT cases (`sharc_waverider_m5.py:5632-5634`) run `n = 20` blocks (13 ms) with trigs
  at blocks 1 and 12. "HAT page 3 moved (QNTY 30, roll, MEM)" has PULS 110: repeats 538 samples apart (17
  blocks), so the first is due at block 18 after the first trig and block 29 after the second: outside the run.
  "(QNTY 120, echo, sweep down)" has PULS 20: 197 ms. **No repeat is ever rendered on the SHARC.** MORPH runs
  19 blocks of its 150.
- `test_v049_hat_pages_2_and_3_bit_exact` (36 blocks, trigs at 1 and 20): PULS 127 fires two repeats in the
  DSL; PULS 0 (250 ms) fires none. `echo()`'s spacing and its truncation to samples are executed by nothing.
- So H-B2 could not be seen by any test, and the repeats' samples (`st`, computed with `trunc` on the DSP and
  `int()` in the model) are compared only for the roll at 127.

Cases worth keeping: the runner's HAT with PULS 127 for 40 blocks, one trig (three repeats on the SHARC); the
DSL's HAT PULS 40 LEAK 30 for 700 blocks, one trig: three repeats heard (peak over 0.01 in the block after
each), with the control that the tree as it is fires none.

### H-C2 (C; run: the model). MORPH's range is six octaves in 0.1 s, not 1.3

`live.py:391`: "to 1.3 octaves in 0.1 s"; the factor is `exp2f(_c(k) * 0.04)` a block and a block is 0.67 ms.
Run: MORPH 0 moves the first oscillator -5.96 octaves in 150 blocks; MORPH 127 has all six at the cap
(`M_INC_MAX`, 0.499 of the rate: 23.95 kHz) inside 0.1 s. So over about 90 the metal is swept out of hearing
within the hit, and only the network and the noise are left. The owner asked for drastic and this is his to
hear; the comment is wrong, and the manual gives no range. If 1.3 was meant, the constant is 0.04 x 1.3 / 6.

### H-C3 (C; read). HAT's cost with its pages moved was not measured, and CYMBAL, SNARE and CLAP pay for the tests

Every layer sample now carries three more tests (`dw`, `slw`, `crush`), every oscillator sample of HAT and the
plunk a sign flip an oscillator plus two tests (`qg`, `rmx`), every block a test of `msw`: on the dearest
voice there is (CYMBAL's plunk, 94,606 at its strike in the v0.47 row). A HAT trig runs `hat_pages`: seventeen
tests at the defaults, and with every knob moved eight `exp2f`, three `expf`, two `sin_turns`, two `recip`.
`EXPECT["HAT"]` is 120,000 against 73,059 measured for v0.47, so there is room; but nothing in the commits or
the ledger says what the strike is now. `rcost` for HAT at its defaults, for the runner's two "page moved"
panels, and for CYMBAL RING 127: four numbers for the ledger's row.

### T-C1 (C; counted here). 809 bytes of the DSP image, 70 bytes of route's room, one word of its data

- DSP image 1,047,766 of 1,048,575 (the build session's number, in the commit): **809 to spare**, after
  moving four machines' tables out. `fascia`'s object 155,544 -> 159,404 (+3,860), `route`'s 1,070 -> 1,530
  (+460), counted here from `sharc_code.json`.
- `route.asm`'s room is 0x200b4000..0x200b46c0 (1,728 B) and the build wants the code + 128 under it
  (`dsp.py:731`): 1,658 used, **70 to spare**. Its words: 79 of the 80 to `perc.asm`'s 0x200b4800.
- H-B1's fix moves code; R-B1's removes a copy; H-B2's is one test. O1 below adds about six statements to
  `route.asm` (inside the 70) and should be weighed against them.
- What is left to send over the link is small (`ddr_spans` in RIFT: SHFT's sine and the pool's header). The
  image also carries zeros as data: `route.asm`'s 128 B pad and its 316 B of words (`dsp.py:733-734`), 444 B.
  The next feature of HAT's size (4.3 KB of objects) does not fit by moving tables. O2 of v0.48 (the age
  loop's 1,156 B) is still open and is now worth more than it was.

### Read, and found sound

- `deps` against `closure`: Warshall with the row of k taken before the pass over i; `test_deps_match_their_
  closure_and_clear_cs` (40 random cases) passes here. A ring of two or three with every CS present: all
  refused; a chain: read. CS written "read or not", so a refused pair does not flicker back in.
- UP and CS before their first write: the words are loaded as zeros (`dsp.py:734`); `none_ran` leaves CS, and
  the next closure reads CS only for tracks in SINKS, then clears it: one block at most.
- The link's layout: FASCIA's, CONTOUR's, SPALL's and CONTACT's after the sample machines' (+0x14940,
  +0x14E00, +0x14F80, +0x15100), `link_tables` refuses an overlap or the WIRE area, the test checks each
  table's bytes and that none is still a DDR span.
- Readers of the moved tables outside their own branch: none found (`grep` of `.tables` over every program:
  GLASS, the reverb, the guard and route do not use FASCIA's; every walk branch has its `tables_in`).
- HAT at its defaults: every new word is written only under its knob's test, and the sample code's new
  branches are skipped at 0 / 1; `QNTY` under 64 gives 1..5 oscillators, never 6 or 0; MEM's draws come after
  `fewer` in both; POL alone sets one burst and `snx` -1 after it.
- The manual says a saved HAT with these controls moved sounds different now. It does; it is said.

## 3. Time and memory

The ledger's row is in this commit (`docs/qa/LEDGER.md`): the image and the two objects above, the route
routine's steps. **No JUNCTION step and no cycle was measured for v0.49** (no runner here); H-C3 names the
four that are missing.

## 4. What nobody asked

**Still to come** (a second commit on `qa/v0.49`): the sampler's pages, lists and naming, read whole from the
player's seat, the next subsystem in the charter's turn after v0.48's (the guard's left-out path). The users'
reports could not be read in this run (the bench was refused), so no complaint is named with its cause and
none is listed as unexplained: that part of the charter was **not done**, for the fourth review running.

The charter's questions, for the diff:

- *Does stock already have this?* Stock has no track-to-track FX source, so the loop rule is ours alone.
  Stock's machine pages do not go silent for a missing table; ours now all can (L-B1).
- *Measured or assumed?* The -72 dB / 100 ms end of a voice was measured for a single hit (v0.43's J-B2) and
  is assumed for a hit with repeats (H-B2). `EXPECT["HAT"]` 120,000 was measured before the pages (H-C3). The
  closure runs on the assumption that someone reads UP (R-C1).
- *The first five minutes with the new pages:* turn PULS on the init HAT: an echo, good. Close the hat (OPEN
  down, or LEAK down, the knob beside it): the echo is gone, with no sign why (H-B2). Turn TYPE to CLAP to
  try the next drum: it carries the hat's AVAL (H-B1).
- *What can never be seen:* L-B1; and H-B1, whose result depends on the track's history.
- *Tested by the session that built it:* G-C1. Both B findings in HAT sit exactly where its tests do not go:
  a second type on the slot, and a repeat after the hit has gone quiet.
- *A simpler way:* the loop rule in one place for both FX machines (R-B1); the HAT resets in `layer_words`.

## 5. Optimizations

None is committed: nothing here can measure a cycle or assemble `route.asm`, and the charter wants both.

**Proposed, O1: skip the closure when no FX machine asked for a track (R-C1).** `_deps` only when the OR of
CS[0..15] is not 0; otherwise UP = 0 as `none_ran` does. Simplest: CHORUS's (and CONTACT's, R-B1) render ORs
its bit into one more word, CSANY, cleared with CS; that is the 80th word of the 80. `closure()` gets the same
first line (`if not any(cs): return [0] * 16`). Expected, in the DSL's steps measured above: one FX track
1,278 -> about 610; one FX track with a route 2,589 -> about 1,580; a player with a CHORUS on a track pays as
now. What changes: a track routed into an FX track whose FX then starts to take it as SRC is read for one
block before it is refused (now: refused from the first). One block cannot run away. Size: under an hour with
the runner. No sound change otherwise, so no renders.

Carried and still open: v0.48's O2 (the age loop, 1,156 B), v0.46's and v0.47's O1 (JUNCTION's later blocks).

## 6. For the build session

1. H-B1: move the ten resets from `hat_pages` (`junction/program.py:734-737`) into `layer_words` (`:841`);
   the DSL case and the runner case (HAT with pages moved, then CYMBAL / SNARE / CLAP on the slot).
2. H-B2: the voice stays on while a burst is due (`live.py:634`, `program.py:1465`: `snx` not -1); the
   700-block DSL case; or, if the cost is not wanted, the manual says an echo needs a ringing hat.
3. R-B1: CS and the UP test in CONTACT's `track()` (`contact/program.py:306`), CHORUS's copy removed;
   `contact/live.block(deps=)`; the runner's CONTACT / CHORUS case; until then the manual's **Loops** line
   and the 0.49 note should not say "no route and SRC can feed back".
4. L-B1: LOADING / NO LINK on the RIFT machine pages while `smp_tables` is not 2; READY cleared at the DSP's
   start; the time to READY measured once.
5. G-C1: the runner's PULS 127 case over 40 blocks.
6. H-C2: `live.py:391`'s comment (or the constant), and MORPH's range in the manual.
7. H-C3: four `rcost` numbers into the ledger.
8. `TAKEN-v0.48.md`: G-B3, 2-B1, 2-C1, O2 and the carried O1s say "deferred (v0.49)"; a line each for where
   they are now. G-B3 is a B a player meets every bar under load.
9. `docs/routing.md:25`: "CHORUS on track t reads nothing from SRC s when t is in UP[s]": add that CONTACT
   is not covered, or cover it.

## 7. Not checked

- Anything on the SHARC or in the emulator: no runner, no emulator, no stock file. The gate's steps were not
  run; the full gate was not run (it is not the review's).
- H-B1 and R-B1 were read, not run: the DSL benches and CHORUS's model need the Machinedrum file.
- Cycles: none. The image's 809 bytes are the build session's number.
- The ColdFire side: `waverider_code.json` changed (the tables chunk and the version); the chunk's size, the
  image's spare bytes and the time to READY were not measured. No `csrc/` C file changed.
- The screens: no page changed in this release; HAT's pages 2 and 3 keep their names. Not looked at in the
  emulator.
- The users' reports (the bench).
- Part 2's subsystem: to come.
