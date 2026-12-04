# Review of v0.47 (PLUNK: CYMBAL's plunk, kept takes leave the recording area, CHORUS's SRC, the layer's budget)

`rc/v0.47` at `857b97cc`. No message came with the firing (2026-12-04, 22:39 UTC); `rc/v0.47` is the newest
`rc/*` with no review. The last released tag is `v0.45`; v0.46 (`rc/v0.46`, `098ed2ec`) was reviewed in
`REVIEW-v0.46.md` and its decisions are in `TAKEN-v0.46.md`, so Part 1 here reads the eleven commits from
`098ed2ec` to `857b97cc` (22 files; the hand-written ones: `link.c`, `rec.c`, `chorus/`, `junction/`, the
runner's and the emulator's steps, two tests, the manual's generators).

**Fired again (2026-12-04, 23:02 UTC, after the second commit)** with the build session's line: v0.47, `rc/v0.47`,
`857b97cc`, last released tag `v0.45`, the diff to be read from `rc/v0.46` (`098ed2ec`). The same commit and the
same range as this report read (`rc/v0.47` has not moved): no second pass, nothing new. The report stands as it
is at `2b59d79d`, first pushed 13 minutes after the first firing.

**How it was done.** By reading, and by running four things here:

- JUNCTION's model (`dnfw.junction.live`): CYMBAL with and without the plunk, cases of my own;
- JUNCTION's DSP program in its run mode, its steps counted a block (`dnfw.junction.bench.Dsp.steps`);
- the tree's `test_chorus_program` (32 pass), and `test_junction_program` with `test_route_program` (65 pass together);
- the object sizes in `sharc_code.json`, v0.46's against v0.47's.

**No emulator, no SHARC runner, no stock firmware, no bench repository.** This scheduled run was given
`DN2-Rift` only (`DN2-Rift-bench`: access refused, and a run cannot add a repository), so the users' reports
and the pinned emulators could not be read. The Machinedrum and Monomachine files the two tests need were read
from the owner's project files for this run. **No cycles on the unit's cost model were measured**: counts are
run-mode steps. Everything about `link.c` and `rec.c` is by reading; nothing there was run.

## 1. Headline

Nothing found that could harm a unit. Nothing found that loses audio: a take leaves the project only after
its library entry is written whole, and the gate's step checks the +Drive's copy after the drop. But **the
new rule can empty a slot a track is meant to play, and the screen then says SAVED with that slot's number**:

- **F-B1.** At ASSIGN, any key that closes the RECORDER ([TRK], [PTN], a page key) now means NO: the take
  leaves the project. The RECORDER's box then reads `SAVED 41` while slot 41 is empty.
- **F-B2.** "Does a track play it" is asked once, of the pattern in view at that moment. Assign a take, change
  pattern before its copy to the +Drive ends, and it is dropped: the pattern you left has a track on an empty
  slot. And with no kit to read, the answer is "none plays it" (drop), where it should be "not known" (wait).
- **F-B3.** Saved cymbals with RING over 96 change: up to +6.2 dB (rms, first 100 ms) with a 330 Hz tone under
  them, and each is now budgeted 149,000 against 138,000. The manual says what 96 and below do, not this.
- **F-B4.** The plunk does not follow the note: 330.3 Hz at notes 36, 60 and 84. The cymbal over it does.
- **F-B5.** CHORUS's SRC now refuses every track whose FX machine is running, not only the two that loop: a
  chain (CHORUS on T3 reading a CHORUS on T2 that reads IN) played in v0.46 and is silent now, with no sign.

**Part 2** took the kept take's life after YES, whole (section 4): three writes and one read of every take on
the +Drive, two silent "kept" outcomes, and `TAKEN-v0.46.md` has no decision on the last review's Part 2 items.

## 2. Findings

### F-B1 (B; read). Closing the RECORDER at ASSIGN drops the take, and the box says SAVED n for an empty slot

`rec.c:1982-1986`: a key for which `closes()` is true (`rec.c:1014`: [TRIG] .. [MOD] page keys, PRESET,
SETTINGS, TRK, PTN, SONG) sets `rec_overlay = 0; rec_phase = PH_REC`. The take's store was queued at
`name_done` (`rec.c:1562`). `smp_slot_played` (`rec.c:1185`) answers -1 only while `rec_phase != PH_REC`, so
from that key on it answers 0 and `lp_poll` (`link.c:2578`) discards the slot once the library holds it.

Before v0.47 the same key left the take in the pool (the comment at `smp_page.c:3590` still says so: "the
RECORDER closed during the take, TRIM or NAME ... is in the project's pool only"). Now closing at ASSIGN, the
one step after the store is queued, removes it. A player who leaves ASSIGN with [TRK] to pick the track first,
or who means to choose the take later with the SAMP knob, finds the slot empty.

What the screen says: `smp_page.c:3594`, `r == 1 ? "SAVED %d"` with `rec_saved_slot + 1`. `rec_saved_slot`
is not changed by the drop, so the box reads `SAVED 41` and SAMP 41 is empty. Nothing anywhere says the take
is on the +Drive only (`smp_rl_dropped` is read by the gate's step alone).

To put it right, smallest first:
1. the label: where `r == 1 && smp_slot_empty(rec_saved_slot)`, draw `ON +DRIVE` (no slot number). Two lines.
2. a close that is not NO keeps the take (as before v0.47): only ASSIGN's own NO, or YES with no track, drops.
   One flag set at `rec.c:2066` and read by `smp_slot_played`.
The manual's line ("if none does, it leaves the project") is right as far as it goes; it does not say that
leaving the screen counts as none.

### F-B2 (B; read). "Played" is the pattern in view, asked once; no kit reads as "not played"

`rec.c:1185-1197`: the sixteen tracks of `KIT` (`0x800052A0`, the live kit). Asked once, in `lp_poll`, when
the take's library entry is whole.

- **A pattern change in between.** ASSIGN puts the take on a track of the pattern in view. The copy to the
  +Drive then runs in `rs_poll`, 0xF000 bytes a pass and only while nothing else has the +Drive
  (`link.c:2752`: not during a pool save, a directory save, a load, a preview). If the pattern changes before
  it ends, the live kit is another pattern's, no track of it plays the slot, and the take is dropped. The
  pattern it was assigned in comes back with that track's SAMP on an empty slot: silence, and the box said
  `n ON TRK t`. How long the window is was not measured (no emulator here): it grows with the take's length,
  to the 66 s the DSP records. A long take recorded while a chain or a song plays is the case.
- **`!KIT` returns 0** (`rec.c:1187`). 0 means "no track plays it" and leads to `smp_discard`. Not knowing
  should be -1 (asked again later), as the function's own comment defines -1. One token.
- Not read at all: the other patterns' kits and the sound pool. A take that only another pattern plays is not
  a v0.47 case (a new take can only have been assigned in the pattern in view), so this matters only through
  the pattern change above.

To put it right: decide at ASSIGN, not later. `smp_assign` returning 0 (`rec.c:2056`, `:2063`) is the moment the
firmware knows the take has a track; a bit for the slot set there ("assigned: move it") and read in `lp_poll`
before the kit is looked at makes the answer the player's own, whatever is in view when the +Drive is done.
The gate's step sets the kit's bytes by hand (`emu_waverider_menu.py:1279-1282`) and so never passes through
ASSIGN or a pattern change: see "what the gate does not exercise".

### F-B3 (B; run in the model, steps counted). Saved cymbals over RING 96 are not v0.46's, and cost more

`junction/live.py:278` (`kn[7] > 96`). One voice, note 60, velocity full, defaults but the knobs named:

| CYMBAL | peak | rms, first 100 ms | rms, 1 s |
|---|---|---|---|
| RING 96 (= v0.46 at any RING over 96: the plunk is the only change there) | -5.6 dB | -22.4 | -32.1 |
| RING 97 | -5.6 | -22.4 | -32.1 |
| RING 100 | -5.5 | -22.2 | -31.8 |
| RING 112 | -4.7 | -19.7 (+2.7) | -29.0 |
| RING 127 | -3.7 | -16.2 (+6.2) | -25.3 (+6.8) |
| RING 127, TUNE 127 | -2.9 | -15.4 | -24.4 |
| RING 127, DEC 127 | -3.7 | -14.9 | -21.5 |
| RING 127, TUNE 127, DEC 127 | **-2.9** | -13.8 | -20.3 |

All finite, the loudest tried 2.9 dB under full scale, and continuous at the edge (96 -> 97: no step). So the
layer is sound. What is unsaid is v0.46's F-B1 again, larger: a pattern saved with CYMBAL RING from 97 to 127
(a quarter of the knob, the "longer ring" end a player reaches for) gains a pitched 330 Hz tone and up to
6.8 dB. The manual's 0.47 line says "At 96 and below CYMBAL sounds as before"; the announcement
(`releases/v0.47.md`, not yet in the tree) should say "a pattern saved with CYMBAL RING over 96 gains the
plunk; 96 for the old sound", as v0.46's did for SNARE and CLAP.

Its cost, counted (section 3): 87,625 -> 94,217 steps on the strike (+6,592, the build's own number,
confirmed), and **+6,225 on every later block** (67,804 -> 74,029, +9.2 %). `LAYER_EXPECT` 149,000 is that
scaled; the heaviest tried (TUNE 127, DEC 127: 94,606) scales to 148,995, so the expectation holds with
nothing to spare in the estimate. Arithmetic only, on last review's LIMIT of 390,000 and not run: two saved
cymbals over RING 96 and a plain clap struck together were 138 + 138 + 108 = 384,000 in v0.46 and are
149 + 149 + 102 = 400,000 now. If that is how the guard adds them, such a step loses a voice it had.

### F-B4 (B; run in the model). The plunk plays one pitch whatever note is played

`junction/live.py:284`: `fc = PK_HZ * 2^((TUNE - 64) / 24)`. No note. The plunk alone (RING 127 less RING 96,
the same note), strongest partial between 40 Hz and 3 kHz:

| note 36 | note 60 | note 84 | TUNE 0 | TUNE 62 | TUNE 66 | TUNE 127 |
|---|---|---|---|---|---|---|
| 330.3 Hz | 330.3 Hz | 330.3 Hz | 52.0 | 311.3 | 349.4 | 2,035 |

The network under it does follow the note (`live.py:146`, `semis + note - 60`), and HAT's METAL is described
as "TUNE and the note its pitch" (`live.py:45`). So on the keyboard, or with note values on trigs, the cymbal
moves and its thumb piano stays on E. The manual says "at TUNE's pitch", so it is as built; the question
nobody asked is whether a pitched layer that cannot be played is what was meant. If not: the note's semitones
added to the exponent in `live.py:284` and `program.py:plunk_hit` (`c("r0")`), model and program together,
and the runner's two cases stay bit for bit. Smaller: `PK_HZ` 330.0 is E4 + 1.9 cents (329.63), and middle C
plays E. The owner's ear decides all three.

### F-B5 (B; read, and the tree's test run). CHORUS's SRC refuses every running FX track, not the loop

`chorus/program.py:268-282`, `live.py:62`: `SINK | PREV` holds every track whose FX machine ran this block or
the last. The fault was two CHORUS tracks set to each other. The rule also silences a chain with no loop in
it: CHORUS on T3 with SRC T2, T2 a CHORUS on IN. That played in v0.46 (a chorus into a chorus); in v0.47 T3
reads nothing for as long as T2's voice runs. `test_a_track_whose_fx_ran_is_never_a_source` shows exactly
that (one bit in `sink` or `prev`, silence): it passes here.

- A saved pattern that chained two CHORUS tracks is silent on its second after the update. The manual's 0.47
  line says it ("Chain effects with routes instead"); the announcement must, in those words, since it is an
  old pattern going quiet and not a new feature.
- **Nothing on the screen.** SRC shows T2 and the track is silent. The owner's rule is values on the screen
  while turned; a refused source could read as such there (the ColdFire knows T2's machine).
- **A protection wider than its fault** (the charter's question). The ColdFire knows every track's machine
  and SRC; the tracks that are in a cycle are a sixteen-bit mask it can compute where `route.c` already
  refuses its own loops, and the DSP's test would be against that mask instead of `SINK | PREV`. Same code
  size on the DSP, chains kept. Proposed, not done: about an hour, with its runner case.
- Small: on the first block the source is read once before the rule holds (the runner's own case: "read
  until its FX has run, then nothing"), 32 samples of the other track's last block. Not heard here.

### F-C1 (C; read). A move shows as LOADING TO PROJECT 1 in the +DRIVE browser

`link.c:2368`: `smp_lib_pending()` counts `lp_k >= 0`, and a move sets `lp_k`. `smp_page.c:2478` then draws
`LOADING TO PROJECT 1` though nothing was asked for, and `rec.c:1901` (a sample picked for a track, waiting)
waits on it. Harmless; a player in the browser just after a take sees a load he did not start. `lp_move`
is there to tell the two apart.

### F-C2 (C; read). The queue of takes to move is not cleared when the project changes

`rl_q` (`link.c:2348`) holds slot numbers. `lp_poll` returns while `smp_pl_busy()`, then goes on with the
queue against the new project's directory. The checks before the drop (`link.c:2573-2574`: same address, frames,
format, in the area, the library entry in use) make a wrong match need a slot of the same shape at the same
place, which I could not construct by reading. But what follows a match is a discard in another project;
`rl_tail = rl_head` where the pool switches costs one line.

### F-C3 (C; read). Kept in the area: twice silent, never tried again

Queue full (`RLQ` 8, `link.c:2819`: not queued, not counted), no room in the pool, the +Drive refusing a read
(`smp_rl_kept`): the take stays in the area, as before v0.47, and is never queued again. Right in each case;
but the release's promise is "the recording area no longer fills up with kept takes", and these are kept
takes that fill it with no word. S FREE is the only sign. Also: a take left at TRIM or NAME, or stored while
RECORDED is full, was never queued and stays too (by design; worth the manual's half sentence).

### F-C4 (C; read). `TAKEN-v0.46.md` stops at the first commit; the ledger's JUNCTION rows are not in the tree

`TAKEN-v0.46.md` is headed "REVIEW-v0.46.md at 1c991bf1". The second commit (`2269123c`) added P-B1 (takes end
at 66 s under a page offering more), P-B2 (MAX's two lengths), P-B3, P-B4 (the largest hole) and P-C1: none
has a row. v0.47's move answers part of P-B4. The charter asks for every item as taken, deferred or declined.
And `docs/qa/LEDGER.md` on `rc/v0.47` has no JUNCTION section: the rows the last review wrote stayed on
`qa/v0.46`. This branch carries them forward with v0.47's.

### Read or run, and found sound

- **The guard reads what the voice reads.** `guard_expect` takes the record's high byte (`half >> 8`), and so
  does `read_knobs` (`program.py:464-465`): an integer both sides, so RING 96 / 97 cannot be judged one way by
  the voice and the other by the guard. `LAYER_EXPECT`'s knobs are the model's (`kn[7]` O4 for SNARE and CYMBAL,
  `kn[5]` O2 for CLAP). v0.46's F-B3 is answered as proposed.
- **A drop cannot lose the audio.** Queued only after `smp_lib_put_end` returns an entry (`link.c:2814`);
  dropped only if `smp_lib_used(k)`, same frames and format; the gate's step reads the +Drive's copy back
  after the drop.
- **A move changes one word.** The entry's address, and LIBID with it; frames, rate, format, name, slices'
  absence checked before and after the copy; a slot trimmed, sliced, re-recorded or dropped meanwhile is left.
  Its frames go to the DSP before its entry (`one_due`). A power cut mid-move: the directory on the +Drive
  still names the area's copy, which nothing has overwritten (by reading; the step's power-cut snapshots stop
  at the store and do not cover the move).
- **Only a pool slot's LIBID is written** (`smp_rec_store_named` refuses `k >= REC_FIRST`), and `smp_discard`
  clears it, so a new take in the dropped slot does not inherit the old take's identity.
- **The plunk's oscillators** are held under half the rate (`M_INC_MAX`), its band-pass at TUNE 127 is
  2,035 Hz with the partial at 11 kHz; `test_v047_the_cymbals_plunk_is_its_model` starts from a CLAP's stale
  bursts on the slot.
- **The gate**: `ship_gate.py` is untouched; the plunk is in the runner's JUNCTION step (two cases), CHORUS's
  rule in its step, the move and the drop in `link16`, each in the commit that made it. One fact was replaced
  ("the pool's own copy untouched" by the move's) and one widened by the moved take's own sectors: both follow
  from the feature. The move and the drop are each other's control (a track plays it / none does).

### What the gate does not exercise for this release

1. ASSIGN itself: the step pokes the kit's type and SAMP bytes. No case goes TRIM, NAME, ASSIGN by keys and
   then asks where the take is; none closes the RECORDER at ASSIGN (F-B1).
2. A pattern change between ASSIGN and the store's end (F-B2).
3. A power cut during the move (the snapshots are taken during the store only).
4. No room in the pool, and a slot changed during the copy (`smp_rl_kept` is asserted 0, never made 1).
5. A track sounding the take while it moves (the voice holds the old address; the area is free for the next
   take from that moment: a long or looping voice would read whatever is recorded there next).
6. The plunk beside the heaviest voices on one trigger block (F-B3's sum).

## 3. Time and memory

JUNCTION, run-mode steps a block (not cycles), slot 0, note 60, trigger block / the fifth after it, counted
here on `857b97cc`:

| | v0.46 | v0.47 |
|---|---|---|
| KICK | 39,464 / 24,224 | 39,468 / 24,702 |
| SNARE | 57,736 / 40,313 | 57,740 / 40,181 |
| SNARE WIRE 127 | 61,014 / 42,294 | 61,018 / 41,846 |
| HAT | 73,055 / 51,283 | 73,059 / 51,288 |
| CLAP | 63,035 / 43,302 | 63,039 / 43,226 |
| CLAP REBD 127 CLMP 127 | 67,433 / 46,897 | 67,437 / 46,840 |
| CYMBAL (RING 96 and under) | 87,618 / 67,922 | 87,625 / 67,804 |
| CYMBAL RING 97 .. 127 | (as above) | **94,217 / 74,029** |
| CYMBAL RING 127 TUNE 127 DEC 127 | | 94,606 / 74,081 |
| TOM | 47,397 / 29,746 | 47,401 / 29,746 |

Every type's strike is 4 to 7 steps up (the new type test in `hit`). KICK's later block is 478 up; the two
reviews may not have counted the same block of a kick, so I do not call it a regression: the build session's
`rcost` settles it.

Memory: FASCIA's object in `sharc_code.json` is 153,824 -> 155,064 bytes (+1,240); every other object is the
same size. v0.46 reported 5,792 B left under the 1 MiB upload. I did not build the image, so what is left
now is not measured here; if the object's bytes count one for one it is about 4,550.

## 4. What nobody asked

**The subsystem: a kept take after YES, whole, from the player's seat** (`rec.c` TRIM .. ASSIGN, `link.c`
`rs_poll`, `lp_poll`, `smp_discard`). Chosen because it is where this release's trouble was reported (the
owner's own: the area filling), the bench not being readable. **LIGATURE stays next in turn.**

What a player meets, in order: the take is saved to the pool's image (NORMALIZING), trimmed, named; at
NAME's YES it is queued for the +Drive; ASSIGN asks for a track; some seconds later the take is in RECORDED;
then, with a track, it is copied a third time into the pool's own room and sent to the DSP again; without
one, the slot empties.

- **Does stock have this?** The Digitakt II does, and the owner asked for its way. Whether the DT2 also
  drops a saved take when its ASSIGN screen is left by another key, and what it shows then, I could not
  check here (no unit, no emulator): a question for the owner's unit.
- **Limits measured or assumed.** `RLQ` 8: assumed, and cannot fill in ordinary use (each store is followed
  by its move). The pool's room: as LOAD TO PROJECT's. The window of F-B2: not measured by anyone.
- **The first five minutes.** Record, YES, YES, and at ASSIGN press [TRK] to look for a free track: the take
  is gone from the project and the box says SAVED with its number (F-B1). This is the likeliest first meeting.
- **What can never be seen.** Dropped (F-B1), kept in the area (F-C3), moved (nothing needs saying), and the
  LOADING line for a load nobody started (F-C1).
- **Never tested because the session that built it wrote its test.** The step checks the two outcomes the
  code was written for, with the kit poked to say so. The four ways into those outcomes that a player has
  (a [TRIG] at ASSIGN, NO, a closing key, a pattern change) are not in it.
- **A simpler way.** Each kept take is written to the +Drive three times and read once (the pool's image, the
  library, the pool's room from the library), then sent to the DSP a second time. A take that will be
  assigned could be recorded, or saved after TRIM, straight into the pool's own room, with the area used only
  while recording: one write fewer, no second DSP send, and no window for F-B2. Larger than a pass (the
  save's place is chosen in `smp_save_recording`): proposed, two to three hours, for a later release.

**The users' reports.** Not read: the bench was not given to this run (the third review to say so). No
recurring complaint can be named or cleared from here.

## 5. Optimizations

None done: the pass's time went to the take's path. Proposed (O1 was added in the second commit):

- **O1. The layer runs for the whole voice; the plunk is over in a fraction of it (steps counted here).**
  One CYMBAL, defaults, steps a block at blocks 6 / 150 / 300 / 600 / 900 / 1,200 / 1,500 after the strike
  (1,500 blocks = 1 s):

  | | 6 | 150 | 300 | 600 | 900 | 1,200 | 1,500 |
  |---|---|---|---|---|---|---|---|
  | RING 96 | 67,804 | 60,651 | 60,294 | 59,014 | 57,598 | 57,295 | 56,949 |
  | RING 127 | 74,029 | 66,880 | 66,561 | 65,328 | 64,260 | 63,848 | 63,312 |
  | RING 127, DEC 0 | 74,029 | 66,820 | 66,374 | 64,209 | 63,110 | 62,905 | 62,905 |

  So the plunk costs 6,200 to 6,700 steps on every block (about 11 %) for as long as the cymbal sounds. Its
  own envelope is `0.05 + 0.3 q^2` s to fall by e (`live.py:288`): 125 ms at DEC's default, so about 69 dB down
  a second in (by that formula, not measured), 50 ms at DEC 0. `live.py:521` rests the network while the
  layer rings (`mnq`, v0.44); nothing rests the layer while the network rings. The mirror of that line (the
  layer's own peak under IDLE: `mon` off, its filters' state left) gives the 6,000 back for most of every
  plunked cymbal, and the same for SNARE's noise and CLAP's hands (v0.46) once they have died. Model and
  program together, the runner's cases bit for bit; against today's model the difference is a tail under the
  floor the voice itself ends on. Proposed, not done: about an hour and a half with its tests.
- **O2 (carried from v0.46's O1, deferred there to v0.47).** Every voice still copies the layer's words in
  and out (about 250 steps a block on KICK, TOM, plain SNARE and CLAP). Not in this release's diff.

## 6. For the build session

1. `smp_page.c:3594`: `ON +DRIVE` when the saved slot is empty (F-B1, item 1).
2. `rec.c:1187`: `!KIT` returns -1, not 0 (F-B2).
3. `rec.c:1982-1986` / `:2066`: a closing key at ASSIGN is not NO; or decide at `smp_assign` (F-B1, F-B2).
4. `link.c`: `rl_tail = rl_head` at a pool switch (F-C2); `smp_lib_pending()` less `lp_move` (F-C1).
5. `smp_page.c:3590`: the comment is v0.46's truth.
6. `releases/v0.47.md`: saved CYMBAL RING over 96 gains the plunk (F-B3); a saved CHORUS chain is silent,
   use routes (F-B5); a take left unassigned, or the RECORDER left at ASSIGN, is on the +Drive only (F-B1).
7. `link16`: a case through ASSIGN by keys and one closing it; `smp_rl_kept` made 1 once (its control).
8. `TAKEN-v0.46.md`: rows for P-B1 .. P-B4 and P-C1; `LEDGER.md`: the JUNCTION section (on this branch).
9. `live.py:87`: `PK_HZ` 329.63 if E4 is meant (with F-B4's answer).

## 7. Not checked

- Anything on the ColdFire by running: no emulator. F-B1, F-B2, F-C1 .. F-C3 are read from the source; the
  build session's `link16` with a key-driven ASSIGN would confirm or refute F-B1 in one run.
- The length of F-B2's window, and whether a pattern change is possible at all while the RECORDER's store
  runs with the sequencer playing (I found nothing that prevents it).
- The DSP against its model for the plunk and CHORUS's rule: the runner's verdict, not mine.
  The tree's own model tests pass here (`test_chorus_program` 32; `test_junction_program` and
  `test_route_program` 65 together): the program in its run mode against the model, not the SHARC.
- Cycles, the image's size, the screens (nothing drawn here), the manual's PDFs, old projects loading.
- How the guard adds expectations on one block (F-B3's sum is arithmetic on the last review's LIMIT).
- The Digitakt II's own behaviour for a saved, unassigned take.
- The users' reports (the bench).
