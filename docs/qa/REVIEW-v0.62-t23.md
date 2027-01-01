# Release review: v0.62-t23 (`rc/v0.62-t23`, `795415c1`)

Reviewer's pass of 2027-01-01, before the gate. Advisory: the build session decides every item.

**What was reviewed.** `rc/v0.62-t23` at `795415c1` against `rc/v0.62-t22` (`889fcde9`): 11 commits, 28 hand-written
files. The build session's line (version, branch, commit, the last tag's source `889fcde9`) reached this run after the
report was pushed and names the same two commits.

**How it was done: by reading, and three float models run.** This session has no emulator, no selas and no bench, and
`De-Pattern/DN2-Rift-bench` is not among this task's repositories (a scheduled run cannot add one), so the users'
reports are QA's assessment of 2026-12-31 from the project, by id. The unit tests do not import here (they want the
Machinedrum file the bench has), so **no gate step, runner scene or unit test ran**. Numbers of mine are: byte counts
from `sharc_code.json`, instruction counts from `fxrest.asm`, and Part 2's table, measured on `contour/live.py`,
`strata/live.py` and `spall/live.py` (which do run here). Each says which.

Read whole: the diff of `link.c`, `rec.c`, `rectrig.c`, `sampler/program.py`, `fxrest.py`, `gen_fxrest_asm.py`,
`fxrest.asm`, `dsp.py`, `memmap.json`, `contour/live.py`, `contour/program.py`, `perc/program.py` (`knobs_fast`,
`fine_scaled`), `strata` and `spall` (`live.py`, `program.py`, `bench.py`), the new tests and scenes
(`test_sampler.py`, `test_contour/strata/spall_program.py`, `emu_flexcore.py`, `emu_waverider_menu.py`, the runner's
`fxrest`, `mainmark`, and the three LFO rows), `TAKEN-v0.62-t23.md`; around the diff: `link.c`'s `rs_poll` (the copy
into RECORDED), `smp_lib_slot_of`, `smp_page.c fail_draw`, `rectrig.c rt_clear` and `rt_take_handover`, `rec.c
bn_save` and the name screen's end. **Not read:** the generated objects beyond `fxrest.asm`, `smp.asm`, `fascia.asm`.

## Headline

**Nothing found that could harm a unit or lose a take.**

**One thing to settle before the gate (B1): as read, every take saved from a FLEX buffer now fails its copy into
+DRIVE > RECORDED.** The new level bits sit in the entry's word at +12; the copy reads that whole word as the format
and refuses anything over 1. The take stays in the project's slot and on the +Drive's pool; the player is shown TAKE
NOT ON +DRIVE / THE COPY FAILED after each FUNC + YES save, and RECORDED does not get it. One line cures it. No gate
step names a take carrying the bits, so the gate passes with it. I could not run it: the build session's emulator
settles this in one scenario.

What a tester will meet besides:

1. **The clicks are gone where the fix reaches, on the model:** CONTOUR's CNTX under a 6.7 Hz LFO, block edge against
   inside: 13.0 before, 1.15 now (Part 2's table). **STRATA and SPALL got the fractions but no line over the block:**
   under a slow LFO that is enough (STRATA LEV 10.2 -> 1.8), under a tremolo-rate one STRATA's LEV still steps at every
   block edge (18.3 -> 10.9), and CONTOUR's FDBK is as it was (B2).
2. The saved take is as loud as the buffer on the sample machines, as asked. TRIM's preview, SMEAR and a resample are
   still the old level; the manual says the first two.

## Findings

### B1. A take saved from FLEX: its copy into RECORDED is refused (read; not run)

- `link.c:1937` and `:2109` now write `1u | KEEP_LEVEL(keep)` at the entry's +12: `01 00 02 00` for a track's or a
  bus's take, `01 00 06 00` for MAIN's or IN's (the new scenario in `emu_waverider_menu.py` asserts exactly these).
- `rec.c:1889`: once the take is named, `smp_rec_store_named` queues its copy into RECORDED (every take, not the
  browser's RENAME).
- `link.c:3455`, in the copy's poll: `fmt = le32(e + 12)`; `... || fmt > 1u` -> `rs_fail(k, 11)`. With the bits,
  `fmt` is 0x00020001 or 0x00060001.
- `smp_page.c:3299`: why 11 draws TAKE NOT ON +DRIVE / THE COPY FAILED / IN PROJECT, SLOT n / YES:OK.

So from this build: FLEX, FUNC + YES, TRIM, name, and the failure screen comes up; nothing is in RECORDED. Through
0.62-t22 `bn_save` set the keep to 1 and the word was 1. Not lost: the slot and the pool's page on the +Drive have the
take. A RECORDER take (keep 0) is untouched.

**Why the gate passes:** the three new takes with keep 3, 7, 0 (`emu_waverider_menu.py`, "a slot saved from FLEX says
so in its entry") are never named; every RECORDED scenario saves with the keep at 0 or 1. `emu_flexcore.py` checks the
mark, not the save's end.

**Asked for:** `fmt = e[12]` at `link.c:3455` (the byte; bytes 13 and 14 are the slices' count and the flags); and
the scenario: a take saved with the keep at 3, named, "in RECORDED, its own frames, int16", with today's code as its
control. The same line has been wrong for a narrower case since v0.23, by reading: a take sliced on the instrument
before its copy went has bytes 13 and 14 set and fails the same way.

The same reading of the whole word stands at `link.c:2930` (`smp_lib_slot_of`: `le32(e + 12) != fmt` against the
library's format byte): a library sample sliced on the instrument would no longer be known as loaded. Not new, not
run; one mask cures both.

### B2. Knobs under an LFO: three engines changed, two ways; what still steps (measured on the models, Part 2)

The figures and the method are in Part 2. For this diff:

- **CONTOUR (GLIDE)**: the twelve glided values are clean. **FDBK, RATIO, SURF and GRIT are read with fractions but
  not glided.** RATIO, SURF and GRIT are choices (16 ratios, 8 surfaces, `>> 3`), so a jump when they flip is the
  design. FDBK is a level in the loop, the knob the owner called "where the magic is": 18.3 before, 18.6 now at 6.7 Hz.
  The measure is unsure on a voice that feeds back (at 1 Hz it reads 0.04 either way), so this is a candidate for the
  ear, not a verdict.
- **STRATA and SPALL (FINE)**: the knob's value is 256 times finer, and still applied whole at the block's edge.
  A slow sweep (the tester's case) is cured on the model. At 6.7 Hz and depth 38 the value moves about one knob step a
  block whichever way it is read, so the edge is nearly as before: STRATA LEV 18.3 -> 10.9, RING 6.9 -> 4.4, COHE
  3.6 -> 3.2; SPALL FRQB 4.1 -> 3.9, FRQA 2.6 both ways. Tremolo on LEV is the first thing a player puts an LFO on.
  **Asked for:** LEV at least on CONTOUR's line in STRATA (and in the five engines still open): one add and one
  multiply a sample. Not built here: no bench, so no bit-exact proof possible.
- **"A knob that stands has no fraction" is an assumption about stock's frame word**, not shown in the tree: a
  one-shot or held LFO that has ended, a slide that has arrived, velocity or a wheel at rest all leave a word that
  stands on a fraction. Then the three engines play a value no whole knob gives. That is better, not worse; but "a
  panel that stands: bit for bit as before" (TAKEN) holds for whole words only, and a sound saved under 0.62-t22 with
  such a modulation resting on it plays slightly differently. Which cases leave a fraction: the emulator can say.

### C1. The gate holds the DSP to its model on nine of CONTOUR's fifteen fine-read knobs (read)

`knobs_fast(... fine=every knob but TUNE)`: fifteen knobs now arrive with fractions. The LFO in
`test_glide_the_dsp_is_the_model_under_an_lfo` and the runner's row move SIZX, CNTX, ROT, WARP, FM, LEV, DRFT, MORPH,
FOLD. **Never given a fraction on the DSP side: SIZY, CNTY, RATIO, SURF, FDBK, GRIT.** SIZY and CNTY share their
neighbours' code. The other four are where a float becomes a whole number or a table index (`RATIO >> 3`, `SURF x
0.0625` truncated, `GRIT >> 3`, FDBK's knee at 6.5): the places where the model's `int()` and the DSP's TRUNC could
part by one. As read they agree; nothing in the gate says so. STRATA's row leaves out BLUR, BRTH, SETL, DRV, VELS,
DETH, FLOW, BED, RING (the unit test has the last three); SPALL's has all ten of its FINE knobs.
**Asked for:** each engine's LFO row moves every knob its `fine=` names.

### C2. The effects' inputs guard: right as read; three things around it (read; counted)

`wr_fx_iloud`: 64 words' magnitudes as integers, the largest against 2^20; if over, each such word is written as 0.
NaN and both infinities read as loud in `wr_fx_iscan` (an unordered COMP is GE on this part, and the scene's BAD row
exercises it), so they reach the guard. R4, R8, R12 and I0 are restored in `wr_fx_run`. The constant is measured in
the sense that matters: sixteen tracks at the sanitizer's 64 sum to 1,024; 2^20 is 1,024 times that.

- **The room is spent.** From the objects' sizes and `dsp.py:956`'s own check: `fxrest` is 750 bytes and fails its
  check at 768 (18 bytes, three instructions); `park.asm` is 2,090 and fails at 2,112 (22 bytes). The next fix in
  either does not fit without moving something again. Worth a line in `docs/stability` before it is met at a gate.
- **Its cost is outside the effect's own clock.** Counted from the asm: 16 x 14 + 7 = about 231 instructions for each
  effect that is heard, each block, clean input included; `T0` is taken after it. About 700 a block with all three
  heard: small against the frame, but it is time the effects' records do not know they spend. TAKEN gives no figure.
- **Nothing counts when it triggers.** A voice that sends a bad word is now silenced at the effects and heard nowhere
  else: the defect that made it stays invisible. A count on the FUNC line would show it in a tester's photo. (No room
  for it today: the first point.)

The scene's gaps: bad words go into all three inputs at once for one block. Not run: one input only (the record's
address for each effect), a bad word on every block (a voice stuck at NaN: the effect should run on the rest for as
long as it lasts), and a bad word arriving while the effect is at rest past its wait.

### C3. The saved take's mark: two narrow holes (read)

- `rt_clear` puts a take back when a trig fired during the clear (`rt_rbytes`, `rt_rsteps` from `rt_last_*` into half
  0); `rt_rmain` has no `rt_last_` and is not put back, so half 0 keeps the mark of whatever take lay there before.
- `bn_save` calls `rt_take_handover` and then `rt_take_main`, each reading `rt_play[b]` afresh, with the audio
  interrupt free to swap the half between them.

Either costs 4 dB on one saved take, once, in a window of microseconds. One line each (`rt_last_main`; the mark
returned by the handover itself).

Also, said so it is a decision: byte 14's bits 1 and 2 are now RIFT's in a list DN2 mk2 also reads. TAKEN says mk2
leaves them alone today; nothing reserves them there. A line in the shared handoff keeps mk2 from taking bit 1 for
something else.

### C4. The slice edit's header (read)

Right as read: the page goes first, the header only if the page went; refused, `smp_hi` stays and the next edit tries
again, and the header on the +Drive still fits the page there. The new scenario checks `fits_()` before, during and
after. It has no control of its own (the old line would need to be put back to show `fit1` false); DN2 mk2 found the
fault on its own tree, which is the evidence. The two rows TAKEN defers (an unsaved take's entry going out with the
next page; PARK's sum) are the ones with data at stake: the first is the only road left in this area to a wrong list
on the +Drive. A named release for it, please, not "deferred".

## Time and memory

Counted here from `sharc_code.json`, `889fcde9` -> `795415c1`: `fascia` 136,792 -> 137,914 bytes (+1,122), `smp`
25,200 -> 25,348 (+148), `fxrest` 640 -> 750 (+110); every other object the same; **all objects +1,380**. `CLAUDE.md`'s
figure of 2026-12-11 was 1,381 bytes free in the 1 MiB image; much has moved since, and I could not measure what is
free today: **the preflight's line is the first number to read for this build.** No cycle was measured. From TAKEN: a
CONTOUR voice with a moving knob costs 1,672 instructions a block for the glide against 288 standing; eight such
voices under one LFO are about 11,000 more a block. Whether the budget's price for a CONTOUR voice knows the moving
case, I did not find by reading (`perc/guard.py` does not name GLIDE): a question for the build session, since an
under-priced voice is what the budget exists to prevent.

## What nobody asked

**Subsystem taken: a knob under modulation, from the frame word to the sample**, on the three engines this release
changed. Chosen by where users report trouble: the newest report is the tester's of 2026-12-31 (clicks on CONTOUR,
steps on STRATA), and the release answers it engine by engine, so the whole road was worth reading once:
`knobs_fast`'s `fine`, `fine_scaled`, each engine's model. **How:** each model driven directly (no bench import: it
needs the Machinedrum file), defaults, note 48, one knob on a sine LFO of depth 38 about 64, 240 blocks; the knob
given whole (`int`, as 0.62-t22 read it) and with its fraction (1/256 steps, as 0.62-t23 reads it). **The measure** is
the unit test's own (`test_glide_takes_the_steps_out`): the largest third difference across a block's edge over the
largest inside a block. About 1: no step. It is blind on noise (SPALL's grains, STRATA's TURB) and unsure on a voice
that feeds back. Scripts: in the session's scratchpad, 35 lines, not kept.

LFO of 6.7 Hz (225 blocks a cycle), edge over inside, whole -> with fractions:

| CONTOUR | | STRATA | | SPALL | |
|---|---|---|---|---|---|
| SIZX | 4.98 -> 1.00 | LEV | **18.25 -> 10.85** | FRQA | 2.56 -> 2.56 |
| SIZY | 6.26 -> 1.17 | RING | 6.92 -> 4.42 | FRQB | 4.08 -> 3.85 |
| CNTX | 13.01 -> 1.15 | SPRD | 4.08 -> 2.04 | LEV | 1.33 -> 1.36 |
| CNTY | 12.65 -> 1.03 | COHE | 3.59 -> 3.17 | MIX | 1.33 -> 1.36 |
| ROT | 11.68 -> 1.17 | EROD | 2.81 -> 4.06 | the other twelve | 0.06 to 0.93, unchanged |
| LEV | 2.51 -> 1.01 | BLUR | 1.82 -> 1.55 | | |
| WARP | 1.67 -> 0.95 | SHFT | 0.90 -> 1.22 | | |
| DRFT | 1.77 -> 1.04 | SCAN | 0.94 -> 0.68 | | |
| **FDBK** | **18.34 -> 18.60** | the other sixteen | under 1.3 both ways | | |
| RATIO | 6.56 -> 6.56 (a choice) | | | | |
| SURF | 27.79 -> 27.79 (a choice) | | | | |
| TUNE | 1.92 -> 1.92 (stock's word) | | | | |
| MORPH, FOLD, FM, GRIT | under 1 both ways | | | | |

LFO of 1 Hz (1,500 blocks a cycle, 900 blocks run): CONTOUR CNTX 23.25 -> 1.02, LEV 3.93 -> 1.00, FDBK 0.04 -> 0.08;
STRATA LEV 10.20 -> 1.82, RING 3.89 -> 0.90, SCAN 0.80 -> 0.92; SPALL FRQA, FRQB, LEV 0.4 to 0.5 both ways.

What that gives:

- **M1. CONTOUR's glide does what it says** on the model: the eight glided knobs that stepped before (SIZX, SIZY,
  CNTX, CNTY, ROT, LEV, WARP, DRFT) are at 0.95 to 1.17 at 6.7 Hz; CNTX and LEV, the two run at 1 Hz too, at 1.0 there.
- **M2 (B, with B2). FINE alone is a cure for slow sweeps only.** STRATA LEV: 1.82 at 1 Hz, 10.85 at 6.7 Hz. The
  tester's SCAN does not show on this measure at either rate, before or after (its step is in the timbre, not a jump
  in the wave), so I can neither confirm nor deny his cure from here: his ear, on the unit.
- **M3. SPALL's two filters barely move on this measure**, before or after (2.6, 4.1 -> 3.9). Either the defaults hide
  them or the step was never large on a grain voice. TAKEN says "its two filters stepped under an LFO": with which
  patch, and how large? A render before and after for the owner's ear is what the charter asks of a sound-touching
  change, and none is named in TAKEN.
- **M4. Five engines are still whole-knob** (TAKEN: JUNCTION, SILT, FASCIA, ORGAN, LIGATURE, "next build, measured
  one by one"). From the player's seat that is now the odd thing: the same LFO on LEV is smooth on CONTOUR, finer on
  STRATA, stepped on FASCIA. Two mechanisms (GLIDE, FINE) already, and a third reading (`fine_scaled`) for a knob on a
  0..120 record.

The charter's questions:

- **Does stock already have this, and is ours weaker?** The fraction was always in stock's frame word; until this
  release RIFT's engines threw it away (`lsh -24`). Whether stock's own voices run a line over the block I did not
  read. For the saved take: stock's recorder normalises, so a saved sample is never quieter than what was heard; ours
  now matches the buffer by a mark on the entry, which only our sample machines honour (not SMEAR, TRIM, the library).
- **Measured or assumed?** 2^20: derived, with 1,024 times to spare. "A knob that stands has no fraction": assumed
  (B2). The glide's line is 32 samples long whatever the LFO's speed: fine. **A protection that triggers
  needlessly:** none added; the guard's zeroing cannot fire under 2^20.
- **The first five minutes:** record into FLEX, FUNC + YES, name it: the failure screen (B1). Put an LFO on LEV: M4.
- **What can never be seen?** The guard firing (C2). That a saved slot carries a level mark: nothing on SAMP, ASSIGN or
  the browser says a slot plays 12 or 16 dB over its frames, and a copy of it in the library will not.
- **Never tested because its builder wrote the test?** A FLEX-marked take through the copy (B1); six of CONTOUR's
  knobs with a fraction on the DSP (C1); one effect's input alone (C2); the LFO tests all use note 48 or 55 and one
  voice.
- **A simpler way?** One helper for "a value that moves runs in a line over the block" used by every engine's LEV
  would close M4's most audible part without waiting for each engine's turn. For B1: read the byte.

**The users' reports, each with a cause** (QA's assessment of 2026-12-31: no new RIFT bug report; the bench not read):

| report | cause in the source | state |
|---|---|---|
| clicks while CONTOUR's SIZE or CENTRE is modulated; STRATA's SCAN steps (a tester, 12-31) | knobs read whole and applied at the block's edge | cured on the model for CONTOUR; STRATA, SPALL finer only (B2); five engines open |
| a take saved from FLEX plays quieter (REVIEW-t22 B1b) | the lift was in the FLEX voice only | cured here for the sample machines; its copy into RECORDED now fails (B1) |
| Q-R-50 no waveform after a take; Q-R-51 a take lost | fixed in 0.62-t19 | a tester's word awaited |
| Q-R-43 FASCIA 2 feedback and trig-to-trig variation; Q-R-38 TUNE units | not in this diff | carried |
| Q-R-13 fades, Q-R-20 SILT | the guard thinning voices; SILT's cache lines | in work |
| JUNCTION hats and cymbals glitch | HAT's MEM as a candidate (REVIEW-t22 J1); else narrowed to three | **unexplained** |
| the unit restarted by itself (12-21) | `restart-reason.md`: a pin, by reading | **unexplained** |
| click when switching machines; a sample after CLEAR + reload; +DRIVE previews loud; "slight distortion on a sample"; Q-R-10; Q-R-14 | none found in this diff | **unexplained**, carried |

**Next in turn:** JUNCTION's DSP half if a session has the bench; else SILT (the next engine in MACHINE SEL's order
with an open report, Q-R-20).

## Optimizations

None made: no bench, so no cost or likeness could be measured. Proposed, not started: LEV on a line over the block
in every engine (B2, M4): one add and one multiply a sample a voice; under an hour an engine with the bench, each
bit-exact to its new model, with the measure above as its test.

## For the build session

1. B1: `e[12]` at `link.c:3455` (and the mask at `:2930`); the scenario with the keep at 3.
2. B2: decide LEV's line for STRATA before or after this gate; FDBK for the owner's ear; the renders of SPALL's
   filters and STRATA's SCAN before and after, which the charter asks for.
3. C1: the LFO rows move every fine-read knob.
4. C2: the room's 18 and 22 bytes written down; the scene's three missing cases.
5. C3: `rt_last_main`; the mark returned with the handover; bits 1 and 2 of byte 14 named to DN2 mk2.
6. C4: a named release for the unsaved take's entry.
7. `strata/live.py`'s comment says SPRD "acts at the strike" as a reason it is not FINE; `_fine_knobs` leaves out only
   TUNE and SEED, and `bench.py` leaves out SPRD too. One of the three is not what the code does.
8. Does the budget price a CONTOUR voice with a moving knob (Time and memory)?

## Not checked

- Anything run on the DSP or the ColdFire: no gate step, scene, unit test, emulator or cycle count. B1 is a reading.
- The room left in the DSP image; the generated objects against their generators.
- `knobs_fast`'s shifts on a word whose top bit is set; `fine_scaled` beyond its test's description.
- `memmap.json`'s three new ranges against stock's code; whether `chrest` reads the chorus's input before the guard
  has written it.
- The screens (none changed by the diff as read); the manual beyond the one changed line.
- The bench: `feedback/LATEST.md`, the reports behind the ids, `RESUME.md`.
- JUNCTION, SILT, FASCIA, ORGAN and LIGATURE under an LFO: not measured (their models' `block` take other arguments;
  not reached in the time).
