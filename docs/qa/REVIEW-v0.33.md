# Review of v0.33, as re-cut

**This part is the review of `rc/v0.33` at `a1befe8`** (the re-cut of 2026-11-29: v0.33, v0.35 and v0.36's
changes and CONTOUR's feedback as one release), against the last released tag `v0.30` (`3e8ba58`): thirty-nine
commits. The first twenty-nine had `REVIEW-v0.32.md` to `-v0.35.md`; this pass read the ten since `rc/v0.35`
(`1fb1870`): the +Drive menu's key combination (`2dbc3ed`), a struck note kept a block (`e0d76e7`), CHORUS's
line cleared on a note only (`d035393`), LIGATURE's rows by loops (`a69c0d5`), the recorder's three fixes
(`8f00df3`), the emulator's paths (`27b38fb`), CHORUS's restart owed (`626da9a`), the manual (`66471cd`),
CONTOUR's centred feedback (`fc5af6d`) and the re-cut (`a1befe8`). The first review of `rc/v0.33` (at
`8c9a77f`) is kept below, unchanged. This pass's items are **R-B1 ... R-B7, R-C1 ... R-C7**, so they do not collide with it.

Reviewed 2026-11-29 by a fresh session, started at 12:56 UTC with no message. By the task's rule the newest
`rc/*` with no review is `rc/v0.31`, which is inside `REVIEW-v0.32.md` and inside this branch; `rc/v0.33` had
moved thirty minutes before and nothing had read its last ten commits, so this pass took those.

**How it was done.** The Python side ran, with the Machinedrum and Monomachine images: CHORUS's and CONTOUR's
unit tests (60 passed), and the DSP's programs in the DSL's run mode for the cases in `docs/qa/v0.33/recut_*.py`.
**No SHARC emulator, no ColdFire emulator, no build of the file, no access to the bench repository** (this
session has no tool to add a repository; fifth review running): no gate or runner step, no cycle count, no
screen, no feedback report. The guard emits only (`perc/guard.py`: "Emit only"), so everything about KEPT that
is not CHORUS's is *read*. Each item says *read*, *run* (the model) or *measured*. Steps are the DSL's, never
the unit's cycles. Nothing here is a gate result.

## R0. Fired a second time: the same commit

The task fired again at 13:06 UTC with the build session's line: v0.33 re-cut, `rc/v0.33`, `a1befe8d`, the last
released tag `v0.30`, v0.32 gating now, "review the rest since rc/v0.35 (`1fb1870`), CONTOUR's model change
above all". `rc/v0.33` has not moved and is the commit this report is on, and the ten commits since `1fb1870`
are what this pass read, so there is no second pass (the charter: one pass a release). CONTOUR's model change
is R-C3 and R-C4 (the 192-case run: none silent, 53 with the model kept; the peak 3 dB up; its claim and the
old model held by no test) and R3 (its block in steps: the worst down 70 %, the ordinary one up 381).

One thing follows from the line, *read on `origin/rc/v0.32` (`7f09d08`)*: which of this report's findings are
also in the file now in its gate.

| finding | in `rc/v0.32`? |
|---|---|
| R-B1, R-B2, R-B3 (KEPT), R-C1, R-C2 | no (`guard.py` there has no KEPT) |
| R-B4 SAVING that never ends | no; the same paths say SAVED there, the v0.35 review's B6, as known |
| R-B5 [+] and [-] | no |
| R-B6 TOO SHORT | no (NO ROOM there; R.LEN 1 refused above 150 BPM, the v0.35 review's B5) |
| **R-B7** ASSIGN replaces another machine on one key | **yes** (`rec.c`'s `smp_assign`, unchanged since); no unit harm, nothing to hold a gate for |
| R-C3, R-C4 (CONTOUR) | no (`CENTRED` is not there) |

## R1. Headline

**Nothing found that could harm a unit or lose saved data.** No bootstrap, updater, flash or +Drive write path
changed except the recorder's status word (`link.c`, R-B4), which changes what is said, not what is written.

What a player would meet, most important first:

1. **A struck note kept a block wipes a sounding CHORUS** (R-B1, *run*): v0.36's KEPT and v0.35's "clear on a
   note after a gap" meet. 34 dB down for nine blocks, and 12,323 more steps on the block after an overload.
2. **A kept note has no end** (R-B2, *read*): it is struck again on every block until one has time for it, not
   "one block late".
3. **SMEAR does not keep its note** (R-B3, *read*): the machine with the highest trigger floor still loses it.
4. **The recorder says SAVING for good** on every path that never queues a store (R-B4, *read*).
5. **[+] and [-] together**: no hold time, it leaves the octave moved, and it opens the browser on tracks that
   cannot take a sample (R-B5, *read*).
6. **ASSIGN after a take replaces another machine on one key** (R-B7, *read*; Part 2, not this diff).

## R2. Findings

### B: a player would meet it

**R-B1. KEPT and CHORUS: the line wiped while it sounds.** `perc/guard.py:683-690` (KEPT) with
`chorus/program.py:189-192` (the line cleared when this block has a note and the track did not render last
block). A CHORUS track sounds; a new note lands on a block the guard leaves the voice out of. v0.35: the note
was lost and the voice came back with its line whole (that review's B1, taken). Now the note is struck again
on the next block: a note's block after a one-block gap, the one case that still clears. *Run*
(`docs/qa/v0.33/recut_kept_chorus.py`, all wet, FB 100, TRIG OFF; the kept note as the trigger bit on the next
block, which is what `keep_triggers` writes):

| blocks after | kept (v0.36), against the note on time | note lost (v0.35), against on time |
|---|---|---|
| 301..309 | **-34.3 dB** | +0.5 dB |
| 310..329 | -1.3 dB | +0.3 dB |

and block 301 costs **19,192 steps against 6,869**: the 4,100-word clear on the block straight after an
overload, which is what v0.35's B1 took out. TRIG ON: -36.8 dB. The same question for CONTACT's once-a-block
was not run. A rule that would hold: clear only when the gap is longer than the guard can make it on a held
voice (more than `STEAL_AT` blocks, or simply more than one), or let a kept note carry a bit that says "not
a pause". The build session's choice; the case is ready as a unit test (the three runs in the script).

**R-B2. A kept note is struck again every block, without limit.** `guard.py:683-690`: `skipped()` sets the
slot's KEPT bit whenever the frame's trigger bit is set, and on the next block `keep_triggers` has set that
bit again, so a second leave-out keeps it again. Nothing counts it: the strikes are cleared only by a block
the voice ran (`around`'s `after`) or by `new_note` inside the voice (`fascia/program.py:3591`), and a steal
(`rests`) is undone by the very next trigger, which KEPT supplies. A trigger block asks the machine's trigger
floor (`_around_shared`: `R11 = PASS R13`), every time. So under an overload that lasts, the note waits as
long as the overload does and then starts, 5, 50 or 500 ms late, on stock's envelopes that began on time,
possibly after the key is up. The manual says "starts one block later (0.67 ms)". The gate's KEPT case
(`sharc_waverider_m5.py:6740-6763`) leaves the note out for exactly one block, so it cannot see this. *Read
only: the guard has no run mode.* **Is "late without limit" better than "lost"? Nobody measured or chose
it.** A bound is one test: keep only while the slot's strikes are under a few blocks (2 ms is a flam nobody
hears; 43 ms is a wrong note), and add the runner case "left out four blocks in a row from the strike".

**R-B3. SMEAR's struck note is still lost.** `smear/stage.py:238-258` is SMEAR's own leave-out path (not
`guard.skipped()`), and it has no KEPT. SMEAR's trigger floor is the largest there is (`SMR_FLOOR` 74,000,
`stage.py:322`), so it is the machine most likely to be left out on the block it is struck. The manual's line
("A note the DSP has no time for on its first block starts one block later") has no exception. v0.35 gave
this path `LASTSKIP` for the same reason (the v0.34 review's C3); KEPT needs the same three lines. *Read.*

**R-B4. SAVING that never ends.** `smp_page.c:3409-3413`: the line is SAVING whenever `smp_rs_for` is not
this take's slot. That is right between the name and the store. It is also what shows, for good, whenever the
store is never queued (`smp_rec_store_named` is called only from `name_done` and `name_cancel`,
`rec.c:1454,1475`): a take that ended with the RECORDER closed (`rec.c:796-797`: `rec_saved_slot` set, no
TRIM, no name), the RECORDER closed during TRIM or NAME (`rec.c:628`: "a recording mid-TRIM keeps what it
is"), and the 20 s watchdog (`rec.c:819`). Reopen the RECORDER: "SAVING 12", and nothing is saving. v0.35
said SAVED there, which was false; SAVING is false too and asks the player to wait. The gate's
`again_saving` state (`emu_rectext.py`) asserts exactly this text for a store that is another slot's. What is
true on those paths is that the take is in the project's pool and not on the +Drive: either queue the store
on them (under the name it has) or say so. *Read.*

**R-B5. [+] and [-] together** (`rec.c:2138-2154`). Three things, *read*:
- **No hold time.** The second key's first press opens the menu at once. A player who goes down an octave and
  straight up again with two fingers, the keys overlapping for an instant, gets the +Drive menu over the
  performance, with SETTINGS selected and ERASE MOD DATA one row above. A few hundred milliseconds of both
  held, or acting on the pair's release, costs nothing (the gate's control, `[+]` alone, would not catch a
  roll either way).
- **It moves the keyboard.** The first key has already done stock's step (the comment says so); the second is
  eaten. Every use leaves the octave (or, with a trig held, the trig's notes) one step off. The manual's line
  does not say it. Is the first key's step undone anywhere? Not that this pass found.
- **Its guards are three of ours** (`!rec_overlay && !smp_lst_open && !smp_fb_open`), checked before
  `smp_question_up()` (`rec.c:2211`). It opens with a stock question up, on the stock NAME screen, on BUS and
  on the tuning screen; the gate's step tries it from one place. And it opens the browser on any track: there
  LOAD TO TRK is offered, and on a track with no sample machine `smp_set_samp` returns -1 (`rec.c:1089`) and
  YES does nothing and says nothing.

**R-B6. TOO SHORT said for NO ROOM.** `rectrig.c:421-428`: the take is first cut to the room there is
(`frames = (cap / 2) & ~31`), then tested against the new 32 ms floor. A buffer with under 32 ms of room now
refuses with TOO SHORT; the cause is the room, and v0.35 said NO ROOM there. Test the floor before the cut.
Also: the floor is 468 BPM at 1x only. At 2x (3 ticks a step, `frames_a_scaled_step`) R.LEN 1 is refused
above 234 BPM, inside the instrument's tempo range; the manual says "up to 468 BPM". *Read.*

### C: untidy, fragile, or unasked

**R-C1. KEPT's place is unasserted.** `guard.py:80`: `KEPT = 0x2DE140`, a bare number between `MARK0`
(`0x2DE13C`) and PERC's state (`dsp.PERC_STATE_DM`, `0x2DE180`). It is outside `dsp.IDLE_STATE_BYTES` (0x40),
so `dsp.py:739`'s "idle_load state (zeros)" does not cover it; it is zeroed only as part of `STATE_BYTES`
(`dsp.py:404`). An assert on both (as the v0.34 review's C4 got for `END`), and one that the word is in a
zeroed load. *Read.*

**R-C2. Does stock hear the second strike?** `keep_triggers` ORs the bit into stock's own frame word
(`0x25C4AC`). If stock's voice code reads that word after our entry, its envelopes and LFOs restart a block
after they started. *Not read: needs the SHARC side.* One line in `guard.py` saying which it is.

**R-C3. CONTOUR's claim has no test.** `fc5af6d` says "119 of 192 surface/note/FDBK cases silent; this:
none" and changes no test. *Run* (`recut_contour_feedback.py`, this pass's own 192: 8 SURF x 6 notes x 4
FDBK, live only): **0 silent with the centred feedback, 53 with the model kept.** So the claim holds on this
grid, and is one parametrized test away from being held. Two tests now assert less than their words:
`test_v020_nothing_changes_at_or_below_b3_or_without_feedback` ("every sample is v0.19's") passes because
both of its sides are centred, and `test_v020_high_notes_with_feedback` still says "2 or 4 steps a sample".
The model kept behind `CENTRED = False` is run by nothing.

**R-C4. CONTOUR is louder at its loudest, and dearer at rest.** *Run:* the largest sample over the 192
cases is **1.167 against 0.824** (+3.0 dB); the tail's mean (DC) is unchanged (0.048 against 0.049). And every
CONTOUR block now pays for the mean, feedback or not: see R3. For the owner's ear: old projects' CONTOUR
patches with FDBK up sound different at every pitch, not only above B3 (the model kept went silent at C2 and
C3 too, in at least 12 of this grid's cases).

**R-C5. The recorder trig's scale is the pattern's.** `rectrig.c:181-192` reads the playing pattern's scale
(`pat[122202]`), as `rec.c:208` does. With the scale set per track, which scale does the trig's own track
play at? *Not read* (stock's layout); asked because R.LEN is counted in that track's steps.

**R-C6. The gate.** New steps came with their features (`emu_settings.py` 27 checks, guardmark's KEPT and
its control, `again_saving` and `again_not_saved`, the chorus tests), and nothing was loosened that this pass
found. Missing: `[+]` held then `[-]` (the code has both orders, the step one); TOO SHORT on a screen
(`WHY[5]` is drawn by no step this pass found); a scale case for `rt_trig` (TAKEN-v0.35 said B4 "needs
`emu_rectrig`'s scale case": not in the diff). `emulib/machine.py`'s fallback takes the stock file from a
second place: the gate's stock is hashed by preflight, so a wrong file fails; said here only because it is
the one change to where the gate's inputs come from.

**R-C7. A tester's handle in the public source.** `rec.c:203` and some 48 other lines carry one tester's name with
his words. Older than the rule of 2026-11-26 and not in this diff; `CLAUDE.md` says names stay in the bench.
"A tester" is how the newer comments say it.

## R3. Time and memory

Not measured on the unit's model (no runner). The DSL's steps, *run* (`recut_contour_steps.py`,
`recut_kept_chorus.py`):

| a block | v0.32's model (`CENTRED` off) | this release |
|---|---|---|
| CONTOUR, C3 (48), FDBK 0 | 11,821 | 12,202 (**+381**) |
| CONTOUR, F#4 (66), FDBK 64 | 21,903 | 12,211 |
| CONTOUR, F#6 (90), FDBK 64 | 41,617 | 12,227 |
| CHORUS, a held block | 6,869 | 6,869 |
| CHORUS, the block a kept note comes back | (note lost) 6,869 | **19,192** (R-B1) |

CONTOUR's worst block falls by 70 %, which is the release's real saving and lets `guard_expect` go. Its
ordinary block (no feedback, or at or below B3) rises 3 %: `fz` and `zm` are computed on every sample whatever
FDBK is. The commits' own byte counts (2,826 B back from LIGATURE's rows) were not measured again here.

## R4. What nobody asked

**The subsystem: the rest of FLEX and the recorder** (in turn, as the v0.35 review left it; the bench could
not be read, so not chosen by the users' reports, and "each complaint with a cause" is **not met, a fifth
time**). *Read in this commit:* the take's end and its phases (`rec.c:520-560`, `:780-835`, `:1425-1480`,
`:1884-1902`), the store's answers (`link.c:2517-2630`), the status box (`smp_page.c:3395-3415`), the trig's
length and refusals (`rectrig.c:174-195`, `:405-432`). R-B4 and R-B6 are from it. *Read in the second commit:* the naming
and assign steps (`rec.c:1296-1512`, `:1903-1945`, `:1062-1080`). **Not reached:** the trim screen's own
drawing and knobs, the DSP's recorder and FLEX's voice (`sampler/program.py`), MUTE/BUS. **Next in turn: the
link and the loader.**

From the second commit, *read*:

- **R-B7. ASSIGN changes a track's machine on one key.** After a take, "ASSIGN SAMPLE TO TRACK?" takes any of
  the sixteen [TRIG] keys (`rec.c:1936-1941`). On a track whose machine is not a sample machine,
  `smp_assign` (`rec.c:1070-1071`) commits ONESHOT there first, "as the DT2's audio tracks". On the DT2 every
  track is a sample track; here the key next to the one meant replaces a FASCIA, SILT or FM sound's machine,
  with no second question and no word of it on the screen. What becomes of the old machine's settings is
  stock's machine change (*not read*); MACHINE SEL itself wants a YES. Either ask ("TRK 5 IS FASCIA: REPLACE?")
  or offer only the tracks that already hold a sample machine.
- **A failed assign says nothing** (`rec.c:1938-1940`): `smp_assign` returning -1 (stock refused the machine,
  no owner) goes back to the RECORDER as if NO had been pressed.
- **Our own naming screen is still the fallback** (`rec.c:1375-1377`: `sn_open` returning 0 leaves `PH_NAME`,
  ours, with the character stepping the charter calls the weak one). When does `sn_open` return 0 on a unit:
  another name screen pending (`sn_state`), or the main view not ours. Nothing counts how often; `sn_opens`
  counts only the successes. A counter of fallbacks, read by the gate's naming step, would say whether the
  weak screen is ever met.
- **The stock NAME screen's NO stores the take** (`rec.c:1503-1507`, `name_cancel`): that is the documented
  way (a recording keeps its name and goes on to ASSIGN), and it is right; noted because a screen that
  "closed without one" after 3,000 frames unseen (`sn_at`) takes the same path, so a NAME screen that never
  came up stores the take under its number with no sign. By design, unseen.

*The questions, for the diff.* **Does stock have this?** Stock has no guard, so it has no KEPT to compare. Its transpose keys each act alone on
the press, which is why a pair of them cannot be a clean combination (R-B5's octave step); FUNC with one key
would be. **Measured or assumed?** "One block late" (R-B2) is assumed: the
case that is tested is the only one where it is true. The 32 ms floor is a choice with no measurement in its
comment (why not 10 ms?); the 0.002 a sample of CONTOUR's mean was picked by ear, which is the right
instrument for it. **What can never be seen:** a note that came late (the CPU mark lights for the leave-out,
nothing says the note was kept, which is fine, but nothing says it was dropped either, once a bound exists);
LOAD TO TRK doing nothing (R-B5); SAVING for a store that does not exist (R-B4). **Never tested because its
author wrote the test:** KEPT for one block only; `again_saving` asserting the wrong store's SAVING; the two
CONTOUR tests of R-C3. **A simpler way:** for R-B1 and R-B2 together, one rule: a note is kept for at most N
blocks, and CHORUS clears only after more than N blocks without a render.

## R5. Optimizations

None done (the report came first). **Proposed**, small: CONTOUR's `fz`/`zm` skipped while FDBK is 0 and has
been since the note began (about 381 steps a block back, R3); it changes the model when FDBK is turned up
mid-note unless `zm` goes on running, so it needs its own likeness run. One to two hours.

## R6. For the build session

- R-B1: `recut_kept_chorus.py`'s three runs as a unit test; the clear's rule.
- R-B2: a bound on KEPT; the runner case with four blocks left out from the strike.
- R-B3: KEPT in `smear/stage.py`'s leave-out path.
- R-B4: SAVING only for a store that is queued (`smp_rs_for == slot && smp_rs_last == 0`).
- R-B5: a hold time or act on release; the octave; `smp_question_up()` and `sn_up()` among the guards.
- R-B6: the floor before the cut to the room; the manual's "468 BPM" at 1x.
- R-B7: ASSIGN on a track with another machine: ask, or do not offer it.
- R-C1: asserts for `KEPT`. R-C3: the 192-case test; the two stale docstrings.
- The manual's line for KEPT ("starts one block later") once R-B2 is decided.

## R7. Not checked

The SHARC code against its models (the runner), every ColdFire path on a screen, the build and its preflight,
cycle counts, LIGATURE's loops (`a69c0d5`: generated code, held by the runner's bit-exact step, not read),
CONTACT under KEPT, the bench's feedback reports, and what R4 lists as not reached.

---

*The first review of `rc/v0.33`, at `8c9a77f`, follows unchanged.*

## Review of v0.33

The frozen source `rc/v0.33` at `8c9a77f`, against the last released tag `v0.30` (`3e8ba58`): twenty commits.
The first eight (v0.31, v0.32 as frozen at `decd41a`) had `REVIEW-v0.32.md`; this pass read the twelve since:
v0.32's review fixes (`e57051e`, `5f54e26`, `c8b2e02`), the room pass (`3b449b8`, `41fd2a7`) and CHORUS
(type 28, `1ec87a7` and after). Reviewed 2026-11-29 by a fresh session, started with no message: `rc/v0.33` was
the newest `rc/*` with no review. (`rc/v0.31` has none of its own; it is inside `REVIEW-v0.32.md`.)

**How it was done.** This session had the stock OS 1.11, the Digitakt II 1.17, the Machinedrum and the
Monomachine images, so the Python side ran: the build (`dnfw mods apply`, preflight 21/21), CHORUS's and
CONTACT's unit tests (103 passed), and the DSL's run mode and `live.Voice` on the cases in `docs/qa/v0.33/`
(`chorus_cases.py`, `trig_restart.py`, `wid_mono.py`). It had **no SHARC emulator, no ColdFire emulator and no access to the bench
repository**: no gate step, no runner step, no cycle count, no screen, no feedback report. Each item says
*read*, *run* (the model) or *measured* (from the build). Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 02:11 UTC with the build session's line: v0.33, `rc/v0.33`, `8c9a77f4`, the last
released tag `v0.30`, `rc/v0.32` at `502205c` in its gate, v0.31 folded into v0.32. `rc/v0.33` has not moved
and is the commit this report is on, so there is no second pass (the charter: one pass a release). The line
agrees with what the first pass took as its base. One thing follows from it, *read*: of this report's
findings, these are also in the v0.32 file now in the gate, since they are not CHORUS's:

| finding | in `rc/v0.32` (`502205c`)? |
|---|---|
| B1, CONTACT's half: two slots of a CONTACT track both write a block on a new note (x 2 for 32 samples) | yes (CONTACT's OWN is v0.31's) |
| C1, first point: a never-stolen slot eased on every left-out block | yes, harmless there (CONTACT is a pass-through) |
| B4, C7, C8, C9 (the sampler's naming, the comments) | yes, and in every release since v0.46 or earlier |
| B1's chorus, B2, B3, C3, C5, TRIG ON | no: CHORUS is v0.33's |

None could harm a unit, so none is a reason to stop v0.32's gate; whether they wait for v0.33 is the build
session's.

## 1. Headline

Nothing found that could harm a unit or lose saved data. CHORUS's DSP code is its model and kittito's chorus
bit for bit in every case its tests run. What is weak is everything around the chorus that those cases never
leave one slot, one note and one power-on to see:

- **B1. A second note on a CHORUS track can run the chorus twice in one block.** With the old slot walked
  before the new one, the track's block peaks at 0.56 where one chorus gives 0.24, and the line is fed the
  same 32 samples twice. A click on a retrigger. CONTACT has the same double block.
- **B2. One NaN in the source and the track's chorus is silent until power-off, with no sign.** The line is
  cleared once a power-on; nothing ever clears it again. The gate's garbage case passes on exactly this state.
- **B3. The line keeps the last sound and plays it at the next note** whenever rendering has stopped in
  between: 33 ms at about half level on the default patch, 134 ms and louder than the source at FB 100.
- **C1. CHORUS is the first never-stolen machine with a real cost, on the easing v0.32's review left open
  (its C2).**
- Memory: the DSP upload has **1,191 bytes** left, the image **1,301**. The room pass's 3,844 bytes are spent.
- From Part 2 (the sampler's naming, read only): **B4. RENAME does not rename the sample on the +Drive**, and
  the renamed slot stops counting as that sample, so it can be loaded a second time.

## 2. Findings

**B1. Two slots of one track both render in the block of a new note.** *Run: `chorus_cases.py` case 1, the
DSL's run mode on two slots of track 6, in walk order; the stock allocator's choice of slot not seen.*
`src/dnfw/chorus/program.py`, `HG.voice`: a slot renders while `OWN[track]` is itself; a note sets
`OWN[track]` to the struck slot. The old slot learns it lost the track only when it next runs. If it is walked
before the new slot on the note's block, it renders (still the owner), then the new slot claims the track and
renders too: the track's one state and line advance 64 samples on 32 samples of source, and both slots'
buffers hold a block.

| the note's block and after | the track's peak | one chorus's | max difference |
|---|---|---|---|
| the old slot walked first: block +0 | **0.5644** | 0.2393 | 0.3272 |
| block +1 / +2 / +3 | 0.2424 / 0.1727 / 0.2388 | 0.2025 / 0.1723 / 0.2388 | 0.0400 / 0.0189 / 0.0003 |
| the new slot walked first (the control): every block | as one chorus | | 0.0000 |

A track on CHORUS or CONTACT starts at VOICES DYN (`pages.py:1307`: the one-voice mask is FASCIA, LIGATURE
and DIGIDRUM), so stock is free to give each note another slot. Whether it does on a retrigger, and how often
the new slot is the later one in the walk, needs the emulator. No test or runner case has a second slot on the
track: `test_chorus_program`'s docstring says "one voice a track" and no test in it has two.
Fix, two ways: (a) FX machines in the one-voice mask (one line; a retrigger then steals its own slot, if
stock's allocator does that, to be seen on the sweep); (b) a word in the track's room holding the block it
last rendered (the block count is already kept): a slot that finds this block's number there writes zeros.
(b) also gives B3 its test. CONTACT needs (b) or (a) as well: its double block is x 2 for 32 samples.

**B2. A NaN in the line never leaves.** *Run: case 2, `live.Voice`.* `chorus/program.py`, `track_init`: the
room is cleared when its first word is not `TRACK_MAGIC`, so once a power-on. The line's input is held to +-1
by MIN and MAX, which stops infinity but, as `dsl.py:190-197` now says of the core, not a NaN. One NaN sample
reaches the line, then the wet, then the feedback's low pass, whose state it never leaves:

| the source | later blocks with a non-finite sample, of 599 |
|---|---|
| clean (the control) | 0 |
| one +inf sample | 0 |
| **one NaN sample** | **580, the last at block +599** |

From then the walk's sanitizer zeroes the slot on every block: the track is silent, the page looks as before,
and changing the machine and back does not help (the room's magic stays). The commit's own words: "a NaN left
there would stay in the feedback". **How a NaN gets into a healthy source was not found** (the input is the
converter's; a track's block is after stock's chain); the grade is for what it costs when it does, and for the
gate step that would not see it: the runner's "garbage input" case (`sharc_waverider_m5.py`, `step_chorus`)
asks only that 8 blocks of junk leave nothing non-finite, which a dead chorus satisfies for ever. It has no
positive control, as v0.32's review said of CONTACT's.
Fix (about ten instructions a block; 1,191 bytes are left): at the top of `render`, a state word that is not
within +-1 (`lpL`: `NOT (ABS lp <= 1)` is true of a NaN) clears the room's first word, so `track_init` runs.
The case: the junk, then clean noise; the wet must be back within the fade (64 blocks); the control, today's
code, stays silent.

**B3. The line is the last note's.** *Run: case 3; when rendering stops was read, not seen.* The same single
`track_init`. When the track's voice stops rendering and later starts (the machine changed away and back, a
pattern or kit without CHORUS on that track and then one with it, the owning slot given to another track's
note), the taps read what the line held when it stopped:

| knobs | silence in: peak out (the source was 0.5) | above 1e-4 for |
|---|---|---|
| defaults (MIX 127, FB 0, DEL 64, DEP 64) | 0.2447 | 33 ms |
| FB 100 | 0.6949 | 134 ms |
| DEL 127, DEP 127 | 0.2090 | 87 ms |

Played straight on it is the chorus's proper tail. Played seconds or minutes later, on the attack of a new
note, it is a ghost of other material. The start-up fade does not cover it: its count is in the same room and
is past 128. Which of the three ways the unit takes most (above all: does a slot whose stock voice has ended
keep type 28 in the frame and keep rendering?) needs the emulator. If it does keep rendering, there is no
ghost there and the cost is the other finding: a CHORUS track costs its whole chorus on every block from its
first note on, heard or not (6,985 of the DSL's steps a block against 933 for a slot with no note, case 4).
Fix: B1's word (b). A render that finds the last rendered block is not the one before clears the line (or
`count`, which mutes the wet 43 ms: worse on a note's attack). The clear is 4,116 stores, see C1.

**C1. The guard around CHORUS.** *Read; steps run (case 4); no cycle count.*
- `fascia/program.py:3946`: CHORUS is guarded as CONTACT (`floor=G.IDLE_FLOOR`, no strikes, never stolen).
  `guard.py:625-627`: with no strikes kept the cost is eased on **every** left-out block, toward the floor.
  `REVIEW-v0.32.md` C2 said this "matters the day CONTACT's body costs something". That is this release, and
  the code is as it was. It is the v0.32 fault (`decd41a`: let in on a guess near nothing) for one slot.
- The floor is 12,000 cycles and assumed. CHORUS's cost on the unit's model is printed by the runner
  ("chorus cost") and held to nothing; no commit gives it. Its line, its state and its tables are all in DDR
  (the cost model's dearest memory): every sample reads six line words and writes one. **To measure: is a
  block under 12,000, and under `AUDIBLE_COST` (8,000), below which a left-out block shows no CPU mark?**
- The track's first block: 19,386 steps against 6,985 (the room's 4,116 words cleared in one loop), on a
  note's trigger block, once a track a power-on. More with B3's fix. In runs over several blocks it costs
  nothing to hear: the wet is muted for 64 blocks anyway.
- A CHORUS block left out is 0.67 ms of hard silence in a sustained sound, and the line then skips 32 samples
  of its source. For a voice that is a tick; for an effect on a pad it is the worst place for one. The
  stress case asks only "no more voices left out than without"; it does not ask whether CHORUS itself was.

**C2. Room.** *Measured, section 3.* 1,191 bytes of DSP upload, 1,301 of image. CONTACT's body does not fit.

**C3. What CHORUS's steps cannot fail on.** *Read.*
- Every runner case and every unit test is one slot, one track, one note stream, one power-on (B1, B2, B3).
- The runner's DEL is 6 in every exact case and 0..11 in "every knob moving"; long delays run only in the unit
  test's run mode. The same instructions, so low risk; DDR line reads at DEL 127 are never run on the SHARC.
- The ColdFire step is CONTACT's with the names changed: p-locks on GAIN and LEV only. SRC p-locked or under
  an LFO switches the source inside a sound with no fade: is SRC meant to be an LFO destination?
- `ch_skip_fade` pokes the count in all but one case, so the fade's end is checked once, at defaults.

**C4. Two FX tracks as each other's source** (v0.32's B1, second part) is still open and now has CHORUS's
FB in the loop. The line is held to +-1; the dry path is not. *Not run.* A CHORUS or CONTACT track whose SRC
is another FX track could read x 0 as its own does, until someone wants chains.

**C5. Work never read.** *Read.* `mfx2/chorus.py`, `prepare`: WID's smoothing, floor and both 13-term series
(sin and cos) run twice a block; in mono (`chans == 1`) `sample` returns before A or B is read. Skipping
them when `chans == 1` changes no output word. *Run (`wid_mono.py`, section 5):* 102 instructions a block.

**C6. The record.** `docs/qa/TAKEN-v0.30.md` and `TAKEN-v0.32.md` are not in the tree, so this pass could
not tell declined from forgotten. *Read:* v0.32's B1 to B4 are in (`e57051e`: the sanitizer to
`max(FASCIA_TYPES)`, the mark's trigger bit, VOICES back to DYN, strikes cleared by a run block); C2 stands
(C1 above); C1 (no case reaches a steal), C4, C5 and the trigger kept for the next block were not looked for.

Read and found sound, no finding: the room pass's registers (SILT's copy loops on I1, kittito's I3 moved to
I4; CHORUS's own loops post-modify I1 and I4 only); the DDR map (`dsp.py:265-268`: sixteen rooms of 0x4400
end under `SILT_DELAY_DDR`, asserted; OWN words apart from CONTACT's); the tap's reach (DEL 127 and DEP 127
read at most about 2,150 words back in a ring of 4,096, computed); the source at x 0 not read (`c8b2e02`,
`08fb378`: right, and the model changed with it); `rec.c:1197-1211` (VOICES back to DYN only from the 1 we
set); `fmt.c`'s shared `gain_text`; the sweep's change (no reset between picks, a player's 3 kept); the
gate's diff (CHORUS's unit test, runner step and ColdFire step added; `5f54e26` narrows flexcore's Monomachine
checks to when one is offered, as v0.32's C4 described; nothing else loosened); commits all signed De-Pattern;
no owner's name in the tree.

## 3. Time and memory

No cycle count (no SHARC emulator). *Measured* by building this tree on the stock image:

| | v0.32 review (`decd41a`) | v0.33 (`8c9a77f`) |
|---|---|---|
| 2 MiB image, bytes to spare | 3,220 | **1,301** (2,095,851) |
| DSP upload, bytes to spare (of 1,048,575) | 1,967 | **1,191** (1,047,384 unpacked) |
| our DSP code as assembled | 190,274 | 190,264 (fascia 144,908: -32; smp 24,232: +22) |
| the ColdFire's C chunk | 211,964 | 215,772 (+3,808: CHORUS's page, formatters, logo) |

- The room pass gave 3,844 bytes; CHORUS's code, v0.32's fixes and 768 bytes of DDR tables took them and 776
  more. **The next DSP feature needs another room pass first**, and the image is the second limit now.
- This tree's file: sha256 12c0879c28f69f729162eda1e87957084f09073e32ae3c502f5ff9833e8b694b, preflight 21/21,
  not gated. If the build session's differs, one of the two trees is not `8c9a77f`.

## 4. What nobody asked

**The subsystem: the sampler's pages, lists and naming**, next in turn after the guard (the bench could not
be read, so it was not chosen by the feedback reports). **Only its naming was read** (second commit of this
pass): `rec.c:1240-1480` (the stock NAME screen, our fallback, folders, RENAME), `lib.c:575-905` (folders,
rename, the recording's store), `link.c:1836-1880` and `:2247-2300` (a slot's names, a slot matched to its
library sample), `:2520-2605` (a recording into +DRIVE > RECORDED). About 600 of the sampler's 16,000 lines.
**`smp_page.c` (the pages and lists, 3,675 lines) was not read: the next review finishes this subsystem**
before FLEX and the recorder. Nothing was played: no emulator. Three findings, all *read*:

**B4. RENAME renames the project's slot and not the sample on the +Drive, and the slot then no longer counts
as that sample.** `rec.c:2537-2540` (the browser's RENAME) ends in `link.c:1859` `smp_name_set`: the slot's
short and long names change. The library entry keeps its name: `lib.c:861` `smp_lib_rename` has no caller
anywhere in the tree. `link.c:2255` `smp_lib_slot_of` matches a library sample to a slot by identity **and**
by both names (`:2276-2295`), so after a rename the +DRIVE browser shows that sample as not loaded, previews
it from the +Drive, and LOAD TO PROJECT loads it a second time into another slot. Stock's own (the Digitakt's
rename) renames the file. Two ways: call `smp_lib_rename` for the slot's library sample when it has one (the
identity word says which), or match by the identity alone once it is set (v0.39's reason for the identity was
names that are equal, not names that differ). To be confirmed on the emulator before either.

**C7. CREATE FOLDER fails with no sign.** `rec.c:1436-1440`: `smp_lib_folder_make_in`'s result is not read.
It is -1 when the 128 folders are used, the +Drive refused the write or the library is not formatted
(`lib.c:818-826`, `:600`); the screen goes back to the browser exactly as on success. `smp_lib_folder_room` lets
the browser ask about the depth limit before offering it (whether it does: `smp_page.c`, not read); the other
cases have nothing.
A name that exists already returns the old folder, also silently (harmless).

**C8. A recording that did not reach the +Drive says SAVED.** `smp_page.c:3404-3405`: the label is
"+DRV FULL" only for `smp_rs_last == 2`; 3 (no library, a refused read or write: `link.c:2562`, `:2586`,
`:2600`) reads "SAVED n" as a stored one does. True of the pool, not of the +Drive, and the player cannot
tell which. The store runs later than the label is first drawn, so the label can also show the take before's
result until `rs_poll` gets there (*read, not run*).

**C9. Testers' names and words in the public tree.** `CLAUDE.md` keeps Discord names and messages in the
bench. Comments in the source still carry a person's name or handle with a quoted report, among them
`csrc/sampler/link.c:2285`, `scripts/emu_coupled_rstrt.py:1`, `src/dnfw/glass/program.py:39` and
`src/dnfw/perc/guard.py:56` (not repeated here). `REVIEW-v0.32.md` listed three; they came over from the DN2
mk2 line and a pass over the whole tree, with the bench's list of names beside it, has not been done.
(kittito's credit is his own and with his permission: not this.)

The charter's questions, for the naming read and for the diff:

*Naming: does stock have it, is ours weaker?* Since v0.54 the stock NAME screen is used, built by hand from
five stock addresses (`rec.c:1240-1248`), with our own screen as the fallback when it does not open
(`sn_open` returns 0: `sn_state` still set, or the main view's top is not our screen). So there are two
naming screens, and which one a player gets is decided silently. How often the fallback is taken is not
counted anywhere; the gate reads `sn_opens`, not the misses. If it is never taken, ours can go (room in the
image: 1,301 bytes left); if it is, that is a finding. A count beside `sn_opens` would say.

*Does stock already have this, and is ours weaker?* Stock has a CHORUS: the master send effect, stereo, free
of any track or voice. Ours is mono, takes a track and a voice, and needs a note. It is there for the
Monomachine's sound, and the manual says how to use it; the announcement should say why one would pick it
over the send. And stock's allocator already does "one voice a track" (VOICES 1); ours is a second mechanism
(OWN) that does it one block late (B1).

*Measured or assumed?* The floor 12,000 for CHORUS: assumed, CONTACT's. The start-up fade, 128 Monomachine
blocks: the Monomachine's, for a line of garbage, kept though our line is cleared first; it costs the first
43 ms of wet after power-on and covers nothing later (B3). The room's 0x4400 bytes a track: computed, exact.

*The first five minutes.* Pick Chorus: silence. SRC starts at IN, so with nothing in the inputs a held note
is silence too; the first sound needs SRC on a track and a note on the CHORUS track. MIX starts at 127 (wet
only), right for a parallel track. TRIG starts ON: every note restarts the sweep (c = x1 = -1, s = 0), a jump
in the delay under a sound that is already playing. On the Monomachine the note and the sound were one; here
the note is only a gate. *Run (`trig_restart.py`, a steady 220 Hz sine at 0.5, a second note):* the largest
step between two samples is 0.0066 in the steady sound and **0.0480 at the note with TRIG ON (7.3 x; 12.5 x at
DEP 127)**, against 0.0046 with TRIG OFF. A tick on every note. **For the owner's ear: is TRIG ON the right
start value on an FX track?** The same run shows the start-up fade is a mute, not a fade: where it ends the
wet arrives in one sample, a step of 0.165 (once a track a power-on, 43 ms into its first note). Page 2 is two
controls and six "--".

*What can never be seen.* B2 (dead until power-off), B3, a CHORUS block left out below the mark's cost (C1),
C7, C8, and which naming screen opened.

*Never tested because its author wrote the test.* C3; B1's second slot above all.

*A simpler way?* B1 (a): FX machines at VOICES 1 through stock's allocator. C5.

*The users' reports.* `feedback/LATEST.md` could not be read (no access to the bench from this session), so
**"each with a cause" is again not met.** The open ones from `REVIEW-v0.32.md`'s table stand as written
there; CONTOUR's FDBK is still unexplained by any figure.

## 5. Optimizations

**Done: none as a commit** (the SHARC code is generated and this session could not assemble or run it).
Proposed, none changes a sound:

1. C5: WID's block out of the mono chorus: `docs/qa/v0.33/wid_mono.patch` (`mfx2/chorus.py`, `prepare`).
   *Run:* the chorus's two blocks go from 4,581.9 to 4,479.9 instructions a 32-sample block (102, 2.2 % of
   them; the DSL's count, not the unit's cycles); 200 blocks of `live.Voice` with every knob moving give the
   same sha256 before and after (c9e242c3...); `test_chorus_program` passes with it, kittito's stereo hashes
   included. It changes his file for the mono path only. The cost on `rcost` and the regenerated `fascia.asm`
   are the build session's.
2. `track_init`'s clear in runs (C1), with B3's clear.
3. Standing from earlier reviews: the trigger kept for the next block (v0.32); SMEAR's fades kept until they
   run (v0.30); the reverb's line addresses (v0.28).

## 6. For the build session

- `chorus/program.py` `HG.voice` / `render`: a last-rendered-block word in the track's room, or FX machines in
  `ONE_VOICE_TYPES` (B1); CONTACT the same. A unit test and a runner case with two slots on one track, the old
  one first in the walk; its control is today's code.
- `chorus/program.py` `render`: the room cleared again when its state is not finite (B2). `step_chorus`'s
  garbage case: clean input after the junk, and the wet must come back.
- The line cleared when rendering resumes after a gap (B3).
- `fascia/program.py:3946` and `guard.py:625`: CHORUS's and CONTACT's easing bounded; CHORUS's cost on
  `rcost` written down and held under its floor in `step_chorus` (C1).
- `mfx2/chorus.py` `prepare`: nothing for WID when `chans == 1` (C5).
- The announcement: SRC starts at IN; a note is needed; stock's send chorus is still there.
- `docs/qa/TAKEN-v0.30.md`, `TAKEN-v0.32.md` (C6).
- `link.c:1859` / `lib.c:861`: RENAME and the library's copy (B4), on the emulator first.
- `rec.c:1440`: CREATE FOLDER's result shown (C7). `smp_page.c:3405`: a third text for `smp_rs_last == 3` (C8).
- A count of the NAME screen's fallbacks beside `sn_opens`.
- Names and quoted reports out of the source's comments (C9).
- CHORUS's TRIG start value, once the owner has heard it.

## 7. Not checked

- **The bench's feedback reports**: the repository could not be added or cloned from this session.
- **Most of Part 2's subsystem**: `smp_page.c` (the sampler's pages and lists) was not read; the naming was
  read, not played.
- Anything that needs the SHARC or ColdFire emulator: every gate and runner step, CHORUS's cycles, which slot
  stock gives a retrigger, whether a finished voice's slot keeps rendering, the screens (both pages, the logo,
  GAIN's text), the LFO list.
- The room pass's bit-exactness (LIGATURE's coefficients as one routine, SILT's copy loops): the runner's to
  say; read only for its registers.
- The manual and quick guide's text beyond CHORUS's section; `gen_logos.py`; the site.
- How it sounds. TRIG ON's restart, B1's click and B3's ghost are for the owner's ear on the unit.
