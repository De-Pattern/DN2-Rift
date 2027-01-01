# Release review: v0.62-t24 (`rc/v0.62-t24`, `48b74538`)

Reviewer's pass of 2027-01-01, before the gate. Advisory: the build session decides every item.

**What was reviewed.** `rc/v0.62-t24` at `48b74538` against `rc/v0.62-t23` (`f1f9facd`, the source 0.62-t23 was gated
from; the tag `v0.62-t23` is the announcement's commit on `main`): 16 commits, 20 hand-written files, `fascia.asm`
regenerated. The build session's line (version, branch, commit `48b74538`, the last tag's source `f1f9facd`) reached this run after
the report was pushed and names the same two commits.

**How it was done: by reading, the float models, and (new for a review) the unit tests.** This session has no SHARC or
ColdFire emulator and no selas, so **no gate step, runner scene or emulator scenario ran**, and no cycle was measured.
`De-Pattern/DN2-Rift-bench` is not among this task's repositories (a scheduled run cannot add one): the users' reports
are QA's assessment of 2027-01-01 from the project, by id. With the owner's Machinedrum and Digitakt II files from the
project placed beside the tree (never in it), the models and the unit tests import here. Every number of mine says how
it was got.

Read whole: the diff of `link.c`, `pools.c`, `organ/program.py`, `organ/machines.py`, `strata/live.py`,
`strata/program.py`, `fascia/program.py`, `dsp.py`, `coldfire.py`, `gate_sharc.py`, `organ-l2.md`,
`memmap-footprint.json`, the new tests and scenes (`test_strata_program.py`, `emu_pools.py` section 18,
`emu_waverider_menu.py`'s unsaved takes, the runner's `orgl2` and `fxrest`'s three cases), both TAKEN files; around the
diff: `smp_save_recording`, `save_poll`, `save_fail`, `smp_save_again/drop/mine`, `smp_discard`, `edits_poll`,
`header_write`, `smp_pl_idle`, `smp_pl_quiesce`, LOAD TO PROJECT's three ends, `pools.c snapshot / apply /
write_owner`, `rec.c`'s failure screen, `dsl.py call / place / _const`, `asmopt.py`'s header; the assembled
`wr_fs_sub_otl2` in `fascia.asm`, instruction by instruction.

## Headline

**Nothing found that could harm a unit or lose a take. No grade A; no grade B in the diff; two grade B in Part 2.** The three changes hold
as read, and the two I could run hold as run: STRATA's LEV line on its model (below), and its unit tests (13 passed).

What the build session should know before the gate, in order:

1. **FASCIA's object now has 3,542 bytes to grow before the build stops** (C1). It had 24,646 at 0.62-t23: ORGAN's
   tables took the room behind it. It grew 1,122 bytes in t23 and 368 in t24.
2. **ORGAN's copy runs on every block of every project, ORGAN in it or not** (C2): about 690 cycles a block by the
   doc's own two figures. And the whole gain stands on the emulator's memory prices, which the unit has not confirmed.
3. **The list of unsaved takes gives up its oldest by a counter, not by need** (C3): the ninth *save of any kind* after
   a failed take can push that take off the list while seven places are free. Narrow; one line.

**Part 2 (SILT from the player's seat, on its model) found two things a player meets (B):** the level moves 33 dB
across MAT and GEST and MORPH turns the machine down to silence (S1); and a SILT voice goes on costing for 2 to 10 s
after its note whatever the AMP envelope does, with nothing to show it (S2).

What a tester will meet: LEV under a tremolo on STRATA is smooth now (on the model: 11.3 -> 0.9 at 6.7 Hz, 39.7 -> 0.8
at 20 Hz); ORGAN should cost less on the FUNC line if the memory prices hold; nothing else changes under the hands.

## Findings

### C1. FASCIA's object: 3,542 bytes left before `l2_spans` stops the build (computed)

`dsp.py:953`: with `PIPES_L2`, `FSC_L2_LOAD + len(fascia) + 256` may not pass `ORGAN_TABLES_L2` (0x200ddf00). From
`sharc_code.json` and `dsp.py`, computed here: `fascia` is 138,282 bytes at 0x200bb400, ends 0x200dd02a; **3,542 bytes
to the stop.** Before this release the bound was the span's end: 24,646 bytes at 0.62-t23. `organ-l2.md` gives the
room's addresses (and an end, 0x200dcc36, that is not this build's: 0x200dd02a) but not what is left.

Not a risk to a unit: the build refuses. It is a risk to the plan: every engine's code is in this object, the freeze's
fixes have cost 0.4 to 1.1 KB a release, and "LEV on a line in every engine" (deferred) is four or five more loops.
The tables themselves have 48 bytes of their 15,616 to spare. **Asked for:** the figure in `docs/stability` and on
the preflight's line beside the image's; and a decision now on where FASCIA grows next (the tables could sit at the
top of the span with the code free below them only if something else moves: better found on a quiet day).

### C2. ORGAN's copy: what it costs a project with no ORGAN, and what its gain rests on (read; derived, not measured)

- `fascia/program.py:5817`: `otl2` is called at the walk's entry on every block, unconditionally. As assembled
  (`wr_fs_sub_otl2`, read): one DDR read (READY), 16 DDR reads, 16 L2 writes, five L2 control reads and writes, about
  90 instructions. `organ-l2.md`'s own figures give its price: ORGAN's voices 9,866 cycles a block cheaper, the walk
  9,178 earlier: **about 690 cycles a block for the copy**, paid by every project for good, ORGAN in it or not. Small
  (a thousandth of the frame), but it is a standing per-block cost for a machine that may not be
  there, and `organ-l2.md` and TAKEN do not say it. Cheaper ways, if wanted: 4 words a block once the copy is whole (a
  wrong word then lasts 650 ms), or the copy only while a slot's type is ORGAN's or JUNCTION's (WHOLE cleared when
  none is).
- **The gain is assumed until the unit says so.** 25,642 -> 15,776 is on "memory at 34 / 160 cycles". `LEDGER.md`'s
  header still prices an access at 0.95 x 4 (L2) and 0.95 x 10 (DDR): on those prices the same change is worth about a
  twentieth of that and barely pays for its copy. The doc says the owner's photo decides; so the charter's question
  ("measured on the unit's model, or assumed?") has the answer **assumed**, and the ledger's header and the runner
  disagree about the unit. One of them should be corrected when the photo is in.
- **Right as read:** the chunk index is clamped both ways before it is used; the last chunk ends at the tables' end
  (3,892 words: 243 whole chunks and one from word 3,876); WHOLE is written before the last chunk's copy but in the
  same call, before any machine runs; the base is read once a block in `post_setup` and `rank`, so no voice holds an
  L2 address past the block READY went away in. `asmopt` removed the sub's own `R12 = TABLE_MAGIC` (it is loaded at the
  one call site, `fascia.asm:35`; whole-program facts, by design): correct today, and it means a second call site of
  `otl2` must be regenerated, never pasted.
- READY is only sent at power-on (`link.c:1256..1290`), so the guard never meets an ORGAN voice that costs DDR's
  price after it measured L2's, except in the first 163 ms.

### C3. The unsaved takes' list: `uns_add` takes the next place round the ring, free or not (read)

`link.c:695`: a slot not on the list gets `uns_next++ % UNS_N`. `uns_add` runs at the start of **every** save
(`smp_save_recording`), not at a failure, and a save that succeeds frees its place but does not wind the counter back.
So a failed take on place *i* is overwritten by the eighth save after it into other slots, successful ones included,
however many places are free, and the next directory write names its frames on the +Drive again (the fault this
release fixes).

How a player gets there: the failed take must still stand after eight more saves. `rec.c:2332` eats only YES and NO
on the failure screen and NO discards (`smp_save_drop`), so mostly it cannot; it can when NO does not discard
(`smp_save_mine` false: the save's owner or place no longer matches) and the take stays in RAM. Narrow, and the
result is the old fault, not a new one.

**Asked for:** a free place first (`smp_uns_slot[i] < 0`), the ring only when all eight hold a live take; and the
scenario the gate lacks: nine failed takes (what the ninth does is a decision: the comment says the oldest goes), and
a failed take followed by eight good saves, "still not named".

Also read and found sound: `dir_page` copies into `STAGE(1)` only where no save's window is open (`edits_poll`
returns on `sstate`; in `save_poll` the last window is already on the +Drive; `save_fail` clears `rx_dest`;
`apply` and END forget before they write; FORGET and BEGIN now refuse beside a save); the page and the header's sum
come from the same function, as do the project's list and the superblock's sum; an entry in the recordings' area is
only ever written by `smp_save_recording`, so a record left behind by NO (`smp_discard` does not clear it) can never
match a later entry that is not its own take; DIR is 4 KB in a 64 KB stage.

### C4. STRATA's LEV line: right on the model; two notes (run on the model; unit tests run)

Measured here on `strata/live.py` (defaults, note 48, LEV on a sine of depth 38 about 64; block edge over inside, the
unit test's own measure), `LEV_LINE` off -> on:

| LFO | 1 Hz | 6.7 Hz | 20 Hz | 47 Hz (one cycle a block) |
|---|---|---|---|---|
| edge / inside | 1.82 -> 0.77 | 11.27 -> 0.89 | 39.71 -> 0.82 | 92.78 -> 1.04 |

A LEV that jumps 30 <-> 110 with no trig (a trigless lock): the largest sample-to-sample jump 0.490 -> 0.065 of a peak
of 0.845. A standing LEV on a fraction (90.37): bit for bit the same with it on or off. `test_strata_program.py -k
"lev or fine"`: 13 passed here. The runner's STRATA LFO row already moves LEV (`sharc_waverider_m5.py:6771`), so the
gate holds the assembled line to the model.

- **Its cost is not in TAKEN.** From the generator: four operations a sample, 32 samples, and the set-up: about 140
  instructions a voice a block while LEV moves, nothing while it stands (read, not run). The budget prices a slot by
  its last measured block, so it follows a block late, as CONTOUR's glide does.
- **The first block of a note is never on the line** (`t == 0`: "a note begins at its level"). Right for a new note.
  For a re-strike over a voice that still sounds, what is left of the old note takes the new level in one step, as
  before this release. Not worse; said so it is a decision.
- `organ-l2.md` says "built with `DNFW_ORGAN_L2=0` every object is 0.62-t23's, byte for byte": true of the branch it
  was written on, not of this tree (the LEV line is in `fascia.asm` too). One clause.

### C5. Small things (read)

- TAKEN: PARK's sum is "deferred" with no release named, for the second review running, with the reason of a decline
  ("not worth a change of park.asm now"; `park.asm` has 22 bytes left). Say declined, or name the release.
- `fascia/program.py:5540, 5555`: FASCIA's switched-off L2 copy asserts its flag and counter below
  `SMP_TABLES_L2_END`; ORGAN's three words now lie under that end (`ORGAN_L2_CTL`). They do not meet today (0x200a69bc
  against 0x200a6ff0, computed); the asserts should name `ORGAN_L2_CTL` so they cannot.
- `dsp.py:282` says "its two control words"; there are three (the base).
- `smp_pl_drop_unsaved` zeroes the name's first byte only: the rest of `REC067` stays in the page on the +Drive
  beside an empty entry. Harmless (both sums are of the same bytes); a reader of a dump will wonder.
- The scene `orgl2` returns `ok: False` when `PIPES_L2` is off, so the way back (`DNFW_ORGAN_L2=0`) cannot pass
  today's gate as it stands: worth knowing before the day it is needed.

## The gate for this change

Every new thing brought its step with a control that fails: `orgl2` (a garbage copy is heard) in `gate_sharc.py`'s
groups; `notcopied` and `pools` 18 with `smp_unsaved_out = 0`; `fxrest`'s three cases against zeros. Nothing widened or
loosened that I could find. Not in the new scenes as read: C3's two; JUNCTION's organ voice under the
restart of `orgl2` (`jorgan` is not a restart scene); a failed take while a copy into RECORDED of another slot waits.

## Time and memory

Counted here from `sharc_code.json`, `f1f9facd` -> `48b74538`: `fascia` 137,914 -> 138,282 bytes (+368: the LEV line,
`otl2`, three base reads); every other object the same. The tables' L2 copy is not in the image (not zero-loaded).
**No cycle and no room in the image was measured by the review** (no runner here). From `organ-l2.md` (the build
session's run, memory at 34 / 160): ORGAN 8 x 8, 25,642 -> 15,776 cycles a block; the copy about 690 of that back
(derived, C2).

## What nobody asked

**Subsystem taken: SILT, whole, from the player's seat** (the next in turn after the last review's; Q-R-20 is its open
report). **How:** `silt/machines.py`, `silt-dsp.md` and `silt/live.py`'s voice life (`become`, `note`, `block`,
`_check`, the release) read; then the float model played as the DN2 drives it (`live.SlotVoice.dsp_block`, a block at
a time, the slot's first clear done before the note unless said). SILT 1 is the one built (`SILT_V1 = True`). **Every
figure below is the model's, measured in this session; none is the DSP's or the unit's**, and none is a cycle count.
The stock AMP envelope and filter come after SILT's output and are not in the model. Scripts: in the session's
scratchpad, about 150 lines, not kept.

### S1 (B). Level from one choice to the next: 33 dB across MAT and GEST, and MORPH is a volume knob down to silence

Init patch, note 60, velocity 127, held 1 s; peak dBFS / ms to 10 % of the peak:

| | BOW | SCRAPE | STACC | TREMO | SPICC | LEGNO | GLISS | FRACT | SWELL | QUAKE |
|---|---|---|---|---|---|---|---|---|---|---|
| FIBER | -2.4 / 74 | -4.5 / 80 | -10.7 / 57 | **-34.3** / 10 | -5.9 / 60 | -12.2 / 1 | -2.4 / 74 | -6.9 / 1 | -7.9 / 24 | -1.9 / 92 |
| SILT | **-22.0** / 43 | -21.8 / 45 | -24.7 / 37 | -23.8 / 43 | -22.6 / 38 | -5.1 / 1 | -22.0 / 43 | -0.9 / 1 | -23.6 / 236 | -23.9 / 42 |
| SKIN | -1.8 / 48 | -14.3 / 18 | -15.1 / 3 | -16.9 / 3 | -13.4 / 3 | -9.6 / 3 | -1.8 / 48 | -4.0 / 3 | -15.6 / 62 | -1.6 / 49 |
| FLUID | -3.0 / 80 | -12.2 / 38 | -18.2 / 12 | -19.7 / 12 | -14.6 / 15 | -9.6 / 4 | -3.0 / 80 | -4.0 / 4 | -14.9 / 124 | -3.0 / 79 |

- **FIBER under TREMO is 32 dB under FIBER under BOW**, and stays there whatever SPEED and PRESS do (SPEED 127:
  -32.1; PRESS 127: -28.0; SPEED 20: -42.4). A player who turns GEST from the init patch hears the machine go away at
  TREMO and come back at SPICC.
- **The SILT material is 20 dB under the others** on eight of its ten gestures; LEGNO and FRACT are at full level, so
  a GEST lock between them jumps 17 to 23 dB.
- **MORPH takes the level down all the way**: rms -8.1 dB at 0, -9.1 at 32, -18.5 at 64, -23.4 at 96, -26.6 at 112,
  **-51.8 at 127** (peak -33.5). From the seat it is a second LEV that ends in silence; the doc calls it a crackle.

None of this is a fault in the code; it is the first thing a player meets on the machine after the init patch, and
nothing on the screen says why a track went quiet. **Asked for:** the owner's ear on TREMO over FIBER and on MORPH
past 96; if they are not meant, a make-up gain a material and a gesture (a table of 40 constants) is the size of it.

### S2 (B). What a voice costs after its note, and what nobody can see

A 0.2 s note, then the note-off: seconds until the voice rests, which is when it stops costing DSP time:

| | rests after | under -60 dB of its peak after |
|---|---|---|
| init (FIBER, BOW) | 2.00 s | 1.62 s |
| GEST LEGNO | 3.01 s | 2.65 s |
| GEST STACC | 1.57 s | 1.27 s |
| VISC 0 / 127 | 2.36 / 1.39 s | 1.80 / 1.15 s |
| MASS 0 / 127 | 1.95 / 1.31 s | 1.62 / 1.12 s |
| MAT SILT | over 5.8 s (not in the run; the doc: about 10 s) | 5.8 s and more |
| MAT SKIN / FLUID | 0.32 / 0.30 s | 0.23 / 0.22 s |

The long tail is the owner's decision (2026-12-19) and sounds as meant. The question nobody asked is the other half:
**the stock AMP envelope comes after SILT's output (`silt-dsp.md:139..142`), so a track with a short AMP release is
silent in milliseconds while its SILT voice goes on rendering for 2 to 10 s**, at a sounding voice's full price, with
nothing on any page to show it. If each note takes a fresh voice, sixteenths on a FIBER track keep every voice the track has rendering; on the SILT
material they never rest. That is a candidate for the guard's load in Q-R-20's and Q-R-13's projects, and it is the
same whether or not a single tail is heard.

**Asked for:** (a) does the walk see anything of stock's voice state (the AMP envelope at zero, the voice freed)? If
it does, SILT (and every RIFT engine with a tail) can rest there; (b) if it does not, the FUNC line can at least count
the voices rendering under a closed gate, so a tester's photo shows it; (c) until then, a line in the manual: SILT's
own tail, not AMP's release, decides what a voice costs. I did not measure a cycle; the tail lengths are the model's.

### S3 (C). The first note, and a note after another material

- **A trig is late by 10.7 ms when the slot has just become SILT** (the lines clear first: 16 blocks with a note
  waiting; run: first sample at 512), and by **11.3 ms when its MAT differs from a note still sounding** (one block's
  fade, then the clear; run: first sample at 544). With the tails of S2 "still sounding" is nearly always, so a MAT
  lock on alternate steps plays every such step 11 ms behind the grid. By design (F147, F152), and not in the manual
  as far as I read. The same MAT retriggered: no gap, and no step at the trig larger than the wave's own (sixteenths
  at 167 BPM: 0.180 in a trig block against 0.193 elsewhere).
- **The init patch speaks slowly**: 10 % of its peak after 74 ms at note 60, 97 ms at 48, 121 ms at 24. A bowed
  string, as chosen; at sixteenths it never reaches its level (peak 0.32 against 0.78 held). The first note a player
  hears from SILT is a swell.
- **Velocity is worth 2.7 dB from 1 to 127** on the init patch (-5.1 to -2.4 dB peak). Stock's VEL to VOL comes after,
  so this may be as meant; said because it was never written down.
- **The top of the keyboard**: note 96 peaks at -13.2 dB, note 108 at -27.0 dB and sustains at -54.8 dB rms (the init
  patch dies above C7). Tuning, the wander off (VIBR, DRIFT, INST 0): FIBER within +0.8 to +3.2 cents from 36 to 90,
  **+6.2 at 96, +8.3 at 102**; the SILT material within 4.1 cents from 48 to 102 but **+22 at 36**; FLUID **-14 cents
  at 60, -34 at 72, -44 to -50 from 84 up** after 1.5 s: its melt (`live.py:605`, up to 160 (1 - TENS) cents down), by
  design, but a FLUID line beside another machine is a quarter-tone flat unless TENS is at 127, and no page says so.

### S4 (C). Knobs that change nothing you would hear on the init patch

Each of the 24 knobs at 0 and at 127, note 60, 1 s; the largest change in any octave band within 40 dB of the
loudest: GRAIN 0.4 dB, ROUGH 1.6, SPREAD 1.9, COHE 1.9 (and DRIFT 0.0, INST 0.5, which act on pitch: this measure
does not see them). Every other knob: 3.9 dB or more. No two renders were bit-identical, so `INERT`'s list is right
as far as this goes; these four are not inert, they are inaudible on FIBER, BOW, SOLO, which is where every player
starts. SPREAD has nothing to spread in SOLO. Whether "--" should also cover "does nothing you can hear here" is the
owner's call (his rule of 2026-12-20 was bit-identical).

### The charter's questions

- **Does stock already have this, and is ours weaker?** Stock's own voices end with their AMP envelope; SILT's does
  not use it (S2; whether the walk can read it is question (a)). A level that holds across a machine's own choices:
  ours moves 33 dB (S1); I did not measure stock's.
- **Measured or assumed?** The rest at -80 dBFS and the 1.5 s fade are the doc's, measured on the model there and
  again here (2.0 s to rest after a 0.2 s note; the doc's 2.4 s is after a held one). The 16-block clear is measured against `dlall`'s deadline
  (F147). **A protection that triggers needlessly:** the clear before a note of another material runs whether or not
  the lines hold anything the new material would read; I did not test whether a shorter clear would do.
- **The first five minutes:** a swell for a first note; GEST to TREMO: near silence; MORPH up: silence; MAT to SILT:
  20 dB down; a MAT lock: 11 ms late.
- **What can never be seen?** A voice rendering under a closed AMP envelope (S2); a note held back by the clear (S3).
- **Never tested because its builder wrote the test?** Level across MAT and GEST: no test or scene holds it. The
  tests hold the DSP to the model; nothing holds the model to a player's expectation of level or of timing.
- **A simpler way?** For S1, forty constants. For S2, one bit from stock, if it is there to be read.

**Random panels (all 32 controls uniform, a random note 24 to 96, 0.6 s held, 0.2 s released):** 110 panels: none wiped (no non-finite sample), none silent (every peak over -80 dB), none over 0 dBFS; the loudest -1.4 dB, the median -13.2 dB, the quietest tenth under -23.0 dB. So the model holds its ceiling and its guard is not met by a random panel; the 22 dB between the loudest and the quietest tenth is S1 again.

**The users' reports, each with a cause** (QA's assessment of 2027-01-01; the bench not read):

| report | cause in the source | state |
|---|---|---|
| Q-R-53 CONTOUR clicks while SIZE or CENTRE moves | knobs read whole, applied at the block's edge | fixed in 0.62-t23 (`contour.live.GLIDE`); a tester's word awaited |
| Q-R-54 STRATA's SCAN steps | the same | finer in 0.62-t23 (`FINE`); LEV on a line here (C4) |
| Q-R-56 FLEX takes 12 dB louder, old takes too | the lift moved from the FLEX voice to the entry's mark | as announced; 0.62-t23 made the saved take match |
| Q-R-55 unison as a lock and LFO destination | a request | parked (the freeze) |
| Q-R-13 fades; Q-R-20 SILT | the guard thinning voices; SILT's lines in DDR; **and S2: voices rendering after their note** | in work; S2 is a candidate cause nobody has priced |
| Q-R-43 FASCIA 2 feedback; Q-R-38 TUNE units | not in this diff | carried |
| JUNCTION hats and cymbals glitch | narrowed to three candidates (REVIEW-t22 J1) | **unexplained** |
| the unit restarted by itself (12-21) | `restart-reason.md`: a pin, by reading | **unexplained** |
| click when switching machines; a sample after CLEAR + reload; +DRIVE previews loud; "slight distortion on a sample"; Q-R-10; Q-R-14 | none found | **unexplained**, carried |

**Next in turn:** JUNCTION's DSP half (its hats' report is the oldest unexplained one), on the model if a session
again has no runner; then LIGATURE is not in the build, so CONTOUR.

## Optimizations

None made: no runner, so no cost and no bit-exact proof against the DSP. Proposed, not started: C2's lighter copy
(4 words a block once whole, or only while an ORGAN or JUNCTION slot exists): under an hour with the bench; S2 (a),
if stock's voice state can be read: the largest saving on offer for SILT projects, size unknown until (a) is answered.

## For the build session

1. C1: the 3,542 bytes written down and shown by the preflight; where FASCIA grows next.
2. C2: the copy's own cost in `organ-l2.md`; the ledger's memory prices or the runner's corrected once the photo is in.
3. C3: a free place first in `uns_add`; the two scenarios.
4. C4: the line's cost in TAKEN; the doc's clause.
5. C5: the five small things.
6. S1: TREMO over FIBER, the SILT material's level, MORPH past 96: for the owner's ear; a make-up table if not meant.
7. S2: can the walk read stock's voice state? If not, the count on the FUNC line and the manual's line.
8. S3: the two late trigs and FLUID's melt in the manual.

## Not checked

- Anything run on the DSP or the ColdFire: no gate step, runner scene, emulator scenario or cycle count. `orgl2`,
  `notcopied` and `pools` 18 are reviewed as text.
- The generated `fascia.asm` against its generator beyond `otl2` (the raw program regenerates here; `asmopt` and selas
  do not run in this session, so the committed object could not be rebuilt).
- The room left in the DSP image; the ColdFire chunk's size and stack.
- The screens (none changed by the diff as read); the manual.
- The bench: `feedback/LATEST.md`, the reports behind the ids, `RESUME.md`.
- The whole unit-test suite: started here, not ended when Part 2 was pushed (two cores, the models beside it); only
  `test_strata_program.py -k "lev or fine"` is reported (13 passed).
- SILT on the DSP, its cost, SILT 2, and SILT's MODE and QUAL beyond one row; the stock AMP envelope after it.
