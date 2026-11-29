# Review of v0.34

The frozen source `rc/v0.34` at `165d333`, against the last released tag `v0.30` (`3e8ba58`): twenty-three
commits. Eighteen of them (v0.31, v0.32, v0.33) had `REVIEW-v0.32.md` and `REVIEW-v0.33.md`; this pass read
the five since `rc/v0.33`: fair turns (`ff690a0`), the runner's guardmark step (`f9ef2c5`), v0.33's review
fixes (`16c4053`: CONTACT and CHORUS at VOICES 1, CHORUS's room set up afresh on a NaN) and the two
regenerations. Reviewed 2026-11-29 by a fresh session, started with no message: `rc/v0.34` was the newest
`rc/*` with no review.

**How it was done.** This session had the stock OS 1.11, the Machinedrum and the Monomachine images, so the
Python side ran: CHORUS's and CONTACT's unit tests (104 passed, the new NaN test among them), and the DSL's
run mode on the real `perc.program.mnm_ages` (`docs/qa/v0.34/fair_turns.py`). It had **no SHARC emulator, no
ColdFire emulator, no build of the file and no access to the bench repository** (this session's GitHub scope
is the public repository only): no gate step, no runner step, no cycle count, no screen, no feedback report.
Each item says *read*, *run* (the model) or *measured*. Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 02:34 UTC with the build session's line: v0.34 TURNS, `rc/v0.34`, `165d333d`, the last
released tag `v0.30`, v0.32 and v0.33 reviewed and in their gates. `rc/v0.34` has not moved and is the commit
this report is on, so there is no second pass (the charter: one pass a release). The line agrees with what the
first pass took as its base and as its diff (fair turns and the guardmark step on top of v0.33). One thing
follows from it, *read*: which of this report's findings are also in the files now in their gates.

| finding | in v0.32 and v0.33 as well? |
|---|---|
| B1, B2, B3, C2, C4, C5 (fair turns, `LASTSKIP`) | no: v0.34's |
| C1 (the MARK check) | no: the guardmark step is v0.34's |
| B4 (two slots on an FX track when VOICES is not 1) | yes, wherever CONTACT (v0.31 on) or CHORUS (v0.33) is; it is v0.33's B1 |
| C3 (SMEAR's leave-out path has no "had sound to make" test for its mark) | yes, since v0.32's rule |
| B5, B6, C7 to C10 (the sampler's lists) | yes, and in every release that has the browser |

None could harm a unit, so none is a reason to stop a gate; whether B5 and B6 wait for v0.34 is the build
session's.

## 1. Headline

Nothing found that could harm a unit or lose saved data. The release's one feature does not do what its
name and its manual line say:

- **B1. Fair turns are two voices' turns.** With more held voices than fit, the same **two** (the last two
  in the order) are left out on alternate blocks, each silent every other 0.67 ms, and the others never
  wait. Run on the real order routine: three held voices give left-out slots 2, 1, 2, 1, ...; five give
  4, 3, 4, 3, ... One more store (the turn kept in the voice's key) gives 2, 1, 0, 2, 1, 0 and
  4, 3, 2, 1, 0: a turn each.
- **B2. A released voice gets no turn at all**, by the code's own rule. A sequenced note past its length is
  a released voice, so on a playing pattern the oldest tail is still left out block after block and stolen
  after 43 ms, exactly as in v0.33. The manual's v0.34 line promises otherwise.
- **B3. A held overload no longer ends.** A block the voice runs clears its strikes, and the two voices now
  run every other block, so neither reaches 64 in a row: nothing is stolen, and both are gated at 750 Hz for
  as long as the notes are held. **For the owner's ear** (section 5: illustrations, not firmware renders).
- **B4. v0.33's B1 is fixed for a machine picked in MACHINE SEL only.** The DSP still lets two slots of one
  track render CHORUS or CONTACT in one block; VOICES 1 is a start value the player can raise.
- The gate's new MARK check passes on a mask of all ones (C1); fair turns have no unit test and their only
  check passes at one block heard in two (C2).
- DSP code: **+228 bytes** as assembled (measured); v0.33 had 1,191 bytes of upload left.
- From Part 2 (the sampler's lists, read only): **B5. DELETE on a row deletes a sample ticked in another
  folder instead**, and with one tick the question is a bare "DELETE?". **B6. SELECT UNUSED does not look in
  the Sound Pool.**

## 2. Findings

**B1. The turns go round two voices.** *Run: `docs/qa/v0.34/fair_turns.py`: the real `mnm_ages` in the DSL's
run mode; which voice does not fit is the script's stand-in (the last of ours in ORDER, room for all but one),
not the guard's cost arithmetic.* `src/dnfw/perc/program.py:241-272`: a held slot with its bit in `LASTSKIP`
gets the sort key of age 1 for **one block**; its kept key (`keys`) is untouched, so after the block it ran it
is back at its real age, last again, behind the voice that was left out while it ran.

| case (notes struck together, then held) | slot left out, block by block |
|---|---|
| three voices, v0.34 | 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1 |
| three voices, no `LASTSKIP` (the control: v0.33's order) | 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2 |
| five voices, v0.34 | 4, 3, 4, 3, 4, 3, 4, 3, ... (slots 0, 1, 2 never) |
| **proposal**, three voices | 2, 1, 0, 2, 1, 0, 2, 1, 0, 2, 1, 0 |
| **proposal**, five voices | 4, 3, 2, 1, 0, 4, 3, 2, 1, 0, ... |

So "the voices left out take turns" (`guard.py:68-70`, the manual) holds for two of them. What those two get
is a 32-sample hole every second block. The mixcut check that carries the feature (`sharc_waverider_m5.py:5377`,
"each heard again in the last 16 blocks") passes on it, as it would on one block heard in sixteen.
The proposal, as run: the voice left out takes the newest age in its **kept** key, not only in the sort copy
(in `put()`, the same word stored to `keys + 4 * u` as well: one store; then it ages from there, stays ahead
of the voices that have not waited, and the most recent to wait is the first of them). With different costs
on the unit the pattern will differ; the runner's mixcut and fstress print who was left out on which block,
and that list is the thing to look at before and after.

**B2. Released voices are outside it.** *Run (same script) and read.* `program.py:250-266`: the turn is given
only when the slot's RELEASED word is 0. Three voices released: 2, 2, 2, 2, ... ; slot 2 released and the
others held: 2, 2, 2, 2, ... A released voice is one whose note-off has come (`program.py:153-159`), which on
the sequencer is every note past its LEN: a SILT line, a pad's tail, CONTOUR ringing out. The owner's v0.32
report (a FASCIA hit cutting a SILT line out for good) is this case whenever the SILT note is a trig and not
a held key; it still ends at `STEAL_AT` (64 blocks, about 43 ms) with the voice stolen. That released voices
give way first is v0.11's rule and a sound one; what is wrong is the claim. `gen_rift_manual.py:815`:
"so every track keeps being heard instead of the same one waiting until the load drops". Mixcut K3 holds
FASCIA and CONTOUR for the whole run (`:5311`), so the gate never puts a released voice at the back.
Either the manual says "held notes", or released voices take turns among themselves (the same key change,
behind every held voice): the build session's choice, then the owner's ear.

**B3. With held notes nothing is stolen any more, and the overload stays.** *Read; the pattern is B1's run.*
`guard.py:563-572` (v0.32's B4): a block the voice runs clears its strikes. Under v0.34's order the two
voices at the back run every other block, so their strikes never pass 1 and `STEAL_AT` is never reached.
Until v0.33 one voice was left out 64 blocks and then stolen: one voice gone, the rest clean, the load
down. Now: two voices each silent half the time, with hard edges (the buffer is zeroed, `guard.py:683-692`,
no ramp), for as long as the keys are down; the CPU mark is on throughout. Which is better to hear is not a
reviewer's call. Measured on a 220 Hz tone with the same block patterns (`docs/qa/v0.34/gating.py`; a tone
gated by a script, **not** the firmware's output):

| pattern | level | the loudest component added, against the 220 Hz partial |
|---|---|---|
| every other block out (v0.34's two voices) | -3.0 dB | 530 Hz at -3.9 dB |
| one block in 3 out (the proposal, three voices) | -1.8 dB | 280 Hz at -7.7 dB |
| one block in 5 out (the proposal, five voices) | -1.0 dB | 80 Hz at -12.6 dB |

A true round robin is quieter in its damage per voice but puts it in every voice. Questions nobody asked:
should a voice that comes back keep its place for a few blocks (fewer, longer holes); should a hole have a
ramp at each edge; and should a held overload still end in a steal after some time (stock's allocator ends
an overload by taking one voice, cleanly)?

**B4. Two slots can still run one track's FX machine in a block.** *Read.* `16c4053` puts CONTACT and CHORUS
in `ONE_VOICE_TYPES` (`pages.py:1312-1316`), so `rec.c:1189-1196` sets VOICES 1 when the machine is **picked
in MACHINE SEL**. The comment there says the rest: "Only when the machine is picked: a loaded kit keeps its
VOICES, and the menu raises them." The DSP is as it was (`chorus/program.py`, `HG.voice`: a slot renders
while `OWN[track]` is itself, and learns it lost the track a block late), so v0.33's B1 (the track's block at
0.56 where one chorus gives 0.24; CONTACT x 2 for 32 samples) is still there on any CHORUS or CONTACT track
whose VOICES is not 1: raised in VOICE SETUP, or the machine brought onto a DYN track by a route that is not
MACHINE SEL's pick. Which routes do that (a sound loaded from the browser, a track pasted, a kit from a
v0.31 to v0.33 test build) was **not played**. No unit test or runner case has a second slot on the track
yet. v0.33's fix (b), a last-rendered-block word in the track's room, closes it on the DSP whatever VOICES
says, and gives v0.33's B3 (the line plays the last sound at the next note, **still open**) its test.

**C1. The MARK check cannot fail on a mask that is too wide.** *Read.* `sharc_waverider_m5.py:6737-6740`: every
slot left out on the strike block must have its bit in `SKIPMASK`. A `SKIPMASK` of 0xFFFF passes. The control
(the same tracks never struck: mask 0) has no load at all, so it does not tell "a bit for each slot left out"
from "every bit whenever anything is left out". Ask for equality: the mask is exactly the slots left out
(a slot that sounded has no bit). The STEAL half has a real control.

**C2. Fair turns have no test below the runner.** *Read.* No unit test calls `mnm_ages`; the feature's only
check is mixcut's K3 LOOSE line, which needs the SHARC emulator and asks one thing (heard in the last 16
blocks). `fair_turns.py` runs the routine alone in under a second and shows the order: it, or its like in
`test/`, would have shown B1 before the runner did not. The check worth having on the runner: per track, the
blocks heard of the last 16 and the longest run left out, held to numbers.

**C3. SMEAR is outside the turns.** *Read.* `smear/stage.py:238-254`: SMEAR's own leave-out path sets
`SKIPMASK` and not `LASTSKIP` (it does not go through `guard.skipped`). A SMEAR voice left out is not
moved up. It is also the one path whose mark has no "had sound to make" test (v0.32's rule).

**C4. The guard's words are used up, with nothing to say so.** *Read.* `guard.py:71-72`: `LASTSKIP` is
`GUARD + 0xFC` and `END` is now `GUARD + 0x100` = 0x2DE100, which is `IDLE_STATE_DM` (`waverider/dsp.py:172`).
`END` is read nowhere in the tree: the next word added to the guard lands on idle_load's state with no
assert to stop it. One line: `assert END <= dsp.IDLE_STATE_DM`.

**C5. A bit for a slot that is no longer ours.** *Run (`fair_turns.py`, last case).* The turn loop tests the
bit and the RELEASED word, not whether the slot is ours this block: a stale bit on slot 9 (left out, then its
track's machine changed to a stock one) puts slot 9 first in ORDER for a block, its `MNM_NONE` sort key
overwritten. Harmless if both walks test the type before the guard (they are said to; not traced). The same
holds for whatever `LASTSKIP` holds at power-on: it is read on the first block before anything wrote it.

**C6. The record.** `docs/qa/` on `rc/v0.34` still ends at `TAKEN-v0.29.md`: no `TAKEN-v0.30`, `-v0.32` or
`-v0.33`, so declined cannot be told from forgotten (v0.33's C6, again). Read from the diff: of v0.33's
report, B1 is taken in part (B4 above) and B2 taken; **B3, C1 (the easing of a never-stolen machine with a
cost; CHORUS's cycles against its 12,000 floor), C3, C5 and the sampler's B4, C7, C8, C9 are not in this
release** and nothing says whether they are deferred. `rec.c:1183-1199`: the comments still name three
machines ("outside the three"); there are five.

Read and found sound, no finding: CHORUS's NaN reset (`chorus/program.py:255-263`, `live.py:68-76`): the
low pass is a one-pole on the wet, the wet is three linear taps of a line held to +-1 times 1/3, so its state
cannot pass 2 on a healthy track and the reset cannot trigger needlessly; a NaN in the line reaches the low
pass when a tap reads it and the room is cleared on the next block; the model clears the line as the DSP
does; the new unit test compares the DSP's program with live bit for bit through the NaN and asks for the wet
back (run: passed). The turn loop's registers (R9 to R13, I1, R0; `loop`'s counter word is `RANK_N`, free
between its other two uses). `LASTSKIP` is cleared after the order is made and before any walk, and both
walks that leave voices out (FASCIA's and the sampler's) read the one ORDER. The mark's bit and the turn's
bit are the same word (`guard.py:676-681`), so idle slots get no turn. The STEAL case and its control. The
gate's diff: `guardmark` added to `gate_sharc.py`'s groups and the runner's default steps; nothing loosened.
Commits all signed De-Pattern; no owner's name in the diff.

## 3. Time and memory

No cycle count (no SHARC emulator) and no build of the file in this pass.

| | v0.33 (`8c9a77f`) | v0.34 (`165d333`) |
|---|---|---|
| our DSP code as assembled (`sharc_code.json`'s parcels), *measured* | 190,264 | **190,492** (+228: perc +138, fascia +76, smp +14) |
| DSP upload, bytes to spare | 1,191 | not rebuilt |
| `mnm_ages`, the DSL's steps a block, nothing of ours on / sixteen of ours, *run* | 1,566 / 6,734 | **1,717 / 6,885** (+151 on every block; 1,925 / 7,093 with sixteen left out) |

The turn loop runs its sixteen passes on every block, left-out voices or none. One test of `LASTSKIP`
before it (zero: skip the loop) gives the 151 steps back on every block that left nothing out, which is
nearly all of them (proposed, section 5; the DSL's steps, not the unit's cycles).

## 4. What nobody asked

**The subsystem: the sampler's pages and lists**, the part `REVIEW-v0.33.md` did not reach (added in this
pass's second commit). The bench could not be read, so it is by turn, not by the feedback reports, and "each
complaint with a cause" is again not met. **Read, nothing played**: `smp_page.c:1340-2468` (names in a row, the
marquee, the SAMP list, the browser's two stores, marks, DELETE, LOAD TO PROJECT, SELECT UNUSED, the SAMPLE
ACTION menu, the browser's draw) and `rec.c:2462-2500` (its keys). About 1,150 of the file's 3,675 lines:
**the machine pages' cells and widgets (`:1-1340`), the waveform and SMEAR's cloud, and the recorder's, trim's
and LIGATURE's screens (`:2470-3675`) were not read.** Next in turn: FLEX and the recorder, which takes those
screens with it.

**B5. DELETE does not delete the row it is asked on when something is ticked somewhere else.** *Read.*
`smp_page.c:1870-1876`, `:1879-1911`, `rec.c:2478-2480`: DELETE takes the ticked samples if there are any, else
the row's. Ticks are kept while the player walks from folder to folder inside a store (`smp_fb_unmark_all`
runs on a store change, on closing, after a delete or a load: `rec.c:2465-2474`). So: tick one sample in
folder A, walk to folder B, RIGHT on a sample there, DELETE. The menu says "DELETE" and the question says
"DELETE?" (`:2431-2434`, `:2458-2461`: the count is shown only when it is more than one), YES, and the sample
in A is gone from the +Drive while the row asked on stays. The only sign is the title, "1 SELECTED", in place
of the folder's name. With two or more ticked the question does say "DELETE 2?", still not which. In PROJECT
RAM the same holds for UNLOAD. Ticks have to outlive the folder for MOVE SELECTED and MOVE HERE (`rec.c:2556`
enters a folder and keeps them, by design), so the fix is in the words: the menu row and the question say
when ticks decide, always with the count ("DELETE 1 SELECTED?"), or DELETE on a row that is not itself
ticked asks about that row.

**B6. SELECT UNUSED does not look in the Sound Pool.** *Read; not played.* `smp_page.c:1720-1759`: a slot counts
as used when a pattern's kit has a sample machine with it on SAMP, or a SAMP lock of that pattern names it.
A sample named only by a pool sound that a trig plays through a sound lock is in neither place: it is ticked
as unused and "UNLOAD n?" takes it out of the project. If the sample was a recording whose store on the +Drive
failed (v0.33's C8: it says SAVED either way), nothing else holds it. To confirm on the emulator: a pool
sound on a sample machine, sound-locked on one trig, then SEL UNUSED. The scan's other edge is handled well
(the project's base must agree from two pointers or nothing is ticked).

**C7. The browser never reads the library's state.** *Read.* `lib.c:107`: 0 not read, 1 no library, 2 ready,
-1 the device refused. `smp_page.c` and `rec.c` do not name `smp_lib_state`; every count is 0 unless it is 2
(`lib.c:946`), so a +Drive that refused, or was not read yet, draws as "+DRIVE EMPTY" (`:2341`). A player who
sees an empty library where his samples were has no way to tell a fault from a loss.

**C8. SEL UNUSED says nothing when it cannot tell, or when nothing is unused.** *Read.* `rec.c:2496`: the scan's
-1 (the project's base not found) and 0 both just close the menu.

**C9. The +DRIVE menu on a sample has six rows in a space for five and a bit.** *Read.* `:2125-2138`: LOAD TO
PROJ, LOAD TRK, SELECT ALL, MOVE SELECT, DELETE, NEW FOLDER; row six is at y 1 and its selection box runs
from y -1 (`:2440`, `:2465`). Whether stock's pixel setter (0x40113B90) clips a negative row was not looked
up; if it does, the box on NEW FOLDER has no bottom edge, and the owner's rule (nothing overflows or
touches) is not met either way. The SAMP list's title, "YES:OK NO:X FN+YES:D" (`:1557`), is twenty characters
in a bar 101 pixels wide: to look at on the gate's screen.

**C10. Testers' names in this file's comments**: `smp_page.c:1602`, `:1701`, `:1893`, `:1973` (v0.33's C9; the
lines only).

Read and found sound: `fit_name` and every buffer it writes (`nm[19]` for 14, `FB_W + 3` for 21, 11 and 21,
`t[FB_TITLE_W + 3]`); the marquee's clock and its key; the list comes up only on a turn of SAMP and closes by
itself after 20 s keeping the value; the scroll bars; the +Drive delete's order (samples, then folders
deepest first, each refused while it holds anything; the browser moved up when its folder went);
`lb_list`'s 16,384 entries in the mirror; SELECT UNUSED is offered in PROJECT RAM only, so its slot numbers
never reach the library's ticks; the sample machines' types 8..13 are the whole set that reads a slot (SMEAR
is 9; FLEX's 17 reads buffers).

*The questions, for the lists.* Stock has no sample list on this instrument; the Digitakt's is the measure,
and ours follows it closely. Where it is weaker: no sign of the library's state (C7), and ticks that outlive
the list they were made in (B5). *What can never be seen:* which sample a DELETE takes (B5), why SEL UNUSED
did nothing (C8), a +Drive that did not answer (C7). *Never tested:* whether any gate step deletes with a
tick in another folder was not looked for. *The first five minutes:* an empty PROJECT RAM says NO SAMPLES and
nothing about how samples get in; the manual's to answer.

For the diff, the charter's questions:

*Does stock already have this, and is ours weaker?* Stock ends an overload in its allocator: one voice is
taken, once, cleanly. Ours now has three mechanisms on top of each other (leave out, turns, steal), and for
held notes the third no longer fires (B3).

*Measured or assumed?* `STEAL_AT` 64 and `EASE_AT` 2 are v0.32's, chosen; the turn's "age 1" is chosen. None
has a figure from the unit behind it. What the player loses when the turn is wrong: B1's table.

*What can never be seen?* Which voices are being gated: the CPU mark says a voice was left out, not that the
same two are left out every other block. B4's double block. A turn that was never given (B2, C3).

*Never tested because its author wrote the test?* C1, C2: the feature's check was written to the number the
feature produced ("heard again").

*A simpler way?* B1's proposal is one store and removes nothing. Simpler still, to weigh: no sort override at
all, the left-out voice's kept key set to age 0 in `guard.skipped` (then `LASTSKIP`, its word and the loop go:
about 138 bytes of perc back). It moves a released voice up within the released ones too (B2), since the bias
is added after the key.

## 5. Optimizations and renders

**Done as commits: none** (the SHARC code is generated; this session cannot assemble or run it).

Proposed:

1. The turn loop skipped when `LASTSKIP` is 0: about 150 of `mnm_ages`'s steps on every quiet block (C-grade
   saving, no sound touched).
2. B1's key store, or the simpler way above (a behaviour change under overload only; the runner's mixcut and
   fstress lists before and after are its proof).
3. Standing: v0.33's list (WID's work out of the mono chorus: `docs/qa/v0.33/wid_mono.patch` on `qa/v0.33`;
   `track_init`'s clear in runs), and the older ones in the ledger.

**For the owner's ear**: five two-second WAVs sent with this review's message (made by
`docs/qa/v0.34/gating.py`: a 220 Hz tone whole, every other block out, one in 3 out, one in 5 out, and
silent after 64 blocks as v0.33's steal). They are illustrations of the block patterns, not renders of the
firmware.

## 6. For the build session

- `perc/program.py:259-266` `put()`: the turn kept in `keys` too (B1); then mixcut's and fstress's left-out
  lists read block by block. A unit test on `mnm_ages` alone (C2; `docs/qa/v0.34/fair_turns.py` is a start).
- `gen_rift_manual.py:815`: "held notes", or turns among released voices (B2).
- The owner's answer on B3 before the announcement says "fair".
- `chorus/program.py` / `contact`: the last-rendered-block word (B4, and v0.33's B3); a two-slot case.
- `sharc_waverider_m5.py:6737`: MARK's mask equal to the slots left out (C1). `:5377`: K3's check as blocks
  heard and the longest gap (C2).
- `smear/stage.py:249-254`: `LASTSKIP` beside `SKIPMASK`, or SMEAR through `guard.skipped` (C3).
- `guard.py:72`: `assert END <= dsp.IDLE_STATE_DM` (C4).
- `program.py:247`: no loop when `LASTSKIP` is 0; the bit ANDed with "ours" (C5).
- `docs/qa/TAKEN-v0.30.md`, `-v0.32.md`, `-v0.33.md` (C6); `rec.c:1183-1199`'s comments.
- `smp_page.c:2431-2434`, `:2458-2461`: the question and the menu row say when ticks decide, always with the
  count (B5). `:1720`: the Sound Pool in the scan, once confirmed (B6). `:2341`: a text for a library that is
  not ready (C7). `rec.c:2496`: a text for "none" and for "cannot tell" (C8). The six-row menu (C9). The
  names in `smp_page.c`'s comments (C10).

## 7. Not checked

- **The bench's feedback reports**: no access from this session (third review running).
- **Part 2's subsystem**: read only, nothing played, and about a third of `smp_page.c` (section 4 says which).
- Anything that needs the SHARC or ColdFire emulator: every gate and runner step (guardmark and mixcut K3
  LOOSE among them), the guard's real choice of which voice does not fit, cycles, which slot stock gives a
  retrigger at VOICES 1, the screens.
- The build: the file was not built, so the upload's and the image's bytes to spare are not known here.
- The regenerated `fascia.asm`, `perc.asm`, `smp.asm` against their programs: the runner's to say.
- The manual and the site beyond the v0.34 and v0.33 entries.
- How it sounds on the unit.
