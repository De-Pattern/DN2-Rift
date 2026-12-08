# REVIEW v0.52 SLICES, second pass (`rc/v0.52` at `08b11589`, against the first pass's `4ef9d33e`)

2026-12-07. The task fired again with no message; `rc/v0.52` had moved three commits past the commit the first
pass read (the review taken, QA's Finding A, POOL IS FULL), so this pass reads that delta. The first pass stands
below, unchanged. Advisory: the build session decides every item.

Fired again the same hour with a message naming this commit (`08b115892`, last tag v0.51) and asking for `fd87e21f3`
and `08b115892` first, a lost sample above all: that is the delta this pass read, so the report stands. P-A1 and
P-A2 are its answer on lost samples; D-B1 and the `dead` line under "Examined" are its answer on `fd87e21f3`.

**How this pass was done.** By reading only. No SHARC runner, no ColdFire emulator, no `selas`, no unicorn, and
the unit suite does not collect here (`test_fair_turns.py`: the Machinedrum ROM is not in this session). **Nothing
below was run, and no cycle or time is mine.** The bench repository is not attached to this task (a scheduled run
cannot add it); the users' reports are from QA's assessment of 2026-12-07 as it stands in the project.

## 1. Headline

1. **Could lose data (A, read): the pool's give-back trusts a slot's LIBID, not the library.** Another project's
   slot gives its room when its LIBID is not 0. Nothing checks that the +Drive still holds that sample. A take
   saved to RECORDED and moved out of the area carries a LIBID too, so a recording whose RECORDED copy was deleted
   since is overwritten for good, with no sign. The manual says a recording keeps its place (P-A1).
2. **Could put another project's sound in a slot (A, read, a narrow window):** a slot its list holds no sum for
   gives its room too, and at its project's next load the loader accepts whatever lies there (P-A2).
3. **The full gate cannot pass on this commit (B, read):** `guardmark` runs `STEAL_AT + 6` blocks, which is now
   1,073,741,830, and then requires the note to have been stolen (G-B1). Fix before starting the hour.
4. **A kept note-off can shut the next note (B, read):** SILT and LIGATURE take a note-on and a note-off in one
   block as on, then off (K-B1).

## 2. Findings

### P-A1 (A, read). Room is given away on a LIBID alone; the library is not asked

- `pools.c` 509: an extent of another list is left out of the reservations when `k < REC_FIRST`, its LIBID is
  not 0, it has no slice table after its frames and it is not in the recordings' area. That is the whole test.
- What brings it back is stricter: `ar_next` (`link.c` 2519) needs a library entry in use with the same frames,
  the same format and `lib_id(sum, old address)` equal to the LIBID. With none, `smp_ar_lost++` and the slot is
  NOT LOADED for good. Its frames are already another project's.
- `smp_lib_delete` (`lib.c` 814) clears the entry and touches no project. So: a sample deleted from +DRIVE at any
  time before, then one LOAD TO PROJECT in a full pool from any other project, and it is gone. No screen says so
  at the delete, at the load that takes the room, or until the robbed project is opened.
- **Recordings are in this.** A take stored to +DRIVE > RECORDED gets a LIBID (`link.c` 3069), and one moved out
  of the area keeps one at its new place (2902). Such a slot is below `REC_FIRST`, outside the area, with a
  LIBID: it gives its room as a library sample does. `ar_sample` then refuses it only while it is still in the
  area (`is_recording` is a test of the address, 1573). A player who tidies RECORDED (the copies were made
  for him since v0.46, he did not ask for them) loses the take itself, which has no other copy. The manual's new
  line says "A recording ... keeps its place as before", and `docs/project-pools.md` says "Takes ... hold theirs".
- The step holds the gap as a pass: `emu_pools` 15a writes the LIBIDs `0x1234567` and `0x7654321`, which no
  library entry has, and requires that they give their room.
- Fix: at a soft build, an extent gives its room only when `ar_next`'s own test finds its copy now (and
  `smp_lib_state == 2`); the rest hold theirs. It is a library scan for each candidate, on a build that happens
  only when the pool is full. If that is too slow, the first cut is: a slot whose copy is in RECORDED never
  gives its room. A step: a LIBID with no library entry keeps its room (15a's case turned round); a moved-out
  take with its RECORDED copy deleted keeps its room.
- If the build session keeps the rule as it is for samples, the manual's line on recordings is still wrong and
  +DRIVE's DELETE should say what it now costs.

### P-A2 (A, read; a narrow window). A slot with no sum in its list gives its room and then plays what lies there

- `slot_done` (`link.c` 1014): `if (want && want != s)`. With no sum asked (`smp_pl_expect` 0) the frames are
  accepted, given to the DSP, and their sum recorded (`ssum_set`, then `fill_list` writes it into the list).
- `res_build`'s soft test does not ask whether the list holds a sum for the slot (`LSUM(p)[k]`).
- A list has a LIBID and no sum for a slot written between LOAD TO PROJECT's end (`dir_due`, the list written
  with `smp_pl_slot_sum` 0) and the loader's read of it (`one_due`, then `fill_due`): power off or a refused
  write in those seconds. I did not find another way; I did not look at every list writer.
- Then: the room is given, the slot's project is loaded, the slot plays another project's frames at its own
  length, never comes back, and the wrong sum becomes its list's.
- v0.50 closed this for takes in the area (`pools.c` 701: no sum reads as `0xFFFFFFFF`, held silent). The sample
  path has no such line.
- Fix: one term in 509, `&& LSUM(p)[k]`. Step: 15a's case with the sum 0 keeps its room.

### G-B1 (B, read). `guardmark` cannot finish, and what it checks is gone

- `sharc_waverider_m5.py` 8258: `steal_n = G.STEAL_AT + 6`, then `run_blocks(..., nb)` with `nb` past it, and the
  control twice as long. `run_blocks` (234) has no cap. `STEAL_AT` is `1 << 30`.
- Its check "STEAL: left out STEAL_AT blocks in a row, the note is stolen (silent when time is back)" cannot be
  true any more on a walk voice.
- `guardmark` is in the gate (`gate_sharc.py` 70) and this commit does not touch it. `guard.py` is an input of
  every SHARC part, so no earlier pass is reused.
- The step needs its new meaning: a held FASCIA note left out for 70 blocks is heard when time is back (the
  old control's shape), and the steal that remains (`STEAL_SHORT`, SILT or JUNCTION) with its control.
- The same number is in `fascia/program.py` 4352 to 4437 as `steal_at=`; nothing else in the runner counts to it
  by my grep (`mixcut` 6427 holds "heard again in the last 16 blocks", which does not count to `STEAL_AT` and
  still means something).

### K-B1 (B, read). A kept note-off is delivered with a later note and shuts it

- `guard.keep_triggers` ORs `KEPT_OFF` into the frame's note-off word at the next block, whatever else that
  frame holds. `skipped()` keeps it again each block the slot stays out. There is no `KEEP_MAX` for it.
- SILT: `note_on` first, then `block()`: `off` sets `gate` 0 (`silt/program.py` 505, 783). LIGATURE the same
  (`ligature/program.py` 395). So a note-on and a note-off in one block is a note that starts released.
- So: a slot left out from its note-off until its next note (v0.52 makes long left-out stretches the rule: a
  walk voice is no longer stolen) gets the old note's off in the new note's block. SILT's bow never starts;
  LIGATURE's gate is shut at the strike and the voice rests after 16 quiet blocks.
- FASCIA is safe: its strike clears `off` (1583). `mnm_ages` is safe: "a note wins" (`perc/program.py` 197).
- Before v0.52 the off was lost and the next note played. Now the old note ends and the next can die. Which is
  more common on the unit I cannot say: not run.
- Fix, one rule, the walk's own: a note wins. In `keep_triggers`, before the OR, drop from `KEPT_OFF` every bit
  whose slot has a note-on in this frame's word (read before `KEPT` is ORed in). Step: SILT at K 2, off on a
  left-out block, the next note one and three blocks later; held: the new note bows.

### D-B1 (B, read). `DEAD_RUN` is SILT's too, and a voice past its deadline now stays there

- `silt/program.py` 1595 reads `FP_.DEAD_RUN`. So SILT, like FASCIA, is never rested by the deadline from v0.52.
  `TAKEN-v0.52.md` and the notes speak of FASCIA only, and `fdead` is a FASCIA step.
- A voice that meets the deadline every block now does so for its whole note: it runs to `HARD`, is faded
  (silent from the second block: `zl` is the faded block's last sample) and is let in again. Before, the fourth
  ended it. What the voices after it in the walk lose while it does this is not in any step: `fdead`'s control
  shows the voice silent, not its neighbours.
- `count_kill` runs on each such block. `smp_kills` is 16 bits (`link.c` 329): DEADLINE n wraps after 65,536
  blocks, about 44 s of this, and reads small again. It is the only sign a player has.
- Ask: one row in `fdead`: a cheap voice later in the walk beside the pad at K 40, heard or not; the same for
  SILT. If it is not heard, the guard should leave the dead voice out (its real cost, not the cut one, as its
  expectation) instead of running it to the deadline each block.

### P-B1 (B, read). Which room is taken, and what the robbed project meets

- `pool_room_in` is first fit from `DATA_OFFSET`. With `smp_pl_soft` every library sample of every other
  project is free at once, so the lowest addresses go first: the oldest project's first samples, every time,
  and a long sample takes several short ones where one of its size higher up would do.
- A queue of LOAD TO PROJECTs each fails the first search and takes the next room up. Ten samples loaded into a
  full pool can empty one old project.
- That project, loaded: each such slot is read whole, fails, is read whole again (v0.36's second read, meant for
  a bad read), fails, and only then queues. Then one library scan and one copy a slot, each into room that may
  again be another project's. Two projects in a full pool rob each other at every switch.
- None of this is timed. `emu_pools` 15b brings back one 1,500-frame sample. **No case does a real LOAD TO
  PROJECT into given room and then loads the project it took it from**: 15a calls `smp_pool_room` on poked
  entries, 15b garbles a sector by hand.
- Asks: the smallest sufficient run of soft extents, or the project loaded longest ago first; skip the second
  read for a slot with a LIBID; the end-to-end case, with the seconds a 16-sample project is silent.

### P-B2 (B, read). "POOL IS FULL in a new project is fixed" says more than the code

- Fixed where the pool is held by other projects' library samples. Still held for good: every other list's
  recordings without a LIBID, samples from v0.38, meta blocks, and all of it for projects deleted since (their
  lists stay; QA's handoff to DN2 mk2 says so).
- No screen says who holds the room or lets the player give it up. POOL IS FULL in an empty project looks the
  same as before to the player it still happens to.
- The taker sees nothing either: a LOAD TO PROJECT that took another project's room looks like any other.
- Ask: the notes say "where the room was held by other projects' library samples"; POOL IS FULL names the
  holder (OTHER PROJECTS), as the recorder's NO ROOM does.

### Q-B2 (B). Q-R-12's second report is not explained by either fix

- QA's assessment of 2026-12-07: a second reporter, on v0.51, gives a length in steps, not blocks, and QA asks
  for one more `qr12` case: a 64-step pattern (16 the control), FASCIA and STRATA notes held across the wrap
  and released on the last step, two other tracks playing, three wraps.
- `qr12` has no pattern in it (the runner fixes the frames) and `TAKEN-v0.52.md` does not list the case. The
  new manual line names Q-R-12 as the fixed fault. For STRATA, which has no deadline, the fix is the steal alone.
- Until the wrap case is run, say "two causes found and fixed" to the reporters, not "fixed".

### C

- **Stale words about a steal that no longer happens:** `qr12`'s docstring (6194), `guard.py` 73 and 548,
  `fascia/program.py` 12 and 4020, `test_fair_turns.py` 52. The v0.52 notes do not tell the player that a walk
  voice is no longer stopped after 43 ms, or that note-offs are now kept; both change what he hears under load.
- **Each soft search builds the reservations twice** (`res_fresh` sees `res_soft` change, then change back at the
  next `smp_pl_clash`). Fine once; a queue of loads in a full pool does it per sample.
- **`HELD` is four strings, two of them twice.** Two would do, indexed by `held >> 1`.
- **`smp_pl_reload` and `smp_pl_soft` are test switches in the image**, as `smp_place_skip`: a stray write to
  `smp_pl_soft` frees every library sample for every search. For the fuzz step's never-changes list.

### The first pass's items, checked against `08b11589` by reading

Taken as `TAKEN-v0.52.md` says: N-B1 (`KEPT_OFF`, with K-B1 above), S-C1 (the clamp, and `slicefine` 8 an
octave down), G-C1 (the order held against the scripts by an assert), S-C2, T-B1's line in the manual. Q-B1's
new `qr12` I read but could not run.

### Examined, nothing found

- **TRIM and a library slot.** `smp_trim` moves the entry's address and keeps the LIBID, which would make a
  trimmed slot give its room and never come back. It is reached only from a new take's TRIM page (`rec.c` 583,
  881, 2038), before the take is stored to RECORDED, so the LIBID is made from the trimmed frames.
- **The DSP's cached spans.** `image_write` drops every span it writes over (`link.c` 630), so a slot robbed
  since is read again, not taken from the cache with its old sum.
- **Slices.** A table after the frames keeps its room (509, and `ar_sample`); slices made on the instrument live
  in the entry and the slice area, and the entry comes back as it was.
- **`KEPT_OFF`'s word** lies inside the guard's zeroed span and the assert at 117 holds it there.
- **FASCIA's `dead`**: cleared first in `run_block`, set only in `deadline_f`, read at 1116, 2720, 2770, 2833,
  2837, all after it.

## 3. Time and memory

Objects from `sharc_code.json`, `4ef9d33e` to `08b11589`: `fascia` 158,278 to 158,446 bytes (+168), `perc` 10,738
to 10,768 (+30), `smp` 25,190 to 25,212 (+22); all objects 214,138 to 214,358 (+220; +272 against
`baseline/engines-v0.51`). The ColdFire chunk and the image's room not counted. **No cycle measured.** `skipped()`
is five instructions longer and `keep_triggers` six, on every block; `run_block` one store. Rows owed by the
build session: an idle frame and a left-out slot before and after `KEPT_OFF`.

## 4. What nobody asked: the pool across projects, from the player's seat

Taken: **saved data and project changes** (owed since v0.51's review), as this release changes it: who holds
the pool's room, what a project finds when it is opened again. Read: `pools.c` 160 to 180, 380 to 470, 484 to
625, 660 to 740, 940 to 965, 1108 to 1130; `link.c` 916 to 1075, 1565 to 1600, 1955 to 2000, 2396 to 2960,
2995 to 3080; `lib.c` 806 to 822; `rec.c` 565 to 590, 868 to 890, 2025 to 2045; `emu_pools.py` section 15.
Not read: the switch itself (`pools.c` 625 to 660, 740 to 940), the power-cut paths, `lib.c`'s send, the host's
upload. **Next in turn: MACHINE SEL and the machine pages.**

- **Does stock have this, and is ours weaker?** The Digitone has no samples. The Digitakt II's rule is the
  simple one: the RAM is the open project's, and every sample comes from the +Drive when a project opens. Ours
  is a pool every project shares, with reservations, and from v0.52 a second rule on top for when it is full.
  The handoff to DN2 mk2 of 2026-12-07 proposes the Digitakt's rule outright (the open project alone holds
  room; a failed sum reloads by LIBID). v0.52 took the cautious half. That is a fair choice for one release, but
  it leaves two mechanisms, and P-A1 and P-A2 are both in the seam between them.
- **Measured or assumed?** "The library can give it back" is assumed from a LIBID (P-A1). "Its sum will fail" is
  assumed from the list having one (P-A2). How long a robbed project is silent: not measured.
- **The first five minutes.** A player with a full pool loads one kit into a new project. It works. A week
  later he opens his oldest project: silence, SAMPLES COMING BACK on a page he is not on, NOT LOADED on the
  sample pages, then the sounds return one by one. If he presses play at once, the pattern runs with holes.
  The +DRIVE title is the only word; the pattern page has none.
- **What can never be seen.** That a load took another project's room. That a slot was lost because its
  library copy is gone (`smp_ar_lost` is the gate's, not the screen's). Which project holds the pool.
- **Never tested.** A real load into given room and the victim's load after it; a LIBID with no library entry
  (tested as the passing case); a robbed take; a robbed slot with no sum; two projects robbing each other; a
  power cut between the taker's last chunk and its directory.
- **A simpler way.** One rule: a slot gives its room only when its copy was found in the library at that
  moment, and POOL IS FULL says OTHER PROJECTS when it was not enough.
- **A question from the handoff.** It says of the tester's unit that loading the same samples "directly into the
  project's slots still works" when LOAD TO PROJECT says the pool is full, "because that path doesn't go through
  `pool_room()`". In RIFT I found two placements that ask `smp_pl_clash`: `pool_room_in` and `smp_rec_place`.
  Which path is the other one here, and does it write over other lists' extents? If it does, it has been taking
  room from samples and takes that nothing brings back, since v0.38.

The users' reports (QA's assessment of 2026-12-07):

| id | cause |
|---|---|
| Q-R-11, Q-R-12 first report (a walk voice goes away and does not come back) | named, by the build session's `qr12`: the steal at 64 blocks, and FASCIA's `dead` flag kept past its block. Both changed in this commit; not run here |
| Q-R-12 second report (a length in steps) | **unexplained** (Q-B2) |
| Q-R-10, RIFT-B-021 (SRC MAIN records nothing with USB attached) | **unexplained**; waits on the unit |
| POOL IS FULL in a new project (the owner; DN2 mk2's tester) | named: every list's extents reserved for good. Fixed in part (P-B2), with P-A1 and P-A2 |
| Q-R-3, Q-R-5 | as the first pass |

## 5. Optimizations

None done, none measured.

## 6. For the build session

1. `guardmark`: rewrite before the gate (G-B1).
2. `pools.c` 509: the library asked (P-A1) and `LSUM(p)[k]` (P-A2); 15a's LIBIDs made real; the manual's line
   on recordings.
3. `keep_triggers`: a note wins over a kept off (K-B1), with its step.
4. SILT under `DEAD_RUN` named in TAKEN; the neighbour row in `fdead` (D-B1).
5. The end-to-end pools case and its seconds (P-B1).
6. The notes' wording on POOL IS FULL and on Q-R-12 (P-B2, Q-B2); the 64-step case.
7. The stale words; `smp_kills` wider or said to be blocks.

## 7. Not checked

- Everything that needs the runner or the emulator: `qr12`, `fdead`, `guardmark`, `emu_pools` 15, `slicefine`,
  the unit suite, the full gate. K-B1, D-B1 and both A findings are from the source alone.
- The switch and power-cut paths with a load into given room under way.
- Whether a list can lack a sum for a LIBID slot by another road than P-A2's.
- How long a library scan of 16,384 entries takes on the unit (P-A1's fix).
- Cycles, the ColdFire chunk's size, the image's room, the screens as drawn.
- The bench's `feedback/LATEST.md` itself: not attached to this task.

---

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
