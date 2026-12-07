# REVIEW v0.52 SLICES (`rc/v0.52` at `4ef9d33e`, against `baseline/engines-v0.51` at `e473efa6`)

2026-12-07. The task was fired with no message, so the branch was found as the newest `rc/*` with no review.
Advisory: the build session decides every item.

**How this pass was done.** By reading, plus what runs without the bench: the live models, 23 unit tests
(`test_junction_program.py -k "v052 or v051 or v049_layer or v050_a_hit"`: all passed here, 81 s), and a
disassembly of stock 1.11 at one call site. **No SHARC runner, no ColdFire emulator, no `selas`, so no cycle
and no emulator fact below is mine.** The bench repository was not given to this task's session, so
`feedback/LATEST.md` was not read; the users' reports are from QA's assessment of 2026-12-06 and QA's note of
2026-12-07 on Q-R-12 as they stand in the project.

## 1. Headline

Nothing found that could harm a unit or lose data. Three things a player can meet:

1. **A note-off that lands on a block the guard leaves the voice out is lost** (N-B1). SILT and LIGATURE then
   never rest: the voice costs its whole block, heard or not, until the track's next note. Old, not from this
   diff, and no step sends a note-off under load.
2. **Q-R-11 / Q-R-12 (a machine goes silent and stays silent) is still unexplained, and `qr12` as committed
   cannot find it** (Q-B1): the other tracks play for 50 blocks and a steal needs 64 in a row; GUARD OFF and K 3
   are in its docstring and not in its loop; it sends no note-off; it has no negative control.
3. **A TOM saved with LAYER up gets louder** (T-B1): +7.5 dB at 127, +3.6 dB at 32, measured in the model. The
   notes say what LAYER now does, not that an old project changes.

## 2. Findings

### N-B1 (B, read). The trig is kept across a left-out block; the note-off is not

- The frame's note-off (mask 36, `OFF_WORD`) is an event: one frame carries it. FASCIA, SILT and LIGATURE read
  it inside the voice's block: `fascia/program.py` 1381 to 1386, `silt/program.py` 476 to 482,
  `ligature/program.py` 352 to 357.
- A voice the guard leaves out does not run that block (`guard.py` `_around_shared`: `JUMP GT shared` before
  `voice()`). The trig bit is kept for the next block (`keep_struck`, `guard.py` 836; struck again at 168).
  Nothing keeps the note-off bit.
- `mnm_ages` does latch it for every slot, outside the guard (`perc/program.py` 193 to 198, `RELS`), so the
  walk's order and `quiet_rest` (ORGAN, CONTOUR, SPALL, STRATA) see the release. The three engines above do not
  read `RELS`.
- What the player gets:
  - SILT rests only when `not gate and amp < REST_AMP` (`silt/live.py` 887). With the note-off lost the gate
    stays up, the bow goes on, and the voice never rests.
  - LIGATURE rests only with the gate shut and 16 quiet blocks (`ligature/live.py` 410 to 412). Same.
  - A bounded FASCIA voice never starts its release fade (`program.py` 2747).
  - Stock's AMP still gets the note-off, so with an ordinary AMP release nothing is heard: the voice is silent
    and costs a full block every block. With the AMP holding, it is a stuck note.
- A voice that never rests keeps the overload going that lost its note-off. It ends at the track's next note,
  or when the guard steals it.
- How often: every note-off on a left-out block. At `qr12`'s K 2 the held voices are out every other block (its
  commit message), so about half. **Not run, not counted: no word counts it and no step sends it.** Every
  `offs=` in the runner (3929 to 4475) is a bit-for-bit case with no load.
- Simplest fix, one mechanism for both events: in `skipped()`, keep this slot's `OFF_WORD` bit as `keep_struck`
  keeps its trig, and OR it into `OFF_WORD` at the next block's start beside 168's. The engines and their
  models stay untouched. (Or the three engines read `RELS`; that changes three models.)
- Step: a SILT bowed note and a LIGATURE held note, the clock at K 2, the note-off on a left-out block; held:
  the voice rests within its rule's time. Control: the kept bit off, the voice still `on` 200 blocks later.

### Q-B1 (B, read). Q-R-11 / Q-R-12 has no cause, and `qr12` does not test what it says

`scripts/sharc_waverider_m5.py` 6178 to 6246. v0.52 changes nothing in the guard or in FASCIA's or STRATA's
voice, so it ships with this complaint as v0.51 has it. The notes should not suggest otherwise.

1. **A steal cannot happen in it.** The other tracks strike on blocks 20 to 69: 50 blocks. A walk voice is
   stolen after `STEAL_AT` = 64 blocks left out in a row (`guard.py` 130). The comment at 6233 names that steal
   as what the check is for.
2. **OFF and K 3 are not run.** The docstring says "K 1 and 3" and "SAFE, LOOSE and OFF". The loop is
   `((1, 0), (2, 0), (2, 1))`. QA's note asked for OFF because it tells candidate A from the rest.
3. **Nothing is held under load.** At K 2 the only checks are "every block returns" and "heard after its fresh
   note". The held notes' blocks 20 to 89 are printed, not judged.
4. **No note-off.** Both notes are held to the end. A key tapped on the unit is released at once, and
   "disappear shortly after the machine is selected" reads like a tap. So `quiet_rest` on a released STRATA
   voice (candidate B) and N-B1 cannot show.
5. **No negative control**, which the charter asks of every step. One that fits: the stolen word poked to 1
   with `stolen_check` skipped, or `new_note`'s strike reset left out.
6. **Tracks are fixed by the runner.** No ColdFire, no other track selected, no stock voice allocation. QA's
   second question (selecting or playing?) and candidate C are untouched.

What I read to look for state a note leaves alone and a machine change clears, and found clean:

- `stolen_check` runs before the note in every walk engine (FASCIA `_voice` 4067, STRATA 284, JUNCTION 364,
  SILT 489, LIGATURE 362), so a steal cannot eat the note that follows it.
- `new_note` clears the strikes at every note: FASCIA's in `_voice` (4074), and the eleven engine programs that
  call it.
- FASCIA's `rest()` leaves `pending` alone where a type change clears it. Walked through: with `on` 0 and
  `pending` 1 the next block strikes. Harmless.
- A cost word another machine measured reads as none (the stamp), and is capped at `COST_CAP`.

So by reading, the DSP walk holds no stuck word I could find. That moves the weight to candidate C (stock's
voice allocation, which fades what it steals and fits "any other track") and to the ColdFire. It needs the
emulator with the ColdFire in it: two tracks on walk machines, a note tapped on one, the other track selected
and played, then the frame's type, trig and note-off words for the first track printed block by block.

### T-B1 (B, measured in the model). A TOM saved with LAYER above 0 changes level

- `tables.MODS_V052_TOM`: LAYER scales the nodes' swing, x 1 to x 4. Before v0.52 it did nothing on TOM, so a
  saved TOM may hold any LAYER (a kit made on KICK and switched to TOM keeps it).
- Measured here, `live.render("TOM", 1.0)`, rms against LAYER 0: LAYER 1 +0.16 dB, 8 +1.2, 32 +3.6, 64 +5.5,
  96 +6.7, 127 +7.5 (0.123 to 0.292). Peak 0.525 to 0.652.
- The default is LAYER 0 (`live.knobs("TOM")`), so an init TOM is unchanged, and
  `test_v052_tom_layer_at_0_is_as_before` passed here.
- Bounded: 14 random TOM panels at LAYER 127, struck every 24 blocks at three notes, four of them with MEM and
  DIFF at 127: every sample finite, the peak never past 0.900 (three sit on the ceiling).
- Ask: one line in `releases/v0.52.md` and the manual: "a TOM that got louder had LAYER up: set it to 0 for the
  old sound".

### S-C1 (C, read). Slice keys: an octave below the middle is a dead keyboard with no sign

`slice.c` 1223 to 1227: `page` is -1 below `KB_C0` and every key returns 0. A player who went an octave down on
another track meets sixteen silent keys on the SLICE track and nothing on the screen. Either clamp below the
middle to the first sixteen, or say it on the page. It is in the manual.

What the step (`emu_slicefine` 8, 8b, 8c) does not reach, by reading it:

- an octave down, and more than two octaves up;
- more than 40 slices, and the `sl > 103` limit;
- a track that keeps its own keyboard setting (the comment says the getters answer it; no case does);
- the path from a pressed key through the view to a sounding slice, and LIVE REC's recorded note. The harness
  calls `slc_keynotes` directly.

Checked and fine: the harness hands `slc_keynotes` a vector with room for four notes, and so does stock. Stock
1.11 at `0x40058BA0` to `0x40058BE8` allocates 16 bytes and sets begin, end and capacity before the call
(disassembled here), so the `vec[2] >= vec[0] + 4` test holds on the unit as in the gate.

### G-C1 (C, read and run). `code-fresh` regenerates five of the six shipped generators' objects

`ship_gate.py` 565: the list is `fascia, smear, mverb, smp, perc`. `ping.asm` (the shared tail every machine
ends in) comes from `gen_ping_asm.py`, which is not in it. Run here: `gen_ping_asm.py` gives the committed
`ping.asm` byte for byte, so nothing is stale today. A list written by hand is what let `mverb.asm` go stale;
take the generators from `sharc_code.json`'s `source` fields, or from `gen_*_asm.py` less the retired ones
(`cz`, `gran`, `rings`).

### G-C2 (C, read). "DSP objects current" has no standing control

Its control was its first run (stale `mverb`). A standing one: one byte of a copy of an `.asm` changed, the
step fails. It also rewrites the tree while the gate runs; it then fails, which is right, but the session is
left with changed files and must commit before the next run. Say so in its message.

### S-C2 (C, read). Two NO ROOM strings can no longer appear

`smp_page.c` 3583: `HELD[1]` "OTHER PROJS" and `HELD[3]` "PROJS+FLEX". `smp_rec_held` returns 0 or 2 only
(`link.c` 1692) since other lists stopped counting in v0.50. 24 bytes and a wrong hint for the next reader.

### S-C3 (C, read). `smp_place_skip` is a test switch in the shipped image

`link.c` 1608: bit 2 brings back v0.49's rule (NO ROOM in an empty project). Nothing in the firmware sets it,
and `smp_rec_held` now restores it. Fine as it is; a stray write there is a v0.49 bug back, so it belongs in
the fuzz step's "never changes" list.

### Examined, nothing found

- **O2 (`MET_COPY`).** `fresh()` wipes `VOICE_WORDS + MET_WORDS` at the slot's L2 home (463), so `kok` and the
  key start clean; a type change and the sanitizer clear the magic, which leads to `fresh()`. The key is
  written after the derive, and `kok` last. The assert at 73 ties `MET_COPY` to the layout.
  `test_v051_random_panels_struck_again_are_live` and the two-slot test passed here.
- **The gate's argv inputs** (`ship_gate.py` 468 to 484): modules a step imports are traced, a compiled module
  stands for its source (`gate_cache.py` 83 to 88), and the key marker retires old records.
- **`smp_rec_held`** saving and restoring the switch; **TAKES BACK** (10 characters, the longest line there is
  11).

## 3. Time and memory

Objects from `sharc_code.json`, against `baseline/engines-v0.51`: `fascia` 158,226 to 158,278 bytes (+52); every
other object unchanged; all objects 214,086 to 214,138. The ColdFire chunk and the image's room not counted.
**No cycle was measured by the review.** The build session's row (JUNCTION's run-mode steps) is steps, not
cycles, as it says. O2's saving is still a count from the code (39 words, three instructions a word, each way),
not a cost row.

## 4. What nobody asked: a walk voice's life, from the player's seat

Taken: **what ends a voice and what brings it back** (the guard's left-out path, the steal, the kept note, the
quiet rest, the type change), because both silent-machine reports point there. Read: `guard.py` 520 to 960,
`fascia/program.py` 1373 to 1425, 3999 to 4100, 4200 to 4425, `perc/program.py` 76 to 120 and 186 to 232, the
voice heads of STRATA, SILT, LIGATURE, JUNCTION. Not read: SMEAR's stage, the sample voices' `struck` path,
`mnm_ages`' sort. **Next in turn: saved data and project changes** (owed since v0.51's review).

- **Does stock have this, and is ours weaker?** Yes, in one place. Stock's release is not under a guard: its
  AMP always gets the note-off. Ours can lose it (N-B1).
- **Measured or assumed?** `STEAL_AT` 64 (43 ms), `KEEP_MAX` 6, `MNM_QUIET_BLOCKS` 64 and -96 dB are chosen
  numbers. How often each acts on a unit is unknown: `guard.py` counts the deadline's acts (`KILLS`, shown as
  DEADLINE n) and nothing else. No word counts steals, notes dropped after six kept blocks, or note-offs lost.
- **The first five minutes.** Pick STRATA or FASCIA, tap a key: the note is released at once. Everything the
  gate holds about a voice under load is about a held note.
- **What can never be seen.** A stolen voice, a note dropped at `KEEP_MAX`, a lost note-off, a SILT voice
  running silent under a closed AMP. A reporter with a silent track has DEADLINE n and the CPU mark to send,
  and neither says which of these happened. Three counters on the FUNC line would turn the next report into a
  cause.
- **Never tested.** A note-off under load; a steal in `qr12`; anything with a second track selected.
- **A simpler way.** One "kept events" rule for trig and note-off, in place of a kept trig and a lost off.

The users' reports:

| id | cause |
|---|---|
| Q-R-11, Q-R-12, with RIFT-B-012 and RIFT-B-019 (a walk voice goes away and does not come back) | **unexplained** (Q-B1). Not a stuck word in the DSP walk by this read; candidate C and the ColdFire next. N-B1 is a second way for load to outlast its notes |
| Q-R-10, RIFT-B-021 (SRC MAIN records nothing with USB attached) | **unexplained**; waits on the unit (the emulator has no USB). Still not in Known |
| Q-R-3 (HAT's page 4) | named: HAT mixes the network in quietly; the manual now says so with numbers. The sound itself waits on the owner |
| Q-R-5 (master tune) | a request, deferred |
| RIFT-S-1 (slices on the keys) | taken in this release |

## 5. Optimizations

None done, none measured: no cost runner in this session. Proposed: none new. N-B1's fix gives time back where
a voice now never rests, but that is a defect's cost, not an optimization.

## 6. For the build session

1. N-B1: keep the note-off bit in `skipped()`; the step and its control.
2. `qr12`: others' notes for at least 80 blocks so a steal can happen; OFF and K 3, or the docstring cut to
   what runs; a tapped (released) variant; a negative control.
3. T-B1: the line in the notes and the manual.
4. `code-fresh`: `ping` in the list, or the list derived (G-C1); a standing control (G-C2).
5. S-C1: clamp or say it; the missing cases, the pressed-key path first.
6. Counters for steals, notes dropped at `KEEP_MAX` and kept note-offs, on the FUNC line.
7. `HELD[1]`, `HELD[3]` out (S-C2).
8. `docs/qa/TAKEN-v0.52.md` still lists v0.51's O1 (the per-sample `dl` store), G-B2.2 (40,000 for every
   machine), G-B2.3 and C-B1.2 (the clip's cost) nowhere: deferred to v0.52 by `TAKEN-v0.51.md`, neither taken
   nor deferred again.

## 7. Not checked

- Anything on the SHARC runner or the ColdFire emulator: `qr12`'s own output, `slicefine`, `pools` fact 13,
  `dcrush`, the full gate. No digikit, no `selas`, no unicorn here.
- Cycles, the image's room, the ColdFire chunk's size.
- The five generators that need `selas` (only `gen_ping_asm.py` was run).
- The whole unit suite (23 tests of one file were run).
- The screens as drawn, the manual's PDFs, the patcher.
- The bench's `feedback/LATEST.md` and today's `QA_ASSESSMENT.md`: the repository is not attached to this task.
- Whether stock repeats mask 36 on later frames. Every bench frame and `docs/cz.md` 109 treat it as an event;
  if stock repeats it, N-B1 falls.
