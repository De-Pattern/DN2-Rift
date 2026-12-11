# The fixed budget: replacing the reactive guard (stabilization, step 5)

Status: design, 2026-12-10, for the independent audit (Fable 5.2 QA, branch `qa/stability`) before any code.

## Why

`perc/guard.py` decides, voice by voice and block by block, whether a voice still fits before the frame's
deadline. When it does not, the voice is left out of that block, rested, struck, stolen or faded. Every
behaviour bug reported since v0.27 that is not a memory bug comes from those decisions: notes that fade, pads
that go silent "until reselected", hats that lose their attack, the 500 Hz chop, the rest's dropouts. Each fix
added a rule (FORGIVE, STEAL_AT, KEPT_OFF, DEAD_COST, STRIKE_EASE, TRIG_ROOM, REST_*, KEEP_*: about 40 named
constants), and each rule made new edge cases. The guard's rules are no longer something a test can cover.

## What changes

A note's fate is decided once, at its note-on. After that, nothing touches it until its note-off or its own end.

1. **A worst cost per machine and per voice**, held by the DSP: the highest whole-block cost measured for that
   machine since power-on (the cost words the guard already measures, `COST_*`, kept as a running maximum per
   machine type), floored by a table measured in the runner (`rcost`, `docs/dsp-cost.md`) so the first note of a
   session is not admitted on an optimistic guess.
2. **The budget**: the frame's length less the stock engine's measured peak work (`TAIL`, held at its peak, as
   today) less a fixed margin. Not a per-block deadline: a sum.
3. **Admission at note-on**: the sum of the worst costs of every sounding voice, plus the new voice's, must fit the
   budget. If it does not:
   - the note waits (`TRIG_KEPT`'s mechanism) at most a few blocks for a voice to end, then
   - the oldest voice of the lowest priority ends with a short fade (a release, as a hardware synth's voice steal),
     and the new note starts. Priority: a held note over a ringing tail; lower track numbers first, as now.
4. **No mid-note decisions.** No rest, no strike, no steal by count, no ease. A sounding voice plays every block.
5. **The last resort stays**: the hard deadline (`HARD`, `past_hard`) still ends a voice that would run the frame
   past the point the audio stops. It protects the unit, and it should never fire; each firing is counted
   (`KILLS`) and shown on RIFT SETTINGS' FUNC line so testers can report it. A firing is a bug in the budget.

## The trade the owner must hear about

FASCIA's worst block is about 103,000 cycles on the runner's cost model (15 % of a frame), CHORUS about 126,000. With
15 stock WaveTone voices busy (171,000), the room left for RIFT's machines is a few voices at a time, not sixteen.
Today the guard lets more voices start and then thins them out mid-note, which is exactly what is heard as bugs.
Under the budget the same pattern plays fewer voices at once, each of them whole. Per-machine voice caps (SMEAR and
the DT2 machines at VOICES 1, the owner's earlier request) fall out of the same table.

**Decided by the owner, 2026-12-11: a note that does not fit steals the oldest voice (a short fade, then the new note), as a hardware synth does.** Still open: and whether
the budget can be loosened per project (the GUARD setting's SAFE / LOOSE / OFF become margins).

## What the unit already says (the owner's FUNC line, 2026-12-10)

On his project with 14 FM Tone tracks and a LONGHAND master, held [FUNC] on RIFT SETTINGS read: ENTRY 222K, LIMIT
270-276K, WORST 3K, DEADLINE 0. RIFT's part of the frame starts 222,000 cycles in (the stock voices before it), the
guard's limit is about 50,000 cycles later, and the least headroom left **before LIMIT** in any frame was 3,000 cycles
(WORST is headroom to LIMIT, not to the frame's end: corrected after the Stability Auditor's F2, 2026-12-11; the margin
past LIMIT, P/8 or more, is still there). So our part was nearly at the guard's limit. A FASCIA voice costs about 103,000 on the runner's model (perhaps half that on the unit, QA's A2). So on
that project the guard cannot fit even one whole FASCIA voice and thins it: the fades reported at "light load" (Q-R-13,
now also on SILT and SPALL) are most likely this, light for RIFT's tracks but not for the frame. The runner's soak at
K 1 (`soak`: 300 blocks, everything whole) agrees: nothing goes wrong without load.

This decides two things for the budget:
- The budget's input is the frame as measured on the unit (ENTRY, the stock tail), not the runner's K. A project whose
  stock tracks leave no room for a FASCIA voice must refuse or steal at note-on, and say so on screen (a mark on the
  track), instead of letting it start and fade.
- RIFT voices' real costs must come from the unit: TRK on a FASCIA, SILT and SPALL track (the owner's checklist).

## How it is tested

- Every runner scene that today checks the guard's rules (`grest`, `qr12`, `qwrap`, `mixcut`, `dkept`, `dstrike`,
  `dtail`, `koff`, `fdead`, `mswitch`, `dcrush`) is kept as a scene and asked one new thing: every admitted voice is
  heard every block from its note to its end, and `KILLS` stays 0.
- A soak scene: random notes on random machines at K 1..3 for 10,000 blocks; no admitted voice is ever cut.
- The cost table is checked against the FUNC line on the unit (the owner's checklist).

## Implementation sketch (on today's code)

- **Sounding** is generic, not per machine: a slot whose last measured cost is above `AUDIBLE_COST` (8,000) is sounding
  (a walk machine that has ended its note runs its slot for almost nothing). No machine's life words are read.
- **WORSTM**, a word per machine stamp (`STAMP`, the walk's 12 machines plus the sample machines): the running maximum of
  the whole-block costs `after()` already measures, floored by a table from `rcost` (halved when the unit's TRK says the
  runner over-charges). Never lowered within a session.
- **ENTRYP**: `MARK - MARK0` at our entry, held at its peak and let down by 1/64 a block (the stock's own load moves).
- **BUDGET = HARD - ENTRYP - margin.** HARD is today's last-resort deadline; the margin is the GUARD setting (SAFE P/16,
  LOOSE P/32, OFF: no admission at all).
- **At a slot's trigger** (`keep_triggers`, once a block, before the walks): the sum of WORSTM over the other sounding
  slots plus the new slot's WORSTM. If it fits, the note starts. If not: the oldest sounding slot (the voice order the
  walk already keeps) gets a note-off and a 2-block fade (`CLICKLESS`'s fade), and the new note starts the block after.
- **In the walk**, `before()` asks nothing of an admitted slot: it runs. Only `past_hard` (the frame really about to run
  out) still ends a voice, counted in KILLS and shown on the FUNC line.
- What goes: `rest_rule`, `REST_*`, `KEEP_*`, `STRIKE_QUIET`, `TRIG_ROOM`, `STEAL_AT`/`STEAL_SHORT` by count, `STRIKE_EASE`,
  `DEAD_COST`'s re-expectation, FORGIVE (the shared walk), the per-block expectation test. Their runner steps stay as
  scenes with the new question (every admitted voice whole).

## Room in the DSP image

The image is 77 bytes under its 1 MiB limit (v0.56). The admission code (about 150 instructions, ~900 bytes) needs room
first. Candidates, cheapest first:
- **PERC's amp-modulation sine (1,288 bytes, `dsp.SHFT_TABLES_DDR`)** sent over the link like FASCIA's, ORGAN's,
  CONTOUR's and SPALL's tables (`link_tables`, v0.49), instead of carried in the image. Nothing heard changes.
- The rest rules' code (`REST_*`, `KEEP_*`) once admission makes them rare, in step 3.
- First stage, lowest risk: admission ON TOP of today's guard (it refuses or steals at note-on, so the walk rarely
  needs to thin), the mid-note rules kept as the safety net until the runner and the unit show they never act.

## Order of work

1. The per-machine worst-cost words and their floor table (no behaviour change; the FUNC line shows them).
2. Admission at note-on beside the current guard, behind a switch (`guard.BUDGET`), the old guard kept selectable for
   one release as the backups rule asks.
3. Remove the mid-note rules from the budget path; the runner scenes above re-pointed at the new rule.
4. Retire the old guard a release later.
