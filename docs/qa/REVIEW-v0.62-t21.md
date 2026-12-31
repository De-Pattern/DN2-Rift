# Release review: v0.62-t21 (`rc/v0.62-t21`, `f275f3ef`)

Reviewer's pass of 2026-12-31, before the gate. Advisory: the build session decides every item.

**What was reviewed.** No message from the build session reached this run. `rc/v0.62-t21` is the newest `rc/*` with no
review, so it was taken, against the source 0.62-t20 was gated from (`07b72be3`, the commit `6d3928c3` names): 22
commits, 26 hand-written files.

**How it was done: by reading, with four small measurements.** This session has no emulator, no selas
and no bench (`De-Pattern/DN2-Rift-bench` is not among this task's repositories: the users' reports are QA's assessment
of 2026-12-30 from the project, by id). No gate step, runner scene or unit test ran (`dnfw.strata.program` does not
import here: it wants a file the bench has). Measured here, on `strata/live.py` with `strata/field.py` (the float32
model, numpy): STRATA FIELD's first event and level (B3), the partials' levels at a change of the choice (B2), and the
DSP objects' sizes; and `guard.around` in the DSL's own run mode with a stub voice (B1). Every other statement is from
the source, with its file.

Read whole: `strata/field.py`, `rec.c`'s `str_field_*`, `fmt.c`'s new guard, the diffs of `strata/live.py`,
`strata/program.py`, `strata/machines.py`, `perc/guard.py`, `sampler/program.py`, `coldfire.py`, `cpage.py`,
`ship_gate.py`, `gate_sharc.py`; `strata/field_dsp.py` (after the first push); `emu_field_row.py`, `emu_field_mark.py`, `strata_field_check.py`,
`test_strata_field.py`; the runner's `step_stfield` and `smpfull`'s new cases; `docs/strata-field.md`,
`TAKEN-v0.62-t21.md`; the auditor's report 94 (it attacked FIELD at `5a94d617`, before the candidate). **Not read**:
the generated objects, `test_waverider_mod.py`,
`emu_waverider_menu.py`.

## Headline

**Nothing found that could harm a unit. One thing to settle before the gate: on GUARD OFF a sample voice has lost
its whole margin before HARD (B1).** F167's cure stores "what SAFE asks" after the guard's mode mask has already
made it 0 on OFF, so OFF now enters a sample strike right up to HARD where 0.62-t20 kept 30,000 back. Measured on the
generator in run mode; no scene has an OFF case without room, so `smpfull` passes with it.

STRATA FIELD's ColdFire half is small and careful: the track stays type 29,
row 23 never reaches a sound, the commit clears a stale mark on every road in and out, and the voice's larger record
is held under its stride by an assert at build.

What a tester will meet besides, in order:

1. **Switching between STRATA and STRATA FIELD under a ringing note moves most of a partial's level in one block:
   a click by the tree's own measure** (B2). It is the auditor's F170, found
   before the candidate; nothing in this tree answers it and `TAKEN-v0.62-t21.md` has no line for it. STRATA loads at
   DETH 127, so the note is ringing while MACHINE SEL is open: comparing the two rows is the first thing a tester
   will do with this build.
2. **Picked at STRATA's defaults, FIELD is STRATA bit for bit; with EROD turned up the note drops 13.5 dB and the first
   event comes 5.7 seconds later** (B3, measured). FLOW's default is 0.
3. **A ringing sample is now asked 12,000 cycles on SAFE; the block a knob makes slow costs about 20,000** (B4). The
   build session wrote the figure itself on 2026-12-30 ("up to 9,000 past HARD") when it deferred F166. `smpfull`'s
   new cases fill the frame; none moves a knob.
4. **No gated scene on the assembled DSP code ever reaches a FIELD event, and none plays FIELD under load** (B5); the
   gate runs a quarter of the sweep that found FIELD's one ColdFire bug (C1).

## Findings

### B1. GUARD OFF: `off_ask` is stored after the mask, so OFF's margin before HARD is 0 (run: the generator's run mode)

`perc/guard.py around`, trigger path: `_floor_after_mode(p)` ANDs R9 (the expectation) and R11 (the floor) with GMASK,
which is 0 on OFF; then `expect(p)`; then the new `p.st(off_ask, 9)`. So the word meant to hold "what SAFE asks" holds
OFF's own 0. Below, `off()` loads it: the line is `max(LIMIT, HARD - 0)`. In 0.62-t20 `off()` took the constant
`to_hard` = `SMP_FLOOR` = 30,000, with the comment that is still there: "the caller's voice has no deadline check of
its own, and TO_HARD is over its dearest block".

Run here (`guard.around` alone, `Prog("run")`, slot 3, last cost 7,000, GSHIFT -32, a stub voice; the word read after):

| GUARD | block | the word `off_ask` holds |
|---|---|---|
| SAFE (GMASK all ones) | ringing | 12,000 (IDLE_FLOOR over 8,750) |
| SAFE | strike | 30,000 |
| OFF (GMASK 0) | ringing | **0** |
| OFF | strike | **0** |

    mem = Mem(lambda a: 0); mem.put(T_WORD, 3); mem.put(COST + 12, 7000); mem.put(G.GMASK, gmask)
    mem.put(G.GSHIFT, (-32) & 0xFFFFFFFF); mem.put(TRIG, (8 << 16) if strike else 0)
    p = Prog("run", mem=mem)
    G.around(p, T_WORD, COST, BUF, lambda: None, trig=TRIG, floor=30000, to_hard=30000, off_ask=X); mem.get(X)

What a player on GUARD OFF gets: a sample strike (asked 30,000 on SAFE, two renders when it lands on a sounding
note) or a sample-by-sample block (about 20,000) is entered as long as the frame is not past HARD already, and ends
that much after it. Whether the reserve between HARD and the frame's end holds a strike was not measured here; the
tree's own v0.41 note calls a frame run over "audio gone until a restart". OFF is not the default setting.

Why the gate did not see it: `smpfull`'s OFF cases are ENTRY 222,000 and the fills to 235,000 and 245,000, all with
room; both no-room controls (270,000) run on SAFE only. A more permissive OFF passes every one of them.

**Asked for:** store the ask before the mask (the unmasked `max(R9, R11)` in `_floor_after_mode`, or the store moved
ahead of it and `expect` applied to it), and in `smpfull`: the 270,000 control on OFF, and an OFF strike with between
0 and 30,000 of room to HARD that must be left out and "our part ends by P - TAIL". Until then `off_ask=None` at the
sampler's call gives 0.62-t20's OFF back without touching F166.

### B2. The choice changed under a sounding note: one block, most of the level (measured on the model)

`strata/live.py` (and `program.py`, bit for bit): at the block the mark changes, plain STRATA's erosion slew and
FIELD's own envelopes are both out of the path. Measured here on `f275f3ef`'s model, a held note 36, the choice on at block
150 and off at block 300; the largest change of one partial's level over one block, as a share of the larger of the two
blocks' largest level:

| panel (the rest at defaults) | plain, in play | FIELD, in play | the block FIELD comes in | the block it goes out |
|---|---|---|---|---|
| EROD 100 | 0.10 | 0.05 | 0.54 (partial 1) | 0.87 (partial 0) |
| EROD 100, FLOW 80, COHE 60 | 0.10 | 0.05 | 0.54 | 0.87 |
| EROD 60, FLOW 64 | 0.14 | 0.04 | 0.50 | 0.71 |
| EROD 127, FLOW 127, TURB 90 | 0.07 | 0.09 | 0.54 | 0.93 |

Four panels only; the auditor's 30 (report 94, F170) read the same way. Going out, the root goes from a tenth of its
level to all of it in 0.67 ms.

Roads to that block, as read:

- MACHINE SEL between the two rows with a note ringing (`str_field_commit` changes only the mark: by design the sound
  goes on). STRATA's own default makes the note ring.
- A sound lock, a paste, or a kit change that brings the other choice in under a ringing note.
- **A recorded lock of CC 77 on a STRATA FIELD track** (`docs/strata-field.md`, "Left"): that step plays plain STRATA,
  so the change happens twice a locked step. `smp_quant`'s guard covers the setter, not a lock. Not checked: whether a
  FASCIA track with VARY locked on steps keeps those locks when MACHINE SEL makes it STRATA FIELD; if stock keeps
  them, a player gets this with no MIDI at all.

`stfield`'s "on, off, on and off under one note" and `strata_field_check.py mid` hold the DSP to this model, so they
pass with the step in it. The auditor's trial CA (the model only, 20 to 30 instructions estimated) is the cure on
offer; the scene it proposed would hold it. If it waits, the release notes should say "change rows with the track
silent", and the item needs its line in TAKEN (below).

**The record.** Report 94 had three things for this release: F170, F171 and the floor a FIELD voice is asked. The tree
took F171 and the floor (`e0cb0fb8`: `st_frame`'s `field=`, `LSOAK_FIELD`, `FLOOR_FIELD`). Neither
`TAKEN-v0.62-t21.md` nor `TAKEN-stability.md` (which ends at report 92) says so, and F170 is neither taken, deferred
nor declined anywhere.

### B3. The first five minutes with STRATA FIELD (measured on the model)

- **Picked from another machine it is STRATA's defaults with the mark; EROD's default is 0, and at EROD 0 FIELD is
  STRATA bit for bit** (`test_at_erod_0_field_is_strata`). The new row sounds exactly like the row above it until a
  knob on page 1 is turned. Nothing on the screen says which knob.
- **EROD up, FLOW at its default 0** (note 36, velocity 110, blocks 300 to 1,500; `field.py`: `next` starts at 2.0 and
  falls by 0.35 a second at FLOW 0):

| FLOW | first event after the note | level against plain STRATA, same panel, before and around it |
|---|---|---|
| 0 (default) | 5.72 s | -13.5 dB |
| 32 | 1.63 s | -13.4 dB |
| 64 | 0.46 s | -8.5 dB |
| 127 | 0.04 s | -3.8 dB |

  So the tester who turns EROD, as the row's name invites, hears the note drop to about a fifth of its level and nothing
  else for nearly six seconds. A note shorter than that never has an event at all. The auditor asked the same in
  report 94 ("a question on the sound"); no answer is in the tree.
- Ways out, for the owner's ear, none built here: FIELD's own defaults when the row is picked from another machine
  (EROD and FLOW up: `str_field_commit` already knows that case); a shorter first wait (`self.next = F(2.0)`); or one
  line in the announcement ("turn EROD and FLOW up").

### B4. `SLOW_NEXT` predicts from this block's rate and window; a knob is not in it (read)

`sampler/program.py slow_next`: after the voice has run, the next block is called slow if STRETCH, or if
`pos + min(rate x 64, 136) + 8 > c`, or `pos < b`, all from the scratch the voice has just left. Otherwise the word
kept is the block's own cost (about 7,000 cycles at the unit's memory prices, the tree's figure), and the next block
is asked that x 1.25 or IDLE_FLOOR, 12,000. In 0.62-t20 it was asked 25,000 every block (too much: F166); now a block
that goes sample by sample without the prediction (about 20,000, the tree's figure) is some 8,000 short on SAFE, and
on OFF has no margin at all (B1). What makes the next block slow that this block cannot know:

- the rate rising between blocks (a pitch LFO or envelope, a bend, a slide): the window test is passed with the old
  rate and failed with the new;
- STRT, LEN or LOOP moved (the window's `b` and `c`), by hand, an LFO or a trigless lock;
- PLAY turned to REV or REVL under the note (`read_block`: mode under 2 always goes sample by sample), and since this
  release a rate under 0 (C2 of the last review, taken);

`TAKEN-stability.md` (2026-12-30, F166 deferred) names it: "a knob that makes the next block slow would end up to
9,000 past HARD". The same day it was taken "with its two corrections"; `TAKEN-v0.62-t21.md` does not say what
became of the 9,000. `smpfull`'s new cases are a calm ONESHOT in a frame that fills; no case turns a knob. **Asked
for:** one `smpfull` case with the frame at 245,000 and TUNE swept up (or LEN pulled in) on the block before the
window ends, SAFE and OFF, held to "our part ends by P - TAIL"; and the answer written down either way. If the reserve
past HARD covers 8,000 the SAFE half is closed by that sentence.

### B5. In the gate FIELD only ever plays in an empty frame, and never has an event (read; the block counts measured)

`gate_sharc.py`: `stfield` is one or two voices, 16 to 32 blocks, bit for bit. The run that says FIELD holds under
load ("8 + 8, 1,000 blocks, 0 of 96 lost, 92 on their block") is `lsoak` with `LSOAK_FIELD=1` by hand; the gate's
soak has that switch off, so no gated frame has a FIELD voice beside the guard, a strike in a tight frame, GUARD OFF
or LOOSE, or a LIGHT strike (`live.Voice.light`: no FIELD case sets it).

**And no `stfield` panel reaches an event.** Its panels are 24 blocks with a note at blocks 1 and 16 (the second note
starts the wait again), the on-and-off case 32 blocks. `field.py`: the first event needs `next` to fall from 2.0 at
`0.35 x 2^(7.2 FLOW)` a second: at FLOW 127 that is block 60 (measured here on the model, EROD 100; FLOW 64: block
695). So what `stfield` proves bit for bit on the assembled object is the choice, the depths, the envelopes at rest
and the shaping; `hit`, the answers, the waits' quotient and the kicks never execute on the emulated SHARC in any
gated scene. `strata_field_check.py` does run them (300 blocks), but in the DSL's run mode, not the assembled code,
and the by-hand `lsoak` counts notes, not words. 0.62-t17 is the reminder of what that gap is for (an instruction
that assembled differently from its run-mode meaning, Q-R-49).

**Asked for:** one `stfield` panel long enough to hold events (at FLOW 127 the first comes at block 60; or the voice's
`fnext` poked low at block 2), compared word for word as the others are, with a count of events in the model asserted
above 0; and the 8 + 8 with `LSOAK_FIELD=1` as a gated `lsoak` case.

### C1. The gate's new steps (read)

- `ship_gate.py` `sf_cmds`: `emu_field_row.py --part 0/4` only. The by-hand sweep ("all 19 others") found the
  release's one ColdFire bug (SPALL, CHORUS, REPITCH and MIDI kept the word); the gate keeps a quarter of it. Which
  machines fall in part 0 could not be worked out here. Either all four parts, or the four machines that failed named
  in the step.
- `emu_field_row.py --copy`: the `[TRK] + [PLAY]` check is `type == STRATA and the knob != 0x3300`. Slot 64 is printed
  and not held, while `strata-field.md` says "clear gives plain STRATA". `smp_quant` now hands back the old word for
  every write to that slot on a STRATA track that is not MACHINE SEL's, so a clear that goes through the setter would
  leave the mark and this check would pass. One more term: `words(to)[64] != SM.FIELD_MARK`.
- `emu_field_row.py` has cases and no control that fails. Proposed: with `MACHSEL_TYPE_SITES` left at stock's bytes,
  "reopened, the cursor is on it" must FAIL.
- Never by key: a plain STRATA sound loaded from the pool or the +Drive onto a FIELD track, and the reverse
  (`emu_field_mark.py` calls SAVE and LOAD on buffers; that shows the converter carries the word, not that the
  track's word follows the sound that arrives); RELOAD of a track or kit after a pick; a project saved with a FIELD
  track and opened on 0.62-t20.
- Nothing widened or loosened that I could see. `stfield` has both controls (FIELD told from plain and plain from
  FIELD). `test_the_guards_floor_with_field` covers the three marks against five panels.

### C2. Smaller

- One number in three places: `fmt.c` tests `== 29` and `cpage.py` sends `WR_STR_FIELD_SLOT: 64` as literals;
  `guard_floor` uses `SM.FIELD_SLOT`; `field_dsp.f_choice` and `strata_field_check.py` look the slot up from
  `FM.SLOTS` by record 237. They agree today. An assert in `machines.py` that the looked-up slot is `FIELD_SLOT`, and
  `SM.TYPE`, `SM.FIELD_SLOT` in the two defines, would keep them agreeing.
- `str_field_set`: with no UI owner (`UI_OWNER()` 0) nothing is written and nothing says so: a FIELD pick would leave
  plain STRATA. MACHINE SEL has an owner whenever it is open, as far as read; noted because the failure would be silent.
- `field.py`'s docstring still says "FIELD always plays by the partial (RING and BED off)"; only COHE is turned off
  (report 94, point 5). `docs/strata-field.md` is headed "trial", lists "a gate scene; memmap; the UI steps" as left,
  and its cost table's first rows are from before the mark: it should say what 0.62-t21 ships.
- `MACHINE_NAMES[23]` is now "Strata Field" / "FLD". A sound from before v0.17 that still holds 23 loads as FM Tone;
  any list that names a stored sound's machine before it is loaded would call it FLD. Not checked whether one does.
- The memory map: `docs/memmap.json` and `memmap-footprint.json` are untouched in this diff, while `fascia` grew 4,334
  bytes and each STRATA voice 91 words. The voice record is safe by `assert 4 * VOICE_WORDS <= STRIDE`
  (`strata/program.py:67`). Whether the `memmap` step passed on this object with the footprint as it stands, or was
  not run yet, the TAKEN file should say.
- MIDI CC 77 and FASCIA's CONTROL ALL of VARY now do nothing on any STRATA track, FIELD or plain. Right, and worth
  the one line in the notes, since CC 77 used to write that word.

### Examined and found sound

- **Row 23 never becomes a type.** `str_field_commit` turns it into STRATA's commit plus the mark; `str_field_type`
  only answers MACHINE SEL's four reads; `page.c` gives row 23 STRATA's picture; the list's storage, end and capacity
  are all written from `len(LIST_NEW)` (`coldfire.py:840`), so the extra row has its room as far as those three edits show.
- **A stale mark cannot survive a commit.** From another machine to STRATA the last test clears it; from FIELD to
  another machine it is cleared first; the four machines that keep the word do not read it.
- **A FIELD sound on an older RIFT** is plain STRATA with EROD eroding (a different sound, no fault); the word in slot
  64 is read by FASCIA only, and by the sweep's own result FASCIA's commit rewrites it (it is not among the four that kept it).
- **The mark's value.** 0x2B6D has a low byte no knob or 7-bit CC leaves, and `emu_field_mark.py` shows the setter
  refusing it and 19 other values on a STRATA track, with FASCIA's VARY still turning.
- **The guard's floor.** `guard_floor`'s new branch read through: R5 is the pointer until the last read and the floor
  after; RING or BED ask 58,900 on both, COHE only on plain; the test holds each case.
- **`off_ask`'s word.** Nothing between the store and the read writes `C["x"]` (what is stored is B1).
- **The reader's lower bound** (the last review's C2): both `read_block` and `stretch_block` send a negative count to
  the sample-by-sample path before 8 or 4 is added.

## Time and memory

Measured by this review: the DSP objects in `sharc_code.json`, bytes, `07b72be3` to `f275f3ef`: `fascia` 132,324 to
136,658 (+4,334), `smp` 25,032 to 25,166 (+134); every other object the same; all objects 195,116 to 199,584
(+4,468). **The image's room was not measured here** (preflight prints it; it was 1,381 bytes on 2026-12-11, since
then many objects moved): with 4,468 more bytes this is the number to read first. The build session's cycle figures,
quoted not checked: a FIELD voice ringing +240 to +1,870 emulated cycles over plain, a strike +560 to +970; with COHE
94 a FIELD voice 16,212 where plain is 29,080; its floor 36,000 (plain 34,000 or 58,900). The auditor's (report 94):
FIELD's dearest free block about 29,700 on the unit's clock with events and a moved MASS and FLOW.

## What nobody asked

**Subsystem taken: STRATA FIELD whole, from the player's seat** (the model, the ColdFire row and mark, its tests), and
STRATA where FIELD touches it. It is the engine this release hands to testers. STRATA's own `live.py` and `program.py`
were not re-read whole. **Next in turn, unchanged: JUNCTION** (its hats and cymbals glitch is the oldest report
without a cause).

- **Does stock already have this, and is ours weaker?** Stock has no machine with two characters under one number.
  The closest is the FLTR column, where FELT went in as a type. A row that is not a type is new ground: it needs four
  patched reads, a wrapped commit and a guard in the setter, and every later table that lists machines must know row
  23 is not one. `strata-field.md` gives the reason (a type 33 touches every table sized by type). Accepted; the cost
  is that each new place that walks `LIST_NEW` must be told.
- **Measured or assumed?** Measured: FIELD's cost on five panels and its floor; the 8 + 8 by hand; the mark against 20
  values. Assumed: that an event block costs what the instruction count says (never on the cycle clock: `rprof` ends
  at block 40 unless `RPROF_BLOCKS` is set); that the reserve past HARD covers a knob-made slow sample block (B4); that
  no lock or sound road changes the choice under a note often enough to matter (B2). **A protection that triggers
  needlessly:** none added; F166 took one away (a ringing sample refused with 17,000 free), and B4 is the price.
  **A protection taken away unasked:** OFF's 30,000 before HARD (B1).
- **The first five minutes:** B3. A chord and a fast run: per voice, as STRATA. A pattern change: carried
  (`--pattern`). A project from an older version: untouched, no old sound holds the mark.
- **What can never be seen?** Which of two STRATA tracks is FIELD: the SYN pages are the same, and COHE means a
  different thing on each (coupling on plain, the answering on FIELD) and costs a different floor. Only MACHINE SEL's
  cursor says. The last review's B4 asked the same of FELT and was declined on the owner's terms; this is listed so
  the answer is given for FIELD too, not to reopen that one. Also unseen: a CC 77 lock undoing FIELD for a step (B2).
- **Never tested because its builder wrote the test?** GUARD OFF with no room for a sample (B1); a FIELD event on
  the assembled code, and FIELD under the guard in the gate (B5); a sound arriving on a
  track of the other choice; clear's slot 64 (C1); a knob-made slow block (B4); FIELD with a LIGHT strike.
- **A simpler way?** A choice on STRATA's own page would show itself, lock on purpose and need no hook. STRATA's three
  pages are full (24 controls), which is why not. Within the way chosen, nothing simpler seen.

**The users' reports, each with a cause** (QA's assessment of 2026-12-30: no new RIFT bug report; the bench not read):

| report | cause in the source | state |
|---|---|---|
| Q-R-50 no waveform after a take | a normalised take was not sent back to the DSP (`e77e8b96`) | fixed in 0.62-t19; a tester's word awaited |
| Q-R-51 a take lost | a load and a recording shared a slot (`81023cf7`) | fixed in 0.62-t19; QA asks the announcement to say the cause is gone, not only reported |
| Q-R-13 fades, Q-R-20 SILT | the guard thinning voices; SILT's cache lines | in work; the owner's figures: 8 tracks 0 of 48 lost, 12 tracks 12 of 72 |
| click when switching | for STRATA to FIELD and back: B2. For other machines: none found | **unexplained**, carried, and this release adds a second kind |
| JUNCTION hats and cymbals glitch; a sample after CLEAR + reload; +DRIVE previews loud; slight distortion on a sample; Q-R-10; Q-R-14 | none found in this diff | **unexplained**, carried |

## Optimizations

None made: no bench, so no cost or likeness could be measured. Nothing proposed beyond the auditor's trial CA (B2).

## For the build session

1. `guard.around`: `off_ask` before the mask; `smpfull`'s no-room control and a near-HARD strike on OFF (B1).
2. F170: take trial CA, or defer it with the note for testers; either way a line in `TAKEN-v0.62-t21.md`, with F171
   and the floor as taken (B2).
3. The first event at FLOW 0 and FIELD's level before it: the owner's ear; one line in the announcement meanwhile (B3).
4. `smpfull`: a knob-made slow block in a tight frame, SAFE and OFF; what became of the 9,000 (B4).
5. One `stfield` panel that reaches events, word for word; `lsoak` with `LSOAK_FIELD=1` in the gate (B5).
6. `sf_cmds`: all four parts or the four machines by name; `--copy` holds slot 64 after the clear; a control (C1).
7. `SM.TYPE` and `SM.FIELD_SLOT` in `fmt.c`'s test and `cpage.py`'s define, an assert on the looked-up slot (C2).
8. `field.py`'s docstring, `strata-field.md`'s heading and "Left" (C2).
9. Preflight's room in the image, into the ledger.

## Added after the first push: `strata/field_dsp.py` read whole against `field.py`

Nothing found; what was looked for and how it stands:

- **State that does not start clean.** `fwas` is cleared at every strike and holds the choice of the block before, so
  `f_note` runs at the note, and again at the block FIELD comes in under one, as the model. `f_note` writes every word
  FIELD reads later: the generator, `fen`, `fnext`, `fd`, the group envelope, the three answers (wait -1, strength,
  partial), `fref`, each partial's `fenv`, `ftg`, `fkick` and `ffall`. `fkm` and `fkf` start at -9, so the powers and
  AFTERIMAGE's falls are worked out on the first block that needs them; both are remembered by the knob's value and
  depend on nothing else that moves.
- **Where an event may write.** The pick is `1 + trunc(u x 11)` by `p.trunc` (11 at most); an answer's partial is the
  note's own partner word, 0 read as 1; `f_mod3` is right for 0 to 11. The voice is 1,640 bytes by count (319 words and FIELD's 91) of a 3,968-byte
  stride (`fascia/program.py:224`), so even a thirteenth record would stay inside its own slot. No road to another
  slot's words was found.
- **The early way out.** With EROD at 0 and `fd` run down, neither the events nor the shaping run, as the model; the
  first partial's own envelope words stay 0 because no pick or answer can name partial 0.
- **For B5, the lines that only an event runs:** `f_hit`'s indexed stores into the answers (`sti(6, 0, 0)`,
  `Mv("i", 0, 3)`), `f_mod3`'s two multiplies, the six-look loop and the waits' quotient. Whether the ledger of
  instruction shapes (`54da0680`) lists what they assemble to was not checked.

## Not checked

Everything that needs a run: all cycle counts, the image's room, every scene and gate step, the screens (MACHINE SEL
with its new row, the row's picture and name), the memory map with FIELD's words. `b87b527d` (link16 `dropload`: "not
run yet" in its own message; whether it has run since, not seen). How FIELD sounds on the unit: the owner's.
