# Release review: v0.62-t24 (`rc/v0.62-t24`, `48b74538`)

Reviewer's pass of 2027-01-01, before the gate. Advisory: the build session decides every item.

**What was reviewed.** `rc/v0.62-t24` at `48b74538` against `rc/v0.62-t23` (`f1f9facd`, the source 0.62-t23 was gated
from; the tag `v0.62-t23` is the announcement's commit on `main`): 16 commits, 20 hand-written files, `fascia.asm`
regenerated. No line from the build session reached this run; the branch is the newest `rc/*` without a review.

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

**Nothing found that could harm a unit or lose a take. No grade A, no grade B in the diff.** The three changes hold
as read, and the two I could run hold as run: STRATA's LEV line on its model (below), and its unit tests (13 passed).

What the build session should know before the gate, in order:

1. **FASCIA's object now has 3,542 bytes to grow before the build stops** (C1). It had 24,646 at 0.62-t23: ORGAN's
   tables took the room behind it. It grew 1,122 bytes in t23 and 368 in t24.
2. **ORGAN's copy runs on every block of every project, ORGAN in it or not** (C2): about 690 cycles a block by the
   doc's own two figures. And the whole gain stands on the emulator's memory prices, which the unit has not confirmed.
3. **The list of unsaved takes gives up its oldest by a counter, not by need** (C3): the ninth *save of any kind* after
   a failed take can push that take off the list while seven places are free. Narrow; one line.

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
  (a thousandth of the frame), but it is the first standing per-block cost RIFT adds for a machine that may not be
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

Still to come in this pass, as a second commit: **SILT, whole, from the player's seat** (the next in turn after the
last review's; its open report is Q-R-20), on its model and unit tests, which run here for the first time. The
charter's questions for the diff are answered in C1 to C4.

## For the build session

1. C1: the 3,542 bytes written down and shown by the preflight; where FASCIA grows next.
2. C2: the copy's own cost in `organ-l2.md`; the ledger's memory prices or the runner's corrected once the photo is in.
3. C3: a free place first in `uns_add`; the two scenarios.
4. C4: the line's cost in TAKEN; the doc's clause.
5. C5: the five small things.

## Not checked

- Anything run on the DSP or the ColdFire: no gate step, runner scene, emulator scenario or cycle count. `orgl2`,
  `notcopied` and `pools` 18 are reviewed as text.
- The generated `fascia.asm` against its generator beyond `otl2` (the raw program regenerates here; `asmopt` and selas
  do not run in this session, so the committed object could not be rebuilt).
- The room left in the DSP image; the ColdFire chunk's size and stack.
- The screens (none changed by the diff as read); the manual.
- The bench: `feedback/LATEST.md`, the reports behind the ids, `RESUME.md`.
- The whole unit-test suite was started here and had not ended when this was pushed: its result comes with Part 2.
